"""Create database tables from SQLAlchemy models (use when not running Alembic)."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import Base, engine
from app.models.post import Post  # noqa: F401
from app.models.user import User  # noqa: F401


async def main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables are ready.")


if __name__ == "__main__":
    asyncio.run(main())
