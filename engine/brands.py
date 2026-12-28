"""
APEX-50 v4 Independent Niche Brand Microsites Registry.
Each vertical operates as its OWN clean, trustworthy standalone brand with its own color palette,
visual hero mockup, typography feel, navigation, SEO silo, and ZERO robotic "AI Agent" copy shown to buyers!
"""

from __future__ import annotations

from typing import Any

BRANDS: dict[str, dict[str, Any]] = {
    "scope-guard": {
        "slug": "scope-guard",
        "name": "ScopeGuard Studio",
        "tagline": "Pricing, Change Orders & Profit Calculators for Independent Freelancers",
        "audience": "Freelance developers, designers, copywriters & independent consultants",
        "hero_image": "scope-guard-hero.jpg",
        "theme": "light-emerald",
        "bg": "#f6faf8",
        "surface": "#ffffff",
        "surface_2": "#eef6f2",
        "ink": "#0f241c",
        "muted": "#4b665b",
        "border": "#d4e6dd",
        "accent": "#059669",
        "accent_2": "#047857",
        "accent_soft": "#d1fae5",
        "badge_text": "#065f46",
    },
    "ops-foundry": {
        "slug": "ops-foundry",
        "name": "OpsFoundry",
        "tagline": "Delegable SOP Playbooks, QA Gates & Operations Systems for Small Service Agencies",
        "audience": "Small digital agencies, home-service owners & operations managers (2–20 staff)",
        "hero_image": "ops-foundry-hero.jpg",
        "theme": "light-editorial",
        "bg": "#faf8f4",
        "surface": "#ffffff",
        "surface_2": "#f3efe6",
        "ink": "#1c1917",
        "muted": "#57534e",
        "border": "#e7e0d3",
        "accent": "#b45309",
        "accent_2": "#92400e",
        "accent_soft": "#fef3c7",
        "badge_text": "#78350f",
    },
    "maker-margin": {
        "slug": "maker-margin",
        "name": "MakerMargin",
        "tagline": "True Profit Margin, Fee & SKU Pricing Calculators for Etsy, Shopify & Handmade Sellers",
        "audience": "Etsy makers, Shopify micro-brands, print-on-demand & boutique product founders",
        "hero_image": "maker-margin-hero.jpg",
        "theme": "light-coral",
        "bg": "#fffaf7",
        "surface": "#ffffff",
        "surface_2": "#fff0e9",
        "ink": "#231917",
        "muted": "#6b554e",
        "border": "#f3dcd1",
        "accent": "#e11d48",
        "accent_2": "#be123c",
        "accent_soft": "#ffe4e6",
        "badge_text": "#9f1239",
    },
    "dev-pilot": {
        "slug": "dev-pilot",
        "name": "DevPilot",
        "tagline": "Fast Browser Utilities, AI API Cost Estimators & SaaS Economics Tools for Builders",
        "audience": "Indie hackers, AI engineers, Python/DevOps developers & micro-SaaS founders",
        "hero_image": "dev-pilot-hero.jpg",
        "theme": "dark-indigo",
        "bg": "#0b0e17",
        "surface": "#121726",
        "surface_2": "#1a2236",
        "ink": "#eef2ff",
        "muted": "#94a3b8",
        "border": "#26324d",
        "accent": "#6366f1",
        "accent_2": "#4f46e5",
        "accent_soft": "rgba(99,102,241,.22)",
        "badge_text": "#a5b4fc",
    },
    "growth-desk": {
        "slug": "growth-desk",
        "name": "GrowthDesk",
        "tagline": "Creator Sponsorship Calculators, SEO Briefs & Monetization Toolkits",
        "audience": "YouTubers, newsletter operators, niche SEO writers & B2B content creators",
        "hero_image": "growth-desk-hero.jpg",
        "theme": "light-violet",
        "bg": "#f9f8ff",
        "surface": "#ffffff",
        "surface_2": "#f1edff",
        "ink": "#18122b",
        "muted": "#5c5475",
        "border": "#dfd8f7",
        "accent": "#7c3aed",
        "accent_2": "#6d28d9",
        "accent_soft": "#ede9fe",
        "badge_text": "#5b21b6",
    },
    "trade-edge": {
        "slug": "trade-edge",
        "name": "TradeEdge Quant",
        "tagline": "Position Sizing, Risk-to-Reward Calculators & Quantitative Crypto Market Research",
        "audience": "Disciplined crypto traders & systematic risk managers (educational research only)",
        "hero_image": "trade-edge-hero.jpg",
        "theme": "dark-terminal",
        "bg": "#070d12",
        "surface": "#0e1720",
        "surface_2": "#142230",
        "ink": "#e6f4f1",
        "muted": "#8ba6b8",
        "border": "#1f3447",
        "accent": "#06b6d4",
        "accent_2": "#0891b2",
        "accent_soft": "rgba(6,182,212,.2)",
        "badge_text": "#67e8f9",
    },
}

BUSINESS_BRAND_ORDER = ["scope-guard", "ops-foundry", "maker-margin", "dev-pilot", "growth-desk"]


def infer_brand_for_agent(agent: dict[str, Any], genome: dict[str, Any] | None = None) -> str:
    g = genome if genome is not None else (agent.get("genome") or {})
    explicit = g.get("brand_slug")
    if explicit in BRANDS:
        return explicit
    arch = agent.get("archetype", "")
    if arch in ("QUANT_MOMENTUM", "QUANT_MEAN_REV"):
        return "trade-edge"
    if arch == "CONTENT_AFFILIATE":
        return "growth-desk"
    niche_l = (str(g.get("ai_niche") or g.get("niche") or "")).lower()
    if any(k in niche_l for k in ("etsy", "shopify", "e-commerce", "dropship", "handmade", "sku", "maker")):
        return "maker-margin"
    if any(k in niche_l for k in ("sop", "agency", "hvac", "delegat", "operations", "onboarding")):
        return "ops-foundry"
    if any(k in niche_l for k in ("freelance", "scope", "proposal", "client", "consultant", "invoice")):
        return "scope-guard"
    if any(k in niche_l for k in ("python", "devops", "saas", "api", "llm", "developer", "json", "token")):
        return "dev-pilot"
    # Deterministic balanced spread across the 5 business brands
    aid_num = int("".join(ch for ch in str(agent.get("id", "1")) if ch.isdigit()) or "1")
    return BUSINESS_BRAND_ORDER[(aid_num - 1) % len(BUSINESS_BRAND_ORDER)]
