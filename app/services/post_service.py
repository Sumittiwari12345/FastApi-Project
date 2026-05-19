from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.redis import delete_pattern, get_json, set_json
from app.models.post import Post
from app.models.user import User
from app.schemas.post import PostCreate
from app.utils.exceptions import NotFoundError


class PostService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_post(self, payload: PostCreate) -> Post:
        user = await self.db.get(User, payload.user_id)
        if user is None:
            raise NotFoundError("User not found")

        post = Post(**payload.model_dump())
        self.db.add(post)
        await self.db.commit()
        await self.db.refresh(post)
        await self._invalidate_post_cache()
        return post

    async def list_posts(self, user_id: int | None) -> list[Post]:
        cache_key = f"posts:list:user_id={user_id}"
        cached = await get_json(cache_key)
        if cached is not None:
            return cached

        query = select(Post).order_by(Post.created_at.desc())
        if user_id is not None:
            query = query.where(Post.user_id == user_id)
        result = await self.db.execute(query)
        posts = list(result.scalars().all())
        response = [
            {
                "id": post.id,
                "user_id": post.user_id,
                "title": post.title,
                "content": post.content,
                "created_at": post.created_at.isoformat(),
            }
            for post in posts
        ]
        await set_json(cache_key, response, expire_seconds=60)
        return posts

    async def posts_count_per_user(self) -> list[dict]:
        cache_key = "posts:stats"
        cached = await get_json(cache_key)
        if cached is not None:
            return cached

        result = await self.db.execute(
            select(User.id, User.name, func.count(Post.id))
            .outerjoin(Post, Post.user_id == User.id)
            .group_by(User.id, User.name)
            .order_by(User.id)
        )
        response = [{"user_id": row[0], "user_name": row[1], "posts_count": row[2]} for row in result.all()]
        await set_json(cache_key, response, expire_seconds=60)
        return response

    async def _invalidate_post_cache(self) -> None:
        """Invalidate all post-related caches."""
        await delete_pattern("posts:list:*")
        await delete_pattern("posts:stats")
