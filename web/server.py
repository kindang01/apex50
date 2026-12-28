"""Zero-dependency Python ThreadingHTTPServer for APEX-50 Dashboard, Live Site Preview & REST API."""

from __future__ import annotations

import json
import mimetypes
import urllib.parse
from dataclasses import asdict
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from engine.config import (
    ARTIFACTS_DIR,
    PUBLIC_SITE_DIR,
    REPORTS_DIR,
    SELF_FUNDING_MILESTONES,
    get_connector_readiness,
    load_config,
    update_config,
)
from engine.connectors import run_autopilot_cycle
from engine.db import db_session, get_state, init_db, rows_to_dicts, utc_now_iso
from engine.evolution import run_weekly_evolution
from engine.execution import ingest_real_revenue, initialize_population, record_agent_traffic, run_daily_cycle
from engine.genome import ARCHETYPES
from engine.site_builder import build_public_site

STATIC_DIR = Path(__file__).resolve().parent / "static"


def _build_overview_payload() -> dict[str, Any]:
    init_db()
    cfg = load_config()
    with db_session() as conn:
        current_week = int(get_state(conn, "current_week", "1"))
        phase0_start = get_state(conn, "phase0_start_date", datetime.now(timezone.utc).strftime("%Y-%m-%d"))
        start_dt = datetime.strptime(phase0_start, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        phase0_day = min(cfg.phase0_duration_days, max(1, (datetime.now(timezone.utc) - start_dt).days + 1))

        active_cnt = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status='ACTIVE'").fetchone()["c"]
        dead_cnt = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status='TERMINATED'").fetchone()["c"]
        max_gen = conn.execute("SELECT COALESCE(MAX(generation), 1) AS g FROM agents").fetchone()["g"]

        live_week = conn.execute(
            """
            SELECT COALESCE(SUM(weekly_real_usd), 0) AS real_usd,
                   COALESCE(SUM(weekly_paper_usd), 0) AS paper_usd,
                   COALESCE(SUM(weekly_traffic), 0) AS traffic,
                   COALESCE(SUM(weekly_orders), 0) AS orders,
                   COALESCE(SUM(weekly_fitness_usd), 0) AS fit_usd,
                   COALESCE(AVG(weekly_fitness_usd), 0) AS avg_fit
            FROM agents WHERE status = 'ACTIVE'
            """
        ).fetchone()

        cum_metrics = conn.execute(
            """
            SELECT COALESCE(SUM(total_traffic), 0) AS total_traffic,
                   COALESCE(SUM(total_orders), 0) AS total_orders,
                   COALESCE(SUM(published_pages_count), 0) AS published_pages
            FROM agents
            """
        ).fetchone()

        real_t = conn.execute(
            "SELECT COALESCE(SUM(gross_usd), 0) AS gross, COALESCE(SUM(reinvest_usd), 0) AS reinvest, COALESCE(SUM(owner_usd), 0) AS owner FROM treasury_ledger WHERE ledger_type = 'REAL'"
        ).fetchone()
        paper_t = conn.execute(
            "SELECT COALESCE(SUM(gross_usd), 0) AS gross, COALESCE(SUM(reinvest_usd), 0) AS reinvest, COALESCE(SUM(owner_usd), 0) AS owner FROM treasury_ledger WHERE ledger_type = 'PAPER'"
        ).fetchone()

        cycles = rows_to_dicts(conn.execute("SELECT * FROM weekly_cycles ORDER BY week_number ASC").fetchall())
        strat_stats = rows_to_dicts(
            conn.execute("SELECT * FROM weekly_strategy_stats ORDER BY week_number ASC, effectiveness_score DESC").fetchall()
        )
        curr_arch = rows_to_dicts(
            conn.execute(
                """
                SELECT archetype, COUNT(*) AS active_count,
                       ROUND(AVG(weekly_fitness_usd), 2) AS avg_weekly_fitness,
                       ROUND(SUM(weekly_real_usd), 2) AS sum_weekly_real,
                       ROUND(SUM(weekly_paper_usd), 2) AS sum_weekly_paper,
                       SUM(weekly_traffic) AS sum_weekly_traffic,
                       SUM(weekly_orders) AS sum_weekly_orders,
                       ROUND(AVG(generation), 2) AS avg_gen
                FROM agents WHERE status='ACTIVE'
                GROUP BY archetype
                ORDER BY active_count DESC, avg_weekly_fitness DESC
                """
            ).fetchall()
        )
        top_reproducers = rows_to_dicts(
            conn.execute(
                """
                SELECT id, codename, archetype, generation, status, weeks_survived,
                       reproduction_count, total_descendants, reproduction_index,
                       total_real_usd, total_paper_usd, total_traffic, total_orders, root_ancestor_id
                FROM agents
                ORDER BY reproduction_index DESC, total_descendants DESC, weeks_survived DESC
                LIMIT 15
                """
            ).fetchall()
        )
        mutations = rows_to_dicts(
            conn.execute(
                """
                SELECT m.*, p.codename AS parent_codename, c.codename AS child_codename, c.status AS child_status
                FROM mutation_logs m
                LEFT JOIN agents p ON p.id = m.parent_id
                LEFT JOIN agents c ON c.id = m.child_id
                ORDER BY m.week_number DESC, m.id DESC
                LIMIT 60
                """
            ).fetchall()
        )
        mut_eval = conn.execute(
            """
            SELECT COUNT(*) AS evaluated,
                   SUM(CASE WHEN mutation_delta_usd > 0 THEN 1 ELSE 0 END) AS improved,
                   COALESCE(AVG(mutation_delta_usd), 0) AS avg_delta
            FROM mutation_logs WHERE mutation_delta_usd IS NOT NULL
            """
        ).fetchone()

        latest_daily_row = conn.execute("SELECT * FROM daily_runs ORDER BY id DESC LIMIT 1").fetchone()
        latest_daily = rows_to_dicts([latest_daily_row])[0] if latest_daily_row else None
        deliverables = rows_to_dicts(
            conn.execute("SELECT * FROM deliverables ORDER BY week_number DESC, quality_score DESC, created_at DESC LIMIT 50").fetchall()
        )
        treasury_entries = rows_to_dicts(conn.execute("SELECT * FROM treasury_ledger ORDER BY id DESC LIMIT 40").fetchall())
        directives = rows_to_dicts(conn.execute("SELECT * FROM owner_directives ORDER BY id DESC LIMIT 30").fetchall())
        publish_logs = rows_to_dicts(conn.execute("SELECT * FROM publish_logs ORDER BY id DESC LIMIT 25").fetchall())

        real_reinvest = round(float(real_t["reinvest"]), 2)
        milestones = []
        current_tier = 0
        for m in SELF_FUNDING_MILESTONES:
            req = float(m["required_reinvest_usd"])
            unlocked = real_reinvest >= req
            if unlocked:
                current_tier = m["tier"]
            pct = 100.0 if req == 0 else min(100.0, round((real_reinvest / req) * 100.0, 1))
            milestones.append({**m, "unlocked": unlocked, "progress_pct": pct})

        connectors = get_connector_readiness()
        return {
            "server_time": utc_now_iso(),
            "config": asdict(cfg),
            "archetypes": ARCHETYPES,
            "connectors": connectors,
            "publish_logs": publish_logs,
            "state": {
                "current_week": current_week,
                "phase0_start_date": phase0_start,
                "phase0_day": phase0_day,
                "phase0_duration_days": cfg.phase0_duration_days,
                "completed_weeks": len(cycles),
                "active_agents": active_cnt,
                "terminated_agents": dead_cnt,
                "max_generation": max_gen,
                "total_killed": sum(int(c["killed_count"]) for c in cycles),
                "total_spawned": sum(int(c["spawned_count"]) for c in cycles),
                "total_traffic": int(cum_metrics["total_traffic"]),
                "total_orders": int(cum_metrics["total_orders"]),
                "published_pages": int(cum_metrics["published_pages"]),
                "connectors_ready": sum(1 for c in connectors if c["configured"]),
                "connectors_total": len(connectors),
                "last_daily_run_at": get_state(conn, "last_daily_run_at", ""),
                "last_evolution_at": get_state(conn, "last_evolution_at", ""),
                "last_site_build_at": get_state(conn, "last_site_build_at", ""),
                "current_funding_tier": current_tier,
            },
            "current_week_live": {
                "week_number": current_week,
                "real_usd": round(float(live_week["real_usd"]), 2),
                "paper_usd": round(float(live_week["paper_usd"]), 2),
                "traffic": int(live_week["traffic"]),
                "orders": int(live_week["orders"]),
                "fitness_usd": round(float(live_week["fit_usd"]), 2),
                "avg_fitness_usd": round(float(live_week["avg_fit"]), 2),
            },
            "treasury": {
                "real": {"gross_usd": round(float(real_t["gross"]), 2), "reinvest_usd": real_reinvest, "owner_usd": round(float(real_t["owner"]), 2)},
                "paper": {"gross_usd": round(float(paper_t["gross"]), 2), "reinvest_usd": round(float(paper_t["reinvest"]), 2), "owner_usd": round(float(paper_t["owner"]), 2)},
                "milestones": milestones,
                "entries": treasury_entries,
            },
            "latest_daily": latest_daily,
            "weekly_cycles": cycles,
            "weekly_strategy_stats": strat_stats,
            "current_archetypes": curr_arch,
            "top_reproducers": top_reproducers,
            "mutations": {
                "evaluated_count": int(mut_eval["evaluated"] or 0),
                "improved_count": int(mut_eval["improved"] or 0),
                "win_rate_pct": round((int(mut_eval["improved"] or 0) / int(mut_eval["evaluated"])) * 100.0, 1) if int(mut_eval["evaluated"] or 0) > 0 else 0.0,
                "avg_delta_usd": round(float(mut_eval["avg_delta"] or 0.0), 2),
                "recent": mutations,
            },
            "deliverables": deliverables,
            "directives": directives,
        }


def _get_agents_payload(status: str, archetype: str) -> dict[str, Any]:
    init_db()
    with db_session() as conn:
        clauses: list[str] = []
        params: list[Any] = []
        if status and status != "ALL":
            clauses.append("status = ?")
            params.append(status)
        if archetype and archetype != "ALL":
            clauses.append("archetype = ?")
            params.append(archetype)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = conn.execute(
            f"""
            SELECT * FROM agents {where}
            ORDER BY CASE WHEN status='ACTIVE' THEN 0 ELSE 1 END,
                     COALESCE(last_rank, 9999) ASC,
                     weekly_fitness_usd DESC, reproduction_index DESC
            LIMIT 300
            """,
            params,
        ).fetchall()
        return {"agents": rows_to_dicts(rows)}


def _get_agent_detail(agent_id: str) -> dict[str, Any] | None:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
        if not row:
            return None
        agent = rows_to_dicts([row])[0]
        parent = None
        if agent.get("parent_id"):
            prow = conn.execute("SELECT id, codename, archetype, generation, status, reproduction_index FROM agents WHERE id = ?", (agent["parent_id"],)).fetchone()
            parent = dict(prow) if prow else None
        children = rows_to_dicts(
            conn.execute("SELECT id, codename, archetype, generation, status, weeks_survived, weekly_traffic, weekly_orders, total_real_usd, reproduction_index FROM agents WHERE parent_id = ? ORDER BY id ASC", (agent_id,)).fetchall()
        )
        birth_mut_row = conn.execute("SELECT * FROM mutation_logs WHERE child_id = ? LIMIT 1", (agent_id,)).fetchone()
        snapshots = rows_to_dicts(conn.execute("SELECT * FROM weekly_agent_snapshots WHERE agent_id = ? ORDER BY week_number DESC", (agent_id,)).fetchall())
        daily_logs = rows_to_dicts(conn.execute("SELECT * FROM agent_daily_logs WHERE agent_id = ? ORDER BY id DESC LIMIT 14", (agent_id,)).fetchall())
        deliverables = rows_to_dicts(conn.execute("SELECT * FROM deliverables WHERE agent_id = ? ORDER BY created_at DESC LIMIT 15", (agent_id,)).fetchall())
        return {
            "agent": agent, "parent": parent, "children": children,
            "birth_mutation": rows_to_dicts([birth_mut_row])[0] if birth_mut_row else None,
            "snapshots": snapshots, "daily_logs": daily_logs, "deliverables": deliverables,
        }


class ApexHTTPHandler(BaseHTTPRequestHandler):
    server_version = "APEX50/2.0"

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, payload: Any, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(min(length, 1_048_576)).decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def _serve_file_under(self, root_dir: Path, rel_path: str) -> None:
        clean = urllib.parse.unquote(rel_path.lstrip("/")) or "index.html"
        target = (root_dir / clean).resolve()
        if target.is_dir():
            target = (target / "index.html").resolve()
        if not str(target).startswith(str(root_dir.resolve())) or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
            return
        mime, _ = mimetypes.guess_type(str(target))
        content = target.read_bytes()
        ctype = mime or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json", "application/xml"):
            ctype = f"{ctype}; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)
        try:
            if path == "/api/health":
                self._send_json({"ok": True, "service": "APEX-50-v2", "time": utc_now_iso()})
                return
            if path == "/api/overview":
                self._send_json(_build_overview_payload())
                return
            if path == "/api/agents":
                self._send_json(_get_agents_payload((qs.get("status", ["ACTIVE"])[0]).upper(), (qs.get("archetype", ["ALL"])[0]).upper()))
                return
            if path.startswith("/api/agents/"):
                aid = urllib.parse.unquote(path.split("/api/agents/", 1)[1]).strip("/")
                det = _get_agent_detail(aid)
                self._send_json(det if det else {"error": f"Agent {aid} không tồn tại"}, status=200 if det else 404)
                return
            if path.startswith("/api/deliverables/") and path.endswith("/content"):
                dlv_id = urllib.parse.unquote(path[len("/api/deliverables/"):-len("/content")]).strip("/")
                with db_session() as conn:
                    row = conn.execute("SELECT * FROM deliverables WHERE id = ?", (dlv_id,)).fetchone()
                if not row:
                    self._send_json({"error": "Không tìm thấy tài sản số"}, status=404)
                    return
                fpath = Path(row["file_path"]).resolve()
                allowed = (
                    str(fpath).startswith(str(ARTIFACTS_DIR.resolve()))
                    or str(fpath).startswith(str(PUBLIC_SITE_DIR.resolve()))
                )
                if not allowed or not fpath.is_file():
                    self._send_json({"error": "Tệp tài sản không còn trên đĩa"}, status=404)
                    return
                self._send_json({"deliverable": dict(row), "content": fpath.read_text(encoding="utf-8", errors="replace")})
                return
            if path.startswith("/api/reports/"):
                wk = int(path.split("/api/reports/", 1)[1].strip("/"))
                rpath = (REPORTS_DIR / f"week_{wk:03d}_report.md").resolve()
                if not str(rpath).startswith(str(REPORTS_DIR.resolve())) or not rpath.is_file():
                    self._send_json({"error": f"Chưa có báo cáo tuần {wk}"}, status=404)
                    return
                self._send_json({"week_number": wk, "path": str(rpath), "content": rpath.read_text(encoding="utf-8", errors="replace")})
                return

            # Serve built public website preview under /site/...
            if path == "/site" or path == "/site/":
                self._serve_file_under(PUBLIC_SITE_DIR, "index.html")
                return
            if path.startswith("/site/"):
                self._serve_file_under(PUBLIC_SITE_DIR, path[len("/site/"):])
                return

            if path == "/" or path == "/index.html":
                self._serve_file_under(STATIC_DIR, "index.html")
                return
            if path in ("/styles.css", "/app.js"):
                self._serve_file_under(STATIC_DIR, path)
                return
            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=500)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        body = self._read_json_body()
        try:
            if path == "/api/actions/daily":
                self._send_json({"ok": True, "result": run_daily_cycle(prefer_live_market=bool(body.get("prefer_live_market", True)), materialize_top_assets=int(body.get("assets", 5)))})
                return
            if path == "/api/actions/autopilot":
                self._send_json({"ok": True, "result": run_autopilot_cycle(prefer_live_market=bool(body.get("prefer_live_market", True)), send_report=True)})
                return
            if path == "/api/actions/build-site":
                res = build_public_site()
                self._send_json({"ok": True, "result": {k: v for k, v in res.items() if k != "urls"}})
                return
            if path == "/api/actions/evolve":
                self._send_json({"ok": True, "result": run_weekly_evolution(auto_run_daily_if_empty=True, rebuild_site=True)})
                return
            if path == "/api/actions/reset":
                res = initialize_population(force_reset=True)
                build_public_site()
                self._send_json({"ok": True, "result": res})
                return
            if path == "/api/revenue/ingest":
                res = ingest_real_revenue(
                    amount_usd=float(body.get("amount_usd", 0)),
                    agent_id=body.get("agent_id") or None,
                    deliverable_id=body.get("deliverable_id") or None,
                    channel=str(body.get("channel") or "DIRECT_SALE"),
                    note=str(body.get("note") or "Ghi nhận doanh thu thật"),
                    orders_count=int(body.get("orders_count", 1)),
                )
                self._send_json({"ok": True, "result": res})
                return
            if path == "/api/traffic/ingest":
                res = record_agent_traffic(
                    agent_id=str(body.get("agent_id") or ""),
                    visits=int(body.get("visits", 0)),
                    outbound_clicks=int(body.get("outbound_clicks", 0)),
                    deliverable_id=body.get("deliverable_id") or None,
                    provider=str(body.get("provider") or "WEBHOOK"),
                )
                self._send_json({"ok": True, "result": res})
                return
            if path == "/api/directives":
                cmd_text = str(body.get("command_text") or "").strip()
                if not cmd_text:
                    self._send_json({"error": "Vui lòng nhập nội dung mệnh lệnh."}, status=400)
                    return
                with db_session() as conn:
                    cur = conn.execute(
                        "INSERT INTO owner_directives (command_text, category, status, created_at) VALUES (?, ?, 'PENDING', ?)",
                        (cmd_text, str(body.get("category") or "STRATEGY").upper(), utc_now_iso()),
                    )
                    did = cur.lastrowid
                self._send_json({"ok": True, "id": did, "status": "PENDING"})
                return
            if path.startswith("/api/directives/") and path.endswith("/apply"):
                did = int(path[len("/api/directives/"):-len("/apply")].strip("/"))
                with db_session() as conn:
                    conn.execute(
                        "UPDATE owner_directives SET status='APPLIED', response_note=?, applied_at=? WHERE id=?",
                        (str(body.get("response_note") or "Đã hoàn tất."), utc_now_iso(), did),
                    )
                self._send_json({"ok": True, "id": did, "status": "APPLIED"})
                return
            if path == "/api/deliverables/status":
                dlv_id = str(body.get("id") or "")
                new_status = str(body.get("status") or "PUBLISHED").upper()
                with db_session() as conn:
                    conn.execute("UPDATE deliverables SET status = ? WHERE id = ?", (new_status, dlv_id))
                self._send_json({"ok": True, "id": dlv_id, "status": new_status})
                return
            if path == "/api/config":
                self._send_json({"ok": True, "config": asdict(update_config(body))})
                return
            self._send_json({"error": "Endpoint không tồn tại"}, status=404)
        except ValueError as exc:
            self._send_json({"error": str(exc)}, status=400)
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=500)


def run_server(host: str = "127.0.0.1", port: int = 8787) -> None:
    init_db()
    server = ThreadingHTTPServer((host, port), ApexHTTPHandler)
    print(f"[APEX-50 v2.0] Dashboard: http://{host}:{port} | Public Site Preview: http://{host}:{port}/site/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
