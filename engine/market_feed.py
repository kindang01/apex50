"""Real-time Crypto market feed (Binance / CoinGecko public API) with deterministic fallback."""

from __future__ import annotations

import hashlib
import json
import math
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

import numpy as np

from .genome import ASSET_PAIRS

COINGECKO_IDS = {
    "BTCUSDT": "bitcoin",
    "ETHUSDT": "ethereum",
    "SOLUSDT": "solana",
    "BNBUSDT": "binancecoin",
    "XRPUSDT": "ripple",
    "AVAXUSDT": "avalanche-2",
}

BASELINE_PRICES = {
    "BTCUSDT": 94500.0,
    "ETHUSDT": 3350.0,
    "SOLUSDT": 192.0,
    "BNBUSDT": 685.0,
    "XRPUSDT": 2.18,
    "AVAXUSDT": 38.5,
}


def _http_get_json(url: str, timeout: float = 5.0) -> Any:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "APEX50-Evolutionary-Engine/1.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _compute_indicators(closes: list[float]) -> dict[str, float]:
    arr = np.asarray(closes, dtype=float)
    if len(arr) < 15:
        return {
            "price": float(arr[-1]) if len(arr) else 0.0,
            "return_1h": 0.0,
            "return_4h": 0.0,
            "return_24h": 0.0,
            "rsi_14": 50.0,
            "ema_trend": 0.0,
            "zscore_24h": 0.0,
            "vol_24h": 0.015,
        }

    price = float(arr[-1])
    ret_1h = float((arr[-1] - arr[-2]) / arr[-2]) if arr[-2] > 0 else 0.0
    ret_4h = float((arr[-1] - arr[-5]) / arr[-5]) if len(arr) >= 5 and arr[-5] > 0 else ret_1h
    ret_24h = float((arr[-1] - arr[-25]) / arr[-25]) if len(arr) >= 25 and arr[-25] > 0 else ret_4h

    # RSI(14)
    deltas = np.diff(arr[-15:])
    gains = np.where(deltas > 0, deltas, 0.0)
    losses = np.where(deltas < 0, -deltas, 0.0)
    avg_gain = float(np.mean(gains))
    avg_loss = float(np.mean(losses))
    if avg_loss == 0:
        rsi_14 = 100.0 if avg_gain > 0 else 50.0
    else:
        rs = avg_gain / avg_loss
        rsi_14 = 100.0 - (100.0 / (1.0 + rs))

    # Fast vs Slow EMA ratio
    fast = float(np.mean(arr[-6:]))
    slow = float(np.mean(arr[-24:])) if len(arr) >= 24 else float(np.mean(arr))
    ema_trend = (fast - slow) / slow if slow > 0 else 0.0

    # 24h Z-score and realized volatility
    window = arr[-24:] if len(arr) >= 24 else arr
    mean_w = float(np.mean(window))
    std_w = float(np.std(window))
    zscore = (price - mean_w) / std_w if std_w > 1e-9 else 0.0
    log_rets = np.diff(np.log(np.maximum(window, 1e-9)))
    vol_24h = float(np.std(log_rets) * math.sqrt(24.0)) if len(log_rets) > 1 else 0.02

    return {
        "price": round(price, 4),
        "return_1h": round(ret_1h, 6),
        "return_4h": round(ret_4h, 6),
        "return_24h": round(ret_24h, 6),
        "rsi_14": round(rsi_14, 2),
        "ema_trend": round(ema_trend, 6),
        "zscore_24h": round(zscore, 4),
        "vol_24h": round(max(0.004, vol_24h), 5),
    }


def _fetch_binance(symbols: list[str]) -> dict[str, dict[str, float]] | None:
    snapshot: dict[str, dict[str, float]] = {}
    for sym in symbols:
        url = f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1h&limit=48"
        klines = _http_get_json(url, timeout=4.0)
        closes = [float(k[4]) for k in klines]
        snapshot[sym] = _compute_indicators(closes)
    return snapshot


def _fetch_coingecko(symbols: list[str]) -> dict[str, dict[str, float]] | None:
    ids = ",".join(COINGECKO_IDS[s] for s in symbols if s in COINGECKO_IDS)
    url = (
        f"https://api.coingecko.com/api/v3/simple/price"
        f"?ids={ids}&vs_currencies=usd&include_24hr_change=true"
    )
    data = _http_get_json(url, timeout=5.0)
    snapshot: dict[str, dict[str, float]] = {}
    for sym in symbols:
        cid = COINGECKO_IDS[sym]
        entry = data.get(cid)
        if not entry:
            return None
        price = float(entry["usd"])
        chg24 = float(entry.get("usd_24h_change", 0.0)) / 100.0
        vol = max(0.012, min(0.09, abs(chg24) * 1.15 + 0.015))
        rsi = max(15.0, min(85.0, 50.0 + chg24 * 320.0))
        snapshot[sym] = {
            "price": round(price, 4),
            "return_1h": round(chg24 / 12.0, 6),
            "return_4h": round(chg24 / 3.5, 6),
            "return_24h": round(chg24, 6),
            "rsi_14": round(rsi, 2),
            "ema_trend": round(chg24 * 0.45, 6),
            "zscore_24h": round(max(-3.0, min(3.0, chg24 / max(vol, 0.01))), 4),
            "vol_24h": round(vol, 5),
        }
    return snapshot


def _generate_fallback_snapshot(seed_tag: str, symbols: list[str]) -> dict[str, dict[str, float]]:
    """Deterministic volatility-calibrated market snapshot when offline/sandboxed."""
    snapshot: dict[str, dict[str, float]] = {}
    for sym in symbols:
        digest = hashlib.sha256(f"{seed_tag}:{sym}".encode("utf-8")).digest()
        seed_int = int.from_bytes(digest[:8], "big")
        rng = np.random.default_rng(seed_int)
        base = BASELINE_PRICES.get(sym, 100.0)
        # Generate 48 hourly closes with realistic crypto drift + volatility clustering
        regime_drift = float(rng.normal(0.0003, 0.0018))
        hourly_vol = float(rng.uniform(0.0045, 0.016))
        rets = rng.normal(regime_drift, hourly_vol, size=48)
        closes = [base]
        for r in rets:
            closes.append(max(base * 0.3, closes[-1] * (1.0 + float(r))))
        snapshot[sym] = _compute_indicators(closes)
    return snapshot


def fetch_market_snapshot(
    seed_tag: str | None = None,
    prefer_live: bool = True,
) -> tuple[str, dict[str, dict[str, float]]]:
    """
    Fetch real-time market snapshot for all tracked crypto pairs.
    Returns (source_label, snapshot_dict).
    """
    symbols = list(ASSET_PAIRS)
    if prefer_live:
        try:
            data = _fetch_binance(symbols)
            if data:
                return "LIVE_BINANCE", data
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            pass

        try:
            data = _fetch_coingecko(symbols)
            if data:
                return "LIVE_COINGECKO", data
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            pass

    tag = seed_tag or datetime.now(timezone.utc).strftime("%Y-%m-%d-%H")
    return "OFFLINE_SYNTHETIC_FALLBACK", _generate_fallback_snapshot(tag, symbols)
