"""
Real-world 24/7 external connectors for APEX-50:
- Real Traffic Sync: GoatCounter API (free tier)
- Real Sales & Order Sync: Gumroad API v2, LemonSqueezy API v1, SePay VN Bank API
- Auto-Publishing & Traffic Distribution: IndexNow SEO ping, Dev.to API, Telegram Public Channel
- Owner 24/7 Phone Reporting: Telegram Bot API
All connectors fail safely / report SKIPPED_MISSING_KEY when a key is left blank in secrets.env.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .config import load_config, load_secrets
from .db import db_session, get_state, init_db, rows_to_dicts, set_state, utc_now_iso
from .execution import ingest_real_revenue, record_agent_traffic

AGENT_ID_RE = re.compile(r"(AGT-\d{3,5})", re.IGNORECASE)


def _http_request(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    json_body: dict[str, Any] | None = None,
    timeout: float = 12.0,
) -> tuple[int, Any]:
    hdrs = {"User-Agent": "APEX50-Autopilot/2.0"}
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
            """
            INSERT INTO publish_logs (week_number, provider, target_ref, status, detail, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (week_number, provider, target_ref, status, detail[:500], utc_now_iso()),
        )


def sync_goatcounter_traffic() -> dict[str, Any]:
    """Pull real per-path hit counts from GoatCounter API and attribute traffic to owning agents."""
    secrets = load_secrets()
    site = secrets.get("GOATCOUNTER_SITE", "").strip().removeprefix("https://").removeprefix("http://").rstrip("/")
    token = secrets.get("GOATCOUNTER_API_TOKEN", "").strip()
    if not site or not token:
        return {"provider": "goatcounter", "status": "SKIPPED_MISSING_KEY"}

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    start = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    url = f"https://{site}/api/v0/stats/hits?start={start}&end={today}"
    try:
        _st, payload = _http_request(url, headers={"Authorization": f"Bearer {token}"})
        hits = payload.get("hits", []) if isinstance(payload, dict) else []
        synced_agents = 0
        total_visits = 0
        for h in hits:
            path = str(h.get("path", ""))
            count = int(h.get("count", 0))
            if count <= 0:
                continue
            aid = _extract_agent_id(path, h.get("title", ""))
            if not aid:
                continue
            ext_id = f"gc:{today}:{aid}:{path}:{count}"
            res = record_agent_traffic(agent_id=aid, visits=count, external_id=ext_id, provider="GOATCOUNTER")
            if not res.get("duplicate") and not res.get("skipped"):
                synced_agents += 1
                total_visits += count
        return {"provider": "goatcounter", "status": "OK", "agents_updated": synced_agents, "visits_added": total_visits}
    except Exception as exc:
        return {"provider": "goatcounter", "status": "ERROR", "error": str(exc)}


def sync_gumroad_sales() -> dict[str, Any]:
    """Pull real paid sales from Gumroad API v2 and split 70/30 automatically."""
    secrets = load_secrets()
    token = secrets.get("GUMROAD_ACCESS_TOKEN", "").strip()
    if not token:
        return {"provider": "gumroad", "status": "SKIPPED_MISSING_KEY"}

    after = (datetime.now(timezone.utc) - timedelta(days=14)).strftime("%Y-%m-%d")
    url = f"https://api.gumroad.com/v2/sales?access_token={urllib.parse.quote(token)}&after={after}"
    try:
        _st, payload = _http_request(url)
        sales = payload.get("sales", []) if isinstance(payload, dict) else []
        imported = 0
        gross_added = 0.0
        for s in sales:
            if s.get("refunded") or s.get("chargebacked"):
                continue
            sale_id = str(s.get("id", ""))
            price_cents = int(s.get("price", 0))
            usd = round(price_cents / 100.0, 2)
            if not sale_id or usd <= 0:
                continue
            aid = _extract_agent_id(s.get("url_params"), s.get("referrer"), s.get("product_name"), s.get("custom_fields"))
            res = ingest_real_revenue(
                amount_usd=usd,
                agent_id=aid,
                channel="GUMROAD",
                note=f"Gumroad sale #{sale_id}: {s.get('product_name', '')}",
                orders_count=1,
                external_id=f"gumroad:{sale_id}",
            )
            if not res.get("duplicate"):
                imported += 1
                gross_added += usd
        return {"provider": "gumroad", "status": "OK", "orders_imported": imported, "usd_added": round(gross_added, 2)}
    except Exception as exc:
        return {"provider": "gumroad", "status": "ERROR", "error": str(exc)}


def sync_lemonsqueezy_sales() -> dict[str, Any]:
    """Pull real paid orders from LemonSqueezy API v1."""
    secrets = load_secrets()
    api_key = secrets.get("LEMONSQUEEZY_API_KEY", "").strip()
    store_id = secrets.get("LEMONSQUEEZY_STORE_ID", "").strip()
    if not api_key or not store_id:
        return {"provider": "lemonsqueezy", "status": "SKIPPED_MISSING_KEY"}

    url = f"https://api.lemonsqueezy.com/v1/orders?filter[store_id]={urllib.parse.quote(store_id)}&page[size]=50"
    try:
        _st, payload = _http_request(
            url,
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/vnd.api+json"},
        )
        orders = payload.get("data", []) if isinstance(payload, dict) else []
        imported = 0
        gross_added = 0.0
        for o in orders:
            oid = str(o.get("id", ""))
            attrs = o.get("attributes") or {}
            if attrs.get("status") != "paid":
                continue
            usd = round(float(attrs.get("total_usd", 0)) / 100.0, 2)
            if not oid or usd <= 0:
                continue
            first_item = attrs.get("first_order_item") or {}
            aid = _extract_agent_id(first_item.get("product_name"), attrs.get("user_email"), json.dumps(attrs))
            res = ingest_real_revenue(
                amount_usd=usd,
                agent_id=aid,
                channel="LEMONSQUEEZY",
                note=f"LemonSqueezy order #{oid}: {first_item.get('product_name', '')}",
                orders_count=1,
                external_id=f"ls:{oid}",
            )
            if not res.get("duplicate"):
                imported += 1
                gross_added += usd
        return {"provider": "lemonsqueezy", "status": "OK", "orders_imported": imported, "usd_added": round(gross_added, 2)}
    except Exception as exc:
        return {"provider": "lemonsqueezy", "status": "ERROR", "error": str(exc)}


def sync_sepay_transactions(vnd_per_usd: float = 25000.0) -> dict[str, Any]:
    """Pull incoming VN bank transfers via SePay API matching 'APEX50 AGT-XXX' memo."""
    secrets = load_secrets()
    token = secrets.get("SEPAY_API_TOKEN", "").strip()
    if not token:
        return {"provider": "sepay", "status": "SKIPPED_MISSING_KEY"}

    url = "https://my.sepay.vn/userapi/transactions/list?limit=50"
    try:
        _st, payload = _http_request(url, headers={"Authorization": f"Bearer {token}"})
        txs = payload.get("transactions", []) if isinstance(payload, dict) else []
        imported = 0
        gross_usd = 0.0
        for tx in txs:
            amt_in = float(tx.get("amount_in") or 0)
            content = str(tx.get("transaction_content") or "")
            tx_id = str(tx.get("id") or "")
            if amt_in <= 0 or not tx_id:
                continue
            if "APEX50" not in content.upper():
                continue
            aid = _extract_agent_id(content)
            usd = round(amt_in / vnd_per_usd, 2)
            if usd <= 0:
                continue
            res = ingest_real_revenue(
                amount_usd=usd,
                agent_id=aid,
                channel="VIETQR_SEPAY",
                note=f"VietQR +{int(amt_in):,} VND ({content[:80]})",
                orders_count=1,
                external_id=f"sepay:{tx_id}",
            )
            if not res.get("duplicate"):
                imported += 1
                gross_usd += usd
        return {"provider": "sepay", "status": "OK", "orders_imported": imported, "usd_added": round(gross_usd, 2)}
    except Exception as exc:
        return {"provider": "sepay", "status": "ERROR", "error": str(exc)}


def ping_indexnow(urls: list[str]) -> dict[str, Any]:
    """Notify Bing/Yandex/Seznam immediately via IndexNow when new pages are built."""
    secrets = load_secrets()
    base_url = secrets.get("SITE_BASE_URL", "").strip().rstrip("/")
    key = secrets.get("INDEXNOW_KEY", "").strip()
    if not base_url or not key or not urls:
        return {"provider": "indexnow", "status": "SKIPPED_MISSING_KEY"}

    parsed = urllib.parse.urlparse(base_url)
    host = parsed.netloc
    if not host:
        return {"provider": "indexnow", "status": "ERROR", "error": "SITE_BASE_URL không hợp lệ"}

    body = {
        "host": host,
        "key": key,
        "keyLocation": f"{base_url}/{key}.txt",
        "urlList": urls[:100],
    }
    try:
        st, _resp = _http_request("https://api.indexnow.org/indexnow", method="POST", json_body=body)
        with db_session() as conn:
            wk = int(get_state(conn, "current_week", "1"))
        _log_publish(wk, "INDEXNOW", f"{len(body['urlList'])} URLs", "OK", f"HTTP {st}")
        return {"provider": "indexnow", "status": "OK", "http_status": st, "urls_pinged": len(body["urlList"])}
    except Exception as exc:
        return {"provider": "indexnow", "status": "ERROR", "error": str(exc)}


def publish_to_devto(max_posts: int = 1) -> dict[str, Any]:
    """Auto-publish unpublished SEO/tool articles to Dev.to with canonical link back to storefront."""
    secrets = load_secrets()
    api_key = secrets.get("DEVTO_API_KEY", "").strip()
    if not api_key:
        return {"provider": "devto", "status": "SKIPPED_MISSING_KEY"}

    base_url = secrets.get("SITE_BASE_URL", "").strip().rstrip("/")
    published: list[str] = []

    with db_session() as conn:
        wk = int(get_state(conn, "current_week", "1"))
        already = {
            r["target_ref"]
            for r in conn.execute("SELECT target_ref FROM publish_logs WHERE provider='DEVTO' AND status='OK'").fetchall()
        }
        candidates = rows_to_dicts(
            conn.execute(
                """
                SELECT * FROM deliverables
                WHERE archetype IN ('CONTENT_AFFILIATE', 'DIGITAL_PRODUCT', 'MICRO_SAAS_FREELANCE')
                ORDER BY week_number DESC, quality_score DESC LIMIT 20
                """
            ).fetchall()
        )

    for c in candidates:
        if len(published) >= max_posts:
            break
        if c["id"] in already:
            continue
        fp = Path(c["file_path"])
        if not fp.is_file() or fp.suffix.lower() != ".md":
            continue
        body_md = fp.read_text(encoding="utf-8", errors="replace")
        canon = c.get("public_url") or ""
        if canon and not canon.startswith("http") and base_url:
            canon = f"{base_url}/{canon.lstrip('/')}"
        if canon.startswith("http"):
            body_md += f"\n\n---\n👉 **Truy cập bản đầy đủ & công cụ miễn phí tại**: {canon}\n"
        payload: dict[str, Any] = {
            "article": {
                "title": c["title"][:120],
                "published": True,
                "body_markdown": body_md,
                "tags": ["ai", "productivity", "automation", "tools"],
            }
        }
        if canon.startswith("http"):
            payload["article"]["canonical_url"] = canon
        try:
            _st, resp = _http_request(
                "https://dev.to/api/articles",
                method="POST",
                headers={"api-key": api_key},
                json_body=payload,
            )
            art_url = resp.get("url", "") if isinstance(resp, dict) else ""
            _log_publish(wk, "DEVTO", c["id"], "OK", art_url or "Published")
            published.append(art_url or c["id"])
        except Exception as exc:
            _log_publish(wk, "DEVTO", c["id"], "ERROR", str(exc))
            return {"provider": "devto", "status": "ERROR", "error": str(exc)}

    return {"provider": "devto", "status": "OK", "published": published}


def publish_to_telegram_channel(max_posts: int = 2) -> dict[str, Any]:
    """Post newest Micro-Tools / Digital Kits / Crypto Signals to public Telegram channel."""
    secrets = load_secrets()
    token = secrets.get("TELEGRAM_BOT_TOKEN", "").strip()
    chan = secrets.get("TELEGRAM_PUBLIC_CHANNEL_ID", "").strip()
    if not token or not chan:
        return {"provider": "telegram_channel", "status": "SKIPPED_MISSING_KEY"}

    base_url = secrets.get("SITE_BASE_URL", "").strip().rstrip("/")
    posted: list[str] = []
    with db_session() as conn:
        wk = int(get_state(conn, "current_week", "1"))
        already = {
            r["target_ref"]
            for r in conn.execute("SELECT target_ref FROM publish_logs WHERE provider='TELEGRAM_CHANNEL' AND status='OK'").fetchall()
        }
        items = rows_to_dicts(
            conn.execute("SELECT * FROM deliverables ORDER BY created_at DESC, quality_score DESC LIMIT 15").fetchall()
        )

    for it in items:
        if len(posted) >= max_posts:
            break
        if it["id"] in already:
            continue
        link = it.get("public_url") or ""
        if link and not link.startswith("http") and base_url:
            link = f"{base_url}/{link.lstrip('/')}"
        text = (
            f"⚡ <b>{it['title']}</b>\n"
            f"🤖 Agent: <code>{it['agent_id']}</code> • Điểm chất lượng: <b>{it['quality_score']:.1f}/100</b>\n"
            f"📦 Kênh: {it['channel']}\n"
            + (f"🔗 Trải nghiệm / Tải về: {link}" if link else "")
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
    """Send executive summary straight to Owner's phone via Telegram Bot."""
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

        real_t = conn.execute(
            "SELECT COALESCE(SUM(gross_usd),0) AS g, COALESCE(SUM(reinvest_usd),0) AS r, COALESCE(SUM(owner_usd),0) AS o FROM treasury_ledger WHERE ledger_type='REAL'"
        ).fetchone()
        wk_live = conn.execute(
            "SELECT COALESCE(SUM(weekly_traffic),0) AS tr, COALESCE(SUM(weekly_orders),0) AS od, COALESCE(SUM(weekly_real_usd),0) AS ru FROM agents WHERE status='ACTIVE'"
        ).fetchone()
        last_cyc = conn.execute("SELECT * FROM weekly_cycles ORDER BY week_number DESC LIMIT 1").fetchone()
        top3 = conn.execute(
            "SELECT id, archetype, weekly_traffic, weekly_orders, weekly_real_usd, reproduction_index FROM agents WHERE status='ACTIVE' ORDER BY weekly_fitness_usd DESC LIMIT 3"
        ).fetchall()

    title = "📊 BÁO CÁO TUẦN APEX-50 (TIẾN HÓA KHẮC NGHIỆT)" if kind == "weekly" else "⚡ BÁO CÁO 24/7 APEX-50"
    top_lines = "\n".join(
        f"  • <code>{r['id']}</code> ({r['archetype']}): {r['weekly_traffic']} traffic | {r['weekly_orders']} đơn | ${r['weekly_real_usd']:.2f} | CSNB {r['reproduction_index']:.1f}"
        for r in top3
    )
    cyc_line = (
        f"\n🧬 Tuần chốt gần nhất (W{last_cyc['week_number']}): Khai tử -{last_cyc['killed_count']} / Sản sinh +{last_cyc['spawned_count']} | Thắng: <b>{last_cyc['winning_archetype']}</b>"
        if last_cyc
        else ""
    )
    msg = (
        f"<b>{title}</b>\n"
        f"🗓 Giai đoạn 0: Ngày <b>{p0_day}/{cfg.phase0_duration_days}</b> • Tuần {wk}\n"
        f"💵 Tổng Tiền Thật: <b>${real_t['g']:,.2f}</b> (Quỹ 70%: ${real_t['r']:,.2f} | Chủ nhân 30%: ${real_t['o']:,.2f})\n"
        f"📈 Tuần này: <b>{wk_live['tr']:,}</b> traffic thật • <b>{wk_live['od']}</b> đơn • <b>${wk_live['ru']:,.2f}</b>"
        f"{cyc_line}\n\n"
        f"🏆 Top 3 Agent hiện tại:\n{top_lines}\n"
        + (f"\n🌐 Dashboard Di Động 24/7: {base_url}/dashboard/index.html" if base_url else "")
    )
    try:
        _http_request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            method="POST",
            json_body={"chat_id": chat_id, "text": msg, "parse_mode": "HTML"},
        )
        _log_publish(wk, "TELEGRAM_OWNER", kind, "OK", "Sent report to owner")
        return {"provider": "telegram_owner", "status": "OK"}
    except Exception as exc:
        return {"provider": "telegram_owner", "status": "ERROR", "error": str(exc)}


def run_autopilot_cycle(
    prefer_live_market: bool = True,
    send_report: bool = True,
) -> dict[str, Any]:
    """
    Full 24/7 hands-free cycle:
      1. Sync real traffic (GoatCounter) + real sales (Gumroad, LemonSqueezy, SePay)
      2. Execute 50-agent daily production cycle (real prices + new zero-cap artifacts)
      3. Rebuild complete live static website (`public_site/`) with Micro-Tools, .ZIP kits, SEO Blog, Mobile Dashboard
      4. Ping IndexNow + Auto-publish to Dev.to & Telegram Channel
      5. Push concise 24/7 status report to Owner's Telegram
    """
    init_db()
    from .execution import run_daily_cycle
    from .site_builder import build_public_site

    syncs = {
        "goatcounter": sync_goatcounter_traffic(),
        "gumroad": sync_gumroad_sales(),
        "lemonsqueezy": sync_lemonsqueezy_sales(),
        "sepay": sync_sepay_transactions(),
    }
    daily = run_daily_cycle(prefer_live_market=prefer_live_market, materialize_top_assets=5, rebuild_site=False)
    site = build_public_site()

    publishes = {
        "indexnow": ping_indexnow(site.get("urls", [])),
        "devto": publish_to_devto(max_posts=1),
        "telegram_channel": publish_to_telegram_channel(max_posts=2),
    }
    report_res = send_owner_telegram_report(kind="daily") if send_report else {"status": "SKIPPED"}

    with db_session() as conn:
        now = utc_now_iso()
        set_state(conn, "last_sync_at", now)
        set_state(conn, "last_publish_at", now)

    return {
        "timestamp": utc_now_iso(),
        "syncs": syncs,
        "daily": daily,
        "site": {k: v for k, v in site.items() if k != "urls"},
        "publishes": publishes,
        "owner_report": report_res,
    }
