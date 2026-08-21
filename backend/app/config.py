from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    demo_mode: bool = True
    database_url: str = "sqlite:///./controlplane.db"
    llm_provider: str = "openai"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = "https://api.openai.com/v1"
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    fail_safe_on_detector_error: bool = True
    knowledge_base_dir: str = "../data/knowledge_base"

    auth_required: bool = True
    secret_key: str = "controlplane-dev-secret-change-me"
    jwt_expire_minutes: int = 480
    cookie_secure: bool = False
    encryption_key: str = ""
    demo_api_key: str = "cpk_demo_meridian_controlplane"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def using_default_secret(self) -> bool:
        return self.secret_key == "controlplane-dev-secret-change-me"


@lru_cache
def get_settings() -> Settings:
    return Settings()
