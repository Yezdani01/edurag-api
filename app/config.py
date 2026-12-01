import math
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def optional_rate(name: str) -> float | None:
    value = os.getenv(name, "").strip()
    if not value:
        return None
    rate = float(value)
    if not math.isfinite(rate) or rate < 0:
        raise ValueError(f"{name} must be a finite non-negative number")
    return rate


@dataclass(frozen=True)
class Settings:
    database_url: str
    jwt_secret: str
    mode: str
    groq_key: str
    groq_model: str
    groq_base_url: str
    input_rate: float | None = None
    output_rate: float | None = None
    corpus_path: Path = ROOT / "data" / "chunks.json"

    @classmethod
    def from_env(cls):
        load_dotenv(ROOT / ".env")
        settings = cls(
            database_url=os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'edurag.db'}"),
            jwt_secret=os.getenv("JWT_SECRET", ""),
            mode=os.getenv("EDURAG_MODE", "groq"),
            groq_key=os.getenv("GROQ_API_KEY", ""),
            groq_model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            groq_base_url=os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
            input_rate=optional_rate("GROQ_INPUT_USD_PER_MILLION"),
            output_rate=optional_rate("GROQ_OUTPUT_USD_PER_MILLION"),
        )
        if len(settings.jwt_secret.encode()) < 32:
            raise ValueError("Set JWT_SECRET to at least 32 bytes. Run python -m scripts.setup.")
        if settings.mode not in {"demo", "groq"}:
            raise ValueError("EDURAG_MODE must be demo or groq")
        return settings
