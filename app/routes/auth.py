from fastapi import APIRouter, status

from app.config.settings import get_settings
from app.schemas.auth import LoginRequest, Token
from app.services.auth_service import create_access_token
from app.utils.exceptions import UnauthorizedError

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


@router.post("/token", response_model=Token, status_code=status.HTTP_200_OK)
async def login(payload: LoginRequest) -> Token:
    if payload.email != settings.admin_email or payload.password != settings.admin_password:
        raise UnauthorizedError("Invalid email or password")
    return Token(access_token=create_access_token(subject=payload.email))
