from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


SCHEMA_PATH = Path(__file__).resolve().parents[2] / "db" / "schema.sql"


@dataclass(slots=True)
class PostgresConfig:
    dsn: str

    @property
    def enabled(self) -> bool:
        return bool(self.dsn)


def load_schema_sql() -> str:
    return SCHEMA_PATH.read_text(encoding="utf-8")
