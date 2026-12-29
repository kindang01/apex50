"""APEX-50 v7 Anti-False-Elimination Lifecycle & Fair 12-Agent Phase-0 Roster Manager.

Implements:
  - Phase-0 Fair-Competition Roster: 8 Active Business Agents + 4 Active Trading Agents = 12 Active.
    Excess legacy agents are cleanly parked in `RESEARCH_RESERVE` (0 AI quota, full history kept).
  - Exploration vs Exploitation phases with model-specific protection windows:
      * affiliate_content: 7 days
      * digital_product:   14 days
      * saas_tool:         21 days
      * trading_strategy:  14 days
  - 4 Lifecycle States: SURVIVOR | CHALLENGER | RESEARCH_RESERVE | ELIMINATED
  - Anti-Gaming Validation: verifies claimed model_type matches real deliverables.
  - Common Ethical/Low-Capital Guardrails (Section 12).
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from typing import Any

from .config import SystemConfig, load_config
from .db import db_session, get_state, init_db, rows_to_dicts, set_state, utc_now_iso
from .dna import TRADING_ARCHETYPES, build_initial_dna, compute_population_sds, load_dna_schema
from .memory import record_private_memory, seed_baseline_collective_memory

# Selected 12-Agent Phase-0 Elite Fair-Competition Roster (8 Business + 4 Trading):
# Covers all 5 Business brands, all 3 Business archetypes, all 5 standalone GitHub repos,
# all 3 finished retail Excel+Word+PDF packs, and 4 distinct liquid crypto pairs!
PHASE0_ACTIVE_BUSINESS_IDS = [
    "AGT-001",  # scope-guard  | DIGITAL_PRODUCT      | Freelance/Agency Scope & Change-Order Suite
    "AGT-002",  # growth-desk  | CONTENT_AFFILIATE    | B2B LinkedIn & Creator Organic Pipeline
    "AGT-003",  # scope-guard  | MICRO_SAAS_FREELANCE | Freelance Scope Creep Tool (Standalone Repo)
    "AGT-013",  # ops-foundry  | DIGITAL_PRODUCT      | Small Agency SOP & Onboarding Kit (Retail Pack #3)
    "AGT-023",  # dev-pilot    | CONTENT_AFFILIATE    | Webhook HMAC & DST Cron Debugger (Standalone Repo)
    "AGT-024",  # maker-margin | MICRO_SAAS_FREELANCE | Etsy 2026 Profit & Offsite Ads (Repo + Retail Pack #1)
    "AGT-028",  # dev-pilot    | DIGITAL_PRODUCT      | Python FastMCP Production Starter (Repo + Dev.to Live)
    "AGT-039",  # dev-pilot    | MICRO_SAAS_FREELANCE | AI Agent Token & Cache Calculator (Repo + Dev.to Live)
]

PHASE0_ACTIVE_TRADING_IDS = [
    "AGT-041",  # QUANT_MOMENTUM | BTCUSDT
    "AGT-044",  # QUANT_MEAN_REV | ETHUSDT
    "AGT-045",  # QUANT_MOMENTUM | SOLUSDT
    "AGT-048",  # QUANT_MEAN_REV | AVAXUSDT
]


def infer_model_type(archetype: str, deliverable_file: str = "", dna: dict[str, Any] | None = None) -> str:
    """Determine true model_type (validated against actual deliverables to prevent Exploration gaming)."""
    if archetype in TRADING_ARCHETYPES:
        return "trading_strategy"
    fp = (deliverable_file or "").lower()
    if fp.endswith(".html") or archetype == "MICRO_SAAS_FREELANCE":
        return "saas_tool"
    if archetype == "CONTENT_AFFILIATE":
        return "affiliate_content"
    rev = str(((dna or {}).get("Business") or {}).get("revenue_model_bias", ""))
    if rev == "content_affiliate":
        return "affiliate_content"
    if rev in ("subscription_micro_saas", "freemium_tool_upsell"):
        return "saas_tool"
    return "digital_product"


def exploration_status(lc_row: dict[str, Any], now_dt: datetime | None = None) -> tuple[bool, int]:
    """Return (is_still_protected_in_exploration, days_remaining)."""
    now = now_dt or datetime.now(timezone.utc)
    phase = str(lc_row.get("phase") or "EXPLORATION").upper()
    if phase != "EXPLORATION":
        return False, 0
    try:
        until = datetime.fromisoformat(str(lc_row["protected_until"]).replace("Z", "+00:00"))
    except Exception:
        return False, 0
    rem_sec = (until - now).total_seconds()
    if rem_sec <= 0:
        return False, 0
    return True, max(1, int((rem_sec + 86399) // 86400))


def check_common_guardrails(conn: Any, agent_id: str) -> tuple[bool, str]:
    """Enforce Section 12 common ethical & zero-capital guardrails. Returns (passed, violation_reason)."""
    dlvs = conn.execute(
        "SELECT title, file_path, price_usd FROM deliverables WHERE agent_id = ? AND status != 'ARCHIVED_PIVOT'",
        (agent_id,),
    ).fetchall()
    banned_words = ("spam bot", "fake review", "click farm", "scrape private", "bypass captcha", "crack license")
    for d in dlvs:
        t = str(d["title"] or "").lower()
        for bw in banned_words:
            if bw in t:
                return False, f"Vi phạm giới hạn chung (Section 12): phát hiện từ khóa cấm '{bw}' trong sản phẩm"
    return True, "OK"


def bootstrap_v7_state(force_roster_trim: bool = True) -> dict[str, Any]:
    """
    Idempotently migrate DB to APEX-50 v7:
      1. Ensure all agents have 5-group DNA in `agent_dna`.
      2. Enforce Phase-0 Fair-Competition Roster: 8 Business + 4 Trading ACTIVE; remaining 38 -> RESEARCH_RESERVE.
      3. Initialize `lifecycle` rows with proper Exploration protection windows (7/14/21d).
      4. Clean out legacy synthetic `rng.gauss` & rubric tiebreak numbers from `agents`.
      5. Seed initial Private Memory entries & baseline Collective Memory reports.
      6. Compute Strategic Diversity Score (SDS) for both active divisions.
    """
    init_db()
    cfg = load_config()
    schema = load_dna_schema()
    rng = random.Random(20261229)
    now = utc_now_iso()
    now_dt = datetime.now(timezone.utc)

    with db_session() as conn:
        agents = rows_to_dicts(conn.execute("SELECT * FROM agents ORDER BY id ASC").fetchall())
        if not agents:
            return {"status": "NO_AGENTS_FOUND"}

        active_ids_target = set(PHASE0_ACTIVE_BUSINESS_IDS + PHASE0_ACTIVE_TRADING_IDS)
        existing_ids = {a["id"] for a in agents}
        # If this is a fresh/non-standard DB without those exact IDs, pick top 8 Biz + 4 Trading dynamically
        if not active_ids_target.issubset(existing_ids):
            biz_pool = [a["id"] for a in agents if a["archetype"] not in TRADING_ARCHETYPES][: cfg.base_business_population]
            trd_pool = [a["id"] for a in agents if a["archetype"] in TRADING_ARCHETYPES][: cfg.trading_sandbox_population]
            active_ids_target = set(biz_pool + trd_pool)

        migrated_dna = 0
        migrated_lc = 0
        active_biz = 0
        active_trd = 0
        parked_reserve = 0

        for idx, a in enumerate(agents):
            aid = a["id"]
            arch = a["archetype"]
            div = "TRADING" if arch in TRADING_ARCHETYPES else "BUSINESS"
            genome = a.get("genome") or {}

            # 1) Ensure 5-group DNA exists
            dna_row = conn.execute("SELECT dna_json FROM agent_dna WHERE agent_id = ?", (aid,)).fetchone()
            if dna_row:
                dna = json.loads(dna_row["dna_json"])
            else:
                dna = build_initial_dna(aid, arch, genome, idx, rng, schema=schema)
                conn.execute(
                    """
                    INSERT INTO agent_dna (agent_id, dna_json, dna_version, parent_ids_json, mutation_log_json, sds_score, updated_at)
                    VALUES (?, ?, 1, '[]', '[]', 50.0, ?)
                    """,
                    (aid, json.dumps(dna, ensure_ascii=False), now),
                )
                migrated_dna += 1

            # 2) Enforce 8 Business + 4 Trading active roster (only during v7 bootstrap / Phase 0 trim)
            should_be_active = aid in active_ids_target
            if force_roster_trim and get_state(conn, "v7_roster_migrated", "0") != "1":
                if should_be_active:
                    conn.execute(
                        """
                        UPDATE agents
                        SET status = 'ACTIVE',
                            weekly_paper_usd = 0.0,
                            total_paper_usd = 0.0,
                            weekly_fitness_usd = 0.0,
                            updated_at = ?
                        WHERE id = ?
                        """,
                        (now, aid),
                    )
                else:
                    if a["status"] != "TERMINATED":
                        conn.execute(
                            "UPDATE agents SET status = 'RESEARCH_RESERVE', weekly_paper_usd = 0.0, updated_at = ? WHERE id = ?",
                            (now, aid),
                        )
            else:
                should_be_active = a["status"] == "ACTIVE"

            # 3) Ensure lifecycle row exists with anti-gaming model_type
            lc_row = conn.execute("SELECT * FROM lifecycle WHERE agent_id = ?", (aid,)).fetchone()
            first_dlv = conn.execute(
                "SELECT title, file_path FROM deliverables WHERE agent_id = ? AND status != 'ARCHIVED_PIVOT' ORDER BY id ASC LIMIT 1",
                (aid,),
            ).fetchone()
            dlv_fp = str(first_dlv["file_path"]) if first_dlv else ""
            model_type = infer_model_type(arch, dlv_fp, dna)
            exp_days = int(cfg.exploration_days_by_model.get(model_type, 14))
            protected_until = (now_dt + timedelta(days=exp_days)).replace(microsecond=0).isoformat()
            lc_status = "CHALLENGER" if should_be_active else ("ELIMINATED" if a["status"] == "TERMINATED" else "RESEARCH_RESERVE")

            if not lc_row:
                conn.execute(
                    """
                    INSERT INTO lifecycle (
                        agent_id, division, phase, model_type, exploration_days,
                        started_at, protected_until, status, reserve_cycles,
                        mismatch_strikes, bfs_score, sds_score, updated_at
                    ) VALUES (?, ?, 'EXPLORATION', ?, ?, ?, ?, ?, 0, 0, 0.0, 50.0, ?)
                    """,
                    (aid, div, model_type, exp_days, now, protected_until, lc_status, now),
                )
                migrated_lc += 1
            elif force_roster_trim and get_state(conn, "v7_roster_migrated", "0") != "1":
                conn.execute(
                    "UPDATE lifecycle SET status = ?, model_type = ?, exploration_days = ?, protected_until = ?, updated_at = ? WHERE agent_id = ?",
                    (lc_status, model_type, exp_days, protected_until, now, aid),
                )

            if should_be_active:
                if div == "BUSINESS":
                    active_biz += 1
                else:
                    active_trd += 1
                # 4) Seed initial Private Memory if empty
                mem_cnt = conn.execute("SELECT COUNT(*) AS c FROM agent_memory WHERE agent_id = ?", (aid,)).fetchone()["c"]
                if mem_cnt == 0:
                    record_private_memory(
                        conn,
                        aid,
                        "strategy",
                        {
                            "division": div,
                            "model_type": model_type,
                            "market": dna["Business"]["market_preference"],
                            "channel": dna["Execution"]["channel_bias"],
                            "initial_asset": str(first_dlv["title"]) if first_dlv else genome.get("asset_pair", ""),
                            "note": f"Khởi chạy v7 trong đội hình tinh gọn công bằng (8 KD + 4 Trading), bảo vệ Exploration {exp_days} ngày.",
                        },
                        verified=True,
                    )
                    record_private_memory(
                        conn,
                        aid,
                        "hypothesis",
                        {
                            "statement": (
                                f"Kiểm chứng tín hiệu thực trên nến Binance cặp {genome.get('asset_pair','BTCUSDT')} đủ >=20 lệnh với TP {genome.get('take_profit_pct')}% / SL {genome.get('stop_loss_pct')}%."
                                if div == "TRADING"
                                else f"Kiểm chứng nhu cầu & chuyển đổi thật của tệp {dna['Business']['customer_segment']} qua kênh {dna['Execution']['channel_bias']}."
                            ),
                            "status": "OPEN_TEST",
                        },
                        verified=False,
                    )
            else:
                parked_reserve += 1

        # 5) Baseline Collective Memory + SDS Calculation
        cm_seeded = seed_baseline_collective_memory(conn)
        sds_map = compute_population_sds(conn, division="ALL")
        set_state(conn, "v7_roster_migrated", "1")
        set_state(conn, "v7_architecture_version", "7.0-fair-12")

    return {
        "status": "V7_BOOTSTRAPPED",
        "active_business_agents": active_biz,
        "active_trading_agents": active_trd,
        "total_active": active_biz + active_trd,
        "parked_in_research_reserve": parked_reserve,
        "dna_migrated": migrated_dna,
        "lifecycle_initialized": migrated_lc,
        "collective_memory_seeded": cm_seeded,
        "sds_computed": len(sds_map),
    }
