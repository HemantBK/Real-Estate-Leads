from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    # OpenAI Configuration
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"

    # Google API
    google_api_key: str

    # Firebase Configuration
    firebase_credential_path: str

    # Application Settings
    environment: str = "development"
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8001

    # Scraping Settings
    scraping_delay_seconds: float = 3.0
    max_requests_per_minute: int = 10

    # Search defaults
    default_radius_miles: int = 25
    default_quantity: int = 30

    class Config:
        env_file = os.path.join(os.path.dirname(__file__), "..", ".env")
        case_sensitive = False


settings = Settings()
