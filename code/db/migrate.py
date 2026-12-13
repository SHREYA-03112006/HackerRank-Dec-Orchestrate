"""Reproducible SQLite, CSV, and Markdown to PostgreSQL migration script."""

import argparse
import glob
import os
import sqlite3
from pathlib import Path
from typing import Any, List, Optional, Tuple

import pandas as pd
import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import execute_values

REPO_ROOT = Path(__file__).resolve().parents[2]
CODE_DIR = REPO_ROOT / "code"
DATASET_DIR = REPO_ROOT / "dataset"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"

SQLITE_TABLES = [
    ("ads.sqlite", "ads"),
    ("case_scopes.sqlite", "case_scopes"),
    ("ad_limits.sqlite", "ad_limits"),
    ("delivery_report.sqlite", "delivery_report"),
    ("outcome_reports.sqlite", "outcome_reports"),
    ("secondary_reports.sqlite", "secondary_reports"),
    ("ab_tests.sqlite", "ab_tests"),
    ("video_segment_metrics.sqlite", "video_segment_metrics"),
]


def get_pg_connection() -> psycopg2.extensions.connection:
    """Create a PostgreSQL connection from environment variables."""
    load_dotenv(CODE_DIR / ".env")
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return psycopg2.connect(database_url)
    password = os.getenv("PGPASSWORD")
    if not password:
        raise ValueError("Set PGPASSWORD or DATABASE_URL in the environment; no default password is used.")
    return psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=int(os.getenv("PGPORT", "5432")),
        dbname=os.getenv("PGDATABASE", "orchestrate_db"),
        user=os.getenv("PGUSER", "orchestrate_user"),
        password=password,
    )


def _clean_val(val: Any) -> Any:
    """Convert empty strings and NaN/NaT to None for PostgreSQL."""
    if val is None:
        return None
    if isinstance(val, float) and pd.isna(val):
        return None
    if isinstance(val, str) and val.strip() == "":
        return None
    return val


def apply_schema(conn: psycopg2.extensions.connection) -> None:
    """Execute schema.sql against PostgreSQL."""
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()


def reset_tables(conn: psycopg2.extensions.connection) -> None:
    """Truncate all tables for a clean re-migration."""
    tables = [t for _, t in SQLITE_TABLES] + ["marketing_requests", "campaign_briefs"]
    with conn.cursor() as cur:
        cur.execute(f"TRUNCATE TABLE {', '.join(tables)} RESTART IDENTITY CASCADE;")
    conn.commit()


def migrate_sqlite_table(
    pg_conn: psycopg2.extensions.connection, sqlite_file: str, table_name: str
) -> Tuple[int, int]:
    """Migrate a single SQLite table to PostgreSQL and return (source_count, pg_count)."""
    db_path = DATASET_DIR / sqlite_file
    if not db_path.exists():
        raise FileNotFoundError(f"Missing SQLite database: {db_path}")

    sq_conn = sqlite3.connect(str(db_path))
    try:
        sq_cur = sq_conn.cursor()
        cols = [c[1] for c in sq_cur.execute(f'PRAGMA table_info("{table_name}")').fetchall()]
        rows = sq_cur.execute(f'SELECT {", ".join(cols)} FROM "{table_name}"').fetchall()
        source_count = len(rows)
    finally:
        sq_conn.close()

    cleaned_rows = [tuple(_clean_val(v) for v in row) for row in rows]
    col_list = ", ".join(cols)
    insert_sql = f"INSERT INTO {table_name} ({col_list}) VALUES %s ON CONFLICT DO NOTHING"

    with pg_conn.cursor() as pg_cur:
        if cleaned_rows:
            execute_values(pg_cur, insert_sql, cleaned_rows, page_size=1000)
        pg_cur.execute(f"SELECT COUNT(*) FROM {table_name}")
        pg_count = pg_cur.fetchone()[0]
    pg_conn.commit()
    return source_count, pg_count


def migrate_marketing_requests(pg_conn: psycopg2.extensions.connection) -> Tuple[int, int]:
    """Migrate dataset/marketing_requests.csv to PostgreSQL."""
    csv_path = DATASET_DIR / "marketing_requests.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Missing CSV file: {csv_path}")

    df = pd.read_csv(csv_path, dtype=str)
    source_count = len(df)
    cols = list(df.columns)
    rows = [tuple(_clean_val(v) for v in row) for row in df.itertuples(index=False, name=None)]

    insert_sql = f"INSERT INTO marketing_requests ({', '.join(cols)}) VALUES %s ON CONFLICT DO NOTHING"
    with pg_conn.cursor() as pg_cur:
        if rows:
            execute_values(pg_cur, insert_sql, rows, page_size=500)
        pg_cur.execute("SELECT COUNT(*) FROM marketing_requests")
        pg_count = pg_cur.fetchone()[0]
    pg_conn.commit()
    return source_count, pg_count


def migrate_campaign_briefs(pg_conn: psycopg2.extensions.connection) -> Tuple[int, int]:
    """Migrate dataset/campaign_briefs/*.md to PostgreSQL."""
    brief_files = sorted(glob.glob(str(DATASET_DIR / "campaign_briefs" / "*.md")))
    if not brief_files:
        raise FileNotFoundError(f"No campaign briefs found in {DATASET_DIR / 'campaign_briefs'}")

    rows: List[Tuple[str, str, str]] = []
    for path_str in brief_files:
        p = Path(path_str)
        campaign_id = p.stem
        content = p.read_text(encoding="utf-8")
        rows.append((campaign_id, p.name, content))

    source_count = len(rows)
    insert_sql = (
        "INSERT INTO campaign_briefs (campaign_id, filename, content) "
        "VALUES %s ON CONFLICT (campaign_id) DO NOTHING"
    )
    with pg_conn.cursor() as pg_cur:
        execute_values(pg_cur, insert_sql, rows, page_size=100)
        pg_cur.execute("SELECT COUNT(*) FROM campaign_briefs")
        pg_count = pg_cur.fetchone()[0]
    pg_conn.commit()
    return source_count, pg_count


def run_migration(reset: bool = False) -> None:
    """Run full migration and verify row counts."""
    conn: Optional[psycopg2.extensions.connection] = None
    try:
        conn = get_pg_connection()
        apply_schema(conn)
        if reset:
            reset_tables(conn)

        mismatches = []
        for sqlite_file, table_name in SQLITE_TABLES:
            src_cnt, pg_cnt = migrate_sqlite_table(conn, sqlite_file, table_name)
            status = "OK" if src_cnt == pg_cnt else "MISMATCH"
            print(f"[{status}] {table_name}: source={src_cnt}, postgres={pg_cnt}")
            if src_cnt != pg_cnt:
                mismatches.append((table_name, src_cnt, pg_cnt))

        src_cnt, pg_cnt = migrate_marketing_requests(conn)
        status = "OK" if src_cnt == pg_cnt else "MISMATCH"
        print(f"[{status}] marketing_requests: source={src_cnt}, postgres={pg_cnt}")
        if src_cnt != pg_cnt:
            mismatches.append(("marketing_requests", src_cnt, pg_cnt))

        src_cnt, pg_cnt = migrate_campaign_briefs(conn)
        status = "OK" if src_cnt == pg_cnt else "MISMATCH"
        print(f"[{status}] campaign_briefs: source={src_cnt}, postgres={pg_cnt}")
        if src_cnt != pg_cnt:
            mismatches.append(("campaign_briefs", src_cnt, pg_cnt))

        if mismatches:
            raise RuntimeError(f"Row count mismatches detected: {mismatches}")
        print("All tables migrated and verified successfully.")
    finally:
        if conn is not None:
            conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate dataset to PostgreSQL.")
    parser.add_argument("--reset", action="store_true", help="Truncate tables before migrating.")
    args = parser.parse_args()
    run_migration(reset=args.reset)


if __name__ == "__main__":
    main()
