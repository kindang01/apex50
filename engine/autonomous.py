"""
APEX-50 v3.1 Native Antigravity + Google AI Pro Brain Interface (ZERO external API key, $0 cost!).
Antigravity Scheduled Automations (running on the user's Google AI Pro quota every 6h + Monday 09:00):
  1. Call `get_next_agent_briefs(limit=2)` via `python cli.py next-briefs`
  2. Use Antigravity's built-in `search_web` to research real live market demand
  3. Write real 1,800+ word Digital Products / SEO Guides or working single-file HTML Micro-Tools + Marketing JSON
  4. Call `register_ai_deliverable(...)` via `python cli.py register-ai-product` to persist into SQLite,
     pass `ai_niche` into the agent's genome for clonal inheritance, rebuild `public_site/`, and publish!
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .brands import BRANDS, infer_brand_for_agent
from .config import ARTIFACTS_DIR, DATA_DIR, load_secrets
from .db import db_session, get_state, init_db, rows_to_dicts, utc_now_iso
from .site_builder import build_public_site

QUANT = {"QUANT_MOMENTUM", "QUANT_MEAN_REV"}

FORMAT_BY_ARCHETYPE = {
    "DIGITAL_PRODUCT": "Downloadable Digital Product (.md -> packaged into .ZIP bundle: Playbook + Prompts + Checklist)",
    "CONTENT_AFFILIATE": "Long-Form SEO Guide & Comparison Article (.md -> blog page with affiliate & PayPal/USDT CTAs)",
    "MICRO_SAAS_FREELANCE": "Standalone Single-File Interactive Browser Micro-Tool (.html with inline CSS/JS, zero external deps)",
}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "product"


def get_next_agent_briefs(limit: int = 2) -> dict[str, Any]:
    """Select the next active Real-Money Business Agents for Antigravity Pro to research & build for."""
    init_db()
    for sub in ("ai_products", "ai_tools", "marketing"):
        (ARTIFACTS_DIR / sub).mkdir(parents=True, exist_ok=True)

    with db_session() as conn:
        week = int(get_state(conn, "current_week", "1"))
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

    briefs = []
    for a in rows:
        g = a.get("genome") or {}
        arch = a["archetype"]
        briefs.append({
            "agent_id": a["id"],
            "codename": a["codename"],
            "archetype": arch,
            "brand_slug": infer_brand_for_agent(a, g),
            "generation": a["generation"],
            "required_format": FORMAT_BY_ARCHETYPE.get(arch, FORMAT_BY_ARCHETYPE["DIGITAL_PRODUCT"]),
            "target_dir": str(ARTIFACTS_DIR / ("ai_tools" if arch == "MICRO_SAAS_FREELANCE" else "ai_products")),
            "marketing_dir": str(ARTIFACTS_DIR / "marketing"),
            "prior_ai_niche": g.get("ai_niche") or None,
            "genome_traits": {
                "exploration_bias": g.get("exploration_bias"),
                "hook_style": g.get("hook_style"),
                "price_point_usd": g.get("price_point_usd"),
                "risk_tolerance": g.get("risk_tolerance"),
            },
        })
    return {"week_number": week, "engine": "ANTIGRAVITY_GOOGLE_AI_PRO_ZERO_API_COST", "briefs": briefs}


def register_ai_deliverable(
    agent_id: str,
    title: str,
    niche: str,
    file_path: str,
    price_usd: float = 19.0,
    marketing_file: str = "",
    keywords: list[str] | None = None,
    brand_slug: str = "",
    rebuild_site: bool = True,
) -> dict[str, Any]:
    """Register an Antigravity-researched & built product/tool into SQLite and update the agent's inherited genome."""
    init_db()
    src = Path(file_path).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Không tìm thấy tệp sản phẩm: {src}")

    secrets = load_secrets()
    base_url = secrets.get("SITE_BASE_URL", "").rstrip("/")
    now = utc_now_iso()

    with db_session() as conn:
        week = int(get_state(conn, "current_week", "1"))
        row = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
        if not row:
            raise ValueError(f"Không tìm thấy agent {agent_id}")
        agent = dict(row)
        arch = agent["archetype"]
        genome = json.loads(agent["genome_json"])

        uid = hashlib.sha1(f"{agent_id}{title}{src.name}".encode()).hexdigest()[:6]
        dlv_id = f"AI-W{week:02d}-{agent_id}-{uid}"
        resolved_brand = brand_slug if brand_slug in BRANDS else infer_brand_for_agent(agent, genome)
        slug = _slug(title)
        public_rel = f"{resolved_brand}/{slug}.html"
        public_url = f"{base_url}/{public_rel}" if base_url else public_rel
        genome["brand_slug"] = resolved_brand

        # Normalize marketing file under artifacts/marketing/<dlv_id>.json if provided
        if marketing_file:
            mp = Path(marketing_file).resolve()
            if mp.is_file():
                target_mp = ARTIFACTS_DIR / "marketing" / f"{dlv_id}.json"
                target_mp.parent.mkdir(parents=True, exist_ok=True)
                if mp != target_mp.resolve():
                    target_mp.write_text(mp.read_text(encoding="utf-8"), encoding="utf-8")

        size_bytes = src.stat().st_size
        quality = round(min(99.0, 74.0 + min(size_bytes, 14000) / 560.0), 1)

        genome["ai_niche"] = niche[:160]
        genome["ai_last_product"] = title[:100]
        if keywords:
            genome["ai_keywords"] = keywords[:6]

        try:
            rel_file_path = src.relative_to(ARTIFACTS_DIR.parent).as_posix()
        except ValueError:
            rel_file_path = str(src)

        conn.execute(
            """
            INSERT OR REPLACE INTO deliverables (
                id, week_number, agent_id, archetype, title, channel, file_path, public_url,
                download_path, slug, price_usd, quality_score, estimated_paper_usd,
                verified_real_usd, traffic_count, orders_count, status, created_at
            ) VALUES (?, ?, ?, ?, ?, 'Antigravity Pro AI Research + PayPal/USDT', ?, ?, '', ?, ?, ?, 0.0, 0.0, 0, 0, 'READY_TO_PUBLISH', ?)
            """,
            (dlv_id, week, agent_id, arch, title[:100], rel_file_path, public_url, slug, round(float(price_usd), 2), quality, now),
        )
        conn.execute(
            "UPDATE agents SET genome_json = ?, updated_at = ? WHERE id = ?",
            (json.dumps(genome, ensure_ascii=False), now, agent_id),
        )
        conn.execute(
            "INSERT INTO publish_logs (week_number, provider, target_ref, status, detail, created_at) VALUES (?, 'ANTIGRAVITY_PRO', ?, 'OK', ?, ?)",
            (week, dlv_id, f"{niche[:110]} | ${float(price_usd):.0f}", now),
        )

    site_res = build_public_site() if rebuild_site else None
    return {
        "deliverable_id": dlv_id,
        "agent_id": agent_id,
        "archetype": arch,
        "niche": niche,
        "title": title,
        "public_url": public_url,
        "quality_score": quality,
        "site": {k: v for k, v in site_res.items() if k != "urls"} if site_res else None,
    }


def run_ai_business_cycle(max_agents: int | None = None) -> dict[str, Any]:
    """
    Phase-0 Zero-API-Key Mode:
    AI market research, product creation, and marketing run natively via Antigravity Scheduled Automations
    on the owner's Google AI Pro quota (NO paid GEMINI_API_KEY required!).
    Optional Phase 2+ external API burst activates ONLY if the user explicitly configures GEMINI_API_KEY later.
    """
    secrets = load_secrets()
    if not secrets.get("GEMINI_API_KEY", "").strip():
        return {
            "status": "DELEGATED_TO_ANTIGRAVITY_PRO",
            "cost_usd": 0.0,
            "detail": "Giai đoạn 0 chạy 100% bằng Antigravity Automations trên gói Google AI Pro (0 USD API ngoài).",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    from .ai_brain import GeminiBrain

    brain = GeminiBrain(secrets)
    briefs_data = get_next_agent_briefs(limit=max_agents or 2)
    created = []
    for b in briefs_data["briefs"]:
        try:
            agent_stub = {"id": b["agent_id"], "codename": b["codename"], "generation": b["generation"]}
            research = brain.research_market(agent_stub, b["genome_traits"], b["required_format"])
            title = research["product_title"]
            if b["archetype"] == "MICRO_SAAS_FREELANCE":
                body = brain.create_micro_tool_html(research)
                out_path = Path(b["target_dir"]) / f"{b['agent_id'].lower()}-{_slug(title)}.html"
            else:
                body = brain.create_product_markdown(research, b["required_format"])
                out_path = Path(b["target_dir"]) / f"{b['agent_id'].lower()}-{_slug(title)}.md"
            out_path.write_text(body, encoding="utf-8")
            mkt = brain.create_marketing(research, f"{secrets.get('SITE_BASE_URL','').rstrip('/')}/index.html")
            mp = Path(b["marketing_dir"]) / f"{b['agent_id'].lower()}-{_slug(title)}.json"
            mp.write_text(json.dumps({"research": research, "marketing": mkt}, indent=2, ensure_ascii=False), encoding="utf-8")
            reg = register_ai_deliverable(
                agent_id=b["agent_id"], title=title, niche=research.get("niche", ""),
                file_path=str(out_path), price_usd=float(research.get("price_usd", 19)),
                marketing_file=str(mp), keywords=research.get("search_keywords", []), rebuild_site=False,
            )
            created.append(reg)
        except Exception as exc:
            created.append({"agent_id": b["agent_id"], "error": str(exc)[:180]})
    return {"status": "OK", "products_created": len([c for c in created if "error" not in c]), "results": created}
