"""APEX-50 v7 Supervisors — 2 per Division (4 Total):
  - Business Judge  (Pure Python, 0 AI quota): independent verification of real USD, orders, traffic & deliverable files.
  - Business Critic (6-Dimension BFS + flaw detection + weekly AI qualitative memo hook).
  - Trading Judge   (Pure Python, 0 AI quota): independent verification of real OHLC candle trades, TP/SL math & zero fake P&L.
  - Trading Critic  (Candle P&L, Sharpe/Drawdown, >=20-trade statistical significance, SDS & weakness flags).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import ARTIFACTS_DIR, PUBLIC_SITE_DIR, SystemConfig, load_config
from .db import db_session, get_state, init_db, rows_to_dicts, utc_now_iso
from .trading_lab import ROUND_TRIP_FEE_RATE, get_trading_agent_stats

TRADING_ARCHETYPES = ("QUANT_MOMENTUM", "QUANT_MEAN_REV")


def _record_verification(
    conn: Any,
    week: int,
    agent_id: str,
    division: str,
    metric_name: str,
    source: str,
    claimed: float,
    verified: float,
    status: str,
    detail: str,
    now: str,
) -> dict[str, Any]:
    conn.execute(
        """
        INSERT INTO verifications (
            week_number, agent_id, division, metric_name, source,
            claimed_value, verified_value, status, detail, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (week, agent_id, division, metric_name, source, round(claimed, 4), round(verified, 4), status, detail[:300], now),
    )
    return {
        "agent_id": agent_id,
        "division": division,
        "metric": metric_name,
        "claimed": round(claimed, 4),
        "verified": round(verified, 4),
        "status": status,
        "detail": detail,
    }


def _apply_mismatch_strike(conn: Any, agent_id: str, cfg: SystemConfig, now: str) -> bool:
    """Increment mismatch_strikes; >= limit auto-moves agent to RESEARCH_RESERVE."""
    row = conn.execute("SELECT mismatch_strikes, status FROM lifecycle WHERE agent_id = ?", (agent_id,)).fetchone()
    if not row:
        return False
    strikes = int(row["mismatch_strikes"] or 0) + 1
    moved_to_reserve = False
    if strikes >= cfg.mismatch_strike_limit and row["status"] not in ("RESEARCH_RESERVE", "ELIMINATED"):
        conn.execute(
            "UPDATE lifecycle SET mismatch_strikes = ?, status = 'RESEARCH_RESERVE', updated_at = ? WHERE agent_id = ?",
            (strikes, now, agent_id),
        )
        conn.execute("UPDATE agents SET status = 'RESEARCH_RESERVE', updated_at = ? WHERE id = ?", (now, agent_id))
        moved_to_reserve = True
    else:
        conn.execute("UPDATE lifecycle SET mismatch_strikes = ?, updated_at = ? WHERE agent_id = ?", (strikes, now, agent_id))
    return moved_to_reserve


def _artifact_exists_on_disk(raw_fp: str) -> bool:
    if not raw_fp:
        return False
    p = Path(raw_fp)
    if p.is_file() and p.stat().st_size > 80:
        return True
    norm = raw_fp.replace("\\", "/")
    idx = norm.lower().find("artifacts/")
    if idx != -1:
        cand = ARTIFACTS_DIR.parent / norm[idx:]
        if cand.is_file() and cand.stat().st_size > 80:
            return True
    cand2 = ARTIFACTS_DIR.parent / norm
    return cand2.is_file() and cand2.stat().st_size > 80


def run_business_judge(conn: Any, week_number: int, cfg: SystemConfig) -> dict[str, Any]:
    """Supervisor 1A — Business Judge (100% deterministic code, ZERO AI)."""
    now = utc_now_iso()
    agents = rows_to_dicts(
        conn.execute(
            "SELECT * FROM agents WHERE status = 'ACTIVE' AND archetype NOT IN ('QUANT_MOMENTUM','QUANT_MEAN_REV') ORDER BY id"
        ).fetchall()
    )
    results: list[dict[str, Any]] = []
    counts = {"OK": 0, "UNVERIFIED": 0, "MISMATCH": 0}
    reconciled_agents = 0

    for a in agents:
        aid = a["id"]
        # 1) Independent verified real USD from treasury_ledger + external_sync_events
        led_row = conn.execute(
            """
            SELECT COALESCE(SUM(gross_usd), 0.0) AS g
            FROM treasury_ledger
            WHERE ledger_type = 'REAL' AND source_type = 'DIRECT_REVENUE'
              AND agent_id = ? AND week_number = ?
              AND COALESCE(channel, '') NOT LIKE '%UNVERIFIED%'
            """,
            (aid, week_number),
        ).fetchone()
        verified_usd = round(float(led_row["g"] or 0.0), 2)
        claimed_usd = round(float(a["weekly_real_usd"] or 0.0), 2)

        # Also check War Room claimed revenue if submitted
        wr = conn.execute(
            "SELECT q3_claimed_usd FROM war_room_reports WHERE week_number = ? AND agent_id = ?",
            (week_number, aid),
        ).fetchone()
        if wr and float(wr["q3_claimed_usd"] or 0.0) > claimed_usd:
            claimed_usd = round(float(wr["q3_claimed_usd"]), 2)

        if abs(claimed_usd - verified_usd) <= 0.01:
            st = "OK"
            detail = f"Khớp nguồn độc lập (on-chain USDT / Gumroad / SePay): ${verified_usd:.2f}"
        elif verified_usd == 0.0 and claimed_usd > 0.0:
            st = "MISMATCH"
            detail = f"Khai báo ${claimed_usd:.2f} nhưng nguồn độc lập = $0.00 → đặt về $0.00 và phạt độ tin cậy"
            conn.execute("UPDATE agents SET weekly_real_usd = 0.0, updated_at = ? WHERE id = ?", (now, aid))
            _apply_mismatch_strike(conn, aid, cfg, now)
            reconciled_agents += 1
        else:
            st = "MISMATCH"
            detail = f"Lệch nguồn độc lập: khai ${claimed_usd:.2f} vs xác minh ${verified_usd:.2f}"
            conn.execute("UPDATE agents SET weekly_real_usd = ?, updated_at = ? WHERE id = ?", (verified_usd, now, aid))
            _apply_mismatch_strike(conn, aid, cfg, now)
            reconciled_agents += 1

        counts[st] += 1
        results.append(_record_verification(conn, week_number, aid, "BUSINESS", "weekly_real_usd", "TREASURY_INDEPENDENT_SYNC", claimed_usd, verified_usd, st, detail, now))

        # 2) Independent traffic verification via external_sync_events
        tr_row = conn.execute(
            "SELECT COALESCE(SUM(traffic_count), 0) AS t FROM external_sync_events WHERE event_type = 'TRAFFIC' AND agent_id = ?",
            (aid,),
        ).fetchone()
        verified_tr = int(tr_row["t"] or 0)
        claimed_tr = int(a["total_traffic"] or 0)
        if claimed_tr == 0 and verified_tr == 0:
            tr_st = "OK"
            tr_det = "Traffic độc lập = 0 (GoatCounter chưa có lượt truy cập)"
        elif claimed_tr <= verified_tr:
            tr_st = "OK"
            tr_det = f"Khớp GoatCounter: {verified_tr} lượt"
        else:
            tr_st = "UNVERIFIED"
            tr_det = f"Traffic {claimed_tr} vượt nguồn GoatCounter ({verified_tr}) → giữ mức xác minh {verified_tr}"
        counts[tr_st] += 1
        results.append(_record_verification(conn, week_number, aid, "BUSINESS", "verified_traffic", "GOATCOUNTER_API", float(claimed_tr), float(verified_tr), tr_st, tr_det, now))

        # 3) Independent deliverable file existence check
        dlvs = conn.execute(
            "SELECT id, file_path, public_url FROM deliverables WHERE agent_id = ? AND status != 'ARCHIVED_PIVOT'",
            (aid,),
        ).fetchall()
        valid_files = sum(1 for d in dlvs if _artifact_exists_on_disk(str(d["file_path"] or "")))
        if len(dlvs) == 0:
            f_st = "UNVERIFIED"
            f_det = "Chưa có sản phẩm nào được đăng ký"
        elif valid_files == len(dlvs):
            f_st = "OK"
            f_det = f"{valid_files}/{len(dlvs)} tệp sản phẩm tồn tại thật trên ổ đĩa"
        else:
            f_st = "MISMATCH"
            f_det = f"Chỉ {valid_files}/{len(dlvs)} tệp sản phẩm tồn tại thật"
        counts[f_st] += 1
        results.append(_record_verification(conn, week_number, aid, "BUSINESS", "deliverable_integrity", "FILESYSTEM_CHECK", float(len(dlvs)), float(valid_files), f_st, f_det, now))

        # Update War Room report judge_status if row exists
        agent_worst = "MISMATCH" if any(r["agent_id"] == aid and r["status"] == "MISMATCH" for r in results) else (
            "UNVERIFIED" if any(r["agent_id"] == aid and r["status"] == "UNVERIFIED" for r in results) else "OK"
        )
        conn.execute(
            "UPDATE war_room_reports SET judge_status = ? WHERE week_number = ? AND agent_id = ?",
            (agent_worst, week_number, aid),
        )

    return {
        "supervisor": "BUSINESS_JUDGE",
        "agents_checked": len(agents),
        "counts": counts,
        "reconciled_agents": reconciled_agents,
        "checks": results,
    }


def run_trading_judge(conn: Any, week_number: int, cfg: SystemConfig) -> dict[str, Any]:
    """Supervisor 2A — Trading Judge (100% deterministic code, ZERO AI)."""
    now = utc_now_iso()
    agents = rows_to_dicts(
        conn.execute(
            "SELECT * FROM agents WHERE status = 'ACTIVE' AND archetype IN ('QUANT_MOMENTUM','QUANT_MEAN_REV') ORDER BY id"
        ).fetchall()
    )
    results: list[dict[str, Any]] = []
    counts = {"OK": 0, "UNVERIFIED": 0, "MISMATCH": 0}
    reconciled_agents = 0

    for a in agents:
        aid = a["id"]
        trades = rows_to_dicts(
            conn.execute("SELECT * FROM paper_trades WHERE agent_id = ? ORDER BY id ASC", (aid,)).fetchall()
        )
        verified_total_pnl = 0.0
        bad_math = 0
        offline_trades = 0

        for t in trades:
            src = str(t.get("market_source") or "")
            if not src.startswith("LIVE_"):
                offline_trades += 1
                continue
            ep = float(t["entry_price"] or 0.0)
            tp = float(t["tp"] or 0.0)
            sl = float(t["sl"] or 0.0)
            side = t["side"]
            # Check structural sanity of TP/SL
            if ep <= 0 or (side == "LONG" and not (sl < ep < tp)) or (side == "SHORT" and not (tp < ep < sl)):
                bad_math += 1
                continue
            if t["status"] == "CLOSED":
                xp = float(t["exit_price"] or 0.0)
                notional = float(t["notional_usd"] or 0.0)
                raw_ret = ((xp - ep) / ep) if side == "LONG" else ((ep - xp) / ep)
                expected_pnl = round(notional * raw_ret - notional * ROUND_TRIP_FEE_RATE, 2)
                recorded_pnl = round(float(t["pnl_usd"] or 0.0), 2)
                if abs(expected_pnl - recorded_pnl) > 0.08:
                    bad_math += 1
                else:
                    verified_total_pnl = round(verified_total_pnl + recorded_pnl, 2)

        stats = get_trading_agent_stats(conn, aid, cfg)
        claimed_total = round(float(a["total_paper_usd"] or 0.0), 2)
        if bad_math > 0:
            st = "MISMATCH"
            detail = f"Phát hiện {bad_math} lệnh sai cấu trúc TP/SL hoặc lệch công thức P&L → đồng bộ về ${verified_total_pnl:+.2f}"
            conn.execute(
                "UPDATE agents SET total_paper_usd = ?, weekly_paper_usd = ?, updated_at = ? WHERE id = ?",
                (verified_total_pnl, stats["weekly_pnl_usd"], now, aid),
            )
            _apply_mismatch_strike(conn, aid, cfg, now)
            reconciled_agents += 1
        elif offline_trades > 0 and len(trades) == offline_trades:
            st = "UNVERIFIED"
            detail = f"{offline_trades} lệnh chạy ở chế độ OFFLINE không tính vào thành tích thật"
        elif abs(claimed_total - verified_total_pnl) > 0.05:
            # Clean migration from old v6 rng.gauss residue -> reset honestly to verified candle P&L
            st = "OK"
            detail = f"Đã làm sạch P&L ảo cũ (${claimed_total:+.2f}) → chốt đúng P&L nến thật ${verified_total_pnl:+.2f} ({stats['closed_trades_count']} lệnh đóng)"
            conn.execute(
                "UPDATE agents SET total_paper_usd = ?, weekly_paper_usd = ?, weekly_fitness_usd = ?, updated_at = ? WHERE id = ?",
                (verified_total_pnl, stats["weekly_pnl_usd"], stats["weekly_pnl_usd"], now, aid),
            )
            reconciled_agents += 1
        else:
            st = "OK"
            detail = (
                f"100% lệnh khớp nến thật: {stats['closed_trades_count']} lệnh đóng, "
                f"{1 if stats['open_trade'] else 0} lệnh đang mở, P&L ${verified_total_pnl:+.2f}"
            )

        counts[st] += 1
        results.append(
            _record_verification(
                conn, week_number, aid, "TRADING", "candle_verified_pnl", "BINANCE_PUBLIC_KLINES",
                claimed_total, verified_total_pnl, st, detail, now,
            )
        )
        conn.execute(
            "UPDATE war_room_reports SET judge_status = ? WHERE week_number = ? AND agent_id = ?",
            (st, week_number, aid),
        )

    return {
        "supervisor": "TRADING_JUDGE",
        "agents_checked": len(agents),
        "counts": counts,
        "reconciled_agents": reconciled_agents,
        "checks": results,
    }


def _score_business_bfs(
    agent: dict[str, Any],
    lc: dict[str, Any],
    sds: float,
    mem_count: int,
    dlv_count: int,
    pub_count: int,
    ai_turns_used: int,
    ai_authored_wr: bool,
    cfg: SystemConfig,
) -> tuple[float, dict[str, float], list[str]]:
    """Compute 6-dimension Business Fitness Score (0-100) using ONLY Judge-verified metrics."""
    real_usd = float(agent["weekly_real_usd"] or 0.0)
    tot_usd = float(agent["total_real_usd"] or 0.0)
    orders = int(agent["weekly_orders"] or 0)
    tot_orders = int(agent["total_orders"] or 0)
    traffic = int(agent["weekly_traffic"] or 0)
    clicks = int(agent["weekly_outbound_clicks"] or 0)

    # 1. Real Profit & Cashflow (0-100; $100/week -> 100)
    d_profit = min(100.0, (real_usd / 100.0) * 100.0) if real_usd > 0 else 0.0

    # 2. Acquisition & Conversion (0-100: verified traffic + clicks + orders + active distribution)
    d_acq = min(100.0, traffic * 0.8 + clicks * 3.0 + orders * 25.0 + min(30.0, pub_count * 10.0))

    # 3. Repeatability & Scale (0-100: multi-order & multi-channel repeatability)
    d_repeat = min(100.0, (tot_orders * 22.0) + (15.0 if tot_usd > 0 and dlv_count >= 2 else 0.0))

    # 4. Capital & AI Quota Efficiency (0-100: verified deliverables & results per AI turn)
    turns = max(1, ai_turns_used)
    d_eff = min(100.0, ((real_usd * 4.0 + traffic * 0.6 + dlv_count * 18.0 + pub_count * 8.0) / turns))

    # 5. Learning Speed from Experiments (0-100: Private Memory entries + War Room reflection)
    d_learn = min(100.0, mem_count * 16.0 + (25.0 if ai_authored_wr else 0.0))

    # 6. Strategic Independence & Diversity (0-100 directly from SDS)
    d_sds = max(0.0, min(100.0, float(sds)))

    w = dict(cfg.bfs_weights)
    phase = str(lc.get("phase") or "EXPLORATION").upper()
    if phase == "EXPLORATION":
        # Per v7 Section 8.1: in Exploration, Real Profit & Repeatability weights shift to Acq / Efficiency / Learning / SDS
        w["real_profit"] = 0.0
        w["repeatability_scale"] = 0.0
        rem_sum = sum(w.values()) or 1.0
        w = {k: v / rem_sum for k, v in w.items()}

    bfs = (
        d_profit * w.get("real_profit", 0.0)
        + d_acq * w.get("acquisition_conversion", 0.0)
        + d_repeat * w.get("repeatability_scale", 0.0)
        + d_eff * w.get("capital_quota_efficiency", 0.0)
        + d_learn * w.get("learning_speed", 0.0)
        + d_sds * w.get("strategic_diversity", 0.0)
    )
    breakdown = {
        "real_profit": round(d_profit, 1),
        "acquisition_conversion": round(d_acq, 1),
        "repeatability_scale": round(d_repeat, 1),
        "capital_quota_efficiency": round(d_eff, 1),
        "learning_speed": round(d_learn, 1),
        "strategic_diversity": round(d_sds, 1),
    }

    flaws: list[str] = []
    if real_usd <= 0 and phase == "EXPLOITATION":
        flaws.append("Đã sang Exploitation nhưng doanh thu thật tuần = $0.00")
    if traffic == 0 and pub_count == 0:
        flaws.append("Chưa có lượt phân phối / traffic độc lập nào — cần kích hoạt kênh đúng tệp & GoatCounter")
    elif traffic == 0:
        flaws.append(f"Đã phát hành {pub_count} lần nhưng traffic GoatCounter = 0 (cần gắn mã đo hoặc đổi góc tiếp cận)")
    if dlv_count == 0:
        flaws.append("Chưa có sản phẩm cuối hoàn chỉnh nào tồn tại")
    if d_sds < 30.0:
        flaws.append(f"Chiến lược có nguy cơ trùng lặp quần thể (SDS={d_sds:.1f}/100)")
    if not flaws:
        flaws.append("Đang tiến triển đúng lộ trình; tiếp tục kiểm chứng tỷ lệ chuyển đổi thực")

    return round(bfs, 2), breakdown, flaws


def run_business_critic(conn: Any, week_number: int, cfg: SystemConfig) -> dict[str, Any]:
    """Supervisor 1B — Business Critic (6-Dimension BFS + Structured Flaw Critique)."""
    now = utc_now_iso()
    agents = rows_to_dicts(
        conn.execute(
            "SELECT * FROM agents WHERE status = 'ACTIVE' AND archetype NOT IN ('QUANT_MOMENTUM','QUANT_MEAN_REV') ORDER BY id"
        ).fetchall()
    )
    scored: list[dict[str, Any]] = []
    for a in agents:
        aid = a["id"]
        lc = dict(conn.execute("SELECT * FROM lifecycle WHERE agent_id = ?", (aid,)).fetchone() or {})
        dna_row = conn.execute("SELECT sds_score FROM agent_dna WHERE agent_id = ?", (aid,)).fetchone()
        sds = float(dna_row["sds_score"] if dna_row else 50.0)
        mem_cnt = int(conn.execute("SELECT COUNT(*) AS c FROM agent_memory WHERE agent_id = ?", (aid,)).fetchone()["c"])
        dlv_cnt = int(conn.execute("SELECT COUNT(*) AS c FROM deliverables WHERE agent_id = ? AND status != 'ARCHIVED_PIVOT'", (aid,)).fetchone()["c"])
        pub_cnt = int(
            conn.execute(
                """
                SELECT COUNT(*) AS c FROM publish_logs p
                JOIN deliverables d ON (p.target_ref = d.id OR p.target_ref LIKE d.id || ':%')
                WHERE d.agent_id = ? AND p.status = 'OK'
                  AND p.provider IN ('DEVTO','HASHNODE','PINTEREST','BLUESKY','TELEGRAM_CHANNEL')
                """,
                (aid,),
            ).fetchone()["c"]
        )
        b_row = conn.execute(
            "SELECT COALESCE(SUM(ai_turns_used), 0) AS u FROM budget_ledger WHERE week_number = ? AND agent_id = ?",
            (week_number, aid),
        ).fetchone()
        turns_used = int(b_row["u"] or 0)
        wr_row = conn.execute(
            "SELECT ai_authored FROM war_room_reports WHERE week_number = ? AND agent_id = ?",
            (week_number, aid),
        ).fetchone()
        ai_authored = bool(wr_row and int(wr_row["ai_authored"] or 0) == 1)

        bfs, breakdown, flaws = _score_business_bfs(a, lc, sds, mem_cnt, dlv_cnt, pub_cnt, turns_used, ai_authored, cfg)
        notes = " | ".join(flaws)
        conn.execute(
            "UPDATE lifecycle SET bfs_score = ?, sds_score = ?, updated_at = ? WHERE agent_id = ?",
            (bfs, round(sds, 2), now, aid),
        )
        conn.execute(
            "UPDATE agents SET weekly_fitness_usd = ?, updated_at = ? WHERE id = ?",
            (bfs, now, aid),
        )
        conn.execute(
            "UPDATE war_room_reports SET critic_notes = ?, bfs_score = ?, bfs_breakdown_json = ?, sds_score = ? WHERE week_number = ? AND agent_id = ?",
            (notes, bfs, json.dumps(breakdown, ensure_ascii=False), round(sds, 2), week_number, aid),
        )
        scored.append({"agent_id": aid, "bfs": bfs, "sds": round(sds, 2), "breakdown": breakdown, "critic_notes": notes})

    scored.sort(key=lambda x: x["bfs"], reverse=True)
    return {"supervisor": "BUSINESS_CRITIC", "evaluated": len(scored), "rankings": scored}


def run_trading_critic(conn: Any, week_number: int, cfg: SystemConfig) -> dict[str, Any]:
    """Supervisor 2B — Trading Critic (Real-Candle Performance, Drawdown, Sample Size >=20, SDS)."""
    now = utc_now_iso()
    agents = rows_to_dicts(
        conn.execute(
            "SELECT * FROM agents WHERE status = 'ACTIVE' AND archetype IN ('QUANT_MOMENTUM','QUANT_MEAN_REV') ORDER BY id"
        ).fetchall()
    )
    scored: list[dict[str, Any]] = []
    for a in agents:
        aid = a["id"]
        stats = get_trading_agent_stats(conn, aid, cfg)
        dna_row = conn.execute("SELECT sds_score FROM agent_dna WHERE agent_id = ?", (aid,)).fetchone()
        sds = float(dna_row["sds_score"] if dna_row else 50.0)
        mem_cnt = int(conn.execute("SELECT COUNT(*) AS c FROM agent_memory WHERE agent_id = ?", (aid,)).fetchone()["c"])

        # Component scores (0-100)
        roi_score = max(0.0, min(100.0, 50.0 + stats["roi_pct"] * 4.0))
        risk_score = max(0.0, min(100.0, 70.0 + stats["sharpe_proxy"] * 12.0 - stats["max_drawdown_pct"] * 3.0))
        sample_conf = min(1.0, stats["closed_trades_count"] / max(1.0, float(cfg.trading_min_trades_for_eval)))
        sample_score = round(sample_conf * 100.0, 1)
        learn_score = min(100.0, mem_cnt * 20.0 + stats["tot_trades"] * 5.0)
        sds_score = max(0.0, min(100.0, sds))

        # Blend: when sample_conf is low, weight discipline/learning/SDS more so we don't overfit 1 lucky trade
        bfs = round(
            roi_score * (0.35 * sample_conf + 0.10)
            + risk_score * (0.25 * sample_conf + 0.10)
            + sample_score * 0.15
            + learn_score * (0.20 - 0.10 * sample_conf)
            + sds_score * (0.20 - 0.05 * sample_conf),
            2,
        )
        breakdown = {
            "candle_roi": round(roi_score, 1),
            "risk_sharpe_dd": round(risk_score, 1),
            "sample_maturity": sample_score,
            "learning_speed": round(learn_score, 1),
            "strategic_diversity": round(sds_score, 1),
        }

        flaws: list[str] = []
        if not stats["sample_ready"]:
            flaws.append(f"Mới đóng {stats['closed_trades_count']}/{cfg.trading_min_trades_for_eval} lệnh nến thật — chưa đủ mẫu để kết luận")
        if stats["max_drawdown_pct"] > 10.0:
            flaws.append(f"Drawdown cao ({stats['max_drawdown_pct']:.1f}%) — cần siết Stop-Loss hoặc giảm size")
        if stats["closed_trades_count"] >= 5 and stats["win_rate"] < 35.0:
            flaws.append(f"Tỷ lệ thắng thấp ({stats['win_rate']:.1f}%) — cần xem lại ngưỡng vào lệnh")
        if stats["tot_trades"] == 0:
            flaws.append("Chưa có lệnh nào khớp nến thật — đang chờ tín hiệu chạm ngưỡng")
        if not flaws:
            flaws.append(f"Chiến lược ổn định (ROI {stats['roi_pct']:+.2f}%, Win {stats['win_rate']:.0f}%, DD {stats['max_drawdown_pct']:.1f}%)")
        notes = " | ".join(flaws)

        conn.execute(
            "UPDATE lifecycle SET bfs_score = ?, sds_score = ?, updated_at = ? WHERE agent_id = ?",
            (bfs, round(sds_score, 2), now, aid),
        )
        conn.execute(
            "UPDATE agents SET weekly_fitness_usd = ?, updated_at = ? WHERE id = ?",
            (bfs, now, aid),
        )
        conn.execute(
            "UPDATE war_room_reports SET critic_notes = ?, bfs_score = ?, bfs_breakdown_json = ?, sds_score = ? WHERE week_number = ? AND agent_id = ?",
            (notes, bfs, json.dumps(breakdown, ensure_ascii=False), round(sds_score, 2), week_number, aid),
        )
        scored.append({"agent_id": aid, "bfs": bfs, "sds": round(sds_score, 2), "stats": stats, "breakdown": breakdown, "critic_notes": notes})

    scored.sort(key=lambda x: x["bfs"], reverse=True)
    return {"supervisor": "TRADING_CRITIC", "evaluated": len(scored), "rankings": scored}


def run_all_supervisors(week_number: int | None = None) -> dict[str, Any]:
    """Run all 4 Supervisors (Business Judge + Critic, Trading Judge + Critic) in strict order."""
    init_db()
    cfg = load_config()
    with db_session() as conn:
        wk = week_number or int(get_state(conn, "current_week", "1"))
        bj = run_business_judge(conn, wk, cfg)
        tj = run_trading_judge(conn, wk, cfg)
        bc = run_business_critic(conn, wk, cfg)
        tc = run_trading_critic(conn, wk, cfg)
    return {
        "week_number": wk,
        "business_judge": {k: v for k, v in bj.items() if k != "checks"},
        "trading_judge": {k: v for k, v in tj.items() if k != "checks"},
        "business_critic": bc,
        "trading_critic": tc,
    }
