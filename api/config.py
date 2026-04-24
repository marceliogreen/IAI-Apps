from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class Settings:
    port: int
    cors_origins: List[str]
    api_prefix: str = "/api"
    backend_name: str = "adversial-agentic-wireless-exploration"
    version: str = "0.1.0"


def _parse_origins(raw: str) -> List[str]:
    origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    return origins or [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


def get_settings() -> Settings:
    port = int(os.getenv("PORT", "8000"))
    raw_origins = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:3000,http://127.0.0.1:3000",
    )
    return Settings(port=port, cors_origins=_parse_origins(raw_origins))


settings = get_settings()
