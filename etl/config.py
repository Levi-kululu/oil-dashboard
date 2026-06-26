from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"


def load_dotenv(path: Path = ROOT_DIR / ".env") -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    eia_api_key: str
    fred_api_key: str
    oil_proxy_url: str
    timeout_seconds: int
    data_start_date: str
    wpsr_pdf_path: str


def get_settings() -> Settings:
    load_dotenv()
    return Settings(
        eia_api_key=os.getenv("EIA_API_KEY", ""),
        fred_api_key=os.getenv("FRED_API_KEY", ""),
        oil_proxy_url=os.getenv("OIL_PROXY_URL", "").rstrip("/"),
        timeout_seconds=int(os.getenv("HTTP_TIMEOUT_SECONDS", "20")),
        data_start_date=os.getenv("DATA_START_DATE", ""),
        wpsr_pdf_path=os.getenv("WPSR_PDF_PATH", ""),
    )


def ensure_data_dirs() -> None:
    for path in [
        DATA_DIR / "raw",
        DATA_DIR / "raw" / "eia",
        DATA_DIR / "normalized" / "series",
        DATA_DIR / "normalized" / "snapshots",
        DATA_DIR / "normalized" / "events",
        DATA_DIR / "quality",
    ]:
        path.mkdir(parents=True, exist_ok=True)
