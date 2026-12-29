"""SQLite persistence layer for APEX-50 v2.0 (Phase-0 Traffic + Real Sales + 24/7 Publishing)."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator

from .config import DB_PATH, ensure_directories


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS agents (
    id TEXT PRIMARY KEY,
    codename TEXT NOT NULL,
    archetype TEXT NOT NULL,
    generation INTEGER NOT NULL DEFAULT 1,
    parent_id TEXT,
    root_ancestor_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    created_week INTEGER NOT NULL DEFAULT 1,
    terminated_week INTEGER,
    cause_of_death TEXT,
    weeks_survived INTEGER NOT NULL DEFAULT 0,
    reproduction_count INTEGER NOT NULL DEFAULT 0,
    total_descendants INTEGER NOT NULL DEFAULT 0,
    reproduction_index REAL NOT NULL DEFAULT 0.0,
    weekly_real_usd REAL NOT NULL DEFAULT 0.0,
    weekly_paper_usd REAL NOT NULL DEFAULT 0.0,
    weekly_traffic INTEGER NOT NULL DEFAULT 0,
    weekly_orders INTEGER NOT NULL DEFAULT 0,
    weekly_outbound_clicks INTEGER NOT NULL DEFAULT 0,
    weekly_fitness_usd REAL NOT NULL DEFAULT 0.0,
    total_real_usd REAL NOT NULL DEFAULT 0.0,
    total_paper_usd REAL NOT NULL DEFAULT 0.0,
    total_traffic INTEGER NOT NULL DEFAULT 0,
    total_orders INTEGER NOT NULL DEFAULT 0,
    published_pages_count INTEGER NOT NULL DEFAULT 0,
    last_rank INTEGER,
    genome_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_number INTEGER NOT NULL,
    day_index INTEGER NOT NULL,
    run_date TEXT NOT NULL,
    market_source TEXT NOT NULL,
    market_snapshot_json TEXT NOT NULL,
    total_real_usd REAL NOT NULL DEFAULT 0.0,
    total_paper_usd REAL NOT NULL DEFAULT 0.0,
    total_traffic INTEGER NOT NULL DEFAULT 0,
    total_orders INTEGER NOT NULL DEFAULT 0,
    assets_created INTEGER NOT NULL DEFAULT 0,
    summary_text TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_daily_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    daily_run_id INTEGER NOT NULL,
    week_number INTEGER NOT NULL,
    agent_id TEXT NOT NULL,
    archetype TEXT NOT NULL,
    real_usd REAL NOT NULL DEFAULT 0.0,
    paper_usd REAL NOT NULL DEFAULT 0.0,
    traffic_delta INTEGER NOT NULL DEFAULT 0,
    orders_delta INTEGER NOT NULL DEFAULT 0,
    action_summary TEXT NOT NULL,
    metrics_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(daily_run_id) REFERENCES daily_runs(id)
);

CREATE TABLE IF NOT EXISTS deliverables (
    id TEXT PRIMARY KEY,
    week_number INTEGER NOT NULL,
    agent_id TEXT NOT NULL,
    archetype TEXT NOT NULL,
    title TEXT NOT NULL,
    channel TEXT NOT NULL,
    file_path TEXT NOT NULL,
    public_url TEXT NOT NULL DEFAULT '',
    download_path TEXT NOT NULL DEFAULT '',
    slug TEXT NOT NULL DEFAULT '',
    price_usd REAL NOT NULL DEFAULT 0.0,
    quality_score REAL NOT NULL DEFAULT 0.0,
    estimated_paper_usd REAL NOT NULL DEFAULT 0.0,
    verified_real_usd REAL NOT NULL DEFAULT 0.0,
    traffic_count INTEGER NOT NULL DEFAULT 0,
    orders_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'DEPLOYED_LOCAL',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS external_sync_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id TEXT UNIQUE NOT NULL,
    provider TEXT NOT NULL,
    event_type TEXT NOT NULL,
    agent_id TEXT,
    amount_usd REAL NOT NULL DEFAULT 0.0,
    traffic_count INTEGER NOT NULL DEFAULT 0,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS publish_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_number INTEGER NOT NULL,
    provider TEXT NOT NULL,
    target_ref TEXT NOT NULL,
    status TEXT NOT NULL,
    detail TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weekly_cycles (
    week_number INTEGER PRIMARY KEY,
    selection_mode TEXT NOT NULL,
    cull_ratio REAL NOT NULL,
    elite_clone_ratio REAL NOT NULL,
    min_weekly_target_usd REAL NOT NULL DEFAULT 0.0,
    total_real_usd REAL NOT NULL DEFAULT 0.0,
    total_paper_usd REAL NOT NULL DEFAULT 0.0,
    total_traffic INTEGER NOT NULL DEFAULT 0,
    total_orders INTEGER NOT NULL DEFAULT 0,
    total_fitness_usd REAL NOT NULL DEFAULT 0.0,
    avg_agent_usd REAL NOT NULL DEFAULT 0.0,
    median_agent_usd REAL NOT NULL DEFAULT 0.0,
    cutoff_usd REAL NOT NULL DEFAULT 0.0,
    killed_count INTEGER NOT NULL DEFAULT 0,
    survived_count INTEGER NOT NULL DEFAULT 0,
    spawned_count INTEGER NOT NULL DEFAULT 0,
    active_after_count INTEGER NOT NULL DEFAULT 50,
    reinvest_70_real_usd REAL NOT NULL DEFAULT 0.0,
    owner_30_real_usd REAL NOT NULL DEFAULT 0.0,
    reinvest_70_paper_usd REAL NOT NULL DEFAULT 0.0,
    owner_30_paper_usd REAL NOT NULL DEFAULT 0.0,
    winning_archetype TEXT NOT NULL,
    top_agent_id TEXT,
    top_reproducer_id TEXT,
    ai_strategist_memo TEXT,
    report_path TEXT,
    executed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weekly_agent_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_number INTEGER NOT NULL,
    agent_id TEXT NOT NULL,
    codename TEXT NOT NULL,
    archetype TEXT NOT NULL,
    generation INTEGER NOT NULL,
    rank INTEGER NOT NULL,
    weekly_real_usd REAL NOT NULL DEFAULT 0.0,
    weekly_paper_usd REAL NOT NULL DEFAULT 0.0,
    weekly_traffic INTEGER NOT NULL DEFAULT 0,
    weekly_orders INTEGER NOT NULL DEFAULT 0,
    weekly_fitness_usd REAL NOT NULL DEFAULT 0.0,
    outcome TEXT NOT NULL,
    clones_produced INTEGER NOT NULL DEFAULT 0,
    cause_of_death TEXT,
    genome_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weekly_strategy_stats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_number INTEGER NOT NULL,
    archetype TEXT NOT NULL,
    agent_count_before INTEGER NOT NULL,
    agent_count_after INTEGER NOT NULL,
    market_share_after_pct REAL NOT NULL,
    total_real_usd REAL NOT NULL DEFAULT 0.0,
    total_paper_usd REAL NOT NULL DEFAULT 0.0,
    total_traffic INTEGER NOT NULL DEFAULT 0,
    total_orders INTEGER NOT NULL DEFAULT 0,
    avg_fitness_usd REAL NOT NULL DEFAULT 0.0,
    survival_rate_pct REAL NOT NULL DEFAULT 0.0,
    killed_count INTEGER NOT NULL DEFAULT 0,
    spawned_count INTEGER NOT NULL DEFAULT 0,
    wow_delta_pct REAL NOT NULL DEFAULT 0.0,
    effectiveness_score REAL NOT NULL DEFAULT 0.0
);

CREATE TABLE IF NOT EXISTS mutation_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_number INTEGER NOT NULL,
    parent_id TEXT NOT NULL,
    child_id TEXT NOT NULL,
    parent_archetype TEXT NOT NULL,
    child_archetype TEXT NOT NULL,
    parent_weekly_usd REAL NOT NULL DEFAULT 0.0,
    child_first_week_usd REAL,
    mutation_delta_usd REAL,
    mutations_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS treasury_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_number INTEGER NOT NULL,
    ledger_type TEXT NOT NULL,
    source_type TEXT NOT NULL,
    agent_id TEXT,
    channel TEXT,
    gross_usd REAL NOT NULL,
    reinvest_usd REAL NOT NULL,
    owner_usd REAL NOT NULL,
    note TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS owner_directives (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    command_text TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'STRATEGY',
    status TEXT NOT NULL DEFAULT 'PENDING',
    response_note TEXT,
    created_at TEXT NOT NULL,
    applied_at TEXT
);

CREATE TABLE IF NOT EXISTS system_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- =====================================================================
-- APEX-50 v7 TABLES (Evolution Controller, 4 Supervisors, 5-Group DNA,
-- 2-Tier Memory, Exploration/Exploitation Lifecycle, Real-Candle Trades)
-- =====================================================================

CREATE TABLE IF NOT EXISTS agent_dna (
    agent_id TEXT PRIMARY KEY,
    dna_json TEXT NOT NULL,
    dna_version INTEGER NOT NULL DEFAULT 1,
    parent_ids_json TEXT NOT NULL DEFAULT '[]',
    mutation_log_json TEXT NOT NULL DEFAULT '[]',
    sds_score REAL NOT NULL DEFAULT 0.0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_memory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    content_json TEXT NOT NULL,
    verified INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS collective_memory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,
    market TEXT NOT NULL,
    channel TEXT NOT NULL,
    model TEXT NOT NULL,
    evidence_json TEXT NOT NULL DEFAULT '{}',
    verified INTEGER NOT NULL DEFAULT 0,
    confidence TEXT NOT NULL DEFAULT 'PROVISIONAL',
    result TEXT NOT NULL DEFAULT 'NEUTRAL',
    lesson TEXT NOT NULL,
    source_agent TEXT,
    level INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS war_room_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_number INTEGER NOT NULL,
    agent_id TEXT NOT NULL,
    division TEXT NOT NULL,
    q1_tried TEXT NOT NULL DEFAULT '',
    q2_spent TEXT NOT NULL DEFAULT '',
    q3_claimed_usd REAL NOT NULL DEFAULT 0.0,
    q4_learned TEXT NOT NULL DEFAULT '',
    q5_pivoted TEXT NOT NULL DEFAULT '',
    q6_next_experiment TEXT NOT NULL DEFAULT '',
    q7_survival_case TEXT NOT NULL DEFAULT '',
    ai_authored INTEGER NOT NULL DEFAULT 0,
    judge_status TEXT NOT NULL DEFAULT 'PENDING',
    critic_notes TEXT NOT NULL DEFAULT '',
    bfs_score REAL NOT NULL DEFAULT 0.0,
    bfs_breakdown_json TEXT NOT NULL DEFAULT '{}',
    sds_score REAL NOT NULL DEFAULT 0.0,
    created_at TEXT NOT NULL,
    UNIQUE(week_number, agent_id)
);

CREATE TABLE IF NOT EXISTS verifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_number INTEGER NOT NULL,
    agent_id TEXT NOT NULL,
    division TEXT NOT NULL,
    metric_name TEXT NOT NULL,
    source TEXT NOT NULL,
    claimed_value REAL NOT NULL DEFAULT 0.0,
    verified_value REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lifecycle (
    agent_id TEXT PRIMARY KEY,
    division TEXT NOT NULL,
    phase TEXT NOT NULL DEFAULT 'EXPLORATION',
    model_type TEXT NOT NULL DEFAULT 'digital_product',
    exploration_days INTEGER NOT NULL DEFAULT 14,
    started_at TEXT NOT NULL,
    protected_until TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'CHALLENGER',
    reserve_cycles INTEGER NOT NULL DEFAULT 0,
    mismatch_strikes INTEGER NOT NULL DEFAULT 0,
    bfs_score REAL NOT NULL DEFAULT 0.0,
    sds_score REAL NOT NULL DEFAULT 0.0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS budget_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_number INTEGER NOT NULL,
    bucket TEXT NOT NULL,
    agent_id TEXT,
    ai_turns_allocated INTEGER NOT NULL DEFAULT 0,
    ai_turns_used INTEGER NOT NULL DEFAULT 0,
    usd_allocated REAL NOT NULL DEFAULT 0.0,
    usd_spent REAL NOT NULL DEFAULT 0.0,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS paper_trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    pair TEXT NOT NULL,
    side TEXT NOT NULL,
    strategy_rule TEXT NOT NULL,
    notional_usd REAL NOT NULL DEFAULT 650.0,
    entry_ts TEXT NOT NULL,
    entry_price REAL NOT NULL,
    tp REAL NOT NULL,
    sl REAL NOT NULL,
    max_hold_hours INTEGER NOT NULL DEFAULT 72,
    exit_ts TEXT,
    exit_price REAL,
    exit_reason TEXT,
    fee_usd REAL NOT NULL DEFAULT 0.0,
    pnl_usd REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'OPEN',
    market_source TEXT NOT NULL DEFAULT 'LIVE_BINANCE',
    verified_candle_ts TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_agents_status ON agents(status);
CREATE INDEX IF NOT EXISTS idx_agents_archetype ON agents(archetype);
CREATE INDEX IF NOT EXISTS idx_snapshots_week ON weekly_agent_snapshots(week_number);
CREATE INDEX IF NOT EXISTS idx_strategy_week ON weekly_strategy_stats(week_number);
CREATE INDEX IF NOT EXISTS idx_mutations_week ON mutation_logs(week_number);
CREATE INDEX IF NOT EXISTS idx_deliverables_week ON deliverables(week_number);
CREATE INDEX IF NOT EXISTS idx_treasury_type ON treasury_ledger(ledger_type);
CREATE INDEX IF NOT EXISTS idx_publish_logs_time ON publish_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_agent_memory_agent ON agent_memory(agent_id, created_at);
CREATE INDEX IF NOT EXISTS idx_collective_memory_level ON collective_memory(level, verified);
CREATE INDEX IF NOT EXISTS idx_verifications_week ON verifications(week_number, division, status);
CREATE INDEX IF NOT EXISTS idx_lifecycle_status ON lifecycle(division, status);
CREATE INDEX IF NOT EXISTS idx_paper_trades_agent ON paper_trades(agent_id, status);
CREATE INDEX IF NOT EXISTS idx_budget_week ON budget_ledger(week_number, bucket);
"""

MIGRATIONS: list[tuple[str, str, str]] = [
    ("agents", "weekly_traffic", "INTEGER NOT NULL DEFAULT 0"),
    ("agents", "weekly_orders", "INTEGER NOT NULL DEFAULT 0"),
    ("agents", "weekly_outbound_clicks", "INTEGER NOT NULL DEFAULT 0"),
    ("agents", "total_traffic", "INTEGER NOT NULL DEFAULT 0"),
    ("agents", "total_orders", "INTEGER NOT NULL DEFAULT 0"),
    ("agents", "published_pages_count", "INTEGER NOT NULL DEFAULT 0"),
    ("daily_runs", "total_traffic", "INTEGER NOT NULL DEFAULT 0"),
    ("daily_runs", "total_orders", "INTEGER NOT NULL DEFAULT 0"),
    ("agent_daily_logs", "traffic_delta", "INTEGER NOT NULL DEFAULT 0"),
    ("agent_daily_logs", "orders_delta", "INTEGER NOT NULL DEFAULT 0"),
    ("deliverables", "public_url", "TEXT NOT NULL DEFAULT ''"),
    ("deliverables", "download_path", "TEXT NOT NULL DEFAULT ''"),
    ("deliverables", "slug", "TEXT NOT NULL DEFAULT ''"),
    ("deliverables", "traffic_count", "INTEGER NOT NULL DEFAULT 0"),
    ("deliverables", "orders_count", "INTEGER NOT NULL DEFAULT 0"),
    ("weekly_cycles", "total_traffic", "INTEGER NOT NULL DEFAULT 0"),
    ("weekly_cycles", "total_orders", "INTEGER NOT NULL DEFAULT 0"),
    ("weekly_agent_snapshots", "weekly_traffic", "INTEGER NOT NULL DEFAULT 0"),
    ("weekly_agent_snapshots", "weekly_orders", "INTEGER NOT NULL DEFAULT 0"),
    ("weekly_strategy_stats", "total_traffic", "INTEGER NOT NULL DEFAULT 0"),
    ("weekly_strategy_stats", "total_orders", "INTEGER NOT NULL DEFAULT 0"),
]


def get_connection() -> sqlite3.Connection:
    ensure_directories()
    conn = sqlite3.connect(str(DB_PATH), timeout=30.0)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _apply_migrations(conn: sqlite3.Connection) -> None:
    for table, col, col_def in MIGRATIONS:
        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        if col not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")


def init_db() -> None:
    with db_session() as conn:
        conn.executescript(SCHEMA_SQL)
        _apply_migrations(conn)
        now = utc_now_iso()
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        defaults = {
            "current_week": "1",
            "next_agent_seq": "1",
            "initialized": "0",
            "phase0_start_date": today,
            "last_daily_run_at": "",
            "last_evolution_at": "",
            "last_site_build_at": "",
            "last_sync_at": "",
            "last_publish_at": "",
        }
        for k, v in defaults.items():
            conn.execute(
                "INSERT OR IGNORE INTO system_state(key, value, updated_at) VALUES (?, ?, ?)",
                (k, v, now),
            )


def get_state(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM system_state WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_state(conn: sqlite3.Connection, key: str, value: Any) -> None:
    conn.execute(
        """
        INSERT INTO system_state(key, value, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
        """,
        (key, str(value), utc_now_iso()),
    )


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        for k in list(item.keys()):
            if k.endswith("_json") and isinstance(item[k], str):
                try:
                    item[k[:-5]] = json.loads(item[k])
                except json.JSONDecodeError:
                    item[k[:-5]] = {}
        result.append(item)
    return result
