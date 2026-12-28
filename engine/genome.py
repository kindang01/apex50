"""Genome definition, 50-agent variance seeding, and controlled mutation engine."""

from __future__ import annotations

import copy
import random
from typing import Any

ARCHETYPES: dict[str, dict[str, Any]] = {
    "QUANT_MOMENTUM": {
        "label_vi": "Quant Theo Xu Hướng (Crypto)",
        "channel_group": "QUANT_PAPER",
        "prefix": "QM",
        "description": "Bot định lượng bám xu hướng trên giá Crypto thật (Paper mode) + xuất báo cáo tín hiệu bán được.",
    },
    "QUANT_MEAN_REV": {
        "label_vi": "Quant Đảo Chiều & Biến Động (Crypto)",
        "channel_group": "QUANT_PAPER",
        "prefix": "QR",
        "description": "Bot bắt vùng quá mua/quá bán và đảo chiều biến động trên dữ liệu giá thật + xuất cảnh báo định lượng.",
    },
    "DIGITAL_PRODUCT": {
        "label_vi": "Sản Phẩm Số 0-Vốn (Gumroad/Template)",
        "channel_group": "ZERO_CAP_ASSET",
        "prefix": "DP",
        "description": "Tạo bộ tài sản số hoàn chỉnh (Prompt Pack, Notion/Code Template, Playbook) kèm trang bán hàng.",
    },
    "CONTENT_AFFILIATE": {
        "label_vi": "Nội Dung Viral & Affiliate",
        "channel_group": "ZERO_CAP_ASSET",
        "prefix": "CA",
        "description": "Sản xuất kịch bản Shorts/Reels, bài SEO so sánh công cụ AI và phễu gắn link tiếp thị liên kết.",
    },
    "MICRO_SAAS_FREELANCE": {
        "label_vi": "Micro-Tool & Gói Dịch Vụ Tự Động",
        "channel_group": "ZERO_CAP_ASSET",
        "prefix": "MS",
        "description": "Tạo script tiện ích nhỏ (Python/HTML) + gói đề xuất dịch vụ tự động hóa gửi khách hàng Freelance/B2B.",
    },
}

ARCHETYPE_LIST = list(ARCHETYPES.keys())

ASSET_PAIRS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "AVAXUSDT"]
NICHES = [
    "AI Automation cho SME",
    "Phân tích dữ liệu & Tài chính cá nhân",
    "Lập trình Python & DevOps",
    "Marketing & Content ngắn đa kênh",
    "Năng suất cá nhân & Notion Workspace",
    "Thương mại điện tử & Dropship",
    "Crypto On-chain & Quản trị rủi ro",
    "Freelance quốc tế & Tạo CV/Proposal",
]
HOOK_STYLES = [
    "Contrarian-Data",
    "Zero-to-One Blueprint",
    "Mistake-Avoidance",
    "Speed-Hack-Checklist",
    "Case-Study-Teardown",
]
DISTRIBUTION_CHANNELS = [
    "Gumroad + X/Threads",
    "YouTube Shorts + Affiliate Hub",
    "GitHub + LemonSqueezy",
    "Substack + Telegram Signal",
    "Upwork/Fiverr Direct Outreach",
]

CODENAME_ADJECTIVES = [
    "Apex", "Nova", "Vortex", "Kestrel", "Pulse", "Vector", "Cipher", "Aegis",
    "Helios", "Prism", "Zenith", "Stratos", "Flux", "Cobalt", "Onyx", "Valkyrie",
    "Orion", "Titan", "Quanta", "Nimbus", "Sable", "Arc", "Lyra", "Chrono", "Solis",
]

# Continuous gene bounds (min, max)
GENE_BOUNDS: dict[str, tuple[float, float]] = {
    "risk_tolerance": (0.10, 0.95),
    "signal_threshold": (0.004, 0.045),
    "lookback_hours": (4.0, 96.0),
    "stop_loss_pct": (0.8, 8.0),
    "take_profit_pct": (1.5, 18.0),
    "position_sizing": (0.15, 0.95),
    "price_point_usd": (5.0, 79.0),
    "quality_focus": (0.35, 0.98),
    "cadence_aggression": (0.25, 0.98),
    "exploration_bias": (0.05, 0.65),
    "personal_sigma": (0.04, 0.25),
}


def clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))


def generate_initial_genome(archetype: str, index: int, rng: random.Random) -> dict[str, Any]:
    """Generate a deliberately distinct genome with controlled variance for each of the 50 agents."""
    # Spread baseline parameters across the cohort so every agent explores a distinct niche/error space
    spread = (index % 10) / 9.0  # 0.0 .. 1.0 stratified spread

    genome: dict[str, Any] = {
        "archetype": archetype,
        "asset_pair": ASSET_PAIRS[(index + rng.randint(0, 2)) % len(ASSET_PAIRS)],
        "niche": NICHES[(index + rng.randint(0, 1)) % len(NICHES)],
        "hook_style": HOOK_STYLES[index % len(HOOK_STYLES)],
        "distribution_channel": DISTRIBUTION_CHANNELS[index % len(DISTRIBUTION_CHANNELS)],
        "risk_tolerance": round(clamp(0.18 + spread * 0.68 + rng.gauss(0, 0.06), *GENE_BOUNDS["risk_tolerance"]), 4),
        "signal_threshold": round(clamp(0.006 + spread * 0.030 + rng.gauss(0, 0.003), *GENE_BOUNDS["signal_threshold"]), 5),
        "lookback_hours": round(clamp(6.0 + spread * 72.0 + rng.gauss(0, 6.0), *GENE_BOUNDS["lookback_hours"]), 1),
        "stop_loss_pct": round(clamp(1.2 + spread * 5.0 + rng.gauss(0, 0.4), *GENE_BOUNDS["stop_loss_pct"]), 2),
        "take_profit_pct": round(clamp(2.5 + spread * 12.0 + rng.gauss(0, 0.9), *GENE_BOUNDS["take_profit_pct"]), 2),
        "position_sizing": round(clamp(0.25 + spread * 0.60 + rng.gauss(0, 0.06), *GENE_BOUNDS["position_sizing"]), 3),
        "price_point_usd": round(clamp(7.0 + spread * 55.0 + rng.gauss(0, 4.0), *GENE_BOUNDS["price_point_usd"]), 2),
        "quality_focus": round(clamp(0.45 + spread * 0.45 + rng.gauss(0, 0.05), *GENE_BOUNDS["quality_focus"]), 3),
        "cadence_aggression": round(clamp(0.35 + (1.0 - spread * 0.5) * 0.50 + rng.gauss(0, 0.06), *GENE_BOUNDS["cadence_aggression"]), 3),
        "exploration_bias": round(clamp(0.10 + spread * 0.45 + rng.gauss(0, 0.04), *GENE_BOUNDS["exploration_bias"]), 3),
        "personal_sigma": round(clamp(0.06 + spread * 0.14 + rng.gauss(0, 0.02), *GENE_BOUNDS["personal_sigma"]), 4),
    }

    # Tune archetype-specific emphasis while preserving cross-agent variance
    if archetype == "QUANT_MOMENTUM":
        genome["distribution_channel"] = "Substack + Telegram Signal"
        genome["take_profit_pct"] = round(clamp(genome["take_profit_pct"] * 1.15, *GENE_BOUNDS["take_profit_pct"]), 2)
    elif archetype == "QUANT_MEAN_REV":
        genome["distribution_channel"] = "Substack + Telegram Signal"
        genome["stop_loss_pct"] = round(clamp(genome["stop_loss_pct"] * 0.85, *GENE_BOUNDS["stop_loss_pct"]), 2)
    elif archetype == "DIGITAL_PRODUCT":
        genome["distribution_channel"] = rng.choice(["Gumroad + X/Threads", "GitHub + LemonSqueezy"])
        genome["price_point_usd"] = round(clamp(genome["price_point_usd"], 9.0, 59.0), 2)
    elif archetype == "CONTENT_AFFILIATE":
        genome["distribution_channel"] = "YouTube Shorts + Affiliate Hub"
        genome["price_point_usd"] = round(clamp(genome["price_point_usd"] * 0.6, 5.0, 35.0), 2)
    elif archetype == "MICRO_SAAS_FREELANCE":
        genome["distribution_channel"] = rng.choice(["Upwork/Fiverr Direct Outreach", "GitHub + LemonSqueezy"])
        genome["price_point_usd"] = round(clamp(genome["price_point_usd"] * 1.25, 15.0, 79.0), 2)

    return genome


def mutate_genome(
    parent_genome: dict[str, Any],
    base_sigma: float,
    archetype_mutation_prob: float,
    rng: random.Random,
) -> tuple[dict[str, Any], str, list[dict[str, Any]]]:
    """
    Clone parent genome with small controlled mutations ('sai số nhỏ').
    Returns: (child_genome, child_archetype, mutation_diffs).
    """
    child = copy.deepcopy(parent_genome)
    diffs: list[dict[str, Any]] = []

    # Combine global mutation sigma with parent's own personal_sigma
    effective_sigma = clamp(
        0.65 * base_sigma + 0.35 * float(parent_genome.get("personal_sigma", base_sigma)),
        0.03,
        0.35,
    )

    # Mutate 3 to 5 continuous genes per clone so changes stay targeted & interpretable
    continuous_keys = list(GENE_BOUNDS.keys())
    num_mut = rng.randint(3, 5)
    chosen_keys = rng.sample(continuous_keys, k=num_mut)

    for key in chosen_keys:
        low, high = GENE_BOUNDS[key]
        old_val = float(child.get(key, (low + high) / 2.0))
        span = high - low
        delta = rng.gauss(0.0, effective_sigma * span * 0.35)
        if abs(delta) < 1e-6:
            delta = (0.02 * span) * rng.choice([-1.0, 1.0])
        new_val = clamp(old_val + delta, low, high)
        precision = 5 if key == "signal_threshold" else (4 if key in ("risk_tolerance", "personal_sigma") else (1 if key == "lookback_hours" else 2))
        new_val = round(new_val, precision)
        if new_val != old_val:
            pct = round(((new_val - old_val) / old_val) * 100.0, 2) if old_val != 0 else 0.0
            child[key] = new_val
            diffs.append({
                "gene": key,
                "old": old_val,
                "new": new_val,
                "delta_pct": pct,
            })

    # Occasional discrete micro-mutation (hook style, asset pair, or niche refinement)
    if rng.random() < 0.35:
        cat_field = rng.choice(["hook_style", "asset_pair", "niche"])
        pool = HOOK_STYLES if cat_field == "hook_style" else (ASSET_PAIRS if cat_field == "asset_pair" else NICHES)
        old_cat = child.get(cat_field)
        alternatives = [x for x in pool if x != old_cat]
        if alternatives:
            new_cat = rng.choice(alternatives)
            child[cat_field] = new_cat
            diffs.append({
                "gene": cat_field,
                "old": old_cat,
                "new": new_cat,
                "delta_pct": None,
            })

    # Rare cross-archetype exploration mutation
    child_archetype = str(parent_genome.get("archetype", "DIGITAL_PRODUCT"))
    if rng.random() < archetype_mutation_prob:
        other_types = [a for a in ARCHETYPE_LIST if a != child_archetype]
        new_arch = rng.choice(other_types)
        diffs.append({
            "gene": "archetype",
            "old": child_archetype,
            "new": new_arch,
            "delta_pct": None,
        })
        child_archetype = new_arch
        child["archetype"] = new_arch

    return child, child_archetype, diffs


def make_codename(archetype: str, seq: int, generation: int) -> str:
    prefix = ARCHETYPES.get(archetype, {}).get("prefix", "AG")
    adj = CODENAME_ADJECTIVES[(seq - 1) % len(CODENAME_ADJECTIVES)]
    return f"{prefix}-{adj}-G{generation}"
