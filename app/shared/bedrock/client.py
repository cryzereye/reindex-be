from functools import lru_cache

import boto3
import structlog
from mypy_boto3_bedrock_runtime import BedrockRuntimeClient

from app.config import get_settings

logger = structlog.get_logger()


@lru_cache
def get_bedrock_client() -> BedrockRuntimeClient:
    settings = get_settings()

    kwargs: dict[str, str] = {"region_name": settings.AWS_REGION}
    if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
        kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
        kwargs["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY

    client = boto3.client("bedrock-runtime", **kwargs)
    logger.info("bedrock_client_initialized", region=settings.AWS_REGION)
    return client
