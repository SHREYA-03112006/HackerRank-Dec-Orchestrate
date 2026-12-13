"""Reusable read-only data access helpers for SQLite, CSV, campaign briefs, and media."""

import sqlite3
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = REPO_ROOT / "dataset"

SQLITE_DATABASES = {
    "ads": "ads.sqlite",
    "case_scopes": "case_scopes.sqlite",
    "ad_limits": "ad_limits.sqlite",
    "delivery_report": "delivery_report.sqlite",
    "outcome_reports": "outcome_reports.sqlite",
    "secondary_reports": "secondary_reports.sqlite",
    "ab_tests": "ab_tests.sqlite",
    "video_segment_metrics": "video_segment_metrics.sqlite",
}


def get_sqlite_path(db_key: str) -> Path:
    """Return the Path to a known SQLite database."""
    if db_key not in SQLITE_DATABASES:
        raise ValueError(f"Unknown database key '{db_key}'. Valid keys: {list(SQLITE_DATABASES)}")
    db_path = DATASET_DIR / SQLITE_DATABASES[db_key]
    if not db_path.exists():
        raise FileNotFoundError(f"SQLite database not found: {db_path}")
    return db_path


def get_readonly_connection(db_key: str) -> sqlite3.Connection:
    """Open a read-only sqlite3 connection with Row factory."""
    db_path = get_sqlite_path(db_key)
    uri = f"file:{db_path.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def query_sqlite(
    db_key: str, sql: str, params: Optional[Sequence[Any]] = None
) -> List[Dict[str, Any]]:
    """Execute a read-only SQL query and return rows as a list of dicts."""
    conn = get_readonly_connection(db_key)
    try:
        cur = conn.execute(sql, params or ())
        return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()


def load_marketing_requests(sample: bool = False) -> pd.DataFrame:
    """Load marketing_requests.csv or sample_marketing_requests.csv using Pandas."""
    filename = "sample_marketing_requests.csv" if sample else "marketing_requests.csv"
    csv_path = DATASET_DIR / filename
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    return pd.read_csv(csv_path)


_BRIEF_INDEX: Optional[Dict[str, Path]] = None


def _get_brief_index() -> Dict[str, Path]:
    """Build and cache a mapping of campaign_id -> brief Markdown Path."""
    global _BRIEF_INDEX
    if _BRIEF_INDEX is not None:
        return _BRIEF_INDEX
    index: Dict[str, Path] = {}
    briefs_dir = DATASET_DIR / "campaign_briefs"
    for p in briefs_dir.glob("*.md"):
        text = p.read_text(encoding="utf-8")
        campaign_ids = []
        for line in text.splitlines():
            match = re.match(r"\s*-\s*\*\*Campaign ID\*\*\s+`([^`]+)`\s*$", line)
            if match:
                campaign_ids.append(match.group(1).strip())
        if len(campaign_ids) != 1:
            raise ValueError(f"Expected one Campaign ID in brief {p.name}, found {len(campaign_ids)}")
        campaign_id = campaign_ids[0]
        if campaign_id in index:
            raise ValueError(f"Duplicate campaign ID {campaign_id} in campaign briefs")
        index[campaign_id] = p
    _BRIEF_INDEX = index
    return _BRIEF_INDEX


def load_campaign_brief(campaign_id: str) -> str:
    """Load a campaign brief Markdown file by campaign_id."""
    index = _get_brief_index()
    brief_path = index.get(campaign_id)
    if brief_path is None or not brief_path.exists():
        raise FileNotFoundError(f"Campaign brief not found for '{campaign_id}'")
    return brief_path.read_text(encoding="utf-8")


def list_campaign_brief_ids() -> List[str]:
    """Return sorted campaign IDs extracted from campaign brief contents."""
    return sorted(_get_brief_index())


def resolve_media_path(media_path: str) -> Path:
    """Resolve a media_path from ads.sqlite to an existing file under dataset/."""
    cleaned = media_path.lstrip("/\\")
    candidate = DATASET_DIR / cleaned
    if not candidate.exists():
        candidate = DATASET_DIR / "media" / cleaned
    if not candidate.exists():
        raise FileNotFoundError(f"Media file not found for '{media_path}'")
    return candidate


def split_media_paths(media_path: Optional[str]) -> List[str]:
    """Split a gallery field into unique, non-empty paths while preserving order."""
    if not media_path:
        return []
    paths: List[str] = []
    seen = set()
    for raw_path in str(media_path).splitlines():
        path = raw_path.strip()
        if path and path not in seen:
            seen.add(path)
            paths.append(path)
    return paths


def discover_media_files() -> List[Path]:
    """Return all media files under dataset/media/."""
    media_dir = DATASET_DIR / "media"
    if not media_dir.exists():
        raise FileNotFoundError(f"Media directory not found: {media_dir}")
    return sorted(p for p in media_dir.rglob("*") if p.is_file())
