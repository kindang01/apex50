"""APEX-50 v7 Real-Candle Forward-Testing Trading Lab (ZERO random noise / ZERO rng.gauss).

Every paper trade for the 4 active Virtual Trading Agents:
  1. Opens strictly at a real observed market close price (`entry_price`, `entry_ts`).
  2. Tracks exact Take-Profit (`tp`) and Stop-Loss (`sl`) levels on real OHLC candles (`high` / `low`).
  3. Conservative tie-break: if a single candle touches both SL and TP, STOP_LOSS fills first.
  4. Deducts realistic round-trip taker fee (0.10%) deterministically.
  5. If the market feed is offline (`OFFLINE_SYNTHETIC_FALLBACK`), refuses to fabricate P&L!
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any

from .config import SystemConfig
from .db import utc_now_iso

ROUND_TRIP_FEE_RATE = 0.0010  # 0.10% deterministic taker fee + slippage model


def _parse_iso(ts: str) -> datetime:
    try:
        return datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except Exception:
        return datetime.now(timezone.utc)


def _compute_realized_pnl(side: str, entry: float, exit_p: float, notional: float) -> tuple[float, float, float]:
    if entry <= 0:
        return 0.0, 0.0, 0.0
    raw_ret = ((exit_p - entry) / entry) if side == "LONG" else ((entry - exit_p) / entry)
    fee_usd = round(notional * ROUND_TRIP_FEE_RATE, 4)
    pnl_usd = round(notional * raw_ret - fee_usd, 2)
    net_ret_pct = round((pnl_usd / max(1.0, notional)) * 100.0, 3)
    return pnl_usd, fee_usd, net_ret_pct


def evaluate_trading_agent_on_candles(
    conn: Any,
    agent: dict[str, Any],
    genome: dict[str, Any],
    market_source: str,
    market_snapshot: dict[str, dict[str, Any]],
    cfg: SystemConfig,
    allow_offline_test: bool = False,
) -> tuple[float, float, str, dict[str, Any]]:
    """
    Evaluate one Virtual Trading Agent deterministically against real OHLC candles.
    Returns: (realized_pnl_delta_usd, quality_score, action_summary, metrics_dict).
    """
    pair = str(genome.get("asset_pair", "BTCUSDT"))
    m = market_snapshot.get(pair) or next(iter(market_snapshot.values()))
    is_real = bool(m.get("is_real_market", False)) and market_source.startswith("LIVE_")
    candles: list[dict[str, Any]] = m.get("candles") or []
    latest_price = float(m.get("price") or (candles[-1]["close"] if candles else 0.0))
    latest_ts = str(candles[-1]["close_time"]) if candles else utc_now_iso()

    if not is_real and not allow_offline_test:
        return (
            0.0,
            50.0,
            f"[Virtual Lab • Chờ Nến Thật] {pair} tạm dừng mở/đóng lệnh vì mất kết nối sàn ({market_source}) — 0$ giả lập",
            {
                "pair": pair,
                "price": latest_price,
                "direction": 0,
                "market_source": market_source,
                "is_real_market": False,
                "rsi_14": float(m.get("rsi_14", 50.0)),
                "zscore_24h": float(m.get("zscore_24h", 0.0)),
            },
        )

    aid = agent["id"]
    archetype = agent["archetype"]
    notional = round(cfg.paper_notional_per_quant_agent_usd * float(genome.get("position_sizing", 0.5)), 2)
    sig_thresh = float(genome.get("signal_threshold", 0.015))
    sl_pct = float(genome.get("stop_loss_pct", 2.5)) / 100.0
    tp_pct = float(genome.get("take_profit_pct", 6.0)) / 100.0
    lookback = float(genome.get("lookback_hours", 24.0))
    max_hold_hours = max(12, min(168, int(round(lookback * 3.0))))

    ret_4h = float(m.get("return_4h", 0.0))
    ret_24h = float(m.get("return_24h", 0.0))
    ema_trend = float(m.get("ema_trend", 0.0))
    zscore = float(m.get("zscore_24h", 0.0))
    rsi = float(m.get("rsi_14", 50.0))

    now = utc_now_iso()
    realized_delta = 0.0
    closed_info: dict[str, Any] | None = None

    # 1) Check any OPEN paper trade against chronological real OHLC candles since entry_ts
    open_row = conn.execute(
        "SELECT * FROM paper_trades WHERE agent_id = ? AND status = 'OPEN' ORDER BY id DESC LIMIT 1",
        (aid,),
    ).fetchone()

    if open_row is not None:
        trade = dict(open_row)
        t_pair = trade["pair"]
        tm = market_snapshot.get(t_pair) or m
        t_candles = tm.get("candles") or candles
        entry_dt = _parse_iso(trade["entry_ts"])
        side = trade["side"]
        entry_p = float(trade["entry_price"])
        tp = float(trade["tp"])
        sl = float(trade["sl"])
        t_notional = float(trade["notional_usd"])
        t_max_hold = int(trade.get("max_hold_hours") or max_hold_hours)

        exit_price: float | None = None
        exit_reason: str | None = None
        exit_ts: str | None = None

        for c in t_candles:
            c_close_dt = _parse_iso(c["close_time"])
            if c_close_dt <= entry_dt:
                continue
            hi = float(c["high"])
            lo = float(c["low"])
            cl = float(c["close"])
            if side == "LONG":
                # Conservative rule: if both SL and TP touched in same candle, SL executes first
                if lo <= sl:
                    exit_price, exit_reason, exit_ts = sl, "STOP_LOSS", c["close_time"]
                    break
                if hi >= tp:
                    exit_price, exit_reason, exit_ts = tp, "TAKE_PROFIT", c["close_time"]
                    break
            else:
                if hi >= sl:
                    exit_price, exit_reason, exit_ts = sl, "STOP_LOSS", c["close_time"]
                    break
                if lo <= tp:
                    exit_price, exit_reason, exit_ts = tp, "TAKE_PROFIT", c["close_time"]
                    break

            held_hours = (c_close_dt - entry_dt).total_seconds() / 3600.0
            if held_hours >= t_max_hold:
                exit_price, exit_reason, exit_ts = cl, "TIME_EXIT", c["close_time"]
                break

        if exit_price is not None and exit_reason and exit_ts:
            pnl_usd, fee_usd, net_ret_pct = _compute_realized_pnl(side, entry_p, exit_price, t_notional)
            conn.execute(
                """
                UPDATE paper_trades
                SET exit_ts = ?, exit_price = ?, exit_reason = ?, fee_usd = ?, pnl_usd = ?,
                    status = 'CLOSED', verified_candle_ts = ?
                WHERE id = ?
                """,
                (exit_ts, round(exit_price, 6), exit_reason, round(fee_usd, 4), pnl_usd, exit_ts, trade["id"]),
            )
            realized_delta = pnl_usd
            closed_info = {
                "trade_id": trade["id"],
                "pair": t_pair,
                "side": side,
                "entry": entry_p,
                "exit": exit_price,
                "reason": exit_reason,
                "pnl_usd": pnl_usd,
                "net_ret_pct": net_ret_pct,
            }
            open_row = None
        else:
            # Still open — report live unrealized P&L honestly (does NOT add to realized_delta!)
            cur_p = float(tm.get("price") or latest_price)
            unr_pnl, _f, unr_pct = _compute_realized_pnl(side, entry_p, cur_p, t_notional)
            action = (
                f"[Nến Thật • Đang Giữ] {side} {t_pair} @ ${entry_p:,.2f} → Hiện ${cur_p:,.2f} "
                f"(TP ${tp:,.2f} / SL ${sl:,.2f}) | Tạm tính {unr_pnl:+.2f}$ ({unr_pct:+.2f}%)"
            )
            metrics = {
                "pair": t_pair,
                "price": cur_p,
                "entry_price": entry_p,
                "tp": tp,
                "sl": sl,
                "direction": 1 if side == "LONG" else -1,
                "unrealized_pnl_usd": unr_pnl,
                "net_ret_pct": unr_pct,
                "notional_usd": t_notional,
                "market_source": market_source,
                "is_real_market": is_real,
                "rsi_14": rsi,
                "zscore_24h": zscore,
                "trade_state": "OPEN",
            }
            return 0.0, round(max(10.0, min(95.0, 55.0 + unr_pct * 4.0)), 2), action, metrics

    # 2) No open trade -> evaluate deterministic real-candle entry rule
    long_weight = min(1.0, max(0.0, (lookback - 4.0) / 92.0))
    blended_ret = (1.0 - long_weight) * ret_4h + long_weight * ret_24h

    direction = 0
    strategy_rule = ""
    if archetype == "QUANT_MOMENTUM":
        signal_strength = blended_ret * 0.65 + ema_trend * 0.35
        if signal_strength > sig_thresh * 0.45:
            direction = 1
            strategy_rule = f"MOMENTUM_LONG(sig={signal_strength:+.4f}>thr={sig_thresh*0.45:.4f})"
        elif signal_strength < -sig_thresh * 0.45:
            direction = -1
            strategy_rule = f"MOMENTUM_SHORT(sig={signal_strength:+.4f}<-thr={sig_thresh*0.45:.4f})"
    else:
        if zscore < -0.55 or rsi < 40.0:
            direction = 1
            strategy_rule = f"MEAN_REV_LONG(z={zscore:.2f},rsi={rsi:.1f})"
        elif zscore > 0.55 or rsi > 60.0:
            direction = -1
            strategy_rule = f"MEAN_REV_SHORT(z={zscore:.2f},rsi={rsi:.1f})"

    if direction != 0 and latest_price > 0:
        side = "LONG" if direction > 0 else "SHORT"
        tp = round(latest_price * (1.0 + tp_pct if direction > 0 else 1.0 - tp_pct), 6)
        sl = round(latest_price * (1.0 - sl_pct if direction > 0 else 1.0 + sl_pct), 6)
        conn.execute(
            """
            INSERT INTO paper_trades (
                agent_id, pair, side, strategy_rule, notional_usd,
                entry_ts, entry_price, tp, sl, max_hold_hours,
                fee_usd, pnl_usd, status, market_source, verified_candle_ts, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0.0, 0.0, 'OPEN', ?, ?, ?)
            """,
            (aid, pair, side, strategy_rule, notional, latest_ts, latest_price, tp, sl, max_hold_hours, market_source, latest_ts, now),
        )
        prefix = (
            f"Đóng lệnh cũ ({closed_info['reason']} {closed_info['pnl_usd']:+.2f}$) & "
            if closed_info
            else ""
        )
        action = (
            f"[Nến Thật • Mở Lệnh] {prefix}{side} {pair} @ ${latest_price:,.2f} "
            f"| TP ${tp:,.2f} (+{tp_pct*100:.1f}%) / SL ${sl:,.2f} (-{sl_pct*100:.1f}%) | {market_source}"
        )
        metrics = {
            "pair": pair,
            "price": latest_price,
            "entry_price": latest_price,
            "tp": tp,
            "sl": sl,
            "direction": direction,
            "notional_usd": notional,
            "strategy_rule": strategy_rule,
            "market_source": market_source,
            "is_real_market": is_real,
            "closed_trade": closed_info,
            "rsi_14": rsi,
            "zscore_24h": zscore,
            "trade_state": "OPENED_NEW",
        }
        q_score = round(max(20.0, min(95.0, 60.0 + realized_delta * 1.2)), 2)
        return realized_delta, q_score, action, metrics

    # Hold (no signal met)
    prefix = (
        f"Đã đóng {closed_info['side']} {closed_info['pair']} ({closed_info['reason']} {closed_info['pnl_usd']:+.2f}$) • "
        if closed_info
        else ""
    )
    action = f"[Nến Thật • Đứng Ngoài] {prefix}Hold {pair} @ ${latest_price:,.2f} (chưa đạt ngưỡng vào lệnh)"
    metrics = {
        "pair": pair,
        "price": latest_price,
        "direction": 0,
        "notional_usd": notional,
        "market_source": market_source,
        "is_real_market": is_real,
        "closed_trade": closed_info,
        "rsi_14": rsi,
        "zscore_24h": zscore,
        "trade_state": "FLAT",
    }
    return realized_delta, round(max(20.0, min(95.0, 55.0 + realized_delta * 1.2)), 2), action, metrics


def get_trading_agent_stats(
    conn: Any,
    agent_id: str,
    cfg: SystemConfig,
    latest_prices: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Compute true forward-test stats strictly from `paper_trades` (real-candle verified trades only)."""
    cap = float(cfg.paper_notional_per_quant_agent_usd or 650.0)
    now_dt = datetime.now(timezone.utc)
    cut_7d = (now_dt - timedelta(days=7)).isoformat()
    cut_30d = (now_dt - timedelta(days=30)).isoformat()

    rows = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM paper_trades WHERE agent_id = ? ORDER BY id ASC",
            (agent_id,),
        ).fetchall()
    ]
    closed_live = [r for r in rows if r["status"] == "CLOSED" and str(r.get("market_source", "")).startswith("LIVE_")]
    open_trades = [r for r in rows if r["status"] == "OPEN"]

    total_pnl = round(sum(float(r["pnl_usd"]) for r in closed_live), 2)
    wk_closed = [r for r in closed_live if str(r.get("exit_ts") or r.get("created_at") or "") >= cut_7d]
    mo_closed = [r for r in closed_live if str(r.get("exit_ts") or r.get("created_at") or "") >= cut_30d]
    wk_pnl = round(sum(float(r["pnl_usd"]) for r in wk_closed), 2)

    wk_total_cnt = sum(1 for r in rows if str(r.get("created_at") or "") >= cut_7d and str(r.get("market_source", "")).startswith("LIVE_"))
    mo_total_cnt = sum(1 for r in rows if str(r.get("created_at") or "") >= cut_30d and str(r.get("market_source", "")).startswith("LIVE_"))
    all_live_cnt = sum(1 for r in rows if str(r.get("market_source", "")).startswith("LIVE_"))

    wins = sum(1 for r in closed_live if float(r["pnl_usd"]) > 0)
    win_rate = round((wins / len(closed_live)) * 100.0, 1) if closed_live else 0.0

    # Equity curve -> Max Drawdown % & Sharpe proxy
    eq = cap
    peak = cap
    max_dd_pct = 0.0
    rets: list[float] = []
    for r in closed_live:
        pnl = float(r["pnl_usd"])
        notional = max(1.0, float(r.get("notional_usd") or cap))
        rets.append(pnl / notional)
        eq += pnl
        if eq > peak:
            peak = eq
        dd = ((peak - eq) / peak) * 100.0 if peak > 0 else 0.0
        if dd > max_dd_pct:
            max_dd_pct = dd

    sharpe = 0.0
    if len(rets) >= 3:
        mean_r = sum(rets) / len(rets)
        var_r = sum((x - mean_r) ** 2 for x in rets) / len(rets)
        std_r = math.sqrt(var_r)
        if std_r > 1e-6:
            sharpe = round((mean_r / std_r) * math.sqrt(len(rets)), 2)

    # Unrealized P&L on active open position
    open_pos = open_trades[-1] if open_trades else None
    unrealized_pnl = 0.0
    if open_pos and latest_prices:
        cur_p = latest_prices.get(open_pos["pair"])
        if cur_p:
            unrealized_pnl, _, _ = _compute_realized_pnl(
                open_pos["side"], float(open_pos["entry_price"]), float(cur_p), float(open_pos["notional_usd"])
            )

    equity = round(cap + total_pnl, 2)
    roi_pct = round(((equity - cap) / cap) * 100.0, 2)
    sample_ready = len(closed_live) >= cfg.trading_min_trades_for_eval

    return {
        "capital": cap,
        "equity": equity,
        "roi_pct": roi_pct,
        "weekly_pnl_usd": wk_pnl,
        "total_pnl_usd": total_pnl,
        "unrealized_pnl_usd": unrealized_pnl,
        "closed_trades_count": len(closed_live),
        "wk_trades": wk_total_cnt,
        "mo_trades": mo_total_cnt,
        "tot_trades": all_live_cnt,
        "win_rate": win_rate,
        "max_drawdown_pct": round(max_dd_pct, 2),
        "sharpe_proxy": sharpe,
        "sample_ready": sample_ready,
        "min_trades_required": cfg.trading_min_trades_for_eval,
        "open_trade": open_pos,
    }
