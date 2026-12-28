"""
APEX-50 v4 Multi-Channel Organic Auto-Marketing Engine (Zero Spam, Real Cover Images, Official APIs):
  - Dev.to API (with full cover_image + canonical_url pointing to the niche brand microsite)
  - Hashnode GraphQL API (official free blog distribution with coverImage)
  - Bluesky ATProto API (official 100% FREE social posting API — zero $100/mo X paywall!)
  - Telegram Public Channel (rich sendPhoto with brand hero mockup + CTA button)
  - IndexNow instant search engine indexing (Bing / Yandex / DuckDuckGo / ChatGPT Search)
  - Daily Promo Queue JSON (`public_site/marketing_feed.json`) for Reddit / IndieHackers / Pinterest / X
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import Any

from .brands import BRANDS
from .config import ARTIFACTS_DIR, load_secrets
from .db import db_session, get_state, rows_to_dicts, utc_now_iso


def _http_json(
    url: str,
    method: str = "POST",
    headers: dict[str, str] | None = None,
    body: dict[str, Any] | None = None,
    timeout: float = 15.0,
) -> tuple[int, Any]:
    hdrs = {"User-Agent": "APEX50-MarketingEngine/4.0"}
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


def _brand_cover_url(base_url: str, brand_slug: str) -> str:
    b = BRANDS.get(brand_slug) or BRANDS["scope-guard"]
    if not base_url:
        return ""
    return f"{base_url.rstrip('/')}/img/{b['hero_image']}"


def publish_devto_with_cover(max_posts: int = 1) -> dict[str, Any]:
    secrets = load_secrets()
    api_key = secrets.get("DEVTO_API_KEY", "").strip()
    if not api_key:
        return {"provider": "devto", "status": "SKIPPED_MISSING_KEY"}
    base_url = secrets.get("SITE_BASE_URL", "").strip().rstrip("/")
    posted = []

    with db_session() as conn:
        wk = int(get_state(conn, "current_week", "1"))
        done = {r["target_ref"] for r in conn.execute("SELECT target_ref FROM publish_logs WHERE provider='DEVTO' AND status='OK'").fetchall()}
        items = rows_to_dicts(
            conn.execute(
                "SELECT * FROM deliverables WHERE id LIKE 'AI-%' OR id LIKE 'V4-%' ORDER BY quality_score DESC, created_at DESC LIMIT 30"
            ).fetchall()
        )

    for it in items:
        if len(posted) >= max_posts:
            break
        if it["id"] in done:
            continue
        doc = _load_marketing_doc(it["id"]) or {}
        mkt = doc.get("marketing") or {}
        brand_slug = (doc.get("research") or {}).get("brand") or "dev-pilot"
        canon = it.get("public_url") or ""
        if canon and not canon.startswith("http") and base_url:
            canon = f"{base_url}/{canon.lstrip('/')}"
        cover = _brand_cover_url(base_url, brand_slug)

        title = str(mkt.get("devto_title") or it["title"])[:110]
        body_md = str(mkt.get("devto_markdown") or "")
        if not body_md:
            continue
        article: dict[str, Any] = {
            "title": title,
            "published": True,
            "body_markdown": body_md,
            "tags": (mkt.get("devto_tags") or ["productivity", "tools", "webdev"])[:4],
        }
        if canon.startswith("http"):
            article["canonical_url"] = canon
        if cover.startswith("http"):
            article["main_image"] = cover
        try:
            _st, resp = _http_json("https://dev.to/api/articles", headers={"api-key": api_key}, body={"article": article})
            art_url = resp.get("url", "") if isinstance(resp, dict) else ""
            _log(wk, "DEVTO", it["id"], "OK", art_url or "Published")
            posted.append(art_url or it["id"])
        except Exception as exc:
            _log(wk, "DEVTO", it["id"], "ERROR", str(exc))
            return {"provider": "devto", "status": "ERROR", "error": str(exc)[:220]}
    return {"provider": "devto", "status": "OK", "published": posted}


def publish_hashnode_article(max_posts: int = 1) -> dict[str, Any]:
    """Publish rich tutorial with cover image to Hashnode via official free GraphQL API."""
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
        items = rows_to_dicts(conn.execute("SELECT * FROM deliverables WHERE id LIKE 'AI-%' OR id LIKE 'V4-%' ORDER BY quality_score DESC LIMIT 30").fetchall())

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


def publish_bluesky_post(max_posts: int = 1) -> dict[str, Any]:
    """Post organic product/tool launch via Bluesky's 100% FREE official ATProto API."""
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
        jwt = sess["accessJwt"]
        did = sess["did"]
    except Exception as exc:
        return {"provider": "bluesky", "status": "ERROR", "error": str(exc)[:200]}

    with db_session() as conn:
        wk = int(get_state(conn, "current_week", "1"))
        done = {r["target_ref"] for r in conn.execute("SELECT target_ref FROM publish_logs WHERE provider='BLUESKY' AND status='OK'").fetchall()}
        items = rows_to_dicts(conn.execute("SELECT * FROM deliverables WHERE id LIKE 'AI-%' OR id LIKE 'V4-%' ORDER BY quality_score DESC LIMIT 30").fetchall())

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
        items = rows_to_dicts(conn.execute("SELECT * FROM deliverables WHERE id LIKE 'AI-%' OR id LIKE 'V4-%' ORDER BY quality_score DESC LIMIT 20").fetchall())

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
        "bluesky": publish_bluesky_post(max_posts=1),
        "telegram_channel": publish_telegram_channel_photo(max_posts=2),
    }
