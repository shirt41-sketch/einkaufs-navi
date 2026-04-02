from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "Einkaufs-Navi"
    DATABASE_URL: str = "sqlite:///./einkaufs_navi.db"
    OCR_LANGUAGE: str = "deu"
    MIN_CONFIDENCE: float = 0.6
    MIN_SAVING_THRESHOLD: float = 2.5
    MIN_COVERAGE: float = 0.6
    MIN_CLUSTERS: int = 3

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }


settings = Settings()
