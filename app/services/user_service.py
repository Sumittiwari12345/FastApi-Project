from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.redis import get_json, invalidate_user_cache, set_json
from app.models.user import User
from app.schemas.user import UserCreate, UserList, UserRead, UserStats, UserUpdate
from app.utils.exceptions import ConflictError, NotFoundError


def _user_to_dict(user: User) -> dict:
    return UserRead.model_validate(user).model_dump(mode="json")


class UserService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_user(self, payload: UserCreate) -> User:
        user = User(**payload.model_dump())
        self.db.add(user)
        try:
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            raise ConflictError("A user with this email already exists") from exc
        await self.db.refresh(user)
        await invalidate_user_cache()
        return user

    async def list_users(self, page: int, limit: int) -> dict:
        cache_key = f"users:list:page={page}:limit={limit}"
        cached = await get_json(cache_key)
        if cached is not None:
            return cached

        offset = (page - 1) * limit
        total = await self.db.scalar(select(func.count()).select_from(User))
        result = await self.db.execute(select(User).order_by(User.id).offset(offset).limit(limit))
        users = result.scalars().all()
        response = UserList(
            page=page,
            limit=limit,
            total=total or 0,
            items=[UserRead.model_validate(user) for user in users],
        ).model_dump(mode="json")
        await set_json(cache_key, response)
        return response

    async def get_user(self, user_id: int) -> dict:
        cache_key = f"users:detail:{user_id}"
        cached = await get_json(cache_key)
        if cached is not None:
            return cached

        user = await self.db.get(User, user_id)
        if user is None:
            raise NotFoundError("User not found")
        response = _user_to_dict(user)
        await set_json(cache_key, response)
        return response

    async def update_user(self, user_id: int, payload: UserUpdate) -> User:
        user = await self.db.get(User, user_id)
        if user is None:
            raise NotFoundError("User not found")

        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(user, field, value)

        try:
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            raise ConflictError("A user with this email already exists") from exc
        await self.db.refresh(user)
        await invalidate_user_cache(user_id)
        return user

    async def delete_user(self, user_id: int) -> None:
        user = await self.db.get(User, user_id)
        if user is None:
            raise NotFoundError("User not found")
        await self.db.delete(user)
        await self.db.commit()
        await invalidate_user_cache(user_id)

    async def search_users(self, name: str | None, created_after: date | None) -> list[User]:
        query: Select[tuple[User]] = select(User).order_by(User.created_at.desc())
        if name:
            query = query.where(User.name.ilike(f"%{name}%"))
        if created_after:
            start = datetime.combine(created_after, time.min, tzinfo=timezone.utc)
            query = query.where(User.created_at >= start)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_stats(self) -> UserStats:
        total = await self.db.scalar(select(func.count()).select_from(User))

        seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
        recent = await self.db.scalar(select(func.count()).select_from(User).where(User.created_at >= seven_days_ago))

        if self.db.bind.dialect.name == "postgresql":
            domain_expr = func.lower(func.split_part(User.email, "@", 2))
        else:
            domain_expr = func.lower(func.substr(User.email, func.instr(User.email, "@") + 1))
        domain_result = await self.db.execute(select(domain_expr, func.count(User.id)).group_by(domain_expr))
        grouped = {domain: count for domain, count in domain_result.all() if domain}

        return UserStats(
            total_users=total or 0,
            users_created_last_7_days=recent or 0,
            grouped_by_email_domain=grouped,
        )
