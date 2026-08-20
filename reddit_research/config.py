"""Load local configuration without exposing secrets."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _project_path(value: str, default: str) -> Path:
    path = Path(value or default).expanduser()
    return path if path.is_absolute() else PROJECT_ROOT / path


@dataclass(frozen=True)
class Settings:
    client_id: str
    client_secret: str
    user_agent: str
    api_approval_confirmed: bool
    db_path: Path
    export_dir: Path
    log_path: Path

    @classmethod
    def from_env(cls, require_credentials: bool = True) -> "Settings":
        load_dotenv(PROJECT_ROOT / ".env")

        client_id = os.getenv("REDDIT_CLIENT_ID", "").strip()
        client_secret = os.getenv("REDDIT_CLIENT_SECRET", "").strip()
        user_agent = os.getenv("REDDIT_USER_AGENT", "").strip()
        api_approval_confirmed = os.getenv("REDDIT_API_APPROVAL_CONFIRMED", "false").strip().lower() == "true"

        if require_credentials:
            missing = [
                name
                for name, value in (
                    ("REDDIT_CLIENT_ID", client_id),
                    ("REDDIT_CLIENT_SECRET", client_secret),
                    ("REDDIT_USER_AGENT", user_agent),
                )
                if not value
            ]
            if missing:
                joined = ", ".join(missing)
                raise ValueError(
                    f"Missing required setting(s): {joined}. "
                    "Copy .env.example to .env and enter your Reddit OAuth values."
                )
            if not api_approval_confirmed:
                raise ValueError(
                    "REDDIT_API_APPROVAL_CONFIRMED is not true. This project will not "
                    "access Reddit's Data API until this use has been approved or "
                    "otherwise expressly authorized by Reddit."
                )

        return cls(
            client_id=client_id,
            client_secret=client_secret,
            user_agent=user_agent,
            api_approval_confirmed=api_approval_confirmed,
            db_path=_project_path(os.getenv("REDDIT_DB_PATH", ""), "data/reddit_research.sqlite3"),
            export_dir=_project_path(os.getenv("REDDIT_EXPORT_DIR", ""), "exports"),
            log_path=_project_path(os.getenv("REDDIT_LOG_PATH", ""), "logs/collector.log"),
        )
