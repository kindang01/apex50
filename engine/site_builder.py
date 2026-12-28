"""
APEX-50 v4 Multi-Brand Commercial Site Builder:
  - Builds 6 completely independent, high-converting niche brand microsites:
      /scope-guard/  (ScopeGuard Studio — Freelance Pricing & Boundaries)
      /ops-foundry/  (OpsFoundry — Small Agency & Field Service SOPs)
      /maker-margin/ (MakerMargin — Etsy, Shopify, FBA & Handmade Unit Economics)
      /dev-pilot/    (DevPilot — AI Token, Cloud Egress & Indie SaaS DevTools)
      /growth-desk/  (GrowthDesk — Creators, Newsletters, GEO SEO & Podcasts)
      /trade-edge/   (TradeEdge Quant — Isolated Virtual Paper-Trading Quant Lab)
  - Copies all 6 generated studio hero mockups (`artifacts/images/*.jpg` -> `public_site/img/`)
  - ZERO robotic "AGENT AGT-XXX" or "APEX-50 AI SWARM" jargon on buyer-facing pages
  - Applies Modern Web Guidance patterns: LCP `fetchpriority="high"` hero images, native `<details>` FAQ
    accordions with `::details-content` motion, accessible WAI-ARIA tab panels (`hidden="until-found"`
    with `beforematch` sync & underline indicators), and single-tree `popover="auto"` responsive navbars.
  - Unified multi-method checkout: PayPal USD + Gumroad Card/Apple Pay + 3-Chain USDT (QR & Copy) + Ko-fi.
  - Full Vietnamese 24/7 Owner Dashboard at `/dashboard/index.html` tracking all 40 Business + 10 Quant Lab agents.
"""

from __future__ import annotations

import html
import json
import math
import re
import shutil
import urllib.parse
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .brands import BRANDS, BUSINESS_BRAND_ORDER, get_channel_fit_for_item, infer_brand_for_agent
from .config import ARTIFACTS_DIR, DATA_DIR, PUBLIC_SITE_DIR, ensure_directories, load_config, load_secrets
from .db import db_session, get_state, init_db, rows_to_dicts, set_state, utc_now_iso
from .tools_part2 import TOOL_WIDGET_CSS, get_tool_widget_html
from .usdt_watcher import agent_usdt_tagged_amount

INLINE_START = "<!-- APEX50_INLINE_WIDGET_START -->"
INLINE_END = "<!-- APEX50_INLINE_WIDGET_END -->"

STEP_SVGS = [
    '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>',
    '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 2v4m0 12v4M4.93 4.93l2.83 2.83m8.48 8.48 2.83 2.83M2 12h4m12 0h4M4.93 19.07l2.83-2.83m8.48-8.48 2.83-2.83"/></svg>',
    '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m9 11 3 3L22 4"/></svg>',
]


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:54] or "item"


def _paypal_url(base_paypal: str, amount_usd: float) -> str:
    clean = base_paypal.strip().rstrip("/")
    if not clean:
        return ""
    if not clean.startswith("http"):
        clean = f"https://{clean}"
    amt = int(round(amount_usd)) if abs(amount_usd - round(amount_usd)) < 0.01 else round(amount_usd, 2)
    return f"{clean}/{amt}USD"


def _analytics_head(secrets: dict[str, str], agent_id: str) -> str:
    parts: list[str] = []
    gc = secrets.get("GOATCOUNTER_SITE", "").strip()
    if gc:
        host = gc if gc.startswith("http") else f"https://{gc}"
        parts.append(f'<script data-goatcounter="{_esc(host)}/count" async src="//gc.zgo.at/count.js"></script>')
    adsense = secrets.get("ADSENSE_CLIENT_ID", "").strip()
    if adsense:
        parts.append(
            f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={_esc(adsense)}" crossorigin="anonymous"></script>'
        )
    parts.append(f'<meta name="apex50-agent" content="{_esc(agent_id)}">')
    return "\n  ".join(parts)


def _build_brand_css(brand: dict[str, Any]) -> str:
    is_dark = brand["theme"].startswith("dark")
    shadow = "0 18px 44px rgba(0,0,0,.42)" if is_dark else "0 18px 42px rgba(15,23,42,.08)"
    card_shadow = "0 4px 16px rgba(0,0,0,.22)" if is_dark else "0 2px 12px rgba(15,23,42,.04)"
    header_bg = "rgba(11,14,23,.88)" if is_dark else "rgba(255,255,255,.88)"
    return f""":root{{
  --bg:{brand['bg']};--surface:{brand['surface']};--surface-2:{brand['surface_2']};
  --ink:{brand['ink']};--muted:{brand['muted']};--border:{brand['border']};
  --accent:{brand['accent']};--accent-2:{brand['accent_2']};--accent-soft:{brand['accent_soft']};
  --badge-text:{brand['badge_text']};--shadow:{shadow};--card-shadow:{card_shadow};
  --radius:16px;--header-bg:{header_bg};
}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;line-height:1.62;-webkit-font-smoothing:antialiased}}
img{{max-width:100%;height:auto;display:block}}
a{{color:var(--accent);text-decoration:none}}
a:hover{{text-decoration:underline}}
a:focus-visible,button:focus-visible,summary:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}

/* Responsive Single-Tree Brand Navbar (Modern Web Guidance) */
.site-header{{position:sticky;top:0;z-index:30;background:var(--header-bg);backdrop-filter:blur(12px);border-bottom:1px solid var(--border)}}
.header-inner{{max-width:1180px;margin:0 auto;padding:.8rem 1.25rem;display:flex;align-items:center;justify-content:space-between;gap:1rem}}
.brand-logo{{display:inline-flex;align-items:center;gap:.55rem;font-weight:800;font-size:1.05rem;color:var(--ink);letter-spacing:-.02em;white-space:nowrap}}
.brand-logo:hover{{text-decoration:none}}
.brand-dot{{width:28px;height:28px;border-radius:8px;background:linear-gradient(135deg,var(--accent),var(--accent-2));color:#fff;display:inline-grid;place-items:center;font-weight:900;font-size:.82rem}}
.menu-button{{display:inline-flex;align-items:center;gap:.4rem;padding:.45rem .8rem;border-radius:9px;border:1px solid var(--border);background:var(--surface);color:var(--ink);font-weight:600;font-size:.85rem;cursor:pointer}}
.site-menu{{list-style:none;margin:0;padding:.75rem;background:var(--surface);border:1px solid var(--border);border-radius:14px;box-shadow:var(--shadow);position:fixed;inset:auto;inset-block-start:4.2rem;inset-inline-end:1rem;inline-size:min(82dvw,20rem)}}
.site-menu a{{display:block;padding:.5rem .75rem;border-radius:8px;color:var(--muted);font-weight:600;font-size:.9rem;position:relative}}
.site-menu a:hover{{color:var(--ink);background:var(--surface-2);text-decoration:none}}
.site-menu a[aria-current="page"]{{color:var(--ink)}}
.site-menu a[aria-current="page"]::after{{content:"";position:absolute;inset:auto .75rem 2px;border-block-end:2px solid var(--accent)}}
@supports not selector(:popover-open){{[popover]:not(.\\:popover-open){{display:none}}}}
@media(min-width:780px){{
  .menu-button{{display:none}}
  .site-menu{{position:static;display:flex;align-items:center;gap:.35rem;padding:0;background:transparent;border:0;box-shadow:none;inline-size:auto}}
}}

.wrap{{max-width:1180px;margin:0 auto;padding:2rem 1.25rem 4.5rem}}
.section{{margin-top:3rem}}
.sec-head{{display:flex;align-items:flex-end;justify-content:space-between;gap:1rem;flex-wrap:wrap;margin-bottom:1.25rem}}
.sec-head h2{{margin:0;font-size:clamp(1.3rem,2.4vw,1.75rem);letter-spacing:-.025em}}
.muted{{color:var(--muted)}}

/* Split Commercial Hero */
.hero-split{{display:grid;grid-template-columns:1.08fr .92fr;gap:2.2rem;align-items:center;padding:1.4rem 0 1.8rem}}
@media(max-width:900px){{.hero-split{{grid-template-columns:1fr;gap:1.5rem}}}}
.badge{{display:inline-flex;align-items:center;gap:.4rem;padding:.28rem .75rem;border-radius:999px;background:var(--accent-soft);color:var(--badge-text);font-size:.75rem;font-weight:700;letter-spacing:.03em;text-transform:uppercase}}
.hero-split h1{{margin:.7rem 0 .75rem;font-size:clamp(1.75rem,3.4vw,2.65rem);line-height:1.15;letter-spacing:-.03em}}
.hero-sub{{font-size:1.04rem;color:var(--muted);margin:0 0 1.2rem;max-width:58ch}}
.trust-row{{display:flex;flex-wrap:wrap;gap:.5rem 1.1rem;font-size:.83rem;font-weight:600;color:var(--muted);margin-bottom:1.35rem}}
.cta-row{{display:flex;flex-wrap:wrap;gap:.75rem}}
.btn{{display:inline-flex;align-items:center;justify-content:center;gap:.45rem;padding:.72rem 1.25rem;border-radius:11px;font-weight:700;font-size:.9rem;border:1px solid var(--border);background:var(--surface);color:var(--ink);cursor:pointer;transition:transform .12s,border-color .15s,background .15s}}
.btn:hover{{text-decoration:none;border-color:var(--accent);transform:translateY(-1px)}}
.btn-primary{{background:linear-gradient(135deg,var(--accent),var(--accent-2));border-color:transparent;color:#fff;box-shadow:0 8px 20px rgba(0,0,0,.14)}}
.btn-primary:hover{{opacity:.95;color:#fff}}
.btn-pp{{background:#0070ba;border-color:#005ea6;color:#fff}}
.btn-pp:hover{{background:#005ea6;color:#fff}}
.btn-usdt{{background:#0f766e;border-color:#0d9488;color:#fff}}
.hero-frame{{position:relative;border-radius:18px;overflow:hidden;border:1px solid var(--border);box-shadow:var(--shadow);background:var(--surface)}}
.hero-frame img{{width:100%;aspect-ratio:16/9;object-fit:cover}}
.hero-caption{{display:flex;justify-content:space-between;align-items:center;padding:.65rem 1rem;background:var(--surface);border-top:1px solid var(--border);font-size:.78rem;font-weight:600;color:var(--muted)}}

/* Interactive Stage & Cards */
.stage-card{{background:var(--surface);border:1px solid var(--border);border-radius:18px;padding:1.5rem;box-shadow:var(--card-shadow);margin-top:.5rem}}
.stage-head{{display:flex;align-items:center;justify-content:space-between;gap:.75rem;flex-wrap:wrap;margin-bottom:1rem;padding-bottom:.85rem;border-bottom:1px solid var(--border)}}
.stage-head h2{{margin:0;font-size:1.15rem}}
.ai-frame{{width:100%;min-height:620px;border:1px solid var(--border);border-radius:12px;background:var(--bg)}}

/* 3-Step Visual Guide */
.steps-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:1rem}}
.step-card{{background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:1.3rem;box-shadow:var(--card-shadow);display:flex;flex-direction:column;gap:.55rem}}
.step-top{{display:flex;align-items:center;justify-content:space-between}}
.step-ico{{width:42px;height:42px;border-radius:11px;background:var(--accent-soft);color:var(--badge-text);display:grid;place-items:center}}
.step-num{{font-size:.78rem;font-weight:800;color:var(--muted);letter-spacing:.06em}}
.step-card h3{{margin:.2rem 0 0;font-size:1.02rem}}
.step-card p{{margin:0;font-size:.9rem;color:var(--muted)}}

/* Accessible Tabs (Look Inside .ZIP + Unified Checkout) */
.tabs-box{{background:var(--surface);border:1px solid var(--border);border-radius:18px;box-shadow:var(--card-shadow);overflow:hidden}}
.tablist{{display:flex;overflow-x:auto;border-bottom:1px solid var(--border);background:var(--surface-2);padding:0 .5rem;gap:.25rem;scrollbar-width:none}}
.tablist::-webkit-scrollbar{{display:none}}
.tablist [role="tab"]{{position:relative;flex:none;background:transparent;border:0;color:var(--muted);font:inherit;font-size:.86rem;font-weight:700;padding:.85rem 1.05rem;cursor:pointer;white-space:nowrap}}
.tablist [role="tab"][aria-selected="true"]{{color:var(--accent)}}
.tablist [role="tab"][aria-selected="true"]::after{{content:"";position:absolute;inset:auto .5rem 0;border-block-end:3px solid var(--accent)}}
.panel-inner{{padding:1.35rem}}
.file-list{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:.8rem}}
.file-pill{{background:var(--surface-2);border:1px solid var(--border);border-radius:12px;padding:.9rem 1rem}}
.file-pill strong{{display:block;font-size:.88rem;font-family:ui-monospace,Consolas,monospace;color:var(--ink)}}
.file-pill span{{font-size:.8rem;color:var(--muted)}}
.excerpt-card{{background:var(--bg);border:1px solid var(--border);border-radius:12px;padding:1rem 1.1rem;margin-bottom:.75rem;font-size:.88rem}}
.excerpt-card strong{{display:block;font-size:.76rem;text-transform:uppercase;letter-spacing:.04em;color:var(--accent);margin-bottom:.3rem}}

/* Unified Commercial Checkout */
.checkout-grid{{display:grid;grid-template-columns:.9fr 1.1fr;gap:1.5rem;align-items:start}}
@media(max-width:840px){{.checkout-grid{{grid-template-columns:1fr}}}}
.checkout-pitch{{background:var(--surface);border:1px solid var(--border);border-radius:18px;padding:1.45rem;box-shadow:var(--card-shadow)}}
.price-big{{font-size:2.2rem;font-weight:800;letter-spacing:-.03em;margin:.3rem 0}}
.price-big small{{font-size:.9rem;font-weight:600;color:var(--muted)}}
.check-perks{{list-style:none;padding:0;margin:1rem 0 1.2rem;display:flex;flex-direction:column;gap:.45rem;font-size:.88rem;color:var(--muted)}}
.usdt-row{{display:grid;grid-template-columns:1fr auto;gap:1rem;align-items:center}}
@media(max-width:520px){{.usdt-row{{grid-template-columns:1fr}}}}
.usdt-nets{{display:flex;flex-wrap:wrap;gap:.4rem;margin:.6rem 0}}
.net-btn{{padding:.38rem .72rem;border-radius:8px;border:1px solid var(--border);background:var(--surface-2);color:var(--muted);font-size:.78rem;font-weight:700;cursor:pointer}}
.net-btn.active{{background:var(--accent-soft);color:var(--badge-text);border-color:var(--accent)}}
.addr-mono{{background:var(--bg);border:1px solid var(--border);border-radius:10px;padding:.65rem .75rem;font-family:ui-monospace,Consolas,monospace;font-size:.76rem;word-break:break-all;margin:.55rem 0;color:var(--ink)}}
.qr-box{{background:#fff;padding:8px;border-radius:12px;border:1px solid var(--border);width:148px;height:148px;display:grid;place-items:center}}

/* Product Grid Cards */
.cards-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:1.15rem}}
.p-card{{background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:1.3rem;box-shadow:var(--card-shadow);display:flex;flex-direction:column;gap:.65rem;transition:transform .14s,border-color .15s}}
.p-card:hover{{transform:translateY(-2px);border-color:var(--accent)}}
.p-card-top{{display:flex;justify-content:space-between;align-items:center;gap:.5rem}}
.p-card h3{{margin:0;font-size:1.05rem;line-height:1.3}}
.p-card h3 a{{color:var(--ink)}}
.p-card h3 a:hover{{color:var(--accent);text-decoration:none}}
.p-card p{{margin:0;font-size:.88rem;color:var(--muted);flex:1}}
.price-pill{{font-weight:800;font-size:.84rem;color:var(--ink)}}

/* Editorial Guide Body */
.editorial{{background:var(--surface);border:1px solid var(--border);border-radius:18px;padding:1.75rem;box-shadow:var(--card-shadow)}}
.editorial h2{{margin:1.6rem 0 .6rem;font-size:1.25rem;letter-spacing:-.02em}}
.editorial h2:first-child{{margin-top:0}}
.editorial h3{{margin:1.2rem 0 .4rem;font-size:1.02rem;color:var(--accent)}}
.editorial blockquote{{margin:.9rem 0;padding:.85rem 1.05rem;border-left:3px solid var(--accent);background:var(--surface-2);border-radius:0 10px 10px 0;font-size:.92rem}}
.editorial ul{{padding-left:1.2rem}}.editorial li{{margin:.35rem 0}}

/* Native Accessible FAQ Accordion (Modern Web Guidance) */
.faq-accordion details{{background:var(--surface);border:1px solid var(--border);border-radius:14px;margin-bottom:.7rem;box-shadow:var(--card-shadow)}}
.faq-accordion summary{{list-style:none;display:flex;align-items:center;gap:.65rem;padding:1rem 1.2rem;font-weight:700;font-size:.96rem;cursor:pointer}}
.faq-accordion summary::-webkit-details-marker{{display:none}}
.faq-accordion summary::before{{content:"";inline-size:.65em;block-size:.65em;flex-shrink:0;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(-45deg);transition:transform .2s}}
.faq-accordion details[open]>summary::before{{transform:rotate(45deg)}}
.faq-accordion details::details-content{{interpolate-size:allow-keywords;overflow:clip;contain:layout}}
.faq-accordion details:not([open])::details-content{{block-size:0}}
@media(prefers-reduced-motion:no-preference){{.faq-accordion details::details-content{{transition:block-size .25s ease,content-visibility .25s ease;transition-behavior:allow-discrete}}}}
.faq-ans{{padding:0 1.2rem 1.1rem 2.45rem;color:var(--muted);font-size:.92rem;margin:0}}

.site-footer{{border-top:1px solid var(--border);margin-top:4rem;padding:2rem 1.25rem;text-align:center;color:var(--muted);font-size:.83rem}}
{TOOL_WIDGET_CSS}
"""


TABS_INIT_JS = """<script>
(function(){
  document.querySelectorAll('[data-tabs]').forEach(group => {
    const tabs = Array.from(group.querySelectorAll('[role="tab"]'));
    const panels = Array.from(group.querySelectorAll('[role="tabpanel"]'));
    function activate(tab, focusTab){
      tabs.forEach((t, i) => {
        const on = t === tab;
        t.setAttribute('aria-selected', on ? 'true' : 'false');
        t.tabIndex = on ? 0 : -1;
        const p = panels[i];
        if (p) {
          if (on) { p.removeAttribute('hidden'); p.tabIndex = 0; }
          else { p.setAttribute('hidden', 'until-found'); p.removeAttribute('tabindex'); }
        }
      });
      if (focusTab) tab.focus();
    }
    tabs.forEach((tab, idx) => {
      tab.addEventListener('click', () => activate(tab, false));
      tab.addEventListener('keydown', e => {
        if (e.key === 'ArrowRight') { e.preventDefault(); activate(tabs[(idx + 1) % tabs.length], true); }
        else if (e.key === 'ArrowLeft') { e.preventDefault(); activate(tabs[(idx - 1 + tabs.length) % tabs.length], true); }
        else if (e.key === 'Home') { e.preventDefault(); activate(tabs[0], true); }
        else if (e.key === 'End') { e.preventDefault(); activate(tabs[tabs.length - 1], true); }
      });
      const p = panels[idx];
      if (p) p.addEventListener('beforematch', () => activate(tab, false));
    });
  });
})();
</script>"""


def _brand_shell(
    brand: dict[str, Any],
    title: str,
    description: str,
    body_html: str,
    secrets: dict[str, str],
    agent_id: str,
    base_url: str,
    current_nav: str = "home",
    json_ld: list[dict[str, Any]] | None = None,
) -> str:
    is_dark = "true" if brand["theme"].startswith("dark") else "false"
    og_img = f"{base_url}/img/{brand['hero_image']}" if base_url else f"../img/{brand['hero_image']}"
    ld_html = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (json_ld or [])
    )
    monogram = "".join(w[0] for w in brand["name"].split()[:2]).upper()
    nav_id = f"menu-{brand['slug']}"
    return f"""<!DOCTYPE html>
<html lang="en" data-dark="{is_dark}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{_esc(title)} — {_esc(brand['name'])}</title>
  <meta name="description" content="{_esc(description)}">
  <meta property="og:title" content="{_esc(title)} — {_esc(brand['name'])}">
  <meta property="og:description" content="{_esc(description)}">
  <meta property="og:image" content="{_esc(og_img)}">
  <meta property="og:type" content="website">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{_esc(og_img)}">
  <link rel="stylesheet" href="brand.css">
  {_analytics_head(secrets, agent_id)}
  {ld_html}
</head>
<body>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand-logo" href="index.html">
        <span class="brand-dot" aria-hidden="true">{_esc(monogram)}</span>
        <span>{_esc(brand['name'])}</span>
      </a>
      <nav aria-label="Primary">
        <button class="menu-button" type="button" popovertarget="{nav_id}" popovertargetaction="toggle" aria-controls="{nav_id}">Menu ☰</button>
        <ul id="{nav_id}" class="site-menu" popover="auto">
          <li><a href="index.html" {'aria-current="page"' if current_nav=='home' else ''}>Overview</a></li>
          <li><a href="index.html#tools" {'aria-current="page"' if current_nav=='tools' else ''}>Calculators</a></li>
          <li><a href="index.html#kits" {'aria-current="page"' if current_nav=='kits' else ''}>Kits &amp; Playbooks</a></li>
          <li><a href="#checkout">Get Access</a></li>
        </ul>
      </nav>
    </div>
  </header>
  <main class="wrap">{body_html}</main>
  <footer class="site-footer">
    <strong>{_esc(brand['name'])}</strong> — {_esc(brand['tagline'])}<br>
    Global instant checkout via PayPal USD, Card (Gumroad), Ko-fi &amp; USDT (Solana / Aptos / ERC-20) • Updated {utc_now_iso()[:10]}
  </footer>
  {TABS_INIT_JS}
</body>
</html>
"""


def _unified_checkout_html(
    secrets: dict[str, str],
    brand: dict[str, Any],
    agent_id: str,
    title: str,
    price_usd: float,
    download_rel: str = "",
    is_tool: bool = False,
    gumroad_live_products: list[dict[str, Any]] | None = None,
) -> str:
    pp_base = secrets.get("PAYPAL_ME_URL", "").strip()
    gumroad_live = gumroad_live_products or []
    gumroad = ""
    if gumroad_live:
        # Match specific live Gumroad product if title overlaps, else use first published product URL
        tl = title.lower()
        matched = next((p["short_url"] for p in gumroad_live if p.get("short_url") and any(w in p.get("name", "").lower() for w in tl.split() if len(w) > 4)), "")
        gumroad = matched or gumroad_live[0].get("short_url") or secrets.get("GUMROAD_STORE_URL", "").strip()
    kofi = secrets.get("TIP_JAR_URL", "").strip()
    sol = secrets.get("USDT_SOLANA_ADDRESS", "").strip()
    apt = secrets.get("USDT_APTOS_ADDRESS", "").strip()
    eth = secrets.get("USDT_ERC20_ADDRESS", "").strip()

    pay_amt = float(price_usd) if not is_tool else max(5.0, float(price_usd))
    pp_link = _paypal_url(pp_base, pay_amt) if pp_base else ""
    tagged_usdt = agent_usdt_tagged_amount(pay_amt, agent_id)

    uid = re.sub(r"[^a-zA-Z0-9]", "", f"{brand['slug']}{agent_id}{_slugify(title)[:10]}")
    pitch_label = "Optional Pro Support & Offline Bundle" if is_tool else "One-Time Purchase • Instant Download"
    perks = (
        [
            "✓ 100% free interactive browser version — no login required",
            "✓ Support continued 2026 formula & tax-table updates",
            "✓ Priority Pro CSV templates & commercial usage license",
        ]
        if is_tool
        else [
            "✓ Instant .ZIP bundle (Playbook MD + Prompts CSV + Checklist)",
            "✓ 2026 researched benchmarks — zero fluff or generic filler",
            "✓ Full commercial license for your business & client work",
        ]
    )
    perks_html = "".join(f"<li>{p}</li>" for p in perks)
    dl_btn = (
        f'<a class="btn" href="{_esc(download_rel)}" download style="width:100%;margin-top:.6rem">Download Sample / .ZIP Kit ↓</a>'
        if download_rel
        else ""
    )

    tabs: list[tuple[str, str, str]] = []
    if pp_link:
        tabs.append((
            "paypal",
            "PayPal USD",
            f"""<p class="muted" style="margin-top:0">Fastest global checkout via PayPal in USD. Add note <code>{_esc(agent_id)}</code> for instant receipt attribution.</p>
            <a class="btn btn-pp" href="{_esc(pp_link)}" target="_blank" rel="noopener" style="width:100%">Pay ${pay_amt:.0f} USD with PayPal →</a>""",
        ))
    if gumroad:
        sep = "&" if "?" in gumroad else "?"
        g_url = f"{gumroad}{sep}utm_source={urllib.parse.quote(brand['slug'])}&utm_campaign={urllib.parse.quote(agent_id)}"
        tabs.append((
            "card",
            "Card / Gumroad",
            f"""<p class="muted" style="margin-top:0">Pay securely with Visa, Mastercard, or Apple Pay via our verified Gumroad storefront.</p>
            <a class="btn btn-primary" href="{_esc(g_url)}" target="_blank" rel="noopener" style="width:100%">Checkout on Gumroad (${pay_amt:.0f}) →</a>""",
        ))
    if sol or apt or eth:
        nets = []
        if sol:
            nets.append(("solana", "Solana (SPL)", sol, "~$0.001 network fee"))
        if apt:
            nets.append(("aptos", "Aptos", apt, "~$0.001 network fee"))
        if eth:
            nets.append(("erc20", "Ethereum (ERC-20)", eth, "ERC-20 USDT"))
        net_btns = "".join(
            f'<button type="button" class="net-btn {"active" if i==0 else ""}" data-addr="{_esc(addr)}" data-fee="{_esc(fee)}">{_esc(lbl)}</button>'
            for i, (_k, lbl, addr, fee) in enumerate(nets)
        )
        first_addr = nets[0][2]
        first_fee = nets[0][3]
        qr_src = f"https://api.qrserver.com/v1/create-qr-code/?size=160x160&data={urllib.parse.quote(first_addr)}"
        tabs.append((
            "usdt",
            "USDT (3 Chains)",
            f"""<div class="usdt-row" id="usdt-{uid}">
              <div>
                <div style="font-weight:800;font-size:.98rem">Send Exact <strong>{tagged_usdt:.2f} USDT</strong></div>
                <div class="usdt-nets">{net_btns}</div>
                <div class="addr-mono" data-role="addr">{_esc(first_addr)}</div>
                <div style="display:flex;align-items:center;justify-content:space-between;gap:.5rem;flex-wrap:wrap">
                  <span class="muted" style="font-size:.78rem" data-role="fee">{_esc(first_fee)} • Auto-verified on-chain</span>
                  <button type="button" class="btn btn-usdt" data-role="copy" style="padding:.42rem .85rem;font-size:.8rem">Copy Address</button>
                </div>
              </div>
              <div class="qr-box"><img data-role="qr" src="{_esc(qr_src)}" alt="USDT wallet QR code" width="132" height="132" loading="lazy"></div>
            </div>
            <script>
            (function(){{
              const box=document.getElementById('usdt-{uid}'); if(!box) return;
              const addrEl=box.querySelector('[data-role="addr"]'), feeEl=box.querySelector('[data-role="fee"]'),
                    qrEl=box.querySelector('[data-role="qr"]'), cp=box.querySelector('[data-role="copy"]');
              box.querySelectorAll('.net-btn').forEach(b=>b.addEventListener('click',()=>{{
                box.querySelectorAll('.net-btn').forEach(x=>x.classList.remove('active'));
                b.classList.add('active');
                addrEl.textContent=b.dataset.addr;
                feeEl.textContent=b.dataset.fee+' • Auto-verified on-chain';
                qrEl.src='https://api.qrserver.com/v1/create-qr-code/?size=160x160&data='+encodeURIComponent(b.dataset.addr);
              }}));
              cp.addEventListener('click',()=>{{
                navigator.clipboard?.writeText(addrEl.textContent.trim());
                cp.textContent='Copied ✓'; setTimeout(()=>cp.textContent='Copy Address',1600);
              }});
            }})();
            </script>""",
        ))
    if kofi:
        tabs.append((
            "kofi",
            "Ko-fi ☕",
            f"""<p class="muted" style="margin-top:0">Prefer Ko-fi? Support {_esc(brand['name'])} directly with PayPal-backed Ko-fi checkout.</p>
            <a class="btn" href="{_esc(kofi)}" target="_blank" rel="noopener" style="width:100%">Support on Ko-fi ☕ →</a>""",
        ))

    tab_btns = "".join(
        f'<button type="button" role="tab" id="t-{uid}-{k}" aria-selected="{"true" if i==0 else "false"}" tabindex="{0 if i==0 else -1}">{_esc(lbl)}</button>'
        for i, (k, lbl, _c) in enumerate(tabs)
    )
    tab_panels = "".join(
        f'<div role="tabpanel" aria-labelledby="t-{uid}-{k}" {"tabindex=\"0\"" if i==0 else "hidden=\"until-found\""}><div class="panel-inner">{content}</div></div>'
        for i, (k, _lbl, content) in enumerate(tabs)
    )

    return f"""
    <section id="checkout" class="section" aria-labelledby="chk-h-{uid}">
      <div class="checkout-grid">
        <div class="checkout-pitch">
          <span class="badge">{_esc(pitch_label)}</span>
          <h2 id="chk-h-{uid}" style="margin:.6rem 0 .2rem;font-size:1.25rem">{_esc(title)}</h2>
          <div class="price-big">${pay_amt:.0f} <small>USD {('• or Pay What You Want' if is_tool else '• one-time')}</small></div>
          <ul class="check-perks">{perks_html}</ul>
          {dl_btn}
        </div>
        <div class="tabs-box" data-tabs>
          <div class="tablist" role="tablist" aria-label="Payment methods">{tab_btns}</div>
          {tab_panels}
        </div>
      </div>
    </section>"""


def _steps_section_html(steps: list[dict[str, str]]) -> str:
    if not steps:
        return ""
    cards = []
    for idx, st in enumerate(steps[:3]):
        cards.append(f"""
        <article class="step-card">
          <div class="step-top">
            <span class="step-ico">{STEP_SVGS[idx % len(STEP_SVGS)]}</span>
            <span class="step-num">STEP 0{idx+1}</span>
          </div>
          <h3>{_esc(st.get('title', f'Step {idx+1}'))}</h3>
          <p>{_esc(st.get('description', ''))}</p>
        </article>""")
    return f"""
    <section id="how-it-works" class="section">
      <div class="sec-head">
        <h2>How It Works in 3 Steps</h2>
        <span class="muted" style="font-size:.88rem">Zero-friction workflow designed for 2026 operating realities</span>
      </div>
      <div class="steps-grid">{"".join(cards)}</div>
    </section>"""


def _look_inside_tabs_html(title: str, slug: str, samples: list[str], steps: list[dict[str, str]]) -> str:
    uid = re.sub(r"[^a-zA-Z0-9]", "", slug)[:16] or "kit"
    sample_cards = "".join(
        f'<div class="excerpt-card"><strong>Excerpt #{i:02d} — Ready to Copy</strong>{_esc(s)}</div>'
        for i, s in enumerate(samples[:4], 1)
    ) or '<p class="muted">Full templates included inside the downloadable package.</p>'
    chk_items = "".join(
        f"<li><strong>Step {i}: {_esc(s.get('title',''))}</strong> — {_esc(s.get('description',''))}</li>"
        for i, s in enumerate(steps[:3], 1)
    )
    return f"""
    <section id="preview" class="section">
      <div class="sec-head">
        <h2>Look Inside Before You Download</h2>
        <span class="muted" style="font-size:.88rem">Inspect real files, prompt excerpts &amp; checklist included in the .ZIP</span>
      </div>
      <div class="tabs-box" data-tabs>
        <div class="tablist" role="tablist" aria-label="Kit contents preview">
          <button type="button" role="tab" id="li-{uid}-1" aria-selected="true" tabindex="0">1. Files Inside .ZIP</button>
          <button type="button" role="tab" id="li-{uid}-2" aria-selected="false" tabindex="-1">2. Live Prompt &amp; Template Excerpts</button>
          <button type="button" role="tab" id="li-{uid}-3" aria-selected="false" tabindex="-1">3. 15-Minute Quickstart</button>
        </div>
        <div role="tabpanel" aria-labelledby="li-{uid}-1" tabindex="0">
          <div class="panel-inner">
            <div class="file-list">
              <div class="file-pill"><strong>README_PLAYBOOK.md</strong><span>Full 2026 playbook, worked benchmarks &amp; exact implementation rules</span></div>
              <div class="file-pill"><strong>prompts_and_templates.csv</strong><span>Notion / Google Sheets / Excel importable library of copy-paste modules</span></div>
              <div class="file-pill"><strong>QUICKSTART_CHECKLIST.md</strong><span>Step-by-step pre-launch audit checklist ready for team delegation</span></div>
            </div>
          </div>
        </div>
        <div role="tabpanel" aria-labelledby="li-{uid}-2" hidden="until-found">
          <div class="panel-inner">{sample_cards}</div>
        </div>
        <div role="tabpanel" aria-labelledby="li-{uid}-3" hidden="until-found">
          <div class="panel-inner">
            <ol style="margin:0;padding-left:1.25rem;display:flex;flex-direction:column;gap:.55rem">{chk_items}</ol>
          </div>
        </div>
      </div>
    </section>"""


def _faq_section_html(faqs: list[dict[str, str]]) -> str:
    if not faqs:
        return ""
    items = "".join(
        f'<details><summary>{_esc(f["q"])}</summary><p class="faq-ans">{_esc(f["a"])}</p></details>'
        for f in faqs
    )
    return f"""
    <section class="section faq-accordion" aria-labelledby="faq-heading">
      <div class="sec-head"><h2 id="faq-heading">Frequently Asked Questions</h2></div>
      {items}
    </section>"""


def _build_downloadable_zip(slug: str, title: str, markdown_body: str, samples: list[str], steps: list[dict[str, str]]) -> Path:
    zip_path = PUBLIC_SITE_DIR / "downloads" / f"{slug}.zip"
    rows = ["id,module_type,content"]
    for i, sp in enumerate(samples or [], 1):
        safe = str(sp).replace('"', '""')
        rows.append(f'M{i:02d},Template,"{safe}"')
    if len(rows) == 1:
        rows.append(f'M01,Playbook,"See README_PLAYBOOK.md for complete {title} modules."')
    chk_lines = [f"# Quickstart Checklist — {title}\n"] + [
        f"- [ ] **Step {i}: {s.get('title','')}** — {s.get('description','')}" for i, s in enumerate(steps or [], 1)
    ]
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("README_PLAYBOOK.md", markdown_body)
        zf.writestr("prompts_and_templates.csv", "\n".join(rows))
        zf.writestr("QUICKSTART_CHECKLIST.md", "\n".join(chk_lines))
    return zip_path


def _md_to_clean_html(md_text: str) -> str:
    out: list[str] = []
    in_list = False
    for raw in md_text.splitlines():
        line = raw.strip()
        if not line:
            if in_list:
                out.append("</ul>")
                in_list = False
            continue
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h2>{_esc(line[3:])}</h2>")
        elif line.startswith("### "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h3>{_esc(line[4:])}</h3>")
        elif line.startswith("- [ ] "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            txt = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", _esc(line[6:]))
            out.append(f"<li>☐ {txt}</li>")
        elif line.startswith("- ") or line.startswith("* "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            txt = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", _esc(line[2:]))
            out.append(f"<li>{txt}</li>")
        elif line.startswith("> "):
            if in_list:
                out.append("</ul>")
                in_list = False
            txt = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", _esc(line[2:]))
            out.append(f"<blockquote>{txt}</blockquote>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            txt = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", _esc(line))
            out.append(f"<p>{txt}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def _extract_inline_widget(raw_html: str) -> str | None:
    if INLINE_START in raw_html and INLINE_END in raw_html:
        s = raw_html.index(INLINE_START) + len(INLINE_START)
        e = raw_html.index(INLINE_END)
        return raw_html[s:e].strip()
    return None


def _resolve_artifact_path(raw_fp: str) -> Path | None:
    if not raw_fp:
        return None
    p = Path(raw_fp)
    if p.is_file():
        return p
    norm = raw_fp.replace("\\", "/")
    idx = norm.lower().find("artifacts/")
    if idx != -1:
        cand = ARTIFACTS_DIR.parent / norm[idx:]
        if cand.is_file():
            return cand
    cand2 = ARTIFACTS_DIR.parent / norm
    return cand2 if cand2.is_file() else None


def _copy_brand_images() -> list[str]:
    img_out = PUBLIC_SITE_DIR / "img"
    img_out.mkdir(parents=True, exist_ok=True)
    copied = []
    src_dir = ARTIFACTS_DIR / "images"
    if src_dir.is_dir():
        for f in sorted(src_dir.glob("*")):
            if f.is_file() and f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                shutil.copy2(f, img_out / f.name)
                copied.append(f.name)
    return copied


def build_public_site() -> dict[str, Any]:
    """Build all 6 independent branded microsites + studio collective root + Vietnamese 24/7 Owner Dashboard."""
    init_db()
    ensure_directories()
    cfg = load_config()
    secrets = load_secrets()
    base_url = (secrets.get("SITE_BASE_URL") or "https://kindang01.github.io/apex50").rstrip("/")
    now = utc_now_iso()

    # Copy all 6 studio hero images to public_site/img/
    copied_images = _copy_brand_images()

    indexnow_key = secrets.get("INDEXNOW_KEY", "").strip()
    if indexnow_key:
        (PUBLIC_SITE_DIR / f"{indexnow_key}.txt").write_text(indexnow_key, encoding="utf-8")

    # Prepare clean brand folders & downloads folder
    (PUBLIC_SITE_DIR / "downloads").mkdir(parents=True, exist_ok=True)
    for f in (PUBLIC_SITE_DIR / "downloads").glob("*"):
        if f.is_file():
            f.unlink()
    for bslug, bdata in BRANDS.items():
        bdir = PUBLIC_SITE_DIR / bslug
        bdir.mkdir(parents=True, exist_ok=True)
        for f in bdir.glob("*.html"):
            f.unlink()
        (bdir / "brand.css").write_text(_build_brand_css(bdata), encoding="utf-8")

    # Load v4 metadata manifest (steps, faq, pain_point, target_buyer, samples, brand)
    manifest_path = DATA_DIR / "v4_manifest.json"
    manifest: dict[str, dict[str, Any]] = (
        json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    )

    all_urls: list[str] = []
    rss_items: list[dict[str, str]] = []
    brand_items: dict[str, list[dict[str, Any]]] = {slug: [] for slug in BRANDS}
    agent_page_counts: dict[str, int] = {}

    with db_session() as conn:
        deliverables = rows_to_dicts(
            conn.execute(
                """
                SELECT * FROM deliverables
                WHERE status != 'ARCHIVED_PIVOT'
                ORDER BY CASE WHEN status='PROVEN_WINNER' THEN 0 WHEN id LIKE 'V4-%' THEN 1 WHEN id LIKE 'AI-%' THEN 2 ELSE 3 END,
                         week_number DESC, quality_score DESC
                """
            ).fetchall()
        )
        agent_map = {r["id"]: r for r in rows_to_dicts(conn.execute("SELECT * FROM agents").fetchall())}
        current_week = int(get_state(conn, "current_week", "1"))
        phase0_start = get_state(conn, "phase0_start_date", datetime.now(timezone.utc).strftime("%Y-%m-%d"))
        try:
            gumroad_live_products = json.loads(get_state(conn, "gumroad_live_products_json", "[]") or "[]")
        except Exception:
            gumroad_live_products = []

        seen_brand_slugs: set[str] = set()

        # Pass 1: Gather valid deliverables per brand
        prepared: list[dict[str, Any]] = []
        for dlv in deliverables:
            src_path = _resolve_artifact_path(str(dlv.get("file_path") or ""))
            if not src_path:
                continue
            aid = dlv["agent_id"]
            agent = agent_map.get(aid, {"id": aid, "archetype": dlv["archetype"], "genome": {}})
            genome = agent.get("genome") or {}
            meta = manifest.get(dlv["id"]) or {}
            brand_slug = meta.get("brand") or infer_brand_for_agent(agent, genome)
            if brand_slug not in BRANDS:
                brand_slug = "scope-guard"

            # Keep quant lab cleanly capped at latest 6 digests + interactive Position Size Calculator
            if brand_slug == "trade-edge" and len([p for p in prepared if p["brand"] == "trade-edge"]) >= 6:
                continue

            slug = _slugify(dlv.get("slug") or dlv["title"])
            key = f"{brand_slug}/{slug}"
            if key in seen_brand_slugs:
                slug = f"{slug}-{aid.lower()}"
                key = f"{brand_slug}/{slug}"
            seen_brand_slugs.add(key)

            kind = meta.get("kind") or ("tool" if src_path.suffix.lower() == ".html" else ("guide" if dlv["archetype"] == "CONTENT_AFFILIATE" else "product"))
            prepared.append({
                "dlv": dlv,
                "src": src_path,
                "agent": agent,
                "genome": genome,
                "meta": meta,
                "brand": brand_slug,
                "slug": slug,
                "kind": kind,
                "rel": f"{brand_slug}/{slug}.html",
            })

        # Add TradeEdge Quant interactive Position Size Calculator so /trade-edge/ also has a working flagship tool!
        quant_agents = [a for a in agent_map.values() if a["status"] == "ACTIVE" and a["archetype"] in ("QUANT_MOMENTUM", "QUANT_MEAN_REV")]
        lead_quant = quant_agents[0]["id"] if quant_agents else "AGT-041"
        te_tool_slug = "crypto-position-size-risk-reward-calculator"
        te_tool_title = "Crypto Position Size & Risk/Reward Calculator"
        te_tool_entry = {
            "dlv": {"id": "TE-TOOL-01", "agent_id": lead_quant, "title": te_tool_title, "price_usd": 12.0, "created_at": now},
            "src": None,
            "agent": agent_map.get(lead_quant, {"id": lead_quant}),
            "genome": {},
            "meta": {
                "brand": "trade-edge",
                "kind": "tool",
                "title": te_tool_title,
                "target_buyer": "Systematic crypto traders sizing spot & futures entries with strict 1%–2% risk caps",
                "pain_point": "Guessing position size off gut feel or ignoring fee/slippage drag causes single stop-outs to wipe out weeks of disciplined gains.",
                "steps": [
                    {"title": "Enter Equity & Max Risk %", "description": "Lock your hard stop-loss dollar cap (typically 1%–2% of total account equity)."},
                    {"title": "Set Entry, Stop & Target", "description": "Add exact invalidation stop-loss, profit target, and round-trip exchange fee + slippage %."},
                    {"title": "Copy Verified Order Ticket", "description": "Read exact unit quantity, effective leverage, net Risk:Reward ratio, and minimum break-even win rate."},
                ],
                "faq": [
                    {"q": "Is this live trading or financial advice?", "a": "No. TradeEdge Quant publishes educational risk-math utilities and paper-trading research simulations only."},
                    {"q": "Why include round-trip fee and slippage %?", "a": "Tight stops magnify exchange taker fees and slippage; factoring 0.12% round-trip friction prevents underestimating true risk."},
                ],
            },
            "brand": "trade-edge",
            "slug": te_tool_slug,
            "kind": "tool",
            "rel": f"trade-edge/{te_tool_slug}.html",
            "inline_widget": get_tool_widget_html(te_tool_title),
        }
        prepared.insert(0, te_tool_entry)

        # Group by brand for cross-linking within the SAME brand ONLY
        for item in prepared:
            brand_items[item["brand"]].append(item)

        # Pass 2: Render every single product / tool / guide page inside its own independent brand microsite
        for item in prepared:
            brand_slug = item["brand"]
            brand = BRANDS[brand_slug]
            dlv = item["dlv"]
            aid = dlv["agent_id"]
            title = dlv["title"]
            slug = item["slug"]
            kind = item["kind"]
            meta = item["meta"]
            price = float(dlv.get("price_usd") or 19.0)
            rel_path = item["rel"]
            full_url = f"{base_url}/{rel_path}"

            target_buyer = meta.get("target_buyer") or brand["audience"]
            pain_point = meta.get("pain_point") or brand["tagline"]
            steps = meta.get("steps") or []
            samples = meta.get("sample_prompts_or_inputs") or []
            faqs = meta.get("faq") or []

            is_tool = kind == "tool"
            badge_text = "FREE INTERACTIVE CALCULATOR" if is_tool else ("DIGITAL TOOLKIT • .ZIP" if kind == "product" else "2026 OPERATOR PLAYBOOK")
            primary_cta_href = "#workspace" if is_tool else "#preview"
            primary_cta_label = "Use Calculator Free ↓" if is_tool else "Look Inside .ZIP Kit ↓"

            # Hero Split Section (LCP hero image with fetchpriority="high")
            hero_html = f"""
            <section class="hero-split">
              <div>
                <span class="badge">{_esc(badge_text)}</span>
                <h1>{_esc(title)}</h1>
                <p class="hero-sub">{_esc(pain_point)}</p>
                <div class="trust-row">
                  <span>✓ Built for {_esc(target_buyer[:68])}</span>
                  <span>✓ Zero Signup</span>
                  <span>✓ 2026 Edition</span>
                </div>
                <div class="cta-row">
                  <a class="btn btn-primary" href="{primary_cta_href}">{primary_cta_label}</a>
                  <a class="btn" href="#checkout">{'Support / Pro Pack ($' + str(int(round(price))) + ')' if is_tool else 'Get Full Access ($' + str(int(round(price))) + ')'}</a>
                </div>
              </div>
              <figure class="hero-frame" style="margin:0">
                <img src="../img/{_esc(brand['hero_image'])}" alt="{_esc(brand['name'])} interface showcase" width="1280" height="720" fetchpriority="high" decoding="async">
                <figcaption class="hero-caption">
                  <span>{_esc(brand['name'])}</span>
                  <span>{'100% Browser-Local • Instant Math' if is_tool else 'Instant .ZIP + CSV Templates'}</span>
                </figcaption>
              </figure>
            </section>"""

            dl_rel = ""
            main_stage_html = ""
            editorial_html = ""

            if is_tool:
                widget = item.get("inline_widget")
                if not widget and item["src"] is not None:
                    raw_html = item["src"].read_text(encoding="utf-8", errors="replace")
                    widget = _extract_inline_widget(raw_html)
                    if not widget:
                        embed_name = f"{slug}-app.html"
                        (PUBLIC_SITE_DIR / brand_slug / embed_name).write_text(raw_html, encoding="utf-8")
                        widget = f'<iframe class="ai-frame" src="{_esc(embed_name)}" title="{_esc(title)}" sandbox="allow-scripts allow-same-origin"></iframe>'
                main_stage_html = f"""
                <section id="workspace" class="stage-card" aria-label="Interactive calculator workspace">
                  <div class="stage-head">
                    <h2>⚡ Live Interactive Workspace</h2>
                    <span class="muted" style="font-size:.82rem">Runs 100% locally in your browser • Zero data sent to servers</span>
                  </div>
                  {widget or ''}
                </section>"""
            else:
                md_text = item["src"].read_text(encoding="utf-8", errors="replace") if item["src"] else ""
                zip_path = _build_downloadable_zip(slug, title, md_text, samples, steps)
                dl_rel = f"../downloads/{zip_path.name}"
                main_stage_html = _look_inside_tabs_html(title, slug, samples, steps)
                editorial_html = f"""
                <section class="section">
                  <div class="sec-head"><h2>Complete Edition Preview</h2><span class="muted" style="font-size:.86rem">Included inside the downloadable .ZIP kit</span></div>
                  <article class="editorial">{_md_to_clean_html(md_text)}</article>
                </section>"""
                if dlv["id"] != "TE-TOOL-01":
                    conn.execute("UPDATE deliverables SET download_path=? WHERE id=?", (str(zip_path), dlv["id"]))

            # Related items strictly within the SAME brand microsite
            siblings = [s for s in brand_items[brand_slug] if s["slug"] != slug][:3]
            related_html = ""
            if siblings:
                rcards = []
                for sb in siblings:
                    sb_kind = "Calculator" if sb["kind"] == "tool" else ("Toolkit .ZIP" if sb["kind"] == "product" else "Playbook")
                    sb_desc = (sb["meta"].get("pain_point") or sb["meta"].get("niche") or brand["tagline"])[:135]
                    rcards.append(f"""
                    <article class="p-card">
                      <div class="p-card-top">
                        <span class="badge">{sb_kind}</span>
                        <span class="price-pill">${float(sb['dlv'].get('price_usd') or 19):.0f}</span>
                      </div>
                      <h3><a href="{_esc(sb['slug'])}.html">{_esc(sb['dlv']['title'])}</a></h3>
                      <p>{_esc(sb_desc)}</p>
                      <a class="btn" href="{_esc(sb['slug'])}.html">Open →</a>
                    </article>""")
                related_html = f"""
                <section class="section">
                  <div class="sec-head">
                    <h2>More from {_esc(brand['name'])}</h2>
                    <a href="index.html">View all ({len(brand_items[brand_slug])}) →</a>
                  </div>
                  <div class="cards-grid">{"".join(rcards)}</div>
                </section>"""

            page_body = (
                hero_html
                + main_stage_html
                + _steps_section_html(steps)
                + _unified_checkout_html(secrets, brand, aid, title, price, dl_rel, is_tool=is_tool, gumroad_live_products=gumroad_live_products)
                + editorial_html
                + _faq_section_html(faqs)
                + related_html
            )

            # Structured JSON-LD (SoftwareApplication / Product + FAQPage)
            ld_list: list[dict[str, Any]] = [
                {
                    "@context": "https://schema.org",
                    "@type": "WebApplication" if is_tool else "Product",
                    "name": title,
                    "description": pain_point,
                    "brand": {"@type": "Brand", "name": brand["name"]},
                    "offers": {"@type": "Offer", "price": "0" if is_tool else f"{price:.2f}", "priceCurrency": "USD"},
                }
            ]
            if faqs:
                ld_list.append({
                    "@context": "https://schema.org",
                    "@type": "FAQPage",
                    "mainEntity": [
                        {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
                        for f in faqs
                    ],
                })

            out_file = PUBLIC_SITE_DIR / brand_slug / f"{slug}.html"
            out_file.write_text(
                _brand_shell(brand, title, pain_point[:155], page_body, secrets, aid, base_url, current_nav="tools" if is_tool else "kits", json_ld=ld_list),
                encoding="utf-8",
            )

            if dlv["id"] != "TE-TOOL-01":
                conn.execute("UPDATE deliverables SET public_url=?, slug=?, status='PUBLISHED' WHERE id=?", (full_url, slug, dlv["id"]))
            agent_page_counts[aid] = agent_page_counts.get(aid, 0) + 1
            all_urls.append(rel_path)
            rss_items.append({"title": f"[{brand['name']}] {title}", "link": full_url, "desc": pain_point[:180]})

        # Pass 3: Build all 6 Independent Brand Microsite Homepages (`/<brand>/index.html`)
        for bslug, brand in BRANDS.items():
            items = brand_items[bslug]
            b_tools = [x for x in items if x["kind"] == "tool"]
            b_kits = [x for x in items if x["kind"] != "tool"]

            def _cards_for(lst: list[dict[str, Any]]) -> str:
                out = []
                for it in lst:
                    k_lbl = "FREE CALCULATOR" if it["kind"] == "tool" else ("TOOLKIT .ZIP" if it["kind"] == "product" else "2026 PLAYBOOK")
                    pr = float(it["dlv"].get("price_usd") or 19)
                    desc = (it["meta"].get("pain_point") or it["meta"].get("niche") or brand["tagline"])[:155]
                    cta = "Launch Calculator →" if it["kind"] == "tool" else "Preview & Download →"
                    out.append(f"""
                    <article class="p-card">
                      <div class="p-card-top">
                        <span class="badge">{k_lbl}</span>
                        <span class="price-pill">{'Free / $' + str(int(round(pr))) + ' Pro' if it['kind']=='tool' else '$' + str(int(round(pr))) + ' USD'}</span>
                      </div>
                      <h3><a href="{_esc(it['slug'])}.html">{_esc(it['dlv']['title'])}</a></h3>
                      <p>{_esc(desc)}</p>
                      <a class="btn {'btn-primary' if it['kind']=='tool' else ''}" href="{_esc(it['slug'])}.html">{cta}</a>
                    </article>""")
                return "".join(out)

            b_home_body = f"""
            <section class="hero-split">
              <div>
                <span class="badge">{_esc(brand['name'])} • 2026 SUITE</span>
                <h1>{_esc(brand['tagline'])}</h1>
                <p class="hero-sub">Purpose-built browser calculators, copy-paste playbooks, and unit-economics kits engineered for {_esc(brand['audience'])}.</p>
                <div class="trust-row">
                  <span>✓ {len(b_tools)} Free Calculators</span>
                  <span>✓ {len(b_kits)} Complete .ZIP Kits</span>
                  <span>✓ PayPal + Card + USDT</span>
                </div>
                <div class="cta-row">
                  <a class="btn btn-primary" href="#tools">Explore Calculators ({len(b_tools)})</a>
                  <a class="btn" href="#kits">Browse Kits &amp; Playbooks ({len(b_kits)})</a>
                </div>
              </div>
              <figure class="hero-frame" style="margin:0">
                <img src="../img/{_esc(brand['hero_image'])}" alt="{_esc(brand['name'])} studio workspace preview" width="1280" height="720" fetchpriority="high" decoding="async">
                <figcaption class="hero-caption">
                  <span>{_esc(brand['name'])}</span>
                  <span>{len(items)} Researched 2026 Resources</span>
                </figcaption>
              </figure>
            </section>
            {'<section id="tools" class="section"><div class="sec-head"><h2>Interactive Browser Calculators (' + str(len(b_tools)) + ')</h2><span class="muted">100% browser-local • Zero signup</span></div><div class="cards-grid">' + _cards_for(b_tools) + '</div></section>' if b_tools else ''}
            {'<section id="kits" class="section"><div class="sec-head"><h2>Digital Toolkits &amp; 2026 Playbooks (' + str(len(b_kits)) + ')</h2><span class="muted">Instant .ZIP delivery with templates &amp; checklists</span></div><div class="cards-grid">' + _cards_for(b_kits) + '</div></section>' if b_kits else ''}
            {_unified_checkout_html(secrets, brand, f'BRAND-{bslug.upper()}', f"{brand['name']} All-Access Complete Suite", 49.0, is_tool=False, gumroad_live_products=gumroad_live_products)}"""

            (PUBLIC_SITE_DIR / bslug / "index.html").write_text(
                _brand_shell(brand, brand["tagline"], brand["tagline"], b_home_body, secrets, f"BRAND-{bslug.upper()}", base_url, current_nav="home"),
                encoding="utf-8",
            )
            all_urls.append(f"{bslug}/index.html")

        # Update published_pages_count per agent
        conn.execute("UPDATE agents SET published_pages_count = 0")
        for aid, cnt in agent_page_counts.items():
            conn.execute("UPDATE agents SET published_pages_count = ? WHERE id = ?", (cnt, aid))

        # Export Multi-Channel Marketing Feed JSON
        mkt_items = []
        mkt_dir = ARTIFACTS_DIR / "marketing"
        if mkt_dir.is_dir():
            for mf in sorted(mkt_dir.glob("*.json"), reverse=True)[:50]:
                try:
                    mkt_items.append(json.loads(mf.read_text(encoding="utf-8")))
                except Exception:
                    pass
        (PUBLIC_SITE_DIR / "marketing_feed.json").write_text(
            json.dumps({"updated_at": now, "total_campaigns": len(mkt_items), "campaigns": mkt_items}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        # Pass 4: Clean Minimalist Studio Collective Directory (`public_site/index.html`)
        brand_cards = []
        for bslug in BUSINESS_BRAND_ORDER + ["trade-edge"]:
            b = BRANDS[bslug]
            cnt = len(brand_items[bslug])
            t_cnt = len([x for x in brand_items[bslug] if x["kind"] == "tool"])
            k_cnt = cnt - t_cnt
            note = "Isolated Virtual Quant Lab" if bslug == "trade-edge" else f"{t_cnt} Free Calculators • {k_cnt} Kits & Guides"
            brand_cards.append(f"""
            <article class="b-card">
              <a class="b-thumb" href="{bslug}/index.html">
                <img src="img/{_esc(b['hero_image'])}" alt="{_esc(b['name'])} preview" width="640" height="360" loading="lazy" decoding="async">
              </a>
              <div class="b-body">
                <span class="b-pill" style="background:{b['accent_soft']};color:{b['badge_text']}">{_esc(note)}</span>
                <h2><a href="{bslug}/index.html">{_esc(b['name'])}</a></h2>
                <p>{_esc(b['tagline'])}</p>
                <div class="b-foot">
                  <span class="b-aud">{_esc(b['audience'][:58])}</span>
                  <a class="b-cta" style="background:{b['accent']}" href="{bslug}/index.html">Visit Brand →</a>
                </div>
              </div>
            </article>""")

        root_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Independent Micro-Tool &amp; Playbook Brands — 2026 Studio Collective</title>
  <meta name="description" content="Six focused independent software & playbook brands built for freelancers, small agencies, Etsy & Shopify makers, AI engineers, creators, and quant risk analysts.">
  <meta property="og:image" content="{_esc(base_url)}/img/scope-guard-hero.jpg">
  <style>
    :root{{--bg:#f8fafc;--surface:#ffffff;--ink:#0f172a;--muted:#475569;--border:#e2e8f0;--accent:#0f172a}}
    *{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.6}}
    a{{text-decoration:none;color:inherit}}
    .top{{background:rgba(255,255,255,.9);backdrop-filter:blur(10px);border-bottom:1px solid var(--border);position:sticky;top:0;z-index:20}}
    .top-in{{max-width:1180px;margin:0 auto;padding:.9rem 1.25rem;display:flex;align-items:center;justify-content:space-between;gap:1rem}}
    .logo{{font-weight:800;font-size:1.05rem;letter-spacing:-.02em}}
    .wrap{{max-width:1180px;margin:0 auto;padding:2.5rem 1.25rem 4.5rem}}
    .hero{{max-width:740px;margin-bottom:2.5rem}}
    .hero h1{{margin:.5rem 0 .7rem;font-size:clamp(1.9rem,3.8vw,2.9rem);line-height:1.12;letter-spacing:-.035em}}
    .hero p{{margin:0;font-size:1.08rem;color:var(--muted)}}
    .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:1.5rem}}
    .b-card{{background:var(--surface);border:1px solid var(--border);border-radius:18px;overflow:hidden;box-shadow:0 6px 24px rgba(15,23,42,.05);display:flex;flex-direction:column;transition:transform .16s,box-shadow .16s}}
    .b-card:hover{{transform:translateY(-3px);box-shadow:0 16px 38px rgba(15,23,42,.1)}}
    .b-thumb img{{width:100%;aspect-ratio:16/9;object-fit:cover;display:block}}
    .b-body{{padding:1.35rem;display:flex;flex-direction:column;gap:.6rem;flex:1}}
    .b-pill{{display:inline-block;align-self:flex-start;padding:.24rem .68rem;border-radius:999px;font-size:.73rem;font-weight:700}}
    .b-body h2{{margin:.1rem 0 0;font-size:1.25rem;letter-spacing:-.02em}}
    .b-body p{{margin:0;color:var(--muted);font-size:.92rem;flex:1}}
    .b-foot{{display:flex;align-items:center;justify-content:space-between;gap:.75rem;margin-top:.65rem;padding-top:.85rem;border-top:1px solid var(--border)}}
    .b-aud{{font-size:.78rem;color:var(--muted)}}
    .b-cta{{color:#fff;font-weight:700;font-size:.82rem;padding:.52rem .95rem;border-radius:9px;white-space:nowrap}}
    footer{{border-top:1px solid var(--border);padding:2rem 1.25rem;text-align:center;color:var(--muted);font-size:.82rem}}
  </style>
</head>
<body>
  <header class="top">
    <div class="top-in">
      <a class="logo" href="index.html">Studio Collective • 6 Independent Verticals</a>
      <a href="dashboard/index.html" style="font-size:.85rem;font-weight:600;color:var(--muted)">Owner Telemetry →</a>
    </div>
  </header>
  <main class="wrap">
    <section class="hero">
      <span style="display:inline-block;padding:.25rem .7rem;border-radius:999px;background:#e2e8f0;font-size:.75rem;font-weight:700;letter-spacing:.04em">2026 INDEPENDENT PRODUCT BRANDS</span>
      <h1>Focused Calculators &amp; Playbooks — Built One Niche at a Time.</h1>
      <p>Six standalone destinations, each designed specifically for its audience with zero-signup browser tools, verified 2026 formulas, and downloadable operational kits.</p>
    </section>
    <section class="grid">{"".join(brand_cards)}</section>
  </main>
  <footer>Global Checkout: PayPal USD • Gumroad Card/Apple Pay • Ko-fi • USDT (Solana / Aptos / ERC-20) • Updated {now[:10]}</footer>
</body>
</html>
"""
        (PUBLIC_SITE_DIR / "index.html").write_text(root_html, encoding="utf-8")

        # Pass 5: 1-LINK OWNER COMMAND CENTER DASHBOARD (`public_site/dashboard/index.html`) — FULL 50/50 AGENTS!
        from datetime import timedelta
        cycles = rows_to_dicts(conn.execute("SELECT * FROM weekly_cycles ORDER BY week_number DESC LIMIT 12").fetchall())
        real_t = conn.execute("SELECT COALESCE(SUM(gross_usd),0) AS g, COALESCE(SUM(reinvest_usd),0) AS r, COALESCE(SUM(owner_usd),0) AS o FROM treasury_ledger WHERE ledger_type='REAL'").fetchone()
        tot_tr = conn.execute("SELECT COALESCE(SUM(total_traffic),0) AS t, COALESCE(SUM(total_orders),0) AS o FROM agents").fetchone()
        biz_agents = rows_to_dicts(
            conn.execute(
                """
                SELECT id, codename, archetype, generation, weeks_survived, weekly_traffic, weekly_orders,
                       weekly_real_usd, total_real_usd, reproduction_index, published_pages_count, genome_json
                FROM agents WHERE status='ACTIVE' AND archetype NOT IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')
                ORDER BY weekly_fitness_usd DESC, weekly_real_usd DESC, id ASC
                """
            ).fetchall()
        )
        quant_agents_list = rows_to_dicts(
            conn.execute(
                """
                SELECT id, codename, archetype, generation, weekly_paper_usd, total_paper_usd,
                       weeks_survived, reproduction_index, genome_json
                FROM agents WHERE status='ACTIVE' AND archetype IN ('QUANT_MOMENTUM','QUANT_MEAN_REV')
                ORDER BY weekly_paper_usd DESC, total_paper_usd DESC, id ASC
                """
            ).fetchall()
        )
        recent_logs = rows_to_dicts(
            conn.execute("SELECT provider, target_ref, status, detail, created_at FROM publish_logs ORDER BY id DESC LIMIT 20").fetchall()
        )
        recent_dirs = rows_to_dicts(
            conn.execute("SELECT id, category, command_text, status, created_at FROM owner_directives ORDER BY id DESC LIMIT 6").fetchall()
        )
        # Count marketing angles shipped per deliverable
        mkt_counts: dict[str, int] = {}
        for pr in conn.execute("SELECT target_ref FROM publish_logs WHERE provider IN ('DEVTO','HASHNODE','PINTEREST','BLUESKY','TELEGRAM_CHANNEL') AND status='OK'").fetchall():
            base_ref = str(pr["target_ref"]).split(":")[0]
            mkt_counts[base_ref] = mkt_counts.get(base_ref, 0) + 1

        # Compute full Quant Trading telemetry (Capital, Equity, Entry, TP/SL $, Weekly/30d/Total Trades, Win Rate, Evaluation)
        cap_per_quant = float(cfg.paper_notional_per_quant_agent_usd or 650.0)
        cutoff_30d = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        quant_stats: dict[str, dict[str, Any]] = {}
        total_quant_trades_all = 0
        for qa in quant_agents_list:
            aid = qa["id"]
            qg = qa.get("genome") or {}
            logs = rows_to_dicts(
                conn.execute("SELECT week_number, paper_usd, action_summary, metrics_json, created_at FROM agent_daily_logs WHERE agent_id=? ORDER BY id DESC", (aid,)).fetchall()
            )
            wk_trades = mo_trades = tot_trades = wins = 0
            last_entry = 0.0
            last_dir = 0
            last_pair = str(qg.get("asset_pair", "BTCUSDT"))
            last_rsi = 50.0
            for lg in logs:
                try:
                    mj = json.loads(lg.get("metrics_json") or "{}")
                except Exception:
                    mj = {}
                d = int(mj.get("direction") or 0)
                if d != 0:
                    tot_trades += 1
                    if int(lg.get("week_number") or 0) == current_week:
                        wk_trades += 1
                    if str(lg.get("created_at") or "") >= cutoff_30d:
                        mo_trades += 1
                    if float(lg.get("paper_usd") or 0.0) > 0:
                        wins += 1
            if logs:
                try:
                    lm = json.loads(logs[0].get("metrics_json") or "{}")
                    last_entry = float(lm.get("price") or 0.0)
                    last_dir = int(lm.get("direction") or 0)
                    last_pair = str(lm.get("pair") or last_pair)
                    last_rsi = float(lm.get("rsi_14") or 50.0)
                except Exception:
                    pass
            sl_pct = float(qg.get("stop_loss_pct") or 2.5)
            tp_pct = float(qg.get("take_profit_pct") or 6.0)
            if last_entry > 0 and last_dir != 0:
                tp_price = last_entry * (1 + tp_pct / 100.0) if last_dir > 0 else last_entry * (1 - tp_pct / 100.0)
                sl_price = last_entry * (1 - sl_pct / 100.0) if last_dir > 0 else last_entry * (1 + sl_pct / 100.0)
            else:
                tp_price = sl_price = 0.0
            win_rate = round((wins / tot_trades) * 100.0, 1) if tot_trades > 0 else 0.0
            equity = round(cap_per_quant + float(qa["total_paper_usd"] or 0.0), 2)
            roi_pct = round(((equity - cap_per_quant) / cap_per_quant) * 100.0, 2)
            total_quant_trades_all += tot_trades
            quant_stats[aid] = {
                "capital": cap_per_quant, "equity": equity, "roi_pct": roi_pct,
                "pair": last_pair, "dir": last_dir, "entry": last_entry,
                "tp_price": tp_price, "sl_price": sl_price, "sl_pct": sl_pct, "tp_pct": tp_pct,
                "rr": round(tp_pct / max(0.1, sl_pct), 2), "lookback": int(float(qg.get("lookback_hours") or 24)),
                "wk_trades": wk_trades, "mo_trades": mo_trades, "tot_trades": tot_trades, "win_rate": win_rate, "rsi": last_rsi,
            }

        quant_cnt = len(quant_agents_list)
        quant_total_cap = round(cap_per_quant * quant_cnt, 2)
        quant_total_eq = round(sum(quant_stats[q["id"]]["equity"] for q in quant_agents_list), 2)
        quant_week_pnl = round(sum(float(q["weekly_paper_usd"] or 0.0) for q in quant_agents_list), 2)
        quant_total_roi = round(((quant_total_eq - quant_total_cap) / max(1.0, quant_total_cap)) * 100.0, 2)

        v4_cnt = conn.execute("SELECT COUNT(*) AS c FROM deliverables WHERE status != 'ARCHIVED_PIVOT' AND (id LIKE 'V4-%' OR id LIKE 'AI-%')").fetchone()["c"]
        gr_live_cnt = len(gumroad_live_products)
        bonus_slots = int(math.floor(max(0.0, float(real_t["r"])) / cfg.usd_per_new_agent))
        target_biz = min(cfg.max_population_size - cfg.trading_sandbox_population, cfg.base_business_population + bonus_slots)
        start_dt = datetime.strptime(phase0_start, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        p0_day = min(cfg.phase0_duration_days, max(1, (datetime.now(timezone.utc) - start_dt).days + 1))

        agent_dlv_map: dict[str, dict[str, Any]] = {}
        for it in prepared:
            aid = it["dlv"]["agent_id"]
            if aid not in agent_dlv_map:
                agent_dlv_map[aid] = it

        standalone_repos = [
            ("etsy-2026-profit-offsite-ads-calculator", "MakerMargin • Etsy 2026 Profit & Offsite Ads"),
            ("ai-agent-token-cache-calculator", "DevPilot • AI Agent Multi-Turn Token & Cache"),
            ("freelance-scope-creep-change-order-tool", "ScopeGuard • Freelance Scope Creep & Change Order"),
            ("webhook-hmac-backoff-dst-cron-debugger", "DevPilot • Webhook HMAC + Backoff + DST Cron"),
            ("fastmcp-python-production-starter", "DevPilot • Python FastMCP Production Starter"),
        ]

        snap_data = {
            "updated_at": now,
            "version": "v6-one-link-command-center",
            "current_week": current_week,
            "phase0_day": p0_day,
            "total_active_agents": len(biz_agents) + quant_cnt,
            "business_agents_active": len(biz_agents),
            "business_agents_target": target_biz,
            "trading_sandbox_agents": quant_cnt,
            "trading_capital_usd": quant_total_cap,
            "trading_equity_usd": quant_total_eq,
            "trading_weekly_virtual_pnl_usd": quant_week_pnl,
            "trading_total_trades": total_quant_trades_all,
            "ai_products_created": v4_cnt,
            "gumroad_live_products": gr_live_cnt,
            "cull_ratio": cfg.cull_ratio,
            "elite_clone_ratio": cfg.elite_clone_ratio,
            "real_revenue_weight": cfg.real_revenue_weight,
            "real_gross_usd": round(float(real_t["g"]), 2),
            "real_reinvest_70_usd": round(float(real_t["r"]), 2),
            "real_owner_30_usd": round(float(real_t["o"]), 2),
            "total_traffic": int(tot_tr["t"] or 0),
            "total_orders": int(tot_tr["o"] or 0),
            "published_urls": len(all_urls) + 2,
            "weekly_cycles": cycles,
        }
        (PUBLIC_SITE_DIR / "dashboard" / "data.json").write_text(json.dumps(snap_data, indent=2, ensure_ascii=False), encoding="utf-8")

        repo_pills = "".join(
            f'<div class="d-repo"><strong>{_esc(lbl)}</strong>'
            f'<div style="display:flex;gap:.55rem;flex-wrap:wrap;font-size:.76rem;margin-top:.25rem">'
            f'<a href="https://github.com/kindang01/{slug}" target="_blank" rel="noopener">GitHub Repo ↗</a>'
            f'<a href="https://kindang01.github.io/{slug}/" target="_blank" rel="noopener" style="color:var(--ok)">URL Độc Lập ↗</a>'
            f'</div></div>'
            for slug, lbl in standalone_repos
        )
        brand_pills = "".join(
            f'<a class="d-brand" href="../{bslug}/index.html"><strong>{_esc(BRANDS[bslug]["name"])}</strong><span>{len(brand_items[bslug])} trang Live →</span></a>'
            for bslug in BUSINESS_BRAND_ORDER + ["trade-edge"]
        )

        # Fix Day-1 false death-row bug: check if business division has ANY real revenue or traffic differentiation yet!
        any_biz_signal = any((float(a["weekly_real_usd"] or 0) > 0 or int(a["weekly_traffic"] or 0) > 0 or int(a["weekly_orders"] or 0) > 0) for a in biz_agents)
        all40_rows = []
        biz_n = len(biz_agents)
        biz_elite_cut = max(2, int(round(biz_n * cfg.elite_clone_ratio)))
        biz_keep_cut = max(biz_elite_cut, biz_n - int(round(biz_n * cfg.cull_ratio)))
        for idx, a in enumerate(biz_agents, 1):
            g = a.get("genome") or {}
            bslug = g.get("brand_slug") or infer_brand_for_agent(a, g)
            bname = BRANDS.get(bslug, {}).get("name", bslug)
            it = agent_dlv_map.get(a["id"])
            dlv_id = it["dlv"]["id"] if it else ""
            prod_cell = (
                f'<a href="../{_esc(it["rel"])}" target="_blank">{_esc(it["dlv"]["title"])}</a>'
                if it
                else _esc(g.get("ai_last_product") or "Đang tạo...")
            )
            fit = get_channel_fit_for_item(bslug, it["dlv"]["title"] if it else "", g.get("ai_niche", ""))
            chan_cell = f'<span style="font-size:.75rem;color:var(--muted)"><strong>{_esc(", ".join(fit["target_platforms"][:2]))}</strong><br>{_esc(", ".join(fit["exact_communities"][:2]))}</span>'
            mkt_sent = mkt_counts.get(dlv_id, 0)
            if not any_biz_signal and current_week == 1:
                zone_badge = f'<span class="st st-test">THỬ VIỆC NGÀY {p0_day}/14</span>'
            elif idx <= biz_elite_cut:
                zone_badge = '<span class="st st-win">TOP 20% NHÂN BẢN</span>'
            elif idx <= biz_keep_cut:
                zone_badge = '<span class="st st-test">AN TOÀN (SỐNG)</span>'
            else:
                zone_badge = '<span class="st st-risk">DỰ BÁO CULL THỨ 2</span>'
            all40_rows.append(
                f"<tr><td><strong>#{idx} {_esc(a['id'])}</strong></td><td>{_esc(bname)}</td><td>{prod_cell}</td>"
                f"<td>{chan_cell}</td><td><strong>{mkt_sent}/4 góc</strong></td><td>{zone_badge}</td>"
                f"<td>{a['weekly_traffic']} / {a['weekly_orders']}</td><td><strong>${a['weekly_real_usd']:.2f}</strong></td></tr>"
            )

        # Full Quant Telemetry Rows (10/10 Virtual Trading Lab Agents)
        quant10_rows = []
        q_keep_cut = max(2, quant_cnt - int(round(quant_cnt * cfg.cull_ratio)))
        for idx, q in enumerate(quant_agents_list, 1):
            st = quant_stats[q["id"]]
            wpnl = float(q["weekly_paper_usd"] or 0.0)
            tpnl = float(q["total_paper_usd"] or 0.0)
            strat_label = "Momentum (EMA/Breakout)" if q["archetype"] == "QUANT_MOMENTUM" else "Mean-Rev (RSI/Z-Score)"
            dir_badge = '<span class="st st-win">LONG</span>' if st["dir"] > 0 else ('<span class="st st-risk">SHORT</span>' if st["dir"] < 0 else '<span class="st st-test">HOLD</span>')
            entry_txt = f'${st["entry"]:,.2f}' if st["entry"] > 0 else "Chờ giá"
            tpsl_txt = (
                f'TP ${st["tp_price"]:,.2f} (+{st["tp_pct"]:.1f}%)<br>SL ${st["sl_price"]:,.2f} (-{st["sl_pct"]:.1f}%) • R:R 1:{st["rr"]}'
                if st["tp_price"] > 0
                else f'TP +{st["tp_pct"]:.1f}% / SL -{st["sl_pct"]:.1f}% (Hold)'
            )
            if wpnl >= 10 and st["win_rate"] >= 50:
                eval_badge = '<span class="st st-win">TỐT — ĐẠT CHUẨN</span>'
            elif wpnl >= 0:
                eval_badge = '<span class="st st-test">TRUNG BÌNH</span>'
            else:
                eval_badge = '<span class="st st-risk">YẾU — LỖ</span>'
            if idx <= 2:
                zone = '<span class="st st-win">TOP 20% NHÂN BẢN</span>'
            elif idx <= q_keep_cut:
                zone = '<span class="st st-test">SỐNG SÓT</span>'
            else:
                zone = '<span class="st st-risk">DỰ BÁO CULL THỨ 2</span>'
            pnl_cls = "color:#34d399;font-weight:800" if wpnl >= 0 else "color:#fb7185;font-weight:800"
            quant10_rows.append(
                f"<tr><td><strong>#{idx} {_esc(q['id'])}</strong></td>"
                f"<td><strong>${st['equity']:,.2f}</strong><br><small style='color:var(--muted)'>Vốn ${st['capital']:.0f} ({st['roi_pct']:+.1f}%)</small></td>"
                f"<td>{_esc(strat_label)}<br><small style='color:var(--muted)'>Lookback {st['lookback']}h • RSI {st['rsi']:.0f}</small></td>"
                f"<td>{dir_badge} <code>{_esc(st['pair'])}</code><br><small>Entry: <strong>{entry_txt}</strong></small></td>"
                f"<td style='font-size:.76rem'>{tpsl_txt}</td>"
                f"<td><strong>{st['wk_trades']} / {st['mo_trades']} / {st['tot_trades']}</strong><br><small style='color:var(--muted)'>Win: {st['win_rate']:.0f}%</small></td>"
                f"<td style='{pnl_cls}'>{wpnl:+.2f}$<br><small style='color:var(--muted)'>Tổng {tpnl:+.2f}$</small></td>"
                f"<td>{eval_badge}<br>{zone}</td></tr>"
            )

        activity_rows = "".join(
            f"<tr><td style='white-space:nowrap;font-size:.76rem;color:var(--muted)'>{_esc(str(lg['created_at'])[:19].replace('T',' '))}</td>"
            f"<td><code>{_esc(lg['provider'])}</code></td><td>{_esc(lg['target_ref'])}</td>"
            f"<td><span class='st {'st-win' if lg['status']=='OK' else 'st-risk'}'>{_esc(lg['status'])}</span></td>"
            f"<td style='font-size:.78rem;color:var(--muted)'>{_esc(str(lg['detail'])[:120])}</td></tr>"
            for lg in recent_logs
        ) or "<tr><td colspan='5'>Chưa có nhật ký</td></tr>"

        dir_rows = "".join(
            f"<li><strong>[#{d['id']} • {_esc(d['category'])} • {_esc(d['status'])}]</strong> {_esc(d['command_text'])}</li>"
            for d in recent_dirs
        ) or "<li>Chưa có mệnh lệnh nào.</li>"

        cycle_rows = "".join(
            f"<tr><td>W{c['week_number']}</td><td><strong>${c['total_real_usd']:.2f}</strong></td><td>{c.get('total_traffic',0)}</td><td>{c.get('total_orders',0)}</td><td>${c['reinvest_70_real_usd']:.2f} / ${c['owner_30_real_usd']:.2f}</td><td>-{c['killed_count']} / +{c['spawned_count']} → {c['active_after_count']}</td><td>{_esc(c['winning_archetype'])}</td></tr>"
            for c in cycles
        ) or "<tr><td colspan='7'>Chưa chốt tuần nào (Đợt thanh lọc đầu tiên: Thứ 2 lúc 09:00 giờ VN)</td></tr>"

        gr_note = (
            f"Gumroad: {gr_live_cnt} SP thật đang bán"
            if gr_live_cnt > 0
            else "Gumroad: 0 SP (đã tự ẩn nút trống — thanh toán thẳng PayPal USD + USDT 3 mạng)"
        )

        dash_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>APEX-50 v6 — Trung Tâm Quản Lý &amp; Điều Khiển Chủ Nhân (1 Link Duy Nhất)</title>
  <style>
    :root{{--bg:#0b101b;--card:#131b2c;--card2:#19243a;--line:#24324c;--ink:#edf2fa;--muted:#94a7c6;--acc:#38bdf8;--ok:#10b981;--warn:#f59e0b;--bad:#f43f5e}}
    *{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.55}}
    a{{color:var(--acc);text-decoration:none}}a:hover{{text-decoration:underline}}
    .wrap{{max-width:1340px;margin:0 auto;padding:1.4rem 1.2rem 4rem}}
    .hero{{background:linear-gradient(135deg,rgba(56,189,248,.14),rgba(16,185,129,.12));border:1px solid rgba(56,189,248,.35);border-radius:16px;padding:1.45rem;margin-bottom:1.25rem}}
    .hero h1{{margin:.3rem 0 .4rem;font-size:clamp(1.35rem,2.5vw,1.95rem)}}
    .kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(235px,1fr));gap:.95rem;margin-bottom:1.25rem}}
    .card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:1.1rem}}
    .card span{{font-size:.73rem;font-weight:700;color:var(--muted);text-transform:uppercase}}.card strong{{display:block;font-size:1.5rem;margin:.2rem 0;color:#fff}}
    .brands-strip{{display:grid;grid-template-columns:repeat(auto-fit,minmax(205px,1fr));gap:.75rem;margin-bottom:1.25rem}}
    .d-brand,.d-repo{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:.82rem .95rem;display:flex;flex-direction:column;gap:.2rem}}
    .d-brand:hover{{border-color:var(--acc);text-decoration:none}}.d-brand strong,.d-repo strong{{color:#fff;font-size:.86rem}}.d-brand span{{font-size:.77rem;color:var(--ok)}}
    .panel{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:1.2rem;margin-bottom:1.25rem;overflow-x:auto}}
    .panel h2{{margin:0 0 .3rem;font-size:1.08rem}}
    .panel-sub{{margin:0 0 .85rem;font-size:.82rem;color:var(--muted)}}
    table{{width:100%;border-collapse:collapse;font-size:.81rem}}
    th,td{{padding:.52rem .58rem;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
    th{{color:var(--muted);font-size:.72rem;text-transform:uppercase;white-space:nowrap}}
    .st{{display:inline-block;padding:.14rem .48rem;border-radius:999px;font-size:.69rem;font-weight:800;white-space:nowrap;margin:1px 0}}
    .st-win{{background:rgba(16,185,129,.18);color:#6ee7b7}}.st-test{{background:rgba(56,189,248,.16);color:#7dd3fc}}.st-risk{{background:rgba(244,63,94,.2);color:#fda4af}}
    .cmd-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:.75rem;margin-bottom:.85rem}}
    .cmd-grid label{{display:flex;flex-direction:column;gap:.3rem;font-size:.78rem;font-weight:700;color:var(--muted)}}
    .cmd-grid input,.cmd-grid select{{background:var(--card2);border:1px solid var(--line);border-radius:9px;color:#fff;padding:.52rem .7rem;font:inherit}}
    .btn{{display:inline-flex;align-items:center;gap:.4rem;padding:.58rem 1.05rem;border-radius:10px;font-weight:800;font-size:.83rem;border:1px solid var(--line);background:var(--card2);color:#fff;cursor:pointer}}
    .btn-go{{background:linear-gradient(135deg,#0284c7,#059669);border-color:transparent}}
    .sched{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:.75rem;margin-bottom:1rem}}
    .sched div{{background:var(--card2);border:1px solid var(--line);border-radius:11px;padding:.75rem .95rem;font-size:.82rem}}
  </style>
</head>
<body>
  <main class="wrap">
    <section class="hero">
      <div style="font-size:.76rem;font-weight:800;color:#6ee7b7">APEX-50 v6 • 1 LINK DUY NHẤT ĐỂ QUẢN LÝ &amp; HIỆU CHỈNH 24/7 • ĐỦ 50/50 AGENT • NGÀY {p0_day}/{cfg.phase0_duration_days}</div>
      <h1>Trung Tâm Chỉ Huy Chủ Nhân 24/7 (40 Agent Kinh Doanh + 10 Agent Trading Ảo)</h1>
      <div style="color:var(--muted);font-size:.84rem">Cập nhật: {now} • {_esc(gr_note)} • <a href="../index.html">Danh mục 6 thương hiệu</a> • <a href="https://dev.to/trung_dang" target="_blank">Kênh Dev.to Live ↗</a> • <a href="https://github.com/kindang01/apex50/actions" target="_blank">Cloud Logs ↗</a></div>
    </section>

    <div class="kpis">
      <div class="card"><span>Tổng Tiền Thật Đã Xác Minh</span><strong>${snap_data['real_gross_usd']:.2f}</strong><small style="color:var(--muted)">Quỹ 70%: ${snap_data['real_reinvest_70_usd']:.2f} • Chủ nhân 30%: ${snap_data['real_owner_30_usd']:.2f}</small></div>
      <div class="card"><span>Tổng Quần Thể (2 Phân Khu)</span><strong>{len(biz_agents)} Kinh Doanh + {quant_cnt} Trading Ảo</strong><small style="color:var(--muted)">+1 Agent KD mỗi $5 Quỹ 70% (mục tiêu {target_biz}, tối đa {cfg.max_population_size})</small></div>
      <div class="card"><span>Quỹ Trading Ảo (10 Con • Giá Thật)</span><strong style="color:{'#34d399' if quant_week_pnl>=0 else '#fb7185'}">${quant_total_eq:,.2f} ({quant_total_roi:+.2f}%)</strong><small style="color:var(--muted)">Vốn gốc ${quant_total_cap:,.0f} • Tuần này: {quant_week_pnl:+.2f}$ • {total_quant_trades_all} lệnh</small></div>
      <div class="card"><span>Phân Phối &amp; Traffic Thật</span><strong>{snap_data['total_traffic']:,} lượt • {snap_data['total_orders']} đơn</strong><small style="color:var(--muted)">5 Repo Độc Lập + Dev.to Auto (4 góc/SP) + IndexNow</small></div>
    </div>

    <section class="panel" style="border-color:rgba(56,189,248,.45)">
      <h2>🎛️ Bảng Điều Khiển Chủ Nhân (Chọn Bằng Tiếng Việt — Không Cần Nhớ Thông Số)</h2>
      <p class="panel-sub">Chọn mức độ bạn muốn hoặc gõ lệnh trực tiếp, hệ thống sẽ tự dịch sang thông số kỹ thuật và áp dụng lên Cloud sau ~20 giây (chỉ nhận lệnh từ tài khoản chủ nhân <code>kindang01</code>).</p>
      <div class="cmd-grid" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr))">
        <label>1. Mỗi Thứ Hai đào thải bao nhiêu con yếu?
          <select id="c-cull">
            <option value="0.4" {'selected' if cfg.cull_ratio <= 0.45 else ''}>Vừa phải — Tắt 40% yếu nhất (16 KD + 4 Trading)</option>
            <option value="0.5" {'selected' if 0.45 < cfg.cull_ratio <= 0.55 else ''}>Khắt khe — Tắt 50% yếu nhất (20 KD + 5 Trading)</option>
            <option value="0.6" {'selected' if 0.55 < cfg.cull_ratio <= 0.68 else ''}>Rất gắt — Tắt 60% yếu nhất (24 KD + 6 Trading)</option>
            <option value="0.75" {'selected' if cfg.cull_ratio > 0.68 else ''}>Tàn khốc — Tắt 75% yếu nhất (30 KD + 7 Trading)</option>
          </select>
        </label>
        <label>2. Nhóm dẫn đầu nào được thưởng nhân bản?
          <select id="c-elite">
            <option value="0.1" {'selected' if cfg.elite_clone_ratio <= 0.14 else ''}>Tinh hoa — Chỉ Top 10% giỏi nhất (4 KD + 1 Trading)</option>
            <option value="0.2" {'selected' if 0.14 < cfg.elite_clone_ratio <= 0.25 else ''}>Chuẩn — Top 20% giỏi nhất (8 KD + 2 Trading)</option>
            <option value="0.3" {'selected' if cfg.elite_clone_ratio > 0.25 else ''}>Mở rộng — Top 30% giỏi nhất (12 KD + 3 Trading)</option>
          </select>
        </label>
        <label>3. Chấm điểm sống sót ưu tiên cái gì?
          <select id="c-rw">
            <option value="15" {'selected' if cfg.real_revenue_weight <= 25 else ''}>Cân bằng Tiền Thật + Lượng khách xem (Kéo traffic mới)</option>
            <option value="50" {'selected' if 25 < cfg.real_revenue_weight <= 80 else ''}>Tiền Thật là Vua (Có 1 USD đè bẹp traffic rỗng)</option>
            <option value="120" {'selected' if cfg.real_revenue_weight > 80 else ''}>Tuyệt đối chỉ tính Đơn Hàng &amp; Tiền Thật</option>
          </select>
        </label>
        <label>4. Con bản sao mới được phép thử nghiệm cỡ nào?
          <select id="c-mut">
            <option value="0.08" {'selected' if cfg.mutation_sigma <= 0.11 else ''}>An toàn — Làm giống 90% con thắng (chỉ chỉnh nhẹ)</option>
            <option value="0.16" {'selected' if 0.11 < cfg.mutation_sigma <= 0.22 else ''}>Cân bằng — Giữ ngách thắng, thử góc tiếp cận mới</option>
            <option value="0.28" {'selected' if cfg.mutation_sigma > 0.22 else ''}>Táo bạo — Cho phép đột phá hẳn sang ngách/giá mới</option>
          </select>
        </label>
        <label>5. Khi bấm gửi thì chạy lệnh nào ngay?
          <select id="c-act">
            <option value="autopilot" selected>Lưu luật mới + Quét tiền &amp; cập nhật web ngay</option>
            <option value="evolve">Lưu luật mới + Chốt Thanh Lọc Sinh Tử ngay lập tức</option>
            <option value="build-site">Chỉ lưu luật mới, chờ đúng Thứ 2 09:00 mới thanh lọc</option>
          </select>
        </label>
        <label style="grid-column:1/-1">6. Ra lệnh riêng bằng Tiếng Việt (không bắt buộc — gõ gì hệ thống ghi nhớ &amp; làm theo đó)
          <input id="c-dir" type="text" placeholder="Ví dụ: Tập trung làm thêm bộ Excel cho chủ shop Etsy, tăng tốc đăng bài kéo khách...">
        </label>
      </div>
      <div id="cmd-preview" style="background:rgba(56,189,248,.1);border:1px solid rgba(56,189,248,.3);border-radius:10px;padding:.75rem 1rem;font-size:.84rem;margin-bottom:.9rem;color:#e0f2fe"></div>
      <div style="display:flex;flex-wrap:wrap;gap:.65rem;align-items:center">
        <button type="button" class="btn btn-go" id="send-cmd-btn">🚀 Áp Dụng Luật &amp; Gửi Lệnh Ngay →</button>
        <a class="btn" href="https://github.com/kindang01/apex50/actions/workflows/apex50-24x7.yml" target="_blank" rel="noopener">⚡ Xem Tiến Trình Chạy Trên Cloud ↗</a>
      </div>
      <ul style="margin:.9rem 0 0;padding-left:1.15rem;font-size:.79rem;color:var(--muted)">{dir_rows}</ul>
      <script>
      (function(){{
        const btn = document.getElementById('send-cmd-btn');
        const prev = document.getElementById('cmd-preview');
        if(!btn || !prev) return;
        function updateSummary(){{
          const cullPct = Math.round(parseFloat(document.getElementById('c-cull').value) * 100);
          const elitePct = Math.round(parseFloat(document.getElementById('c-elite').value) * 100);
          const bizKill = Math.round(40 * cullPct / 100), qKill = Math.round(10 * cullPct / 100);
          const bizWin = Math.round(40 * elitePct / 100), qWin = Math.max(1, Math.round(10 * elitePct / 100));
          const rwTxt = document.getElementById('c-rw').selectedOptions[0].text;
          const mutTxt = document.getElementById('c-mut').selectedOptions[0].text.split('—')[0].trim();
          prev.innerHTML = '👉 <strong>Tóm tắt dễ hiểu:</strong> Thứ Hai 09:00 sẽ <strong>SHUTDOWN ' + bizKill + ' con Kinh Doanh + ' + qKill + ' con Trading yếu nhất</strong> (' + cullPct + '%), thưởng cho <strong>' + bizWin + ' con Kinh Doanh + ' + qWin + ' con Trading giỏi nhất</strong> (' + elitePct + '%) đẻ bản sao mới (độ liều lĩnh: <strong>' + mutTxt + '</strong>) • Tiêu chí chấm: <strong>' + rwTxt + '</strong>.';
        }}
        ['c-cull','c-elite','c-rw','c-mut','c-act'].forEach(id => document.getElementById(id).addEventListener('change', updateSummary));
        updateSummary();
        btn.addEventListener('click', () => {{
          const cull = document.getElementById('c-cull').value;
          const elite = document.getElementById('c-elite').value;
          const rw = document.getElementById('c-rw').value;
          const mut = document.getElementById('c-mut').value;
          const act = document.getElementById('c-act').value;
          const dir = document.getElementById('c-dir').value.trim();
          const title = '[OWNER-CMD] Cap nhat luat APEX-50 (' + act + ')';
          const body = [
            'cull_ratio=' + cull,
            'elite_ratio=' + elite,
            'real_revenue_weight=' + rw,
            'mutation_sigma=' + mut,
            'action=' + act,
            dir ? ('directive=' + dir) : ''
          ].filter(Boolean).join('\\n');
          const url = 'https://github.com/kindang01/apex50/issues/new?title=' + encodeURIComponent(title) + '&body=' + encodeURIComponent(body);
          window.open(url, '_blank', 'noopener');
        }});
      }})();
      </script>
    </section>

    <section class="panel">
      <h2>🕒 Lịch Hoạt Động 24/7 (Giờ Việt Nam) &amp; Nhật Ký Thực Thi Gần Nhất</h2>
      <div class="sched">
        <div><strong>☁️ Cloud 24/7 (Mỗi 6h: 01:00, 07:00, 13:00, 19:00 VN)</strong><br><span style="color:var(--muted)">Chạy kể cả khi tắt máy: quét ví USDT 3 mạng + Gumroad + 10 con Trading Ảo (giá CoinGecko) + đăng bài Marketing xoay 4 góc + ping SEO IndexNow + báo Telegram.</span></div>
        <div><strong>🧠 Antigravity Pro (Mỗi 6h: 00:00, 06:00, 12:00, 18:00 VN)</strong><br><span style="color:var(--muted)">Chạy trên gói Google AI Pro (0 USD API): nghiên cứu thị trường mới, tạo/nâng cấp sản phẩm cuối &amp; bài quảng bá đúng tệp.</span></div>
        <div><strong>⚔️ Phiên Thanh Lọc Sinh Tử (Thứ Hai 09:00 VN)</strong><br><span style="color:var(--muted)">SHUTDOWN Bottom {int(cfg.cull_ratio*100)}% ở cả 2 phân khu + Máy chém $0 sau 14 ngày; nhân bản Top {int(cfg.elite_clone_ratio*100)}% mạnh nhất.</span></div>
      </div>
      <table>
        <thead><tr><th>Thời gian (UTC)</th><th>Kênh / Hệ thống</th><th>Đối tượng</th><th>Trạng thái</th><th>Chi tiết hoạt động thật</th></tr></thead>
        <tbody>{activity_rows}</tbody>
      </table>
    </section>

    <section class="panel">
      <h2>🧪 Phân Khu 2 — 10/10 Agent Trading Ảo Chuyên Sâu (`AGT-041` → `AGT-050`)</h2>
      <p class="panel-sub">Chạy trực chiến 24/7 mỗi phiên 6 tiếng trên giá Crypto thật (CoinGecko) với <strong>Tổng vốn ảo ${quant_total_cap:,.0f} (${cap_per_quant:.0f}/con)</strong> • Equity hiện tại: <strong>${quant_total_eq:,.2f} ({quant_total_roi:+.2f}%)</strong> • Tổng số lệnh đã mở: <strong>{total_quant_trades_all}</strong>.</p>
      <table>
        <thead><tr><th>Hạng / Agent</th><th>Vốn / Equity (ROI)</th><th>Chiến lược &amp; Thông số</th><th>Lệnh gần nhất &amp; Entry</th><th>Giá TP / SL &amp; R:R</th><th>Lệnh (Tuần/30d/Tổng)</th><th>P&amp;L Tuần / Tổng</th><th>Đánh giá &amp; Dự báo T2</th></tr></thead>
        <tbody>{"".join(quant10_rows)}</tbody>
      </table>
    </section>

    <section class="panel" style="padding:1rem 1.2rem">
      <h2>🌐 5 Kho Sản Phẩm Độc Lập Ăn Traffic Trực Tiếp (URL Sạch Không Dính /apex50)</h2>
      <div class="brands-strip" style="margin-bottom:.75rem">{repo_pills}</div>
      <div class="brands-strip" style="margin-bottom:0">{brand_pills}</div>
    </section>

    <section class="panel">
      <h2>💼 Phân Khu 1 — 40/40 Agent Kinh Doanh Tiền Thật (`AGT-001` → `AGT-040`)</h2>
      <p class="panel-sub">Ngày 1–14 là thời gian thử việc &amp; kéo traffic (chưa khai tử vội ở ngày đầu). Hệ thống Marketing tự xoay vòng <strong>4 góc bài viết khác nhau / sản phẩm</strong> (cách nhau 72h, cấm đăng sai tệp). Con nào mang tiền thật về ví sẽ nhảy lên TOP 20% nhân bản.</p>
      <table>
        <thead><tr><th>Hạng / Agent</th><th>Thương hiệu</th><th>Sản phẩm / Công cụ Live</th><th>Đúng Nền Tảng &amp; Nơi Lui Tới</th><th>MKT (4 góc)</th><th>Trạng Thái Hiện Tại</th><th>Traffic / Đơn</th><th>Tiền thật</th></tr></thead>
        <tbody>{"".join(all40_rows)}</tbody>
      </table>
    </section>

    <section class="panel">
      <h2>🧬 Lịch Sử Thanh Lọc Sinh Tồn Theo Tuần</h2>
      <table>
        <thead><tr><th>Tuần</th><th>Real USD</th><th>Traffic</th><th>Đơn</th><th>Quỹ 70% / Chủ nhân 30%</th><th>Mất / Sinh → Tổng</th><th>Chiến lược thắng</th></tr></thead>
        <tbody>{cycle_rows}</tbody>
      </table>
    </section>
  </main>
</body>
</html>
"""
        (PUBLIC_SITE_DIR / "dashboard" / "index.html").write_text(dash_html, encoding="utf-8")

        # Pass 6: Sitemap, Robots & RSS covering ALL 6 independent brand microsites
        url_entries = [f"{base_url}/index.html", f"{base_url}/dashboard/index.html"] + [f"{base_url}/{u}" for u in all_urls]
        sitemap = (
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(f"  <url><loc>{_esc(u)}</loc><lastmod>{now[:10]}</lastmod></url>" for u in url_entries)
            + "\n</urlset>\n"
        )
        (PUBLIC_SITE_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8")
        (PUBLIC_SITE_DIR / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base_url}/sitemap.xml\n", encoding="utf-8")
        rss_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>\n'
            f"  <title>Independent Micro-Tool &amp; Playbook Brands</title>\n"
            f"  <link>{_esc(base_url)}</link>\n"
            "  <description>Free calculators, playbooks &amp; operational kits across 6 focused verticals.</description>\n"
            + "\n".join(f"  <item><title>{_esc(it['title'])}</title><link>{_esc(it['link'])}</link><description>{_esc(it['desc'])}</description></item>" for it in rss_items[:45])
            + "\n</channel></rss>\n"
        )
        (PUBLIC_SITE_DIR / "rss.xml").write_text(rss_xml, encoding="utf-8")
        set_state(conn, "last_site_build_at", now)

    return {
        "site_dir": str(PUBLIC_SITE_DIR),
        "version": "v4-multi-brand",
        "brands_built": len(BRANDS),
        "brand_counts": {k: len(v) for k, v in brand_items.items()},
        "images_copied": len(copied_images),
        "total_urls": len(url_entries),
        "urls": url_entries,
    }
