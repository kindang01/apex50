"""Gemini AI brain for APEX-50 agents: real market research (Google Search grounding), product creation, marketing."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from typing import Any

from .config import load_secrets

FALLBACK_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash"]


def extract_json(text: str) -> dict[str, Any]:
    """Extract the first JSON object from a model response (handles ```json fences)."""
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    candidate = fence.group(1) if fence else None
    if candidate is None:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("No JSON object in model response")
        candidate = text[start : end + 1]
    return json.loads(candidate)


def strip_code_fence(text: str) -> str:
    m = re.search(r"```(?:html)?\s*(.*?)```", text, re.DOTALL)
    return (m.group(1) if m else text).strip()


class GeminiBrain:
    def __init__(self, secrets: dict[str, str] | None = None) -> None:
        s = secrets or load_secrets()
        self.key = s.get("GEMINI_API_KEY", "").strip()
        primary = s.get("GEMINI_MODEL", "").strip() or FALLBACK_MODELS[0]
        self.models = [primary] + [m for m in FALLBACK_MODELS if m != primary]
        self.enabled = bool(self.key)
        self.calls = 0
        self.min_interval_sec = 6.5  # stay under free-tier RPM limits
        self._last_call = 0.0

    def _call(self, prompt: str, use_search: bool = False, temperature: float = 0.9, max_tokens: int = 8192) -> str:
        if not self.enabled:
            raise RuntimeError("GEMINI_API_KEY missing")
        body: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
        }
        if use_search:
            body["tools"] = [{"google_search": {}}]
        payload = json.dumps(body).encode("utf-8")
        last_err: Exception | None = None

        for model in self.models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            for attempt in range(3):
                wait = self.min_interval_sec - (time.time() - self._last_call)
                if wait > 0:
                    time.sleep(wait)
                self._last_call = time.time()
                req = urllib.request.Request(
                    url,
                    data=payload,
                    headers={"Content-Type": "application/json", "x-goog-api-key": self.key},
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(req, timeout=120) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                    self.calls += 1
                    cands = data.get("candidates") or []
                    parts = (cands[0].get("content") or {}).get("parts", []) if cands else []
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text
                    last_err = RuntimeError(f"Empty response from {model}")
                    break
                except urllib.error.HTTPError as exc:
                    detail = exc.read().decode("utf-8", errors="replace")[:300]
                    last_err = RuntimeError(f"{model} HTTP {exc.code}: {detail}")
                    if exc.code == 429:
                        time.sleep(25 * (attempt + 1))
                        continue
                    if exc.code >= 500:
                        time.sleep(5)
                        continue
                    break  # 400/403/404 -> try next model
                except Exception as exc:  # network errors
                    last_err = exc
                    time.sleep(3)
        raise RuntimeError(f"Gemini call failed: {last_err}")

    # ------------------------------------------------------------------ #
    def research_market(self, agent: dict[str, Any], genome: dict[str, Any], product_format: str) -> dict[str, Any]:
        prior = genome.get("ai_niche")
        explore = float(genome.get("exploration_bias", 0.25))
        prior_line = (
            f"Your lineage previously explored the niche: \"{prior}\". "
            + ("Your genome favors EXPLOITATION: find a deeper, more specific angle in that niche."
               if explore < 0.35 else "Your genome favors EXPLORATION: pivot to an adjacent or new niche if demand is stronger.")
            if prior else "You have no prior niche. Explore freely."
        )
        prompt = f"""You are autonomous revenue agent {agent['id']} ({agent['codename']}, generation G{agent['generation']}) in a survival contest.
Only agents that generate REAL money from global English-speaking buyers survive; weak agents are deleted weekly, strong ones are cloned.

Your genome: risk_tolerance={genome.get('risk_tolerance')}, exploration_bias={explore}, hook_style="{genome.get('hook_style')}", target price ~${genome.get('price_point_usd')}.
Product format you must produce: {product_format}.
{prior_line}

Use Google Search to find a CURRENT (last 90 days) underserved demand: a specific long-tail problem people actively search for or ask about,
where buyers would pay $5-$79, tip, or click affiliate links. Prefer low-competition, specific niches over broad ones.

Hard rules: legal; no brand/trademark impersonation; no medical, legal or guaranteed-income claims; no adult or gambling;
the product must be fully creatable by an AI as text/markdown/CSV or a single-file HTML tool.

Return ONLY a JSON object with keys:
"niche", "target_buyer", "pain_point", "demand_evidence" (array of 2-4 short facts from your search),
"search_keywords" (array of 5 long-tail keywords), "product_title" (max 80 chars, compelling, no brand names),
"product_promise" (1 sentence), "price_usd" (number), "marketing_angle", "marketing_channels" (array)."""
        data = extract_json(self._call(prompt, use_search=True, temperature=0.8))
        try:
            data["price_usd"] = max(5.0, min(79.0, float(data.get("price_usd", genome.get("price_point_usd", 19)))))
        except (TypeError, ValueError):
            data["price_usd"] = 19.0
        data["product_title"] = str(data.get("product_title") or data.get("niche") or "AI Toolkit")[:90]
        return data

    def create_product_markdown(self, research: dict[str, Any], product_kind: str) -> str:
        prompt = f"""Write the COMPLETE, final, ready-to-sell {product_kind} in Markdown for this market opportunity:
{json.dumps(research, ensure_ascii=False)}

Requirements:
- Start with "# {research['product_title']}".
- At least 1800 words of genuinely useful, specific, actionable content (no filler, no placeholders like [insert]).
- Include: who it is for, the core framework/steps, concrete examples, templates or copy-paste prompts, a checklist, common mistakes, and next steps.
- Use the search keywords naturally for SEO.
- No guarantees of income or results; no brand impersonation.
Output ONLY the Markdown."""
        raw = self._call(prompt, temperature=0.7)
        return strip_code_fence(raw) if raw.lstrip().startswith("```") else raw

    def create_micro_tool_html(self, research: dict[str, Any]) -> str:
        prompt = f"""Build a complete, working single-file HTML micro-tool for this market opportunity:
{json.dumps(research, ensure_ascii=False)}

Requirements:
- One self-contained HTML document with inline CSS and JavaScript only. NO external scripts, fonts, images, fetch/XHR, or network requests.
- Solve the buyer's pain point with a real calculator, generator, planner, checker, or converter that produces immediately useful output.
- Clean dark theme, mobile-friendly, clear labels, sensible defaults so it works instantly, a short "How to use" section.
- Title: {research['product_title']}.
Output ONLY the HTML document."""
        html_doc = strip_code_fence(self._call(prompt, temperature=0.6))
        if "<html" not in html_doc.lower() and "<body" not in html_doc.lower():
            raise ValueError("Model did not return an HTML document")
        return html_doc

    def create_marketing(self, research: dict[str, Any], product_url: str) -> dict[str, Any]:
        prompt = f"""You are the growth marketer for this product. Product URL: {product_url}
Product research: {json.dumps(research, ensure_ascii=False)}

Write organic, value-first marketing (no spam, no fake claims, no fake reviews). Return ONLY JSON with keys:
"devto_title" (max 100 chars), "devto_markdown" (a genuinely helpful 600-900 word article that teaches something and links to the product URL once at the end),
"devto_tags" (array of up to 4 lowercase single-word tags), "telegram_post" (max 600 chars with the URL),
"x_posts" (array of 3 posts, max 270 chars each), "seo_meta_description" (max 155 chars)."""
        data = extract_json(self._call(prompt, temperature=0.8))
        tags = [re.sub(r"[^a-z0-9]", "", str(t).lower()) for t in data.get("devto_tags", [])]
        data["devto_tags"] = [t for t in tags if t][:4] or ["productivity", "ai", "tools"]
        return data
