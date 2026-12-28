"""Autonomous AI business cycle: each selected agent researches a market, builds a product and writes its marketing."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any

from .ai_brain import GeminiBrain
from .config import ARTIFACTS_DIR, load_config, load_secrets
from .db import db_session, get_state, init_db, rows_to_dicts, utc_now_iso

QUANT = {"QUANT_MOMENTUM", "QUANT_MEAN_REV"}

FORMAT_BY_ARCHETYPE = {
    "DIGITAL_PRODUCT": ("a downloadable digital product (playbook, template pack, prompt pack or system guide)", "digital product"),
    "CONTENT_AFFILIATE": ("an in-depth SEO guide / comparison article monetized by affiliate links, tips and ads", "SEO guide article"),
    "MICRO_SAAS_FREELANCE": ("a single-file browser micro-tool (HTML+JS) solving a specific calculation, generation or planning task", "micro-tool"),
}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "product"


def _pick_agents(conn: Any, limit: int, week: int) -> list[dict[str, Any]]:
    """Fair rotation: agents with the fewest AI products this week first, then by fitness."""
    rows = rows_to_dicts(
        conn.execute(
            f"""
            SELECT a.*, (
                SELECT COUNT(*) FROM deliverables d
                WHERE d.agent_id = a.id AND d.id LIKE 'AI-%' AND d.week_number = ?
            ) AS ai_this_week
            FROM agents a
            WHERE a.status = 'ACTIVE' AND a.archetype NOT IN ({",".join("?" * len(QUANT))})
            ORDER BY ai_this_week ASC, a.weekly_fitness_usd DESC, a.id ASC
            LIMIT ?
            """,
            (week, *QUANT, limit),
        ).fetchall()
    )
    return rows


def run_ai_business_cycle(max_agents: int | None = None) -> dict[str, Any]:
    init_db()
    secrets = load_secrets()
    brain = GeminiBrain(secrets)
    if not brain.enabled:
        return {"status": "SKIPPED_MISSING_KEY", "detail": "Add GEMINI_API_KEY to enable real AI research/products/marketing"}

    cfg = load_config()
    limit = max_agents or int(secrets.get("AI_AGENTS_PER_CYCLE") or cfg.ai_agents_per_cycle)
    base_url = secrets.get("SITE_BASE_URL", "").rstrip("/")
    for sub in ("ai_products", "ai_tools", "marketing"):
        (ARTIFACTS_DIR / sub).mkdir(parents=True, exist_ok=True)

    with db_session() as conn:
        week = int(get_state(conn, "current_week", "1"))
        agents = _pick_agents(conn, limit, week)

    results: list[dict[str, Any]] = []
    for agent in agents:
        genome = agent.get("genome") or {}
        arch = agent["archetype"]
        fmt, kind = FORMAT_BY_ARCHETYPE.get(arch, FORMAT_BY_ARCHETYPE["DIGITAL_PRODUCT"])
        try:
            research = brain.research_market(agent, genome, fmt)
            title = research["product_title"]
            price = float(research["price_usd"])
            uid = hashlib.sha1(f"{agent['id']}{title}{utc_now_iso()}".encode()).hexdigest()[:6]
            dlv_id = f"AI-W{week:02d}-{agent['id']}-{uid}"
            slug = f"{agent['id'].lower()}-{_slug(title)}"

            if arch == "MICRO_SAAS_FREELANCE":
                content = brain.create_micro_tool_html(research)
                path = ARTIFACTS_DIR / "ai_tools" / f"{dlv_id}.html"
                public_rel = f"tools/{slug}.html"
            else:
                content = brain.create_product_markdown(research, kind)
                if not content.lstrip().startswith("#"):
                    content = f"# {title}\n\n{content}"
                path = ARTIFACTS_DIR / "ai_products" / f"{dlv_id}.md"
                public_rel = f"{'blog' if arch == 'CONTENT_AFFILIATE' else 'products'}/{slug}.html"
            path.write_text(content, encoding="utf-8")

            product_url = f"{base_url}/{public_rel}" if base_url else public_rel
            marketing = brain.create_marketing(research, product_url)
            (ARTIFACTS_DIR / "marketing" / f"{dlv_id}.json").write_text(
                json.dumps({"research": research, "marketing": marketing}, indent=2, ensure_ascii=False), encoding="utf-8"
            )

            # Offspring inherit the discovered niche through the genome
            genome["ai_niche"] = str(research.get("niche", ""))[:160]
            genome["ai_last_product"] = title
            genome["ai_keywords"] = research.get("search_keywords", [])[:5]
            quality = min(99.0, 70.0 + min(len(content), 14000) / 500.0)

            now = utc_now_iso()
            with db_session() as conn:
                conn.execute(
                    """
                    INSERT INTO deliverables (
                        id, week_number, agent_id, archetype, title, channel, file_path, public_url,
                        download_path, slug, price_usd, quality_score, estimated_paper_usd,
                        verified_real_usd, traffic_count, orders_count, status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, 0, 0, 0, 0, 'READY_TO_PUBLISH', ?)
                    """,
                    (dlv_id, week, agent["id"], arch, title, "AI Research + SEO + PayPal/USDT",
                     str(path), product_url, slug, price, round(quality, 1), now),
                )
                conn.execute(
                    "UPDATE agents SET genome_json = ?, updated_at = ? WHERE id = ?",
                    (json.dumps(genome, ensure_ascii=False), now, agent["id"]),
                )
                conn.execute(
                    "INSERT INTO publish_logs (week_number, provider, target_ref, status, detail, created_at) VALUES (?, 'AI_BRAIN', ?, 'OK', ?, ?)",
                    (week, dlv_id, f"{research.get('niche', '')[:120]} | ${price:.0f}", now),
                )
            results.append({"agent": agent["id"], "archetype": arch, "niche": research.get("niche"), "title": title, "price_usd": price})
        except Exception as exc:
            with db_session() as conn:
                conn.execute(
                    "INSERT INTO publish_logs (week_number, provider, target_ref, status, detail, created_at) VALUES (?, 'AI_BRAIN', ?, 'ERROR', ?, ?)",
                    (week, agent["id"], str(exc)[:480], utc_now_iso()),
                )
            results.append({"agent": agent["id"], "error": str(exc)[:200]})
            if "HTTP 400" in str(exc) or "HTTP 403" in str(exc):
                break  # bad key / permission: stop wasting calls

    ok = [r for r in results if "error" not in r]
    return {
        "status": "OK" if ok else ("ERROR" if results else "NO_AGENTS"),
        "products_created": len(ok),
        "gemini_calls": brain.calls,
        "results": results,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
