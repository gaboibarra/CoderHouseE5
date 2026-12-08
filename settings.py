"""Configuración central: claves fuera del repositorio y límites explícitos."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

@dataclass(frozen=True, slots=True)
class Settings:
    api_key: str
    model: str
    db_path: Path
    recursion_limit: int
    max_messages: int


def load_settings() -> Settings:
    """Valida variables antes de conectarse a un LLM."""
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key:
        raise ValueError("Falta OPENAI_API_KEY. Copiá .env.example a .env y completalo.")
    limit = int(os.getenv("RECURSION_LIMIT", "10"))
    max_messages = int(os.getenv("MAX_MESSAGES", "24"))
    if not 4 <= limit <= 50:
        raise ValueError("RECURSION_LIMIT debe estar entre 4 y 50.")
    if max_messages < 6:
        raise ValueError("MAX_MESSAGES debe ser al menos 6.")
    db_path = Path(os.getenv("SQLITE_PATH", "state/checkpoints.sqlite"))
    if not db_path.is_absolute():
        db_path = ROOT / db_path
    return Settings(key, os.getenv("OPENAI_MODEL", "gpt-4o-mini"), db_path, limit, max_messages)
