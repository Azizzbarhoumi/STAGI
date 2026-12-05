"""Backend settings, read from environment variables (or backend/.env)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
STAGI_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    database_url: str = "postgresql+psycopg://pfe:pfe@localhost:5432/pfe_connect"
    jwt_secret: str = "change-me-in-production-use-32-bytes-or-more"
    bcrypt_rounds: int = 12
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 12

    # AI module (called over HTTP only, never imported)
    ai_base_url: str = "http://localhost:8001"
    ai_timeout_s: float = 60.0
    # French UI: the replay cache has the French explanations and recommendations of the demo data; only the
    # rewording of the improvement plan (AI extras, hidden by default) is English-only in the cache
    ai_lang: str = "fr"
    ai_skill_gaps_top_n: int = 5
    ai_advice_top_n: int = 5  # student advice computed with the recommendations for the top N offers

    # Where uploaded PDFs are stored
    upload_dir: Path = BACKEND_DIR / "uploads"
    max_upload_mb: int = 5

    # Origins allowed to call the API from a browser (env CORS_ORIGINS as a JSON list)
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173"]

    # Address of the web app, used in the links of the emails (verification, password reset)
    app_url: str = "http://localhost:3000"
    # Demo only: the API returns the email links (verification, reset) so the demo needs no mailbox.
    # The default email provider only writes emails to the log.
    demo_liens_email: bool = True
    # Recommendations are recomputed in the background when an offer is published (CU34)
    recalcul_arriere_plan: bool = True

    # Seed data: offers.json and the demo CV PDFs of the AI module (read as data files)
    seed_data_dir: Path = STAGI_DIR / "ai_module" / "data"


@lru_cache
def get_settings() -> Settings:
    return Settings()
