"""
Read-only on-chain USDT payment watcher for APEX-50 v3 across 3 blockchains:
  - Solana (SPL USDT Mint: Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB)
  - Aptos (Native Fungible Asset USDt & LayerZero zUSDT)
  - Ethereum ERC-20 (Tether USDT: 0xdAC17F958D2ee523a2206206994597C13D831ec7)

Uses 100% public read-only RPC/REST endpoints (zero private keys, zero custody).
Maps incoming USDT payments to the exact selling agent using deterministic cent-tagging
(e.g., $19.30 USDT -> cent tag 30 -> AGT-030) and credits 70% Reinvest / 30% Owner!
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

from .config import load_secrets
from .db import db_session
from .execution import ingest_real_revenue

SOLANA_USDT_MINT = "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB"
ERC20_USDT_CONTRACT = "0xdAC17F958D2ee523a2206206994597C13D831ec7"
APTOS_USDT_MARKERS = (
    "0x357b0b74bc833e95a115ad22604854d6b0fca151cecd94111770e5d6ffc9dc2b",  # Native Tether USDt FA on Aptos
    "0xf22bede237a07e121b56d91a491eb7bcdfd1f5907926a9e58338f964a01b17fa::asset::USDT",  # LayerZero zUSDT
)


def agent_usdt_tagged_amount(base_price_usd: float, agent_id: str) -> float:
    """
    Create a deterministic exact-cent USDT price tag so on-chain transfers without memo
    (ERC-20, Solana, Aptos) automatically attribute to the exact selling agent!
    Example: base $19 + AGT-030 -> 19.30 USDT.
    """
    m = re.search(r"(\d+)$", agent_id or "")
    num = int(m.group(1)) if m else 1
    cents = (num % 99) + 1  # 01..99 (never .00 so every agent is identifiable)
    whole = max(1, int(round(base_price_usd)))
    return round(whole + cents / 100.0, 2)


def resolve_agent_from_usdt_amount(amount_usdt: float) -> str | None:
    """Match an incoming USDT transfer's cent suffix back to an active (or historical) agent."""
    cents = int(round((amount_usdt - int(amount_usdt)) * 100))
    if cents <= 0 or cents > 99:
        return None
    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, status FROM agents ORDER BY CASE WHEN status='ACTIVE' THEN 0 ELSE 1 END, id DESC"
        ).fetchall()
    for r in rows:
        m = re.search(r"(\d+)$", r["id"])
        if m and ((int(m.group(1)) % 99) + 1) == cents:
            return r["id"]
    return None


def _http_json(url: str, payload: dict[str, Any] | None = None, timeout: float = 12.0) -> Any:
    headers = {"User-Agent": "APEX50-USDT-Watcher/3.0"}
    data = None
    method = "GET"
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
        method = "POST"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


ERC20_TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def sync_usdt_erc20(wallet: str) -> dict[str, Any]:
    """Scan incoming ERC-20 USDT transfers via public Ethereum JSON-RPC eth_getLogs (no API key needed)."""
    wallet = wallet.strip()
    if not wallet:
        return {"network": "ERC20", "status": "SKIPPED_MISSING_WALLET"}
    clean_hex = wallet.lower().removeprefix("0x").zfill(64)
    to_topic = f"0x{clean_hex}"

    rpcs = [
        "https://ethereum-rpc.publicnode.com",
        "https://rpc.ankr.com/eth",
    ]
    last_err = ""
    for rpc in rpcs:
        try:
            blk_resp = _http_json(rpc, {"jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []})
            latest = int(blk_resp["result"], 16)
            # Scan last ~5,000 blocks (~16.5 hours, covers every 6h autopilot cycle with wide overlap!)
            from_blk = hex(max(0, latest - 5000))
            logs_resp = _http_json(
                rpc,
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "eth_getLogs",
                    "params": [{
                        "fromBlock": from_blk,
                        "toBlock": "latest",
                        "address": ERC20_USDT_CONTRACT,
                        "topics": [ERC20_TRANSFER_TOPIC, None, to_topic],
                    }],
                },
            )
            if "error" in logs_resp:
                last_err = str(logs_resp["error"])
                continue
            logs = logs_resp.get("result") or []
            imported = 0
            usd_added = 0.0
            for lg in logs:
                tx_hash = lg.get("transactionHash") or ""
                log_idx = lg.get("logIndex") or "0"
                raw_val = int(lg.get("data") or "0x0", 16)
                amount = round(raw_val / 1_000_000.0, 2)
                if not tx_hash or amount < 0.50:
                    continue
                aid = resolve_agent_from_usdt_amount(amount)
                res = ingest_real_revenue(
                    amount_usd=amount,
                    agent_id=aid,
                    channel="USDT_ERC20",
                    note=f"USDT ERC-20 tx {tx_hash[:14]}... ({amount:.2f} USDT)",
                    orders_count=1,
                    external_id=f"usdt:erc20:{tx_hash}:{log_idx}",
                )
                if not res.get("duplicate"):
                    imported += 1
                    usd_added += amount
            return {"network": "ERC20", "status": "OK", "orders_imported": imported, "usdt_added": round(usd_added, 2), "blocks_scanned": 5000}
        except Exception as exc:
            last_err = str(exc)[:220]
    return {"network": "ERC20", "status": "ERROR", "error": last_err}


def sync_usdt_solana(wallet: str) -> dict[str, Any]:
    """Scan incoming SPL USDT transfers via public Solana Mainnet JSON-RPC."""
    wallet = wallet.strip()
    if not wallet:
        return {"network": "SOLANA", "status": "SKIPPED_MISSING_WALLET"}
    rpc = "https://api.mainnet-beta.solana.com"
    try:
        # 1. Find the wallet's SPL USDT token account(s)
        acct_resp = _http_json(
            rpc,
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getTokenAccountsByOwner",
                "params": [wallet, {"mint": SOLANA_USDT_MINT}, {"encoding": "jsonParsed"}],
            },
        )
        token_accts = ((acct_resp.get("result") or {}).get("value") or [])
        if not token_accts:
            return {"network": "SOLANA", "status": "OK", "orders_imported": 0, "usdt_added": 0.0, "note": "No SPL USDT account activity yet"}

        imported = 0
        usd_added = 0.0
        for ta in token_accts[:2]:
            ta_pub = ta.get("pubkey")
            if not ta_pub:
                continue
            sig_resp = _http_json(
                rpc,
                {"jsonrpc": "2.0", "id": 2, "method": "getSignaturesForAddress", "params": [ta_pub, {"limit": 15}]},
            )
            for s in (sig_resp.get("result") or []):
                if s.get("err") is not None:
                    continue
                sig = s.get("signature")
                if not sig:
                    continue
                tx_resp = _http_json(
                    rpc,
                    {
                        "jsonrpc": "2.0",
                        "id": 3,
                        "method": "getTransaction",
                        "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}],
                    },
                )
                meta = ((tx_resp.get("result") or {}).get("meta") or {})
                pre_map = {
                    (b.get("owner"), b.get("mint")): float((b.get("uiTokenAmount") or {}).get("uiAmount") or 0.0)
                    for b in (meta.get("preTokenBalances") or [])
                }
                for b in (meta.get("postTokenBalances") or []):
                    if b.get("owner") == wallet and b.get("mint") == SOLANA_USDT_MINT:
                        post_amt = float((b.get("uiTokenAmount") or {}).get("uiAmount") or 0.0)
                        pre_amt = pre_map.get((wallet, SOLANA_USDT_MINT), 0.0)
                        delta = round(post_amt - pre_amt, 2)
                        if delta >= 0.50:
                            aid = resolve_agent_from_usdt_amount(delta)
                            res = ingest_real_revenue(
                                amount_usd=delta,
                                agent_id=aid,
                                channel="USDT_SOLANA",
                                note=f"USDT Solana tx {sig[:14]}... ({delta:.2f} USDT)",
                                orders_count=1,
                                external_id=f"usdt:sol:{sig}",
                            )
                            if not res.get("duplicate"):
                                imported += 1
                                usd_added += delta
        return {"network": "SOLANA", "status": "OK", "orders_imported": imported, "usdt_added": round(usd_added, 2)}
    except Exception as exc:
        return {"network": "SOLANA", "status": "ERROR", "error": str(exc)[:220]}


def sync_usdt_aptos(wallet: str) -> dict[str, Any]:
    """Scan incoming Aptos USDt (Native FA & zUSDT) deposits via official Aptos Mainnet REST API."""
    wallet = wallet.strip()
    if not wallet:
        return {"network": "APTOS", "status": "SKIPPED_MISSING_WALLET"}
    url = f"https://api.mainnet.aptoslabs.com/v1/accounts/{wallet}/transactions?limit=25"
    try:
        txs = _http_json(url)
        if not isinstance(txs, list):
            return {"network": "APTOS", "status": "OK", "orders_imported": 0, "usdt_added": 0.0}
        imported = 0
        usd_added = 0.0
        for tx in txs:
            if not tx.get("success"):
                continue
            tx_hash = tx.get("hash") or ""
            events = tx.get("events") or []
            tx_str = json.dumps(tx).lower()
            is_usdt_tx = any(m.lower() in tx_str for m in APTOS_USDT_MARKERS)
            if not is_usdt_tx:
                continue
            for idx, ev in enumerate(events):
                ev_type = str(ev.get("type") or "")
                if "Deposit" not in ev_type:
                    continue
                ev_data = ev.get("data") or {}
                raw_amt = float(ev_data.get("amount") or 0)
                amount = round(raw_amt / 1_000_000.0, 2)
                if amount < 0.50:
                    continue
                aid = resolve_agent_from_usdt_amount(amount)
                res = ingest_real_revenue(
                    amount_usd=amount,
                    agent_id=aid,
                    channel="USDT_APTOS",
                    note=f"USDT Aptos tx {tx_hash[:14]}... ({amount:.2f} USDT)",
                    orders_count=1,
                    external_id=f"usdt:aptos:{tx_hash}:{idx}",
                )
                if not res.get("duplicate"):
                    imported += 1
                    usd_added += amount
        return {"network": "APTOS", "status": "OK", "orders_imported": imported, "usdt_added": round(usd_added, 2)}
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            # Brand-new Aptos account with 0 on-chain transactions yet
            return {"network": "APTOS", "status": "OK", "orders_imported": 0, "usdt_added": 0.0, "note": "Account not active on-chain yet"}
        return {"network": "APTOS", "status": "ERROR", "error": f"HTTP {exc.code}"}
    except Exception as exc:
        return {"network": "APTOS", "status": "ERROR", "error": str(exc)[:220]}


def sync_all_usdt_wallets() -> dict[str, Any]:
    """Scan all 3 configured USDT networks (Aptos, ERC-20, Solana) for verified incoming real payments."""
    s = load_secrets()
    res_aptos = sync_usdt_aptos(s.get("USDT_APTOS_ADDRESS", ""))
    res_erc20 = sync_usdt_erc20(s.get("USDT_ERC20_ADDRESS", ""))
    res_sol = sync_usdt_solana(s.get("USDT_SOLANA_ADDRESS", ""))
    total_orders = sum(int(r.get("orders_imported", 0)) for r in (res_aptos, res_erc20, res_sol))
    total_usdt = round(sum(float(r.get("usdt_added", 0.0)) for r in (res_aptos, res_erc20, res_sol)), 2)
    return {
        "provider": "usdt_multichain",
        "status": "OK",
        "orders_imported": total_orders,
        "usdt_added": total_usdt,
        "networks": {
            "aptos": res_aptos,
            "erc20": res_erc20,
            "solana": res_sol,
        },
    }
