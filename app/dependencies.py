from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.shared.database.session import get_async_session


async def get_db(
) -> AsyncGenerator[AsyncSession, None]:
    async for session in get_async_session():
        yield session


def get_app_settings() -> Settings:
    return get_settings()
