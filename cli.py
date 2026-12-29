"""Unified CLI for APEX-50 v2.0 Autonomous 24/7 Revenue Swarm."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from engine.autonomous import get_next_agent_briefs, register_ai_deliverable, run_ai_business_cycle
from engine.catalog_seeder import seed_v4_catalog
from engine.controller import get_controller_snapshot, submit_war_room_report
from engine.lifecycle import bootstrap_v7_state
from engine.memory import record_private_memory
from engine.owner_cmd import apply_owner_command_text
from engine.retail_products import build_all_retail_products
from engine.standalone_repos import build_standalone_repos_and_packs
from engine.supervisors import run_all_supervisors
from engine.config import get_connector_readiness, load_config, update_config
from engine.connectors import (
    run_autopilot_cycle,
    send_owner_telegram_report,
    sync_goatcounter_traffic,
    sync_gumroad_products,
    sync_gumroad_sales,
    sync_lemonsqueezy_sales,
    sync_sepay_transactions,
)
from engine.usdt_watcher import sync_all_usdt_wallets
from engine.db import db_session, get_state, init_db, rows_to_dicts, utc_now_iso
from engine.evolution import run_weekly_evolution
from engine.execution import ingest_real_revenue, initialize_population, record_agent_traffic, run_daily_cycle
from engine.reporting import export_weekly_report, save_strategist_memo
from engine.site_builder import build_public_site


def _print_json(data: object) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def cmd_init(args: argparse.Namespace) -> None:
    res = initialize_population(force_reset=args.reset, seed=args.seed)
    if args.build_site:
        res["site"] = {k: v for k, v in build_public_site().items() if k != "urls"}
    _print_json(res)


def cmd_daily(args: argparse.Namespace) -> None:
    res = run_daily_cycle(
        prefer_live_market=not args.offline,
        materialize_top_assets=args.assets,
        rebuild_site=not args.no_site,
    )
    _print_json(res)


def cmd_autopilot(args: argparse.Namespace) -> None:
    res = run_autopilot_cycle(
        prefer_live_market=not args.offline,
        send_report=not args.no_notify,
    )
    _print_json(res)


def cmd_build_site(_args: argparse.Namespace) -> None:
    res = build_public_site()
    _print_json({k: v for k, v in res.items() if k != "urls"})


def cmd_sync(_args: argparse.Namespace) -> None:
    _print_json({
        "usdt_multichain": sync_all_usdt_wallets(),
        "goatcounter": sync_goatcounter_traffic(),
        "gumroad_products": sync_gumroad_products(),
        "gumroad": sync_gumroad_sales(),
        "lemonsqueezy": sync_lemonsqueezy_sales(),
        "sepay": sync_sepay_transactions(),
    })


def cmd_next_briefs(args: argparse.Namespace) -> None:
    _print_json(get_next_agent_briefs(limit=args.limit))


def cmd_register_ai_product(args: argparse.Namespace) -> None:
    kws = [k.strip() for k in (args.keywords or "").split(",") if k.strip()]
    res = register_ai_deliverable(
        agent_id=args.agent,
        title=args.title,
        niche=args.niche,
        file_path=args.file,
        price_usd=args.price,
        marketing_file=args.marketing_file or "",
        keywords=kws,
        brand_slug=getattr(args, "brand", "") or "",
        rebuild_site=not args.no_site,
    )
    _print_json(res)


def cmd_build_standalone(_args: argparse.Namespace) -> None:
    _print_json(build_standalone_repos_and_packs())


def cmd_build_retail(_args: argparse.Namespace) -> None:
    _print_json(build_all_retail_products())


def cmd_apply_issue_cmd(args: argparse.Namespace) -> None:
    text = args.body
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    res = apply_owner_command_text(body=text, author=args.author)
    _print_json(res)


def cmd_seed_v4(args: argparse.Namespace) -> None:
    res = seed_v4_catalog()
    if not args.no_site:
        res["site"] = {k: v for k, v in build_public_site().items() if k != "urls"}
    _print_json(res)


def cmd_ai_cycle(args: argparse.Namespace) -> None:
    res = run_ai_business_cycle(max_agents=args.limit)
    if res.get("products_created", 0) > 0:
        res["site"] = {k: v for k, v in build_public_site().items() if k != "urls"}
    _print_json(res)


def cmd_check_setup(_args: argparse.Namespace) -> None:
    init_db()
    connectors = get_connector_readiness()
    ready = sum(1 for c in connectors if c["configured"])
    _print_json({
        "secrets_file": str(Path("secrets.env").resolve()),
        "ready_connectors": ready,
        "total_connectors": len(connectors),
        "connectors": connectors,
    })


def cmd_notify(args: argparse.Namespace) -> None:
    _print_json(send_owner_telegram_report(kind=args.kind))


def cmd_evolve(args: argparse.Namespace) -> None:
    res = run_weekly_evolution(auto_run_daily_if_empty=not args.no_auto_daily, rebuild_site=True)
    _print_json(res)


def cmd_simulate_weeks(args: argparse.Namespace) -> None:
    if args.reset:
        initialize_population(force_reset=True, seed=args.seed)
    results = []
    for w in range(args.weeks):
        for d in range(args.days_per_week):
            mat = 5 if d == args.days_per_week - 1 else 0
            run_daily_cycle(
                prefer_live_market=not args.offline,
                materialize_top_assets=mat,
                seed_override=f"calib-w{w+1}-d{d+1}",
                rebuild_site=False,
            )
        ev = run_weekly_evolution(auto_run_daily_if_empty=False, rebuild_site=False)
        results.append(ev)
    site = build_public_site()
    _print_json({
        "simulated_weeks": len(results),
        "cycles": results,
        "site": {k: v for k, v in site.items() if k != "urls"},
    })


def cmd_ingest_revenue(args: argparse.Namespace) -> None:
    res = ingest_real_revenue(
        amount_usd=args.amount,
        agent_id=args.agent,
        deliverable_id=args.deliverable,
        channel=args.channel,
        note=args.note,
        orders_count=args.orders,
    )
    _print_json(res)


def cmd_record_traffic(args: argparse.Namespace) -> None:
    res = record_agent_traffic(
        agent_id=args.agent,
        visits=args.visits,
        outbound_clicks=args.clicks,
        deliverable_id=args.deliverable,
        provider="CLI",
    )
    _print_json(res)


def cmd_directive(args: argparse.Namespace) -> None:
    init_db()
    now = utc_now_iso()
    with db_session() as conn:
        if args.action == "add":
            if not args.text:
                raise SystemExit("Thiếu nội dung lệnh (--text).")
            cur = conn.execute(
                "INSERT INTO owner_directives (command_text, category, status, created_at) VALUES (?, ?, 'PENDING', ?)",
                (args.text.strip(), args.category.upper(), now),
            )
            _print_json({"id": cur.lastrowid, "status": "PENDING", "command_text": args.text.strip()})
        elif args.action == "apply":
            if not args.id:
                raise SystemExit("Thiếu --id của lệnh.")
            conn.execute(
                "UPDATE owner_directives SET status='APPLIED', response_note=?, applied_at=? WHERE id=?",
                (args.note or "Đã thực thi trong chu kỳ tự động.", now, args.id),
            )
            _print_json({"id": args.id, "status": "APPLIED"})
        else:
            rows = conn.execute("SELECT * FROM owner_directives ORDER BY id DESC LIMIT 30").fetchall()
            _print_json(rows_to_dicts(rows))


def cmd_save_memo(args: argparse.Namespace) -> None:
    text = args.memo
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    if not text:
        raise SystemExit("Cần truyền --memo hoặc --file.")
    path = save_strategist_memo(args.week, text)
    build_public_site()
    _print_json({"week": args.week, "report_path": str(path), "status": "updated"})


def cmd_report(args: argparse.Namespace) -> None:
    path = export_weekly_report(args.week)
    _print_json({"week": args.week, "report_path": str(path)})


def cmd_restructure(args: argparse.Namespace) -> None:
    updates = {}
    if args.mode:
        updates["selection_mode"] = args.mode
    if args.cull_ratio is not None:
        updates["cull_ratio"] = args.cull_ratio
    if args.elite_ratio is not None:
        updates["elite_clone_ratio"] = args.elite_ratio
    if args.mutation_sigma is not None:
        updates["mutation_sigma"] = args.mutation_sigma
    if args.min_target is not None:
        updates["min_weekly_target_usd"] = args.min_target
    if args.min_traffic is not None:
        updates["min_weekly_traffic_target"] = args.min_traffic
    if args.reinvest_ratio is not None:
        updates["reinvest_ratio"] = args.reinvest_ratio
    cfg = update_config(updates)
    _print_json(cfg.__dict__)


def cmd_bootstrap_v7(args: argparse.Namespace) -> None:
    res = bootstrap_v7_state(force_roster_trim=not args.keep_roster)
    if not args.no_site:
        res["site"] = {k: v for k, v in build_public_site().items() if k != "urls"}
    _print_json(res)


def cmd_supervisors(args: argparse.Namespace) -> None:
    res = run_all_supervisors(week_number=args.week or None)
    _print_json(res)


def cmd_submit_war_room(args: argparse.Namespace) -> None:
    res = submit_war_room_report(
        agent_id=args.agent,
        q1_tried=args.q1,
        q2_spent=args.q2,
        q3_claimed_usd=args.claimed_usd,
        q4_learned=args.q4,
        q5_pivoted=args.q5,
        q6_next_experiment=args.q6,
        q7_survival_case=args.q7,
        ai_authored=True,
    )
    _print_json(res)


def cmd_add_memory(args: argparse.Namespace) -> None:
    init_db()
    with db_session() as conn:
        mid = record_private_memory(
            conn, args.agent, args.kind, {"note": args.note}, verified=args.verified
        )
    _print_json({"memory_id": mid, "agent_id": args.agent, "kind": args.kind})


def cmd_controller_status(_args: argparse.Namespace) -> None:
    init_db()
    cfg = load_config()
    with db_session() as conn:
        snap = get_controller_snapshot(conn, cfg)
    _print_json({k: v for k, v in snap.items() if k != "collective_memory"} | {"collective_memory_count": len(snap["collective_memory"])})


def cmd_status(_args: argparse.Namespace) -> None:
    init_db()
    cfg = load_config()
    with db_session() as conn:
        active_biz = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status='ACTIVE' AND archetype NOT IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')").fetchone()["c"]
        active_trd = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status='ACTIVE' AND archetype IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')").fetchone()["c"]
        reserve = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status='RESEARCH_RESERVE'").fetchone()["c"]
        dead = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status='TERMINATED'").fetchone()["c"]
        weeks = conn.execute("SELECT COUNT(*) AS c FROM weekly_cycles").fetchone()["c"]
        wk = int(get_state(conn, "current_week", "1"))
        real_row = conn.execute(
            "SELECT COALESCE(SUM(gross_usd),0) AS g, COALESCE(SUM(reinvest_usd),0) AS r, COALESCE(SUM(owner_usd),0) AS o FROM treasury_ledger WHERE ledger_type='REAL'"
        ).fetchone()
        tr_row = conn.execute(
            "SELECT COALESCE(SUM(total_traffic),0) AS tr, COALESCE(SUM(total_orders),0) AS od, COALESCE(SUM(published_pages_count),0) AS pg FROM agents"
        ).fetchone()
        pending_dirs = conn.execute(
            "SELECT id, command_text, category, created_at FROM owner_directives WHERE status='PENDING' ORDER BY id ASC"
        ).fetchall()
        top5 = conn.execute(
            """
            SELECT a.id, a.codename, a.archetype, a.generation, COALESCE(l.status,'CHALLENGER') AS lc_status,
                   COALESCE(l.phase,'EXPLORATION') AS phase, COALESCE(l.bfs_score,0.0) AS bfs,
                   COALESCE(l.sds_score,50.0) AS sds, a.weekly_traffic, a.weekly_orders, a.weekly_real_usd
            FROM agents a LEFT JOIN lifecycle l ON l.agent_id = a.id
            WHERE a.status='ACTIVE' ORDER BY bfs DESC, a.id ASC LIMIT 8
            """
        ).fetchall()
        ver_summary = {
            r["status"]: int(r["c"])
            for r in conn.execute("SELECT status, COUNT(*) AS c FROM verifications WHERE week_number=? GROUP BY status", (wk,)).fetchall()
        }

        _print_json({
            "phase": cfg.phase_name,
            "v7_version": get_state(conn, "v7_architecture_version", "legacy"),
            "phase0_start_date": get_state(conn, "phase0_start_date", ""),
            "current_week": wk,
            "completed_weeks": weeks,
            "active_agents": active_biz + active_trd,
            "active_business_agents": active_biz,
            "active_trading_agents": active_trd,
            "research_reserve_agents": reserve,
            "eliminated_agents": dead,
            "selection_mode": cfg.selection_mode,
            "judge_verifications_this_week": ver_summary,
            "real_treasury": {
                "gross_usd": round(real_row["g"], 2),
                "reinvest_70_usd": round(real_row["r"], 2),
                "owner_30_usd": round(real_row["o"], 2),
            },
            "phase0_real_metrics": {
                "total_traffic": int(tr_row["tr"]),
                "total_orders": int(tr_row["od"]),
                "published_pages": int(tr_row["pg"]),
            },
            "pending_directives": rows_to_dicts(pending_dirs),
            "top_active_agents": rows_to_dicts(top5),
            "connectors_ready": sum(1 for c in get_connector_readiness() if c["configured"]),
            "last_site_build_at": get_state(conn, "last_site_build_at", ""),
        })


def cmd_serve(args: argparse.Namespace) -> None:
    from web.server import run_server

    run_server(host=args.host, port=args.port)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="APEX-50 v2.0 Autonomous 24/7 Revenue Swarm CLI")
    sub = p.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Khởi tạo 50 agent với bộ gen sai số khác nhau")
    p_init.add_argument("--reset", action="store_true")
    p_init.add_argument("--seed", type=int, default=20261228)
    p_init.add_argument("--build-site", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_daily = sub.add_parser("daily", help="Chạy chu kỳ sản xuất hàng ngày + build public_site")
    p_daily.add_argument("--offline", action="store_true")
    p_daily.add_argument("--assets", type=int, default=5)
    p_daily.add_argument("--no-site", action="store_true")
    p_daily.set_defaults(func=cmd_daily)

    p_auto = sub.add_parser("autopilot", help="Chạy trọn chu trình 24/7: Sync Traffic/Đơn -> Sản xuất -> Build Web -> Publish -> Báo cáo Telegram")
    p_auto.add_argument("--offline", action="store_true")
    p_auto.add_argument("--no-notify", action="store_true")
    p_auto.set_defaults(func=cmd_autopilot)

    p_site = sub.add_parser("build-site", help="Biên dịch toàn bộ website công khai public_site/ (Micro-Tools, .ZIP, SEO Blog, Mobile Dashboard)")
    p_site.set_defaults(func=cmd_build_site)

    p_sync = sub.add_parser("sync", help="Đồng bộ USDT 3 mạng + Traffic thật (GoatCounter) + Đơn hàng thật (Gumroad/SePay)")
    p_sync.set_defaults(func=cmd_sync)

    p_nb = sub.add_parser("next-briefs", help="Lấy danh sách agent tiếp theo để Antigravity Pro tự nghiên cứu & tạo sản phẩm (0 USD API)")
    p_nb.add_argument("--limit", type=int, default=2)
    p_nb.set_defaults(func=cmd_next_briefs)

    p_reg = sub.add_parser("register-ai-product", help="Đăng ký sản phẩm/Micro-Tool do Antigravity Pro tạo ra vào hệ thống")
    p_reg.add_argument("--agent", required=True)
    p_reg.add_argument("--title", required=True)
    p_reg.add_argument("--niche", required=True)
    p_reg.add_argument("--file", required=True)
    p_reg.add_argument("--price", type=float, default=19.0)
    p_reg.add_argument("--marketing-file", default="")
    p_reg.add_argument("--keywords", default="")
    p_reg.add_argument("--brand", default="")
    p_reg.add_argument("--no-site", action="store_true")
    p_reg.set_defaults(func=cmd_register_ai_product)

    p_st = sub.add_parser("build-standalone", help="Tạo 5 GitHub Repo độc lập (URL sạch không dính /apex50) + Gumroad Ready Pack")
    p_st.set_defaults(func=cmd_build_standalone)

    p_rt = sub.add_parser("build-retail", help="Tạo bộ sản phẩm bán lẻ hoàn chỉnh (Excel .xlsx có công thức + Word .docx + PDF + Ảnh bìa Gumroad)")
    p_rt.set_defaults(func=cmd_build_retail)

    p_ic = sub.add_parser("apply-issue-cmd", help="Áp dụng lệnh điều khiển trực tiếp từ Chủ nhân qua GitHub Issue")
    p_ic.add_argument("--author", required=True)
    p_ic.add_argument("--body", default="")
    p_ic.add_argument("--file", default="")
    p_ic.set_defaults(func=cmd_apply_issue_cmd)

    p_sv4 = sub.add_parser("seed-v4", help="Kích hoạt toàn bộ 40/40 Agent Kinh Doanh trên 5 thương hiệu độc lập (v4)")
    p_sv4.add_argument("--no-site", action="store_true")
    p_sv4.set_defaults(func=cmd_seed_v4)

    p_ai = sub.add_parser("ai-cycle", help="Trạng thái chu kỳ AI (Giai đoạn 0 chạy miễn phí qua Antigravity Pro)")
    p_ai.add_argument("--limit", type=int, default=None)
    p_ai.set_defaults(func=cmd_ai_cycle)

    p_chk = sub.add_parser("check-setup", help="Kiểm tra trạng thái các key trong secrets.env")
    p_chk.set_defaults(func=cmd_check_setup)

    p_not = sub.add_parser("notify", help="Gửi báo cáo ngay về Telegram chủ nhân")
    p_not.add_argument("--kind", choices=["daily", "weekly"], default="daily")
    p_not.set_defaults(func=cmd_notify)

    p_evolve = sub.add_parser("evolve", help="Chạy phiên tiến hóa khắc nghiệt hàng tuần (Bottom 50% / Top 20%)")
    p_evolve.add_argument("--no-auto-daily", action="store_true")
    p_evolve.set_defaults(func=cmd_evolve)

    p_sim = sub.add_parser("simulate-weeks", help="Chạy hiệu chuẩn N tuần (Paper mode, $0.00 Real USD)")
    p_sim.add_argument("--weeks", type=int, default=3)
    p_sim.add_argument("--days-per-week", type=int, default=7)
    p_sim.add_argument("--offline", action="store_true")
    p_sim.add_argument("--reset", action="store_true")
    p_sim.add_argument("--seed", type=int, default=20261228)
    p_sim.set_defaults(func=cmd_simulate_weeks)

    p_rev = sub.add_parser("ingest-revenue", help="Ghi nhận doanh thu & đơn thật (chia 70/30)")
    p_rev.add_argument("--amount", type=float, required=True)
    p_rev.add_argument("--orders", type=int, default=1)
    p_rev.add_argument("--agent", type=str, default=None)
    p_rev.add_argument("--deliverable", type=str, default=None)
    p_rev.add_argument("--channel", type=str, default="GUMROAD")
    p_rev.add_argument("--note", type=str, default="Doanh thu thật được ghi nhận")
    p_rev.set_defaults(func=cmd_ingest_revenue)

    p_tr = sub.add_parser("record-traffic", help="Ghi nhận traffic thật cho agent")
    p_tr.add_argument("--agent", type=str, required=True)
    p_tr.add_argument("--visits", type=int, required=True)
    p_tr.add_argument("--clicks", type=int, default=0)
    p_tr.add_argument("--deliverable", type=str, default=None)
    p_tr.set_defaults(func=cmd_record_traffic)

    p_dir = sub.add_parser("directive", help="Quản lý mệnh lệnh chủ nhân")
    p_dir.add_argument("action", choices=["add", "list", "apply"])
    p_dir.add_argument("--text", type=str, default="")
    p_dir.add_argument("--category", type=str, default="STRATEGY")
    p_dir.add_argument("--id", type=int, default=0)
    p_dir.add_argument("--note", type=str, default="")
    p_dir.set_defaults(func=cmd_directive)

    p_memo = sub.add_parser("save-memo", help="Lưu phân tích chiến lược tuần (Antigravity Pro)")
    p_memo.add_argument("--week", type=int, required=True)
    p_memo.add_argument("--memo", type=str, default="")
    p_memo.add_argument("--file", type=str, default="")
    p_memo.set_defaults(func=cmd_save_memo)

    p_rep = sub.add_parser("report", help="Xuất lại báo cáo tuần")
    p_rep.add_argument("--week", type=int, required=True)
    p_rep.set_defaults(func=cmd_report)

    p_bv7 = sub.add_parser("bootstrap-v7", help="Kích hoạt APEX-50 v7 (8 KD + 4 Trading công bằng, 38 Reserve, DNA 5 nhóm, Bộ nhớ 2 tầng)")
    p_bv7.add_argument("--keep-roster", action="store_true")
    p_bv7.add_argument("--no-site", action="store_true")
    p_bv7.set_defaults(func=cmd_bootstrap_v7)

    p_sup = sub.add_parser("supervisors", help="Chạy 4 Giám sát viên (Judge kiểm chứng + Critic chấm BFS 6 chiều cho 2 phân khu)")
    p_sup.add_argument("--week", type=int, default=0)
    p_sup.set_defaults(func=cmd_supervisors)

    p_wr = sub.add_parser("submit-war-room", help="Agent nộp báo cáo 7 mục vào phiên War Room tuần")
    p_wr.add_argument("--agent", required=True)
    p_wr.add_argument("--q1", required=True)
    p_wr.add_argument("--q2", default="$0 | 1 lượt AI")
    p_wr.add_argument("--claimed-usd", type=float, default=0.0)
    p_wr.add_argument("--q4", required=True)
    p_wr.add_argument("--q5", default="Giữ chiến lược hiện tại")
    p_wr.add_argument("--q6", required=True)
    p_wr.add_argument("--q7", required=True)
    p_wr.set_defaults(func=cmd_submit_war_room)

    p_mem = sub.add_parser("add-memory", help="Ghi thêm mục vào Private Memory của 1 agent")
    p_mem.add_argument("--agent", required=True)
    p_mem.add_argument("--kind", choices=["decision", "strategy", "failure", "success", "hypothesis", "research_style", "dna_mutation"], default="decision")
    p_mem.add_argument("--note", required=True)
    p_mem.add_argument("--verified", action="store_true")
    p_mem.set_defaults(func=cmd_add_memory)

    p_cs = sub.add_parser("controller-status", help="Xem trạng thái Evolution Controller, Quota & Judge")
    p_cs.set_defaults(func=cmd_controller_status)

    p_res = sub.add_parser("restructure", help="Tái cấu trúc luật tiến hóa & quỹ")
    p_res.add_argument("--mode", choices=["V7_EVOLUTION_CONTROLLER", "NATURAL_SELECTION_V3", "PHASE0_HARSH_TRAFFIC_SALES", "HARSH_50_TOP_20", "BELOW_MEAN", "FIXED_THRESHOLD"])
    p_res.add_argument("--cull-ratio", type=float)
    p_res.add_argument("--elite-ratio", type=float)
    p_res.add_argument("--mutation-sigma", type=float)
    p_res.add_argument("--min-target", type=float)
    p_res.add_argument("--min-traffic", type=int)
    p_res.add_argument("--reinvest-ratio", type=float)
    p_res.set_defaults(func=cmd_restructure)

    p_stat = sub.add_parser("status", help="Xem trạng thái tổng quan")
    p_stat.set_defaults(func=cmd_status)

    p_srv = sub.add_parser("serve", help="Khởi chạy Dashboard Web + Public Site Preview")
    p_srv.add_argument("--host", type=str, default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8787)
    p_srv.set_defaults(func=cmd_serve)

    return p


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
