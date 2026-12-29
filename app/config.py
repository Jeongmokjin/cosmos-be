from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    # 외부 DB(TiDB Cloud 등)에 접속할 때 인증서를 검증하는 TLS를 쓴다.
    database_tls: bool = False
    secret_key: str = Field(min_length=32)
    edit_token_minutes: int = 60
    # Vercel이 실행 환경에 자동으로 넣어 주는 값
    on_vercel: bool = Field(default=False, validation_alias="VERCEL")


settings = Settings()
