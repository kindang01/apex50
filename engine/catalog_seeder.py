"""
APEX-50 v4 Full-Fleet Catalog Seeder (ALL 40/40 Real-Money Business Agents Active):
  - Maps all 40 researched 2026 niches from `data/catalog_v4.json` 1-to-1 onto all 40 active Business Agents (AGT-001..AGT-040)
  - Materializes all 22 bespoke working HTML/JS interactive tools (`artifacts/ai_tools/`)
  - Materializes all 18 deep, zero-placeholder Markdown playbooks/guides (`artifacts/ai_products/`)
  - Materializes all 40 multi-channel organic marketing kits (`artifacts/marketing/`) with brand cover image metadata
  - Preserves AGT-001's SOP Vault & AGT-003's Scope Creep Calculator cleanly inside OpsFoundry & ScopeGuard
  - Updates `data/apex50.db` and writes `data/v4_manifest.json` for `site_builder.py` (6 independent brand microsites)
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from .brands import BRANDS, get_channel_fit_for_item
from .config import ARTIFACTS_DIR, DATA_DIR, load_secrets
from .db import db_session, get_state, init_db, rows_to_dicts, utc_now_iso
from .tools_part2 import get_tool_widget_html, wrap_standalone_tool_html

QUANT = {"QUANT_MOMENTUM", "QUANT_MEAN_REV"}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:54] or "item"


def _normalize_faq(raw_faq: list[dict[str, Any]] | None) -> list[dict[str, str]]:
    out = []
    for item in raw_faq or []:
        q = str(item.get("q") or item.get("question") or "").strip()
        a = str(item.get("a") or item.get("answer") or "").strip()
        if q and a:
            out.append({"q": q, "a": a})
    return out


def _build_rich_playbook_markdown(item: dict[str, Any]) -> str:
    brand = BRANDS.get(item["brand"]) or BRANDS["scope-guard"]
    kind_label = "Digital Toolkit & Template Pack" if item["kind"] == "product" else "2026 Operator Playbook & Action Guide"
    steps = item.get("steps") or []
    samples = item.get("sample_prompts_or_inputs") or []
    faqs = _normalize_faq(item.get("faq"))
    kws = item.get("keywords") or []

    step_blocks = []
    for idx, st in enumerate(steps, 1):
        step_blocks.append(
            f"### Step {idx} — {st.get('title', f'Phase {idx}')}\n"
            f"{st.get('description', '')}\n\n"
            f"- **Execution Rule**: Complete Step {idx} before moving downstream so bottlenecks stay isolated and measurable.\n"
            f"- **Verification Artifact**: Document your baseline numbers or client-ready asset in a single shared folder before launch.\n"
        )

    prompt_blocks = []
    for idx, sp in enumerate(samples, 1):
        prompt_blocks.append(
            f"### Module {idx:02d}\n"
            f"> {sp}\n\n"
            f"- **When to deploy**: Use during active client, catalog, or publishing execution to eliminate blank-page rework.\n"
            f"- **Customization tip**: Swap bracketed variables (`[CLIENT]`, `[SKU]`, `[RATE]`) with your exact 2026 operating numbers before exporting.\n"
        )

    checklist_lines = [
        f"- [ ] Audit current baseline against the core bottleneck: *{item['pain_point']}*",
        f"- [ ] Configure templates for your exact profile: *{item['target_buyer']}*",
    ]
    for st in steps:
        checklist_lines.append(f"- [ ] Complete **{st.get('title', 'Workflow Step')}** and verify output before shipping.")
    checklist_lines.extend([
        "- [ ] Save your customized master templates into Notion, Google Docs, or Drive for 1-click reuse.",
        "- [ ] Review results after 14 days and lock winning language/numbers into your standard operating cadence.",
    ])

    faq_blocks = "\n".join(f"### {f['q']}\n{f['a']}\n" for f in faqs)
    kw_line = ", ".join(kws[:4]) if kws else item["niche"]

    return f"""# {item['title']}

> **{brand['name']}** • {kind_label} • **2026 Updated Edition**
> **Built for**: {item['target_buyer']}

## 1. The Costly Bottleneck This Solves
{item['pain_point']}

This {brand['name']} edition focuses specifically on **{item['niche']}** — replacing guesswork and outdated spreadsheets with ready-to-deploy templates, exact commercial decision rules, and verifiable checklists designed for 2026 market realities.

## 2. Three-Step Implementation Roadmap
{"".join(step_blocks)}

## 3. Ready-to-Use Templates, Prompts & Core Modules
Copy, adapt, and deploy these exact modules directly inside your workflow (all modules are also bundled in structured `.csv` and `.md` formats inside the downloadable `.ZIP` kit):

{"".join(prompt_blocks)}

## 4. Worked Deployment Checklist (15-Minute Setup)
{chr(10).join(checklist_lines)}

## 5. Key Benchmark Focus Areas
- **Primary Niche**: {item['niche']}
- **Core Workflows Covered**: {kw_line}
- **Commercial License**: Includes full commercial usage rights for your own business, store, studio, or direct client delivery.

## 6. Frequently Asked Questions
{faq_blocks}
"""


def _build_marketing_pack(item: dict[str, Any], brand: dict[str, Any], public_url: str, agent_id: str) -> dict[str, Any]:
    steps = item.get("steps") or []
    step_md = "\n".join(f"{i}. **{s['title']}** — {s['description']}" for i, s in enumerate(steps, 1))
    samples = item.get("sample_prompts_or_inputs") or []
    sample_preview = samples[0] if samples else item["niche"]
    tag_map = {
        "scope-guard": ["freelance", "consulting", "productivity", "pricing"],
        "ops-foundry": ["operations", "management", "agency", "productivity"],
        "maker-margin": ["ecommerce", "shopify", "etsy", "entrepreneurship"],
        "dev-pilot": ["webdev", "ai", "devops", "saas"],
        "growth-desk": ["marketing", "seo", "creators", "newsletter"],
    }
    tags = tag_map.get(item["brand"], ["productivity", "tools"])

    cta_verb = "Try the free browser calculator" if item["kind"] == "tool" else "Preview the full kit & sample templates"
    devto_md = f"""{item['pain_point']}

Built specifically for **{item['target_buyer']}**, **{item['title']}** gives you a clean 2026 workflow without bloated spreadsheets or signup walls.

## How It Works in 3 Fast Steps
{step_md}

## Real Example From Inside
> {sample_preview}

## Try It Directly (Zero Signup)
{cta_verb} on **{brand['name']}**: [{item['title']}]({public_url})
"""

    x1 = f"{item['title']} ({brand['name']}) — built for {item['target_buyer'][:75]}. Zero signup: {public_url}"[:285]
    x2 = f"Stop guessing on {item['niche'][:95]}. Free 2026 workflow + templates live at {brand['name']}: {public_url}"[:285]
    tg = (
        f"✨ <b>{item['title']}</b> ({brand['name']})\n\n"
        f"🎯 <b>For:</b> {item['target_buyer'][:140]}\n"
        f"💡 <b>Solves:</b> {item['pain_point'][:180]}\n\n"
        f"🔗 <a href=\"{public_url}\">{cta_verb} →</a>"
    )
    reddit = (
        f"Title: Built a 2026 {item['title']} for {item['target_buyer'][:65]}\n\n"
        f"Body:\n{item['pain_point']}\n\n"
        f"I put together a clean, zero-signup browser resource on {brand['name']} covering:\n{step_md}\n\n"
        f"Link: {public_url} (runs locally in your browser; feedback welcome!)"
    )
    fit = get_channel_fit_for_item(item["brand"], item["title"], item["niche"])
    comm_list = ", ".join(fit["exact_communities"][:3])
    plat_list = ", ".join(fit["target_platforms"][:3])
    linkedin_post = (
        f"{item['pain_point']}\n\n"
        f"Built a 2026 resource specifically for {item['target_buyer']}: {item['title']}.\n\n"
        f"3 steps inside:\n{step_md}\n\n"
        f"Try it free (zero signup): {public_url}"
    )
    pinterest_pin = {
        "title": f"{item['title']} — 2026 Free Guide & Calculator"[:95],
        "description": f"{item['pain_point']} Built for {item['target_buyer']}. Try free at {brand['name']}."[:460],
        "target_board": f"{brand['name']} — {fit['target_platforms'][0]}",
    }
    return {
        "research": {
            "brand": item["brand"],
            "agent_id": agent_id,
            "niche": item["niche"],
            "product_title": item["title"],
            "price_usd": item["price_usd"],
            "kind": item["kind"],
            "keywords": item.get("keywords") or [],
        },
        "channel_fit": fit,
        "marketing": {
            "target_platforms": plat_list,
            "exact_communities": comm_list,
            "devto_title": f"{item['title']} — Free 2026 Guide & Workflow ({brand['name']})",
            "devto_tags": tags,
            "devto_markdown": devto_md,
            "pinterest_pin": pinterest_pin,
            "linkedin_post": linkedin_post,
            "telegram_post": tg,
            "x_posts": [x1, x2],
            "reddit_post": f"Target Communities: {comm_list}\n\n" + reddit,
        },
    }


def _clean_legacy_agt001_header() -> None:
    """Strip robotic 'APEX-50 Agent AGT-001' copy from the buyer-facing SOP Vault markdown."""
    p = ARTIFACTS_DIR / "ai_products" / "agt-001-small-agency-sop-delegation-prompt-vault.md"
    if not p.is_file():
        return
    txt = p.read_text(encoding="utf-8", errors="replace")
    cleaned = re.sub(
        r"^> \*\*Researched & Produced by\*\*:.*$",
        "> **OpsFoundry Edition** • Delegation & Standard Operating Procedures Vault",
        txt,
        flags=re.MULTILINE,
    )
    if cleaned != txt:
        p.write_text(cleaned, encoding="utf-8")


def seed_v4_catalog() -> dict[str, Any]:
    """Populate all 40 active Business Agents with unique 2026 researched niches, working tools, kits, and marketing packs."""
    init_db()
    for sub in ("ai_tools", "ai_products", "marketing"):
        (ARTIFACTS_DIR / sub).mkdir(parents=True, exist_ok=True)

    _clean_legacy_agt001_header()

    cat_path = DATA_DIR / "catalog_v4.json"
    if not cat_path.is_file():
        raise FileNotFoundError(f"Missing {cat_path}")
    catalog: list[dict[str, Any]] = json.loads(cat_path.read_text(encoding="utf-8"))
    if len(catalog) != 40:
        raise ValueError(f"Expected 40 catalog items, got {len(catalog)}")

    secrets = load_secrets()
    base_url = (secrets.get("SITE_BASE_URL") or "https://kindang01.github.io/apex50").rstrip("/")
    now = utc_now_iso()

    with db_session() as conn:
        week = int(get_state(conn, "current_week", "1"))
        biz_agents = rows_to_dicts(
            conn.execute(
                f"""
                SELECT * FROM agents
                WHERE status='ACTIVE' AND archetype NOT IN ({",".join("?" * len(QUANT))})
                ORDER BY id ASC
                """,
                tuple(QUANT),
            ).fetchall()
        )
        if len(biz_agents) < 40:
            raise ValueError(f"Need 40 active business agents, found {len(biz_agents)}")

        # Group agents by archetype to align kind -> archetype cleanly
        ms_agents = [a for a in biz_agents if a["archetype"] == "MICRO_SAAS_FREELANCE"]
        dp_agents = [a for a in biz_agents if a["archetype"] == "DIGITAL_PRODUCT"]
        ca_agents = [a for a in biz_agents if a["archetype"] == "CONTENT_AFFILIATE"]

        tools_items = [c for c in catalog if c["kind"] == "tool"]       # 22
        prod_items = [c for c in catalog if c["kind"] == "product"]     # 14
        guide_items = [c for c in catalog if c["kind"] == "guide"]      # 4

        assignments: list[tuple[dict[str, Any], dict[str, Any]]] = []
        # 13 MICRO_SAAS_FREELANCE -> first 13 tool items
        for a, it in zip(ms_agents, tools_items[:len(ms_agents)]):
            assignments.append((a, it))
        # 14 DIGITAL_PRODUCT -> all 14 product items
        for a, it in zip(dp_agents, prod_items[:len(dp_agents)]):
            assignments.append((a, it))
        # 13 CONTENT_AFFILIATE -> 4 guide items + remaining 9 tool items
        ca_pool = guide_items + tools_items[len(ms_agents):]
        for a, it in zip(ca_agents, ca_pool[:len(ca_agents)]):
            assignments.append((a, it))

        # Remove old generic v1/v2 stub deliverables (keep AI-W01-* flagship items & Quant digests)
        conn.execute(
            """
            DELETE FROM deliverables
            WHERE id NOT LIKE 'AI-W01-%'
              AND id NOT LIKE 'V4-%'
              AND archetype NOT IN ('QUANT_MOMENTUM', 'QUANT_MEAN_REV')
            """
        )

        manifest: dict[str, dict[str, Any]] = {}
        tools_created = 0
        products_created = 0
        guides_created = 0

        # Also record metadata for the 2 flagship v3 AI deliverables (AGT-001 SOP Vault & AGT-003 Scope Creep)
        manifest["AI-W01-AGT-001-f890c4"] = {
            "brand": "ops-foundry",
            "kind": "product",
            "title": "Small Service Agency SOP & Delegation Prompt Vault",
            "niche": "6-part delegable SOP architecture and 15 role-specific AI prompt chains for small service agencies",
            "target_buyer": "Founders of 2–15 person digital agencies, fractional COOs, and home-service operations leads",
            "pain_point": "Every onboarding, QA check, and billing follow-up lives inside the founder's head, creating bottlenecks and inconsistent client delivery.",
            "price_usd": 29,
            "keywords": ["small agency SOP template", "delegation prompt vault", "service business SOP playbook"],
            "steps": [
                {"title": "Pick Your Recurring Bottleneck", "description": "Start with onboarding, QA sign-off, or weekly client reporting — any workflow repeated 2+ times per month."},
                {"title": "Generate a 6-Part Zero-Guesswork SOP", "description": "Feed a 3-minute voice transcript into Prompt 01 to output Trigger, Definition of Done, Micro-Steps, and Escalation Rules."},
                {"title": "Stress-Test & Delegate Cleanly", "description": "Run Prompt 15 as a Day-1 hire audit to remove vague acronyms before handing the SOP to your team."},
            ],
            "sample_prompts_or_inputs": [
                "Prompt 01 (Raw Notes -> Formal SOP): Convert messy bullet notes into a 6-part SOP (Trigger, Definition of Done, Prerequisites, Max 10 Numbered Steps, Failure Modes, Time Budget).",
                "Prompt 04 (12-Point Pre-Delivery QA Gate): Generate a pass/fail inspection checklist grouped into Accuracy, Formatting, Brand Alignment, and Conversion Readiness.",
                "Prompt 10 (Overdue Invoice Ladder): Draft a calm 4-stage recovery sequence for Day +1, Day +5, Day +10, and Day +15 service pause.",
                "Prompt 15 (SOP Stress-Test Auditor): Audit any SOP as a Day-1 contractor to catch every hidden assumption before delegation.",
            ],
            "faq": [
                {"q": "How long does it take to document one agency workflow with this vault?", "a": "Under 15 minutes from a quick voice note or bullet outline to a Notion/ClickUp-ready 6-part SOP."},
                {"q": "What file formats come inside the .ZIP?", "a": "Complete Markdown playbook, 15-prompt CSV library ready for Notion/Sheets, and the 12-point Delegation Readiness Checklist."},
                {"q": "Does this work for non-tech service businesses too?", "a": "Yes — the 6-part framework is built for digital agencies, home-service trade shops, consultancies, and VA teams."},
            ],
        }
        manifest["AI-W01-AGT-003-38401a"] = {
            "brand": "scope-guard",
            "kind": "tool",
            "title": "Freelance Scope Creep & Change Order Cost Calculator",
            "niche": "Line-item scope creep pricing, QA buffer modeling, and client change-order email generator",
            "target_buyer": "Independent web developers, UX/UI designers, and freelance consultants protecting fixed-price project margins",
            "pain_point": "Unpriced 'quick tweaks' and extra integrations quietly add 15+ unbilled hours and push launch dates back without formal client sign-off.",
            "price_usd": 19,
            "keywords": ["freelance scope creep calculator", "change order email generator", "fixed price addendum calculator"],
            "steps": [
                {"title": "Set Base Rate, QA Buffer & Urgency", "description": "Enter your hourly rate, original contract value, context-switch QA buffer %, and rush multiplier."},
                {"title": "Add Every Out-of-Scope Request", "description": "List each added feature, integration, or extra revision round with estimated hours and QA risk tier."},
                {"title": "Copy the Client Change Order Email", "description": "Generate an itemized, polite approval email showing exact dollar cost and business-day timeline impact."},
            ],
            "sample_prompts_or_inputs": [
                "Extra landing page section + mobile polish (4 hrs, Normal)",
                "Custom Zapier / CRM webhook integration (6 hrs, High QA)",
                "Additional revision round beyond contract limit (3 hrs, Normal)",
            ],
            "faq": [
                {"q": "Why include a 20% context-switch and QA buffer?", "a": "Mid-project additions require re-testing adjacent features and breaking flow state; without a buffer, raw hour estimates routinely underbill real time spent."},
                {"q": "Is my client project data saved to any server?", "a": "Never — your line items persist strictly in your own browser localStorage and never leave your device."},
            ],
        }

        # Update flagship AGT-001 and AGT-003 URLs to brand microsites
        conn.execute(
            "UPDATE deliverables SET public_url = ?, slug = ? WHERE id = 'AI-W01-AGT-001-f890c4'",
            (f"{base_url}/ops-foundry/small-service-agency-sop-prompt-vault.html", "small-service-agency-sop-prompt-vault"),
        )
        conn.execute(
            "UPDATE deliverables SET public_url = ?, slug = ? WHERE id = 'AI-W01-AGT-003-38401a'",
            (f"{base_url}/scope-guard/freelance-scope-creep-change-order-calculator.html", "freelance-scope-creep-change-order-calculator"),
        )

        # Now materialize ALL 40 researched niches across ALL 40 Business Agents!
        for agent, item in assignments:
            aid = agent["id"]
            brand_slug = item["brand"]
            brand = BRANDS[brand_slug]
            kind = item["kind"]
            title = item["title"]
            clean_slug = _slug(title)
            uid = hashlib.sha1(f"{aid}:{brand_slug}:{clean_slug}".encode()).hexdigest()[:6]
            dlv_id = f"V4-{aid}-{uid}"
            public_rel = f"{brand_slug}/{clean_slug}.html"
            public_url = f"{base_url}/{public_rel}"

            if kind == "tool":
                widget = get_tool_widget_html(title)
                if not widget:
                    raise KeyError(f"Missing bespoke tool widget for: {title}")
                html_doc = wrap_standalone_tool_html(title, brand_slug, widget)
                out_path = ARTIFACTS_DIR / "ai_tools" / f"{aid.lower()}-{clean_slug}.html"
                out_path.write_text(html_doc, encoding="utf-8")
                tools_created += 1
            else:
                md_doc = _build_rich_playbook_markdown(item)
                out_path = ARTIFACTS_DIR / "ai_products" / f"{aid.lower()}-{clean_slug}.md"
                out_path.write_text(md_doc, encoding="utf-8")
                if kind == "product":
                    products_created += 1
                else:
                    guides_created += 1

            # Multi-channel organic marketing JSON (with brand cover metadata)
            mkt_pack = _build_marketing_pack(item, brand, public_url, aid)
            mkt_path = ARTIFACTS_DIR / "marketing" / f"{dlv_id}.json"
            mkt_path.write_text(json.dumps(mkt_pack, indent=2, ensure_ascii=False), encoding="utf-8")

            rel_file_path = out_path.relative_to(ARTIFACTS_DIR.parent).as_posix()
            size_bytes = out_path.stat().st_size
            quality = round(min(98.5, 86.0 + min(size_bytes, 12000) / 1000.0), 1)

            # Update agent genome with inherited brand & niche traits
            genome = json.loads(agent["genome_json"])
            genome["brand_slug"] = brand_slug
            genome["ai_niche"] = item["niche"][:160]
            genome["ai_last_product"] = title[:100]
            genome["ai_keywords"] = (item.get("keywords") or [])[:5]
            genome["price_point_usd"] = float(item["price_usd"])

            conn.execute(
                """
                INSERT OR REPLACE INTO deliverables (
                    id, week_number, agent_id, archetype, title, channel, file_path, public_url,
                    download_path, slug, price_usd, quality_score, estimated_paper_usd,
                    verified_real_usd, traffic_count, orders_count, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, 0.0, 0.0, 0, 0, 'PUBLISHED', ?)
                """,
                (
                    dlv_id,
                    week,
                    aid,
                    agent["archetype"],
                    title[:110],
                    f"{brand['name']} • PayPal + Gumroad + USDT",
                    rel_file_path,
                    public_url,
                    clean_slug,
                    float(item["price_usd"]),
                    quality,
                    now,
                ),
            )
            conn.execute(
                "UPDATE agents SET genome_json = ?, updated_at = ? WHERE id = ?",
                (json.dumps(genome, ensure_ascii=False), now, aid),
            )

            manifest[dlv_id] = {
                "brand": brand_slug,
                "kind": kind,
                "title": title,
                "niche": item["niche"],
                "target_buyer": item["target_buyer"],
                "pain_point": item["pain_point"],
                "price_usd": item["price_usd"],
                "keywords": item.get("keywords") or [],
                "steps": item.get("steps") or [],
                "sample_prompts_or_inputs": item.get("sample_prompts_or_inputs") or [],
                "faq": _normalize_faq(item.get("faq")),
            }

        # Tag TradeEdge Quant agents cleanly
        for qrow in conn.execute(
            f"SELECT id, genome_json FROM agents WHERE archetype IN ({','.join('?' * len(QUANT))})",
            tuple(QUANT),
        ).fetchall():
            g = json.loads(qrow["genome_json"])
            g["brand_slug"] = "trade-edge"
            conn.execute("UPDATE agents SET genome_json = ?, updated_at = ? WHERE id = ?", (json.dumps(g, ensure_ascii=False), now, qrow["id"]))

        conn.execute(
            "INSERT INTO publish_logs (week_number, provider, target_ref, status, detail, created_at) VALUES (?, 'V4_FLEET_SEED', '40_AGENTS', 'OK', ?, ?)",
            (week, f"Seeded 40 business agents across 5 brands ({tools_created} tools, {products_created} kits, {guides_created} guides)", now),
        )

    manifest_path = DATA_DIR / "v4_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "status": "OK",
        "business_agents_seeded": len(assignments),
        "tools_created": tools_created,
        "products_created": products_created,
        "guides_created": guides_created,
        "flagship_preserved": 2,
        "total_manifest_entries": len(manifest),
        "manifest_path": str(manifest_path),
    }
