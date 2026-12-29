"""APEX-50 v7 Configurable 5-Group DNA, Strategic Diversity Score (SDS), Architectural Mutation & Crossover."""

from __future__ import annotations

import copy
import json
import random
from typing import Any

from .config import DNA_SCHEMA_PATH
from .db import rows_to_dicts, utc_now_iso

TRADING_ARCHETYPES = ("QUANT_MOMENTUM", "QUANT_MEAN_REV")


def load_dna_schema() -> dict[str, Any]:
    if not DNA_SCHEMA_PATH.is_file():
        raise FileNotFoundError(f"Thiếu file cấu hình DNA: {DNA_SCHEMA_PATH}")
    return json.loads(DNA_SCHEMA_PATH.read_text(encoding="utf-8"))


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _map_brand_to_market(brand_slug: str, archetype: str) -> tuple[str, str, str]:
    """Map initial brand/archetype into (market_preference, customer_segment, channel_bias)."""
    if archetype in TRADING_ARCHETYPES or brand_slug == "trade-edge":
        return "crypto_quant_lab", "quant_researcher", "quant_candle_benchmark"
    mapping = {
        "scope-guard": ("freelance_solo", "pro_freelancer", "community_reddit_forum"),
        "ops-foundry": ("b2b_agency_ops", "smb_agency_owner", "b2b_linkedin_outreach"),
        "maker-margin": ("ecommerce_makers", "b2c_prosumer", "visual_pinterest_etsy"),
        "dev-pilot": ("developer_ai_tools", "indie_dev_startup", "seo_github_devto"),
        "growth-desk": ("creator_media", "b2c_prosumer", "community_reddit_forum"),
    }
    return mapping.get(brand_slug, ("freelance_solo", "pro_freelancer", "marketplace_gumroad"))


def _map_archetype_to_model(archetype: str, price_usd: float) -> tuple[str, str, str]:
    """Map archetype + price into (revenue_model_bias, price_tier, cost_structure)."""
    if archetype in TRADING_ARCHETYPES:
        return "paper_quant_alpha", "free_with_pro", "zero_cap_quant_script"
    if archetype == "MICRO_SAAS_FREELANCE":
        tier = "free_with_pro" if price_usd <= 25 else "mid_24_39"
        return "freemium_tool_upsell", tier, "zero_cap_static"
    if archetype == "CONTENT_AFFILIATE":
        return "content_affiliate", "low_9_19", "zero_cap_content"
    tier = "low_9_19" if price_usd <= 20 else ("mid_24_39" if price_usd <= 42 else "premium_49_79")
    return "one_time_toolkit", tier, "zero_cap_ooxml_pack"


def build_initial_dna(
    agent_id: str,
    archetype: str,
    legacy_genome: dict[str, Any],
    index: int,
    rng: random.Random,
    schema: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """Build a rich, distinct 5-group DNA aligned with the agent's existing profile while preserving diversity."""
    sch = schema or load_dna_schema()
    brand_slug = str(legacy_genome.get("brand_slug", ""))
    price = float(legacy_genome.get("price_point_usd", 24.0))
    market, segment, channel = _map_brand_to_market(brand_slug, archetype)
    rev_model, price_tier, cost_struct = _map_archetype_to_model(archetype, price)

    groups = sch["groups"]
    research_choices = groups["Intelligence"]["genes"]["research_method"]["choices"]
    horizon_choices = groups["Intelligence"]["genes"]["decision_horizon"]["choices"]
    exp_choices = groups["Execution"]["genes"]["experiment_style"]["choices"]
    build_choices = groups["Execution"]["genes"]["build_vs_outsource"]["choices"]

    # Stratify behavioral tendencies cleanly across agents so no two agents share identical DNA
    spread = (index % 8) / 7.0
    risk_tol = float(legacy_genome.get("risk_tolerance", 0.35 + spread * 0.45))

    dna: dict[str, dict[str, Any]] = {
        "Personality": {
            "creativity": round(_clamp(0.30 + spread * 0.55 + rng.gauss(0, 0.05), 0.1, 0.95), 3),
            "risk_tolerance": round(_clamp(risk_tol, 0.1, 0.95), 3),
            "contrarian_bias": round(_clamp(0.15 + ((index * 3) % 8) / 7.0 * 0.70, 0.05, 0.95), 3),
            "patience": round(_clamp(0.85 - spread * 0.55 + rng.gauss(0, 0.05), 0.1, 0.95), 3),
        },
        "Intelligence": {
            "research_method": research_choices[index % len(research_choices)],
            "evidence_threshold": round(_clamp(0.35 + ((index * 5) % 8) / 7.0 * 0.50, 0.2, 0.95), 3),
            "decision_horizon": horizon_choices[index % len(horizon_choices)],
        },
        "Business": {
            "market_preference": market,
            "revenue_model_bias": rev_model,
            "price_tier": price_tier,
            "customer_segment": segment,
            "cost_structure": cost_struct,
        },
        "Execution": {
            "speed": round(_clamp(float(legacy_genome.get("cadence_aggression", 0.55)), 0.2, 0.95), 3),
            "experiment_style": exp_choices[index % len(exp_choices)],
            "build_vs_outsource": build_choices[index % len(build_choices)],
            "channel_bias": channel,
        },
        "Adaptation": {
            "pivot_readiness": round(_clamp(0.25 + ((index * 3 + 1) % 8) / 7.0 * 0.60, 0.1, 0.95), 3),
            "learning_rate": round(_clamp(0.45 + ((index * 5 + 2) % 8) / 7.0 * 0.42, 0.15, 0.95), 3),
            "memory_weight_real_data": round(_clamp(0.72 + (index % 4) * 0.06, 0.4, 0.98), 3),
            "collective_trust": round(_clamp(0.35 + ((index + 2) % 6) / 5.0 * 0.50, 0.1, 0.95), 3),
        },
    }
    return dna


def _dna_strategy_vector(dna: dict[str, dict[str, Any]], archetype: str, genome: dict[str, Any]) -> dict[str, str]:
    """Encode the 6 Strategic Diversity axes from Section 8.2 (+ pair/strategy for Trading)."""
    biz = dna.get("Business") or {}
    exe = dna.get("Execution") or {}
    intl = dna.get("Intelligence") or {}
    if archetype in TRADING_ARCHETYPES:
        return {
            "market": str(genome.get("asset_pair", "BTCUSDT")),
            "model": archetype,
            "segment": str(intl.get("decision_horizon", "balanced_growth")),
            "channel": str(exe.get("experiment_style", "iterative_refinement")),
            "cost": f"sl_{int(round(float(genome.get('stop_loss_pct', 2.5))))}",
            "build": f"lb_{int(round(float(genome.get('lookback_hours', 24)) / 12.0))}",
        }
    return {
        "market": str(biz.get("market_preference", "")),
        "model": str(biz.get("revenue_model_bias", "")),
        "segment": str(biz.get("customer_segment", "")),
        "channel": str(exe.get("channel_bias", "")),
        "cost": str(biz.get("cost_structure", "")),
        "build": str(exe.get("build_vs_outsource", "")),
    }


def compute_population_sds(conn: Any, division: str = "ALL") -> dict[str, float]:
    """
    Compute Strategic Diversity Score (SDS, 0-100) for every ACTIVE agent within its division
    via average normalized Hamming distance across the 6 strategy axes + numeric DNA spread.
    """
    now = utc_now_iso()
    rows = rows_to_dicts(
        conn.execute(
            """
            SELECT a.id, a.archetype, a.genome_json, d.dna_json
            FROM agents a
            JOIN agent_dna d ON d.agent_id = a.id
            WHERE a.status = 'ACTIVE'
            ORDER BY a.id
            """
        ).fetchall()
    )
    by_div: dict[str, list[dict[str, Any]]] = {"BUSINESS": [], "TRADING": []}
    for r in rows:
        div = "TRADING" if r["archetype"] in TRADING_ARCHETYPES else "BUSINESS"
        by_div[div].append(r)

    sds_map: dict[str, float] = {}
    target_divs = ["BUSINESS", "TRADING"] if division == "ALL" else [division]

    for div in target_divs:
        cohort = by_div.get(div, [])
        n = len(cohort)
        if n == 0:
            continue
        if n == 1:
            aid = cohort[0]["id"]
            sds_map[aid] = 100.0
            conn.execute("UPDATE agent_dna SET sds_score = 100.0, updated_at = ? WHERE agent_id = ?", (now, aid))
            conn.execute("UPDATE lifecycle SET sds_score = 100.0, updated_at = ? WHERE agent_id = ?", (now, aid))
            continue

        vecs = []
        nums = []
        for r in cohort:
            dna = r.get("dna") or {}
            g = r.get("genome") or {}
            vecs.append(_dna_strategy_vector(dna, r["archetype"], g))
            pers = dna.get("Personality") or {}
            adap = dna.get("Adaptation") or {}
            nums.append([
                float(pers.get("creativity", 0.5)),
                float(pers.get("risk_tolerance", 0.5)),
                float(pers.get("contrarian_bias", 0.5)),
                float(adap.get("pivot_readiness", 0.5)),
            ])

        keys = list(vecs[0].keys())
        for i in range(n):
            dists = []
            for j in range(n):
                if i == j:
                    continue
                cat_diff = sum(1.0 for k in keys if vecs[i][k] != vecs[j][k]) / len(keys)
                num_diff = sum(abs(nums[i][m] - nums[j][m]) for m in range(len(nums[i]))) / len(nums[i])
                # 80% structural strategy axes + 20% behavioral personality spread
                dists.append(0.80 * cat_diff + 0.20 * num_diff)
            score = round(min(100.0, (sum(dists) / len(dists)) * 100.0), 2)
            aid = cohort[i]["id"]
            sds_map[aid] = score
            conn.execute("UPDATE agent_dna SET sds_score = ?, updated_at = ? WHERE agent_id = ?", (score, now, aid))
            conn.execute("UPDATE lifecycle SET sds_score = ?, updated_at = ? WHERE agent_id = ?", (score, now, aid))

    return sds_map


def mutate_dna_architectural(
    parent_dna: dict[str, dict[str, Any]],
    division: str,
    rng: random.Random,
    schema: dict[str, Any] | None = None,
    base_sigma: float = 0.18,
    min_changes: int = 1,
    max_changes: int = 3,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    """
    Architectural Mutation (Section 10.2):
    Mutates 1-3 genuine architectural genes (Personality, Research, Decision, Business model,
    Acquisition channel, Execution style, Memory weight) instead of superficial prompt tweaks.
    """
    sch = schema or load_dna_schema()
    child = copy.deepcopy(parent_dna)
    groups = sch["groups"]

    # Collect eligible (group, gene, spec) tuples respecting division boundaries
    candidates: list[tuple[str, str, dict[str, Any]]] = []
    for gname, gdata in groups.items():
        for gene_name, spec in gdata["genes"].items():
            if division == "TRADING" and gname == "Business":
                continue  # Trading stays in crypto_quant_lab
            candidates.append((gname, gene_name, spec))

    k = rng.randint(max(1, min_changes), min(len(candidates), max_changes))
    chosen = rng.sample(candidates, k=k)
    mut_log: list[dict[str, Any]] = []

    for gname, gene_name, spec in chosen:
        child.setdefault(gname, {})
        old_val = child[gname].get(gene_name)
        if spec["type"] == "float":
            lo, hi = float(spec["min"]), float(spec["max"])
            sigma = float(spec.get("mutation_sigma", base_sigma))
            base = float(old_val) if old_val is not None else (lo + hi) / 2.0
            delta = rng.gauss(0.0, sigma * (hi - lo) * 0.55)
            if abs(delta) < 0.02 * (hi - lo):
                delta = 0.05 * (hi - lo) * rng.choice([-1.0, 1.0])
            new_val = round(_clamp(base + delta, lo, hi), 3)
            if new_val != base:
                child[gname][gene_name] = new_val
                mut_log.append({
                    "group": gname,
                    "gene": gene_name,
                    "label_vi": spec.get("label_vi", gene_name),
                    "old": base,
                    "new": new_val,
                    "kind": "ARCHITECTURAL_NUMERIC",
                })
        elif spec["type"] == "enum":
            choices = list(spec["choices"])
            if division == "BUSINESS":
                choices = [c for c in choices if "quant" not in c]
            alts = [c for c in choices if c != old_val]
            if alts:
                new_val = rng.choice(alts)
                child[gname][gene_name] = new_val
                mut_log.append({
                    "group": gname,
                    "gene": gene_name,
                    "label_vi": spec.get("label_vi", gene_name),
                    "old": old_val,
                    "new": new_val,
                    "kind": "ARCHITECTURAL_SHIFT",
                })

    return child, mut_log


def crossover_dna_proven_traits(
    researcher_parent: tuple[str, dict[str, dict[str, Any]]],
    builder_parent: tuple[str, dict[str, dict[str, Any]]],
    acquirer_parent: tuple[str, dict[str, dict[str, Any]]],
    division: str,
    rng: random.Random,
    schema: dict[str, Any] | None = None,
) -> tuple[dict[str, dict[str, Any]], list[str], list[dict[str, Any]]]:
    """
    Proven-Trait Crossover (Section 10.3):
      - Intelligence group from top Researcher parent
      - Execution group from top Builder parent
      - Business group (and channel_bias) from top Acquirer parent
      - Blended Personality & Adaptation + 1 controlled architectural mutation
      - NEVER merges Private Memories!
    """
    r_id, r_dna = researcher_parent
    b_id, b_dna = builder_parent
    a_id, a_dna = acquirer_parent

    child: dict[str, dict[str, Any]] = {
        "Personality": {},
        "Intelligence": copy.deepcopy(r_dna.get("Intelligence", {})),
        "Business": copy.deepcopy(a_dna.get("Business", {})),
        "Execution": copy.deepcopy(b_dna.get("Execution", {})),
        "Adaptation": {},
    }
    # Take proven acquisition channel from acquirer parent while keeping builder's build/experiment style
    if "channel_bias" in (a_dna.get("Execution") or {}):
        child["Execution"]["channel_bias"] = a_dna["Execution"]["channel_bias"]

    # Blend numeric Personality & Adaptation traits across parents
    for gname in ("Personality", "Adaptation"):
        keys = set((r_dna.get(gname) or {}).keys()) | set((b_dna.get(gname) or {}).keys()) | set((a_dna.get(gname) or {}).keys())
        for k in keys:
            vals = [
                float(p.get(gname, {}).get(k))
                for p in (r_dna, b_dna, a_dna)
                if k in (p.get(gname) or {}) and isinstance(p[gname][k], (int, float))
            ]
            if vals:
                child[gname][k] = round(sum(vals) / len(vals), 3)

    parent_ids = list(dict.fromkeys([r_id, b_id, a_id]))
    crossover_log: list[dict[str, Any]] = [
        {"group": "Intelligence", "gene": "*", "source_parent": r_id, "kind": "CROSSOVER_TRAIT"},
        {"group": "Execution", "gene": "*", "source_parent": b_id, "kind": "CROSSOVER_TRAIT"},
        {"group": "Business+Channel", "gene": "*", "source_parent": a_id, "kind": "CROSSOVER_TRAIT"},
    ]
    child, extra_muts = mutate_dna_architectural(child, division, rng, schema=schema, min_changes=1, max_changes=1)
    return child, parent_ids, crossover_log + extra_muts


def generate_novelty_dna(
    existing_dnas: list[dict[str, dict[str, Any]]],
    division: str,
    rng: random.Random,
    schema: dict[str, Any] | None = None,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    """Novelty Search (Section 10.4): deliberately craft a DNA far from existing active population."""
    sch = schema or load_dna_schema()
    groups = sch["groups"]
    dna: dict[str, dict[str, Any]] = {}

    for gname, gdata in groups.items():
        dna[gname] = {}
        for gene_name, spec in gdata["genes"].items():
            if spec["type"] == "float":
                lo, hi = float(spec["min"]), float(spec["max"])
                used = [float(d.get(gname, {}).get(gene_name, (lo + hi) / 2.0)) for d in existing_dnas if d]
                avg_u = sum(used) / len(used) if used else (lo + hi) / 2.0
                # Push toward the less explored side of the interval
                target = hi - (hi - lo) * rng.uniform(0.05, 0.25) if avg_u < (lo + hi) / 2.0 else lo + (hi - lo) * rng.uniform(0.05, 0.25)
                dna[gname][gene_name] = round(_clamp(target, lo, hi), 3)
            else:
                choices = list(spec["choices"])
                if division == "TRADING" and gname == "Business":
                    quant_c = [c for c in choices if "quant" in c or c == "free_with_pro"]
                    dna[gname][gene_name] = quant_c[0] if quant_c else choices[0]
                    continue
                if division == "BUSINESS":
                    choices = [c for c in choices if "quant" not in c]
                freq = {c: 0 for c in choices}
                for d in existing_dnas:
                    v = (d.get(gname) or {}).get(gene_name)
                    if v in freq:
                        freq[v] += 1
                min_f = min(freq.values()) if freq else 0
                rarest = [c for c, cnt in freq.items() if cnt == min_f]
                dna[gname][gene_name] = rng.choice(rarest or choices)

    return dna, [{"group": "ALL", "gene": "NOVELTY_EXPLORER", "kind": "NOVELTY_SPAWN", "note": "Sinh có chủ đích khác xa quần thể hiện tại"}]
