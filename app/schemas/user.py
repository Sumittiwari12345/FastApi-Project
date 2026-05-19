from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, examples=["Sumit"])
    email: EmailStr = Field(..., examples=["sumit@example.com"])


class UserCreate(UserBase):
    pass


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None


class UserRead(UserBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserList(BaseModel):
    page: int
    limit: int
    total: int
    items: list[UserRead]


class UserSearchParams(BaseModel):
    name: str | None = None
    created_after: date | None = None


class UserStats(BaseModel):
    total_users: int
    users_created_last_7_days: int
    grouped_by_email_domain: dict[str, int]
