"""APEX-50 v7 Evolution Controller — Central Brain & Weekly Agent War Room.

Responsibilities:
  1. System-Level Budget & Fair AI Quota Allocation (Equal Exploration quota across all 8 Business Agents).
  2. Brief Assignment (5-group DNA + <=600-word self Private Memory + Level 1/2 Collective Memory).
  3. Weekly Agent War Room (7-question reports -> Judge -> Critic -> 4-Mechanism Evolution).
  4. 4-Mechanism Evolution (Natural Selection with Exploration Protection + Architectural Mutation +
     3-Parent Proven-Trait Crossover + Novelty Search via SDS).
  5. Collective Memory Inheritance & Level 3 Evolution Intelligence.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import statistics
from datetime import datetime, timedelta, timezone
from typing import Any

from .brands import infer_brand_for_agent
from .config import ARTIFACTS_DIR, SystemConfig, load_config
from .db import db_session, get_state, init_db, rows_to_dicts, set_state, utc_now_iso
from .dna import (
    TRADING_ARCHETYPES,
    compute_population_sds,
    crossover_dna_proven_traits,
    generate_novelty_dna,
    load_dna_schema,
    mutate_dna_architectural,
)
from .genome import ARCHETYPE_LIST, ARCHETYPES, make_codename, mutate_genome
from .lifecycle import (
    bootstrap_v7_state,
    check_common_guardrails,
    exploration_status,
    infer_model_type,
)
from .memory import (
    get_agent_accessible_intelligence,
    get_controller_evolution_intelligence,
    get_private_memory_summary,
    publish_collective_report,
    record_private_memory,
)
from .reporting import export_weekly_report
from .supervisors import run_business_critic, run_business_judge, run_trading_critic, run_trading_judge
from .trading_lab import get_trading_agent_stats

BUSINESS_ARCHETYPES = ["DIGITAL_PRODUCT", "CONTENT_AFFILIATE", "MICRO_SAAS_FREELANCE"]

COMMON_GUARDRAILS = [
    "Khởi đầu với vốn $0 (Phase 0 không chi tiền thật).",
    "Thử nghiệm được trong 7–21 ngày theo đúng mô hình.",
    "Có thị trường và tệp khách hàng xác định; phân phối đúng nền tảng & đúng nơi họ lui tới (Mệnh lệnh #1).",
    "CẤM sản phẩm chung chung (web máy tính nhẩm, playbook chữ, SOP/checklist ChatGPT làm trong 10 giây). BẮT BUỘC tạo sản phẩm Native Drop-In cài/kéo thả chạy thẳng trong phần mềm nghề nghiệp (.jsx After Effects, .cube LUT, .drfx/.setting DaVinci, 24-bit .wav SFX, 4K .mp4 Overlay, Blender .py Add-on, OBS Widget, Chrome/Figma/VS Code plugin) kèm Demo MP4/GIF Trước–Sau và Read Me cài đặt (Mệnh lệnh #4).",
    "Thu tiền thật qua kênh hệ thống (PayPal, USDT 3 mạng, Ko-fi, Gumroad).",
    "Áp dụng bắt buộc kiến trúc Marketing 3 Tầng Phễu (High Funnel TOFU hút traffic đa chợ/video 9:16/Reddit 80-20 → Middle Funnel MOFU mồi Free $0+ & Email nuôi dưỡng → Low Funnel BOFU tối ưu CRO theo khung PIE, giá xâm nhập & Affiliate) kết hợp chọn lọc 2–3 playbook từ config/marketing_skills/ (kostja94/marketing-skills) và gắn UTM đo GoatCounter.",
    "Không spam, không gian lận, không sao chép sản phẩm người khác, không bịa review/số liệu (FTC 16 CFR 465), không vi phạm chính sách nền tảng.",
]


def allocate_weekly_quota(conn: Any, week_number: int, cfg: SystemConfig) -> dict[str, Any]:
    """
    Allocate weekly Google AI Pro turns fairly across active Business agents.
    - Exploration / Fair-Start mode (no Exploitation Survivors yet): EQUAL turns for all 8 Business Agents!
    - Exploitation mode: 45% Survivor / 35% Challenger / 10% Novelty / 10% Critic+Controller,
      while guaranteeing at least 1 turn to every active Challenger.
    - Trading agents use 0 daily AI turns (pure Python 24/7 on real Binance candles).
    """
    existing = conn.execute(
        "SELECT COUNT(*) AS c FROM budget_ledger WHERE week_number = ?",
        (week_number,),
    ).fetchone()["c"]
    if existing > 0:
        rows = rows_to_dicts(conn.execute("SELECT * FROM budget_ledger WHERE week_number = ?", (week_number,)).fetchall())
        return {"status": "ALREADY_ALLOCATED", "week_number": week_number, "entries": rows}

    now = utc_now_iso()
    biz_rows = rows_to_dicts(
        conn.execute(
            """
            SELECT a.id, COALESCE(l.phase, 'EXPLORATION') AS phase, COALESCE(l.status, 'CHALLENGER') AS lc_status,
                   COALESCE(l.sds_score, 50.0) AS sds_score
            FROM agents a
            LEFT JOIN lifecycle l ON l.agent_id = a.id
            WHERE a.status = 'ACTIVE' AND a.archetype NOT IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')
            ORDER BY a.id ASC
            """
        ).fetchall()
    )
    has_exploitation_survivor = any(r["phase"] == "EXPLOITATION" and r["lc_status"] == "SURVIVOR" for r in biz_rows)
    base_turns = max(1, int(cfg.ai_turns_per_business_agent_weekly))
    total_agent_pool = max(len(biz_rows), len(biz_rows) * base_turns)

    allocated_entries: list[dict[str, Any]] = []
    if not has_exploitation_survivor:
        # 100% FAIR-START EQUAL QUOTA: every active Business agent competes head-to-head on equal footing!
        for r in biz_rows:
            bucket = "FAIR_EXPLORATION"
            conn.execute(
                """
                INSERT INTO budget_ledger (week_number, bucket, agent_id, ai_turns_allocated, ai_turns_used, usd_allocated, usd_spent, note, created_at)
                VALUES (?, ?, ?, ?, 0, 0.0, 0.0, ?, ?)
                """,
                (week_number, bucket, r["id"], base_turns, f"Cấp công bằng {base_turns} lượt AI/tuần trong Exploration", now),
            )
            allocated_entries.append({"agent_id": r["id"], "bucket": bucket, "turns": base_turns})
    else:
        # Exploitation weighted budget (45% Survivor / 35% Challenger / 10% Novelty)
        highest_sds_id = max(biz_rows, key=lambda x: float(x["sds_score"]))["id"] if biz_rows else None
        for r in biz_rows:
            if r["lc_status"] == "SURVIVOR":
                bucket, turns = "SURVIVOR", max(2, int(round(base_turns * 1.4)))
            elif r["id"] == highest_sds_id:
                bucket, turns = "NOVELTY", max(1, base_turns)
            else:
                bucket, turns = "CHALLENGER", max(1, base_turns)
            conn.execute(
                """
                INSERT INTO budget_ledger (week_number, bucket, agent_id, ai_turns_allocated, ai_turns_used, usd_allocated, usd_spent, note, created_at)
                VALUES (?, ?, ?, ?, 0, 0.0, 0.0, ?, ?)
                """,
                (week_number, bucket, r["id"], turns, f"Phân bổ theo trạng thái {bucket}", now),
            )
            allocated_entries.append({"agent_id": r["id"], "bucket": bucket, "turns": turns})

    # Shared weekly Critic + Controller analysis turns (2 turns total = 1 Business Critic + 1 Trading Critic/Controller)
    conn.execute(
        """
        INSERT INTO budget_ledger (week_number, bucket, agent_id, ai_turns_allocated, ai_turns_used, usd_allocated, usd_spent, note, created_at)
        VALUES (?, 'SUPERVISOR_CRITIC_CONTROLLER', NULL, 2, 0, 0.0, 0.0, '1 phiên Critic KD + 1 phiên Critic Trading/Controller mỗi tuần', ?)
        """,
        (week_number, now),
    )

    return {
        "status": "ALLOCATED",
        "week_number": week_number,
        "mode": "FAIR_EXPLORATION_EQUAL" if not has_exploitation_survivor else "EXPLOITATION_WEIGHTED",
        "total_business_turns": sum(e["turns"] for e in allocated_entries),
        "supervisor_turns": 2,
        "entries": allocated_entries,
    }


def consume_ai_turn(conn: Any, week_number: int, agent_id: str, note: str = "") -> None:
    row = conn.execute(
        "SELECT id, ai_turns_used FROM budget_ledger WHERE week_number = ? AND agent_id = ? ORDER BY id DESC LIMIT 1",
        (week_number, agent_id),
    ).fetchone()
    if row:
        conn.execute(
            "UPDATE budget_ledger SET ai_turns_used = ai_turns_used + 1, note = CASE WHEN ? != '' THEN ? ELSE note END WHERE id = ?",
            (note, note[:200], row["id"]),
        )
    else:
        conn.execute(
            "INSERT INTO budget_ledger (week_number, bucket, agent_id, ai_turns_allocated, ai_turns_used, usd_allocated, usd_spent, note, created_at) VALUES (?, 'AD_HOC', ?, 2, 1, 0.0, 0.0, ?, ?)",
            (week_number, agent_id, note[:200] or "Lượt AI phát sinh", utc_now_iso()),
        )


def build_agent_briefs_v7(limit: int = 2) -> dict[str, Any]:
    """
    Evolution Controller Brief Distributor (Section 3, 5, 6, 9):
      - Selects next active Business agents with fewest AI turns used this week (100% fair rotation among the 8!).
      - Packages: 5-group DNA + <=600-word self Private Memory + Level 1/2 Collective Memory + Guardrails + War Room prompt.
      - NEVER leaks peer Private Memory or Level 3 Controller Intelligence!
    """
    init_db()
    cfg = load_config()
    for sub in ("ai_products", "ai_tools", "marketing"):
        (ARTIFACTS_DIR / sub).mkdir(parents=True, exist_ok=True)

    with db_session() as conn:
        if get_state(conn, "v7_roster_migrated", "0") != "1":
            pass
    if get_v7_migrated_flag() != "1":
        bootstrap_v7_state(force_roster_trim=True)

    with db_session() as conn:
        week = int(get_state(conn, "current_week", "1"))
        allocate_weekly_quota(conn, week, cfg)

        rows = rows_to_dicts(
            conn.execute(
                """
                SELECT a.*, l.phase, l.model_type, l.exploration_days, l.protected_until,
                       l.status AS lc_status, l.bfs_score, l.sds_score,
                       d.dna_json, d.dna_version,
                       COALESCE(b.ai_turns_allocated, ?) AS turns_alloc,
                       COALESCE(b.ai_turns_used, 0) AS turns_used
                FROM agents a
                LEFT JOIN lifecycle l ON l.agent_id = a.id
                LEFT JOIN agent_dna d ON d.agent_id = a.id
                LEFT JOIN budget_ledger b ON b.agent_id = a.id AND b.week_number = ?
                WHERE a.status = 'ACTIVE' AND a.archetype NOT IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')
                ORDER BY turns_used ASC, CASE WHEN turns_used < turns_alloc THEN 0 ELSE 1 END ASC, l.bfs_score DESC, a.id ASC
                LIMIT ?
                """,
                (cfg.ai_turns_per_business_agent_weekly, week, limit),
            ).fetchall()
        )

        briefs: list[dict[str, Any]] = []
        now_dt = datetime.now(timezone.utc)
        for a in rows:
            aid = a["id"]
            g = a.get("genome") or {}
            dna = a.get("dna") or {}
            arch = a["archetype"]
            prot, days_rem = exploration_status(a, now_dt)
            priv_mem = get_private_memory_summary(conn, aid, max_words=550)
            coll_intel = get_agent_accessible_intelligence(conn, aid, dna)

            briefs.append({
                "agent_id": aid,
                "codename": a["codename"],
                "archetype": arch,
                "brand_slug": infer_brand_for_agent(a, g),
                "generation": a["generation"],
                "lifecycle": {
                    "status": a.get("lc_status") or "CHALLENGER",
                    "phase": a.get("phase") or "EXPLORATION",
                    "model_type": a.get("model_type") or "digital_product",
                    "protected_in_exploration": prot,
                    "protection_days_remaining": days_rem,
                    "bfs_score": float(a.get("bfs_score") or 0.0),
                    "sds_score": float(a.get("sds_score") or 50.0),
                },
                "quota_this_week": {
                    "allocated_turns": int(a.get("turns_alloc") or cfg.ai_turns_per_business_agent_weekly),
                    "used_turns": int(a.get("turns_used") or 0),
                },
                "dna_5_groups": dna,
                "dna_note": "DNA định hướng xu hướng ra quyết định, KHÔNG khóa cứng mô hình kinh doanh. Bạn được phép đổi thị trường/mô hình khi có bằng chứng thực tế.",
                "private_memory_summary": priv_mem,
                "collective_intelligence_L1_L2": coll_intel,
                "common_guardrails": COMMON_GUARDRAILS,
                "target_dir": str(ARTIFACTS_DIR / ("ai_tools" if arch == "MICRO_SAAS_FREELANCE" else "ai_products")),
                "marketing_dir": str(ARTIFACTS_DIR / "marketing"),
                "war_room_required_7_questions": [
                    "1. Tôi đã thử làm gì?",
                    "2. Tôi đã tiêu tốn bao nhiêu (tiền, lượt AI)?",
                    "3. Tôi đã tạo ra bao nhiêu tiền thực? (Judge sẽ kiểm chứng độc lập)",
                    "4. Tôi học được điều gì?",
                    "5. Tôi đã thay đổi chiến lược như thế nào?",
                    "6. Tôi đề xuất thử nghiệm gì tiếp theo?",
                    "7. Vì sao tôi xứng đáng được tiếp tục tồn tại?",
                ],
            })

    return {
        "week_number": week,
        "engine": "APEX50_V7_EVOLUTION_CONTROLLER_GOOGLE_AI_PRO_ZERO_API_COST",
        "active_roster_design": "8 Business + 4 Trading (12 Active Fair Competition)",
        "briefs": briefs,
    }


def get_v7_migrated_flag() -> str:
    with db_session() as conn:
        return get_state(conn, "v7_roster_migrated", "0")


def submit_war_room_report(
    agent_id: str,
    q1_tried: str,
    q2_spent: str,
    q3_claimed_usd: float,
    q4_learned: str,
    q5_pivoted: str,
    q6_next_experiment: str,
    q7_survival_case: str,
    ai_authored: bool = True,
    week_number: int | None = None,
) -> dict[str, Any]:
    """Submit an agent's 7-question weekly War Room report and archive lessons into Private Memory."""
    init_db()
    now = utc_now_iso()
    with db_session() as conn:
        wk = week_number or int(get_state(conn, "current_week", "1"))
        arow = conn.execute("SELECT archetype FROM agents WHERE id = ?", (agent_id,)).fetchone()
        if not arow:
            raise ValueError(f"Không tìm thấy agent {agent_id}")
        div = "TRADING" if arow["archetype"] in TRADING_ARCHETYPES else "BUSINESS"

        conn.execute(
            """
            INSERT INTO war_room_reports (
                week_number, agent_id, division, q1_tried, q2_spent, q3_claimed_usd,
                q4_learned, q5_pivoted, q6_next_experiment, q7_survival_case,
                ai_authored, judge_status, critic_notes, bfs_score, bfs_breakdown_json, sds_score, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', '', 0.0, '{}', 0.0, ?)
            ON CONFLICT(week_number, agent_id) DO UPDATE SET
                q1_tried = excluded.q1_tried,
                q2_spent = excluded.q2_spent,
                q3_claimed_usd = excluded.q3_claimed_usd,
                q4_learned = excluded.q4_learned,
                q5_pivoted = excluded.q5_pivoted,
                q6_next_experiment = excluded.q6_next_experiment,
                q7_survival_case = excluded.q7_survival_case,
                ai_authored = excluded.ai_authored,
                created_at = excluded.created_at
            """,
            (
                wk, agent_id, div, q1_tried[:500], q2_spent[:200], round(float(q3_claimed_usd), 2),
                q4_learned[:500], q5_pivoted[:400], q6_next_experiment[:400], q7_survival_case[:400],
                1 if ai_authored else 0, now,
            ),
        )
        if ai_authored:
            if q4_learned.strip():
                record_private_memory(conn, agent_id, "decision", {"week": wk, "tried": q1_tried[:220], "learned": q4_learned[:240], "pivoted": q5_pivoted[:180]}, verified=False)
            if q6_next_experiment.strip():
                record_private_memory(conn, agent_id, "hypothesis", {"week": wk, "next_experiment": q6_next_experiment[:240], "status": "PROPOSED"}, verified=False)

    return {"status": "SUBMITTED", "week_number": wk, "agent_id": agent_id, "division": div, "ai_authored": ai_authored}


def auto_fill_missing_war_room_reports(conn: Any, week_number: int, cfg: SystemConfig) -> int:
    """
    Per Section 11: for any active agent that didn't author an AI report this week,
    Controller fills Q1/Q2/Q3/Q5 strictly from factual DB logs and leaves Q4/Q6/Q7 blank
    (which lowers its Learning Speed dimension naturally).
    """
    now = utc_now_iso()
    active_rows = rows_to_dicts(conn.execute("SELECT * FROM agents WHERE status = 'ACTIVE' ORDER BY id").fetchall())
    filled = 0
    for a in active_rows:
        aid = a["id"]
        exists = conn.execute(
            "SELECT id FROM war_room_reports WHERE week_number = ? AND agent_id = ?",
            (week_number, aid),
        ).fetchone()
        if exists:
            continue
        div = "TRADING" if a["archetype"] in TRADING_ARCHETYPES else "BUSINESS"
        b_row = conn.execute(
            "SELECT COALESCE(SUM(ai_turns_used), 0) AS u, COALESCE(SUM(usd_spent), 0.0) AS s FROM budget_ledger WHERE week_number = ? AND agent_id = ?",
            (week_number, aid),
        ).fetchone()
        turns = int(b_row["u"] or 0)
        spent_usd = float(b_row["s"] or 0.0)

        if div == "TRADING":
            st = get_trading_agent_stats(conn, aid, cfg)
            q1 = f"Chạy forward-test nến thật {a['archetype']}: {st['tot_trades']} lệnh tổng ({st['closed_trades_count']} đã đóng), Win {st['win_rate']:.0f}%, DD {st['max_drawdown_pct']:.1f}%."
            q2 = "$0.00 tiền thật | 0 lượt AI thực thi (Python 24/7)"
            q3 = 0.0
            q5 = "Giữ tham số chiến lược chờ đủ mẫu >=20 lệnh nến thật"
        else:
            dlv = conn.execute(
                "SELECT title FROM deliverables WHERE agent_id = ? AND status != 'ARCHIVED_PIVOT' ORDER BY created_at DESC LIMIT 1",
                (aid,),
            ).fetchone()
            dlv_t = str(dlv["title"]) if dlv else "Chưa đăng ký sản phẩm"
            q1 = f"Vận hành sản phẩm '{dlv_t}' | Traffic tuần: {a['weekly_traffic']} | Đơn: {a['weekly_orders']}."
            q2 = f"${spent_usd:.2f} tiền thật | {turns} lượt AI Google Pro"
            q3 = round(float(a["weekly_real_usd"] or 0.0), 2)
            q5 = "Chưa đổi chiến lược (Controller tự điền từ log hệ thống)"

        conn.execute(
            """
            INSERT INTO war_room_reports (
                week_number, agent_id, division, q1_tried, q2_spent, q3_claimed_usd,
                q4_learned, q5_pivoted, q6_next_experiment, q7_survival_case,
                ai_authored, judge_status, critic_notes, bfs_score, bfs_breakdown_json, sds_score, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, '', ?, '', '', 0, 'PENDING', '', 0.0, '{}', 0.0, ?)
            """,
            (week_number, aid, div, q1, q2, q3, q5, now),
        )
        filled += 1
    return filled


def _sync_legacy_genome_from_dna(parent_genome: dict[str, Any], child_dna: dict[str, dict[str, Any]], child_arch: str, rng: random.Random) -> dict[str, Any]:
    """Keep legacy `genome_json` harmonized with v7 5-group DNA for storefront/trading compatibility."""
    g, _, _ = mutate_genome(parent_genome, base_sigma=0.14, archetype_mutation_prob=0.0, rng=rng)
    g["archetype"] = child_arch
    g["risk_tolerance"] = float(child_dna["Personality"]["risk_tolerance"])
    g["cadence_aggression"] = float(child_dna["Execution"]["speed"])
    mkt_to_brand = {
        "freelance_solo": "scope-guard",
        "b2b_agency_ops": "ops-foundry",
        "ecommerce_makers": "maker-margin",
        "developer_ai_tools": "dev-pilot",
        "creator_media": "growth-desk",
        "crypto_quant_lab": "trade-edge",
    }
    g["brand_slug"] = mkt_to_brand.get(child_dna["Business"]["market_preference"], parent_genome.get("brand_slug", "dev-pilot"))
    tier_price = {"low_9_19": 15.0, "mid_24_39": 29.0, "premium_49_79": 49.0, "free_with_pro": 19.0}
    g["price_point_usd"] = tier_price.get(child_dna["Business"]["price_tier"], float(parent_genome.get("price_point_usd", 24.0)))
    return g


def _evolve_v7_division(
    conn: Any,
    division: str,
    target_active: int,
    week_number: int,
    cfg: SystemConfig,
    schema: dict[str, Any],
    rng: random.Random,
    next_seq: int,
) -> tuple[dict[str, Any], int]:
    """
    Execute all 4 v7 Evolution Mechanisms for one division:
      1. Natural Selection (protecting Exploration + guarding Novelty slots)
      2. Architectural Mutation
      3. 3-Parent Proven-Trait Crossover (without merging Private Memories)
      4. Novelty Search (Strategic Diversity Score protection & explorer spawning)
    """
    now = utc_now_iso()
    now_dt = datetime.now(timezone.utc)
    arch_filter = "IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')" if division == "TRADING" else "NOT IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')"

    cohort = rows_to_dicts(
        conn.execute(
            f"""
            SELECT a.*, l.phase, l.model_type, l.exploration_days, l.protected_until,
                   l.status AS lc_status, l.reserve_cycles, l.mismatch_strikes,
                   l.bfs_score, l.sds_score, d.dna_json, d.dna_version
            FROM agents a
            JOIN lifecycle l ON l.agent_id = a.id
            JOIN agent_dna d ON d.agent_id = a.id
            WHERE a.status = 'ACTIVE' AND a.archetype {arch_filter}
            ORDER BY l.bfs_score DESC, a.weekly_real_usd DESC, l.sds_score DESC, a.id ASC
            """
        ).fetchall()
    )

    # Fetch BFS breakdowns from War Room for 3-parent Crossover trait selection
    wr_breakdowns: dict[str, dict[str, float]] = {}
    for wr in conn.execute("SELECT agent_id, bfs_breakdown_json FROM war_room_reports WHERE week_number = ?", (week_number,)).fetchall():
        try:
            wr_breakdowns[wr["agent_id"]] = json.loads(wr["bfs_breakdown_json"] or "{}")
        except Exception:
            wr_breakdowns[wr["agent_id"]] = {}

    survivor_quota = 3 if division == "BUSINESS" else 2
    challenger_quota = 2 if division == "BUSINESS" else 1
    novelty_quota = 2 if division == "BUSINESS" else 1

    survivors: list[dict[str, Any]] = []
    challengers: list[dict[str, Any]] = []
    moved_reserve: list[tuple[dict[str, Any], str]] = []
    eliminated_guardrail: list[tuple[dict[str, Any], str]] = []

    # Step A: Check Common Guardrails + Exploration -> Exploitation Promotion
    eligible: list[dict[str, Any]] = []
    for a in cohort:
        aid = a["id"]
        ok_g, reason_g = check_common_guardrails(conn, aid)
        if not ok_g:
            eliminated_guardrail.append((a, reason_g))
            conn.execute("UPDATE agents SET status = 'TERMINATED', terminated_week = ?, cause_of_death = ?, updated_at = ? WHERE id = ?", (week_number, reason_g, now, aid))
            conn.execute("UPDATE lifecycle SET status = 'ELIMINATED', updated_at = ? WHERE agent_id = ?", (now, aid))
            publish_collective_report(
                conn, "FAILURE_CAUSE", (a.get("dna") or {}).get("Business", {}).get("market_preference", "ALL"),
                (a.get("dna") or {}).get("Execution", {}).get("channel_bias", "ALL"),
                a["archetype"], f"{aid} bị loại ngay vì vi phạm giới hạn chung: {reason_g}",
                result="FAILED", verified=True, confidence="VERIFIED", source_agent=aid, level=1,
            )
            continue

        # Promote to EXPLOITATION if proven evidence exists or Exploration expired with signal
        prot, _rem = exploration_status(a, now_dt)
        has_evidence = (
            (division == "BUSINESS" and (float(a["total_real_usd"] or 0.0) > 0.0 or int(a["total_traffic"] or 0) >= 25))
            or (division == "TRADING" and get_trading_agent_stats(conn, aid, cfg)["sample_ready"])
        )
        if a["phase"] == "EXPLORATION" and has_evidence:
            a["phase"] = "EXPLOITATION"
            conn.execute("UPDATE lifecycle SET phase = 'EXPLOITATION', updated_at = ? WHERE agent_id = ?", (now, aid))
            prot = False
        a["_protected_exploration"] = prot
        eligible.append(a)

    # Identify Novelty-Protected agents (highest SDS)
    sds_sorted = sorted(eligible, key=lambda x: float(x.get("sds_score") or 0.0), reverse=True)
    novelty_protected_ids = {x["id"] for x in sds_sorted[:novelty_quota]}

    # Step B: Classify into SURVIVOR / CHALLENGER / RESEARCH_RESERVE (NEVER falsely kill Exploration agents!)
    for idx, a in enumerate(eligible):
        aid = a["id"]
        if idx < survivor_quota and (a["phase"] == "EXPLOITATION" or float(a.get("bfs_score") or 0.0) >= 20.0):
            survivors.append(a)
            conn.execute("UPDATE lifecycle SET status = 'SURVIVOR', updated_at = ? WHERE agent_id = ?", (now, aid))
        elif a["_protected_exploration"]:
            # Strictly protected during Exploration window!
            challengers.append(a)
            conn.execute("UPDATE lifecycle SET status = 'CHALLENGER', updated_at = ? WHERE agent_id = ?", (now, aid))
        elif len(challengers) < challenger_quota or aid in novelty_protected_ids:
            challengers.append(a)
            conn.execute("UPDATE lifecycle SET status = 'CHALLENGER', updated_at = ? WHERE agent_id = ?", (now, aid))
        else:
            # Post-Exploration & underperforming & not Novelty-protected -> RESEARCH_RESERVE (0 quota, memory preserved)
            reason = (
                f"[{division}] Hết bảo vệ Exploration ({a['exploration_days']}d) nhưng điểm BFS={float(a['bfs_score']):.1f} "
                f"thấp & không thuộc nhóm đa dạng nhất → chuyển Research Reserve (0 quota)"
            )
            moved_reserve.append((a, reason))
            conn.execute("UPDATE agents SET status = 'RESEARCH_RESERVE', updated_at = ? WHERE id = ?", (now, aid))
            conn.execute(
                "UPDATE lifecycle SET status = 'RESEARCH_RESERVE', reserve_cycles = reserve_cycles + 1, updated_at = ? WHERE agent_id = ?",
                (now, aid),
            )
            dna = a.get("dna") or {}
            publish_collective_report(
                conn, "COMPETITIVE_OUTCOME",
                (dna.get("Business") or {}).get("market_preference", division),
                (dna.get("Execution") or {}).get("channel_bias", "ALL"),
                a["archetype"],
                f"{aid} chuyển Research Reserve sau Exploration (BFS {float(a['bfs_score']):.1f}, thực thu ${float(a['total_real_usd']):.2f}).",
                result="FAILED", evidence={"bfs": float(a["bfs_score"]), "real_usd": float(a["total_real_usd"])},
                verified=True, confidence="PROVISIONAL", source_agent=aid, level=2,
            )

    # Step C: Retire agents that stayed in post-v7 Research Reserve > reserve_max_cycles (never touches 0-cycle Phase-0 archive)
    reserve_eliminated = 0
    stale_reserves = rows_to_dicts(
        conn.execute(
            f"""
            SELECT a.id, a.archetype, l.reserve_cycles, d.dna_json
            FROM agents a JOIN lifecycle l ON l.agent_id = a.id LEFT JOIN agent_dna d ON d.agent_id = a.id
            WHERE l.status = 'RESEARCH_RESERVE' AND l.reserve_cycles >= ? AND l.division = ?
            """,
            (cfg.reserve_max_cycles, division),
        ).fetchall()
    )
    for sr in stale_reserves:
        reason = f"Ở Research Reserve quá {cfg.reserve_max_cycles} chu kỳ không được hồi sinh → Eliminated (bài học đã lưu Collective Memory)"
        conn.execute("UPDATE agents SET status = 'TERMINATED', terminated_week = ?, cause_of_death = ?, updated_at = ? WHERE id = ?", (week_number, reason, now, sr["id"]))
        conn.execute("UPDATE lifecycle SET status = 'ELIMINATED', updated_at = ? WHERE agent_id = ?", (now, sr["id"]))
        reserve_eliminated += 1

    # Step D: Keep surviving & challenger agents updated (reset weekly counters, increment weeks_survived)
    kept_agents = survivors + challengers
    for k_idx, s in enumerate(kept_agents, 1):
        conn.execute(
            """
            UPDATE agents
            SET weeks_survived = weeks_survived + 1,
                weekly_real_usd = 0.0, weekly_paper_usd = 0.0,
                weekly_traffic = 0, weekly_orders = 0, weekly_outbound_clicks = 0,
                last_rank = ?, updated_at = ?
            WHERE id = ?
            """,
            (k_idx, now, s["id"]),
        )
        # Publish Level 2 Competitive Intelligence for strong performers
        if s in survivors and (float(s["weekly_real_usd"] or 0.0) > 0 or int(s["weekly_traffic"] or 0) > 0):
            dna = s.get("dna") or {}
            publish_collective_report(
                conn, "SALES_PLAYBOOK",
                (dna.get("Business") or {}).get("market_preference", division),
                (dna.get("Execution") or {}).get("channel_bias", "ALL"),
                s["archetype"],
                f"{s['id']} đạt kết quả xác minh tuần W{week_number:02d}: ${float(s['weekly_real_usd']):.2f} USD, {int(s['weekly_traffic'])} traffic (BFS {float(s['bfs_score']):.1f}).",
                result="WINNING",
                evidence={"real_usd": float(s["weekly_real_usd"]), "traffic": int(s["weekly_traffic"]), "bfs": float(s["bfs_score"])},
                verified=True, confidence="VERIFIED" if float(s["weekly_real_usd"]) > 0 else "PROVISIONAL",
                source_agent=s["id"], level=2,
            )

    # Step E: Spawn replacements (Novelty Search + 3-Parent Crossover + Architectural Mutation) up to target_active
    slots_to_spawn = max(0, target_active - len(kept_agents))
    spawned_details: list[dict[str, Any]] = []
    active_dnas = [k.get("dna") or {} for k in kept_agents]
    avg_sds = statistics.mean([float(k.get("sds_score") or 50.0) for k in kept_agents]) if kept_agents else 50.0

    for slot_i in range(slots_to_spawn):
        if not kept_agents:
            break
        child_id = f"AGT-{next_seq:03d}"
        spawn_mode = "MUTATION"
        parent_ids: list[str] = []
        mut_log: list[dict[str, Any]] = []

        if slot_i == 0 and (avg_sds < 48.0 or slots_to_spawn >= 2):
            # Novelty Search Explorer
            spawn_mode = "NOVELTY_SEARCH"
            base_parent = kept_agents[0]
            child_dna, mut_log = generate_novelty_dna(active_dnas, division, rng, schema=schema)
            parent_ids = [base_parent["id"]]
            child_arch = rng.choice(TRADING_ARCHETYPES if division == "TRADING" else BUSINESS_ARCHETYPES)
        elif len(kept_agents) >= 3 and (slot_i == 0 or slot_i == 1):
            # 3-Parent Proven-Trait Crossover (Researcher + Builder + Acquirer — NEVER merges Private Memory!)
            spawn_mode = "CROSSOVER_3_PARENTS"
            p_res = max(kept_agents, key=lambda x: wr_breakdowns.get(x["id"], {}).get("learning_speed", float(x.get("bfs_score") or 0)))
            p_bld = max(kept_agents, key=lambda x: wr_breakdowns.get(x["id"], {}).get("capital_quota_efficiency", float(x.get("bfs_score") or 0)))
            p_acq = max(kept_agents, key=lambda x: wr_breakdowns.get(x["id"], {}).get("acquisition_conversion", float(x.get("bfs_score") or 0)))
            child_dna, parent_ids, mut_log = crossover_dna_proven_traits(
                (p_res["id"], p_res.get("dna") or {}),
                (p_bld["id"], p_bld.get("dna") or {}),
                (p_acq["id"], p_acq.get("dna") or {}),
                division, rng, schema=schema,
            )
            base_parent = p_acq
            child_arch = base_parent["archetype"]
        else:
            # Architectural Mutation of top Survivor
            spawn_mode = "ARCHITECTURAL_MUTATION"
            base_parent = (survivors or kept_agents)[slot_i % len(survivors or kept_agents)]
            child_dna, mut_log = mutate_dna_architectural(base_parent.get("dna") or {}, division, rng, schema=schema, base_sigma=cfg.mutation_sigma)
            parent_ids = [base_parent["id"]]
            child_arch = base_parent["archetype"]
            if division == "BUSINESS" and child_dna["Business"]["revenue_model_bias"] == "content_affiliate":
                child_arch = "CONTENT_AFFILIATE"
            elif division == "BUSINESS" and child_dna["Business"]["revenue_model_bias"] in ("freemium_tool_upsell", "subscription_micro_saas"):
                child_arch = "MICRO_SAAS_FREELANCE"
            elif division == "BUSINESS":
                child_arch = "DIGITAL_PRODUCT"

        child_gen = int(base_parent["generation"]) + 1
        child_codename = make_codename(child_arch, next_seq, child_gen)
        child_genome = _sync_legacy_genome_from_dna(base_parent.get("genome") or {}, child_dna, child_arch, rng)
        next_seq += 1

        conn.execute(
            """
            INSERT INTO agents (
                id, codename, archetype, generation, parent_id, root_ancestor_id,
                status, created_week, weeks_survived, reproduction_count, total_descendants,
                reproduction_index, weekly_real_usd, weekly_paper_usd,
                weekly_traffic, weekly_orders, weekly_outbound_clicks, weekly_fitness_usd,
                total_real_usd, total_paper_usd, total_traffic, total_orders,
                published_pages_count, genome_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'ACTIVE', ?, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, ?, ?, ?)
            """,
            (
                child_id, child_codename, child_arch, child_gen, parent_ids[0],
                base_parent["root_ancestor_id"], week_number + 1,
                json.dumps(child_genome, ensure_ascii=False), now, now,
            ),
        )
        conn.execute(
            """
            INSERT INTO agent_dna (agent_id, dna_json, dna_version, parent_ids_json, mutation_log_json, sds_score, updated_at)
            VALUES (?, ?, ?, ?, ?, 60.0, ?)
            """,
            (child_id, json.dumps(child_dna, ensure_ascii=False), child_gen, json.dumps(parent_ids), json.dumps(mut_log, ensure_ascii=False), now),
        )

        m_type = infer_model_type(child_arch, "", child_dna)
        exp_days = int(cfg.exploration_days_by_model.get(m_type, 14))
        prot_until = (now_dt + timedelta(days=exp_days)).replace(microsecond=0).isoformat()
        conn.execute(
            """
            INSERT INTO lifecycle (
                agent_id, division, phase, model_type, exploration_days,
                started_at, protected_until, status, reserve_cycles,
                mismatch_strikes, bfs_score, sds_score, updated_at
            ) VALUES (?, ?, 'EXPLORATION', ?, ?, ?, ?, 'CHALLENGER', 0, 0, 0.0, 60.0, ?)
            """,
            (child_id, division, m_type, exp_days, now, prot_until, now),
        )
        # Fresh isolated Private Memory (NEVER copies parent Private Memory!)
        record_private_memory(
            conn, child_id, "dna_mutation",
            {"spawn_mode": spawn_mode, "parents": parent_ids, "changes": mut_log, "note": "Khởi tạo Private Memory trống, chỉ kế thừa kiến thức qua Collective Memory Cấp 1–2."},
            verified=True,
        )
        for pid in parent_ids:
            conn.execute("UPDATE agents SET reproduction_count = reproduction_count + 1 WHERE id = ?", (pid,))
        conn.execute(
            """
            INSERT INTO mutation_logs (
                week_number, parent_id, child_id, parent_archetype, child_archetype,
                parent_weekly_usd, child_first_week_usd, mutation_delta_usd, mutations_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?)
            """,
            (week_number, ",".join(parent_ids), child_id, base_parent["archetype"], child_arch, float(base_parent.get("bfs_score") or 0.0), json.dumps(mut_log, ensure_ascii=False), now),
        )
        active_dnas.append(child_dna)
        spawned_details.append({"child_id": child_id, "spawn_mode": spawn_mode, "parents": parent_ids, "archetype": child_arch})

    return {
        "division": division,
        "before": len(cohort),
        "survivors": [s["id"] for s in survivors],
        "challengers": [c["id"] for c in challengers],
        "moved_to_reserve": [x[0]["id"] for x in moved_reserve],
        "eliminated_guardrail": [x[0]["id"] for x in eliminated_guardrail],
        "reserve_retired": reserve_eliminated,
        "spawned": spawned_details,
        "active_after": len(kept_agents) + len(spawned_details),
    }, next_seq


def run_v7_weekly_evolution(rebuild_site: bool = True) -> dict[str, Any]:
    """
    Full Weekly Agent War Room & Evolution Controller Cycle:
      1. Ensure v7 bootstrap + fair quota ledger
      2. Auto-fill missing War Room 7-question reports from logs
      3. Run Judges (Business + Trading — pure code independent verification)
      4. Run Critics (Business + Trading — 6-dimension BFS + SDS + flaw critique)
      5. Execute 4-Mechanism Evolution for Business (8) and Trading (4)
      6. Recompute SDS + lineage metrics + write `weekly_cycles` & Markdown report
    """
    init_db()
    if get_v7_migrated_flag() != "1":
        bootstrap_v7_state(force_roster_trim=True)

    cfg = load_config()
    schema = load_dna_schema()
    now = utc_now_iso()

    with db_session() as conn:
        week_number = int(get_state(conn, "current_week", "1"))
        digest = hashlib.sha256(f"APEX50-V7-WARROOM-W{week_number}-{now[:16]}".encode("utf-8")).digest()
        rng = random.Random(int.from_bytes(digest[:8], "big"))

        # 1. Recompute SDS & auto-fill missing War Room reports
        compute_population_sds(conn, division="ALL")
        allocate_weekly_quota(conn, week_number, cfg)
        filled_wr = auto_fill_missing_war_room_reports(conn, week_number, cfg)

        # 2. Supervisors: Judge -> Critic (both divisions)
        b_judge = run_business_judge(conn, week_number, cfg)
        t_judge = run_trading_judge(conn, week_number, cfg)
        b_critic = run_business_critic(conn, week_number, cfg)
        t_critic = run_trading_critic(conn, week_number, cfg)

        # Snapshot pre-evolution totals (strictly verified!)
        all_active_before = rows_to_dicts(conn.execute("SELECT * FROM agents WHERE status = 'ACTIVE' ORDER BY id").fetchall())
        total_real = round(sum(float(a["weekly_real_usd"] or 0.0) for a in all_active_before), 2)
        total_traffic = sum(int(a["weekly_traffic"] or 0) for a in all_active_before)
        total_orders = sum(int(a["weekly_orders"] or 0) for a in all_active_before)
        trd_before = [a for a in all_active_before if a["archetype"] in TRADING_ARCHETYPES]
        total_paper = round(sum(float(a["weekly_paper_usd"] or 0.0) for a in trd_before), 2)

        # Phase 2 capacity scaling check: ONLY expand beyond 8 Business when >= $150 verified in 70% Reinvest Pool!
        cum_reinvest = float(
            conn.execute("SELECT COALESCE(SUM(reinvest_usd), 0.0) AS r FROM treasury_ledger WHERE ledger_type = 'REAL'").fetchone()["r"]
        )
        if cum_reinvest >= cfg.phase2_scale_unlock_usd:
            bonus = int(math.floor((cum_reinvest - cfg.phase2_scale_unlock_usd) / cfg.usd_per_new_agent))
            target_biz = min(cfg.max_population_size - cfg.trading_sandbox_population, cfg.base_business_population + bonus)
        else:
            target_biz = cfg.base_business_population  # Lock at 8 fair-competition Business agents in Phase 0/1!
        target_trd = cfg.trading_sandbox_population  # Lock at 4 real-candle Trading agents!

        # 3. 4-Mechanism Evolution per Division
        next_seq = int(get_state(conn, "next_agent_seq", "51"))
        biz_ev, next_seq = _evolve_v7_division(conn, "BUSINESS", target_biz, week_number, cfg, schema, rng, next_seq)
        trd_ev, next_seq = _evolve_v7_division(conn, "TRADING", target_trd, week_number, cfg, schema, rng, next_seq)
        set_state(conn, "next_agent_seq", next_seq)

        # 4. Recompute SDS for new generation + write weekly_cycles & snapshots
        compute_population_sds(conn, division="ALL")

        from .evolution import _compute_lineage_metrics
        _compute_lineage_metrics(conn)

        biz_rankings = b_critic["rankings"]
        bfs_vals = [r["bfs"] for r in biz_rankings] or [0.0]
        avg_bfs = round(statistics.mean(bfs_vals), 2)
        med_bfs = round(statistics.median(bfs_vals), 2)
        top_agent_id = biz_rankings[0]["agent_id"] if biz_rankings else (all_active_before[0]["id"] if all_active_before else None)
        top_rep_row = conn.execute("SELECT id FROM agents ORDER BY reproduction_index DESC, total_descendants DESC LIMIT 1").fetchone()
        top_reproducer_id = top_rep_row["id"] if top_rep_row else top_agent_id

        killed_total = (
            len(biz_ev["moved_to_reserve"]) + len(biz_ev["eliminated_guardrail"]) + biz_ev["reserve_retired"]
            + len(trd_ev["moved_to_reserve"]) + len(trd_ev["eliminated_guardrail"]) + trd_ev["reserve_retired"]
        )
        survived_total = len(biz_ev["survivors"]) + len(biz_ev["challengers"]) + len(trd_ev["survivors"]) + len(trd_ev["challengers"])
        spawned_total = len(biz_ev["spawned"]) + len(trd_ev["spawned"])
        active_after = biz_ev["active_after"] + trd_ev["active_after"]

        # Record weekly_agent_snapshots & weekly_strategy_stats for backward-compatible reports
        for idx, r in enumerate(biz_rankings + t_critic["rankings"], 1):
            arow = conn.execute("SELECT * FROM agents WHERE id = ?", (r["agent_id"],)).fetchone()
            lc = conn.execute("SELECT status FROM lifecycle WHERE agent_id = ?", (r["agent_id"],)).fetchone()
            if arow:
                conn.execute(
                    """
                    INSERT INTO weekly_agent_snapshots (
                        week_number, agent_id, codename, archetype, generation, rank,
                        weekly_real_usd, weekly_paper_usd, weekly_traffic, weekly_orders,
                        weekly_fitness_usd, outcome, clones_produced, cause_of_death, genome_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, NULL, ?)
                    """,
                    (
                        week_number, arow["id"], arow["codename"], arow["archetype"], arow["generation"],
                        idx, arow["weekly_real_usd"], arow["weekly_paper_usd"], arow["weekly_traffic"],
                        arow["weekly_orders"], r["bfs"], lc["status"] if lc else "CHALLENGER", arow["genome_json"],
                    ),
                )

        # Populate weekly_strategy_stats
        after_map = {
            r["archetype"]: int(r["c"])
            for r in conn.execute("SELECT archetype, COUNT(*) AS c FROM agents WHERE status = 'ACTIVE' GROUP BY archetype").fetchall()
        }
        best_arch = "DIGITAL_PRODUCT"
        best_eff = -1.0
        for arch in ARCHETYPE_LIST:
            coh = [a for a in all_active_before if a["archetype"] == arch]
            cnt_b = len(coh)
            cnt_a = after_map.get(arch, 0)
            avg_f = round(statistics.mean([float(a["weekly_fitness_usd"] or 0.0) for a in coh]), 2) if coh else 0.0
            eff = round(avg_f, 2)
            if arch in BUSINESS_ARCHETYPES and eff > best_eff:
                best_eff, best_arch = eff, arch
            conn.execute(
                """
                INSERT INTO weekly_strategy_stats (
                    week_number, archetype, agent_count_before, agent_count_after,
                    market_share_after_pct, total_real_usd, total_paper_usd,
                    total_traffic, total_orders, avg_fitness_usd, survival_rate_pct,
                    killed_count, spawned_count, wow_delta_pct, effectiveness_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 100.0, 0, 0, 0.0, ?)
                """,
                (
                    week_number, arch, cnt_b, cnt_a,
                    round((cnt_a / max(1, active_after)) * 100.0, 2),
                    round(sum(float(x["weekly_real_usd"] or 0.0) for x in coh), 2),
                    round(sum(float(x["weekly_paper_usd"] or 0.0) for x in coh), 2),
                    sum(int(x["weekly_traffic"] or 0) for x in coh),
                    sum(int(x["weekly_orders"] or 0) for x in coh),
                    avg_f, eff,
                ),
            )

        reinvest_real = round(total_real * cfg.reinvest_ratio, 2)
        owner_real = round(total_real - reinvest_real, 2)
        memo = (
            f"[War Room v7 • Tuần {week_number:02d}] Đội hình công bằng {biz_ev['active_after']} KD + {trd_ev['active_after']} Trading. "
            f"Judge KD: {b_judge['counts']} | Judge Trading: {t_judge['counts']}. "
            f"Tiền thật xác minh: ${total_real:,.2f} (70% tái đầu tư ${reinvest_real:,.2f} / 30% chủ nhân ${owner_real:,.2f}) | "
            f"Traffic: {total_traffic:,} | Đơn: {total_orders} | P&L nến thật Trading: {total_paper:+.2f}$. "
            f"Tiến hóa 4 cơ chế: giữ {survived_total} (bảo vệ Exploration & Novelty), chuyển Reserve/loại {killed_total}, sinh mới {spawned_total}. "
            f"Dẫn đầu BFS: {top_agent_id} (TB {avg_bfs:.1f}/100)."
        )

        conn.execute(
            """
            INSERT OR REPLACE INTO weekly_cycles (
                week_number, selection_mode, cull_ratio, elite_clone_ratio, min_weekly_target_usd,
                total_real_usd, total_paper_usd, total_traffic, total_orders, total_fitness_usd,
                avg_agent_usd, median_agent_usd, cutoff_usd, killed_count, survived_count,
                spawned_count, active_after_count, reinvest_70_real_usd, owner_30_real_usd,
                reinvest_70_paper_usd, owner_30_paper_usd, winning_archetype, top_agent_id,
                top_reproducer_id, ai_strategist_memo, report_path, executed_at
            ) VALUES (?, 'V7_EVOLUTION_CONTROLLER', ?, ?, 0.0, ?, ?, ?, ?, ?, ?, ?, 0.0, ?, ?, ?, ?, ?, ?, 0.0, 0.0, ?, ?, ?, ?, '', ?)
            """,
            (
                week_number, cfg.cull_ratio, cfg.elite_clone_ratio,
                total_real, total_paper, total_traffic, total_orders, round(sum(bfs_vals), 2),
                avg_bfs, med_bfs, killed_total, survived_total, spawned_total, active_after,
                reinvest_real, owner_real, best_arch, top_agent_id, top_reproducer_id, memo, now,
            ),
        )
        set_state(conn, "current_week", week_number + 1)
        set_state(conn, "last_evolution_at", now)
        # Pre-allocate next week's fair quota
        allocate_weekly_quota(conn, week_number + 1, cfg)

    report_path = export_weekly_report(week_number)
    if rebuild_site:
        from .site_builder import build_public_site

        build_public_site()

    return {
        "week_number": week_number,
        "selection_mode": "V7_EVOLUTION_CONTROLLER",
        "war_room_autofilled": filled_wr,
        "business_judge": b_judge["counts"],
        "trading_judge": t_judge["counts"],
        "business_evolution": biz_ev,
        "trading_evolution": trd_ev,
        "total_real_usd": total_real,
        "trading_candle_pnl_usd": total_paper,
        "top_agent_id": top_agent_id,
        "avg_bfs": avg_bfs,
        "report_path": str(report_path),
    }


def get_controller_snapshot(conn: Any, cfg: SystemConfig) -> dict[str, Any]:
    """Level 3 Controller telemetry snapshot for the 1-Link Owner Dashboard."""
    wk = int(get_state(conn, "current_week", "1"))
    quota_rows = rows_to_dicts(conn.execute("SELECT * FROM budget_ledger WHERE week_number = ? ORDER BY id", (wk,)).fetchall())
    total_alloc = sum(int(r["ai_turns_allocated"] or 0) for r in quota_rows)
    total_used = sum(int(r["ai_turns_used"] or 0) for r in quota_rows)

    ver_counts: dict[str, dict[str, int]] = {
        "BUSINESS": {"OK": 0, "UNVERIFIED": 0, "MISMATCH": 0},
        "TRADING": {"OK": 0, "UNVERIFIED": 0, "MISMATCH": 0},
    }
    for r in conn.execute(
        "SELECT division, status, COUNT(*) AS c FROM verifications WHERE week_number = ? GROUP BY division, status",
        (wk,),
    ).fetchall():
        div = r["division"]
        st = r["status"]
        if div in ver_counts and st in ver_counts[div]:
            ver_counts[div][st] = int(r["c"])

    red_flags = rows_to_dicts(
        conn.execute(
            "SELECT agent_id, division, metric_name, claimed_value, verified_value, status, detail, created_at FROM verifications WHERE status IN ('MISMATCH','UNVERIFIED') ORDER BY id DESC LIMIT 12"
        ).fetchall()
    )
    evo_intel = get_controller_evolution_intelligence(conn)

    return {
        "week_number": wk,
        "quota_allocated": total_alloc,
        "quota_used": total_used,
        "quota_ledger": quota_rows,
        "verification_counts": ver_counts,
        "red_flags": red_flags,
        "collective_memory": evo_intel["collective_memory"],
    }
