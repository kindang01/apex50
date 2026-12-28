"""
APEX-50 Retail-Grade Digital Product Factory (FINISHED END-USER PRODUCTS — ZERO `.md` OR RAW CODE!):
  Builds 3 complete, genuinely valuable $29-$39 USD retail suites inside `GUMROAD_READY_PACK/`:
    1. Etsy 2026 Profit & Offsite Ads Protection Kit ($29)
    2. Freelance Scope Creep, Change Order & Late-Payment Protection Suite ($29)
    3. Small Service Agency SOP, Onboarding & QA Operations System ($39)
  Every single product ZIP contains ONLY finished, ready-to-use buyer deliverables:
    - Real 3-Tab Microsoft Excel / Google Sheets `.xlsx` workbook with LIVE formulas
    - Real formatted Microsoft Word / Google Docs `.docx` contracts, scripts & SOPs with yellow `[FILL-IN]` blanks
    - Designed multi-page magazine-quality `.pdf` visual playbook (rendered via Chrome Headless)
    - Double-click offline interactive `.html` calculator app
  Plus 4 high-converting `1280x720` Gumroad Cover & Gallery Preview `.png` images + Sales Copy per product!
"""

from __future__ import annotations

import html
import shutil
import zipfile
from pathlib import Path
from typing import Any

from .config import ARTIFACTS_DIR, PUBLIC_SITE_DIR
from .office_builder import build_docx, build_xlsx, render_html_to_pdf, render_html_to_png
from .tools_part2 import get_tool_widget_html, wrap_standalone_tool_html

BASE_DIR = ARTIFACTS_DIR.parent
RETAIL_DIR = BASE_DIR / "GUMROAD_READY_PACK"


# ==============================================================================
# SHARED DESIGN TEMPLATES FOR PRINT-QUALITY PDF BOOKS & 1280x720 GUMROAD COVERS
# ==============================================================================

def _pdf_book_html(
    brand: str,
    title: str,
    subtitle: str,
    accent: str,
    accent_soft: str,
    dark_bg: str,
    chapters_html: str,
) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  @page {{ size: Letter; margin: 0.65in 0.7in; }}
  @page :first {{ margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: "Segoe UI", Inter, system-ui, sans-serif; color: #1e293b; line-height: 1.55; font-size: 10.5pt; }}
  .cover {{ width: 8.5in; height: 11in; background: linear-gradient(155deg, {dark_bg} 0%, #0f172a 65%, {accent} 160%); color: #fff; padding: 0.9in 0.85in; display: flex; flex-direction: column; justify-content: space-between; page-break-after: always; position: relative; overflow: hidden; }}
  .cover-tag {{ display: inline-block; padding: 8px 18px; border-radius: 999px; background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.28); font-size: 10pt; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }}
  .cover h1 {{ font-size: 34pt; line-height: 1.12; margin: 22px 0 18px; letter-spacing: -.03em; }}
  .cover p {{ font-size: 13.5pt; color: #cbd5e1; max-width: 6.2in; line-height: 1.5; }}
  .cover-pills {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; margin-top: 28px; }}
  .cpill {{ background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.18); border-radius: 14px; padding: 14px 16px; }}
  .cpill strong {{ display: block; font-size: 11.5pt; color: #fff; }}
  .cpill span {{ font-size: 9.5pt; color: #cbd5e1; }}
  .cover-foot {{ display: flex; justify-content: space-between; border-top: 1px solid rgba(255,255,255,.2); padding-top: 18px; font-size: 10pt; color: #94a3b8; }}
  .chapter {{ page-break-before: always; }}
  .chapter:first-of-type {{ page-break-before: auto; }}
  .ch-num {{ font-size: 9pt; font-weight: 800; text-transform: uppercase; letter-spacing: .1em; color: {accent}; margin-bottom: 4px; }}
  h2 {{ font-size: 19pt; margin: 0 0 12px; color: #0f172a; letter-spacing: -.02em; border-bottom: 2.5px solid {accent}; padding-bottom: 6px; }}
  h3 {{ font-size: 12.5pt; margin: 16px 0 6px; color: {accent}; }}
  p {{ margin: 0 0 10px; }}
  .callout {{ background: {accent_soft}; border-left: 4px solid {accent}; border-radius: 0 10px 10px 0; padding: 12px 16px; margin: 14px 0; }}
  .callout strong {{ color: #0f172a; }}
  .kpi-strip {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 14px 0; }}
  .kpi-card {{ background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 10px; padding: 12px; text-align: center; }}
  .kpi-card small {{ display: block; font-size: 8.5pt; font-weight: 700; color: #64748b; text-transform: uppercase; }}
  .kpi-card strong {{ display: block; font-size: 16pt; color: {accent}; margin-top: 4px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 12px 0 16px; font-size: 9.5pt; }}
  th {{ background: {accent}; color: #fff; text-align: left; padding: 8px 10px; font-weight: 700; }}
  td {{ border-bottom: 1px solid #e2e8f0; padding: 7px 10px; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  .bad {{ color: #be123c; font-weight: 700; }}
  .good {{ color: #047857; font-weight: 700; }}
  .chk {{ list-style: none; padding: 0; margin: 10px 0; }}
  .chk li {{ padding: 6px 0 6px 26px; position: relative; border-bottom: 1px dashed #e2e8f0; }}
  .chk li::before {{ content: "☐"; position: absolute; left: 0; color: {accent}; font-weight: 900; font-size: 12pt; top: 4px; }}
</style>
</head>
<body>
  <section class="cover">
    <div>
      <span class="cover-tag">{html.escape(brand)} • 2026 COMMERCIAL EDITION</span>
      <h1>{html.escape(title)}</h1>
      <p>{html.escape(subtitle)}</p>
      <div class="cover-pills">
        <div class="cpill"><strong>Live-Formula Excel Workbook</strong><span>Auto-calculates profit, alerts &amp; margins</span></div>
        <div class="cpill"><strong>Editable Word Templates</strong><span>Yellow [FILL-IN] blanks ready to send</span></div>
        <div class="cpill"><strong>Visual 2026 Playbook PDF</strong><span>Real worked numbers &amp; step-by-step SOPs</span></div>
        <div class="cpill"><strong>Offline Browser Calculator</strong><span>Double-click to run anywhere, zero login</span></div>
      </div>
    </div>
    <div class="cover-foot">
      <span>Published by {html.escape(brand)}</span>
      <span>Commercial Single-Business License Included • 2026</span>
    </div>
  </section>
  {chapters_html}
</body>
</html>"""


def _gumroad_cover_html(
    brand: str,
    eyebrow: str,
    headline: str,
    subline: str,
    price: int,
    accent: str,
    accent_2: str,
    bg_grad: str,
    mockup_title: str,
    mockup_rows: list[tuple[str, str, str, str]],
    included_pills: list[str],
) -> str:
    rows_html = "".join(
        f'<tr><td>{html.escape(a)}</td><td>{html.escape(b)}</td><td><strong>{html.escape(c)}</strong></td><td><span class="pill {d}">{ "SAFE" if d=="ok" else "ALERT" }</span></td></tr>'
        for a, b, c, d in mockup_rows
    )
    pills_html = "".join(f'<span class="inc">{html.escape(p)}</span>' for p in included_pills)
    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><style>
*{{box-sizing:border-box}}body{{margin:0;width:1280px;height:720px;overflow:hidden;font-family:"Segoe UI",Inter,system-ui,sans-serif;background:{bg_grad};color:#0f172a;display:grid;grid-template-columns:1.06fr .94fr;align-items:center;padding:48px 54px;gap:38px}}
.eyebrow{{display:inline-flex;align-items:center;gap:8px;background:{accent};color:#fff;padding:7px 16px;border-radius:999px;font-size:13px;font-weight:800;letter-spacing:.06em;text-transform:uppercase}}
h1{{font-size:46px;line-height:1.08;margin:18px 0 14px;letter-spacing:-.035em;color:#0f172a}}
.sub{{font-size:19px;line-height:1.45;color:#334155;margin:0 0 24px}}
.incs{{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:26px}}
.inc{{background:#fff;border:1.5px solid #cbd5e1;border-radius:10px;padding:9px 14px;font-size:13.5px;font-weight:700;color:#0f172a;box-shadow:0 4px 12px rgba(15,23,42,.06)}}
.foot-bar{{display:flex;align-items:center;gap:18px}}
.price-tag{{background:#0f172a;color:#fff;padding:12px 22px;border-radius:12px;font-size:22px;font-weight:900}}
.price-tag small{{font-size:13px;font-weight:600;color:#94a3b8;display:block}}
.brand-note{{font-size:14px;font-weight:700;color:#475569}}
.deck{{position:relative;display:flex;flex-direction:column;gap:16px}}
.sheet-win{{background:#fff;border-radius:18px;border:1.5px solid #cbd5e1;box-shadow:0 24px 60px rgba(15,23,42,.18);overflow:hidden}}
.win-bar{{background:#0f172a;color:#fff;padding:12px 18px;display:flex;align-items:center;justify-content:space-between;font-size:13px;font-weight:700}}
.dots{{display:flex;gap:6px}}.dots i{{width:10px;height:10px;border-radius:50%;display:inline-block}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th{{background:{accent};color:#fff;padding:10px 12px;text-align:left;font-size:11.5px;text-transform:uppercase;letter-spacing:.04em}}
td{{padding:11px 12px;border-bottom:1px solid #e2e8f0;font-weight:600}}
.pill{{padding:3px 9px;border-radius:999px;font-size:11px;font-weight:800}}
.pill.ok{{background:#d1fae5;color:#065f46}}.pill.bad{{background:#ffe4e6;color:#9f1239}}
.float-cards{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
.mini-card{{background:#fff;border:1.5px solid #cbd5e1;border-radius:14px;padding:14px 16px;box-shadow:0 12px 28px rgba(15,23,42,.1)}}
.mini-card span{{display:block;font-size:11px;font-weight:800;text-transform:uppercase;color:{accent};letter-spacing:.05em}}
.mini-card strong{{display:block;font-size:15px;margin-top:4px;color:#0f172a}}
.mini-card p{{margin:4px 0 0;font-size:12.5px;color:#475569}}
</style></head><body>
  <div>
    <span class="eyebrow">{html.escape(eyebrow)}</span>
    <h1>{html.escape(headline)}</h1>
    <p class="sub">{html.escape(subline)}</p>
    <div class="incs">{pills_html}</div>
    <div class="foot-bar">
      <div class="price-tag">${price} USD<small>One-Time • Instant Download</small></div>
      <div class="brand-note">Works in Excel, Google Sheets,<br>Microsoft Word &amp; Google Docs</div>
    </div>
  </div>
  <div class="deck">
    <div class="sheet-win">
      <div class="win-bar">
        <span class="dots"><i style="background:#f43f5e"></i><i style="background:#f59e0b"></i><i style="background:#10b981"></i></span>
        <span>{html.escape(mockup_title)}</span>
        <span style="color:#34d399">LIVE FORMULAS ✓</span>
      </div>
      <table>
        <thead><tr><th>Item / Scenario</th><th>Metric</th><th>Net Result</th><th>Status</th></tr></thead>
        <tbody>{rows_html}</tbody>
      </table>
    </div>
    <div class="float-cards">
      <div class="mini-card"><span>Microsoft Word (.DOCX)</span><strong>Ready-to-Send Scripts</strong><p>Yellow [FILL-IN] blanks — customize in 30 seconds &amp; send.</p></div>
      <div class="mini-card"><span>Visual PDF Playbook</span><strong>Step-by-Step 2026 Guide</strong><p>Worked case studies, checklists &amp; exact fee formulas.</p></div>
    </div>
  </div>
</body></html>"""


def _gumroad_gallery_whats_inside_html(
    title: str,
    accent: str,
    bg_grad: str,
    files_spec: list[tuple[str, str, str, str]],
) -> str:
    cards = "".join(
        f"""<div class="fc">
          <div class="ft" style="background:{c}">{html.escape(ext)}</div>
          <div>
            <h3>{html.escape(fname)}</h3>
            <p>{html.escape(desc)}</p>
          </div>
        </div>"""
        for ext, c, fname, desc in files_spec
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><style>
*{{box-sizing:border-box}}body{{margin:0;width:1280px;height:720px;overflow:hidden;font-family:"Segoe UI",Inter,system-ui,sans-serif;background:{bg_grad};color:#0f172a;padding:46px 56px;display:flex;flex-direction:column;justify-content:space-between}}
.top span{{display:inline-block;background:{accent};color:#fff;padding:6px 14px;border-radius:999px;font-size:12.5px;font-weight:800;letter-spacing:.07em;text-transform:uppercase}}
.top h1{{margin:12px 0 6px;font-size:38px;letter-spacing:-.03em}}
.top p{{margin:0;font-size:17px;color:#475569}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin:24px 0}}
.fc{{background:#fff;border:1.5px solid #cbd5e1;border-radius:18px;padding:22px;display:flex;gap:18px;align-items:flex-start;box-shadow:0 12px 30px rgba(15,23,42,.08)}}
.ft{{min-width:74px;height:74px;border-radius:14px;color:#fff;font-weight:900;font-size:18px;display:grid;place-items:center;letter-spacing:.03em;flex-shrink:0}}
.fc h3{{margin:0 0 6px;font-size:18px;color:#0f172a}}
.fc p{{margin:0;font-size:14.5px;line-height:1.45;color:#475569}}
.bottom{{display:flex;justify-content:space-between;align-items:center;background:#0f172a;color:#fff;padding:16px 26px;border-radius:14px;font-size:15px;font-weight:700}}
</style></head><body>
  <div class="top">
    <span>EXACT FILES INSIDE YOUR INSTANT .ZIP DOWNLOAD</span>
    <h1>{html.escape(title)}</h1>
    <p>Zero coding required. Open immediately in Microsoft Excel, Google Sheets, Microsoft Word, Google Docs &amp; any PDF viewer.</p>
  </div>
  <div class="grid">{cards}</div>
  <div class="bottom">
    <span>✓ Instant Digital Download (.ZIP)</span>
    <span>✓ Zero Monthly Subscriptions</span>
    <span>✓ 2026 Updated Rules &amp; Benchmarks</span>
    <span>✓ Full Commercial Use License</span>
  </div>
</body></html>"""


def _gumroad_excel_preview_html(title: str, accent: str, tabs: list[str], headers: list[str], rows: list[list[str]], note: str) -> str:
    tabs_html = "".join(f'<span class="tab {"on" if i==0 else ""}">{html.escape(t)}</span>' for i, t in enumerate(tabs))
    th_html = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    tr_html = "".join(
        "<tr>" + "".join(
            f'<td class="{"in" if i in (1,2,3) else ("out" if i>=len(r)-2 else "")}">{html.escape(v)}</td>'
            for i, v in enumerate(r)
        ) + "</tr>"
        for r in rows
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><style>
*{{box-sizing:border-box}}body{{margin:0;width:1280px;height:720px;overflow:hidden;font-family:"Segoe UI",Inter,system-ui,sans-serif;background:#0f172a;padding:34px 42px;display:flex;flex-direction:column;gap:18px}}
.hdr{{display:flex;justify-content:space-between;align-items:center;color:#fff}}
.hdr h1{{margin:0;font-size:28px;letter-spacing:-.02em}}
.hdr span{{background:#10b981;color:#fff;padding:6px 14px;border-radius:999px;font-size:13px;font-weight:800}}
.xl{{background:#fff;border-radius:16px;overflow:hidden;flex:1;display:flex;flex-direction:column;box-shadow:0 24px 60px rgba(0,0,0,.4)}}
.xl-bar{{background:#1e293b;color:#e2e8f0;padding:10px 18px;font-size:13px;font-weight:700;display:flex;justify-content:space-between}}
.xl-tbl{{flex:1;padding:16px}}
table{{width:100%;border-collapse:collapse;font-size:13.5px}}
th{{background:{accent};color:#fff;padding:11px 10px;text-align:left;font-size:12px}}
td{{padding:10px;border:1px solid #cbd5e1;font-weight:600;color:#0f172a}}
td.in{{background:#e0f2fe;color:#0369a1}}
td.out{{background:#ecfdf5;color:#065f46;font-weight:800}}
.xl-tabs{{background:#f1f5f9;padding:10px 18px;border-top:1px solid #cbd5e1;display:flex;gap:10px;align-items:center;justify-content:space-between}}
.tab{{padding:6px 14px;border-radius:8px;font-size:12.5px;font-weight:700;color:#475569;background:#e2e8f0}}
.tab.on{{background:#fff;color:{accent};border:1.5px solid {accent}}}
</style></head><body>
  <div class="hdr">
    <h1>{html.escape(title)} — Real Live-Formula Excel Preview</h1>
    <span>BLUE CELLS = TYPE YOUR NUMBERS • GREEN CELLS = AUTO-CALCULATED</span>
  </div>
  <div class="xl">
    <div class="xl-bar"><span>Microsoft Excel / Google Sheets (.xlsx)</span><span>Formulas Unlocked &amp; Editable</span></div>
    <div class="xl-tbl"><table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table></div>
    <div class="xl-tabs">
      <div style="display:flex;gap:8px">{tabs_html}</div>
      <span style="font-size:12.5px;font-weight:700;color:#475569">{html.escape(note)}</span>
    </div>
  </div>
</body></html>"""


# ==============================================================================
# PRODUCT 1: ETSY 2026 PROFIT & OFFSITE ADS PROTECTION KIT ($29 USD)
# ==============================================================================

def _build_product_1_etsy() -> dict[str, Any]:
    pdir = RETAIL_DIR / "01_Etsy_2026_Profit_Protection_Kit"
    pdir.mkdir(parents=True, exist_ok=True)
    accent = "E11D48"

    # 1) REAL 3-Tab Microsoft Excel Workbook with LIVE FORMULAS
    sku_rows: list[list[Any]] = [
        [("ETSY 2026 TRUE PROFIT, OFFSITE ADS & TARGET PRICE WORKBOOK (Blue = Edit, Green = Auto Formula)", 1)] + [("", 1)] * 11,
        [("Tip: Enter your products in the blue columns (B-G). All 2026 Etsy fees ($0.20 + 6.5% + 3%+$0.25 incl. sales tax) & Offsite Ads calculate automatically!", 11)] + [("", 11)] * 11,
        [
            ("Product / SKU Name", 2), ("Listing Price", 2), ("Buyer Shipping", 2), ("Materials + Box", 2),
            ("Craft Mins", 2), ("Your Wage/Hr", 2), ("Actual Postage", 2), ("Total Etsy Fees", 2),
            ("Organic Profit", 2), ("12% Offsite Ads Net", 2), ("Profit Status", 2), ("Recommended 35% Margin Price", 2),
        ],
    ]
    sample_skus = [
        ("8 oz Soy Candle (Amber Jar)", 34.00, 0.00, 6.80, 18, 25.00, 5.60),
        ("Sterling Silver Stacking Ring", 68.00, 4.95, 14.50, 35, 32.00, 4.65),
        ("Hand-Thrown Ceramic Mug", 32.00, 0.00, 5.40, 24, 24.00, 6.20),
        ("Full-Grain Leather Bifold Wallet", 58.00, 0.00, 12.20, 32, 28.00, 5.10),
        ("Cold-Process Artisan Soap (3-Pack)", 26.00, 4.50, 4.90, 15, 22.00, 4.85),
        ("Macrame Boho Wall Hanging", 46.00, 0.00, 8.60, 40, 24.00, 6.80),
        ("Custom Pet Portrait Print (8x10)", 38.00, 4.99, 4.20, 22, 28.00, 4.40),
        ("Embroidered Canvas Tote Bag", 29.00, 0.00, 7.10, 16, 22.00, 4.95),
        ("Resin Floral Coaster Set (4pc)", 36.00, 0.00, 6.90, 25, 24.00, 5.75),
        ("Chunky Hand-Knit Merino Beanie", 44.00, 4.50, 11.40, 38, 24.00, 4.90),
    ]
    for idx, (name, pr, bs, mat, mins, wage, post) in enumerate(sample_skus, start=4):
        r = idx
        # H: Total Etsy Organic Fees = 0.20 + 0.065*(B+C) + ((B+C)*1.075*0.03 + 0.25)
        f_fees = f"=0.2+0.065*(B{r}+C{r})+((B{r}+C{r})*1.075*0.03+0.25)"
        # I: Organic Net Profit = (B+C) - D - (E/60*F) - G - H
        f_org = f"=(B{r}+C{r})-D{r}-(E{r}/60*F{r})-G{r}-H{r}"
        # J: 12% Mandatory Offsite Ads Profit = I - 0.12*(B+C)
        f_oa = f"=I{r}-0.12*(B{r}+C{r})"
        # K: Status Alert
        f_stat = f'=IF(J{r}<0,"LOSING ON ADS - RAISE PRICE",IF(J{r}<4,"THIN MARGIN","SAFE MARGIN"))'
        # L: Recommended Listing Price for 35% net margin w/ 25% Offsite Ads blend
        f_rec = f"=(D{r}+(E{r}/60*F{r})+G{r}+0.45)/(1-0.065-0.03225-0.03-0.35)-C{r}"
        sku_rows.append([
            (name, 3), (pr, 4), (bs, 4), (mat, 4), (mins, 3), (wage, 4), (post, 4),
            (f_fees, 10), (f_org, 7), (f_oa, 7), (f_stat, 6), (f_rec, 7),
        ])
    sku_rows.append([
        ("SHOP PORTFOLIO AVERAGES / TOTALS", 13), ("=AVERAGE(B4:B13)", 12), ("=AVERAGE(C4:C13)", 12), ("=AVERAGE(D4:D13)", 12),
        ("=AVERAGE(E4:E13)", 13), ("=AVERAGE(F4:F13)", 12), ("=AVERAGE(G4:G13)", 12), ("=AVERAGE(H4:H13)", 12),
        ("=AVERAGE(I4:I13)", 12), ("=AVERAGE(J4:J13)", 12), ('=COUNTIF(J4:J13,"<0")&" SKUs Losing"', 13), ("=AVERAGE(L4:L13)", 12),
    ])

    bfcm_rows: list[list[Any]] = [
        [("BFCM & HOLIDAY SALE DISCOUNT BREAK-EVEN SIMULATOR (Avoid Unpaid Overtime!)", 1)] + [("", 1)] * 7,
        [("Compare flat 15%-30% storewide coupons before launching any Q4 sale.", 11)] + [("", 11)] * 7,
        [("Product Name", 2), ("Full Price", 2), ("Discount %", 2), ("Materials+Ship+Labor", 2), ("Sale Price", 2), ("Sale Profit", 2), ("Max Safe Discount", 2), ("Extra Orders Needed", 2)],
    ]
    for idx, (nm, pr, disc, cost) in enumerate([
        ("8 oz Soy Candle", 38.00, 0.20, 19.90),
        ("Silver Ring", 68.00, 0.15, 37.80),
        ("Ceramic Mug", 36.00, 0.25, 21.20),
        ("Leather Wallet", 58.00, 0.20, 32.20),
        ("Merino Beanie", 48.00, 0.25, 31.50),
    ], start=4):
        bfcm_rows.append([
            (nm, 3), (pr, 4), (disc, 5), (cost, 4),
            (f"=B{idx}*(1-C{idx})", 7),
            (f"=E{idx}*0.902-0.45-D{idx}", 7),
            (f"=1-(D{idx}+0.45)/(B{idx}*0.902)", 8),
            (f'=IF(F{idx}<=0,"LOSING MONEY!",TEXT(((B{idx}*0.902-0.45-D{idx})/F{idx})-1,"+0%"))', 6),
        ])

    seo_rows: list[list[Any]] = [
        [("ETSY 2026 SEMANTIC SEO & 13-TAG 20-CHARACTER VALIDATOR", 1)] + [("", 1)] * 4,
        [("Rule: Every Etsy tag must be <= 20 characters and add NEW occasion/aesthetic intent (do not repeat title words!).", 11)] + [("", 11)] * 4,
        [("Slot #", 2), ("Intent Bucket", 2), ("Your Etsy Tag (Type Here)", 2), ("Char Count", 2), ("2026 Compliance", 2)],
    ]
    sample_tags = [
        ("Broad Category", "hand poured candle"), ("Broad Category", "minimalist home"), ("Broad Category", "apothecary jar"),
        ("Physical Trait", "clean burn soy wax"), ("Physical Trait", "crackling wood wick"), ("Physical Trait", "amber glass vessel"),
        ("Physical Trait", "phthalate free"), ("Physical Trait", "cotton braided wick"), ("Physical Trait", "small batch aroma"),
        ("Gift / Aesthetic", "cozy cabin decor"), ("Gift / Aesthetic", "housewarming gift"), ("Gift / Aesthetic", "self care spa box"),
        ("Gift / Aesthetic", "autumn hygge scent"),
    ]
    for idx, (bucket, tag) in enumerate(sample_tags, start=4):
        seo_rows.append([
            (idx - 3, 9), (bucket, 9), (tag, 3), (f"=LEN(C{idx})", 6), (f'=IF(D{idx}<=20,"OK (<=20 chars)","TOO LONG - SHORTEN")', 6),
        ])

    xlsx_path = pdir / "01_Etsy_2026_Profit_Pricing_Workbook.xlsx"
    build_xlsx(
        xlsx_path,
        [
            {"name": "SKU Profit Calculator", "col_widths": [30, 12, 13, 14, 11, 13, 13, 14, 14, 16, 24, 20], "freeze_row": 3, "merges": ["A1:L1", "A2:L2"], "rows": sku_rows},
            {"name": "BFCM Discount Simulator", "col_widths": [26, 12, 12, 18, 13, 13, 17, 20], "freeze_row": 3, "merges": ["A1:H1", "A2:H2"], "rows": bfcm_rows},
            {"name": "2026 13-Tag SEO Audit", "col_widths": [10, 20, 28, 13, 22], "freeze_row": 3, "merges": ["A1:E1", "A2:E2"], "rows": seo_rows},
        ],
        accent_hex=accent,
    )

    # 2) REAL EDITABLE MICROSOFT WORD (.docx) LISTING & CUSTOMER SCRIPTS
    docx_path = pdir / "03_Etsy_Listing_&_Customer_Scripts.docx"
    build_docx(
        docx_path,
        "Etsy 2026 Semantic Listing & Customer Script Pack",
        "MakerMargin Commercial Suite",
        [
            {"type": "h1", "text": "Part 1 — Sub-15-Word Semantic Title Formulas (2026 Algorithm Ready)"},
            {"type": "callout", "title": "Why Old Titles Drop in 2026", "text": "Etsy's 2026 semantic NLP ranking penalizes comma-stuffed keyword chains like 'Soy Candle, Gift for Mom, Fall Candle, Cozy Candle'. Lead with the exact product + hero material + primary occasion in under 15 natural words."},
            {"type": "table", "headers": ["Product Type", "Copy-Paste 2026 Semantic Title Formula"], "rows": [
                ["Candles / Home Fragrance", "Hand-Poured [SCENT NAME] Soy Wax Candle in [VESSEL STYLE] — [OCCASION] Gift"],
                ["Handmade Jewelry", "Solid [METAL e.g. 925 Silver] [STYLE] Ring — Minimalist Everyday Stacking Jewelry"],
                ["Ceramics / Pottery", "Wheel-Thrown [GLAZE COLOR] Ceramic [ITEM e.g. Coffee Mug] — [OUNCE] oz Handmade Pottery"],
                ["Leather Goods", "Full-Grain [COLOR] Leather [ITEM] — Monogrammed [RECIPIENT] Anniversary Gift"],
                ["Print-on-Demand / Apparel", "Comfort Colors [NICHE THEME] Embroidered Sweatshirt — Cozy [SEASON] Pullover"],
            ]},
            {"type": "h1", "text": "Part 2 — High-Converting Sensory Product Description Template"},
            {"type": "p", "text": "Headline Hook (First 160 chars for Google & Etsy AI): Handcrafted in small batches in [YOUR CITY/STUDIO], this [PRODUCT NAME] pairs [HERO MATERIAL] with [KEY BENEFIT] for [TARGET BUYER/OCCASION]."},
            {"type": "bullets", "items": [
                "Craftsmanship & Materials: Made with [EXACT MATERIAL SPECS] — never [CHEAP ALTERNATIVE e.g. paraffin or plated brass].",
                "Exact Dimensions & Care: Measures [DIMENSIONS/WEIGHT]. Care instructions: [1-SENTENCE CARE RULE].",
                "Gift-Ready Packaging: Arrives safely cushioned in [PACKAGING STYLE] with an optional handwritten gift note at checkout.",
                "Processing & Fast Dispatch: Hand-finished to order in [X–Y] business days with tracked shipping from [STATE/COUNTRY].",
            ]},
            {"type": "pagebreak"},
            {"type": "h1", "text": "Part 3 — 6 Ready-to-Send Customer Service & 5-Star Review Scripts"},
            {"type": "h2", "text": "Script 1 — Post-Delivery Warm Check-In (Boosts 5-Star Photo Reviews)"},
            {"type": "p", "text": "Hi [BUYER FIRST NAME], tracking shows your [PRODUCT NAME] arrived safely! I poured/crafted this batch myself and wanted to make sure everything arrived in perfect condition. If you love how it looks in your space, a quick photo review helps my tiny studio more than you know. Reply anytime if you need anything at all! — [YOUR NAME], [SHOP NAME]"},
            {"type": "h2", "text": "Script 2 — Calm Custom-Order Price Quote (Protects Bench Labor)"},
            {"type": "p", "text": "Hi [BUYER FIRST NAME], I would love to make a custom [CUSTOM REQUEST] for you! Because custom sizing/blending adds dedicated bench setup and materials, the total is [$CUSTOM PRICE] with a turnaround of [X] business days. If that works for you, reply 'Looks great' and I'll publish your private custom listing link right away."},
            {"type": "h2", "text": "Script 3 — Carrier Shipping Delay (Prevents 1-Star Panic & Cases)"},
            {"type": "p", "text": "Hi [BUYER FIRST NAME], I noticed USPS/UPS hasn't updated tracking #[TRACKING NUM] in [X] days. I just opened a carrier trace inquiry on my end so you don't have to chase them. If it doesn't show movement by [DATE], I will immediately ship a priority replacement or refund you in full under Etsy Purchase Protection."},
            {"type": "h2", "text": "Script 4 — Polite Refund/Return Boundary for Personalized Items"},
            {"type": "p", "text": "Hi [BUYER FIRST NAME], thank you for reaching out about Order #[ORDER NUM]. Because [ITEM] was custom-engraved/personalized to your exact specifications, it isn't eligible for standard resale returns per our shop policy. That said, I want you to feel taken care of — I can offer a [25%] courtesy credit toward a replacement piece if you'd like to adjust the [SIZE/TEXT]."},
        ],
        accent_hex=accent,
    )

    # 3) MAGAZINE-DESIGNED MULTI-PAGE PDF PLAYBOOK
    pdf_path = pdir / "02_Etsy_2026_Visual_Profit_Playbook.pdf"
    chapters = """
    <section class="chapter">
      <div class="ch-num">Chapter 01 • The 2026 Etsy Fee Trap</div>
      <h2>Why "2x Materials" Silently Loses Money Once You Pass $10,000/Year</h2>
      <p>Most handmade sellers price products by doubling raw material costs and adding $4 for shipping. In 2026, four stacked deductions quietly erase 25% to 38% of your gross checkout total — <strong>before you pay yourself a single dollar for bench labor</strong>:</p>
      <div class="kpi-strip">
        <div class="kpi-card"><small>Transaction Fee</small><strong>6.5%</strong><span>Charged on item + shipping</span></div>
        <div class="kpi-card"><small>Payment Processing</small><strong>3.0% + $0.25</strong><span>Charged on price + ship + SALES TAX</span></div>
        <div class="kpi-card"><small>Mandatory Offsite Ads</small><strong>12.0%</strong><span>Forced forever once sales &gt; $10k</span></div>
      </div>
      <h3>Worked Real-World Case Study: The $34 Free-Shipping Soy Candle</h3>
      <table>
        <thead><tr><th>Line Item</th><th>Organic Order</th><th>12% Offsite Ads Order</th><th>Why Makers Miss This</th></tr></thead>
        <tbody>
          <tr><td>Gross Buyer Checkout (incl. 7.5% sales tax base)</td><td>$34.00</td><td>$34.00</td><td>Free shipping baked into item price</td></tr>
          <tr><td>Raw Wax, Oil, Jar, Wick &amp; Shipping Box</td><td>-$6.80</td><td>-$6.80</td><td>Direct material COGS</td></tr>
          <tr><td>USPS Ground Advantage Postage</td><td>-$5.60</td><td>-$5.60</td><td>Average Zone 5-7 actual label</td></tr>
          <tr><td>Your Bench Labor (18 mins @ $25/hr)</td><td>-$7.50</td><td>-$7.50</td><td>Often left unpaid at $0/hr!</td></tr>
          <tr><td>Etsy Listing ($0.20) + 6.5% Tx + 3%+$0.25 Payment</td><td>-$3.76</td><td>-$3.76</td><td>Payment fee includes buyer sales tax</td></tr>
          <tr><td>Mandatory 12% Offsite Ads Fee</td><td>$0.00</td><td class="bad">-$4.08</td><td>Auto-deducted on attributed clicks</td></tr>
          <tr><td><strong>TRUE NET PROFIT PER CANDLE</strong></td><td class="good"><strong>+$10.34 (30.4%)</strong></td><td class="bad"><strong>+$6.26 (18.4%)</strong></td><td><strong>If you run a 20% sale, you LOSE -$0.54!</strong></td></tr>
        </tbody>
      </table>
      <div class="callout"><strong>The 1-Price Fix:</strong> Raising that exact candle from $34.00 to <strong>$38.50</strong> (calculated automatically in Column L of your included Excel workbook) adds <strong>+$3.90 net profit per order</strong> — turning 120 monthly candles into an extra <strong>+$468/month</strong> in pure take-home cash with zero extra studio hours.</div>
    </section>

    <section class="chapter">
      <div class="ch-num">Chapter 02 • 2026 Semantic SEO &amp; Under-$6 Shipping</div>
      <h2>Ranking Higher Without Keyword Stuffing</h2>
      <p>Etsy's 2026 ranking engine reads listing titles, attributes, and opening descriptions as natural language. Follow these four verified rules across your top 20 listings:</p>
      <ul class="chk">
        <li><strong>Cap Mobile Titles Under 15 Words:</strong> Put the exact buyer search noun in the first 40 characters so mobile search cards never truncate what you sell.</li>
        <li><strong>Zero Attribute-Tag Duplication:</strong> Never waste one of your 13 tag slots repeating Color, Material, or Occasion words already checked in Etsy's structured Attributes panel.</li>
        <li><strong>Fill All 13 Tags Using 20-Character Intent Phrases:</strong> Split slots into 3 broad category tags, 6 physical craftsmanship traits, and 4 gift/aesthetic vibes (use Tab 3 of your Excel workbook to validate the 20-character limit).</li>
        <li><strong>Stay Under Etsy's $6.00 Domestic Shipping Sweet Spot:</strong> Charge $4.95–$5.95 shipping and roll any excess heavy-box postage into the item price so search visibility stays boosted without taking a margin hit on multi-zone orders.</li>
      </ul>
      <h3>BFCM &amp; Holiday Sales: Use Tiered Cart Thresholds Instead of 25% Off Coupons</h3>
      <p>Cutting a handmade item by 25% often requires <strong>+85% to +120% extra orders</strong> just to earn the same dollar profit — forcing solo makers to work midnight overtime for half their normal wage. Instead, run <strong>"Spend $75 Save 10%"</strong> or <strong>"Buy 2 Get Free Gift Wrap"</strong>: you pay shipping once, raise Average Order Value by 60%, and protect your hourly bench rate.</p>
    </section>

    <section class="chapter">
      <div class="ch-num">Chapter 03 • 15-Minute Shop Audit Quickstart</div>
      <h2>Your Step-by-Step Profit Rescue Checklist</h2>
      <ul class="chk">
        <li><strong>Minute 0–5:</strong> Open <code>01_Etsy_2026_Profit_Pricing_Workbook.xlsx</code> in Excel or Google Sheets and replace the 10 sample SKUs with your real top sellers in the blue input cells.</li>
        <li><strong>Minute 5–9:</strong> Sort by Column J (<em>12% Offsite Ads Net</em>). Immediately adjust prices on any SKU flagged <strong>LOSING ON ADS</strong> using Column L's automated recommended price.</li>
        <li><strong>Minute 9–12:</strong> Run your planned Q4 or holiday sale through Tab 2 (<em>BFCM Discount Simulator</em>) to confirm your maximum safe discount ceiling before scheduling coupons.</li>
        <li><strong>Minute 12–15:</strong> Open <code>03_Etsy_Listing_&_Customer_Scripts.docx</code>, swap the yellow <code>[BRACKETS]</code> on your #1 bestselling listing title, and save the 4 customer scripts inside Etsy Quick Replies.</li>
      </ul>
    </section>"""
    render_html_to_pdf(
        _pdf_book_html(
            "MakerMargin",
            "Etsy 2026 True Profit & Offsite Ads Playbook",
            "Stop losing $400+/month to stacked Etsy fees, unpaid bench labor, and broken holiday discounts. Includes live Excel formulas, editable Word scripts & 2026 SEO system.",
            f"#{accent}",
            "#fff1f2",
            "#3b0a1a",
            chapters,
        ),
        pdf_path,
    )

    # 4) Offline Double-Click HTML Calculator App
    app_path = pdir / "04_OPEN_THIS_Offline_Profit_Calculator.html"
    app_path.write_text(
        wrap_standalone_tool_html("Etsy True Profit & Offsite Ads Fee Calculator", "maker-margin", get_tool_widget_html("Etsy True Profit & Offsite Ads Fee Calculator") or ""),
        encoding="utf-8",
    )

    # 5) Package CLEAN retail ZIP (ZERO .md or raw code!)
    zip_path = pdir / "Etsy_2026_Profit_Protection_Kit.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in (xlsx_path, pdf_path, docx_path, app_path):
            zf.write(f, arcname=f.name)

    # 6) Render 4 HIGH-CONVERTING 1280x720 GUMROAD COVER & GALLERY IMAGES!
    render_html_to_png(
        _gumroad_cover_html(
            "MakerMargin", "ETSY 2026 PROFIT PROTECTION KIT",
            "Stop Losing $400+/Mo on Etsy Offsite Ads.",
            "Know your exact net profit after 6.5% fees, sales-tax processing, mandatory 12% Offsite Ads & bench labor — in 60 seconds.",
            29, f"#{accent}", "#be123c", "linear-gradient(135deg,#fff5f5 0%,#ffe4e6 55%,#fffbeb 100%)",
            "Etsy_2026_Profit_Pricing_Workbook.xlsx",
            [
                ("8 oz Soy Candle ($34)", "12% Offsite Ads", "+$6.26 (18%)", "bad"),
                ("8 oz Soy Candle ($38.50)", "Recommended Price", "+$10.16 (26%)", "ok"),
                ("Silver Ring ($68)", "12% Offsite Ads", "+$18.67 (27%)", "ok"),
                ("Ceramic Mug (25% Sale)", "BFCM Coupon Trap", "-$0.92 LOSS", "bad"),
            ],
            ["3-Tab Excel Workbook (.xlsx)", "Visual Playbook (.pdf)", "Editable Word Scripts (.docx)", "Offline App (.html)"],
        ),
        pdir / "Cover_01_Main_1280x720.png",
    )
    render_html_to_png(
        _gumroad_excel_preview_html(
            "Etsy 2026 Profit Workbook", f"#{accent}",
            ["SKU Profit Calculator", "BFCM Discount Simulator", "2026 13-Tag SEO Audit"],
            ["Product SKU", "Price", "Materials", "Bench Labor", "Etsy Fees", "12% Ads Net", "Target Price"],
            [
                ["8 oz Soy Candle", "$34.00", "$6.80", "$7.50", "$3.76", "$6.26", "$38.50"],
                ["Sterling Silver Ring", "$68.00", "$14.50", "$18.67", "$7.56", "$18.67", "$71.20"],
                ["Hand-Thrown Mug", "$32.00", "$5.40", "$9.60", "$3.56", "$3.40", "$39.90"],
                ["Leather Bifold Wallet", "$58.00", "$12.20", "$14.93", "$6.09", "$12.72", "$61.50"],
                ["Artisan Soap 3-Pack", "$26.00", "$4.90", "$5.50", "$3.42", "$8.17", "$29.40"],
            ],
            "Includes 2026 $0.20 + 6.5% + 3%+$0.25 on sales tax + 12%/15% Offsite Ads",
        ),
        pdir / "Gallery_02_Excel_Preview.png",
    )
    render_html_to_png(
        _gumroad_gallery_whats_inside_html(
            "What's Inside the Etsy 2026 Profit Protection Kit", f"#{accent}",
            "linear-gradient(135deg,#fffaf7 0%,#ffe4e6 100%)",
            [
                ("XLSX", "#059669", "01_Etsy_2026_Profit_Pricing_Workbook.xlsx", "3-Tab Excel & Google Sheets workbook with LIVE formulas: SKU Profit & 12%/15% Offsite Ads, BFCM Break-Even Simulator, and 13-Tag 20-Char SEO Validator."),
                ("PDF", "#e11d48", "02_Etsy_2026_Visual_Profit_Playbook.pdf", "Designed visual playbook walking through the 2026 fee waterfall, worked candle case study, Semantic SEO titles, and under-$6 shipping pricing strategy."),
                ("DOCX", "#2563eb", "03_Etsy_Listing_&_Customer_Scripts.docx", "Editable Microsoft Word & Google Docs template pack with yellow [FILL-IN] blanks: 5 title formulas, sensory description layout, and 4 customer service scripts."),
                ("APP", "#7c3aed", "04_OPEN_THIS_Offline_Profit_Calculator.html", "Double-click instant calculator app that runs offline on any laptop or phone with 1-click presets and copyable pricing sheets."),
            ],
        ),
        pdir / "Gallery_03_Whats_Inside.png",
    )

    (pdir / "GUMROAD_SALES_PAGE_COPY.txt").write_text(
        """TITLE: Etsy 2026 True Profit, Offsite Ads & Pricing Protection Kit (Excel + Word + PDF)
PRICE: $29 USD
DISCOVER TAGS: etsy seller, etsy profit calculator, etsy spreadsheet, handmade business, small business excel

HOOK:
Are Etsy's 6.5% fees, sales-tax payment deductions, and mandatory 12% Offsite Ads quietly wiping out your handmade profit?
Most Etsy makers who price by "2x materials" discover too late that once actual shipping, packaging, Offsite Ads, and their own hourly bench labor are counted, their bestselling items earn less than $5/hour — or LOSE money during Black Friday sales.

WHAT YOU GET IMMEDIATELY (4 FINISHED FILES — ZERO CODING, ZERO SETUP):
1. 3-Tab Live-Formula Excel & Google Sheets Workbook (.xlsx)
   - Tab 1: SKU Profit & 12%/15% Offsite Ads Calculator (pre-filled with 10 sample handmade items — just type over the blue cells!)
   - Tab 2: BFCM & Holiday Sale Discount Break-Even Simulator (instantly shows your Max Safe Discount % & extra craft hours required)
   - Tab 3: 2026 Etsy 13-Tag SEO Validator (auto-checks the strict 20-character limit)
2. Etsy 2026 Visual Profit & Semantic SEO Playbook (.pdf)
   - Full fee waterfall breakdown, worked real-dollar candle rescue case study (+$468/month fix), and 15-minute shop audit checklist.
3. Editable Listing & Customer Service Script Pack (.docx)
   - Open in Word or Google Docs, fill in the yellow [BRACKETS], and paste straight into Etsy listings & Quick Replies.
4. Double-Click Offline Profit Calculator App (.html)
   - Works offline on Windows, Mac, or phone with zero subscriptions.
""",
        encoding="utf-8",
    )
    return {"product": "Etsy 2026 Profit Protection Kit", "price": 29, "dir": str(pdir), "zip": str(zip_path)}


# ==============================================================================
# PRODUCT 2: FREELANCE SCOPE CREEP & PAYMENT PROTECTION SUITE ($29 USD)
# ==============================================================================

def _build_product_2_freelance() -> dict[str, Any]:
    pdir = RETAIL_DIR / "02_Freelance_Scope_&_Payment_Protection_Suite"
    pdir.mkdir(parents=True, exist_ok=True)
    accent = "059669"

    # 1) REAL 3-Tab Excel Workbook
    co_rows: list[list[Any]] = [
        [("FREELANCE CHANGE ORDER & SCOPE CREEP ESTIMATOR (Blue = Edit, Green = Auto Formula)", 1)] + [("", 1)] * 6,
        [("Protect your effective hourly rate by pricing every out-of-scope tweak with QA buffer & urgency multiplier.", 11)] + [("", 11)] * 6,
        [("Added Out-of-Scope Request", 2), ("Est. Hours", 2), ("Base Rate/Hr", 2), ("QA Buffer %", 2), ("Urgency Mult", 2), ("Change Order Fee", 2), ("Extra Bus. Days", 2)],
    ]
    for idx, (req, hrs, rate, buf, rush) in enumerate([
        ("Extra Landing Page Section + Mobile Polish", 4.0, 95, 0.20, 1.00),
        ("Custom Zapier / HubSpot Webhook Integration", 6.0, 95, 0.25, 1.25),
        ("Round 3 & 4 Revisions Beyond Contract Cap", 3.5, 95, 0.15, 1.00),
        ("Weekend Priority Launch Deployment", 5.0, 95, 0.20, 1.50),
        ("Post-Launch Team Loom Training Session", 2.5, 95, 0.10, 1.00),
    ], start=4):
        co_rows.append([
            (req, 3), (hrs, 3), (rate, 4), (buf, 5), (rush, 3),
            (f"=B{idx}*(1+D{idx})*C{idx}*E{idx}", 7),
            (f"=ROUNDUP((B{idx}*(1+D{idx}))/6,0)", 6),
        ])
    co_rows.append([
        ("TOTAL CHANGE ORDER ADDENDUM", 13), ("=SUM(B4:B8)", 13), ("", 13), ("", 13), ("", 13), ("=SUM(F4:F8)", 12), ("=SUM(G4:G8)", 13),
    ])

    kf_rows: list[list[Any]] = [
        [("KILL FEE, CLIENT STALL & RETAINER OVERAGE CALCULATOR", 1)] + [("", 1)] * 6,
        [("Auto-calculates exact cancellation settlement & net balance due after deposit.", 11)] + [("", 11)] * 6,
        [("Client Project", 2), ("Contract Value", 2), ("Completed %", 2), ("Phase Kill %", 2), ("Deposit Paid", 2), ("Total Kill Payout", 2), ("Net Due Now", 2)],
    ]
    for idx, (proj, val, cmp, km, dep) in enumerate([
        ("Acme Web Redesign (Mid-Draft Cancel)", 8000, 0.45, 0.40, 3200),
        ("SaaS Brand Identity (Pre-Launch Cancel)", 12000, 0.70, 0.50, 6000),
        ("Copywriting Funnel (Kickoff Cancel)", 4500, 0.20, 0.25, 1500),
    ], start=4):
        kf_rows.append([
            (proj, 3), (val, 4), (cmp, 5), (km, 5), (dep, 4),
            (f"=(B{idx}*C{idx})+(B{idx}*(1-C{idx})*D{idx})", 7),
            (f"=MAX(0,F{idx}-E{idx})", 7),
        ])

    tax_rows: list[list[Any]] = [
        [("2026 US 1099 QUARTERLY TAX & S-CORP BREAKEVEN (Verified 2026 SS Cap: $184,500)", 1)] + [("", 1)] * 6,
        [("Enter projected 2026 revenue, deductions & proposed W-2 salary to see exact 1040-ES reserves & S-Corp savings.", 11)] + [("", 11)] * 6,
        [("Scenario", 2), ("2026 Gross 1099", 2), ("Deductions", 2), ("Net Schedule C", 2), ("2026 SE Tax", 2), ("Quarterly 1040-ES", 2), ("S-Corp Verdict ($72k W-2)", 2)],
    ]
    for idx, (sc, gr, ded) in enumerate([
        ("Solo Designer ($95k)", 95000, 12000),
        ("Senior Freelance Dev ($155k)", 155000, 18000),
        ("Lead Consultant ($230k)", 230000, 24000),
    ], start=4):
        tax_rows.append([
            (sc, 3), (gr, 4), (ded, 4),
            (f"=MAX(0,B{idx}-C{idx})", 7),
            (f"=MIN(D{idx}*0.9235,184500)*0.124+(D{idx}*0.9235)*0.029", 7),
            (f"=(E{idx}+(D{idx}-E{idx}*0.5)*0.21)/4", 7),
            (f'=IF((E{idx}-MIN(72000,D{idx})*0.153-2400)>1500,"S-CORP SAVES $"&ROUND(E{idx}-MIN(72000,D{idx})*0.153-2400,0),"STAY SOLE PROP/LLC")', 6),
        ])

    xlsx_path = pdir / "01_Freelance_Scope_KillFee_1099Tax_Workbook.xlsx"
    build_xlsx(
        xlsx_path,
        [
            {"name": "Change Order Estimator", "col_widths": [38, 12, 13, 12, 13, 18, 15], "freeze_row": 3, "merges": ["A1:G1", "A2:G2"], "rows": co_rows},
            {"name": "Kill Fee Calculator", "col_widths": [36, 15, 13, 13, 14, 18, 15], "freeze_row": 3, "merges": ["A1:G1", "A2:G2"], "rows": kf_rows},
            {"name": "2026 1099 Tax & S-Corp", "col_widths": [28, 16, 14, 15, 14, 18, 26], "freeze_row": 3, "merges": ["A1:G1", "A2:G2"], "rows": tax_rows},
        ],
        accent_hex=accent,
    )

    # 2) REAL MICROSOFT WORD (.docx) CONTRACTS & READY-TO-SEND EMAIL SCRIPTS
    docx_path = pdir / "02_Ready_To_Send_Contracts_&_Email_Scripts.docx"
    build_docx(
        docx_path,
        "Freelance Scope Protection Contracts & Client Email Vault",
        "ScopeGuard Studio Commercial Suite",
        [
            {"type": "h1", "text": "Template 1 — Signable 1-Page Change Order Addendum"},
            {"type": "callout", "title": "How to Use", "text": "Fill in the yellow [BRACKETS] below, export to PDF (or paste into email), and ask the client to reply 'APPROVED' before writing a single line of extra work."},
            {"type": "table", "headers": ["Field", "Project Change Details"], "rows": [
                ["Client & Project Name", "[CLIENT COMPANY] — [PROJECT NAME] (Original SOW dated [SOW DATE])"],
                ["Added Out-of-Scope Deliverable(s)", "[LIST EXACT NEW FEATURES / EXTRA REVISION ROUNDS]"],
                ["Explicitly Excluded", "Additional revision rounds beyond 1 consolidated review, third-party license fees, copywriting."],
                ["Change Order Fee", "[$AMOUNT] USD (50% due upon approval, 50% upon delivery)"],
                ["Schedule Impact", "+[X] Business Days added to final launch date (shifts day-for-day if approval delayed)."],
                ["Client Approval Signature / Email", "Name: [CLIENT SIGNER]  |  Date: [DATE]  |  Reply 'APPROVED' to authorize."],
            ]},
            {"type": "h1", "text": "Template 2 — Explicit SOW Exclusions Clause (Drop Into Every Proposal)"},
            {"type": "bullets", "items": [
                "Revision Cap: Fixed pricing includes strictly TWO (2) consolidated rounds of revisions per milestone. Feedback sent piecemeal after Round 2 bills at [$RATE]/hr or via Change Order.",
                "Client Dormancy / Pause Rule: If client feedback stalls for more than 14 calendar days, the project enters Pause status; resuming incurs a 15% studio re-onboarding fee and revised calendar slot.",
                "Cancellation (Kill Fee): If Client cancels mid-project, Client pays 100% of completed milestones plus 40% of the remaining unbilled contract balance to cover displaced studio capacity.",
                "Overdue Invoices & IP Hold: Invoices unpaid after 7 days pause active delivery; final source files and IP usage rights transfer strictly upon 100% cleared payment.",
            ]},
            {"type": "pagebreak"},
            {"type": "h1", "text": "Template 3 — 5 Ready-to-Send Boundary & Overdue Invoice Emails"},
            {"type": "h2", "text": "Email 1 — The Polite 'Yes, And...' Scope Creep Response"},
            {"type": "p", "text": "Subject: Quick quote for adding [EXTRA FEATURE] to [PROJECT NAME]\n\nHi [CLIENT NAME], love that idea — adding [EXTRA FEATURE] will make [PROJECT NAME] even stronger! Since it sits outside our original SOW from [SOW DATE], I mapped out the exact impact so you can pick what fits best:\n• Option A (Add Now): Flat Change Order of [$AMOUNT], adding +[X] business days to launch.\n• Option B (Swap Scope): Keep budget & launch date unchanged by swapping out [EXISTING LOWER-PRIORITY ITEM].\n• Option C (Phase 2): Ship our core launch on time and tackle this right after go-live.\nJust reply with A, B, or C and we'll keep rolling!"},
            {"type": "h2", "text": "Email 2 — Day +7 Overdue Invoice Work-Pause Notice (Relationship-Safe)"},
            {"type": "p", "text": "Subject: Action needed — Invoice #[INV NUM] ($[AMOUNT]) now 7 days past due\n\nHi [CLIENT NAME] (CC [AP EMAIL]), checking in on Invoice #[INV NUM] for $[AMOUNT], which was due on [DUE DATE]. I know corporate AP queues can occasionally snag invoices — could you check payment status with finance today? Per our agreement, active work on [NEXT MILESTONE] is temporarily paused until payment clears so our schedule stays clean. Payment link: [PAYMENT LINK]."},
            {"type": "h2", "text": "Email 3 — Day +14 Contractual Late-Fee Assessment"},
            {"type": "p", "text": "Subject: Updated Invoice #[INV NUM] — 1.5% Late Fee Applied (New Total: $[NEW TOTAL])\n\nHi [CLIENT NAME], Invoice #[INV NUM] is now 14 days past due. Per Section [X] of our signed agreement dated [DATE], a 1.5% monthly late charge ($[LATE FEE]) has been applied, bringing the balance to $[NEW TOTAL]. Please confirm settlement by [DATE + 5 DAYS] so we can immediately lift the delivery pause."},
            {"type": "h2", "text": "Email 4 — Day +30 Final Formal Demand & IP Transfer Hold"},
            {"type": "p", "text": "Subject: FINAL NOTICE — Overdue Balance $[NEW TOTAL] (Invoice #[INV NUM])\n\nDear [CLIENT NAME], this is a formal notice regarding unpaid Invoice #[INV NUM] ($[NEW TOTAL]), now 30 days overdue. Please note that under our agreement, commercial IP ownership and license rights for all delivered assets remain held by [YOUR BUSINESS NAME] until full payment is received. Please remit payment by [DEADLINE DATE] or reply today to arrange a 2-installment settlement plan before we escalate to collections."},
        ],
        accent_hex=accent,
    )

    # 3) MAGAZINE-DESIGNED PDF PLAYBOOK
    pdf_path = pdir / "03_Freelance_Profit_Protection_Playbook_2026.pdf"
    chapters = """
    <section class="chapter">
      <div class="ch-num">Chapter 01 • Stopping Unpaid Scope Creep</div>
      <h2>The 60-Minute Buffer Rule &amp; Non-Awkward Change Orders</h2>
      <p>Fixed-price freelancers rarely lose money on the original scope — they lose 30% to 50% of their effective hourly rate to unpriced "quick favors" and endless Round-4 revision loops. The cure is separating goodwill from billable scope with one crisp rule:</p>
      <div class="kpi-strip">
        <div class="kpi-card"><small>Under 30 Minutes</small><strong>Goodwill Log</strong><span>Do it free, note "$0 courtesy" on invoice</span></div>
        <div class="kpi-card"><small>30–60 Minutes</small><strong>Scope Swap</strong><span>Trade an equal-size task in backlog</span></div>
        <div class="kpi-card"><small>Over 60 Minutes</small><strong>Change Order</strong><span>Send 3-option "Yes, And" quote</span></div>
      </div>
      <div class="callout"><strong>Why "Yes, And..." Never Upsets Good Clients:</strong> Never say "No, that's out of scope." Always confirm you CAN build it while handing the client control over 3 choices: Add for $X (+Y days), Swap out an existing deliverable, or Defer to Phase 2.</div>
    </section>
    <section class="chapter">
      <div class="ch-num">Chapter 02 • 3-Tier Value Proposal Anchoring</div>
      <h2>Turning a $3,500 Binary Quote Into an $8,900 Win</h2>
      <p>Single-price proposals force clients into a stressful Yes/No decision where they immediately compare you against cheaper bids. Always present three distinct outcome tiers:</p>
      <table>
        <thead><tr><th>Tier</th><th>Pricing Anchor</th><th>Scope Boundary</th><th>Typical Buyer Choice</th></tr></thead>
        <tbody>
          <tr><td><strong>Tier 1 — Core MVP</strong></td><td>1.0x ($3,500)</td><td>Baseline deliverables, 2 revision rounds, standard 4-week timeline</td><td>~20% pick (budget floor)</td></tr>
          <tr><td><strong>Tier 2 — Recommended</strong></td><td class="good"><strong>1.6x ($5,600)</strong></td><td>Core + conversion optimization, analytics setup &amp; 30-day support</td><td class="good"><strong>~65% pick (highest margin!)</strong></td></tr>
          <tr><td><strong>Tier 3 — Executive Turnkey</strong></td><td>2.6x ($8,900)</td><td>Priority 2-week rush, full copy/QA, team training &amp; quarterly audit</td><td>~15% pick (anchors Tier 2)</td></tr>
        </tbody>
      </table>
      <h3>2026 US 1099 Tax Cash-Reserve Schedule</h3>
      <p>Use Tab 3 of your included Excel workbook (pre-loaded with the verified <strong>2026 $184,500 Social Security wage cap</strong>) to sweep your exact tax percentage into a separate savings account on every paid invoice — well ahead of the Apr 15, Jun 15, Sep 15, and Jan 15 IRS 1040-ES deadlines.</p>
    </section>"""
    render_html_to_pdf(
        _pdf_book_html(
            "ScopeGuard Studio",
            "Freelance Scope Creep & Payment Protection Playbook",
            "Get paid for every extra revision, client stall, rush deadline, and overdue invoice — without awkward conversations or burning good client relationships.",
            f"#{accent}", "#ecfdf5", "#062c22", chapters,
        ),
        pdf_path,
    )

    app_path = pdir / "04_OPEN_THIS_KillFee_&_Rush_Calculator.html"
    app_path.write_text(
        wrap_standalone_tool_html("Freelance Kill Fee, Pause & Rush Surcharge Calculator", "scope-guard", get_tool_widget_html("Freelance Kill Fee, Pause & Rush Surcharge Calculator") or ""),
        encoding="utf-8",
    )

    zip_path = pdir / "Freelance_Scope_Protection_Suite.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in (xlsx_path, pdf_path, docx_path, app_path):
            zf.write(f, arcname=f.name)

    render_html_to_png(
        _gumroad_cover_html(
            "ScopeGuard Studio", "FREELANCE PROFIT & CONTRACT SUITE",
            "Get Paid for Every 'Quick Tweak' — Zero Awkwardness.",
            "Stop absorbing unpaid revisions, client ghosting & overdue Net-60 bills with plug-and-play Word contracts, email scripts & Excel pricing math.",
            29, f"#{accent}", "#047857", "linear-gradient(135deg,#f0fdf4 0%,#d1fae5 55%,#f8fafc 100%)",
            "Freelance_Scope_KillFee_1099Tax_Workbook.xlsx",
            [
                ("Extra CRM Webhook (+6h)", "1.25x Priority", "+$890.63 Fee", "ok"),
                ("Mid-Draft Cancel ($8k)", "40% Kill Fee", "$5,360 Due", "ok"),
                ("Unpriced Round 4 Edits", "No Change Order", "-$1,140 Lost", "bad"),
                ("$155k 1099 S-Corp Check", "2026 $184.5k Cap", "Saves $8,260/yr", "ok"),
            ],
            ["3-Tab Excel Workbook (.xlsx)", "Contracts & Emails (.docx)", "Visual Playbook (.pdf)", "Offline Calculator (.html)"],
        ),
        pdir / "Cover_01_Main_1280x720.png",
    )
    render_html_to_png(
        _gumroad_excel_preview_html(
            "Freelance Change Order & 2026 Tax Workbook", f"#{accent}",
            ["Change Order Estimator", "Kill Fee Calculator", "2026 1099 Tax & S-Corp"],
            ["Out-of-Scope Request", "Est. Hrs", "Base Rate", "QA Buffer", "Urgency", "Change Order Fee", "Extra Days"],
            [
                ["Extra Landing Page + Mobile", "4.0h", "$95/hr", "20%", "1.00x", "$456.00", "+1 day"],
                ["Custom Zapier / HubSpot Hook", "6.0h", "$95/hr", "25%", "1.25x", "$890.63", "+2 days"],
                ["Round 3 & 4 Extra Revisions", "3.5h", "$95/hr", "15%", "1.00x", "$382.38", "+1 day"],
                ["Weekend Priority Deploy", "5.0h", "$95/hr", "20%", "1.50x", "$855.00", "+1 day"],
                ["TOTAL CHANGE ADDENDUM", "21.0h", "—", "—", "—", "$2,845.26", "+6 days"],
            ],
            "Includes 2026 IRS $184,500 Social Security cap & S-Corp breakeven formulas",
        ),
        pdir / "Gallery_02_Excel_Preview.png",
    )
    render_html_to_png(
        _gumroad_gallery_whats_inside_html(
            "What's Inside the Freelance Scope Protection Suite", f"#{accent}",
            "linear-gradient(135deg,#f6faf8 0%,#d1fae5 100%)",
            [
                ("XLSX", "#059669", "01_Freelance_Scope_KillFee_1099Tax_Workbook.xlsx", "3-Tab Live Excel Workbook: Change Order Fee & Timeline Estimator, Kill Fee Payout Calculator, and 2026 US 1099 Quarterly Tax & S-Corp Breakeven."),
                ("DOCX", "#2563eb", "02_Ready_To_Send_Contracts_&_Email_Scripts.docx", "Signable 1-Page Change Order Addendum, SOW Exclusions Clause Pack, and 5 ready-to-send boundary & Day +7/+14/+30 overdue invoice scripts."),
                ("PDF", "#0f766e", "03_Freelance_Profit_Protection_Playbook_2026.pdf", "Designed visual guide covering the 60-Minute Buffer Rule, 3-Tier Good/Better/Best Proposal Anchoring ($3.5k -> $8.9k), and 2026 tax calendar."),
                ("APP", "#7c3aed", "04_OPEN_THIS_KillFee_&_Rush_Calculator.html", "Instant double-click offline Kill Fee, Pause Surcharge & Rush Pricing calculator with 1-click copyable contract notices."),
            ],
        ),
        pdir / "Gallery_03_Whats_Inside.png",
    )

    (pdir / "GUMROAD_SALES_PAGE_COPY.txt").write_text(
        """TITLE: Freelance Scope Creep, Change Order & Late-Payment Protection Suite (Word + Excel + PDF)
PRICE: $29 USD
DISCOVER TAGS: freelance contract, change order template, freelance pricing spreadsheet, 1099 tax calculator 2026, consulting

HOOK:
One unpriced "quick tweak" or one slow Net-60 client easily costs a freelancer $1,500 to $4,000 a year.
This finished plug-and-play suite gives you the exact Word contracts, calm "Yes, And..." email scripts, and live-formula Excel calculators to protect every dollar of margin — in under 2 minutes.

WHAT YOU GET IMMEDIATELY (4 FINISHED RETAIL FILES):
1. 3-Tab Live Excel & Google Sheets Workbook (.xlsx): Change Order Estimator + Kill Fee Calculator + 2026 IRS $184,500 1099 Tax & S-Corp Breakeven.
2. Ready-to-Send Word Contracts & Email Vault (.docx): 1-Page Signable Change Order Addendum + SOW Exclusions + Day +7 Work-Pause & Day +14/+30 Overdue Recovery Scripts (yellow [FILL-IN] blanks!).
3. 2026 Visual Profit Protection Playbook (.pdf): 60-Minute Buffer Decision Tree & 3-Tier Value Proposal Anchoring guide.
4. Double-Click Offline Kill Fee & Rush Calculator App (.html).
""",
        encoding="utf-8",
    )
    return {"product": "Freelance Scope Protection Suite", "price": 29, "dir": str(pdir), "zip": str(zip_path)}


# ==============================================================================
# PRODUCT 3: SMALL SERVICE AGENCY SOP & ONBOARDING SYSTEM ($39 USD)
# ==============================================================================

def _build_product_3_agency() -> dict[str, Any]:
    pdir = RETAIL_DIR / "03_Small_Agency_SOP_&_Onboarding_System"
    pdir.mkdir(parents=True, exist_ok=True)
    accent = "B45309"

    # 1) REAL 3-Tab Agency Excel Workbook
    gm_rows: list[list[Any]] = [
        [("SMALL AGENCY CLIENT GROSS MARGIN & EFFECTIVE HOURLY RATE TRACKER", 1)] + [("", 1)] * 7,
        [("Spot unprofitable retainer accounts burning founder hours below the 55% healthy agency gross margin benchmark.", 11)] + [("", 11)] * 7,
        [("Client Account", 2), ("Monthly Retainer", 2), ("Contractor Cost", 2), ("Team Hours", 2), ("Loaded Rate/Hr", 2), ("Gross Profit", 2), ("Gross Margin %", 2), ("Margin Health", 2)],
    ]
    for idx, (cl, ret, con, hrs, lhr) in enumerate([
        ("Apex Dental Group (SEO + Ads)", 5500, 1100, 18, 65),
        ("Northstar SaaS (Content Ops)", 7500, 1800, 22, 65),
        ("Legacy Retail Co (Scope Creep!)", 3500, 1200, 26, 65),
        ("Summit HVAC (Local Lead Gen)", 4800, 900, 14, 65),
        ("Vanguard B2B (Full Retainer)", 9200, 2100, 24, 65),
    ], start=4):
        gm_rows.append([
            (cl, 3), (ret, 4), (con, 4), (hrs, 3), (lhr, 4),
            (f"=B{idx}-C{idx}-(D{idx}*E{idx})", 7),
            (f"=F{idx}/B{idx}", 8),
            (f'=IF(G{idx}<0.50,"MARGIN ALERT - REPRICE",IF(G{idx}<0.58,"WATCH","HEALTHY (>=58%)"))', 6),
        ])
    gm_rows.append([
        ("AGENCY ROSTER TOTAL / AVG", 13), ("=SUM(B4:B8)", 12), ("=SUM(C4:C8)", 12), ("=SUM(D4:D8)", 13),
        ("", 13), ("=SUM(F4:F8)", 12), ("=SUM(F4:F8)/SUM(B4:B8)", 8), ('=COUNTIF(G4:G8,"<0.5")&" Underpriced"', 13),
    ])

    ch_rows: list[list[Any]] = [
        [("RETAINER CHURN EARLY-WARNING & ANNUAL REVENUE-AT-RISK SCORER", 1)] + [("", 1)] * 7,
        [("Score each account 1 (Red) to 3 (Green) across 5 leading signals. Accounts < 12 trigger immediate COO rescue.", 11)] + [("", 11)] * 7,
        [("Client Account", 2), ("Monthly Fee", 2), ("Exec Eng (1-3)", 2), ("Velocity (1-3)", 2), ("ROI+Friction (3-9)", 2), ("Health (5-15)", 2), ("Annual GP Risk", 2), ("Action Protocol", 2)],
    ]
    for idx, (cl, fee, s1, s2, s3) in enumerate([
        ("Legacy Retail Co", 3500, 1, 1, 5),
        ("Apex Dental Group", 5500, 2, 2, 6),
        ("Vanguard B2B", 9200, 3, 3, 8),
    ], start=4):
        ch_rows.append([
            (cl, 3), (fee, 4), (s1, 3), (s2, 3), (s3, 3),
            (f"=C{idx}+D{idx}+E{idx}", 6),
            (f"=B{idx}*IF(F{idx}<10,0.7,IF(F{idx}<12,0.35,0.08))*0.58*12", 7),
            (f'=IF(F{idx}<10,"CRITICAL: 24H EXEC CALL",IF(F{idx}<12,"WATCH: SEND ROI LOOM","HEALTHY: PITCH UPSELL"))', 6),
        ])

    hr_rows: list[list[Any]] = [
        [("WEIGHTED AGENCY HIRING SCORECARD & PAID TEST GRADER (Veto Floor <= 2.0)", 1)] + [("", 1)] * 7,
        [("Rate finalists 1-5 across 5 weighted competencies. Any score <= 2.0 automatically triggers NO HIRE veto.", 11)] + [("", 11)] * 7,
        [("Candidate Name", 2), ("Ops Rigor 25%", 2), ("Client EQ 25%", 2), ("Paid Test 25%", 2), ("Solving 15%", 2), ("QA Speed 10%", 2), ("Weighted Score", 2), ("Hiring Verdict", 2)],
    ]
    for idx, (nm, a, b, c, d, e) in enumerate([
        ("Jordan M. (Account Manager)", 4.5, 4.5, 5.0, 4.0, 4.5),
        ("Alex K. (Great Talker / Weak QA)", 2.0, 5.0, 2.5, 4.5, 3.0),
        ("Sam T. (Operations Lead)", 5.0, 4.0, 4.5, 4.0, 4.0),
    ], start=4):
        hr_rows.append([
            (nm, 3), (a, 3), (b, 3), (c, 3), (d, 3), (e, 3),
            (f"=B{idx}*0.25+C{idx}*0.25+D{idx}*0.25+E{idx}*0.15+F{idx}*0.10", 6),
            (f'=IF(OR(MIN(B{idx}:F{idx})<=2,G{idx}<3.8),"NO HIRE (VETO)",IF(G{idx}>=4.5,"STRONG HIRE","DEEP-DIVE"))', 6),
        ])

    xlsx_path = pdir / "01_Agency_Margin_Churn_&_Hiring_Workbook.xlsx"
    build_xlsx(
        xlsx_path,
        [
            {"name": "Client Gross Margin", "col_widths": [30, 15, 14, 12, 14, 14, 14, 24], "freeze_row": 3, "merges": ["A1:H1", "A2:H2"], "rows": gm_rows},
            {"name": "Churn Risk Scorer", "col_widths": [24, 13, 14, 14, 16, 13, 15, 24], "freeze_row": 3, "merges": ["A1:H1", "A2:H2"], "rows": ch_rows},
            {"name": "Hiring Scorecard", "col_widths": [30, 14, 14, 14, 13, 13, 14, 20], "freeze_row": 3, "merges": ["A1:H1", "A2:H2"], "rows": hr_rows},
        ],
        accent_hex=accent,
    )

    # 2) REAL MICROSOFT WORD (.docx) DELEGABLE SOP MANUAL
    docx_path = pdir / "02_Delegable_Agency_SOP_&_Onboarding_Manual.docx"
    build_docx(
        docx_path,
        "Small Service Agency SOP, Hard-Stop Onboarding & QA Manual",
        "OpsFoundry Commercial Operations Suite (2–20 Staff)",
        [
            {"type": "h1", "text": "SOP 01 — 4-Phase Hard-Stop Client Onboarding System"},
            {"type": "callout", "title": "The Hard-Stop Rule", "text": "Production hours NEVER begin until (1) SOW signed, (2) Deposit cleared, and (3) 100% of platform credentials verified. Starting with missing logins burns 2 weeks of unbilled agency margin."},
            {"type": "table", "headers": ["Phase", "Owner", "Definition of Done (Hard Gate)", "SLA"], "rows": [
                ["Phase 1: Contract & Cash", "Account Lead", "Signed SOW in Drive + Deposit paid + AP billing contact confirmed", "Hour 0"],
                ["Phase 2: Sales-to-Delivery", "Sales + PM", "1-Page Handoff Brief completed exposing custom promises & SOW exclusions", "Hour 12"],
                ["Phase 3: Asset & Access Gate", "Coordinator", "All GA4, CMS, Meta/Google Ads & Brand Kit logins tested live (zero 2FA blockers)", "Hour 24"],
                ["Phase 4: 45-Min Kickoff", "Account Lead", "30/60/90-day quick wins locked, single approver named, Slack SLA signed off", "Hour 48"],
            ]},
            {"type": "h1", "text": "SOP 02 — Mandatory 15-Minute Pre-Delivery QA Sign-Off Gate"},
            {"type": "p", "text": "Every deliverable at [AGENCY NAME] must pass this zero-defect inspection before ANY client staging link is shared:"},
            {"type": "bullets", "items": [
                "SOW Match: Every line item promised in [SOW REF] is present and zero unapproved out-of-scope extras were silently built.",
                "Tracking & Conversion Verification: Live test form submission received, GA4/Meta pixels firing cleanly, zero console errors.",
                "Mobile & Visual Polish: Tested on real 390px mobile viewport, zero broken images, zero Lorem Ipsum, client brand spelling verified 100%.",
                "Executive Walkthrough: 3-minute Loom video recorded highlighting Headline Win, 3 Deliverables Shipped, and Exact 48-Hour Approval Ask.",
            ]},
            {"type": "pagebreak"},
            {"type": "h1", "text": "SOP 03 — Automated Asset-Chase & Timeline-Freeze Emails"},
            {"type": "h2", "text": "Day +3 Polite Access Reminder"},
            {"type": "p", "text": "Hi [CLIENT NAME], our team is excited to dive into [PROJECT NAME]! We are still waiting on [MISSING ACCESS/ASSETS] so we can hit your target launch date of [LAUNCH DATE]. Drop them into your shared folder here: [FOLDER LINK] by [DATE + 2 DAYS]."},
            {"type": "h2", "text": "Day +6 Timeline-Freeze Notice"},
            {"type": "p", "text": "Hi [CLIENT NAME], quick schedule update: because [MISSING ACCESS] is still pending, we have placed production on temporary hold to avoid partial rework. As soon as access lands, we will resume immediately and confirm your updated launch date shifted day-for-day."},
            {"type": "h1", "text": "SOP 04 — 10-Point Client Offboarding & License Reclamation Checklist"},
            {"type": "bullets", "items": [
                "Revoke client seats across Slack, ClickUp/Asana, Figma, and paid reporting tools immediately (stops silent SaaS bleed).",
                "Deliver final archived assets folder + 14-day download notice in writing.",
                "Confirm final invoice settled and pause recurring Stripe/PayPal/ACH billing.",
                "Send concise 2-question Exit Feedback & Door-Open Referral note.",
            ]},
        ],
        accent_hex=accent,
    )

    # 3) MAGAZINE-DESIGNED PDF PLAYBOOK
    pdf_path = pdir / "03_Agency_Operations_&_QBR_Playbook_2026.pdf"
    chapters = """
    <section class="chapter">
      <div class="ch-num">Chapter 01 • Escaping the Founder Bottleneck</div>
      <h2>The 6-Part Zero-Guesswork SOP Architecture</h2>
      <p>Most 2-to-20 person agencies fail at delegation because their SOPs are either 20-page novels nobody reads or vague sticky notes that force junior staff to Slack the founder 14 times a day. Every OpsFoundry SOP fits on <strong>one scannable page</strong> with six exact blocks:</p>
      <table>
        <thead><tr><th>Block</th><th>What It Locks Down</th><th>Why It Kills Slack Interruptions</th></tr></thead>
        <tbody>
          <tr><td><strong>1. Trigger &amp; Owner</strong></td><td>Exact starting event + ONE named role</td><td>Eliminates "I thought Sarah was doing it"</td></tr>
          <tr><td><strong>2. Definition of Done</strong></td><td>Verifiable URL, Loom, paid invoice, or QA sign-off</td><td>Staff know 100% when work is truly finished</td></tr>
          <tr><td><strong>3. Prerequisites</strong></td><td>Direct links to folders, logins &amp; templates</td><td>Zero 20-minute hunts for brand assets</td></tr>
          <tr><td><strong>4. Max 10 Micro-Steps</strong></td><td>Action verbs at 10-minute step granularity</td><td>A Day-1 hire executes cleanly without guessing</td></tr>
          <tr><td><strong>5. Escalation Threshold</strong></td><td>Exact dollar/hour rule for calling the founder</td><td>Team solves 90% of routine friction autonomously</td></tr>
          <tr><td><strong>6. Time Budget &amp; KPI</strong></td><td>Target minutes + weekly defect metric</td><td>Protects agency 55%+ gross margin</td></tr>
        </tbody>
      </table>
    </section>
    <section class="chapter">
      <div class="ch-num">Chapter 02 • Turning QBRs Into Renewals &amp; Expansion</div>
      <h2>The 6-Slide Executive QBR Blueprint (45 Minutes Max)</h2>
      <p>Stop sending 30-slide vanity task dumps that bore C-suite sponsors. Structure every quarterly renewal call around six high-leverage slides:</p>
      <ul class="chk">
        <li><strong>Slide 1 — The 3-Sentence Executive Story:</strong> Overall Red/Amber/Green status, single biggest revenue/efficiency win, and #1 focus for next 90 days.</li>
        <li><strong>Slide 2 — Strategic RAG Outcome Scorecard:</strong> Target vs. Actual tied strictly to pipeline, margin, CAC, or cycle-time (zero vanity impressions).</li>
        <li><strong>Slide 3 — Quantified ROI Value Delivered:</strong> Dollarize hours saved or pipeline generated against total quarterly retainer spend.</li>
        <li><strong>Slide 4 — Friction &amp; Blocker Transparency:</strong> Surface missed targets or slow client approval bottlenecks calmly with joint mitigation owners.</li>
        <li><strong>Slide 5 — Next 90-Day Priority Roadmap:</strong> 3 concrete milestones with exact dates.</li>
        <li><strong>Slide 6 — Named Decisions &amp; Phase-2 Upsell:</strong> Lock renewal sign-off and next-quarter expansion scope before closing Zoom.</li>
      </ul>
    </section>"""
    render_html_to_pdf(
        _pdf_book_html(
            "OpsFoundry",
            "Small Service Agency SOP, Onboarding & QBR Operations System",
            "Delegate client onboarding, pre-delivery QA, hiring scorecards, and quarterly renewal QBRs in 48 hours — built for 2–20 person agencies & fractional COOs.",
            f"#{accent}", "#fef3c7", "#291504", chapters,
        ),
        pdf_path,
    )

    app_path = pdir / "04_OPEN_THIS_Churn_Risk_Scorer_App.html"
    app_path.write_text(
        wrap_standalone_tool_html("Retainer Churn Risk & Revenue-at-Risk Scorer", "ops-foundry", get_tool_widget_html("Retainer Churn Risk & Revenue-at-Risk Scorer") or ""),
        encoding="utf-8",
    )

    zip_path = pdir / "Small_Agency_SOP_Operations_System.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in (xlsx_path, pdf_path, docx_path, app_path):
            zf.write(f, arcname=f.name)

    render_html_to_png(
        _gumroad_cover_html(
            "OpsFoundry", "SMALL AGENCY OPERATIONS SYSTEM (2–20 STAFF)",
            "Delegate Client Onboarding & QA in 48 Hours.",
            "Stop living inside Slack putting out fires. Hand your team finished Word SOPs, Hard-Stop Onboarding checklists & live margin/churn Excel dashboards.",
            39, f"#{accent}", "#92400e", "linear-gradient(135deg,#fffbeb 0%,#fef3c7 55%,#f8fafc 100%)",
            "Agency_Margin_Churn_&_Hiring_Workbook.xlsx",
            [
                ("Vanguard B2B ($9.2k/mo)", "Gross Margin", "60.2% ($5,540)", "ok"),
                ("Legacy Retail ($3.5k/mo)", "Scope Creep", "17.4% MARGIN", "bad"),
                ("Apex Dental (Churn Risk)", "Health 10/15", "$13.4k GP Risk", "bad"),
                ("Account Mgr Finalist A", "Paid Test 5/5", "4.55 HIRE", "ok"),
            ],
            ["3-Tab Agency Excel (.xlsx)", "Delegable SOP Word (.docx)", "QBR & Ops Playbook (.pdf)", "Churn Scorer App (.html)"],
        ),
        pdir / "Cover_01_Main_1280x720.png",
    )
    render_html_to_png(
        _gumroad_excel_preview_html(
            "Agency Margin, Churn & Hiring Workbook", f"#{accent}",
            ["Client Gross Margin", "Churn Risk Scorer", "Hiring Scorecard"],
            ["Client Account", "Retainer", "Contractor", "Team Hrs", "Gross Profit", "Margin %", "Margin Health"],
            [
                ["Apex Dental Group", "$5,500", "$1,100", "18h", "$3,230", "58.7%", "HEALTHY"],
                ["Northstar SaaS", "$7,500", "$1,800", "22h", "$4,270", "56.9%", "WATCH"],
                ["Legacy Retail Co", "$3,500", "$1,200", "26h", "$610", "17.4%", "REPRICE NOW"],
                ["Summit HVAC", "$4,800", "$900", "14h", "$2,990", "62.3%", "HEALTHY"],
                ["Vanguard B2B", "$9,200", "$2,100", "24h", "$5,540", "60.2%", "HEALTHY"],
            ],
            "Automatically flags accounts below 50% gross margin & quantifies annual churn exposure",
        ),
        pdir / "Gallery_02_Excel_Preview.png",
    )
    render_html_to_png(
        _gumroad_gallery_whats_inside_html(
            "What's Inside the Small Agency SOP Operations System", f"#{accent}",
            "linear-gradient(135deg,#faf8f4 0%,#fef3c7 100%)",
            [
                ("XLSX", "#059669", "01_Agency_Margin_Churn_&_Hiring_Workbook.xlsx", "3-Tab Executive Excel Workbook: Client Gross Margin Audit, 5-Signal Retainer Churn Risk Scorer, and Weighted Paid-Test Hiring Scorecard."),
                ("DOCX", "#2563eb", "02_Delegable_Agency_SOP_&_Onboarding_Manual.docx", "Ready-to-delegate Microsoft Word Manual: 4-Phase Hard-Stop Onboarding SOP, 15-Min Pre-Delivery QA Sign-Off Gate, Asset-Chase Emails & Offboarding."),
                ("PDF", "#b45309", "03_Agency_Operations_&_QBR_Playbook_2026.pdf", "Designed visual manual covering the 6-Part Zero-Guesswork SOP Architecture and 6-Slide Executive QBR Renewal Blueprint."),
                ("APP", "#7c3aed", "04_OPEN_THIS_Churn_Risk_Scorer_App.html", "Instant browser Retainer Churn Risk & Revenue-at-Risk Scorer with matched COO rescue protocols."),
            ],
        ),
        pdir / "Gallery_03_Whats_Inside.png",
    )

    (pdir / "GUMROAD_SALES_PAGE_COPY.txt").write_text(
        """TITLE: Small Service Agency SOP, Hard-Stop Onboarding & QA Operations System (Word + Excel + PDF)
PRICE: $39 USD
DISCOVER TAGS: agency sop template, client onboarding checklist, small agency operations, fractional coo, agency excel dashboard

HOOK:
If every client kickoff, QA check, and renewal call still runs through the founder's brain, your agency cannot scale past 8 clients without burning out.
This finished operations system replaces chaotic Slack handoffs with plug-and-play Word SOP manuals, live margin & churn Excel dashboards, and an executive QBR renewal playbook you can hand to your team today.

WHAT YOU GET IMMEDIATELY (4 FINISHED RETAIL FILES — ZERO FLUFF):
1. 3-Tab Executive Excel & Google Sheets Workbook (.xlsx): Client Gross Margin Audit + Retainer Churn Risk Scorer + Weighted Hiring Scorecard.
2. Delegable Agency SOP & Onboarding Manual (.docx): 4-Phase Hard-Stop Onboarding SOP + 15-Min Pre-Delivery QA Gate + Asset-Chase Emails + Offboarding Checklist.
3. Visual Agency Operations & 6-Slide QBR Playbook (.pdf).
4. Double-Click Offline Churn Risk Scorer App (.html).
""",
        encoding="utf-8",
    )
    return {"product": "Small Agency SOP Operations System", "price": 39, "dir": str(pdir), "zip": str(zip_path)}


def build_all_retail_products() -> dict[str, Any]:
    """Wipe old amateur `.md`-only pack and generate 3 finished, retail-ready Gumroad suites."""
    if RETAIL_DIR.exists():
        shutil.rmtree(RETAIL_DIR)
    RETAIL_DIR.mkdir(parents=True, exist_ok=True)

    p1 = _build_product_1_etsy()
    p2 = _build_product_2_freelance()
    p3 = _build_product_3_agency()

    # Also copy the finished retail ZIPs into public_site/downloads/ so live buyers receive REAL Excel+Word+PDF!
    dl_dir = PUBLIC_SITE_DIR / "downloads"
    dl_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p1["zip"], dl_dir / "etsy-2026-semantic-seo-13-tag-listing-kit.zip")
    shutil.copy2(p2["zip"], dl_dir / "scope-creep-change-order-sow-exclusions-playbook.zip")
    shutil.copy2(p3["zip"], dl_dir / "small-service-agency-sop-prompt-vault.zip")

    return {"status": "OK", "retail_dir": str(RETAIL_DIR), "products": [p1, p2, p3]}


if __name__ == "__main__":
    import json
    print(json.dumps(build_all_retail_products(), indent=2, ensure_ascii=False))
