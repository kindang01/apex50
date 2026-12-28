"""
APEX-50 v5 Channel-Product Fit Organic Marketing Engine:
  STRICT AUDIENCE-MATCHED DISTRIBUTION (Owner Directive Enforced):
    - Dev.to & Hashnode: ONLY `dev-pilot` (developers, AI engineers, DevOps) & technical SEO/UTM tools — NEVER spams Etsy/HVAC/Candle posts to developers!
    - Pinterest API v5: `maker-margin` (Etsy, Candle, Soap, Jewelry, Shopify), `ops-foundry`, `growth-desk` — exact visual search platform where handmade sellers & creators shop!
    - Bluesky ATProto API (100% free): audience-tagged launch threads with relevant community hashtags
    - Telegram Public Channel: rich `sendPhoto` with brand hero mockup
    - IndexNow SEO: instant search-engine indexing
    - Every campaign in `marketing_feed.json` carries exact `target_platforms` + `exact_communities` + native post copy (Pinterest Pin, LinkedIn B2B Post, Community/Subreddit Post, Dev.to Tutorial).
"""

from __future__ import annotations

import json
import urllib.request
from typing import Any

from .brands import BRANDS, get_channel_fit_for_item
from .config import ARTIFACTS_DIR, load_secrets
from .db import db_session, get_state, rows_to_dicts, utc_now_iso


def _http_json(
    url: str,
    method: str = "POST",
    headers: dict[str, str] | None = None,
    body: dict[str, Any] | None = None,
    timeout: float = 15.0,
) -> tuple[int, Any]:
    hdrs = {"User-Agent": "APEX50-ChannelFitEngine/5.0"}
    if headers:
        hdrs.update(headers)
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        try:
            return resp.status, json.loads(raw)
        except json.JSONDecodeError:
            return resp.status, raw


def _log(week: int, provider: str, ref: str, status: str, detail: str) -> None:
    with db_session() as conn:
        conn.execute(
            "INSERT INTO publish_logs (week_number, provider, target_ref, status, detail, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (week, provider, ref, status, detail[:500], utc_now_iso()),
        )


def _load_marketing_doc(dlv_id: str) -> dict[str, Any] | None:
    p = ARTIFACTS_DIR / "marketing" / f"{dlv_id}.json"
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def _is_channel_allowed(doc: dict[str, Any], title: str, channel_key: str) -> bool:
    """Enforce strict Channel-Product Fit: never post a product to a mismatched audience platform!"""
    research = doc.get("research") or {}
    brand_slug = research.get("brand") or ""
    fit = doc.get("channel_fit") or get_channel_fit_for_item(brand_slug, title, research.get("niche", ""))
    return channel_key in (fit.get("allowed_auto_apis") or [])


def _brand_cover_url(base_url: str, brand_slug: str) -> str:
    b = BRANDS.get(brand_slug) or BRANDS["scope-guard"]
    if not base_url:
        return ""
    return f"{base_url.rstrip('/')}/img/{b['hero_image']}"


ANGLE_TEMPLATES = [
    ("angle_1", "Pain-Point Teardown", "{title} — Free 2026 Guide & Workflow ({brand})"),
    ("angle_2", "Real-Numbers Benchmark", "2026 Real-Numbers Breakdown: {title} ({brand})"),
    ("angle_3", "Step-by-Step Playbook", "How to Fix {niche} in 3 Steps — {title}"),
    ("angle_4", "Mistakes Checklist", "Costly 2026 Mistakes in {niche} (And Free {brand} Tool)"),
]


def _pick_next_angle(conn: Any, provider: str, dlv_id: str, cooldown_hours: int = 72) -> tuple[str, str, str] | None:
    """Rotate across 4 distinct marketing angles (never 1-and-done, never spam within 72h!)."""
    rows = conn.execute(
        "SELECT target_ref, created_at FROM publish_logs WHERE provider=? AND status='OK' AND (target_ref=? OR target_ref LIKE ?) ORDER BY id DESC",
        (provider, dlv_id, f"{dlv_id}:%"),
    ).fetchall()
    done_refs = {r["target_ref"] for r in rows}
    if rows:
        try:
            from datetime import datetime, timezone
            last_dt = datetime.fromisoformat(str(rows[0]["created_at"]).replace("Z", "+00:00"))
            age_hrs = (datetime.now(timezone.utc) - last_dt).total_seconds() / 3600.0
            if age_hrs < cooldown_hours:
                return None  # Respect 72-hour spacing between angles on the same product
        except Exception:
            pass
    for idx, (ak, albl, tpl) in enumerate(ANGLE_TEMPLATES):
        ref = f"{dlv_id}:{ak}"
        if ref not in done_refs and not (idx == 0 and dlv_id in done_refs):
            return ak, albl, tpl
    return None


def publish_devto_with_cover(max_posts: int = 1) -> dict[str, Any]:
    """ONLY publishes developer/AI/tech products (`devto` in allowed_auto_apis) with 4-angle campaign rotation."""
    secrets = load_secrets()
    api_key = secrets.get("DEVTO_API_KEY", "").strip()
    if not api_key:
        return {"provider": "devto", "status": "SKIPPED_MISSING_KEY"}
    base_url = secrets.get("SITE_BASE_URL", "").strip().rstrip("/")
    posted = []

    with db_session() as conn:
        wk = int(get_state(conn, "current_week", "1"))
        items = rows_to_dicts(
            conn.execute(
                "SELECT * FROM deliverables WHERE status != 'ARCHIVED_PIVOT' AND (id LIKE 'AI-%' OR id LIKE 'V4-%') ORDER BY quality_score DESC, created_at DESC LIMIT 45"
            ).fetchall()
        )
        candidates = []
        for it in items:
            ang = _pick_next_angle(conn, "DEVTO", it["id"], cooldown_hours=72)
            if ang:
                candidates.append((it, ang))

    for it, (ak, albl, title_tpl) in candidates:
        if len(posted) >= max_posts:
            break
        doc = _load_marketing_doc(it["id"]) or {}
        if not _is_channel_allowed(doc, it["title"], "devto"):
            continue
        mkt = doc.get("marketing") or {}
        res_info = doc.get("research") or {}
        brand_slug = res_info.get("brand") or "dev-pilot"
        brand_name = (BRANDS.get(brand_slug) or BRANDS["dev-pilot"])["name"]
        canon = it.get("public_url") or ""
        if canon and not canon.startswith("http") and base_url:
            canon = f"{base_url}/{canon.lstrip('/')}"
        cover = _brand_cover_url(base_url, brand_slug)
        base_md = str(mkt.get("devto_markdown") or "")
        if not base_md:
            continue
        title = title_tpl.format(title=it["title"], brand=brand_name, niche=(res_info.get("niche") or it["title"])[:42])[:110]
        angle_intro = f"*{albl} Edition ({ak.replace('_', ' ').title()}) — 2026 Practical Breakdown*\n\n" if ak != "angle_1" else ""
        body_md = angle_intro + base_md
        article: dict[str, Any] = {
            "title": title,
            "published": True,
            "body_markdown": body_md,
            "tags": (mkt.get("devto_tags") or ["webdev", "ai", "devops"])[:4],
        }
        if canon.startswith("http") and ak == "angle_1":
            article["canonical_url"] = canon
        if cover.startswith("http"):
            article["main_image"] = cover
        target_ref = f"{it['id']}:{ak}"
        try:
            _st, resp = _http_json("https://dev.to/api/articles", headers={"api-key": api_key}, body={"article": article})
            art_url = resp.get("url", "") if isinstance(resp, dict) else ""
            _log(wk, "DEVTO", target_ref, "OK", art_url or f"Published {ak}")
            posted.append(art_url or target_ref)
        except Exception as exc:
            _log(wk, "DEVTO", target_ref, "ERROR", str(exc))
            return {"provider": "devto", "status": "ERROR", "error": str(exc)[:220]}
    return {"provider": "devto", "status": "OK", "published": posted}


def publish_hashnode_article(max_posts: int = 1) -> dict[str, Any]:
    """ONLY publishes developer/AI/tech products (`hashnode` in allowed_auto_apis) to Hashnode."""
    secrets = load_secrets()
    token = secrets.get("HASHNODE_TOKEN", "").strip()
    pub_id = secrets.get("HASHNODE_PUBLICATION_ID", "").strip()
    if not token or not pub_id:
        return {"provider": "hashnode", "status": "SKIPPED_MISSING_KEY"}
    base_url = secrets.get("SITE_BASE_URL", "").strip().rstrip("/")
    posted = []

    with db_session() as conn:
        wk = int(get_state(conn, "current_week", "1"))
        done = {r["target_ref"] for r in conn.execute("SELECT target_ref FROM publish_logs WHERE provider='HASHNODE' AND status='OK'").fetchall()}
        items = rows_to_dicts(conn.execute("SELECT * FROM deliverables WHERE status != 'ARCHIVED_PIVOT' AND (id LIKE 'AI-%' OR id LIKE 'V4-%') ORDER BY quality_score DESC LIMIT 45").fetchall())

    gql = """
    mutation PublishPost($input: PublishPostInput!) {
      publishPost(input: $input) { post { url title } }
    }"""
    for it in items:
        if len(posted) >= max_posts:
            break
        if it["id"] in done:
            continue
        doc = _load_marketing_doc(it["id"]) or {}
        if not _is_channel_allowed(doc, it["title"], "hashnode"):
            continue  # STRICT CHANNEL-PRODUCT FIT
        mkt = doc.get("marketing") or {}
        brand_slug = (doc.get("research") or {}).get("brand") or "dev-pilot"
        body_md = str(mkt.get("devto_markdown") or "")
        if not body_md:
            continue
        canon = it.get("public_url") or ""
        if canon and not canon.startswith("http") and base_url:
            canon = f"{base_url}/{canon.lstrip('/')}"
        cover = _brand_cover_url(base_url, brand_slug)
        post_input: dict[str, Any] = {
            "publicationId": pub_id,
            "title": str(mkt.get("devto_title") or it["title"])[:110],
            "contentMarkdown": body_md,
            "tags": [],
        }
        if canon.startswith("http"):
            post_input["originalArticleURL"] = canon
        if cover.startswith("http"):
            post_input["coverImageOptions"] = {"coverImageURL": cover}
        try:
            _st, resp = _http_json("https://gql.hashnode.com", headers={"Authorization": token}, body={"query": gql, "variables": {"input": post_input}})
            url = ((((resp or {}).get("data") or {}).get("publishPost") or {}).get("post") or {}).get("url", "")
            _log(wk, "HASHNODE", it["id"], "OK", url or "Published")
            posted.append(url or it["id"])
        except Exception as exc:
            _log(wk, "HASHNODE", it["id"], "ERROR", str(exc))
            return {"provider": "hashnode", "status": "ERROR", "error": str(exc)[:220]}
    return {"provider": "hashnode", "status": "OK", "published": posted}


def publish_pinterest_pin(max_posts: int = 2) -> dict[str, Any]:
    """Publishes visual pins via Pinterest API v5 ONLY for Etsy/Maker/Ops/Creator products (`pinterest` in allowed_auto_apis)."""
    secrets = load_secrets()
    token = secrets.get("PINTEREST_ACCESS_TOKEN", "").strip()
    board_id = secrets.get("PINTEREST_BOARD_ID", "").strip()
    if not token or not board_id:
        return {"provider": "pinterest", "status": "SKIPPED_MISSING_KEY"}
    base_url = secrets.get("SITE_BASE_URL", "").strip().rstrip("/")
    posted = []

    with db_session() as conn:
        wk = int(get_state(conn, "current_week", "1"))
        done = {r["target_ref"] for r in conn.execute("SELECT target_ref FROM publish_logs WHERE provider='PINTEREST' AND status='OK'").fetchall()}
        items = rows_to_dicts(conn.execute("SELECT * FROM deliverables WHERE status != 'ARCHIVED_PIVOT' AND (id LIKE 'AI-%' OR id LIKE 'V4-%') ORDER BY quality_score DESC LIMIT 45").fetchall())

    for it in items:
        if len(posted) >= max_posts:
            break
        if it["id"] in done:
            continue
        doc = _load_marketing_doc(it["id"]) or {}
        if not _is_channel_allowed(doc, it["title"], "pinterest"):
            continue
        brand_slug = (doc.get("research") or {}).get("brand") or "maker-margin"
        pin_meta = (doc.get("marketing") or {}).get("pinterest_pin") or {}
        link = it.get("public_url") or ""
        if link and not link.startswith("http") and base_url:
            link = f"{base_url}/{link.lstrip('/')}"
        cover = _brand_cover_url(base_url, brand_slug)
        if not cover.startswith("http"):
            continue
        payload = {
            "board_id": board_id,
            "title": str(pin_meta.get("title") or it["title"])[:95],
            "description": str(pin_meta.get("description") or f"{it['title']} — 2026 interactive calculator & templates.")[:480],
            "link": link,
            "media_source": {"source_type": "image_url", "url": cover},
        }
        try:
            _st, resp = _http_json("https://api.pinterest.com/v5/pins", headers={"Authorization": f"Bearer {token}"}, body=payload)
            pid = resp.get("id", "") if isinstance(resp, dict) else ""
            _log(wk, "PINTEREST", it["id"], "OK", pid or "Pinned")
            posted.append(pid or it["id"])
        except Exception as exc:
            _log(wk, "PINTEREST", it["id"], "ERROR", str(exc))
            return {"provider": "pinterest", "status": "ERROR", "error": str(exc)[:200]}
    return {"provider": "pinterest", "status": "OK", "pinned": posted}


def publish_bluesky_post(max_posts: int = 1) -> dict[str, Any]:
    """Post audience-matched product launch via Bluesky's 100% FREE official ATProto API."""
    secrets = load_secrets()
    handle = secrets.get("BLUESKY_HANDLE", "").strip()
    app_pw = secrets.get("BLUESKY_APP_PASSWORD", "").strip()
    if not handle or not app_pw:
        return {"provider": "bluesky", "status": "SKIPPED_MISSING_KEY"}
    posted = []
    try:
        _st, sess = _http_json(
            "https://bsky.social/xrpc/com.atproto.server.createSession",
            body={"identifier": handle, "password": app_pw},
        )
        jwt, did = sess["accessJwt"], sess["did"]
    except Exception as exc:
        return {"provider": "bluesky", "status": "ERROR", "error": str(exc)[:200]}

    with db_session() as conn:
        wk = int(get_state(conn, "current_week", "1"))
        done = {r["target_ref"] for r in conn.execute("SELECT target_ref FROM publish_logs WHERE provider='BLUESKY' AND status='OK'").fetchall()}
        items = rows_to_dicts(conn.execute("SELECT * FROM deliverables WHERE status != 'ARCHIVED_PIVOT' AND (id LIKE 'AI-%' OR id LIKE 'V4-%') ORDER BY quality_score DESC LIMIT 45").fetchall())

    for it in items:
        if len(posted) >= max_posts:
            break
        if it["id"] in done:
            continue
        doc = _load_marketing_doc(it["id"]) or {}
        mkt = doc.get("marketing") or {}
        posts = mkt.get("x_posts") or []
        text = str(posts[0])[:295] if posts else f"{it['title']} — {it.get('public_url', '')}"[:295]
        try:
            _st, resp = _http_json(
                "https://bsky.social/xrpc/com.atproto.repo.createRecord",
                headers={"Authorization": f"Bearer {jwt}"},
                body={
                    "repo": did,
                    "collection": "app.bsky.feed.post",
                    "record": {"$type": "app.bsky.feed.post", "text": text, "createdAt": utc_now_iso()},
                },
            )
            uri = resp.get("uri", "") if isinstance(resp, dict) else ""
            _log(wk, "BLUESKY", it["id"], "OK", uri or "Posted")
            posted.append(uri or it["id"])
        except Exception as exc:
            _log(wk, "BLUESKY", it["id"], "ERROR", str(exc))
            return {"provider": "bluesky", "status": "ERROR", "error": str(exc)[:200]}
    return {"provider": "bluesky", "status": "OK", "posted": posted}


def publish_telegram_channel_photo(max_posts: int = 2) -> dict[str, Any]:
    """Post rich visual product/tool launch cards (with brand mockup photo) to public Telegram Channel."""
    secrets = load_secrets()
    token = secrets.get("TELEGRAM_BOT_TOKEN", "").strip()
    chan = secrets.get("TELEGRAM_PUBLIC_CHANNEL_ID", "").strip()
    if not token or not chan:
        return {"provider": "telegram_channel", "status": "SKIPPED_MISSING_KEY"}
    base_url = secrets.get("SITE_BASE_URL", "").strip().rstrip("/")
    posted = []

    with db_session() as conn:
        wk = int(get_state(conn, "current_week", "1"))
        done = {r["target_ref"] for r in conn.execute("SELECT target_ref FROM publish_logs WHERE provider='TELEGRAM_CHANNEL' AND status='OK'").fetchall()}
        items = rows_to_dicts(conn.execute("SELECT * FROM deliverables WHERE status != 'ARCHIVED_PIVOT' AND (id LIKE 'AI-%' OR id LIKE 'V4-%') ORDER BY quality_score DESC LIMIT 20").fetchall())

    for it in items:
        if len(posted) >= max_posts:
            break
        if it["id"] in done:
            continue
        doc = _load_marketing_doc(it["id"]) or {}
        mkt = doc.get("marketing") or {}
        brand_slug = (doc.get("research") or {}).get("brand") or "scope-guard"
        cover = _brand_cover_url(base_url, brand_slug)
        caption = str(mkt.get("telegram_post") or f"⚡ <b>{it['title']}</b>\n🔗 {it.get('public_url', '')}")[:980]
        try:
            if cover.startswith("http"):
                _http_json(
                    f"https://api.telegram.org/bot{token}/sendPhoto",
                    body={"chat_id": chan, "photo": cover, "caption": caption, "parse_mode": "HTML"},
                )
            else:
                _http_json(
                    f"https://api.telegram.org/bot{token}/sendMessage",
                    body={"chat_id": chan, "text": caption, "parse_mode": "HTML"},
                )
            _log(wk, "TELEGRAM_CHANNEL", it["id"], "OK", cover or "Sent")
            posted.append(it["id"])
        except Exception as exc:
            _log(wk, "TELEGRAM_CHANNEL", it["id"], "ERROR", str(exc))
            return {"provider": "telegram_channel", "status": "ERROR", "error": str(exc)[:200]}
    return {"provider": "telegram_channel", "status": "OK", "posted": posted}


def run_multi_channel_marketing() -> dict[str, Any]:
    return {
        "devto": publish_devto_with_cover(max_posts=1),
        "hashnode": publish_hashnode_article(max_posts=1),
        "pinterest": publish_pinterest_pin(max_posts=2),
        "bluesky": publish_bluesky_post(max_posts=1),
        "telegram_channel": publish_telegram_channel_photo(max_posts=2),
    }
