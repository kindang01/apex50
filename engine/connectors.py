"""
APEX-50 v3 Real-World Connectors:
  - Traffic Sync: GoatCounter API
  - Real Sales Sync: Gumroad API v2, LemonSqueezy API v1, SePay VN Bank API, USDT 3-Chain On-Chain Watcher (Aptos / ERC-20 / Solana)
  - Autonomous AI Cycle: Gemini + Google Search Market Research -> Product Creation -> Organic Marketing
  - Auto-Publishing: IndexNow SEO ping, Dev.to API (using AI marketing articles), Telegram Public Channel
  - Owner 24/7 Reporting: Telegram Bot API
"""

from __future__ import annotations

import json
import math
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .autonomous import run_ai_business_cycle
from .config import ARTIFACTS_DIR, load_config, load_secrets
from .db import db_session, get_state, init_db, rows_to_dicts, set_state, utc_now_iso
from .execution import ingest_real_revenue, record_agent_traffic
from .usdt_watcher import sync_all_usdt_wallets

AGENT_ID_RE = re.compile(r"(AGT-\d{3,5})", re.IGNORECASE)


def _http_request(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    json_body: dict[str, Any] | None = None,
    timeout: float = 12.0,
) -> tuple[int, Any]:
    hdrs = {"User-Agent": "APEX50-Autopilot/3.0"}
    if headers:
        hdrs.update(headers)
    data = None
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        try:
            return resp.status, json.loads(raw)
        except json.JSONDecodeError:
            return resp.status, raw


def _extract_agent_id(*texts: Any) -> str | None:
    for t in texts:
        if not t:
            continue
        m = AGENT_ID_RE.search(str(t))
        if m:
            return m.group(1).upper()
    return None


def _log_publish(week_number: int, provider: str, target_ref: str, status: str, detail: str) -> None:
    with db_session() as conn:
        conn.execute(
            "INSERT INTO publish_logs (week_number, provider, target_ref, status, detail, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (week_number, provider, target_ref, status, detail[:500], utc_now_iso()),
        )


STANDALONE_REPO_AGENT_MAP = {
    "etsy-2026-profit-offsite-ads-calculator": "AGT-024",
    "ai-agent-token-cache-calculator": "AGT-039",
    "freelance-scope-creep-change-order-tool": "AGT-003",
    "webhook-hmac-backoff-dst-cron-debugger": "AGT-023",
    "fastmcp-python-production-starter": "AGT-028",
}


def sync_goatcounter_traffic() -> dict[str, Any]:
    """Sync real verified visitor hits from GoatCounter API v0 with clean-URL -> agent attribution & delta dedup."""
    secrets = load_secrets()
    raw_site = secrets.get("GOATCOUNTER_SITE", "").strip()
    token = secrets.get("GOATCOUNTER_API_TOKEN", "").strip()
    if not raw_site or not token:
        return {"provider": "goatcounter", "status": "SKIPPED_MISSING_KEY"}

    parsed = urllib.parse.urlparse(raw_site if "://" in raw_site else f"https://{raw_site}")
    site = (parsed.netloc or parsed.path.split("/")[0]).strip().rstrip("/")
    if "." not in site:
        site = f"{site}.goatcounter.com"

    now_utc = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    today = now_utc.strftime("%Y-%m-%d")
    start_day = (now_utc - timedelta(days=1)).strftime("%Y-%m-%d")
    start_rfc = (now_utc - timedelta(days=2)).strftime("%Y-%m-%dT00:00:00Z")
    end_rfc = now_utc.strftime("%Y-%m-%dT%H:00:00Z")

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    candidate_urls = [
        f"https://{site}/api/v0/stats/hits?start={urllib.parse.quote(start_rfc)}&end={urllib.parse.quote(end_rfc)}&limit=100",
        f"https://{site}/api/v0/stats/hits?limit=100",
        f"https://{site}/api/v0/stats/hits",
    ]

    payload: Any = None
    last_err = ""
    used_url = ""
    for url in candidate_urls:
        try:
            _st, payload = _http_request(url, headers=headers)
            used_url = url
            break
        except urllib.error.HTTPError as he:
            body_txt = ""
            try:
                body_txt = he.read().decode("utf-8", errors="replace")[:260]
            except Exception:
                pass
            last_err = f"HTTP {he.code} on {url}: {body_txt or he.reason}"
            if he.code in (401, 403):
                break
        except Exception as exc:
            last_err = f"{type(exc).__name__} on {url}: {str(exc)[:200]}"

    if payload is None:
        return {"provider": "goatcounter", "status": "ERROR", "site": site, "error": last_err}

    try:
        hits = payload.get("hits", []) if isinstance(payload, dict) else []

        # Build clean URL/slug lookup from deliverables so buyer-facing clean pages attribute accurately
        slug_to_agent: list[tuple[str, str, str]] = []
        with db_session() as conn:
            for d in conn.execute("SELECT id, agent_id, slug, public_url FROM deliverables WHERE status != 'ARCHIVED_PIVOT'").fetchall():
                sl = str(d["slug"] or "").strip().lower()
                if sl and len(sl) >= 6:
                    slug_to_agent.append((sl, str(d["agent_id"]), str(d["id"])))

        synced_agents, total_visits = 0, 0
        for h in hits:
            path = str(h.get("path", "")).strip()
            count = int(h.get("count", 0))
            if count <= 0:
                continue
            path_l = path.lower()
            aid: str | None = None
            dlv_id: str | None = None

            for repo_slug, rep_aid in STANDALONE_REPO_AGENT_MAP.items():
                if repo_slug in path_l:
                    aid = rep_aid
                    break
            if not aid:
                for sl, d_aid, d_id in slug_to_agent:
                    if sl in path_l:
                        aid, dlv_id = d_aid, d_id
                        break
            if not aid:
                aid = _extract_agent_id(path, h.get("title", ""))
            if not aid:
                continue

            hw_key = f"gc_hw:{start_day}:{today}:{path_l[:140]}"
            with db_session() as conn:
                prev_cnt = int(get_state(conn, hw_key, "0") or "0")
                delta = max(0, count - prev_cnt)
                if delta > 0:
                    set_state(conn, hw_key, str(count))
            if delta <= 0:
                continue

            res = record_agent_traffic(
                agent_id=aid,
                visits=delta,
                deliverable_id=dlv_id,
                external_id=f"gc:{today}:{aid}:{path_l[:90]}:{count}",
                provider="GOATCOUNTER",
            )
            if not res.get("duplicate") and not res.get("skipped"):
                synced_agents += 1
                total_visits += delta
        return {
            "provider": "goatcounter",
            "status": "OK",
            "site": site,
            "endpoint_ok": used_url.split("?")[0],
            "raw_paths_seen": len(hits),
            "agents_updated": synced_agents,
            "visits_added": total_visits,
        }
    except Exception as exc:
        return {"provider": "goatcounter", "status": "ERROR", "site": site, "error": str(exc)}


def sync_gumroad_products() -> dict[str, Any]:
    """Check which products ACTUALLY exist on the Gumroad storefront so we NEVER show links to an empty shop."""
    secrets = load_secrets()
    token = secrets.get("GUMROAD_ACCESS_TOKEN", "").strip()
    if not token:
        with db_session() as conn:
            set_state(conn, "gumroad_live_count", "0")
            set_state(conn, "gumroad_live_products_json", "[]")
        return {"provider": "gumroad_products", "status": "SKIPPED_MISSING_KEY", "live_products": 0}

    url = f"https://api.gumroad.com/v2/products?access_token={urllib.parse.quote(token)}"
    try:
        _st, payload = _http_request(url)
        raw_prods = payload.get("products", []) if isinstance(payload, dict) else []
        live = [
            {
                "id": str(p.get("id", "")),
                "name": str(p.get("name", "")),
                "short_url": str(p.get("short_url", "")),
                "price": round(int(p.get("price", 0)) / 100.0, 2),
                "published": bool(p.get("published", False)),
            }
            for p in raw_prods
            if p.get("published") and not p.get("deleted")
        ]
        with db_session() as conn:
            set_state(conn, "gumroad_live_count", str(len(live)))
            set_state(conn, "gumroad_live_products_json", json.dumps(live, ensure_ascii=False))
        return {"provider": "gumroad_products", "status": "OK", "live_products": len(live), "products": live[:10]}
    except Exception as exc:
        return {"provider": "gumroad_products", "status": "ERROR", "error": str(exc)[:200]}


def sync_gumroad_sales() -> dict[str, Any]:
    secrets = load_secrets()
    token = secrets.get("GUMROAD_ACCESS_TOKEN", "").strip()
    if not token:
        return {"provider": "gumroad", "status": "SKIPPED_MISSING_KEY"}

    after = (datetime.now(timezone.utc) - timedelta(days=14)).strftime("%Y-%m-%d")
    url = f"https://api.gumroad.com/v2/sales?access_token={urllib.parse.quote(token)}&after={after}"
    try:
        _st, payload = _http_request(url)
        sales = payload.get("sales", []) if isinstance(payload, dict) else []
        imported, gross_added = 0, 0.0
        for s in sales:
            if s.get("refunded") or s.get("chargebacked"):
                continue
            sale_id = str(s.get("id", ""))
            usd = round(int(s.get("price", 0)) / 100.0, 2)
            if not sale_id or usd <= 0:
                continue
            aid = _extract_agent_id(s.get("url_params"), s.get("referrer"), s.get("product_name"), s.get("custom_fields"))
            res = ingest_real_revenue(
                amount_usd=usd, agent_id=aid, channel="GUMROAD",
                note=f"Gumroad sale #{sale_id}: {s.get('product_name', '')}", orders_count=1, external_id=f"gumroad:{sale_id}",
            )
            if not res.get("duplicate"):
                imported += 1
                gross_added += usd
        return {"provider": "gumroad", "status": "OK", "orders_imported": imported, "usd_added": round(gross_added, 2)}
    except Exception as exc:
        return {"provider": "gumroad", "status": "ERROR", "error": str(exc)}


def sync_lemonsqueezy_sales() -> dict[str, Any]:
    secrets = load_secrets()
    api_key = secrets.get("LEMONSQUEEZY_API_KEY", "").strip()
    store_id = secrets.get("LEMONSQUEEZY_STORE_ID", "").strip()
    if not api_key or not store_id:
        return {"provider": "lemonsqueezy", "status": "SKIPPED_MISSING_KEY"}
    url = f"https://api.lemonsqueezy.com/v1/orders?filter[store_id]={urllib.parse.quote(store_id)}&page[size]=50"
    try:
        _st, payload = _http_request(url, headers={"Authorization": f"Bearer {api_key}", "Accept": "application/vnd.api+json"})
        imported, gross_added = 0, 0.0
        for o in (payload.get("data", []) if isinstance(payload, dict) else []):
            oid = str(o.get("id", ""))
            attrs = o.get("attributes") or {}
            if attrs.get("status") != "paid":
                continue
            usd = round(float(attrs.get("total_usd", 0)) / 100.0, 2)
            if not oid or usd <= 0:
                continue
            first_item = attrs.get("first_order_item") or {}
            aid = _extract_agent_id(first_item.get("product_name"), json.dumps(attrs))
            res = ingest_real_revenue(amount_usd=usd, agent_id=aid, channel="LEMONSQUEEZY", note=f"LS #{oid}", orders_count=1, external_id=f"ls:{oid}")
            if not res.get("duplicate"):
                imported += 1
                gross_added += usd
        return {"provider": "lemonsqueezy", "status": "OK", "orders_imported": imported, "usd_added": round(gross_added, 2)}
    except Exception as exc:
        return {"provider": "lemonsqueezy", "status": "ERROR", "error": str(exc)}


def sync_sepay_transactions(vnd_per_usd: float = 25000.0) -> dict[str, Any]:
    secrets = load_secrets()
    token = secrets.get("SEPAY_API_TOKEN", "").strip()
    if not token:
        return {"provider": "sepay", "status": "SKIPPED_MISSING_KEY"}
    try:
        _st, payload = _http_request("https://my.sepay.vn/userapi/transactions/list?limit=50", headers={"Authorization": f"Bearer {token}"})
        imported, gross_usd = 0, 0.0
        for tx in (payload.get("transactions", []) if isinstance(payload, dict) else []):
            amt_in = float(tx.get("amount_in") or 0)
            content = str(tx.get("transaction_content") or "")
            tx_id = str(tx.get("id") or "")
            if amt_in <= 0 or not tx_id or "APEX50" not in content.upper():
                continue
            usd = round(amt_in / vnd_per_usd, 2)
            if usd <= 0:
                continue
            res = ingest_real_revenue(amount_usd=usd, agent_id=_extract_agent_id(content), channel="VIETQR_SEPAY", note=f"VietQR +{int(amt_in):,} VND", orders_count=1, external_id=f"sepay:{tx_id}")
            if not res.get("duplicate"):
                imported += 1
                gross_usd += usd
        return {"provider": "sepay", "status": "OK", "orders_imported": imported, "usd_added": round(gross_usd, 2)}
    except Exception as exc:
        return {"provider": "sepay", "status": "ERROR", "error": str(exc)}


def ping_indexnow(urls: list[str]) -> dict[str, Any]:
    secrets = load_secrets()
    base_url = secrets.get("SITE_BASE_URL", "").strip().rstrip("/")
    key = secrets.get("INDEXNOW_KEY", "").strip()
    if not base_url or not key or not urls:
        return {"provider": "indexnow", "status": "SKIPPED_MISSING_KEY"}
    host = urllib.parse.urlparse(base_url).netloc
    if not host:
        return {"provider": "indexnow", "status": "ERROR", "error": "Invalid SITE_BASE_URL"}
    body = {"host": host, "key": key, "keyLocation": f"{base_url}/{key}.txt", "urlList": urls[:100]}
    try:
        st, _resp = _http_request("https://api.indexnow.org/indexnow", method="POST", json_body=body)
        with db_session() as conn:
            wk = int(get_state(conn, "current_week", "1"))
        _log_publish(wk, "INDEXNOW", f"{len(body['urlList'])} URLs", "OK", f"HTTP {st}")
        return {"provider": "indexnow", "status": "OK", "http_status": st, "urls_pinged": len(body["urlList"])}
    except Exception as exc:
        return {"provider": "indexnow", "status": "ERROR", "error": str(exc)}


def _load_ai_marketing(dlv_id: str) -> dict[str, Any] | None:
    p = ARTIFACTS_DIR / "marketing" / f"{dlv_id}.json"
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8")).get("marketing")
        except Exception:
            return None
    return None


def publish_to_devto(max_posts: int = 1) -> dict[str, Any]:
    """Auto-publish AI-written organic marketing articles to Dev.to with canonical link back to storefront."""
    secrets = load_secrets()
    api_key = secrets.get("DEVTO_API_KEY", "").strip()
    if not api_key:
        return {"provider": "devto", "status": "SKIPPED_MISSING_KEY"}

    base_url = secrets.get("SITE_BASE_URL", "").strip().rstrip("/")
    published: list[str] = []
    with db_session() as conn:
        wk = int(get_state(conn, "current_week", "1"))
        already = {r["target_ref"] for r in conn.execute("SELECT target_ref FROM publish_logs WHERE provider='DEVTO' AND status='OK'").fetchall()}
        candidates = rows_to_dicts(
            conn.execute(
                "SELECT * FROM deliverables WHERE archetype IN ('CONTENT_AFFILIATE','DIGITAL_PRODUCT','MICRO_SAAS_FREELANCE') ORDER BY CASE WHEN id LIKE 'AI-%' THEN 0 ELSE 1 END, week_number DESC, quality_score DESC LIMIT 20"
            ).fetchall()
        )

    for c in candidates:
        if len(published) >= max_posts:
            break
        if c["id"] in already:
            continue
        mkt = _load_ai_marketing(c["id"])
        canon = c.get("public_url") or ""
        if canon and not canon.startswith("http") and base_url:
            canon = f"{base_url}/{canon.lstrip('/')}"

        if mkt and mkt.get("devto_markdown"):
            title = str(mkt.get("devto_title") or c["title"])[:110]
            body_md = str(mkt["devto_markdown"])
            tags = mkt.get("devto_tags") or ["ai", "productivity", "tools"]
        else:
            fp = Path(c["file_path"])
            if not fp.is_file() or fp.suffix.lower() != ".md":
                continue
            title = c["title"][:110]
            body_md = fp.read_text(encoding="utf-8", errors="replace")
            if canon.startswith("http"):
                body_md += f"\n\n---\nTry the interactive tool & download kit: {canon}\n"
            tags = ["ai", "productivity", "automation", "tools"]

        payload: dict[str, Any] = {"article": {"title": title, "published": True, "body_markdown": body_md, "tags": tags[:4]}}
        if canon.startswith("http"):
            payload["article"]["canonical_url"] = canon
        try:
            _st, resp = _http_request("https://dev.to/api/articles", method="POST", headers={"api-key": api_key}, json_body=payload)
            art_url = resp.get("url", "") if isinstance(resp, dict) else ""
            _log_publish(wk, "DEVTO", c["id"], "OK", art_url or "Published")
            published.append(art_url or c["id"])
        except Exception as exc:
            _log_publish(wk, "DEVTO", c["id"], "ERROR", str(exc))
            return {"provider": "devto", "status": "ERROR", "error": str(exc)}

    return {"provider": "devto", "status": "OK", "published": published}


def publish_to_telegram_channel(max_posts: int = 2) -> dict[str, Any]:
    secrets = load_secrets()
    token = secrets.get("TELEGRAM_BOT_TOKEN", "").strip()
    chan = secrets.get("TELEGRAM_PUBLIC_CHANNEL_ID", "").strip()
    if not token or not chan:
        return {"provider": "telegram_channel", "status": "SKIPPED_MISSING_KEY"}

    base_url = secrets.get("SITE_BASE_URL", "").strip().rstrip("/")
    posted: list[str] = []
    with db_session() as conn:
        wk = int(get_state(conn, "current_week", "1"))
        already = {r["target_ref"] for r in conn.execute("SELECT target_ref FROM publish_logs WHERE provider='TELEGRAM_CHANNEL' AND status='OK'").fetchall()}
        items = rows_to_dicts(conn.execute("SELECT * FROM deliverables ORDER BY CASE WHEN id LIKE 'AI-%' THEN 0 ELSE 1 END, created_at DESC LIMIT 15").fetchall())

    for it in items:
        if len(posted) >= max_posts:
            break
        if it["id"] in already:
            continue
        link = it.get("public_url") or ""
        if link and not link.startswith("http") and base_url:
            link = f"{base_url}/{link.lstrip('/')}"
        mkt = _load_ai_marketing(it["id"])
        text = str(mkt["telegram_post"]) if (mkt and mkt.get("telegram_post")) else (
            f"⚡ <b>{it['title']}</b>\n🤖 Agent <code>{it['agent_id']}</code>\n🔗 {link}"
        )
        try:
            _http_request(
                f"https://api.telegram.org/bot{token}/sendMessage",
                method="POST",
                json_body={"chat_id": chan, "text": text, "parse_mode": "HTML"},
            )
            _log_publish(wk, "TELEGRAM_CHANNEL", it["id"], "OK", link or "Sent")
            posted.append(it["id"])
        except Exception as exc:
            _log_publish(wk, "TELEGRAM_CHANNEL", it["id"], "ERROR", str(exc))
            return {"provider": "telegram_channel", "status": "ERROR", "error": str(exc)}
    return {"provider": "telegram_channel", "status": "OK", "posted": posted}


def send_owner_telegram_report(kind: str = "daily") -> dict[str, Any]:
    secrets = load_secrets()
    token = secrets.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = secrets.get("TELEGRAM_OWNER_CHAT_ID", "").strip()
    if not token or not chat_id:
        return {"provider": "telegram_owner", "status": "SKIPPED_MISSING_KEY"}

    cfg = load_config()
    base_url = secrets.get("SITE_BASE_URL", "").strip().rstrip("/")
    with db_session() as conn:
        wk = int(get_state(conn, "current_week", "1"))
        start_str = get_state(conn, "phase0_start_date", datetime.now(timezone.utc).strftime("%Y-%m-%d"))
        start_dt = datetime.strptime(start_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        p0_day = min(cfg.phase0_duration_days, max(1, (datetime.now(timezone.utc) - start_dt).days + 1))

        real_t = conn.execute("SELECT COALESCE(SUM(gross_usd),0) AS g, COALESCE(SUM(reinvest_usd),0) AS r, COALESCE(SUM(owner_usd),0) AS o FROM treasury_ledger WHERE ledger_type='REAL'").fetchone()
        wk_live = conn.execute("SELECT COALESCE(SUM(weekly_traffic),0) AS tr, COALESCE(SUM(weekly_orders),0) AS od, COALESCE(SUM(weekly_real_usd),0) AS ru FROM agents WHERE status='ACTIVE'").fetchone()
        biz_cnt = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status='ACTIVE' AND archetype NOT IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')").fetchone()["c"]
        quant_cnt = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status='ACTIVE' AND archetype IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')").fetchone()["c"]
        ai_cnt = conn.execute("SELECT COUNT(*) AS c FROM deliverables WHERE id LIKE 'AI-%' OR id LIKE 'V4-%'").fetchone()["c"]
        last_cyc = conn.execute("SELECT * FROM weekly_cycles ORDER BY week_number DESC LIMIT 1").fetchone()
        top3 = conn.execute(
            """
            SELECT a.id, a.archetype, a.weekly_traffic, a.weekly_orders, a.weekly_real_usd,
                   COALESCE(l.bfs_score, 0.0) AS bfs, COALESCE(l.status, 'CHALLENGER') AS lc_status
            FROM agents a LEFT JOIN lifecycle l ON l.agent_id = a.id
            WHERE a.status='ACTIVE' AND a.archetype NOT IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')
            ORDER BY bfs DESC, a.weekly_real_usd DESC LIMIT 3
            """
        ).fetchall()
        top3_quant = conn.execute(
            """
            SELECT a.id, a.archetype, a.weekly_paper_usd, a.total_paper_usd, COALESCE(l.bfs_score, 0.0) AS bfs
            FROM agents a LEFT JOIN lifecycle l ON l.agent_id = a.id
            WHERE a.status='ACTIVE' AND a.archetype IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')
            ORDER BY bfs DESC, a.total_paper_usd DESC LIMIT 4
            """
        ).fetchall()
        reserve_cnt = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status='RESEARCH_RESERVE'").fetchone()["c"]
        ver_mismatch = conn.execute("SELECT COUNT(*) AS c FROM verifications WHERE week_number=? AND status='MISMATCH'", (wk,)).fetchone()["c"]
        gr_live = int(get_state(conn, "gumroad_live_count", "0") or "0")

    title = "⚔️ WAR ROOM TUẦN APEX-50 v7 (8 KD + 4 TRADING)" if kind == "weekly" else "⚡ BÁO CÁO 24/7 APEX-50 v7 (8 KD + 4 TRADING)"
    top_lines = "\n".join(
        f"  • <code>{r['id']}</code> [{r['lc_status']} • BFS {r['bfs']:.1f}]: {r['weekly_traffic']} traffic | {r['weekly_orders']} đơn | ${r['weekly_real_usd']:.2f}"
        for r in top3
    )
    quant_lines = "\n".join(
        f"  • <code>{q['id']}</code> ({q['archetype']} • BFS {q['bfs']:.1f}): Tuần {q['weekly_paper_usd']:+.2f}$ | Tổng {q['total_paper_usd']:+.2f}$ nến thật"
        for q in top3_quant
    )
    cyc_line = (
        f"\n🧬 War Room gần nhất (W{last_cyc['week_number']}): Chuyển Reserve/loại -{last_cyc['killed_count']} / Sinh mới +{last_cyc['spawned_count']} | Thắng: <b>{last_cyc['winning_archetype']}</b>"
        if last_cyc else ""
    )
    msg = (
        f"<b>{title}</b>\n"
        f"🗓 Giai đoạn 0: Ngày <b>{p0_day}/{cfg.phase0_duration_days}</b> • Tuần {wk} • 🛡️ Judge MISMATCH: <b>{ver_mismatch}</b>\n"
        f"💵 Tổng Tiền Thật Đã Kiểm Chứng (USDT+Gumroad[{gr_live} SP]): <b>${real_t['g']:,.2f}</b>\n"
        f"🏦 Quỹ 70% tái đầu tư: <b>${real_t['r']:,.2f}</b> | 👤 Trích chủ nhân 30%: <b>${real_t['o']:,.2f}</b>\n"
        f"🤖 Đội hình công bằng: <b>{biz_cnt} Kinh Doanh</b> + <b>{quant_cnt} Trading nến thật</b> = <b>{biz_cnt + quant_cnt} hoạt động</b> (Lưu kho Reserve: {reserve_cnt})\n"
        f"📈 Tuần này: <b>{wk_live['tr']:,}</b> traffic thật • <b>{wk_live['od']}</b> đơn thật"
        f"{cyc_line}\n\n"
        f"🏆 Top 3 Kinh Doanh (8 con hoạt động):\n{top_lines}\n\n"
        f"🧪 4 Con Trading Nến Thật Binance:\n{quant_lines}\n"
        + (f"\n🌐 Dashboard 1-Link v7: {base_url}/dashboard/index.html" if base_url else "")
    )
    try:
        _http_request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            method="POST",
            json_body={"chat_id": chat_id, "text": msg, "parse_mode": "HTML"},
        )
        _log_publish(wk, "TELEGRAM_OWNER", kind, "OK", "Sent v3 report")
        return {"provider": "telegram_owner", "status": "OK"}
    except Exception as exc:
        return {"provider": "telegram_owner", "status": "ERROR", "error": str(exc)}


def run_autopilot_cycle(prefer_live_market: bool = True, send_report: bool = True) -> dict[str, Any]:
    """
    APEX-50 v3 Full 24/7 Hands-Free Cycle:
      1. Sync real payments & traffic (USDT 3-Chain Aptos/ERC-20/Solana + Gumroad + GoatCounter + SePay)
      2. Run Autonomous Gemini AI Research -> Product Creation -> Marketing Generation (when GEMINI_API_KEY set)
      3. Execute 50-agent daily cycle (Business Swarm + Isolated Virtual Trading Lab)
      4. Rebuild public site (Micro-Tools, AI Tools, .ZIP Kits, PayPal + 3-Chain USDT Checkout, Mobile Dashboard)
      5. Distribute organically (IndexNow SEO ping + Dev.to AI Articles + Telegram Channel)
      6. Push 24/7 Executive Report to Owner Telegram
    """
    init_db()
    from .execution import run_daily_cycle
    from .site_builder import build_public_site

    syncs = {
        "usdt_multichain": sync_all_usdt_wallets(),
        "goatcounter": sync_goatcounter_traffic(),
        "gumroad_products": sync_gumroad_products(),
        "gumroad": sync_gumroad_sales(),
        "lemonsqueezy": sync_lemonsqueezy_sales(),
        "sepay": sync_sepay_transactions(),
    }
    ai_cycle = run_ai_business_cycle()
    daily = run_daily_cycle(prefer_live_market=prefer_live_market, materialize_top_assets=5, rebuild_site=False)
    site = build_public_site()

    from .marketing_engine import run_multi_channel_marketing

    mkt = run_multi_channel_marketing()
    publishes = {
        "indexnow": ping_indexnow(site.get("urls", [])),
        **mkt,
    }
    report_res = send_owner_telegram_report(kind="daily") if send_report else {"status": "SKIPPED"}

    with db_session() as conn:
        now = utc_now_iso()
        set_state(conn, "last_sync_at", now)
        set_state(conn, "last_publish_at", now)

    return {
        "timestamp": utc_now_iso(),
        "syncs": syncs,
        "ai_cycle": ai_cycle,
        "daily": daily,
        "site": {k: v for k, v in site.items() if k != "urls"},
        "publishes": publishes,
        "owner_report": report_res,
    }
