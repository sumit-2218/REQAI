from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_name: str = "REQAI"
    env: str = "development"
    api_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "reqai"

    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 14
    reset_token_minutes: int = 60
    dev_expose_reset_token: bool = False
    admin_email: str = ""
    admin_password: str = ""

    ai_provider: str = "ollama"  # ollama | qwen (Transformers) | mock
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:4b"
    ollama_num_ctx: int = 8192
    qwen_model_path: str = ""
    qwen_model_id: str = "Qwen/Qwen2.5-1.5B-Instruct"
    qwen_lora_adapter_path: str = ""
    ai_device: str = "auto"
    ai_dtype: str = ""
    ai_preload: bool = True
    ai_max_prompt_tokens: int = 3072
    ai_max_new_tokens_chat: int = 512
    ai_max_new_tokens_json: int = 1600
    ai_temperature_chat: float = 0.7
    ai_temperature_json: float = 0.2
    ai_timeout_seconds: int = 420
    ai_max_retries: int = 2

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
