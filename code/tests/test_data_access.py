"""Tests for read-only SQLite, CSV, campaign brief, and media data access."""

import sqlite3
import sys
from pathlib import Path

import pytest

CODE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE_DIR))

from db.sqlite_client import (  # noqa: E402
    SQLITE_DATABASES,
    discover_media_files,
    get_readonly_connection,
    list_campaign_brief_ids,
    load_campaign_brief,
    load_marketing_requests,
    query_sqlite,
)


def test_all_sqlite_databases_queryable_and_readonly():
    for db_key, filename in SQLITE_DATABASES.items():
        table_name = filename.replace(".sqlite", "")
        rows = query_sqlite(db_key, f'SELECT COUNT(*) AS cnt FROM "{table_name}"')
        assert len(rows) == 1
        assert rows[0]["cnt"] > 0

        # Verify read-only mode prevents writes
        conn = get_readonly_connection(db_key)
        try:
            with pytest.raises(sqlite3.OperationalError):
                conn.execute(f'CREATE TABLE IF NOT EXISTS _test_ro (id INT)')
        finally:
            conn.close()


def test_csv_files_readable():
    df = load_marketing_requests(sample=False)
    assert len(df) == 500
    assert "case_id" in df.columns
    assert "campaign_id" in df.columns

    sample_df = load_marketing_requests(sample=True)
    assert len(sample_df) == 37


def test_campaign_briefs_loadable():
    import re

    brief_files = list((CODE_DIR.parent / "dataset" / "campaign_briefs").glob("*.md"))
    ids_from_contents = {}
    for path in brief_files:
        text = path.read_text(encoding="utf-8")
        matches = re.findall(r"^\s*-\s*\*\*Campaign ID\*\*\s+`([^`]+)`\s*$", text, re.M)
        assert len(matches) == 1
        ids_from_contents[matches[0]] = text
    assert len(brief_files) == 30
    assert list_campaign_brief_ids() == sorted(ids_from_contents)
    for campaign_id, expected in ids_from_contents.items():
        assert load_campaign_brief(campaign_id) == expected
    with pytest.raises(FileNotFoundError):
        load_campaign_brief("campaign_missing")


def test_media_files_discoverable():
    files = discover_media_files()
    assert len(files) == 88
    exts = {p.suffix.lower() for p in files}
    assert ".jpg" in exts
    assert ".mp4" in exts
