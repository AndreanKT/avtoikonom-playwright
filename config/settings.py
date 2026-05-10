import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    BASE_URL: str = os.getenv("BASE_URL", "https://dev.admin.avtoikonom.com")
    API_BASE_URL: str = os.getenv("API_BASE_URL", "https://dev.api.avtoikonom.com")
    USER_EMAIL: str = os.getenv("USER_EMAIL", "test_qa@example.com")
    USER_PASSWORD: str = os.getenv("USER_PASSWORD", "test_qa@example.com")
    HEADLESS: bool = os.getenv("HEADLESS", "true").lower() == "true"
    SLOW_MO: int = int(os.getenv("SLOW_MO", "0"))
    DEFAULT_TIMEOUT: int = 15_000
    RESPONSE_THRESHOLD_MS: int = int(os.getenv("RESPONSE_THRESHOLD_MS", "3000"))


settings = Settings()