"""Population initialization, daily 50-agent execution, Phase-0 Traffic/Sales fitness & real revenue ingestion."""

from __future__ import annotations

import hashlib
import json
import math
import random
from datetime import datetime, timezone
from typing import Any

from .asset_factory import generate_deliverable_artifact
from .config import SystemConfig, load_config
from .db import db_session, get_state, init_db, set_state, utc_now_iso
from .genome import ARCHETYPE_LIST, generate_initial_genome, make_codename
from .market_feed import fetch_market_snapshot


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
) -> float:
    """
    Compute survival fitness score.
    In PHASE0_HARSH_TRAFFIC_SALES (default 30-day bootstrap):
      Real USD + Real Orders + Real Traffic strictly dominate survival.
      Paper/Rubric score acts ONLY as a tiny cold-start tiebreaker when traffic & orders are both 0.
    """
    if cfg.selection_mode == "PHASE0_HARSH_TRAFFIC_SALES":
        real_score = (
            weekly_real_usd * cfg.real_revenue_weight
            + weekly_orders * cfg.order_weight
            + weekly_traffic * cfg.traffic_weight
            + weekly_clicks * cfg.outbound_click_weight
        )
        cold_start_tiebreak = weekly_paper_usd * cfg.paper_tiebreak_weight
        return round(real_score + cold_start_tiebreak, 2)

    return round(
        weekly_real_usd * cfg.real_revenue_weight
        + weekly_orders * cfg.order_weight
        + weekly_traffic * cfg.traffic_weight
        + weekly_paper_usd,
        2,
    )


def initialize_population(force_reset: bool = False, seed: int = 20261228) -> dict[str, Any]:
    """Initialize SQLite DB and spawn 50 distinct Gen-1 agents."""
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
        created = 0
        for i in range(cfg.population_size):
            archetype = ARCHETYPE_LIST[i % len(ARCHETYPE_LIST)]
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
                (
                    agent_id,
                    codename,
                    archetype,
                    agent_id,
                    json.dumps(genome, ensure_ascii=False),
                    now,
                    now,
                ),
            )
            seq += 1
            created += 1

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
                "Khởi tạo Giai đoạn 0 (30 ngày) với 50 Agent, vốn $0.00 — Micro-Tools + Sản phẩm số + Blog SEO + Thu nhỏ giọt 24/7 (70% tái đầu tư / 30% chủ nhân).",
                now,
            ),
        )

    return {"status": "initialized", "created_agents": created, "current_week": 1}


def _agent_rng(agent_id: str, week_number: int, day_index: int) -> random.Random:
    digest = hashlib.sha256(f"{agent_id}:W{week_number}:D{day_index}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def _evaluate_quant_agent(
    agent: dict[str, Any],
    genome: dict[str, Any],
    market: dict[str, dict[str, float]],
    cfg: SystemConfig,
    rng: random.Random,
) -> tuple[float, float, str, dict[str, Any]]:
    pair = genome.get("asset_pair", "BTCUSDT")
    m = market.get(pair) or next(iter(market.values()))
    archetype = agent["archetype"]
    notional = cfg.paper_notional_per_quant_agent_usd * float(genome.get("position_sizing", 0.5))
    sig_thresh = float(genome.get("signal_threshold", 0.015))
    sl_pct = float(genome.get("stop_loss_pct", 2.5)) / 100.0
    tp_pct = float(genome.get("take_profit_pct", 6.0)) / 100.0
    risk_tol = float(genome.get("risk_tolerance", 0.5))
    lookback = float(genome.get("lookback_hours", 24.0))

    ret_4h = float(m.get("return_4h", 0.0))
    ret_24h = float(m.get("return_24h", 0.0))
    ema_trend = float(m.get("ema_trend", 0.0))
    zscore = float(m.get("zscore_24h", 0.0))
    rsi = float(m.get("rsi_14", 50.0))
    vol = float(m.get("vol_24h", 0.02))

    long_weight = min(1.0, max(0.0, (lookback - 4.0) / 92.0))
    blended_ret = (1.0 - long_weight) * ret_4h + long_weight * ret_24h

    if archetype == "QUANT_MOMENTUM":
        signal_strength = blended_ret * 0.65 + ema_trend * 0.35
        direction = 1 if signal_strength > sig_thresh * 0.45 else (-1 if signal_strength < -sig_thresh * 0.45 else 0)
        rr_ratio = tp_pct / max(sl_pct, 0.005)
        rr_bonus = 0.0045 if 1.8 <= rr_ratio <= 3.8 else -0.0030
        realized_move = direction * (blended_ret * 0.48 + rng.gauss(rr_bonus, vol * 0.55))
    else:
        direction = 1 if (zscore < -0.50 or rsi < 42.0) else (-1 if (zscore > 0.50 or rsi > 58.0) else 0)
        overfit_penalty = -0.0030 if sl_pct < 0.012 else 0.0042
        reversion_edge = (-zscore * 0.0065 * direction) if direction != 0 else 0.0
        realized_move = direction * (reversion_edge + rng.gauss(overfit_penalty, vol * 0.52))

    if direction == 0:
        net_ret = 0.0
        paper_pnl = round(rng.uniform(-0.4, 1.4), 2)
        action = f"Quan sát {pair} (chưa đạt ngưỡng tín hiệu {sig_thresh:.4f})"
    else:
        capped_ret = max(-sl_pct, min(tp_pct, realized_move * (0.75 + 0.5 * risk_tol)))
        net_ret = capped_ret - 0.0010
        paper_pnl = round(notional * net_ret, 2)
        side = "LONG" if direction > 0 else "SHORT"
        action = f"Paper {side} {pair} @ ${m['price']:,.2f} | Ret {net_ret*100:+.2f}% | P&L {paper_pnl:+.2f}$"

    paper_pnl = round(paper_pnl * cfg.channel_weights.get(archetype, 1.0), 2)
    quality_score = max(15.0, min(99.0, 60.0 + paper_pnl * 1.4 - abs(risk_tol - 0.55) * 18.0))
    metrics = {
        "pair": pair, "price": m["price"], "direction": direction,
        "net_ret_pct": round(net_ret * 100.0, 3), "notional_usd": round(notional, 2),
        "rsi_14": rsi, "zscore_24h": zscore,
    }
    return paper_pnl, round(quality_score, 2), action, metrics


def _evaluate_zero_cap_asset_agent(
    agent: dict[str, Any],
    genome: dict[str, Any],
    cfg: SystemConfig,
    rng: random.Random,
) -> tuple[float, float, str, dict[str, Any]]:
    archetype = agent["archetype"]
    niche = genome.get("niche", "AI Automation cho SME")
    hook = genome.get("hook_style", "Zero-to-One Blueprint")
    price = float(genome.get("price_point_usd", 19.0))
    quality_focus = float(genome.get("quality_focus", 0.7))
    cadence = float(genome.get("cadence_aggression", 0.6))
    exploration = float(genome.get("exploration_bias", 0.25))

    niche_mult = NICHE_DEMAND_FACTOR.get(niche, 1.0)
    hook_mult = HOOK_CONVERSION_FACTOR.get(hook, 1.0)

    if archetype == "DIGITAL_PRODUCT":
        sweet_spot, base_leads = 24.0, 22.0 * cadence
    elif archetype == "CONTENT_AFFILIATE":
        sweet_spot, base_leads = 14.0, 38.0 * cadence
    else:
        sweet_spot, base_leads = 49.0, 11.5 * cadence

    price_fit = math.exp(-((price - sweet_spot) / (sweet_spot * 0.78)) ** 2)
    craft_score = 0.72 * quality_focus + 0.28 * (1.0 - max(0.0, cadence - 0.80))
    market_noise = rng.gauss(1.0, 0.28 + exploration * 0.25)

    quality_score = max(
        20.0,
        min(99.0, (46.0 + 40.0 * craft_score) * (0.85 + 0.15 * niche_mult) + rng.gauss(0, 4.5)),
    )
    conv_rate = max(0.004, 0.042 * price_fit * niche_mult * hook_mult * (craft_score ** 1.25))
    expected_units = max(0.0, base_leads * conv_rate * max(0.10, market_noise))
    raw_paper_value = expected_units * price * 0.72

    if rng.random() < exploration * 0.14 and quality_score > 72.0:
        raw_paper_value *= rng.uniform(1.45, 2.20)
        hit_note = " [Breakout]"
    elif rng.random() < 0.12:
        raw_paper_value *= 0.25
        hit_note = " [Low Reach]"
    else:
        hit_note = ""

    paper_value = round(max(0.0, raw_paper_value * cfg.channel_weights.get(archetype, 1.0)), 2)
    action = f"{archetype}: {niche} | {hook} | ${price:.0f} | Rubric {quality_score:.1f}/100{hit_note}"
    metrics = {
        "niche": niche, "hook_style": hook, "price_point_usd": price,
        "quality_score": round(quality_score, 2), "price_fit": round(price_fit, 3),
    }
    return paper_value, round(quality_score, 2), action, metrics


def run_daily_cycle(
    prefer_live_market: bool = True,
    materialize_top_assets: int = 5,
    seed_override: str | None = None,
    rebuild_site: bool = True,
) -> dict[str, Any]:
    """Execute one daily cycle across all 50 active agents and rebuild the live public site."""
    init_db()
    cfg = load_config()

    with db_session() as conn:
        active_cnt = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status = 'ACTIVE'").fetchone()["c"]
    if active_cnt == 0:
        initialize_population()

    now = utc_now_iso()
    run_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    with db_session() as conn:
        week_number = int(get_state(conn, "current_week", "1"))
        day_index = (
            conn.execute(
                "SELECT COALESCE(MAX(day_index), 0) AS d FROM daily_runs WHERE week_number = ?",
                (week_number,),
            ).fetchone()["d"]
            + 1
        )
        active_rows = conn.execute("SELECT * FROM agents WHERE status = 'ACTIVE' ORDER BY id ASC").fetchall()

    seed_tag = seed_override or f"{run_date}-W{week_number}-D{day_index}"
    market_source, market_snapshot = fetch_market_snapshot(seed_tag=seed_tag, prefer_live=prefer_live_market)

    evaluated: list[dict[str, Any]] = []
    total_paper_today = 0.0

    for row in active_rows:
        agent = dict(row)
        genome = json.loads(agent["genome_json"])
        rng = _agent_rng(agent["id"], week_number, day_index)
        if agent["archetype"] in ("QUANT_MOMENTUM", "QUANT_MEAN_REV"):
            paper_usd, q_score, action, metrics = _evaluate_quant_agent(agent, genome, market_snapshot, cfg, rng)
        else:
            paper_usd, q_score, action, metrics = _evaluate_zero_cap_asset_agent(agent, genome, cfg, rng)

        total_paper_today += paper_usd
        evaluated.append({
            "agent": agent, "genome": genome, "paper_usd": paper_usd,
            "quality_score": q_score, "action": action, "metrics": metrics,
        })

    by_archetype: dict[str, list[dict[str, Any]]] = {}
    for item in evaluated:
        by_archetype.setdefault(item["agent"]["archetype"], []).append(item)

    deliverables_created: list[dict[str, Any]] = []
    if materialize_top_assets > 0:
        picks: list[dict[str, Any]] = []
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

    with db_session() as conn:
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
                json.dumps(market_snapshot), round(total_paper_today, 2),
                len(deliverables_created),
                f"Chu kỳ W{week_number:02d}D{day_index}: 50 agent ({market_source}), xuất {len(deliverables_created)} tài sản số/tín hiệu.",
                now,
            ),
        )
        daily_run_id = cur.lastrowid

        for item in evaluated:
            a = item["agent"]
            new_weekly_paper = round(float(a["weekly_paper_usd"]) + item["paper_usd"], 2)
            new_total_paper = round(float(a["total_paper_usd"]) + item["paper_usd"], 2)
            new_fitness = compute_agent_fitness(
                cfg=cfg,
                weekly_real_usd=float(a["weekly_real_usd"]),
                weekly_orders=int(a["weekly_orders"]),
                weekly_traffic=int(a["weekly_traffic"]),
                weekly_clicks=int(a["weekly_outbound_clicks"]),
                weekly_paper_usd=new_weekly_paper,
            )
            conn.execute(
                """
                UPDATE agents
                SET weekly_paper_usd = ?,
                    total_paper_usd = ?,
                    weekly_fitness_usd = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (new_weekly_paper, new_total_paper, new_fitness, now, a["id"]),
            )
            conn.execute(
                """
                INSERT INTO agent_daily_logs (
                    daily_run_id, week_number, agent_id, archetype,
                    real_usd, paper_usd, traffic_delta, orders_delta,
                    action_summary, metrics_json, created_at
                ) VALUES (?, ?, ?, ?, 0.0, ?, 0, 0, ?, ?, ?)
                """,
                (
                    daily_run_id, week_number, a["id"], a["archetype"],
                    item["paper_usd"], item["action"],
                    json.dumps(item["metrics"], ensure_ascii=False), now,
                ),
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
                (
                    dlv["id"], dlv["week_number"], dlv["agent_id"], dlv["archetype"],
                    dlv["title"], dlv["channel"], dlv["file_path"], dlv["price_usd"],
                    dlv["quality_score"], dlv["estimated_paper_usd"], now,
                ),
            )

        ranked = conn.execute(
            """
            SELECT id FROM agents
            WHERE status = 'ACTIVE'
            ORDER BY weekly_fitness_usd DESC, weekly_orders DESC, weekly_traffic DESC, weekly_real_usd DESC, id ASC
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
        "total_paper_usd": round(total_paper_today, 2),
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
    """Record real verified traffic/visits for an agent (drives Phase-0 survival)."""
    init_db()
    cfg = load_config()
    visits = max(0, int(visits))
    outbound_clicks = max(0, int(outbound_clicks))
    if visits == 0 and outbound_clicks == 0:
        return {"skipped": True}

    now = utc_now_iso()
    with db_session() as conn:
        if external_id:
            dup = conn.execute(
                "SELECT id FROM external_sync_events WHERE external_id = ?", (external_id,)
            ).fetchone()
            if dup:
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
        )
        conn.execute(
            """
            UPDATE agents
            SET weekly_traffic = ?, total_traffic = ?, weekly_outbound_clicks = ?,
                weekly_fitness_usd = ?, updated_at = ?
            WHERE id = ?
            """,
            (new_w_tr, new_t_tr, new_w_cl, new_fit, now, agent_id),
        )
        if deliverable_id:
            conn.execute(
                "UPDATE deliverables SET traffic_count = traffic_count + ? WHERE id = ?",
                (visits, deliverable_id),
            )
        if external_id:
            conn.execute(
                """
                INSERT INTO external_sync_events (external_id, provider, event_type, agent_id, amount_usd, traffic_count, payload_json, created_at)
                VALUES (?, ?, 'TRAFFIC', ?, 0.0, ?, ?, ?)
                """,
                (external_id, provider, agent_id, visits, json.dumps({"clicks": outbound_clicks}), now),
            )

        ranked = conn.execute(
            "SELECT id FROM agents WHERE status='ACTIVE' ORDER BY weekly_fitness_usd DESC, weekly_orders DESC, weekly_traffic DESC, id ASC"
        ).fetchall()
        for idx, r in enumerate(ranked, start=1):
            conn.execute("UPDATE agents SET last_rank = ? WHERE id = ?", (idx, r["id"]))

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
    """Record verified real USD revenue & order count; auto-split 70% System / 30% Owner."""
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
            dup = conn.execute(
                "SELECT id FROM external_sync_events WHERE external_id = ?", (external_id,)
            ).fetchone()
            if dup:
                return {"duplicate": True, "external_id": external_id}

        week_number = int(get_state(conn, "current_week", "1"))
        if deliverable_id and not agent_id:
            drow = conn.execute("SELECT agent_id, channel FROM deliverables WHERE id = ?", (deliverable_id,)).fetchone()
            if drow:
                agent_id = drow["agent_id"]
                channel = channel or drow["channel"]

        if not agent_id:
            top = conn.execute(
                "SELECT id FROM agents WHERE status = 'ACTIVE' ORDER BY weekly_fitness_usd DESC LIMIT 1"
            ).fetchone()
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
        )

        conn.execute(
            """
            UPDATE agents
            SET weekly_real_usd = ?, total_real_usd = ?,
                weekly_orders = ?, total_orders = ?,
                weekly_fitness_usd = ?, updated_at = ?
            WHERE id = ?
            """,
            (new_weekly_real, new_total_real, new_w_orders, new_t_orders, new_fitness, now, agent_id),
        )

        if deliverable_id:
            conn.execute(
                "UPDATE deliverables SET verified_real_usd = verified_real_usd + ?, orders_count = orders_count + ?, status = 'EARNING' WHERE id = ?",
                (amount, orders_count, deliverable_id),
            )

        conn.execute(
            """
            INSERT INTO treasury_ledger (
                week_number, ledger_type, source_type, agent_id, channel,
                gross_usd, reinvest_usd, owner_usd, note, created_at
            ) VALUES (?, 'REAL', 'DIRECT_REVENUE', ?, ?, ?, ?, ?, ?, ?)
            """,
            (week_number, agent_id, channel, amount, reinvest_usd, owner_usd, note, now),
        )
        if external_id:
            conn.execute(
                """
                INSERT INTO external_sync_events (external_id, provider, event_type, agent_id, amount_usd, traffic_count, payload_json, created_at)
                VALUES (?, ?, 'SALE', ?, ?, 0, ?, ?)
                """,
                (external_id, channel, agent_id, amount, json.dumps({"note": note, "orders": orders_count}), now),
            )

        ranked = conn.execute(
            "SELECT id FROM agents WHERE status='ACTIVE' ORDER BY weekly_fitness_usd DESC, weekly_orders DESC, weekly_traffic DESC, id ASC"
        ).fetchall()
        for idx, r in enumerate(ranked, start=1):
            conn.execute("UPDATE agents SET last_rank = ? WHERE id = ?", (idx, r["id"]))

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
