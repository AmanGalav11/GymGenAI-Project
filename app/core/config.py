from pydantic_settings import BaseSettings, SettingsConfigDict
import os

# Resolve .env from project root regardless of working directory
_here = os.path.dirname(__file__)  # app/core/
_root = os.path.abspath(os.path.join(_here, "..", ".."))  # project root
_env_path = os.path.join(_root, ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_env_path, extra="ignore")

    app_env: str = "dev"
    port: int = 8000
    database_url: str
    jwt_secret: str
    jwt_exp_min: int = 43200

    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_deployment: str = "gpt-4o"
    youtube_api_key: str = ""

    payment_provider: str = "stripe"
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""

    app_insights_connection_string: str = ""
    key_vault_uri: str = ""


def get_settings() -> Settings:
    return Settings()
