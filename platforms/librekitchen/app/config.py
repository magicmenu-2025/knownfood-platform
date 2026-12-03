from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = (
        "postgresql+asyncpg://librekitchen:librekitchen@127.0.0.1:55436/librekitchen"
    )
    knownfood_api_url: str = "http://127.0.0.1:8001"
    knownfood_api_key: SecretStr | None = None
    knownfood_concept_path: str = "/v1/concepts/{concept_uri}"
    scoped_token_secret: SecretStr | None = None
    knownfood_profile_path: str | None = None
    anonymous_monthly_quota: int = Field(default=10_000, ge=1)
    commons_monthly_quota: int = Field(default=100_000, ge=1)
    commercial_monthly_quota: int = Field(default=1_000_000, ge=1)
