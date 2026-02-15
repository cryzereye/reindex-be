import asyncio

import structlog
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.dependencies import get_app_settings, get_db

router = APIRouter(prefix="/health")
logger = structlog.get_logger()


@router.get("")
async def liveness() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def readiness(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, object]:
    """Check all external dependencies in parallel using TaskGroup."""
    results: dict[str, str] = {}

    async def check_postgres() -> None:
        try:
            await db.execute(text("SELECT 1"))
            results["postgres"] = "ok"
        except Exception as e:
            logger.error("postgres_health_check_failed", error=str(e))
            results["postgres"] = f"error: {e}"

    async def check_redis() -> None:
        try:
            import redis.asyncio as aioredis

            r = aioredis.from_url(settings.REDIS_URL)
            await r.ping()
            await r.aclose()
            results["redis"] = "ok"
        except Exception as e:
            logger.error("redis_health_check_failed", error=str(e))
            results["redis"] = f"error: {e}"

    async def check_qdrant() -> None:
        try:
            from qdrant_client import AsyncQdrantClient

            client = AsyncQdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
            await client.get_collections()
            await client.close()
            results["qdrant"] = "ok"
        except Exception as e:
            logger.error("qdrant_health_check_failed", error=str(e))
            results["qdrant"] = f"error: {e}"

    async def check_neo4j() -> None:
        try:
            import neo4j

            driver = neo4j.AsyncGraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
            )
            async with driver.session() as session:
                await session.run("RETURN 1")
            await driver.close()
            results["neo4j"] = "ok"
        except Exception as e:
            logger.error("neo4j_health_check_failed", error=str(e))
            results["neo4j"] = f"error: {e}"

    # Run all health checks in parallel via TaskGroup
    async with asyncio.TaskGroup() as tg:
        tg.create_task(check_postgres())
        tg.create_task(check_redis())
        tg.create_task(check_qdrant())
        tg.create_task(check_neo4j())

    all_healthy = all(v == "ok" for v in results.values())
    status_code = 200 if all_healthy else 503

    from fastapi.responses import JSONResponse

    return JSONResponse(
        status_code=status_code,
        content={"status": "healthy" if all_healthy else "degraded", "services": results},
    )
