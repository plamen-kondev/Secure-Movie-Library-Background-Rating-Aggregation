from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "movies"
    db_password: str
    db_name: str = "movie_library"


@lru_cache
def get_settings() -> Settings:
    return Settings()