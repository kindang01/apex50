"""APEX-50 v7 Execution Engine:
  - 8 Active Real-Money Business Agents (ZERO synthetic rubric/random tiebreak!)
  - 4 Active Real-Candle Virtual Trading Agents (Binance public OHLC forward-test, ZERO rng.gauss!)
  - Remaining legacy agents archived cleanly in RESEARCH_RESERVE (0 AI quota).
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from typing import Any

from .asset_factory import generate_deliverable_artifact
from .config import SystemConfig, load_config
from .db import db_session, get_state, init_db, set_state, utc_now_iso
from .genome import generate_initial_genome, make_codename
from .market_feed import compact_snapshot_for_db, fetch_market_snapshot
from .trading_lab import evaluate_trading_agent_on_candles, get_trading_agent_stats

BUSINESS_ARCHETYPES = ["DIGITAL_PRODUCT", "CONTENT_AFFILIATE", "MICRO_SAAS_FREELANCE"]
TRADING_ARCHETYPES = ["QUANT_MOMENTUM", "QUANT_MEAN_REV"]

NICHE_DEMAND_FACTOR = {
    "AI Automation cho SME": 1.24,
    "Phân tích dữ liệu & Tài chính cá nhân": 1.14,
    "Lập trình Python & DevOps": 1.18,
    "Marketing & Content ngắn đa kênh": 1.16,
    "Năng suất cá nhân & Notion Workspace": 1.08,
    "Thương mại điện tử & Dropship": 1.06,
    "Crypto On-chain & Quản trị rủi ro": 1.12,
    "Freelance quốc tế & Tạo CV/Proposal": 1.15,
}

HOOK_CONVERSION_FACTOR = {
    "Contrarian-Data": 1.18,
    "Zero-to-One Blueprint": 1.12,
    "Mistake-Avoidance": 1.15,
    "Speed-Hack-Checklist": 1.10,
    "Case-Study-Teardown": 1.20,
}


def compute_agent_fitness(
    cfg: SystemConfig,
    weekly_real_usd: float,
    weekly_orders: int,
    weekly_traffic: int,
    weekly_clicks: int,
    weekly_paper_usd: float,
    archetype: str = "DIGITAL_PRODUCT",
) -> float:
    """
    Division-aware verified fitness (v7: ZERO random rubric tiebreak!):
    - Virtual Trading Lab (QUANT_*): real-candle realized P&L only (BFS computed by Trading Critic).
    - Real-Money Business Division: strictly verified Real USD + Orders + Traffic + Clicks.
    """
    if archetype in TRADING_ARCHETYPES:
        return round(float(weekly_paper_usd), 2)

    real_score = (
        weekly_real_usd * cfg.real_revenue_weight
        + weekly_orders * cfg.order_weight
        + weekly_traffic * cfg.traffic_weight
        + weekly_clicks * cfg.outbound_click_weight
    )
    return round(real_score, 2)


def initialize_population(force_reset: bool = False, seed: int = 20261228) -> dict[str, Any]:
    """
    Initialize SQLite DB and spawn initial 50 distinct agents:
      - 40 Real-Money Business Agents (DIGITAL_PRODUCT / CONTENT_AFFILIATE / MICRO_SAAS_FREELANCE)
      - 10 Virtual Trading Lab Agents (QUANT_MOMENTUM / QUANT_MEAN_REV — virtual money sandbox ONLY)
    """
    init_db()
    cfg = load_config()
    rng = random.Random(seed)
    now = utc_now_iso()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    with db_session() as conn:
        already = get_state(conn, "initialized", "0") == "1"
        active_count = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status = 'ACTIVE'").fetchone()["c"]
        if already and active_count > 0 and not force_reset:
            return {
                "status": "already_initialized",
                "active_agents": active_count,
                "current_week": int(get_state(conn, "current_week", "1")),
            }

        if force_reset:
            for tbl in (
                "agent_daily_logs",
                "daily_runs",
                "deliverables",
                "external_sync_events",
                "publish_logs",
                "weekly_agent_snapshots",
                "weekly_strategy_stats",
                "mutation_logs",
                "weekly_cycles",
                "treasury_ledger",
                "owner_directives",
                "agents",
            ):
                conn.execute(f"DELETE FROM {tbl}")
            set_state(conn, "current_week", 1)
            set_state(conn, "next_agent_seq", 1)
            set_state(conn, "phase0_start_date", today)
            set_state(conn, "last_daily_run_at", "")
            set_state(conn, "last_evolution_at", "")

        seq = int(get_state(conn, "next_agent_seq", "1"))
        created_biz = 0
        created_quant = 0

        # 1. Spawn 40 Real-Money Business Agents
        for i in range(cfg.base_business_population):
            archetype = BUSINESS_ARCHETYPES[i % len(BUSINESS_ARCHETYPES)]
            agent_id = f"AGT-{seq:03d}"
            codename = make_codename(archetype, seq, 1)
            genome = generate_initial_genome(archetype, i, rng)
            conn.execute(
                """
                INSERT INTO agents (
                    id, codename, archetype, generation, parent_id, root_ancestor_id,
                    status, created_week, weeks_survived, reproduction_count, total_descendants,
                    reproduction_index, weekly_real_usd, weekly_paper_usd,
                    weekly_traffic, weekly_orders, weekly_outbound_clicks, weekly_fitness_usd,
                    total_real_usd, total_paper_usd, total_traffic, total_orders,
                    published_pages_count, genome_json, created_at, updated_at
                ) VALUES (?, ?, ?, 1, NULL, ?, 'ACTIVE', 1, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, ?, ?, ?)
                """,
                (agent_id, codename, archetype, agent_id, json.dumps(genome, ensure_ascii=False), now, now),
            )
            seq += 1
            created_biz += 1

        # 2. Spawn 10 Isolated Virtual Paper-Trading Quant Agents
        for j in range(cfg.trading_sandbox_population):
            archetype = TRADING_ARCHETYPES[j % len(TRADING_ARCHETYPES)]
            agent_id = f"AGT-{seq:03d}"
            codename = make_codename(archetype, seq, 1)
            genome = generate_initial_genome(archetype, j + 40, rng)
            conn.execute(
                """
                INSERT INTO agents (
                    id, codename, archetype, generation, parent_id, root_ancestor_id,
                    status, created_week, weeks_survived, reproduction_count, total_descendants,
                    reproduction_index, weekly_real_usd, weekly_paper_usd,
                    weekly_traffic, weekly_orders, weekly_outbound_clicks, weekly_fitness_usd,
                    total_real_usd, total_paper_usd, total_traffic, total_orders,
                    published_pages_count, genome_json, created_at, updated_at
                ) VALUES (?, ?, ?, 1, NULL, ?, 'ACTIVE', 1, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, ?, ?, ?)
                """,
                (agent_id, codename, archetype, agent_id, json.dumps(genome, ensure_ascii=False), now, now),
            )
            seq += 1
            created_quant += 1

        set_state(conn, "next_agent_seq", seq)
        set_state(conn, "initialized", "1")
        set_state(conn, "current_week", 1)
        set_state(conn, "phase0_start_date", today)

        conn.execute(
            """
            INSERT INTO treasury_ledger (
                week_number, ledger_type, source_type, agent_id, channel,
                gross_usd, reinvest_usd, owner_usd, note, created_at
            ) VALUES (1, 'REAL', 'BOOTSTRAP_INIT', NULL, 'SYSTEM', 0.0, 0.0, 0.0, ?, ?)
            """,
            (
                f"Khởi tạo APEX-50 v3: {created_biz} Agent Kinh Doanh tiền thật (mở rộng +1 agent/$5 quỹ 70%, tối đa {cfg.max_population_size}) + {created_quant} Agent Trading tiền ảo tách biệt.",
                now,
            ),
        )

    return {
        "status": "initialized",
        "business_agents": created_biz,
        "trading_sandbox_agents": created_quant,
        "created_agents": created_biz + created_quant,
        "current_week": 1,
    }


def _evaluate_business_agent_verified(
    agent: dict[str, Any],
    genome: dict[str, Any],
) -> tuple[float, float, str, dict[str, Any]]:
    """
    v7 Truth Rule: Business agents NEVER receive synthetic rubric or random paper P&L!
    Only independently verified metrics (Real USD, Orders, Traffic) are logged.
    """
    archetype = agent["archetype"]
    niche = genome.get("ai_niche") or genome.get("niche", "Tự chọn theo DNA")
    price = float(genome.get("price_point_usd", 19.0))
    real_usd = float(agent["weekly_real_usd"] or 0.0)
    traffic = int(agent["weekly_traffic"] or 0)
    orders = int(agent["weekly_orders"] or 0)
    action = (
        f"[Kinh Doanh • Số Thật] {archetype}: {niche[:48]} | Giá ${price:.0f} "
        f"| Thực thu ${real_usd:.2f} | {orders} đơn | {traffic} traffic"
    )
    metrics = {
        "niche": niche,
        "price_point_usd": price,
        "verified_real_usd": real_usd,
        "verified_orders": orders,
        "verified_traffic": traffic,
        "synthetic_noise": 0.0,
    }
    return 0.0, 0.0, action, metrics


def run_daily_cycle(
    prefer_live_market: bool = True,
    materialize_top_assets: int = 2,
    seed_override: str | None = None,
    rebuild_site: bool = True,
) -> dict[str, Any]:
    """Execute one v7 cycle across 8 Active Business Agents + 4 Real-Candle Trading Agents + 4 Supervisors."""
    init_db()
    cfg = load_config()

    with db_session() as conn:
        active_cnt = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status = 'ACTIVE'").fetchone()["c"]
    if active_cnt == 0:
        initialize_population()

    from .lifecycle import bootstrap_v7_state
    from .controller import allocate_weekly_quota, get_v7_migrated_flag
    from .dna import compute_population_sds
    from .supervisors import run_business_critic, run_business_judge, run_trading_critic, run_trading_judge

    if get_v7_migrated_flag() != "1":
        bootstrap_v7_state(force_roster_trim=True)

    now = utc_now_iso()
    run_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    with db_session() as conn:
        week_number = int(get_state(conn, "current_week", "1"))
        day_index = (
            conn.execute("SELECT COALESCE(MAX(day_index), 0) AS d FROM daily_runs WHERE week_number = ?", (week_number,)).fetchone()["d"]
            + 1
        )
        active_rows = conn.execute("SELECT * FROM agents WHERE status = 'ACTIVE' ORDER BY id ASC").fetchall()

    seed_tag = seed_override or f"{run_date}-W{week_number}-D{day_index}"
    market_source, market_snapshot = fetch_market_snapshot(seed_tag=seed_tag, prefer_live=prefer_live_market)

    evaluated: list[dict[str, Any]] = []
    total_virtual_quant_pnl = 0.0

    with db_session() as conn:
        allocate_weekly_quota(conn, week_number, cfg)
        for row in active_rows:
            agent = dict(row)
            genome = json.loads(agent["genome_json"])
            if agent["archetype"] in TRADING_ARCHETYPES:
                paper_usd, q_score, action, metrics = evaluate_trading_agent_on_candles(
                    conn=conn,
                    agent=agent,
                    genome=genome,
                    market_source=market_source,
                    market_snapshot=market_snapshot,
                    cfg=cfg,
                )
                total_virtual_quant_pnl += paper_usd
            else:
                paper_usd, q_score, action, metrics = _evaluate_business_agent_verified(agent, genome)

            evaluated.append({
                "agent": agent, "genome": genome, "paper_usd": paper_usd,
                "quality_score": q_score, "action": action, "metrics": metrics,
            })

        deliverables_created: list[dict[str, Any]] = []
        if materialize_top_assets > 0:
            by_archetype: dict[str, list[dict[str, Any]]] = {}
            for item in evaluated:
                if item["agent"]["archetype"] in TRADING_ARCHETYPES:
                    by_archetype.setdefault(item["agent"]["archetype"], []).append(item)
            picks = []
            for _arch, items in by_archetype.items():
                items_sorted = sorted(items, key=lambda x: (x["paper_usd"], x["quality_score"]), reverse=True)
                if items_sorted:
                    picks.append(items_sorted[0])
            for pick in picks[:materialize_top_assets]:
                dlv = generate_deliverable_artifact(
                    week_number=week_number,
                    day_index=day_index,
                    agent=pick["agent"],
                    genome=pick["genome"],
                    market_snapshot=market_snapshot,
                    quality_score=pick["quality_score"],
                    estimated_paper_usd=pick["paper_usd"],
                )
                deliverables_created.append(dlv)

        cur = conn.execute(
            """
            INSERT INTO daily_runs (
                week_number, day_index, run_date, market_source, market_snapshot_json,
                total_real_usd, total_paper_usd, total_traffic, total_orders,
                assets_created, summary_text, created_at
            ) VALUES (?, ?, ?, ?, ?, 0.0, ?, 0, 0, ?, ?, ?)
            """,
            (
                week_number, day_index, run_date, market_source,
                json.dumps(compact_snapshot_for_db(market_snapshot)), round(total_virtual_quant_pnl, 2),
                len(deliverables_created),
                f"Chu kỳ v7 W{week_number:02d}D{day_index}: {len(evaluated)} agent hoạt động ({market_source}), P&L nến thật Trading {total_virtual_quant_pnl:+.2f}$.",
                now,
            ),
        )
        daily_run_id = cur.lastrowid

        for item in evaluated:
            a = item["agent"]
            if a["archetype"] in TRADING_ARCHETYPES:
                st = get_trading_agent_stats(conn, a["id"], cfg)
                new_weekly_paper = st["weekly_pnl_usd"]
                new_total_paper = st["total_pnl_usd"]
            else:
                new_weekly_paper = 0.0
                new_total_paper = 0.0
            conn.execute(
                "UPDATE agents SET weekly_paper_usd=?, total_paper_usd=?, updated_at=? WHERE id=?",
                (new_weekly_paper, new_total_paper, now, a["id"]),
            )
            conn.execute(
                """
                INSERT INTO agent_daily_logs (
                    daily_run_id, week_number, agent_id, archetype,
                    real_usd, paper_usd, traffic_delta, orders_delta,
                    action_summary, metrics_json, created_at
                ) VALUES (?, ?, ?, ?, 0.0, ?, 0, 0, ?, ?, ?)
                """,
                (daily_run_id, week_number, a["id"], a["archetype"], item["paper_usd"], item["action"], json.dumps(item["metrics"], ensure_ascii=False), now),
            )

        for dlv in deliverables_created:
            conn.execute(
                """
                INSERT OR REPLACE INTO deliverables (
                    id, week_number, agent_id, archetype, title, channel,
                    file_path, public_url, download_path, slug, price_usd,
                    quality_score, estimated_paper_usd, verified_real_usd,
                    traffic_count, orders_count, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, '', '', '', ?, ?, ?, 0.0, 0, 0, 'READY_TO_PUBLISH', ?)
                """,
                (dlv["id"], dlv["week_number"], dlv["agent_id"], dlv["archetype"], dlv["title"], dlv["channel"], dlv["file_path"], dlv["price_usd"], dlv["quality_score"], dlv["estimated_paper_usd"], now),
            )

        # Run v7 SDS + all 4 Supervisors (Judge + Critic for both divisions) every cycle!
        compute_population_sds(conn, division="ALL")
        b_judge = run_business_judge(conn, week_number, cfg)
        t_judge = run_trading_judge(conn, week_number, cfg)
        run_business_critic(conn, week_number, cfg)
        run_trading_critic(conn, week_number, cfg)

        ranked = conn.execute(
            """
            SELECT a.id FROM agents a LEFT JOIN lifecycle l ON l.agent_id = a.id
            WHERE a.status = 'ACTIVE'
            ORDER BY CASE WHEN a.archetype IN ('QUANT_MOMENTUM','QUANT_MEAN_REV') THEN 1 ELSE 0 END ASC,
                     COALESCE(l.bfs_score, 0.0) DESC, a.weekly_real_usd DESC, a.id ASC
            """
        ).fetchall()
        for idx, r in enumerate(ranked, start=1):
            conn.execute("UPDATE agents SET last_rank = ? WHERE id = ?", (idx, r["id"]))

        set_state(conn, "last_daily_run_at", now)

    site_summary = None
    if rebuild_site:
        from .site_builder import build_public_site

        site_summary = build_public_site()

    return {
        "week_number": week_number,
        "day_index": day_index,
        "market_source": market_source,
        "agents_executed": len(evaluated),
        "virtual_trading_pnl_usd": round(total_virtual_quant_pnl, 2),
        "business_judge": b_judge["counts"],
        "trading_judge": t_judge["counts"],
        "deliverables_created": deliverables_created,
        "site_build": {k: v for k, v in site_summary.items() if k != "urls"} if site_summary else None,
    }


def record_agent_traffic(
    agent_id: str,
    visits: int,
    outbound_clicks: int = 0,
    deliverable_id: str | None = None,
    external_id: str | None = None,
    provider: str = "MANUAL",
) -> dict[str, Any]:
    init_db()
    cfg = load_config()
    visits = max(0, int(visits))
    outbound_clicks = max(0, int(outbound_clicks))
    if visits == 0 and outbound_clicks == 0:
        return {"skipped": True}

    now = utc_now_iso()
    with db_session() as conn:
        if external_id:
            if conn.execute("SELECT id FROM external_sync_events WHERE external_id = ?", (external_id,)).fetchone():
                return {"duplicate": True, "external_id": external_id}

        arow = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
        if not arow:
            raise ValueError(f"Không tìm thấy agent {agent_id}")

        new_w_tr = int(arow["weekly_traffic"]) + visits
        new_t_tr = int(arow["total_traffic"]) + visits
        new_w_cl = int(arow["weekly_outbound_clicks"]) + outbound_clicks
        new_fit = compute_agent_fitness(
            cfg=cfg,
            weekly_real_usd=float(arow["weekly_real_usd"]),
            weekly_orders=int(arow["weekly_orders"]),
            weekly_traffic=new_w_tr,
            weekly_clicks=new_w_cl,
            weekly_paper_usd=float(arow["weekly_paper_usd"]),
            archetype=arow["archetype"],
        )
        conn.execute(
            "UPDATE agents SET weekly_traffic=?, total_traffic=?, weekly_outbound_clicks=?, weekly_fitness_usd=?, updated_at=? WHERE id=?",
            (new_w_tr, new_t_tr, new_w_cl, new_fit, now, agent_id),
        )
        if deliverable_id:
            conn.execute("UPDATE deliverables SET traffic_count = traffic_count + ? WHERE id = ?", (visits, deliverable_id))
        if external_id:
            conn.execute(
                "INSERT INTO external_sync_events (external_id, provider, event_type, agent_id, amount_usd, traffic_count, payload_json, created_at) VALUES (?, ?, 'TRAFFIC', ?, 0.0, ?, ?, ?)",
                (external_id, provider, agent_id, visits, json.dumps({"clicks": outbound_clicks}), now),
            )
    return {"agent_id": agent_id, "added_traffic": visits, "added_clicks": outbound_clicks, "new_fitness": new_fit}


def ingest_real_revenue(
    amount_usd: float,
    agent_id: str | None = None,
    deliverable_id: str | None = None,
    channel: str = "DIRECT_SALE",
    note: str = "Doanh thu thật được ghi nhận",
    orders_count: int = 1,
    external_id: str | None = None,
) -> dict[str, Any]:
    """Record verified REAL USD/USDT revenue; auto-split 70% Reinvestment (scales agent count!) / 30% Owner."""
    init_db()
    cfg = load_config()
    amount = round(float(amount_usd), 2)
    orders_count = max(1, int(orders_count))
    if amount <= 0:
        raise ValueError("Số tiền doanh thu phải lớn hơn 0 USD.")

    reinvest_usd = round(amount * cfg.reinvest_ratio, 2)
    owner_usd = round(amount - reinvest_usd, 2)
    now = utc_now_iso()

    with db_session() as conn:
        if external_id:
            if conn.execute("SELECT id FROM external_sync_events WHERE external_id = ?", (external_id,)).fetchone():
                return {"duplicate": True, "external_id": external_id}

        week_number = int(get_state(conn, "current_week", "1"))
        if deliverable_id and not agent_id:
            drow = conn.execute("SELECT agent_id, channel FROM deliverables WHERE id = ?", (deliverable_id,)).fetchone()
            if drow:
                agent_id = drow["agent_id"]
                channel = channel or drow["channel"]

        if not agent_id:
            # Default attribution to top active Business agent
            top = conn.execute(
                "SELECT id FROM agents WHERE status='ACTIVE' AND archetype NOT IN ('QUANT_MOMENTUM','QUANT_MEAN_REV') ORDER BY weekly_fitness_usd DESC LIMIT 1"
            ).fetchone()
            if not top:
                top = conn.execute("SELECT id FROM agents WHERE status='ACTIVE' ORDER BY weekly_fitness_usd DESC LIMIT 1").fetchone()
            if not top:
                raise ValueError("Chưa có agent hoạt động để ghi nhận doanh thu.")
            agent_id = top["id"]

        arow = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
        if not arow:
            raise ValueError(f"Không tìm thấy agent {agent_id}.")

        new_weekly_real = round(float(arow["weekly_real_usd"]) + amount, 2)
        new_total_real = round(float(arow["total_real_usd"]) + amount, 2)
        new_w_orders = int(arow["weekly_orders"]) + orders_count
        new_t_orders = int(arow["total_orders"]) + orders_count
        new_fitness = compute_agent_fitness(
            cfg=cfg,
            weekly_real_usd=new_weekly_real,
            weekly_orders=new_w_orders,
            weekly_traffic=int(arow["weekly_traffic"]),
            weekly_clicks=int(arow["weekly_outbound_clicks"]),
            weekly_paper_usd=float(arow["weekly_paper_usd"]),
            archetype=arow["archetype"],
        )

        conn.execute(
            "UPDATE agents SET weekly_real_usd=?, total_real_usd=?, weekly_orders=?, total_orders=?, weekly_fitness_usd=?, updated_at=? WHERE id=?",
            (new_weekly_real, new_total_real, new_w_orders, new_t_orders, new_fitness, now, agent_id),
        )
        if deliverable_id:
            conn.execute(
                "UPDATE deliverables SET verified_real_usd = verified_real_usd + ?, orders_count = orders_count + ?, status = 'EARNING' WHERE id = ?",
                (amount, orders_count, deliverable_id),
            )
        conn.execute(
            "INSERT INTO treasury_ledger (week_number, ledger_type, source_type, agent_id, channel, gross_usd, reinvest_usd, owner_usd, note, created_at) VALUES (?, 'REAL', 'DIRECT_REVENUE', ?, ?, ?, ?, ?, ?, ?)",
            (week_number, agent_id, channel, amount, reinvest_usd, owner_usd, note, now),
        )
        if external_id:
            conn.execute(
                "INSERT INTO external_sync_events (external_id, provider, event_type, agent_id, amount_usd, traffic_count, payload_json, created_at) VALUES (?, ?, 'SALE', ?, ?, 0, ?, ?)",
                (external_id, channel, agent_id, amount, json.dumps({"note": note, "orders": orders_count}), now),
            )

    return {
        "week_number": week_number,
        "agent_id": agent_id,
        "deliverable_id": deliverable_id,
        "orders_count": orders_count,
        "gross_real_usd": amount,
        "reinvest_70_usd": reinvest_usd,
        "owner_30_usd": owner_usd,
        "channel": channel,
    }
