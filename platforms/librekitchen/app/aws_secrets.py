"""Resolve Lambda-only secret references without putting credentials in the task definition."""

import json
import os
from functools import lru_cache
from importlib import import_module
from typing import Any

from pydantic import SecretStr
from sqlalchemy import URL

from app.config import Settings


@lru_cache(maxsize=8)
def aws_client(service: str, endpoint: str | None = None) -> Any:
    return import_module("boto3").client(service, endpoint_url=endpoint)


def read_secret(arn: str) -> str:
    return str(aws_client("secretsmanager").get_secret_value(SecretId=arn)["SecretString"])


def database_url(credentials: dict[str, Any], host: str) -> str:
    return URL.create(
        "postgresql+asyncpg",
        username=credentials["username"],
        password=credentials["password"],
        host=host,
        port=credentials.get("port", 5432),
        database=credentials.get("dbname", "librekitchen"),
        query={"ssl": "verify-full"},
    ).render_as_string(hide_password=False)


def lambda_settings() -> Settings:
    settings = Settings()
    if arn := os.getenv("DATABASE_SECRET_ARN"):
        credentials = json.loads(read_secret(arn))
        settings.database_url = database_url(credentials, os.environ["DB_HOST"])
    if arn := os.getenv("SCOPED_TOKEN_SECRET_ARN"):
        settings.scoped_token_secret = SecretStr(read_secret(arn))
    return settings
