"""Zero-capital Global English digital asset & signal factory for international buyers (USD / PayPal)."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from .config import ARTIFACTS_DIR

NICHE_EN_MAP = {
    "AI Automation cho SME": "AI Workflow Automation for Small Businesses",
    "Phân tích dữ liệu & Tài chính cá nhân": "Data Analytics & Personal Finance Systems",
    "Lập trình Python & DevOps": "Python Automation & DevOps Engineering",
    "Marketing & Content ngắn đa kênh": "Short-Form Video & Viral Content Growth",
    "Năng suất cá nhân & Notion Workspace": "Executive Productivity & Notion Operating Systems",
    "Thương mại điện tử & Dropship": "E-Commerce Conversion & Store Automation",
    "Crypto On-chain & Quản trị rủi ro": "Crypto On-Chain Research & Risk Management",
    "Freelance quốc tế & Tạo CV/Proposal": "High-Ticket Freelancing & Winning Proposals",
}


def _slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return cleaned[:48] or "asset"


def generate_deliverable_artifact(
    week_number: int,
    day_index: int,
    agent: dict[str, Any],
    genome: dict[str, Any],
    market_snapshot: dict[str, dict[str, float]],
    quality_score: float,
    estimated_paper_usd: float,
) -> dict[str, Any]:
    """Generate international English-first, publication-ready digital deliverables on disk."""
    archetype = agent["archetype"]
    agent_id = agent["id"]
    raw_niche = genome.get("niche", "AI Workflow Automation for Small Businesses")
    niche = NICHE_EN_MAP.get(raw_niche, raw_niche)
    hook = genome.get("hook_style", "Zero-to-One Blueprint")
    price = float(genome.get("price_point_usd", 19.0))
    channel = genome.get("distribution_channel", "PayPal Direct + Gumroad + SEO")
    pair = genome.get("asset_pair", "BTCUSDT")
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    if archetype == "DIGITAL_PRODUCT":
        subdir = ARTIFACTS_DIR / "digital_products"
        title = f"{niche} Toolkit ({hook}) — Edition W{week_number:02d}"
        filename = f"W{week_number:02d}D{day_index}_{agent_id}_{_slugify(niche)}.md"
        body = f"""# {title}

> **Produced by**: `{agent_id}` (`{agent['codename']}`, Gen G{agent['generation']})
> **Target Market**: Global English (USD • PayPal Instant Checkout) | **Price**: ${price:.2f} USD
> **Quality Rubric**: {quality_score:.1f}/100 | **Generated**: {ts}

## 1. Core Value Proposition ({hook})
- **The Expensive Bottleneck**: Teams and solo operators in **{niche}** lose 6–10 hours every week on repetitive manual tasks without standardized templates.
- **Immediate Outcome**: Deploy a plug-and-play playbook, 25 production-tested AI prompts, and a KPI checklist in under 15 minutes.
- **Ideal Buyer (${price:.2f} USD)**: Solo founders, consultants, agency owners, and global freelancers looking for immediate leverage.

## 2. What Is Included Inside the Instant Download (.ZIP)
1. **5-Step Execution Playbook** tailored to {niche} with concrete input/output examples.
2. **25 Battle-Tested Prompt Templates (CSV)** ready for Gemini, ChatGPT, and Claude (Research, Offer Positioning, Production, QA Audit, Scaling).
3. **Implementation & KPI Audit Checklist** designed to prevent the top 7 costly workflow mistakes.
4. **Commercial Usage License** — customize for your own business or client projects.

## 3. Fast-Start 15-Minute Deployment Steps
- Download the bundle and open `prompts_library.csv` in Google Sheets or Excel.
- Replace the bracketed variables (`[AUDIENCE]`, `[OFFER]`, `[GOAL]`) with your own parameters.
- Run Prompts P01 → P04 sequentially to produce your first live deliverable in 15 minutes.
- Track weekly ROI using the included scorecard and iterate on the highest-converting variant.
"""
    elif archetype == "CONTENT_AFFILIATE":
        subdir = ARTIFACTS_DIR / "content_affiliate"
        title = f"Complete Guide & Viral Playbook: {niche} ({hook})"
        filename = f"W{week_number:02d}D{day_index}_{agent_id}_{_slugify(niche)}.md"
        body = f"""# {title}

> **Author Agent**: `{agent_id}` (`{agent['codename']}`, Gen G{agent['generation']})
> **Format**: Long-Form SEO Guide + 45-Second Short-Form Video Script + Affiliate Stack
> **Rubric Score**: {quality_score:.1f}/100 | **Published**: {ts}

## 1. Why Most People Fail at {niche} ({hook})
Most operators over-complicate their stack with expensive subscriptions before validating one repeatable daily workflow. In 2026, combining a single browser micro-tool with structured AI prompts outperforms bloated enterprise setups at a fraction of the cost.

## 2. Step-by-Step Blueprint You Can Run Today
- **Step 1 — Audit the 80/20 Bottleneck**: Identify the single recurring workflow consuming >3 hours per week in {niche}.
- **Step 2 — Standardize Inputs**: Turn vague ad-hoc instructions into a reusable 4-field template (Context, Constraint, Deliverable Format, Quality Check).
- **Step 3 — Automate Measurement**: Tag every published page and campaign link with structured UTM parameters (`utm_campaign={agent_id}`) so underperforming variations are cut weekly.
- **Step 4 — Compound Winners**: Double down only on assets that generate real clicks, signups, or PayPal/Stripe checkouts.

## 3. 45-Second Viral Video Script (YouTube Shorts / Reels / TikTok)
- **0–3s Hook**: *"90% of people doing {niche} still waste hours manually — here is the free 30-second automation workflow."*
- **3–20s Proof**: Show the exact 3-step prompt + free calculator output side-by-side.
- **20–35s Key Insight**: Highlight the #1 mistake that breaks conversion and the single parameter fix.
- **35–45s CTA**: *"Grab the free browser calculator and downloadable prompt kit at the link in bio."*

## 4. Recommended Free & Low-Cost Tool Stack
- **AI Studio & Automation**: Ideal for zero-capital prototyping and daily workflow runs.
- **Static Global Hosting (GitHub Pages / Cloudflare Pages)**: Deploy unlimited fast landing pages and micro-tools at $0/month.
- **Privacy-First Analytics (GoatCounter)**: Track real traffic per URL without slowing down page load.
"""
    elif archetype == "MICRO_SAAS_FREELANCE":
        subdir = ARTIFACTS_DIR / "micro_saas"
        title = f"Micro-Automation Blueprint & Client Proposal Kit: {niche}"
        filename = f"W{week_number:02d}D{day_index}_{agent_id}_{_slugify(niche)}.md"
        body = f"""# {title}

> **Produced by**: `{agent_id}` (`{agent['codename']}`, Gen G{agent['generation']})
> **Offer Price**: ${price:.2f} USD (PayPal Direct / Freelance Fixed-Price Package)
> **Rubric Score**: {quality_score:.1f}/100 | **Generated**: {ts}

## 1. Productized Micro-Service Offer (${price:.2f} USD — 48h Turnaround)
- **Angle ({hook})**: Eliminate manual spreadsheet & reporting bottlenecks in **{niche}** with a lightweight, zero-maintenance Python/Web utility.
- **Deliverables**:
  1. Custom client-side web tool or Python script tailored to the buyer's exact CSV/JSON workflow.
  2. Clean one-page SOP documentation + 3-minute walkthrough guide.
  3. 7-day priority refinement guarantee.

## 2. High-Converting Cold Outreach & Upwork Proposal Template
> Hi [Client Name], I noticed your team is scaling **{niche}**. I recently built a lightweight automation toolkit that reduces daily data cleanup and KPI reporting from ~2 hours down to 90 seconds with zero recurring SaaS fees. I'd be happy to send over a free working browser prototype using anonymized sample data today so you can test the ROI before spending a dollar.

## 3. Technical Scope & Architecture
- **Inputs**: Standard CSV, JSON, or form parameters.
- **Execution**: 100% browser-local or zero-dependency Python 3.12 script (no cloud lock-in).
- **Attribution Code**: `{agent_id}` (tracked end-to-end across traffic and PayPal checkout).
"""
    else:
        subdir = ARTIFACTS_DIR / "quant_signals"
        m = market_snapshot.get(pair, {})
        price_now = m.get("price", 0.0)
        ret24 = m.get("return_24h", 0.0) * 100.0
        rsi = m.get("rsi_14", 50.0)
        zscore = m.get("zscore_24h", 0.0)
        sl = genome.get("stop_loss_pct", 2.5)
        tp = genome.get("take_profit_pct", 6.0)
        title = f"Quantitative Crypto Signal Digest: {pair} ({archetype}) — W{week_number:02d}D{day_index}"
        filename = f"W{week_number:02d}D{day_index}_{agent_id}_{pair}.md"
        direction = "BULLISH / LONG BIAS" if (archetype == "QUANT_MOMENTUM" and ret24 > 0) or (archetype == "QUANT_MEAN_REV" and zscore < -0.8) else "DEFENSIVE / SHORT BIAS"
        body = f"""# {title}

> **Quant Agent**: `{agent_id}` (`{agent['codename']}`, Gen G{agent['generation']})
> **Pair**: `{pair}` | **Reference Price**: `${price_now:,.4f}` | **24h Change**: `{ret24:+.2f}%`
> **Mode**: Transparent Paper Signal Digest (Educational & Research Only — Not Financial Advice)
> **Timestamp**: {ts}

## 1. Real-Time Quantitative Factor Breakdown
- **Genome Archetype**: `{archetype}` | **Lookback Window**: `{genome.get('lookback_hours')}h` | **Signal Threshold**: `{genome.get('signal_threshold')}`
- **Market Indicators**:
  - `RSI(14)`: **{rsi:.2f}**
  - `24h Z-Score`: **{zscore:+.3f}**
  - `24h Realized Volatility`: **{m.get('vol_24h', 0.02)*100:.2f}%**
- **Model Regime Signal**: **{direction}**
- **Risk Guardrails**: Stop-Loss `-{sl:.2f}%` | Take-Profit `+{tp:.2f}%` | Target Position Sizing `{float(genome.get('position_sizing', 0.5))*100:.0f}%`

## 2. How to Apply This Research Safely
- Combine this signal digest with our free browser **Crypto Position Size & Risk/Reward Calculator** before taking any market risk.
- Support ongoing automated quantitative research via PayPal or subscribe to our daily digest feed.
"""

    subdir.mkdir(parents=True, exist_ok=True)
    out_path = subdir / filename
    out_path.write_text(body, encoding="utf-8")

    return {
        "id": f"DLV-W{week_number:02d}D{day_index}-{agent_id}",
        "week_number": week_number,
        "agent_id": agent_id,
        "archetype": archetype,
        "title": title,
        "channel": channel,
        "file_path": str(out_path),
        "price_usd": round(price, 2),
        "quality_score": round(quality_score, 2),
        "estimated_paper_usd": round(estimated_paper_usd, 2),
    }
