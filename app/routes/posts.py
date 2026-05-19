from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.post import PostCountByUser, PostCreate, PostRead
from app.services.post_service import PostService
from app.utils.security import get_current_subject

router = APIRouter(prefix="/posts", tags=["Posts"])


@router.post(
    "",
    response_model=PostRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_subject)],
)
async def create_post(payload: PostCreate, db: AsyncSession = Depends(get_db)) -> PostRead:
    return await PostService(db).create_post(payload)


@router.get("", response_model=list[PostRead], status_code=status.HTTP_200_OK)
async def list_posts(
    user_id: int | None = Query(default=None, ge=1),
    db: AsyncSession = Depends(get_db),
) -> list[PostRead]:
    return await PostService(db).list_posts(user_id=user_id)


@router.get("/stats", response_model=list[PostCountByUser], status_code=status.HTTP_200_OK)
async def post_stats(db: AsyncSession = Depends(get_db)) -> list[dict]:
    return await PostService(db).posts_count_per_user()
