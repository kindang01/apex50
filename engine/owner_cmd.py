"""
APEX-50 v6 Owner Remote Command Processor (Strictly Authenticated to Owner `kindang01`):
  Allows the owner to modify evolution rules (`cull_ratio`, `elite_ratio`, `real_revenue_weight`,
  `mutation_sigma`), submit strategic directives, or trigger immediate `autopilot`/`evolve` runs
  straight from the 1-Link Dashboard (`https://kindang01.github.io/apex50/dashboard/`) via GitHub Issues!
"""

from __future__ import annotations

import json
import re
from typing import Any

from .config import update_config
from .db import db_session, init_db, utc_now_iso


def apply_owner_command_text(body: str, author: str = "kindang01") -> dict[str, Any]:
    """Parse structured key=value settings + freeform directives from an owner command."""
    if author.lower() not in ("kindang01", "owner", "cli"):
        return {"status": "REJECTED_UNAUTHORIZED", "author": author}

    init_db()
    updates: dict[str, Any] = {}
    float_keys = {
        "cull_ratio": (0.10, 0.85),
        "elite_clone_ratio": (0.10, 0.50),
        "elite_ratio": (0.10, 0.50),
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
                (directive_text, f"Nhận từ Dashboard 1-Link ({author})", utc_now_iso(), utc_now_iso()),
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
        "cull_ratio": cfg_after.cull_ratio if cfg_after else None,
    }
