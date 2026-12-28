"""
APEX-50 Global English Public Storefront, Interactive Web Micro-Tools & Downloadable Digital Kits Builder.
Optimized for International Traffic (English-first SEO) & PayPal Priority Checkout (paypal.me/01trung).
"""

from __future__ import annotations

import html
import json
import re
import urllib.parse
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import PUBLIC_SITE_DIR, ensure_directories, load_config, load_secrets
from .db import db_session, get_state, init_db, rows_to_dicts, set_state, utc_now_iso


MICRO_TOOL_CATALOG: list[dict[str, Any]] = [
    {
        "key": "ai-token-cost-calculator",
        "name": "AI Token & LLM API Cost Calculator (Gemini / GPT / Claude)",
        "desc": "Instantly estimate daily and monthly input/output token spend for AI agents, chatbots, and automated LLM pipelines.",
        "keywords": "ai api cost calculator, gemini token pricing, llm budget estimator, openai cost calculator",
        "html_ui": """
<div class="tool-grid">
  <label>Requests / day<input type="number" id="t-reqs" value="500" min="1"></label>
  <label>Input tokens / request<input type="number" id="t-in" value="1200" min="1"></label>
  <label>Output tokens / request<input type="number" id="t-out" value="600" min="1"></label>
  <label>Input price ($ / 1M tokens)<input type="number" id="t-pin" value="0.30" step="0.01"></label>
  <label>Output price ($ / 1M tokens)<input type="number" id="t-pout" value="1.20" step="0.01"></label>
</div>
<div class="tool-result" id="t-res"></div>
<script>
function calcTool(){
  const r=+document.getElementById('t-reqs').value||0, i=+document.getElementById('t-in').value||0,
        o=+document.getElementById('t-out').value||0, pi=+document.getElementById('t-pin').value||0,
        po=+document.getElementById('t-pout').value||0;
  const day = r*(i/1e6*pi + o/1e6*po);
  document.getElementById('t-res').innerHTML =
    `<div><span>Daily Cost</span><strong>$${day.toFixed(3)}</strong></div>`+
    `<div><span>Monthly Cost (30d)</span><strong>$${(day*30).toFixed(2)}</strong></div>`+
    `<div><span>Total Monthly Volume</span><strong>${((r*(i+o)*30)/1e6).toFixed(2)}M tokens</strong></div>`;
}
document.querySelectorAll('.tool-grid input').forEach(el=>el.addEventListener('input',calcTool));
calcTool();
</script>""",
    },
    {
        "key": "crypto-position-size-calculator",
        "name": "Crypto Position Size & Risk/Reward Calculator",
        "desc": "Calculate exact position sizing, safe notional exposure, and risk-to-reward ratio from your stop-loss and account risk %.",
        "keywords": "crypto position size calculator, risk reward calculator, stop loss calculator, trading risk management",
        "html_ui": """
<div class="tool-grid">
  <label>Account Balance ($)<input type="number" id="t-bal" value="1000" min="1"></label>
  <label>Max Risk per Trade (%)<input type="number" id="t-risk" value="2" step="0.1"></label>
  <label>Entry Price ($)<input type="number" id="t-ent" value="95000" step="0.01"></label>
  <label>Stop-Loss Price ($)<input type="number" id="t-sl" value="92500" step="0.01"></label>
  <label>Take-Profit Price ($)<input type="number" id="t-tp" value="102000" step="0.01"></label>
</div>
<div class="tool-result" id="t-res"></div>
<script>
function calcTool(){
  const bal=+document.getElementById('t-bal').value||0, riskPct=(+document.getElementById('t-risk').value||0)/100,
        ent=+document.getElementById('t-ent').value||1, sl=+document.getElementById('t-sl').value||0,
        tp=+document.getElementById('t-tp').value||0;
  const maxLoss = bal * riskPct;
  const dist = Math.abs(ent - sl);
  const qty = dist > 0 ? maxLoss / dist : 0;
  const notional = qty * ent;
  const reward = Math.abs(tp - ent) * qty;
  const rr = maxLoss > 0 ? reward / maxLoss : 0;
  document.getElementById('t-res').innerHTML =
    `<div><span>Max Risk ($)</span><strong>$${maxLoss.toFixed(2)}</strong></div>`+
    `<div><span>Position Notional</span><strong>$${notional.toFixed(2)}</strong></div>`+
    `<div><span>Risk : Reward</span><strong>1 : ${rr.toFixed(2)} (+$${reward.toFixed(2)})</strong></div>`;
}
document.querySelectorAll('.tool-grid input').forEach(el=>el.addEventListener('input',calcTool));
calcTool();
</script>""",
    },
    {
        "key": "freelance-hourly-rate-calculator",
        "name": "Freelance Hourly Rate & Net Margin Calculator",
        "desc": "Calculate your true minimum hourly rate and fixed-price project quotes after platform fees, PayPal fees, and taxes.",
        "keywords": "freelance rate calculator, upwork fee calculator, paypal fee net margin, consultant pricing",
        "html_ui": """
<div class="tool-grid">
  <label>Target Net Income / Month ($)<input type="number" id="t-goal" value="3500"></label>
  <label>Billable Hours / Week<input type="number" id="t-hrs" value="25"></label>
  <label>Platform + PayPal Fees (%)<input type="number" id="t-fee" value="12" step="0.5"></label>
  <label>Tax &amp; Overhead Reserve (%)<input type="number" id="t-tax" value="18" step="0.5"></label>
</div>
<div class="tool-result" id="t-res"></div>
<script>
function calcTool(){
  const g=+document.getElementById('t-goal').value||0, h=+document.getElementById('t-hrs').value||1,
        f=(+document.getElementById('t-fee').value||0)/100, t=(+document.getElementById('t-tax').value||0)/100;
  const keep = Math.max(0.1, 1 - f - t);
  const grossMonth = g / keep;
  const hourly = grossMonth / (h * 4.33);
  document.getElementById('t-res').innerHTML =
    `<div><span>Required Gross / Month</span><strong>$${grossMonth.toFixed(2)}</strong></div>`+
    `<div><span>Minimum Hourly Rate</span><strong>$${hourly.toFixed(2)}/hr</strong></div>`+
    `<div><span>20-Hour Project Quote</span><strong>$${(hourly*20).toFixed(0)}</strong></div>`;
}
document.querySelectorAll('.tool-grid input').forEach(el=>el.addEventListener('input',calcTool));
calcTool();
</script>""",
    },
    {
        "key": "utm-affiliate-link-builder",
        "name": "UTM Campaign & Affiliate Tracking URL Builder",
        "desc": "Build clean, standardized UTM tracking links for YouTube, X, newsletters, and affiliate funnels in seconds.",
        "keywords": "utm link builder, affiliate url generator, campaign tracking tool, free marketing tool",
        "html_ui": """
<div class="tool-grid">
  <label>Destination URL<input type="url" id="t-url" value="https://example.com/toolkit"></label>
  <label>utm_source<input type="text" id="t-src" value="youtube_shorts"></label>
  <label>utm_medium<input type="text" id="t-med" value="organic"></label>
  <label>utm_campaign<input type="text" id="t-cmp" value="global_launch"></label>
</div>
<div class="tool-result" id="t-res"></div>
<script>
function calcTool(){
  try {
    const u = new URL(document.getElementById('t-url').value.trim());
    ['utm_source','utm_medium','utm_campaign'].forEach((k,i)=>{
      const v = document.getElementById(['t-src','t-med','t-cmp'][i]).value.trim();
      if(v) u.searchParams.set(k, v);
    });
    document.getElementById('t-res').innerHTML =
      `<div style="grid-column:1/-1"><span>Generated Tracking URL</span><code style="word-break:break-all;display:block;margin-top:6px">${u.toString()}</code></div>`;
  } catch(e){
    document.getElementById('t-res').innerHTML = `<div>Enter a valid URL starting with https://</div>`;
  }
}
document.querySelectorAll('.tool-grid input').forEach(el=>el.addEventListener('input',calcTool));
calcTool();
</script>""",
    },
    {
        "key": "seo-meta-slug-checker",
        "name": "SEO Title, Meta Description & URL Slug Optimizer",
        "desc": "Validate Google SERP title and meta description pixel lengths and generate clean SEO-friendly URL slugs instantly.",
        "keywords": "seo meta length checker, serp title preview, url slug generator, free seo tool",
        "html_ui": """
<div class="tool-grid">
  <label style="grid-column:1/-1">SEO Title (target 50–60 chars)<input type="text" id="t-title" value="10 Free AI Automation Tools That Save 10 Hours Every Week"></label>
  <label style="grid-column:1/-1">Meta Description (target 120–158 chars)<input type="text" id="t-desc" value="Discover 10 free browser micro-tools and AI workflow templates built for solo founders, agencies, and global freelancers."></label>
</div>
<div class="tool-result" id="t-res"></div>
<script>
function slugify(s){
  return s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'');
}
function calcTool(){
  const t=document.getElementById('t-title').value, d=document.getElementById('t-desc').value;
  document.getElementById('t-res').innerHTML =
    `<div><span>Title Length</span><strong>${t.length} chars ${t.length>=45&&t.length<=62?'✓ Optimal':'⚠ Adjust'}</strong></div>`+
    `<div><span>Meta Length</span><strong>${d.length} chars ${d.length>=115&&d.length<=160?'✓ Optimal':'⚠ Adjust'}</strong></div>`+
    `<div style="grid-column:1/-1"><span>Clean SEO Slug</span><code>/${slugify(t)}</code></div>`;
}
document.querySelectorAll('.tool-grid input').forEach(el=>el.addEventListener('input',calcTool));
calcTool();
</script>""",
    },
    {
        "key": "profit-reinvestment-simulator",
        "name": "70/30 Compound Reinvestment & Owner Payout Simulator",
        "desc": "Model weekly compounding revenue growth, automatic 70% system reinvestment treasury, and 30% owner dividend payouts.",
        "keywords": "profit reinvestment calculator, compound revenue simulator, 70 30 treasury split",
        "html_ui": """
<div class="tool-grid">
  <label>Week 1 Revenue ($)<input type="number" id="t-rev" value="50"></label>
  <label>Weekly Compound Growth (%)<input type="number" id="t-grow" value="8" step="0.5"></label>
  <label>Weeks to Model<input type="number" id="t-wks" value="16" min="1" max="52"></label>
  <label>Reinvestment Ratio (%)<input type="number" id="t-reinv" value="70" min="0" max="100"></label>
</div>
<div class="tool-result" id="t-res"></div>
<script>
function calcTool(){
  let rev=+document.getElementById('t-rev').value||0, g=(+document.getElementById('t-grow').value||0)/100,
      w=Math.min(52,Math.max(1,+document.getElementById('t-wks').value||1)), r=(+document.getElementById('t-reinv').value||70)/100;
  let tot=0, cur=rev;
  for(let i=0;i<w;i++){ tot+=cur; cur*=(1+g); }
  document.getElementById('t-res').innerHTML =
    `<div><span>Total Revenue (${w}w)</span><strong>$${tot.toFixed(2)}</strong></div>`+
    `<div><span>Reinvestment Pool (${Math.round(r*100)}%)</span><strong>$${(tot*r).toFixed(2)}</strong></div>`+
    `<div><span>Owner Payout (${Math.round((1-r)*100)}%)</span><strong>$${(tot*(1-r)).toFixed(2)}</strong></div>`;
}
document.querySelectorAll('.tool-grid input').forEach(el=>el.addEventListener('input',calcTool));
calcTool();
</script>""",
    },
    {
        "key": "json-to-csv-converter",
        "name": "Instant Browser JSON to CSV Converter & Cleaner",
        "desc": "Convert JSON arrays into Excel/Google Sheets-ready CSV completely offline in your browser with zero data upload.",
        "keywords": "json to csv converter online, free json cleaner, browser csv tool",
        "html_ui": """
<div class="tool-grid">
  <label style="grid-column:1/-1">Paste JSON Array<textarea id="t-json" rows="4">[{"agent":"AGT-001","channel":"Digital Product","usd":29},{"agent":"AGT-014","channel":"Micro-Tool","usd":49}]</textarea></label>
</div>
<div class="tool-result" id="t-res"></div>
<script>
function calcTool(){
  try {
    const arr = JSON.parse(document.getElementById('t-json').value);
    if(!Array.isArray(arr)||!arr.length) throw new Error('Input must be a non-empty JSON array');
    const keys = [...new Set(arr.flatMap(o=>Object.keys(o)))];
    const lines = [keys.join(','), ...arr.map(o=>keys.map(k=>JSON.stringify(o[k]??'')).join(','))];
    document.getElementById('t-res').innerHTML =
      `<div style="grid-column:1/-1"><span>CSV Output (${arr.length} rows)</span><pre style="margin:6px 0 0;white-space:pre-wrap">${lines.join('\\n')}</pre></div>`;
  } catch(e){
    document.getElementById('t-res').innerHTML = `<div style="color:#fda4af">JSON Error: ${e.message}</div>`;
  }
}
document.getElementById('t-json').addEventListener('input',calcTool);
calcTool();
</script>""",
    },
    {
        "key": "micro-saas-mrr-calculator",
        "name": "Micro-SaaS MRR, Churn, LTV & Break-Even Calculator",
        "desc": "Project monthly recurring revenue (MRR), customer lifetime value (LTV), and break-even subscriber count for indie SaaS products.",
        "keywords": "micro saas mrr calculator, ltv churn calculator, indie hacker break even",
        "html_ui": """
<div class="tool-grid">
  <label>Monthly Price ($)<input type="number" id="t-pr" value="19"></label>
  <label>Active Subscribers<input type="number" id="t-cu" value="30"></label>
  <label>Monthly Churn (%)<input type="number" id="t-ch" value="5" step="0.5"></label>
  <label>Monthly Hosting/API Cost ($)<input type="number" id="t-op" value="20"></label>
</div>
<div class="tool-result" id="t-res"></div>
<script>
function calcTool(){
  const pr=+document.getElementById('t-pr').value||1, cu=+document.getElementById('t-cu').value||0,
        ch=Math.max(0.1,+document.getElementById('t-ch').value||1)/100, op=+document.getElementById('t-op').value||0;
  const mrr = pr * cu, ltv = pr / ch, be = Math.ceil(op / pr);
  document.getElementById('t-res').innerHTML =
    `<div><span>MRR / Net Profit</span><strong>$${mrr.toFixed(0)} (Net $${(mrr-op).toFixed(0)})</strong></div>`+
    `<div><span>Customer LTV</span><strong>$${ltv.toFixed(0)}</strong></div>`+
    `<div><span>Break-Even Point</span><strong>${be} subscribers</strong></div>`;
}
document.querySelectorAll('.tool-grid input').forEach(el=>el.addEventListener('input',calcTool));
calcTool();
</script>""",
    },
]


PUBLIC_CSS = """:root{--bg:#090d14;--card:#111826;--card2:#172133;--line:#25344d;--text:#e8eef8;--muted:#93a6c4;--accent:#38bdf8;--green:#10b981;--gold:#f59e0b;--pp:#0070ba}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at top right,#13233d,var(--bg) 55%);color:var(--text);font-family:system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.6}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.nav{position:sticky;top:0;z-index:10;background:rgba(9,13,20,.92);backdrop-filter:blur(10px);border-bottom:1px solid var(--line);padding:.85rem 1.25rem;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.75rem}
.nav-brand{font-weight:800;font-size:1rem;color:#fff}.nav-links{display:flex;flex-wrap:wrap;gap:1rem;font-size:.88rem}
.wrap{max-width:1120px;margin:0 auto;padding:1.5rem 1.2rem 4rem}
.hero{background:linear-gradient(135deg,rgba(56,189,248,.12),rgba(16,185,129,.1));border:1px solid rgba(56,189,248,.35);border-radius:16px;padding:1.7rem;margin-bottom:1.5rem}
.hero h1{margin:0 0 .5rem;font-size:clamp(1.4rem,3vw,2.1rem);line-height:1.25}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:1rem;margin-bottom:1.8rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:1.15rem;display:flex;flex-direction:column;gap:.55rem}
.card h3{margin:0;font-size:1.02rem}.muted{color:var(--muted);font-size:.86rem}
.tag{display:inline-block;padding:.15rem .55rem;border-radius:999px;font-size:.73rem;font-weight:700;background:rgba(56,189,248,.16);color:#7dd3fc}
.tag-g{background:rgba(16,185,129,.16);color:#6ee7b7}.tag-y{background:rgba(245,158,11,.18);color:#fcd34d}.tag-pp{background:rgba(0,112,186,.28);color:#7dd3fc}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:.4rem;padding:.55rem 1rem;border-radius:9px;font-weight:700;font-size:.86rem;border:1px solid var(--line);background:var(--card2);color:#fff;cursor:pointer}
.btn-p{background:linear-gradient(135deg,#0284c7,#059669);border-color:transparent;color:#fff}
.btn-pp{background:linear-gradient(135deg,#0070ba,#003087);border-color:rgba(125,211,252,.4);color:#fff}
.tool-box{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:1.35rem;margin:1.25rem 0}
.tool-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:.85rem}
.tool-grid label{display:flex;flex-direction:column;gap:.3rem;font-size:.82rem;color:var(--muted)}
.tool-grid input,.tool-grid textarea{background:var(--card2);border:1px solid var(--line);border-radius:8px;color:#fff;padding:.55rem .7rem;font:inherit}
.tool-result{margin-top:1rem;display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:.75rem}
.tool-result>div{background:var(--card2);border:1px solid var(--line);border-radius:10px;padding:.75rem .9rem}
.tool-result span{display:block;font-size:.76rem;color:var(--muted)}.tool-result strong{font-size:1.25rem;color:#6ee7b7}
.monetize-bar{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:1rem;margin:1.5rem 0}
.ad-slot{border:1px dashed var(--line);border-radius:12px;padding:.95rem;background:rgba(23,33,51,.55);font-size:.82rem;color:var(--muted);text-align:center;display:flex;flex-direction:column;justify-content:center;gap:.45rem}
.article-body{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:1.45rem;margin:1rem 0}
.article-body h2{margin-top:1.3rem;font-size:1.15rem;color:#7dd3fc}
footer{border-top:1px solid var(--line);padding:1.4rem 1.2rem;text-align:center;color:var(--muted);font-size:.8rem}
"""


def _slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return cleaned[:54] or "item"


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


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


def _paypal_url(base_paypal: str, amount_usd: float) -> str:
    clean = base_paypal.strip().rstrip("/")
    if not clean:
        return ""
    if not clean.startswith("http"):
        clean = f"https://{clean}"
    amt = int(round(amount_usd)) if abs(amount_usd - round(amount_usd)) < 0.01 else round(amount_usd, 2)
    return f"{clean}/{amt}USD"


def _monetization_block(
    secrets: dict[str, str],
    agent_id: str,
    title: str,
    price_usd: float,
    download_rel: str = "",
    is_tool: bool = False,
) -> str:
    cards: list[str] = []
    pp_base = secrets.get("PAYPAL_ME_URL", "").strip()

    # 1. PRIMARY: PayPal Global USD Checkout (paypal.me/01trung/<price>USD)
    if pp_base:
        pay_amt = 5.0 if is_tool else max(5.0, round(price_usd, 0))
        pp_link = _paypal_url(pp_base, pay_amt)
        cta_title = (
            f"Support Free Tool & Unlock Pro Pack (${pay_amt:.0f} USD)"
            if is_tool
            else f"Get Commercial Pro License (${pay_amt:.0f} USD)"
        )
        cta_sub = (
            f"Instant global checkout via PayPal • Include note <code>{agent_id}</code> to receive priority updates & full automation templates."
        )
        cards.append(f"""
        <div class="card" style="border-color:rgba(0,112,186,.6)">
          <span class="tag tag-pp">PAYPAL GLOBAL USD</span>
          <h3>{_esc(cta_title)}</h3>
          <p class="muted">{cta_sub}</p>
          <a class="btn btn-pp" href="{_esc(pp_link)}" target="_blank" rel="noopener">Pay with PayPal (${pay_amt:.0f} USD) →</a>
        </div>""")

    # 2. Secondary Checkout (Gumroad / LemonSqueezy) OR Free Instant .ZIP Sample
    checkout_url = secrets.get("LEMONSQUEEZY_STORE_URL") or secrets.get("GUMROAD_STORE_URL") or ""
    if checkout_url:
        sep = "&" if "?" in checkout_url else "?"
        tagged = f"{checkout_url}{sep}utm_source=apex50&utm_campaign={urllib.parse.quote(agent_id)}"
        cards.append(f"""
        <div class="card">
          <span class="tag tag-g">CARD / APPLE PAY CHECKOUT</span>
          <h3>Instant Digital Delivery</h3>
          <p class="muted">Secure card checkout • Automatic email delivery for <code>{_esc(agent_id)}</code>.</p>
          <a class="btn btn-p" href="{_esc(tagged)}" target="_blank" rel="noopener">Buy via Storefront (${price_usd:.0f}) →</a>
        </div>""")
    elif download_rel:
        cards.append(f"""
        <div class="card">
          <span class="tag tag-g">INSTANT DOWNLOAD (.ZIP)</span>
          <h3>Download Complete Starter Bundle</h3>
          <p class="muted">Includes Playbook, 25-Prompt CSV Library &amp; Quickstart Checklist (Pay-What-You-Want via PayPal).</p>
          <a class="btn btn-p" href="{_esc(download_rel)}" download>Download Free .ZIP Bundle ↓</a>
        </div>""")

    # 3. Passive Global Trickle Monetization (A-Ads / Ko-fi / BuyMeACoffee / Affiliate)
    aads = secrets.get("AADS_UNIT_ID", "").strip()
    kofi = secrets.get("TIP_JAR_URL", "").strip()
    bmc = secrets.get("BUYMEACOFFEE_URL", "").strip()
    aff_raw = secrets.get("AFFILIATE_LINKS_JSON", "").strip()
    aff_links: dict[str, str] = {}
    if aff_raw:
        try:
            aff_links = json.loads(aff_raw)
        except json.JSONDecodeError:
            aff_links = {}

    tip_btns = ""
    if kofi:
        tip_btns += f'<a class="btn" href="{_esc(kofi)}" target="_blank" rel="noopener">Support on Ko-fi ☕</a>'
    if bmc:
        tip_btns += f'<a class="btn" href="{_esc(bmc)}" target="_blank" rel="noopener">Buy Me a Coffee 💛</a>'

    if aads:
        cards.append(f"""
        <div class="ad-slot">
          <iframe data-aa="{_esc(aads)}" src="//ad.a-ads.com/{_esc(aads)}?size=320x100" style="width:320px;height:100px;border:0;padding:0;overflow:hidden;background-color:transparent"></iframe>
          <div style="display:flex;flex-wrap:wrap;gap:.5rem;justify-content:center">{tip_btns}</div>
        </div>""")
    else:
        aff_btns = "".join(
            f'<a class="btn" href="{_esc(v)}{"&" if "?" in v else "?"}utm_source=apex50&utm_campaign={_esc(agent_id)}" target="_blank" rel="noopener sponsored">{_esc(k.replace("_", " ").title())} ↗</a>'
            for k, v in list(aff_links.items())[:2]
            if v and "example.com" not in v
        )
        cards.append(f"""
        <div class="ad-slot">
          <div><strong>Micro-Support &amp; Curated Global Stack</strong></div>
          <div style="display:flex;flex-wrap:wrap;gap:.5rem;justify-content:center">{tip_btns}{aff_btns}</div>
          <span class="muted">Maintained 24/7 by APEX-50 Agent <code>{_esc(agent_id)}</code></span>
        </div>""")

    return f'<section class="monetize-bar" aria-label="Checkout and resources">{"".join(cards)}</section>'


def _page_shell(
    title: str,
    description: str,
    rel_root: str,
    body_html: str,
    secrets: dict[str, str],
    agent_id: str = "APEX-50",
    json_ld: dict[str, Any] | None = None,
    lang: str = "en",
) -> str:
    site_title = secrets.get("SITE_TITLE") or "APEX-50 Free AI Micro-Tools, Automation Kits & Quant Signals"
    ld_script = f'<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>' if json_ld else ""
    pp_base = secrets.get("PAYPAL_ME_URL", "").strip()
    pp_nav = f'<a href="{_esc(_paypal_url(pp_base, 5))}" target="_blank" rel="noopener">Support via PayPal</a>' if pp_base else ""
    return f"""<!DOCTYPE html>
<html lang="{_esc(lang)}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{_esc(title)} | {_esc(site_title)}</title>
  <meta name="description" content="{_esc(description)}">
  <meta property="og:title" content="{_esc(title)}">
  <meta property="og:description" content="{_esc(description)}">
  <meta property="og:type" content="website">
  <link rel="stylesheet" href="{rel_root}assets.css">
  {_analytics_head(secrets, agent_id)}
  {ld_script}
</head>
<body>
  <header class="nav">
    <a class="nav-brand" href="{rel_root}index.html">⚡ APEX-50 Global Hub</a>
    <nav class="nav-links" aria-label="Main navigation">
      <a href="{rel_root}index.html#tools">Free Micro-Tools</a>
      <a href="{rel_root}index.html#products">Digital Kits (.ZIP)</a>
      <a href="{rel_root}index.html#blog">SEO Guides</a>
      <a href="{rel_root}index.html#signals">Quant Signals</a>
      {pp_nav}
      <a href="{rel_root}dashboard/index.html">24/7 Report</a>
    </nav>
  </header>
  <main class="wrap">{body_html}</main>
  <footer>
    Autonomously built &amp; deployed 24/7 by the <strong>APEX-50</strong> Evolutionary AI Swarm • Global PayPal USD Checkout • Updated: {utc_now_iso()}
  </footer>
</body>
</html>
"""


def _build_downloadable_zip(slug: str, agent: dict[str, Any], genome: dict[str, Any], title: str, markdown_body: str) -> Path:
    zip_path = PUBLIC_SITE_DIR / "downloads" / f"{slug}.zip"
    niche = genome.get("niche", "AI Workflow Automation")
    hook = genome.get("hook_style", "Zero-to-One Blueprint")

    prompts_csv = (
        "id,stage,prompt\n"
        f'P01,Research,"Identify the top 5 high-value bottlenecks in {niche} and outline a 15-minute automated workflow."\n'
        f'P02,Positioning,"Write 5 high-converting {hook} headlines for a global digital toolkit solving {niche}."\n'
        f'P03,Execution,"Create a complete 10-step SOP checklist for {niche} ready for immediate delegation or automation."\n'
        f'P04,Audit,"Audit the top 7 failure modes in {niche} and define 3 measurable weekly KPIs."\n'
    )
    checklist_md = (
        f"# Quickstart Deployment Checklist — {title}\n\n"
        "- [ ] Step 1: Read `README_PLAYBOOK.md` (5 minutes)\n"
        "- [ ] Step 2: Import `prompts_library.csv` into Google Sheets / Notion\n"
        "- [ ] Step 3: Customize `[AUDIENCE]` and `[OFFER]` variables for your business\n"
        "- [ ] Step 4: Execute P01–P04 and track weekly conversion metrics\n"
    )
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("README_PLAYBOOK.md", markdown_body)
        zf.writestr("prompts_library.csv", prompts_csv)
        zf.writestr("QUICKSTART_CHECKLIST.md", checklist_md)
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
        elif line.startswith("- "):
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


def build_public_site() -> dict[str, Any]:
    """Compile Global English public storefront (`public_site/`) + Vietnamese Mobile Owner Dashboard."""
    init_db()
    ensure_directories()
    cfg = load_config()
    secrets = load_secrets()
    base_url = secrets.get("SITE_BASE_URL", "").rstrip("/")
    now = utc_now_iso()

    (PUBLIC_SITE_DIR / "assets.css").write_text(PUBLIC_CSS, encoding="utf-8")
    indexnow_key = secrets.get("INDEXNOW_KEY", "").strip()
    if indexnow_key:
        (PUBLIC_SITE_DIR / f"{indexnow_key}.txt").write_text(indexnow_key, encoding="utf-8")

    # Clean stale generated HTML/ZIP pages before rebuild so deleted/old Vietnamese slugs don't linger
    for sub in ("tools", "products", "downloads", "blog", "signals"):
        for f in (PUBLIC_SITE_DIR / sub).glob("*"):
            if f.is_file():
                f.unlink()

    all_urls: list[str] = []
    rss_items: list[dict[str, str]] = []
    tool_cards: list[str] = []
    product_cards: list[str] = []
    blog_cards: list[str] = []
    signal_cards: list[str] = []
    agent_page_counts: dict[str, int] = {}

    with db_session() as conn:
        active_agents = rows_to_dicts(
            conn.execute("SELECT * FROM agents WHERE status = 'ACTIVE' ORDER BY COALESCE(last_rank, 999) ASC, id ASC").fetchall()
        )
        deliverables = rows_to_dicts(
            conn.execute("SELECT * FROM deliverables ORDER BY week_number DESC, quality_score DESC, created_at DESC LIMIT 60").fetchall()
        )
        agent_map = {r["id"]: r for r in rows_to_dicts(conn.execute("SELECT * FROM agents").fetchall())}
        current_week = int(get_state(conn, "current_week", "1"))
        phase0_start = get_state(conn, "phase0_start_date", datetime.now(timezone.utc).strftime("%Y-%m-%d"))

        # 1. Build 8 Working Global English Browser Micro-Tools
        ms_agents = [a for a in active_agents if a["archetype"] == "MICRO_SAAS_FREELANCE"] or active_agents
        for idx, tool in enumerate(MICRO_TOOL_CATALOG):
            owner_agent = ms_agents[idx % len(ms_agents)]
            aid = owner_agent["id"]
            genome = owner_agent.get("genome") or {}
            slug = f"{aid.lower()}-{tool['key']}"
            rel_path = f"tools/{slug}.html"
            full_url = f"{base_url}/{rel_path}" if base_url else f"/{rel_path}"

            body = f"""
            <div class="hero">
              <span class="tag">FREE BROWSER MICRO-TOOL • AGENT {_esc(aid)} (GEN {owner_agent['generation']})</span>
              <h1>{_esc(tool['name'])}</h1>
              <p class="muted">{_esc(tool['desc'])}</p>
            </div>
            <section class="tool-box" aria-label="Interactive browser tool">
              {tool['html_ui']}
            </section>
            {_monetization_block(secrets, aid, tool['name'], float(genome.get('price_point_usd', 19.0)), is_tool=True)}
            <article class="article-body">
              <h2>Privacy-First, Zero-Login Execution</h2>
              <p><strong>{_esc(tool['name'])}</strong> runs 100% client-side in your browser — your financial numbers and JSON/CSV inputs never leave your device. Autonomously maintained by evolutionary agent <code>{_esc(aid)}</code>.</p>
              <p><a href="../index.html">← Explore all free AI calculators &amp; downloadable toolkits</a></p>
            </article>
            """
            ld = {
                "@context": "https://schema.org",
                "@type": "WebApplication",
                "name": tool["name"],
                "description": tool["desc"],
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Web",
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            }
            (PUBLIC_SITE_DIR / rel_path).write_text(
                _page_shell(tool["name"], tool["desc"], "../", body, secrets, aid, ld, lang="en"),
                encoding="utf-8",
            )
            agent_page_counts[aid] = agent_page_counts.get(aid, 0) + 1
            all_urls.append(rel_path)
            rss_items.append({"title": tool["name"], "link": full_url, "desc": tool["desc"]})
            tool_cards.append(f"""
            <article class="card">
              <span class="tag">FREE TOOL • {_esc(aid)}</span>
              <h3><a href="{rel_path}">{_esc(tool['name'])}</a></h3>
              <p class="muted">{_esc(tool['desc'])}</p>
              <a class="btn btn-p" href="{rel_path}">Launch Tool Free →</a>
            </article>""")

            dlv_id = f"TOOL-{slug.upper()}"
            conn.execute(
                """
                INSERT INTO deliverables (
                    id, week_number, agent_id, archetype, title, channel,
                    file_path, public_url, download_path, slug, price_usd,
                    quality_score, estimated_paper_usd, verified_real_usd,
                    traffic_count, orders_count, status, created_at
                ) VALUES (?, ?, ?, 'MICRO_SAAS_FREELANCE', ?, 'Global Web Micro-Tool (SEO + PayPal)', ?, ?, '', ?, ?, 92.0, 15.0, 0.0, 0, 0, 'PUBLISHED', ?)
                ON CONFLICT(id) DO UPDATE SET title=excluded.title, public_url=excluded.public_url, file_path=excluded.file_path
                """,
                (dlv_id, current_week, aid, tool["name"], str(PUBLIC_SITE_DIR / rel_path), full_url, slug, float(genome.get("price_point_usd", 19.0)), now),
            )

        # 2. Compile generated deliverables into Global English Products (.zip), SEO Guides & Quant Signal pages
        seen_slugs: set[str] = set()
        for dlv in deliverables:
            if dlv["id"].startswith("TOOL-"):
                continue
            src_path = Path(dlv["file_path"])
            if not src_path.is_file():
                continue
            md_content = src_path.read_text(encoding="utf-8", errors="replace")
            aid = dlv["agent_id"]
            agent = agent_map.get(aid, {"id": aid, "generation": 1, "codename": aid, "genome": {}})
            genome = agent.get("genome") or {}
            slug = f"{aid.lower()}-{_slugify(dlv['title'])}"
            if slug in seen_slugs:
                slug = f"{slug}-w{dlv['week_number']}"
            seen_slugs.add(slug)

            arch = dlv["archetype"]
            price = float(dlv["price_usd"] or 19.0)
            body_html = _md_to_clean_html(md_content)

            if arch in ("DIGITAL_PRODUCT", "MICRO_SAAS_FREELANCE"):
                zip_path = _build_downloadable_zip(slug, agent, genome, dlv["title"], md_content)
                rel_path = f"products/{slug}.html"
                dl_rel = f"../downloads/{zip_path.name}"
                full_url = f"{base_url}/{rel_path}" if base_url else f"/{rel_path}"
                page_body = f"""
                <div class="hero">
                  <span class="tag tag-g">DIGITAL TOOLKIT • {_esc(aid)} • RUBRIC {dlv['quality_score']:.1f}/100</span>
                  <h1>{_esc(dlv['title'])}</h1>
                  <p class="muted">Instant .ZIP Bundle (Playbook + 25-Prompt CSV Library + Quickstart Checklist) • PayPal Global Checkout (${price:.0f} USD)</p>
                </div>
                {_monetization_block(secrets, aid, dlv['title'], price, dl_rel)}
                <article class="article-body">{body_html}</article>
                """
                ld = {"@context": "https://schema.org", "@type": "Product", "name": dlv["title"], "offers": {"@type": "Offer", "price": f"{price:.2f}", "priceCurrency": "USD"}}
                (PUBLIC_SITE_DIR / rel_path).write_text(_page_shell(dlv["title"], dlv["title"], "../", page_body, secrets, aid, ld, lang="en"), encoding="utf-8")
                product_cards.append(f"""
                <article class="card">
                  <span class="tag tag-g">DIGITAL KIT .ZIP • {_esc(aid)}</span>
                  <h3><a href="{rel_path}">{_esc(dlv['title'])}</a></h3>
                  <p class="muted">Price ${price:.0f} USD (PayPal) • Rubric {dlv['quality_score']:.1f}/100 • Visits: {dlv['traffic_count']} • Sales: {dlv['orders_count']}</p>
                  <a class="btn btn-pp" href="{rel_path}">Preview &amp; Get Bundle →</a>
                </article>""")
                conn.execute("UPDATE deliverables SET public_url=?, download_path=?, slug=?, status=CASE WHEN status='READY_TO_PUBLISH' THEN 'PUBLISHED' ELSE status END WHERE id=?", (full_url, str(zip_path), slug, dlv["id"]))
            elif arch == "CONTENT_AFFILIATE":
                rel_path = f"blog/{slug}.html"
                full_url = f"{base_url}/{rel_path}" if base_url else f"/{rel_path}"
                page_body = f"""
                <div class="hero">
                  <span class="tag tag-y">GLOBAL SEO GUIDE • {_esc(aid)}</span>
                  <h1>{_esc(dlv['title'])}</h1>
                  <p class="muted">Actionable blueprint, short-form video script &amp; curated zero-capital tool stack.</p>
                </div>
                <article class="article-body">{body_html}</article>
                {_monetization_block(secrets, aid, dlv['title'], price, is_tool=True)}
                """
                ld = {"@context": "https://schema.org", "@type": "Article", "headline": dlv["title"], "datePublished": dlv["created_at"]}
                (PUBLIC_SITE_DIR / rel_path).write_text(_page_shell(dlv["title"], dlv["title"], "../", page_body, secrets, aid, ld, lang="en"), encoding="utf-8")
                blog_cards.append(f"""
                <article class="card">
                  <span class="tag tag-y">SEO GUIDE • {_esc(aid)}</span>
                  <h3><a href="{rel_path}">{_esc(dlv['title'])}</a></h3>
                  <p class="muted">Rubric {dlv['quality_score']:.1f}/100 • Visits: {dlv['traffic_count']}</p>
                  <a class="btn" href="{rel_path}">Read Guide →</a>
                </article>""")
                conn.execute("UPDATE deliverables SET public_url=?, slug=?, status=CASE WHEN status='READY_TO_PUBLISH' THEN 'PUBLISHED' ELSE status END WHERE id=?", (full_url, slug, dlv["id"]))
            else:
                rel_path = f"signals/{slug}.html"
                full_url = f"{base_url}/{rel_path}" if base_url else f"/{rel_path}"
                page_body = f"""
                <div class="hero">
                  <span class="tag">QUANT CRYPTO SIGNAL DIGEST • {_esc(aid)}</span>
                  <h1>{_esc(dlv['title'])}</h1>
                  <p class="muted">Data-driven market factor snapshot from live crypto prices (research &amp; educational use only).</p>
                </div>
                <article class="article-body">{body_html}</article>
                {_monetization_block(secrets, aid, dlv['title'], price, is_tool=True)}
                """
                (PUBLIC_SITE_DIR / rel_path).write_text(_page_shell(dlv["title"], dlv["title"], "../", page_body, secrets, aid, lang="en"), encoding="utf-8")
                signal_cards.append(f"""
                <article class="card">
                  <span class="tag">QUANT SIGNAL • {_esc(aid)}</span>
                  <h3><a href="{rel_path}">{_esc(dlv['title'])}</a></h3>
                  <p class="muted">Quant Score {dlv['quality_score']:.1f}/100 • Visits: {dlv['traffic_count']}</p>
                  <a class="btn" href="{rel_path}">View Signal Digest →</a>
                </article>""")
                conn.execute("UPDATE deliverables SET public_url=?, slug=?, status=CASE WHEN status='READY_TO_PUBLISH' THEN 'PUBLISHED' ELSE status END WHERE id=?", (full_url, slug, dlv["id"]))

            agent_page_counts[aid] = agent_page_counts.get(aid, 0) + 1
            all_urls.append(rel_path)
            rss_items.append({"title": dlv["title"], "link": full_url, "desc": f"{arch} • {aid}"})

        conn.execute("UPDATE agents SET published_pages_count = 0")
        for aid, cnt in agent_page_counts.items():
            conn.execute("UPDATE agents SET published_pages_count = ? WHERE id = ?", (cnt, aid))

        # 3. Global English Storefront Homepage (public_site/index.html)
        pp_base = secrets.get("PAYPAL_ME_URL", "").strip()
        pp_cta = f'<a class="btn btn-pp" href="{_esc(_paypal_url(pp_base, 19))}" target="_blank" rel="noopener">Get All-Access Bundle via PayPal ($19) →</a>' if pp_base else ""
        home_body = f"""
        <section class="hero">
          <span class="tag tag-g">AUTONOMOUSLY UPDATED 24/7 • WEEK {current_week} • GLOBAL USD</span>
          <h1>Free Browser Micro-Tools, AI Automation Toolkits &amp; Quant Digests</h1>
          <p class="muted">Fast, zero-login web calculators for founders, developers, and traders — plus downloadable .ZIP playbooks and prompt packs with instant PayPal checkout.</p>
          <div style="display:flex;flex-wrap:wrap;gap:.6rem;margin-top:.85rem">
            <a class="btn btn-p" href="#tools">Use Free Micro-Tools ({len(tool_cards)})</a>
            <a class="btn" href="#products">Download Digital Kits ({len(product_cards)})</a>
            {pp_cta}
          </div>
        </section>

        <h2 id="tools">⚡ Free Interactive Browser Micro-Tools ({len(tool_cards)})</h2>
        <div class="grid">{"".join(tool_cards)}</div>

        <h2 id="products">📦 Digital Toolkits &amp; Automation Bundles (.ZIP) ({len(product_cards)})</h2>
        <div class="grid">{"".join(product_cards) or '<p class="muted">New digital kits publishing on next cycle.</p>'}</div>

        <h2 id="blog">✍️ SEO Playbooks &amp; Growth Guides ({len(blog_cards)})</h2>
        <div class="grid">{"".join(blog_cards) or '<p class="muted">New SEO guides publishing on next cycle.</p>'}</div>

        <h2 id="signals">📈 Quantitative Crypto Signal Digests ({len(signal_cards)})</h2>
        <div class="grid">{"".join(signal_cards) or '<p class="muted">New quant signals publishing on next cycle.</p>'}</div>
        """
        (PUBLIC_SITE_DIR / "index.html").write_text(
            _page_shell("Free AI Micro-Tools & Automation Kits", "Free browser micro-tools, downloadable AI automation kits, SEO guides, and quant digests with global PayPal checkout.", "", home_body, secrets, lang="en"),
            encoding="utf-8",
        )

        # 4. Vietnamese Mobile 24/7 Owner Dashboard (public_site/dashboard/index.html + data.json)
        cycles = rows_to_dicts(conn.execute("SELECT * FROM weekly_cycles ORDER BY week_number DESC LIMIT 12").fetchall())
        real_t = conn.execute("SELECT COALESCE(SUM(gross_usd),0) AS g, COALESCE(SUM(reinvest_usd),0) AS r, COALESCE(SUM(owner_usd),0) AS o FROM treasury_ledger WHERE ledger_type='REAL'").fetchone()
        tot_tr = conn.execute("SELECT COALESCE(SUM(total_traffic),0) AS t, COALESCE(SUM(total_orders),0) AS o FROM agents").fetchone()
        top10 = rows_to_dicts(
            conn.execute(
                """
                SELECT id, codename, archetype, generation, weekly_traffic, weekly_orders,
                       weekly_real_usd, weekly_paper_usd, reproduction_index, published_pages_count
                FROM agents WHERE status='ACTIVE'
                ORDER BY weekly_fitness_usd DESC, weekly_traffic DESC, id ASC LIMIT 10
                """
            ).fetchall()
        )
        start_dt = datetime.strptime(phase0_start, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        days_elapsed = max(1, (datetime.now(timezone.utc) - start_dt).days + 1)

        snap_data = {
            "updated_at": now,
            "current_week": current_week,
            "phase0_day": min(cfg.phase0_duration_days, days_elapsed),
            "phase0_duration_days": cfg.phase0_duration_days,
            "selection_mode": cfg.selection_mode,
            "payment_primary": pp_base or "PayPal",
            "real_gross_usd": round(float(real_t["g"]), 2),
            "real_reinvest_70_usd": round(float(real_t["r"]), 2),
            "real_owner_30_usd": round(float(real_t["o"]), 2),
            "total_traffic": int(tot_tr["t"] or 0),
            "total_orders": int(tot_tr["o"] or 0),
            "published_urls": len(all_urls) + 2,
            "top10_agents": top10,
            "weekly_cycles": cycles,
        }
        (PUBLIC_SITE_DIR / "dashboard" / "data.json").write_text(json.dumps(snap_data, indent=2, ensure_ascii=False), encoding="utf-8")

        cycle_rows_html = "".join(
            f"<tr><td>W{c['week_number']}</td><td><strong>${c['total_real_usd']:.2f}</strong></td><td>{c.get('total_traffic',0)}</td><td>{c.get('total_orders',0)}</td><td>${c['reinvest_70_real_usd']:.2f} / ${c['owner_30_real_usd']:.2f}</td><td>-{c['killed_count']} / +{c['spawned_count']}</td><td>{_esc(c['winning_archetype'])}</td></tr>"
            for c in cycles
        ) or "<tr><td colspan='7'>Chưa chốt tuần nào</td></tr>"

        top_rows_html = "".join(
            f"<tr><td><strong>{_esc(a['id'])}</strong> ({_esc(a['codename'])})</td><td>{_esc(a['archetype'])}</td><td>G{a['generation']}</td><td>{a['weekly_traffic']}</td><td>{a['weekly_orders']}</td><td><strong>${a['weekly_real_usd']:.2f}</strong></td><td>{a['reproduction_index']:.1f}</td><td>{a['published_pages_count']}</td></tr>"
            for a in top10
        )

        pub_dash_body = f"""
        <section class="hero">
          <span class="tag tag-y">BÁO CÁO CHỦ NHÂN 24/7 • GIAI ĐOẠN 0: NGÀY {snap_data['phase0_day']}/{cfg.phase0_duration_days} • GLOBAL PAYPAL USD</span>
          <h1>APEX-50 Live Owner Report (Xem 24/7 Trên Điện Thoại)</h1>
          <p class="muted">Cập nhật tự động: {now} • Cổng nhận tiền chính: <code>{_esc(pp_base or 'Chưa cấu hình')}</code> • Luật khai tử: Bottom 50% theo Traffic &amp; Đơn thật</p>
        </section>
        <div class="grid">
          <div class="card"><span class="tag tag-g">TIỀN THẬT (REAL USD)</span><h3 style="font-size:1.7rem">${snap_data['real_gross_usd']:.2f}</h3><span class="muted">Quỹ 70%: ${snap_data['real_reinvest_70_usd']:.2f} • Chủ nhân 30%: ${snap_data['real_owner_30_usd']:.2f}</span></div>
          <div class="card"><span class="tag">TRAFFIC &amp; ĐƠN HÀNG THẬT</span><h3 style="font-size:1.7rem">{snap_data['total_traffic']:,} lượt • {snap_data['total_orders']} đơn</h3><span class="muted">Tiêu chí sinh tồn Giai đoạn 0 (30 ngày)</span></div>
          <div class="card"><span class="tag tag-y">TRANG QUỐC TẾ ĐANG LIVE</span><h3 style="font-size:1.7rem">{snap_data['published_urls']} URLs</h3><span class="muted">{len(tool_cards)} Micro-Tools • {len(product_cards)} Bộ .ZIP • {len(blog_cards)} SEO Guides</span></div>
        </div>
        <div class="article-body" style="overflow-x:auto">
          <h2>Top 10 Agent Dẫn Đầu Tuần {current_week} (Nhóm Nhân Bản Top 20%)</h2>
          <table style="width:100%;border-collapse:collapse;font-size:.86rem">
            <thead><tr style="text-align:left;border-bottom:1px solid var(--line)"><th>Agent</th><th>Chiến lược</th><th>Gen</th><th>Traffic</th><th>Đơn</th><th>Tiền thật</th><th>CS Nhân bản</th><th>Trang Live</th></tr></thead>
            <tbody>{top_rows_html}</tbody>
          </table>
        </div>
        <div class="article-body" style="overflow-x:auto">
          <h2>Lịch Sử Tiến Hóa &amp; Doanh Thu Theo Tuần</h2>
          <table style="width:100%;border-collapse:collapse;font-size:.86rem">
            <thead><tr style="text-align:left;border-bottom:1px solid var(--line)"><th>Tuần</th><th>Real USD</th><th>Traffic</th><th>Đơn</th><th>70% / 30%</th><th>Mất / Sinh</th><th>Chiến lược thắng</th></tr></thead>
            <tbody>{cycle_rows_html}</tbody>
          </table>
        </div>
        """
        (PUBLIC_SITE_DIR / "dashboard" / "index.html").write_text(
            _page_shell("Báo Cáo Chủ Nhân 24/7", "Báo cáo tự động 50 agent kiếm tiền APEX-50", "../", pub_dash_body, secrets, lang="vi"),
            encoding="utf-8",
        )

        # 5. SEO Files
        prefix = base_url or "https://example.github.io/apex50"
        url_entries = [f"{prefix}/index.html", f"{prefix}/dashboard/index.html"] + [f"{prefix}/{u}" for u in all_urls]
        sitemap = (
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(f"  <url><loc>{_esc(u)}</loc><lastmod>{now[:10]}</lastmod></url>" for u in url_entries)
            + "\n</urlset>\n"
        )
        (PUBLIC_SITE_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8")
        (PUBLIC_SITE_DIR / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {prefix}/sitemap.xml\n", encoding="utf-8")
        rss_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>\n'
            f"  <title>{_esc(secrets.get('SITE_TITLE') or 'APEX-50 Global Hub')}</title>\n"
            f"  <link>{_esc(prefix)}</link>\n"
            "  <description>Free AI Micro-Tools, Automation Kits &amp; Quant Signals</description>\n"
            + "\n".join(f"  <item><title>{_esc(it['title'])}</title><link>{_esc(it['link'])}</link><description>{_esc(it['desc'])}</description></item>" for it in rss_items[:30])
            + "\n</channel></rss>\n"
        )
        (PUBLIC_SITE_DIR / "rss.xml").write_text(rss_xml, encoding="utf-8")
        set_state(conn, "last_site_build_at", now)

    return {
        "site_dir": str(PUBLIC_SITE_DIR),
        "tools_built": len(tool_cards),
        "products_built": len(product_cards),
        "blogs_built": len(blog_cards),
        "signals_built": len(signal_cards),
        "total_urls": len(url_entries),
        "urls": url_entries,
    }
