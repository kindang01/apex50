"""
APEX-50 v5 Channel-Product Fit Brand & Audience Routing Registry:
  Every vertical locks:
    1) Target buyer persona & distinct visual identity
    2) `target_platforms`: exact platforms that buyer ACTUALLY uses daily
    3) `exact_communities`: exact watering holes / subreddits / marketplaces where they hang out
    4) `allowed_auto_apis`: strict distribution whitelist so products are NEVER cross-posted to the wrong audience
       (e.g. NEVER post Etsy/Candle/HVAC kits on Dev.to or Hashnode; route Makers to Pinterest/Etsy/Reddit,
        Ops/Agencies to LinkedIn/Notion/Trade groups, Developers to GitHub/Dev.to/Hashnode/HuggingFace!)
"""

from __future__ import annotations

from typing import Any

BRANDS: dict[str, dict[str, Any]] = {
    "scope-guard": {
        "slug": "scope-guard",
        "name": "ScopeGuard Studio",
        "tagline": "Pricing, Change Orders & Profit Calculators for Independent Freelancers",
        "audience": "Freelance developers, designers, copywriters & independent consultants",
        "target_platforms": ["LinkedIn", "Gumroad Discover", "Indie Hackers", "Bluesky / X", "Product Hunt"],
        "exact_communities": ["r/freelance", "r/freelanceWriters", "r/web_design", "r/consulting", "r/tax", "Indie Hackers Freelance Group"],
        "allowed_auto_apis": ["bluesky", "telegram_channel", "indexnow"],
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
        "audience": "Small digital agencies, home-service owners (HVAC/Plumbing) & fractional COOs (2–20 staff)",
        "target_platforms": ["LinkedIn", "Notion Marketplace", "Gumroad Discover", "Facebook Trade/Agency Groups", "Pinterest Business"],
        "exact_communities": ["r/agency", "r/smallbusiness", "r/sweatystartup", "r/HVAC", "r/Plumbing", "r/Entrepreneur", "ServiceTitan & Jobber Owner Groups"],
        "allowed_auto_apis": ["pinterest", "bluesky", "telegram_channel", "indexnow"],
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
        "audience": "Etsy makers, candle/soap/jewelry studios, Shopify POD & Amazon FBA sellers",
        "target_platforms": ["Pinterest", "Etsy Community Forums", "Shopify Community", "Gumroad Discover", "YouTube Shorts / TikTok"],
        "exact_communities": ["r/EtsySellers", "r/Etsy", "r/candlemaking", "r/soapmaking", "r/shopify", "r/printondemand", "r/FulfillmentByAmazon", "r/jewelrymaking"],
        "allowed_auto_apis": ["pinterest", "bluesky", "telegram_channel", "indexnow"],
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
        "target_platforms": ["GitHub Search & Repos", "Dev.to", "Hashnode", "Hacker News (Show HN)", "Hugging Face Spaces", "PyPI / npm"],
        "exact_communities": ["r/LocalLLaMA", "r/ClaudeAI", "r/SaaS", "r/SideProject", "r/Python", "r/devops", "r/nextjs", "MCP Developer Discord"],
        "allowed_auto_apis": ["devto", "hashnode", "bluesky", "telegram_channel", "indexnow"],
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
        "audience": "YouTubers, TikTok creators, Beehiiv/Substack newsletters, podcasters & SEO bloggers",
        "target_platforms": ["X / Bluesky", "LinkedIn", "YouTube / TikTok", "Product Hunt", "Pinterest", "Gumroad Discover"],
        "exact_communities": ["r/NewTubers", "r/PartneredYoutube", "r/Tiktokhelp", "r/Substack", "r/beehiiv", "r/podcasting", "r/SEO", "r/Blogging"],
        "allowed_auto_apis": ["pinterest", "bluesky", "telegram_channel", "indexnow"],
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
        "audience": "Disciplined crypto traders & systematic risk managers (virtual paper research only)",
        "target_platforms": ["TradingView Ideas", "Telegram Crypto Channels", "X / Bluesky Crypto", "GitHub Quant"],
        "exact_communities": ["r/algotrading", "r/CryptoMarkets", "TradingView Pine Scripts"],
        "allowed_auto_apis": ["bluesky", "telegram_channel", "indexnow"],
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


def get_channel_fit_for_item(brand_slug: str, title: str, niche: str = "") -> dict[str, Any]:
    """Return hyper-specific target platforms & watering-hole communities tailored to the EXACT product + buyer."""
    b = BRANDS.get(brand_slug) or BRANDS["scope-guard"]
    txt = f"{title} {niche}".lower()
    platforms = list(b["target_platforms"])
    communities = list(b["exact_communities"])
    allowed_apis = list(b["allowed_auto_apis"])

    # Fine-grained sub-niche precision routing so EVERY single product hits its exact buyer hangout!
    if "etsy" in txt:
        platforms = ["Pinterest", "Etsy Community Forums", "YouTube Shorts", "Gumroad Discover"]
        communities = ["r/EtsySellers", "r/Etsy", "Etsy Seller Handbook Forums", "Pinterest Etsy Tips Boards"]
    elif "candle" in txt or "soap" in txt or "ifra" in txt:
        platforms = ["Pinterest", "YouTube Tutorials", "Facebook Candle/Soap Maker Groups", "Gumroad Discover"]
        communities = ["r/candlemaking", "r/soapmaking", "CraftServer Forum", "Pinterest DIY Candle Making"]
    elif "fba" in txt or "amazon" in txt:
        platforms = ["Amazon Seller Central Forums", "YouTube FBA Channels", "Reddit FBA", "LinkedIn E-Commerce"]
        communities = ["r/FulfillmentByAmazon", "r/AmazonSeller", "Seller Central US Forums"]
    elif "shopify" in txt or "pod" in txt:
        platforms = ["Shopify Community", "YouTube Ecom", "Pinterest", "Reddit Shopify/POD"]
        communities = ["r/shopify", "r/printondemand", "r/ecommerce", "Shopify Merchant Community"]
    elif "faire" in txt or "jewelry" in txt:
        platforms = ["Pinterest", "Instagram Makers", "Etsy/Faire Maker Groups", "Gumroad Discover"]
        communities = ["r/jewelrymaking", "r/EtsySellers", "r/smallbusiness", "Faire Maker Community"]
    elif "hvac" in txt or "field tech" in txt or "trade" in txt:
        platforms = ["Facebook HVAC/Trade Owner Groups", "LinkedIn Home Services", "ServiceTitan/Jobber Forums", "YouTube Trades"]
        communities = ["r/HVAC", "r/Plumbing", "r/electricians", "r/sweatystartup", "r/smallbusiness"]
    elif "newsletter" in txt or "mpp" in txt or "substack" in txt or "beehiiv" in txt:
        platforms = ["X / Bluesky", "LinkedIn", "Substack Notes", "Beehiiv Community"]
        communities = ["r/beehiiv", "r/Substack", "r/Newsletters", "Newsletter Operator Slack/Groups"]
    elif "podcast" in txt or "dai" in txt:
        platforms = ["X / Bluesky", "YouTube", "LinkedIn", "Podcast Host Communities"]
        communities = ["r/podcasting", "r/podcasts", "Indie Podcasters Facebook Group"]
    elif "youtube" in txt or "tiktok" in txt or "shorts" in txt:
        platforms = ["YouTube", "TikTok", "X / Bluesky", "Reddit Creator Communities"]
        communities = ["r/NewTubers", "r/PartneredYoutube", "r/Tiktokhelp", "r/TikTokShop"]
    elif "seo" in txt or "geo" in txt or "orphan" in txt or "affiliate" in txt:
        platforms = ["X / Bluesky SEO", "LinkedIn", "Indie Hackers", "Dev.to (Tech SEO)"]
        communities = ["r/SEO", "r/Blogging", "r/juststart", "r/TechSEO", "r/Affiliatemarketing"]
        if "devto" not in allowed_apis and ("geo" in txt or "utm" in txt):
            allowed_apis.append("devto")
    elif "linkedin" in txt:
        platforms = ["LinkedIn Native", "Gumroad Discover", "X / Bluesky"]
        communities = ["LinkedIn B2B Creator Groups", "r/LinkedinTips", "r/copywriting", "r/B2BMarketing"]
    elif "1099" in txt or "s-corp" in txt:
        platforms = ["Reddit Contractor/Tax", "LinkedIn", "Indie Hackers", "Product Hunt"]
        communities = ["r/freelance", "r/tax", "r/smallbusiness", "r/overemployed", "r/consulting"]

    return {
        "brand": brand_slug,
        "target_platforms": platforms,
        "exact_communities": communities,
        "allowed_auto_apis": allowed_apis,
    }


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
    if any(k in niche_l for k in ("etsy", "shopify", "e-commerce", "dropship", "handmade", "sku", "maker", "candle", "fba")):
        return "maker-margin"
    if any(k in niche_l for k in ("sop", "agency", "hvac", "delegat", "operations", "onboarding", "qbr")):
        return "ops-foundry"
    if any(k in niche_l for k in ("freelance", "scope", "proposal", "client", "consultant", "invoice", "1099", "retainer")):
        return "scope-guard"
    if any(k in niche_l for k in ("python", "devops", "saas", "api", "llm", "developer", "json", "token", "mcp", "gpu", "webhook")):
        return "dev-pilot"
    aid_num = int("".join(ch for ch in str(agent.get("id", "1")) if ch.isdigit()) or "1")
    return BUSINESS_BRAND_ORDER[(aid_num - 1) % len(BUSINESS_BRAND_ORDER)]
