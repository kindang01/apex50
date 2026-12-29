"""
APEX-50 v7 Owner Remote Command Processor (Strictly Authenticated to Owner `kindang01`):
  Supports plain-Vietnamese v7 Dashboard controls:
    - BFS 6-dimension weight presets (`bfs_preset=balanced|profit_king|growth_discovery`)
    - Exploration protection windows (`exploration_preset=fast|standard|patient`)
    - Weekly fair AI turns per Business agent (`ai_turns_weekly=1..6`)
    - Architectural mutation intensity (`mutation_sigma=0.08..0.35`)
    - Legacy ratio keys & freeform Vietnamese directives + immediate action dispatch.
"""

from __future__ import annotations

import re
from typing import Any

from .config import update_config
from .db import db_session, init_db, utc_now_iso

BFS_PRESETS: dict[str, dict[str, float]] = {
    "balanced": {
        "real_profit": 0.30,
        "acquisition_conversion": 0.20,
        "repeatability_scale": 0.15,
        "capital_quota_efficiency": 0.15,
        "learning_speed": 0.10,
        "strategic_diversity": 0.10,
    },
    "profit_king": {
        "real_profit": 0.45,
        "acquisition_conversion": 0.20,
        "repeatability_scale": 0.15,
        "capital_quota_efficiency": 0.10,
        "learning_speed": 0.05,
        "strategic_diversity": 0.05,
    },
    "growth_discovery": {
        "real_profit": 0.20,
        "acquisition_conversion": 0.25,
        "repeatability_scale": 0.10,
        "capital_quota_efficiency": 0.15,
        "learning_speed": 0.15,
        "strategic_diversity": 0.15,
    },
}

EXPLORATION_PRESETS: dict[str, dict[str, int]] = {
    "fast": {"affiliate_content": 5, "digital_product": 10, "saas_tool": 14, "trading_strategy": 10},
    "standard": {"affiliate_content": 7, "digital_product": 14, "saas_tool": 21, "trading_strategy": 14},
    "patient": {"affiliate_content": 10, "digital_product": 21, "saas_tool": 30, "trading_strategy": 21},
}


def apply_owner_command_text(body: str, author: str = "kindang01") -> dict[str, Any]:
    """Parse structured v7 settings + freeform directives from an authenticated owner command."""
    if author.lower() not in ("kindang01", "owner", "cli"):
        return {"status": "REJECTED_UNAUTHORIZED", "author": author}

    init_db()
    updates: dict[str, Any] = {}

    float_keys = {
        "cull_ratio": (0.05, 0.80),
        "elite_clone_ratio": (0.10, 0.60),
        "elite_ratio": (0.10, 0.60),
        "mutation_sigma": (0.04, 0.40),
        "real_revenue_weight": (1.0, 200.0),
        "reinvest_ratio": (0.10, 0.95),
    }
    for key, (lo, hi) in float_keys.items():
        m = re.search(rf"\b{key}\s*[:=]\s*([0-9]+(?:\.[0-9]+)?)", body, re.I)
        if m:
            val = max(lo, min(hi, float(m.group(1))))
            target_k = "elite_clone_ratio" if key == "elite_ratio" else key
            updates[target_k] = round(val, 3)

    m_turns = re.search(r"\bai_turns_weekly\s*[:=]\s*(\d+)", body, re.I)
    if m_turns:
        updates["ai_turns_per_business_agent_weekly"] = max(1, min(6, int(m_turns.group(1))))

    m_bfs = re.search(r"\bbfs_preset\s*[:=]\s*(balanced|profit_king|growth_discovery)", body, re.I)
    if m_bfs:
        updates["bfs_weights"] = BFS_PRESETS[m_bfs.group(1).lower()]

    m_exp = re.search(r"\bexploration_preset\s*[:=]\s*(fast|standard|patient)", body, re.I)
    if m_exp:
        updates["exploration_days_by_model"] = EXPLORATION_PRESETS[m_exp.group(1).lower()]

    cfg_after = update_config(updates) if updates else None

    directive_match = re.search(r"directive\s*[:=]\s*(.+)", body, re.I)
    directive_text = directive_match.group(1).strip() if directive_match else ""
    if not directive_text and not updates and body.strip():
        directive_text = body.strip()[:400]

    directive_id = None
    if directive_text:
        with db_session() as conn:
            cur = conn.execute(
                "INSERT INTO owner_directives (command_text, category, status, response_note, created_at, applied_at) VALUES (?, 'OWNER_DASHBOARD', 'APPLIED', ?, ?, ?)",
                (directive_text, f"Nhận từ Dashboard 1-Link v7 ({author})", utc_now_iso(), utc_now_iso()),
            )
            directive_id = cur.lastrowid

    action = "autopilot"
    m_act = re.search(r"\baction\s*[:=]\s*(autopilot|evolve|build-site)", body, re.I)
    if m_act:
        action = m_act.group(1).lower()

    return {
        "status": "APPLIED",
        "author": author,
        "config_updates": updates,
        "directive_id": directive_id,
        "directive_text": directive_text,
        "requested_action": action,
        "selection_mode": cfg_after.selection_mode if cfg_after else None,
    }
