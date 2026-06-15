"""Application configuration."""

from __future__ import annotations

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "prokat.sqlite3"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080

