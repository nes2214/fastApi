from minio import Minio
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    access_key: str = Field(alias="ACCESS_KEY")
    secret_key: str = Field(alias="SECRET_KEY")

    model_config = {"env_file": ".env"}


settings = Settings()

client = Minio(
    endpoint="s3.filebase.com",
    access_key=settings.access_key,
    secret_key=settings.secret_key,
)
