"""APEX-50 v7 1-Link Owner Command Center Dashboard Renderer.

Renders all 7 Section-17 blocks in plain Vietnamese at `public_site/dashboard/index.html` + `data.json`:
  1. Evolution Controller (Fair Quota Allocation, 70/30 Treasury, Phase 2 Scale Progress).
  2. 4 Supervisors (Business Judge/Critic + Trading Judge/Critic + Red-Flag Verification Log).
  3. Plain-Vietnamese Owner Control Panel (BFS presets, Exploration windows, Fair AI Turns, Mutation).
  4. 8 Active Business Agents (Phase, Protection Days, BFS 6-dim, SDS, Quota, expandable 5-Group DNA + Owner-Only Private Memory).
  5. 4 Active Real-Candle Trading Agents (Binance OHLC paper_trades, Entry/TP/SL, Sample X/20, Drawdown, BFS/SDS, expandable DNA + Memory).
  6. Collective Memory (Level 1 Public + Level 2 Competitive structured reports).
  7. Weekly War Room (7-Question Reports + Judge/Critic Notes) + Lineage Tree + 38 Archived Research Reserve Agents.
"""

from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from typing import Any

from .brands import BRANDS, BUSINESS_BRAND_ORDER, get_channel_fit_for_item, infer_brand_for_agent
from .config import PUBLIC_SITE_DIR, SystemConfig
from .controller import allocate_weekly_quota, get_controller_snapshot
from .db import get_state, rows_to_dicts
from .lifecycle import exploration_status
from .memory import get_owner_private_memory
from .trading_lab import get_trading_agent_stats


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def _dna_details_html(dna: dict[str, Any], priv_mem: list[dict[str, Any]], parent_ids: list[str], mut_log: list[dict[str, Any]]) -> str:
    if not dna:
        return "<small style='color:var(--muted)'>Chưa có DNA</small>"
    groups_html = []
    for gname in ("Personality", "Intelligence", "Business", "Execution", "Adaptation"):
        g = dna.get(gname) or {}
        kv = " • ".join(f"<code>{_esc(k)}</code>: {_esc(v)}" for k, v in g.items())
        groups_html.append(f"<div style='margin:.22rem 0'><strong>{_esc(gname)}:</strong> <span style='color:var(--muted)'>{kv}</span></div>")
    mem_items = []
    for m in priv_mem[:6]:
        c = m.get("content") or {}
        c_txt = "; ".join(f"{k}: {v}" for k, v in list(c.items())[:4])
        v_tag = "✓" if m.get("verified") else "○"
        mem_items.append(f"<li><code>[{_esc(m['kind'])} {v_tag}]</code> {_esc(str(m['created_at'])[:10])} — {_esc(c_txt[:180])}</li>")
    mem_html = f"<ul style='margin:.35rem 0 0;padding-left:1.1rem;font-size:.75rem;color:var(--muted)'>{''.join(mem_items) or '<li>Chưa có bản ghi</li>'}</ul>"
    par_txt = f"Cha mẹ: <code>{', '.join(parent_ids)}</code>" if parent_ids else "Thế hệ G1 gốc"
    mut_txt = f" • Đột biến: {len(mut_log)} thay đổi" if mut_log else ""
    return (
        f"<details class='dna-exp'><summary>🧬 Xem DNA 5 nhóm &amp; Private Memory ({len(priv_mem)})</summary>"
        f"<div class='dna-body'><div style='font-size:.74rem;color:var(--acc);margin-bottom:.3rem'>{par_txt}{mut_txt}</div>"
        f"{''.join(groups_html)}"
        f"<div style='margin-top:.45rem;font-weight:700;font-size:.75rem;color:#fbbf24'>🔒 Private Memory (Chỉ Chủ Nhân &amp; Controller thấy):</div>{mem_html}</div></details>"
    )


def build_v7_dashboard(
    conn: Any,
    cfg: SystemConfig,
    now: str,
    current_week: int,
    phase0_start: str,
    brand_items: dict[str, list[dict[str, Any]]],
    prepared: list[dict[str, Any]],
    all_urls: list[str],
    gumroad_live_products: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build `public_site/dashboard/index.html` and `public_site/dashboard/data.json` for APEX-50 v7."""
    allocate_weekly_quota(conn, current_week, cfg)
    ctrl = get_controller_snapshot(conn, cfg)
    now_dt = datetime.now(timezone.utc)

    cycles = rows_to_dicts(conn.execute("SELECT * FROM weekly_cycles ORDER BY week_number DESC LIMIT 12").fetchall())
    real_t = conn.execute(
        "SELECT COALESCE(SUM(gross_usd),0) AS g, COALESCE(SUM(reinvest_usd),0) AS r, COALESCE(SUM(owner_usd),0) AS o FROM treasury_ledger WHERE ledger_type='REAL'"
    ).fetchone()
    tot_tr = conn.execute("SELECT COALESCE(SUM(total_traffic),0) AS t, COALESCE(SUM(total_orders),0) AS o FROM agents").fetchone()

    biz_agents = rows_to_dicts(
        conn.execute(
            """
            SELECT a.*, l.phase, l.model_type, l.exploration_days, l.protected_until,
                   l.status AS lc_status, l.mismatch_strikes, l.bfs_score, l.sds_score,
                   d.dna_json, d.dna_version, d.parent_ids_json, d.mutation_log_json,
                   COALESCE(b.ai_turns_allocated, ?) AS turns_alloc,
                   COALESCE(b.ai_turns_used, 0) AS turns_used
            FROM agents a
            LEFT JOIN lifecycle l ON l.agent_id = a.id
            LEFT JOIN agent_dna d ON d.agent_id = a.id
            LEFT JOIN budget_ledger b ON b.agent_id = a.id AND b.week_number = ?
            WHERE a.status = 'ACTIVE' AND a.archetype NOT IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')
            ORDER BY COALESCE(l.bfs_score, 0) DESC, a.weekly_real_usd DESC, a.id ASC
            """,
            (cfg.ai_turns_per_business_agent_weekly, current_week),
        ).fetchall()
    )

    quant_agents = rows_to_dicts(
        conn.execute(
            """
            SELECT a.*, l.phase, l.model_type, l.exploration_days, l.protected_until,
                   l.status AS lc_status, l.mismatch_strikes, l.bfs_score, l.sds_score,
                   d.dna_json, d.dna_version, d.parent_ids_json, d.mutation_log_json
            FROM agents a
            LEFT JOIN lifecycle l ON l.agent_id = a.id
            LEFT JOIN agent_dna d ON d.agent_id = a.id
            WHERE a.status = 'ACTIVE' AND a.archetype IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')
            ORDER BY COALESCE(l.bfs_score, 0) DESC, a.total_paper_usd DESC, a.id ASC
            """
        ).fetchall()
    )

    reserve_agents = rows_to_dicts(
        conn.execute(
            """
            SELECT a.id, a.codename, a.archetype, a.status, l.division, l.reserve_cycles, l.bfs_score, l.sds_score, a.genome_json
            FROM agents a LEFT JOIN lifecycle l ON l.agent_id = a.id
            WHERE a.status IN ('RESEARCH_RESERVE', 'TERMINATED')
            ORDER BY CASE WHEN a.status='RESEARCH_RESERVE' THEN 0 ELSE 1 END, a.id ASC
            """
        ).fetchall()
    )

    war_room_rows = rows_to_dicts(
        conn.execute(
            "SELECT * FROM war_room_reports WHERE week_number = ? ORDER BY division ASC, bfs_score DESC, agent_id ASC",
            (current_week,),
        ).fetchall()
    )
    if not war_room_rows and current_week > 1:
        war_room_rows = rows_to_dicts(
            conn.execute(
                "SELECT * FROM war_room_reports WHERE week_number = ? ORDER BY division ASC, bfs_score DESC, agent_id ASC",
                (current_week - 1,),
            ).fetchall()
        )
    wr_map = {r["agent_id"]: r for r in war_room_rows}

    lineage_rows = rows_to_dicts(
        conn.execute("SELECT * FROM mutation_logs ORDER BY id DESC LIMIT 20").fetchall()
    )
    recent_logs = rows_to_dicts(
        conn.execute("SELECT provider, target_ref, status, detail, created_at FROM publish_logs ORDER BY id DESC LIMIT 15").fetchall()
    )
    recent_dirs = rows_to_dicts(
        conn.execute("SELECT id, category, command_text, status, created_at FROM owner_directives ORDER BY id DESC LIMIT 6").fetchall()
    )

    # Latest live market prices from last daily run for unrealized P&L display
    latest_prices: dict[str, float] = {}
    last_dr = conn.execute("SELECT market_source, market_snapshot_json FROM daily_runs ORDER BY id DESC LIMIT 1").fetchone()
    last_mkt_source = last_dr["market_source"] if last_dr else "CHƯA CHẠY"
    if last_dr:
        try:
            snap_m = json.loads(last_dr["market_snapshot_json"] or "{}")
            for sym, val in snap_m.items():
                if isinstance(val, dict) and val.get("price"):
                    latest_prices[sym] = float(val["price"])
        except Exception:
            pass

    # Marketing count per deliverable
    mkt_counts: dict[str, int] = {}
    for pr in conn.execute(
        "SELECT target_ref FROM publish_logs WHERE provider IN ('DEVTO','HASHNODE','PINTEREST','BLUESKY','TELEGRAM_CHANNEL') AND status='OK'"
    ).fetchall():
        base_ref = str(pr["target_ref"]).split(":")[0]
        mkt_counts[base_ref] = mkt_counts.get(base_ref, 0) + 1

    agent_dlv_map: dict[str, dict[str, Any]] = {}
    for it in prepared:
        aid = it["dlv"]["agent_id"]
        if aid not in agent_dlv_map:
            agent_dlv_map[aid] = it

    # Compute real-candle Trading stats for the 4 active Trading agents
    cap_per_q = float(cfg.paper_notional_per_quant_agent_usd or 650.0)
    q_stats_map: dict[str, dict[str, Any]] = {}
    q_total_closed = 0
    for q in quant_agents:
        st = get_trading_agent_stats(conn, q["id"], cfg, latest_prices=latest_prices)
        q_stats_map[q["id"]] = st
        q_total_closed += st["closed_trades_count"]

    q_total_cap = round(cap_per_q * len(quant_agents), 2)
    q_total_eq = round(sum(q_stats_map[q["id"]]["equity"] for q in quant_agents), 2)
    q_total_unr = round(sum(q_stats_map[q["id"]]["unrealized_pnl_usd"] for q in quant_agents), 2)
    q_total_pnl = round(q_total_eq - q_total_cap, 2)
    q_total_roi = round((q_total_pnl / max(1.0, q_total_cap)) * 100.0, 2)

    start_dt = datetime.strptime(phase0_start, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    p0_day = min(cfg.phase0_duration_days, max(1, (now_dt - start_dt).days + 1))
    gr_live_cnt = len(gumroad_live_products)
    reinvest_usd = round(float(real_t["r"]), 2)
    p2_pct = min(100, int(round((reinvest_usd / max(1.0, cfg.phase2_scale_unlock_usd)) * 100)))

    vc = ctrl["verification_counts"]
    biz_ok, biz_unv, biz_mis = vc["BUSINESS"]["OK"], vc["BUSINESS"]["UNVERIFIED"], vc["BUSINESS"]["MISMATCH"]
    trd_ok, trd_unv, trd_mis = vc["TRADING"]["OK"], vc["TRADING"]["UNVERIFIED"], vc["TRADING"]["MISMATCH"]

    # Export data.json
    snap_data = {
        "updated_at": now,
        "version": "v7-evolution-controller-fair-12",
        "current_week": current_week,
        "phase0_day": p0_day,
        "active_total": len(biz_agents) + len(quant_agents),
        "business_agents_active": len(biz_agents),
        "trading_agents_active": len(quant_agents),
        "research_reserve_count": sum(1 for r in reserve_agents if r["status"] == "RESEARCH_RESERVE"),
        "eliminated_count": sum(1 for r in reserve_agents if r["status"] == "TERMINATED"),
        "quota_allocated": ctrl["quota_allocated"],
        "quota_used": ctrl["quota_used"],
        "verification_counts": vc,
        "trading_market_source": last_mkt_source,
        "trading_capital_usd": q_total_cap,
        "trading_equity_usd": q_total_eq,
        "trading_realized_pnl_usd": q_total_pnl,
        "trading_unrealized_pnl_usd": q_total_unr,
        "trading_closed_trades": q_total_closed,
        "real_gross_usd": round(float(real_t["g"]), 2),
        "real_reinvest_70_usd": reinvest_usd,
        "real_owner_30_usd": round(float(real_t["o"]), 2),
        "phase2_unlock_usd": cfg.phase2_scale_unlock_usd,
        "total_traffic": int(tot_tr["t"] or 0),
        "total_orders": int(tot_tr["o"] or 0),
        "gumroad_live_products": gr_live_cnt,
        "published_urls": len(all_urls) + 2,
        "weekly_cycles": cycles,
    }
    (PUBLIC_SITE_DIR / "dashboard" / "data.json").write_text(
        json.dumps(snap_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Build 8 Business Agent rows
    biz_rows_html: list[str] = []
    for idx, a in enumerate(biz_agents, 1):
        aid = a["id"]
        g = a.get("genome") or {}
        dna = a.get("dna") or {}
        bslug = g.get("brand_slug") or infer_brand_for_agent(a, g)
        bname = BRANDS.get(bslug, {}).get("name", bslug)
        it = agent_dlv_map.get(aid)
        dlv_id = it["dlv"]["id"] if it else ""
        prod_cell = (
            f'<a href="../{_esc(it["rel"])}" target="_blank">{_esc(it["dlv"]["title"])}</a>'
            if it else _esc(g.get("ai_last_product") or "Tự chọn theo DNA")
        )
        fit = get_channel_fit_for_item(bslug, it["dlv"]["title"] if it else "", g.get("ai_niche", ""))
        prot, days_rem = exploration_status(a, now_dt)
        lc_st = str(a.get("lc_status") or "CHALLENGER")
        st_cls = "st-win" if lc_st == "SURVIVOR" else ("st-test" if lc_st == "CHALLENGER" else "st-risk")
        phase_txt = (
            f"Exploration • Bảo vệ {days_rem}/{a.get('exploration_days',14)}d ({_esc(a.get('model_type',''))})"
            if prot else f"{_esc(a.get('phase','EXPLOITATION'))} ({_esc(a.get('model_type',''))})"
        )
        wr = wr_map.get(aid) or {}
        critic_note = str(wr.get("critic_notes") or "Chờ Critic tổng kết chu kỳ")
        bfs = float(a.get("bfs_score") or 0.0)
        sds = float(a.get("sds_score") or 50.0)
        priv_mem = get_owner_private_memory(conn, aid, limit=8)
        parent_ids = a.get("parent_ids") or []
        mut_log = a.get("mutation_log") or []
        dna_html = _dna_details_html(dna, priv_mem, parent_ids, mut_log)
        mkt_sent = mkt_counts.get(dlv_id, 0)

        biz_rows_html.append(
            f"<tr>"
            f"<td><strong>#{idx} {_esc(aid)}</strong><br><span class='st {st_cls}'>{_esc(lc_st)}</span><br><small style='color:var(--muted)'>{phase_txt}</small></td>"
            f"<td><strong>{_esc(bname)}</strong><br>{prod_cell}<br><small style='color:var(--muted)'>{_esc(', '.join(fit['target_platforms'][:2]))} • MKT {mkt_sent}/4</small>{dna_html}</td>"
            f"<td><strong style='font-size:.98rem;color:#38bdf8'>{bfs:.1f}</strong><small>/100</small><br><small style='color:var(--muted)'>SDS đa dạng: <strong>{sds:.0f}</strong></small></td>"
            f"<td><strong>{int(a['turns_used'])}/{int(a['turns_alloc'])}</strong> lượt<br><small style='color:var(--muted)'>Công bằng tuần</small></td>"
            f"<td><strong>${float(a['weekly_real_usd']):.2f}</strong><br><small style='color:var(--muted)'>{int(a['weekly_traffic'])} traffic • {int(a['weekly_orders'])} đơn</small></td>"
            f"<td style='font-size:.76rem;color:var(--muted);max-width:260px'>{_esc(critic_note[:180])}</td>"
            f"</tr>"
        )

    # Build 4 Real-Candle Trading Agent rows
    trd_rows_html: list[str] = []
    for idx, q in enumerate(quant_agents, 1):
        aid = q["id"]
        g = q.get("genome") or {}
        dna = q.get("dna") or {}
        st = q_stats_map[aid]
        op = st.get("open_trade")
        strat_lbl = "Momentum (EMA/Breakout)" if q["archetype"] == "QUANT_MOMENTUM" else "Mean-Rev (RSI/Z-Score)"
        pair = str(op["pair"]) if op else str(g.get("asset_pair", "BTCUSDT"))
        if op:
            side_b = '<span class="st st-win">LONG</span>' if op["side"] == "LONG" else '<span class="st st-risk">SHORT</span>'
            pos_txt = (
                f"{side_b} <code>{_esc(op['pair'])}</code> @ <strong>${float(op['entry_price']):,.2f}</strong><br>"
                f"<small style='color:var(--muted)'>TP ${float(op['tp']):,.2f} / SL ${float(op['sl']):,.2f} • Tạm tính {st['unrealized_pnl_usd']:+.2f}$</small>"
            )
        else:
            pos_txt = (
                f"<span class='st st-test'>ĐỨNG NGOÀI</span> <code>{_esc(pair)}</code><br>"
                f"<small style='color:var(--muted)'>TP +{float(g.get('take_profit_pct',6)):.1f}% / SL -{float(g.get('stop_loss_pct',2.5)):.1f}%</small>"
            )
        sample_cls = "st-win" if st["sample_ready"] else "st-test"
        sample_lbl = f"Đủ mẫu ({st['closed_trades_count']}/{st['min_trades_required']})" if st["sample_ready"] else f"Chờ mẫu ({st['closed_trades_count']}/{st['min_trades_required']} lệnh)"
        bfs = float(q.get("bfs_score") or 0.0)
        sds = float(q.get("sds_score") or 50.0)
        lc_st = str(q.get("lc_status") or "CHALLENGER")
        st_cls = "st-win" if lc_st == "SURVIVOR" else "st-test"
        wr = wr_map.get(aid) or {}
        critic_note = str(wr.get("critic_notes") or "Đang tích lũy lệnh nến thật")
        priv_mem = get_owner_private_memory(conn, aid, limit=6)
        dna_html = _dna_details_html(dna, priv_mem, q.get("parent_ids") or [], q.get("mutation_log") or [])
        pnl_color = "#34d399" if st["total_pnl_usd"] >= 0 else "#fb7185"

        trd_rows_html.append(
            f"<tr>"
            f"<td><strong>#{idx} {_esc(aid)}</strong><br><span class='st {st_cls}'>{_esc(lc_st)}</span><br><small style='color:var(--muted)'>{_esc(strat_lbl)}</small></td>"
            f"<td><strong>${st['equity']:,.2f}</strong> <small style='color:{pnl_color}'>({st['roi_pct']:+.2f}%)</small><br><small style='color:var(--muted)'>Vốn ${st['capital']:.0f} • Đã chốt {st['total_pnl_usd']:+.2f}$</small>{dna_html}</td>"
            f"<td>{pos_txt}</td>"
            f"<td><strong>{st['wk_trades']} / {st['mo_trades']} / {st['tot_trades']}</strong><br><span class='st {sample_cls}'>{sample_lbl}</span><br><small style='color:var(--muted)'>Win {st['win_rate']:.0f}% • DD {st['max_drawdown_pct']:.1f}% • Sharpe {st['sharpe_proxy']:.2f}</small></td>"
            f"<td><strong style='color:#38bdf8'>{bfs:.1f}</strong><small>/100</small><br><small style='color:var(--muted)'>SDS: {sds:.0f}</small></td>"
            f"<td style='font-size:.76rem;color:var(--muted);max-width:240px'>{_esc(critic_note[:170])}</td>"
            f"</tr>"
        )

    # Red-flag / verification rows
    red_rows = "".join(
        f"<tr><td><code>{_esc(r['agent_id'])}</code></td><td>{_esc(r['division'])}</td><td><code>{_esc(r['metric_name'])}</code></td>"
        f"<td><span class='st {'st-risk' if r['status']=='MISMATCH' else 'st-warn'}'>{_esc(r['status'])}</span></td>"
        f"<td style='font-size:.78rem;color:var(--muted)'>{_esc(r['detail'])}</td></tr>"
        for r in ctrl["red_flags"]
    ) or "<tr><td colspan='5' style='color:#6ee7b7'>✓ 0 cờ đỏ — Toàn bộ số liệu khớp nguồn độc lập</td></tr>"

    # Collective Memory rows
    cm_rows = "".join(
        f"<tr><td><span class='st {'st-win' if c['result']=='WINNING' else ('st-risk' if c['result']=='FAILED' else 'st-test')}'>{_esc(c['result'])}</span><br><small style='color:var(--muted)'>Cấp {c['level']} • {_esc(c['confidence'])}</small></td>"
        f"<td><strong>{_esc(c['type'])}</strong><br><small style='color:var(--muted)'>{_esc(c['market'])} / {_esc(c['channel'])}</small></td>"
        f"<td style='font-size:.8rem'>{_esc(c['lesson'])}</td>"
        f"<td><code>{_esc(c.get('source_agent') or 'SYSTEM')}</code></td></tr>"
        for c in ctrl["collective_memory"][:24]
    ) or "<tr><td colspan='4'>Chưa có báo cáo trong Bộ nhớ tập thể.</td></tr>"

    # War Room 7-question rows
    wr_rows_html = "".join(
        f"<tr><td><strong>{_esc(w['agent_id'])}</strong><br><small style='color:var(--muted)'>{_esc(w['division'])} • {'AI viết' if w['ai_authored'] else 'Log tự điền'}</small></td>"
        f"<td><span class='st {'st-win' if w['judge_status']=='OK' else ('st-risk' if w['judge_status']=='MISMATCH' else 'st-test')}'>{_esc(w['judge_status'])}</span><br><strong style='color:#38bdf8'>BFS {float(w['bfs_score']):.1f}</strong></td>"
        f"<td style='font-size:.76rem'><strong>1) Thử:</strong> {_esc(w['q1_tried'][:120])}<br><strong>2) Tiêu:</strong> {_esc(w['q2_spent'][:80])} • <strong>3) Khai thu:</strong> ${float(w['q3_claimed_usd']):.2f}<br>"
        f"<strong>4) Học:</strong> {_esc(w['q4_learned'][:120] or '(trống)')} • <strong>6) Tiếp theo:</strong> {_esc(w['q6_next_experiment'][:100] or '(trống)')}</td>"
        f"<td style='font-size:.76rem;color:var(--muted)'>{_esc(w['critic_notes'][:160])}</td></tr>"
        for w in war_room_rows
    ) or "<tr><td colspan='4'>Phiên War Room tuần đầu sẽ tổng kết vào Thứ Hai 09:00 giờ VN (hoặc chạy ngay từ bảng điều khiển).</td></tr>"

    # Lineage / Mutation rows
    lin_rows = "".join(
        f"<tr><td>W{m['week_number']}</td><td><code>{_esc(m['parent_id'])}</code> → <strong><code>{_esc(m['child_id'])}</code></strong></td>"
        f"<td>{_esc(m['child_archetype'])}</td><td style='font-size:.76rem;color:var(--muted)'>{_esc(str(m['mutations_json'])[:160])}</td></tr>"
        for m in lineage_rows
    ) or "<tr><td colspan='4'>Chưa có thế hệ G2 (đang ở giai đoạn Exploration bảo vệ thế hệ đầu tiên).</td></tr>"

    # Reserve archive rows (collapsible)
    res_rows = "".join(
        f"<tr><td><code>{_esc(r['id'])}</code></td><td>{_esc(r.get('division') or '')}</td><td>{_esc(r['archetype'])}</td>"
        f"<td><span class='st {'st-test' if r['status']=='RESEARCH_RESERVE' else 'st-risk'}'>{_esc(r['status'])}</span></td>"
        f"<td style='font-size:.76rem;color:var(--muted)'>0 lượt AI (giữ nguyên dữ liệu lịch sử, sẵn sàng hồi sinh khi Phase 2 ≥ ${cfg.phase2_scale_unlock_usd:.0f})</td></tr>"
        for r in reserve_agents
    )

    # Repo + brand pills
    standalone_repos = [
        ("etsy-2026-profit-offsite-ads-calculator", "MakerMargin • Etsy 2026 Profit & Offsite Ads"),
        ("ai-agent-token-cache-calculator", "DevPilot • AI Agent Multi-Turn Token & Cache"),
        ("freelance-scope-creep-change-order-tool", "ScopeGuard • Freelance Scope Creep & Change Order"),
        ("webhook-hmac-backoff-dst-cron-debugger", "DevPilot • Webhook HMAC + Backoff + DST Cron"),
        ("fastmcp-python-production-starter", "DevPilot • Python FastMCP Production Starter"),
    ]
    repo_pills = "".join(
        f'<div class="d-repo"><strong>{_esc(lbl)}</strong>'
        f'<div style="display:flex;gap:.55rem;flex-wrap:wrap;font-size:.76rem;margin-top:.25rem">'
        f'<a href="https://github.com/kindang01/{slug}" target="_blank" rel="noopener">GitHub Repo ↗</a>'
        f'<a href="https://kindang01.github.io/{slug}/" target="_blank" rel="noopener" style="color:var(--ok)">URL Độc Lập ↗</a>'
        f'</div></div>'
        for slug, lbl in standalone_repos
    )
    brand_pills = "".join(
        f'<a class="d-brand" href="../{bslug}/index.html"><strong>{_esc(BRANDS[bslug]["name"])}</strong><span>{len(brand_items[bslug])} trang Live →</span></a>'
        for bslug in BUSINESS_BRAND_ORDER + ["trade-edge"]
    )
    dir_rows = "".join(
        f"<li><strong>[#{d['id']} • {_esc(d['category'])} • {_esc(d['status'])}]</strong> {_esc(d['command_text'])}</li>"
        for d in recent_dirs
    ) or "<li>Chưa có mệnh lệnh nào.</li>"
    activity_rows = "".join(
        f"<tr><td style='white-space:nowrap;font-size:.76rem;color:var(--muted)'>{_esc(str(lg['created_at'])[:19].replace('T',' '))}</td>"
        f"<td><code>{_esc(lg['provider'])}</code></td><td>{_esc(lg['target_ref'])}</td>"
        f"<td><span class='st {'st-win' if lg['status']=='OK' else 'st-risk'}'>{_esc(lg['status'])}</span></td>"
        f"<td style='font-size:.78rem;color:var(--muted)'>{_esc(str(lg['detail'])[:120])}</td></tr>"
        for lg in recent_logs
    ) or "<tr><td colspan='5'>Chưa có nhật ký</td></tr>"
    cycle_rows = "".join(
        f"<tr><td>W{c['week_number']}</td><td><strong>${c['total_real_usd']:.2f}</strong></td><td>{c.get('total_traffic',0)}</td><td>{c.get('total_orders',0)}</td><td>${c['reinvest_70_real_usd']:.2f} / ${c['owner_30_real_usd']:.2f}</td><td>-{c['killed_count']} / +{c['spawned_count']} → {c['active_after_count']}</td><td>{_esc(c['winning_archetype'])}</td></tr>"
        for c in cycles
    ) or "<tr><td colspan='7'>Chưa chốt tuần nào (Phiên War Room đầu tiên: Thứ Hai 09:00 giờ VN)</td></tr>"

    # Determine selected presets for plain-Vietnamese dropdowns
    cur_profit_w = float(cfg.bfs_weights.get("real_profit", 0.30))
    bfs_sel = "profit_king" if cur_profit_w >= 0.40 else ("growth_discovery" if cur_profit_w <= 0.23 else "balanced")
    cur_dp_days = int(cfg.exploration_days_by_model.get("digital_product", 14))
    exp_sel = "fast" if cur_dp_days <= 11 else ("patient" if cur_dp_days >= 18 else "standard")

    gr_note = (
        f"Gumroad: {gr_live_cnt} SP thật đang bán"
        if gr_live_cnt > 0
        else "Gumroad: 0 SP (đã tự ẩn nút trống — nhận thẳng PayPal USD + USDT 3 mạng)"
    )

    dash_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>APEX-50 v7 — Evolution Controller &amp; Trung Tâm Chỉ Huy Chủ Nhân (8 KD + 4 Trading)</title>
  <style>
    :root{{--bg:#0b101b;--card:#131b2c;--card2:#19243a;--line:#24324c;--ink:#edf2fa;--muted:#94a7c6;--acc:#38bdf8;--ok:#10b981;--warn:#f59e0b;--bad:#f43f5e}}
    *{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.55}}
    a{{color:var(--acc);text-decoration:none}}a:hover{{text-decoration:underline}}
    .wrap{{max-width:1360px;margin:0 auto;padding:1.4rem 1.2rem 4rem}}
    .hero{{background:linear-gradient(135deg,rgba(56,189,248,.16),rgba(16,185,129,.12));border:1px solid rgba(56,189,248,.38);border-radius:16px;padding:1.4rem;margin-bottom:1.2rem}}
    .hero h1{{margin:.3rem 0 .4rem;font-size:clamp(1.3rem,2.4vw,1.9rem)}}
    .kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:.9rem;margin-bottom:1.2rem}}
    .card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:1.05rem}}
    .card span{{font-size:.72rem;font-weight:700;color:var(--muted);text-transform:uppercase}}.card strong{{display:block;font-size:1.42rem;margin:.2rem 0;color:#fff}}
    .brands-strip{{display:grid;grid-template-columns:repeat(auto-fit,minmax(205px,1fr));gap:.75rem;margin-bottom:1rem}}
    .d-brand,.d-repo{{background:var(--card2);border:1px solid var(--line);border-radius:11px;padding:.78rem .9rem;display:flex;flex-direction:column;gap:.2rem}}
    .d-brand:hover{{border-color:var(--acc);text-decoration:none}}.d-brand strong,.d-repo strong{{color:#fff;font-size:.85rem}}.d-brand span{{font-size:.76rem;color:var(--ok)}}
    .panel{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:1.18rem;margin-bottom:1.2rem;overflow-x:auto}}
    .panel h2{{margin:0 0 .3rem;font-size:1.06rem}}
    .panel-sub{{margin:0 0 .85rem;font-size:.82rem;color:var(--muted)}}
    table{{width:100%;border-collapse:collapse;font-size:.8rem}}
    th,td{{padding:.52rem .58rem;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
    th{{color:var(--muted);font-size:.71rem;text-transform:uppercase;white-space:nowrap}}
    .st{{display:inline-block;padding:.14rem .48rem;border-radius:999px;font-size:.69rem;font-weight:800;white-space:nowrap;margin:1px 0}}
    .st-win{{background:rgba(16,185,129,.18);color:#6ee7b7}}.st-test{{background:rgba(56,189,248,.16);color:#7dd3fc}}.st-warn{{background:rgba(245,158,11,.2);color:#fcd34d}}.st-risk{{background:rgba(244,63,94,.2);color:#fda4af}}
    .cmd-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(255px,1fr));gap:.75rem;margin-bottom:.85rem}}
    .cmd-grid label{{display:flex;flex-direction:column;gap:.3rem;font-size:.78rem;font-weight:700;color:var(--muted)}}
    .cmd-grid input,.cmd-grid select{{background:var(--card2);border:1px solid var(--line);border-radius:9px;color:#fff;padding:.52rem .7rem;font:inherit}}
    .btn{{display:inline-flex;align-items:center;gap:.4rem;padding:.58rem 1.05rem;border-radius:10px;font-weight:800;font-size:.83rem;border:1px solid var(--line);background:var(--card2);color:#fff;cursor:pointer}}
    .btn-go{{background:linear-gradient(135deg,#0284c7,#059669);border-color:transparent}}
    .two-col{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:.9rem;margin-bottom:.85rem}}
    .subbox{{background:var(--card2);border:1px solid var(--line);border-radius:11px;padding:.85rem 1rem;font-size:.82rem}}
    .bar-bg{{background:#0b101b;border-radius:999px;height:9px;overflow:hidden;margin:.45rem 0;border:1px solid var(--line)}}
    .bar-fill{{height:100%;background:linear-gradient(90deg,#38bdf8,#10b981)}}
    .dna-exp{{margin-top:.38rem;font-size:.75rem}}
    .dna-exp summary{{cursor:pointer;color:#7dd3fc;font-weight:700;user-select:none}}
    .dna-body{{margin-top:.35rem;padding:.55rem .7rem;background:var(--card2);border:1px solid var(--line);border-radius:9px}}
  </style>
</head>
<body>
  <main class="wrap">
    <section class="hero">
      <div style="font-size:.75rem;font-weight:800;color:#6ee7b7">APEX-50 v7 • EVOLUTION CONTROLLER + 4 GIÁM SÁT VIÊN + DNA 5 NHÓM + BỘ NHỚ 2 TẦNG • NGÀY {p0_day}/{cfg.phase0_duration_days} (TUẦN {current_week})</div>
      <h1>Trung Tâm Chỉ Huy Chủ Nhân — Đội Hình Công Bằng {len(biz_agents)} Kinh Doanh + {len(quant_agents)} Trading Nến Thật</h1>
      <div style="color:var(--muted);font-size:.83rem">Cập nhật: {now} • {_esc(gr_note)} • <a href="../index.html">6 Thương hiệu</a> • <a href="https://dev.to/trung_dang" target="_blank">Dev.to Live ↗</a> • <a href="https://github.com/kindang01/apex50/actions" target="_blank">Cloud Logs ↗</a></div>
    </section>

    <div class="kpis">
      <div class="card"><span>Tiền Thật Đã Kiểm Chứng (Judge)</span><strong>${snap_data['real_gross_usd']:.2f}</strong><small style="color:var(--muted)">Quỹ tái đầu tư 70%: ${reinvest_usd:.2f} • Chủ nhân 30%: ${snap_data['real_owner_30_usd']:.2f}</small></div>
      <div class="card"><span>Đội Hình Công Bằng Phase 0</span><strong>{len(biz_agents)} Kinh Doanh + {len(quant_agents)} Trading</strong><small style="color:var(--muted)">Kho Research Reserve: {snap_data['research_reserve_count']} con (0 quota) • Loại: {snap_data['eliminated_count']}</small></div>
      <div class="card"><span>4 Con Trading Nến Thật ({_esc(last_mkt_source)})</span><strong style="color:{'#34d399' if q_total_pnl>=0 else '#fb7185'}">${q_total_eq:,.2f} ({q_total_roi:+.2f}%)</strong><small style="color:var(--muted)">Vốn ${q_total_cap:,.0f} • Chốt: {q_total_pnl:+.2f}$ • Tạm tính: {q_total_unr:+.2f}$ • {q_total_closed} lệnh đóng</small></div>
      <div class="card"><span>Giám Sát Judge (Kiểm Chứng Số Thật)</span><strong>{biz_ok + trd_ok} OK • {biz_mis + trd_mis} MISMATCH</strong><small style="color:var(--muted)">KD: {biz_ok} OK / {biz_unv} Chưa xác minh / {biz_mis} Lệch • Trading: {trd_ok} OK / {trd_mis} Lệch</small></div>
    </div>

    <section class="panel" style="border-color:rgba(16,185,129,.4)">
      <h2>🧠 1. Evolution Controller &amp; Ngân Sách Hệ Thống (Cấp 3)</h2>
      <div class="two-col">
        <div class="subbox">
          <strong>Quota Google AI Pro Tuần {current_week} (Cạnh Tranh Công Bằng)</strong>
          <div style="font-size:1.25rem;font-weight:800;margin:.2rem 0;color:#fff">{ctrl['quota_used']} / {ctrl['quota_allocated']} lượt AI đã dùng</div>
          <div class="bar-bg"><div class="bar-fill" style="width:{min(100, int(round((ctrl['quota_used']/max(1,ctrl['quota_allocated']))*100)))}%"></div></div>
          <small style="color:var(--muted)">Mỗi con trong 8 Agent Kinh Doanh nhận ngang nhau {cfg.ai_turns_per_business_agent_weekly} lượt AI sâu/tuần trong Exploration (không xếp hàng theo lượt). 4 con Trading chạy Python + nến thật = 0 lượt AI/ngày.</small>
        </div>
        <div class="subbox">
          <strong>Tiến Độ Mở Khóa Phase 2 (Tăng Quân Số Từ 8 → 16 → 50)</strong>
          <div style="font-size:1.25rem;font-weight:800;margin:.2rem 0;color:#fff">${reinvest_usd:.2f} / ${cfg.phase2_scale_unlock_usd:.0f} Quỹ 70%</div>
          <div class="bar-bg"><div class="bar-fill" style="width:{p2_pct}%"></div></div>
          <small style="color:var(--muted)">Phase 0 giữ cứng 8 KD + 4 Trading ($0 chi phí API ngoài). Chỉ khi Quỹ 70% đạt ≥ ${cfg.phase2_scale_unlock_usd:.0f} tiền thật đã kiểm chứng mới mở rộng quy mô.</small>
        </div>
      </div>
    </section>

    <section class="panel" style="border-color:rgba(56,189,248,.45)">
      <h2>🎛️ 2. Bảng Điều Khiển Chủ Nhân v7 (Tiếng Việt Dễ Hiểu — 0 Thông Số Khó Hiểu)</h2>
      <p class="panel-sub">Chỉnh luật tiến hóa, trọng số BFS 6 chiều, thời gian bảo vệ Exploration hoặc gõ lệnh riêng. Chỉ nhận lệnh từ chủ nhân <code>kindang01</code> qua Cloud (~20 giây áp dụng).</p>
      <div class="cmd-grid">
        <label>1. Cách chấm điểm BFS 6 chiều
          <select id="c-bfs">
            <option value="balanced" {'selected' if bfs_sel=='balanced' else ''}>Chuẩn v7 — Cân bằng Tiền thật, Khách, Học hỏi &amp; Đa dạng</option>
            <option value="profit_king" {'selected' if bfs_sel=='profit_king' else ''}>Tiền Thật là Vua — Đẩy mạnh trọng số Lợi nhuận &amp; Đơn hàng</option>
            <option value="growth_discovery" {'selected' if bfs_sel=='growth_discovery' else ''}>Khám Phá Nhanh — Ưu tiên Kéo khách, Học nhanh &amp; Chiến lược mới</option>
          </select>
        </label>
        <label>2. Thời gian bảo vệ Exploration (chống đào thải sai)
          <select id="c-exp">
            <option value="fast" {'selected' if exp_sel=='fast' else ''}>Nhanh — Affiliate 5d • SP số 10d • Tool/SaaS 14d</option>
            <option value="standard" {'selected' if exp_sel=='standard' else ''}>Chuẩn v7 — Affiliate 7d • SP số 14d • Tool/SaaS 21d</option>
            <option value="patient" {'selected' if exp_sel=='patient' else ''}>Kiên nhẫn — Affiliate 10d • SP số 21d • Tool/SaaS 30d</option>
          </select>
        </label>
        <label>3. Định mức lượt AI công bằng / con Kinh Doanh / tuần
          <select id="c-turns">
            <option value="1" {'selected' if cfg.ai_turns_per_business_agent_weekly==1 else ''}>Tiết kiệm quota — 1 lượt sâu / con / tuần (8 lượt tổng)</option>
            <option value="2" {'selected' if cfg.ai_turns_per_business_agent_weekly==2 else ''}>Chuẩn công bằng — 2 lượt sâu / con / tuần (16 lượt tổng)</option>
            <option value="3" {'selected' if cfg.ai_turns_per_business_agent_weekly>=3 else ''}>Chuyên sâu tối đa — 3 lượt sâu / con / tuần (24 lượt tổng)</option>
          </select>
        </label>
        <label>4. Mức độ Đột Biến Kiến Trúc DNA thế hệ mới
          <select id="c-mut">
            <option value="0.10" {'selected' if cfg.mutation_sigma<=0.13 else ''}>An toàn — Giữ gần mô hình thắng, chỉnh nhẹ 1 gen</option>
            <option value="0.18" {'selected' if 0.13<cfg.mutation_sigma<=0.23 else ''}>Chuẩn v7 — Đổi 1–3 gen kiến trúc (kênh / nghiên cứu / giá)</option>
            <option value="0.30" {'selected' if cfg.mutation_sigma>0.23 else ''}>Táo bạo — Đột phá hẳn sang phân khúc &amp; mô hình mới</option>
          </select>
        </label>
        <label>5. Khi bấm gửi thì chạy việc nào ngay?
          <select id="c-act">
            <option value="autopilot" selected>Lưu luật + Chạy Judge kiểm chứng &amp; cập nhật web ngay</option>
            <option value="evolve">Lưu luật + Mở phiên War Room &amp; Tiến hóa 4 cơ chế ngay</option>
            <option value="build-site">Chỉ lưu luật mới, chờ đúng Thứ Hai 09:00 mở War Room</option>
          </select>
        </label>
        <label style="grid-column:1/-1">6. Ra lệnh riêng bằng Tiếng Việt (gõ gì hệ thống ghi nhớ &amp; thực hiện theo đó)
          <input id="c-dir" type="text" placeholder="Ví dụ: Tập trung làm bộ sản phẩm bán lẻ Etsy/Agency mới, ưu tiên kênh Pinterest &amp; Reddit...">
        </label>
      </div>
      <div id="cmd-preview" style="background:rgba(56,189,248,.1);border:1px solid rgba(56,189,248,.3);border-radius:10px;padding:.72rem 1rem;font-size:.83rem;margin-bottom:.85rem;color:#e0f2fe"></div>
      <div style="display:flex;flex-wrap:wrap;gap:.65rem;align-items:center">
        <button type="button" class="btn btn-go" id="send-cmd-btn">🚀 Áp Dụng Luật v7 &amp; Gửi Lệnh Ngay →</button>
        <a class="btn" href="https://github.com/kindang01/apex50/blob/main/config/dna_schema.json" target="_blank" rel="noopener">🧬 Xem File Cấu Hình DNA (Git) ↗</a>
        <a class="btn" href="https://github.com/kindang01/apex50/actions/workflows/apex50-24x7.yml" target="_blank" rel="noopener">⚡ Cloud Logs ↗</a>
      </div>
      <ul style="margin:.85rem 0 0;padding-left:1.15rem;font-size:.78rem;color:var(--muted)">{dir_rows}</ul>
      <script>
      (function(){{
        const btn = document.getElementById('send-cmd-btn');
        const prev = document.getElementById('cmd-preview');
        if(!btn || !prev) return;
        function updateSummary(){{
          const bfsTxt = document.getElementById('c-bfs').selectedOptions[0].text;
          const expTxt = document.getElementById('c-exp').selectedOptions[0].text;
          const turns = document.getElementById('c-turns').value;
          const mutTxt = document.getElementById('c-mut').selectedOptions[0].text.split('—')[0].trim();
          prev.innerHTML = '👉 <strong>Tóm tắt dễ hiểu:</strong> 8 Agent Kinh Doanh nhận công bằng <strong>' + turns + ' lượt AI sâu/con/tuần</strong> • Bảo vệ: <strong>' + expTxt + '</strong> • Chấm điểm: <strong>' + bfsTxt + '</strong> • Đột biến DNA: <strong>' + mutTxt + '</strong>.';
        }}
        ['c-bfs','c-exp','c-turns','c-mut','c-act'].forEach(id => document.getElementById(id).addEventListener('change', updateSummary));
        updateSummary();
        btn.addEventListener('click', () => {{
          const bfs = document.getElementById('c-bfs').value;
          const exp = document.getElementById('c-exp').value;
          const turns = document.getElementById('c-turns').value;
          const mut = document.getElementById('c-mut').value;
          const act = document.getElementById('c-act').value;
          const dir = document.getElementById('c-dir').value.trim();
          const title = '[OWNER-CMD] Cap nhat luat APEX-50 v7 (' + act + ')';
          const body = [
            'bfs_preset=' + bfs,
            'exploration_preset=' + exp,
            'ai_turns_weekly=' + turns,
            'mutation_sigma=' + mut,
            'action=' + act,
            dir ? ('directive=' + dir) : ''
          ].filter(Boolean).join('\\n');
          window.open('https://github.com/kindang01/apex50/issues/new?title=' + encodeURIComponent(title) + '&body=' + encodeURIComponent(body), '_blank', 'noopener');
        }});
      }})();
      </script>
    </section>

    <section class="panel">
      <h2>🛡️ 3. 4 Giám Sát Viên — Judge (Kiểm Chứng Code Thuần) &amp; Cờ Đỏ</h2>
      <p class="panel-sub">Agent không bao giờ được tự xác nhận doanh thu hay P&amp;L. Judge đối chiếu 100% nguồn độc lập (USDT on-chain, Gumroad API, GoatCounter, nến OHLC Binance). 3 lần MISMATCH → tự đình chỉ vào Research Reserve.</p>
      <table>
        <thead><tr><th>Agent</th><th>Phân khu</th><th>Chỉ số kiểm tra</th><th>Trạng thái Judge</th><th>Kết quả đối chiếu nguồn độc lập</th></tr></thead>
        <tbody>{red_rows}</tbody>
      </table>
    </section>

    <section class="panel">
      <h2>💼 4. Phân Khu Kinh Doanh — {len(biz_agents)} Agent Tiền Thật Hoạt Động (Cạnh Tranh Công Bằng)</h2>
      <p class="panel-sub">Bấm vào <strong>🧬 Xem DNA 5 nhóm &amp; Private Memory</strong> ở từng dòng để kiểm tra toàn bộ cấu hình DNA và bộ nhớ riêng (chỉ Chủ nhân &amp; Controller thấy — các agent không được đọc chéo Private Memory của nhau).</p>
      <table>
        <thead><tr><th>Hạng / Trạng thái &amp; Bảo vệ</th><th>Thương hiệu, Sản phẩm &amp; DNA</th><th>BFS 6 chiều / SDS</th><th>Quota AI tuần</th><th>Số thật (Judge)</th><th>Nhận xét Critic</th></tr></thead>
        <tbody>{"".join(biz_rows_html)}</tbody>
      </table>
    </section>

    <section class="panel">
      <h2>🧪 5. Phân Khu Trading Nến Thật — {len(quant_agents)} Agent Tiền Ảo (0% Nhiễu Ngẫu Nhiên)</h2>
      <p class="panel-sub">Chạy 100% forward-test trên nến OHLC thật của Binance/CoinGecko (TP/SL đóng khi nến thật chạm mức, phí 0.10%/vòng, không dùng <code>rng.gauss</code>). Chỉ đánh giá nghiêm túc khi đóng đủ ≥ {cfg.trading_min_trades_for_eval} lệnh.</p>
      <table>
        <thead><tr><th>Hạng / Chiến lược</th><th>Vốn / Equity (Nến thật) &amp; DNA</th><th>Vị thế hiện tại (Entry / TP / SL)</th><th>Lệnh (T/30d/Tổng) &amp; Mẫu</th><th>BFS / SDS</th><th>Nhận xét Trading Critic</th></tr></thead>
        <tbody>{"".join(trd_rows_html)}</tbody>
      </table>
    </section>

    <section class="panel">
      <h2>📚 6. Collective Memory — Bộ Nhớ Tập Thể Có Kiểm Soát (Cấp 1 Công Khai &amp; Cấp 2 Cạnh Tranh)</h2>
      <p class="panel-sub">Cơ chế kế thừa: thất bại đã kiểm chứng được ghi rõ để agent khác tránh lặp lại; phương pháp thắng được chia sẻ dưới dạng báo cáo cấu trúc mà không làm lộ Private Memory.</p>
      <table>
        <thead><tr><th>Kết quả / Cấp</th><th>Loại &amp; Thị trường</th><th>Bài học có cấu trúc (đưa vào brief)</th><th>Nguồn</th></tr></thead>
        <tbody>{cm_rows}</tbody>
      </table>
    </section>

    <section class="panel">
      <h2>⚔️ 7. Agent War Room Tuần (Báo Cáo 7 Mục) &amp; Cây Phả Hệ Tiến Hóa</h2>
      <p class="panel-sub">Mỗi tuần Thứ Hai 09:00 giờ VN: 12 Agent nộp báo cáo 7 mục → Judge kiểm chứng → Critic soi lỗi → Evolution Controller thực thi 4 cơ chế (Selection + Đột biến kiến trúc + Lai ghép 3 cha mẹ + Novelty Search).</p>
      <table>
        <thead><tr><th>Agent</th><th>Judge / BFS</th><th>Báo cáo 7 mục War Room</th><th>Phản biện Critic</th></tr></thead>
        <tbody>{wr_rows_html}</tbody>
      </table>
      <h3 style="margin:1.1rem 0 .45rem;font-size:.95rem">🧬 Cây Phả Hệ (Lai Ghép &amp; Đột Biến Kiến Trúc)</h3>
      <table>
        <thead><tr><th>Tuần</th><th>Cha mẹ → Con mới</th><th>Mô hình</th><th>Chi tiết thay đổi DNA kiến trúc</th></tr></thead>
        <tbody>{lin_rows}</tbody>
      </table>
    </section>

    <section class="panel">
      <h2>🌐 Kho Sản Phẩm Độc Lập, Nhật Ký Hệ Thống &amp; Research Reserve ({len(reserve_agents)} con)</h2>
      <div class="brands-strip">{repo_pills}</div>
      <div class="brands-strip">{brand_pills}</div>
      <details class="dna-exp" style="margin:.7rem 0 1rem">
        <summary>📦 Mở danh sách {len(reserve_agents)} Agent đang ở Research Reserve / Đã lưu kho (0 Quota AI — giữ nguyên lịch sử)</summary>
        <div class="dna-body" style="margin-top:.5rem">
          <table>
            <thead><tr><th>Agent</th><th>Phân khu</th><th>Loại cũ</th><th>Trạng thái</th><th>Ghi chú</th></tr></thead>
            <tbody>{res_rows}</tbody>
          </table>
        </div>
      </details>
      <h3 style="margin:.6rem 0 .4rem;font-size:.92rem">🕒 Nhật Ký Thực Thi Gần Nhất</h3>
      <table>
        <thead><tr><th>Thời gian (UTC)</th><th>Kênh</th><th>Đối tượng</th><th>Trạng thái</th><th>Chi tiết</th></tr></thead>
        <tbody>{activity_rows}</tbody>
      </table>
      <h3 style="margin:1rem 0 .4rem;font-size:.92rem">📊 Lịch Sử Chu Kỳ Tuần</h3>
      <table>
        <thead><tr><th>Tuần</th><th>Real USD</th><th>Traffic</th><th>Đơn</th><th>Quỹ 70% / Chủ nhân 30%</th><th>Mất / Sinh → Tổng</th><th>Chiến lược thắng</th></tr></thead>
        <tbody>{cycle_rows}</tbody>
      </table>
    </section>
  </main>
</body>
</html>
"""
    (PUBLIC_SITE_DIR / "dashboard" / "index.html").write_text(dash_html, encoding="utf-8")
    return snap_data
