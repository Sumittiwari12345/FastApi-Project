from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.user import UserCreate, UserList, UserRead, UserStats, UserUpdate
from app.services.user_service import UserService
from app.utils.security import get_current_subject

router = APIRouter(prefix="/users", tags=["Users"])


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_subject)],
)
async def create_user(payload: UserCreate, db: AsyncSession = Depends(get_db)) -> UserRead:
    return await UserService(db).create_user(payload)


@router.get("", response_model=UserList, status_code=status.HTTP_200_OK)
async def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await UserService(db).list_users(page=page, limit=limit)


@router.get("/search", response_model=list[UserRead], status_code=status.HTTP_200_OK)
async def search_users(
    name: str | None = Query(default=None, min_length=1),
    created_after: date | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[UserRead]:
    return await UserService(db).search_users(name=name, created_after=created_after)


@router.get("/stats", response_model=UserStats, status_code=status.HTTP_200_OK)
async def user_stats(db: AsyncSession = Depends(get_db)) -> UserStats:
    return await UserService(db).get_stats()


@router.get("/{user_id}", response_model=UserRead, status_code=status.HTTP_200_OK)
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)) -> dict:
    return await UserService(db).get_user(user_id)


@router.put(
    "/{user_id}",
    response_model=UserRead,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_subject)],
)
async def update_user(user_id: int, payload: UserUpdate, db: AsyncSession = Depends(get_db)) -> UserRead:
    return await UserService(db).update_user(user_id=user_id, payload=payload)


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_subject)],
)
async def delete_user(user_id: int, db: AsyncSession = Depends(get_db)) -> Response:
    await UserService(db).delete_user(user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
