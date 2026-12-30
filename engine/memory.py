"""APEX-50 v7 Two-Tier Memory System:
  - Tier 1: Private Memory (`agent_memory`) — strictly isolated per agent. Agents NEVER read each other's Private Memory.
  - Tier 2: Collective Memory (`collective_memory`) — structured JSON reports shared across 3 controlled levels:
      * Level 1 (Public Intelligence): market trends, tested models, common failures, open opportunities.
      * Level 2 (Competitive Intelligence): peer outcomes only (NO peer private reasoning!).
      * Level 3 (Evolution Intelligence): Controller-only full cross-agent analytics.
"""

from __future__ import annotations

import json
from typing import Any

from .db import rows_to_dicts, utc_now_iso

VALID_PRIVATE_KINDS = {
    "decision",
    "strategy",
    "failure",
    "success",
    "hypothesis",
    "research_style",
    "dna_mutation",
}


def record_private_memory(
    conn: Any,
    agent_id: str,
    kind: str,
    content: dict[str, Any],
    verified: bool = False,
) -> int:
    k = kind if kind in VALID_PRIVATE_KINDS else "decision"
    cur = conn.execute(
        "INSERT INTO agent_memory (agent_id, kind, content_json, verified, created_at) VALUES (?, ?, ?, ?, ?)",
        (agent_id, k, json.dumps(content, ensure_ascii=False), 1 if verified else 0, utc_now_iso()),
    )
    return int(cur.lastrowid)


def get_private_memory_summary(conn: Any, agent_id: str, max_words: int = 550) -> dict[str, Any]:
    """
    Return ONLY this agent's own Private Memory, compactly summarized <= 600 words for AI briefs
    to save Google AI Pro quota while preserving decisions, failures, successes & hypotheses.
    """
    rows = rows_to_dicts(
        conn.execute(
            "SELECT id, kind, content_json, verified, created_at FROM agent_memory WHERE agent_id = ? ORDER BY id DESC LIMIT 20",
            (agent_id,),
        ).fetchall()
    )
    grouped: dict[str, list[dict[str, Any]]] = {
        "strategy": [],
        "success": [],
        "failure": [],
        "hypothesis": [],
        "decision": [],
        "research_style": [],
        "dna_mutation": [],
    }
    words_used = 0
    for r in rows:
        k = r["kind"]
        c = r.get("content") or {}
        snippet = json.dumps(c, ensure_ascii=False)
        w = len(snippet.split())
        if words_used + w > max_words and len(grouped.get(k, [])) >= 1:
            continue
        grouped.setdefault(k, []).append({
            "date": str(r["created_at"])[:10],
            "verified": bool(r["verified"]),
            **c,
        })
        words_used += w

    return {
        "agent_id": agent_id,
        "isolation": "PRIVATE_MEMORY_SELF_ONLY",
        "word_budget_used": words_used,
        "entries": {k: v for k, v in grouped.items() if v},
    }


def get_owner_private_memory(conn: Any, agent_id: str, limit: int = 25) -> list[dict[str, Any]]:
    """Owner-only full inspection of an agent's Private Memory (for Dashboard / Controller)."""
    return rows_to_dicts(
        conn.execute(
            "SELECT id, agent_id, kind, content_json, verified, created_at FROM agent_memory WHERE agent_id = ? ORDER BY id DESC LIMIT ?",
            (agent_id, limit),
        ).fetchall()
    )


def publish_collective_report(
    conn: Any,
    report_type: str,
    market: str,
    channel: str,
    model: str,
    lesson: str,
    result: str = "NEUTRAL",
    evidence: dict[str, Any] | None = None,
    verified: bool = False,
    confidence: str = "PROVISIONAL",
    source_agent: str | None = None,
    level: int = 1,
) -> int:
    """Write a structured Collective Memory report (deduplicating identical type+market+lesson)."""
    existing = conn.execute(
        "SELECT id FROM collective_memory WHERE type = ? AND market = ? AND lesson = ?",
        (report_type, market, lesson),
    ).fetchone()
    if existing:
        conn.execute(
            "UPDATE collective_memory SET evidence_json = ?, verified = ?, confidence = ?, result = ? WHERE id = ?",
            (json.dumps(evidence or {}, ensure_ascii=False), 1 if verified else 0, confidence, result, existing["id"]),
        )
        return int(existing["id"])
    cur = conn.execute(
        """
        INSERT INTO collective_memory (
            type, market, channel, model, evidence_json, verified,
            confidence, result, lesson, source_agent, level, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            report_type,
            market,
            channel,
            model,
            json.dumps(evidence or {}, ensure_ascii=False),
            1 if verified else 0,
            confidence,
            result,
            lesson[:850],
            source_agent,
            1 if level <= 1 else 2,
            utc_now_iso(),
        ),
    )
    return int(cur.lastrowid)


def get_agent_accessible_intelligence(
    conn: Any,
    agent_id: str,
    dna: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """
    Controlled 2-level intelligence feed for an agent brief (NEVER leaks Level 3 or peer Private Memory!):
      - Level 1 (Public Intelligence): market trends, tested models, failure pitfalls to avoid, open gaps.
      - Level 2 (Competitive Intelligence): peer verified outcomes only.
    """
    market = str((dna.get("Business") or {}).get("market_preference", ""))
    l1_rows = rows_to_dicts(
        conn.execute(
            """
            SELECT id, type, market, channel, model, result, verified, confidence, lesson, created_at
            FROM collective_memory
            WHERE level = 1
            ORDER BY CASE WHEN market = ? THEN 0 ELSE 1 END, verified DESC, id DESC
            LIMIT 18
            """,
            (market,),
        ).fetchall()
    )
    l2_rows = rows_to_dicts(
        conn.execute(
            """
            SELECT id, type, market, channel, model, result, verified, confidence, lesson, source_agent, created_at
            FROM collective_memory
            WHERE level = 2 AND COALESCE(source_agent, '') != ?
            ORDER BY verified DESC, id DESC
            LIMIT 8
            """,
            (agent_id,),
        ).fetchall()
    )
    avoid_warnings = [r["lesson"] for r in (l1_rows + l2_rows) if r["result"] == "FAILED"][:5]
    winning_playbooks = [r["lesson"] for r in (l1_rows + l2_rows) if r["result"] == "WINNING"][:6]

    # Attach installed kostja94/marketing-skills index (focused 2-3 skill selection per task)
    from pathlib import Path
    skills_idx_path = Path(__file__).resolve().parent.parent / "config" / "marketing_skills" / "INDEX.json"
    skills_catalog: dict[str, Any] = {}
    if skills_idx_path.is_file():
        try:
            raw_idx = json.loads(skills_idx_path.read_text(encoding="utf-8"))
            skills_catalog = {
                "source_repo": raw_idx.get("source_repo"),
                "playbook_doc": "config/COLLECTIVE_MARKETING_FUNNEL_PLAYBOOK.md",
                "rule": "Chỉ chọn 2-3 skill khớp đúng tầng phễu (High/Middle/Low) mỗi lượt để tối ưu quota AI Pro.",
                "available_skills": [s["slug"] for s in raw_idx.get("skills", [])],
            }
        except Exception:
            skills_catalog = {}

    return {
        "access_policy": "LEVEL_1_PUBLIC_AND_LEVEL_2_COMPETITIVE_ONLY",
        "avoid_failed_paths": avoid_warnings,
        "inherit_winning_methods": winning_playbooks,
        "marketing_skills_library": skills_catalog,
        "level_1_public_intelligence": l1_rows,
        "level_2_competitive_intelligence": l2_rows,
    }


def get_controller_evolution_intelligence(conn: Any) -> dict[str, Any]:
    """Level 3 — Evolution Intelligence (STRICTLY Controller-only full cross-agent analytics)."""
    all_collective = rows_to_dicts(
        conn.execute("SELECT * FROM collective_memory ORDER BY verified DESC, id DESC LIMIT 40").fetchall()
    )
    fail_rows = rows_to_dicts(
        conn.execute(
            "SELECT agent_id, content_json, verified, created_at FROM agent_memory WHERE kind = 'failure' ORDER BY id DESC LIMIT 30"
        ).fetchall()
    )
    win_rows = rows_to_dicts(
        conn.execute(
            "SELECT agent_id, content_json, verified, created_at FROM agent_memory WHERE kind = 'success' ORDER BY id DESC LIMIT 30"
        ).fetchall()
    )
    return {
        "access_level": "LEVEL_3_CONTROLLER_ONLY",
        "collective_records": len(all_collective),
        "collective_memory": all_collective,
        "cross_agent_failures": fail_rows,
        "cross_agent_successes": win_rows,
    }


def seed_baseline_collective_memory(conn: Any) -> int:
    """Seed factual, Judge-grounded operational lessons discovered during Phase 0 launch."""
    baselines = [
        (
            "CHANNEL_RULE",
            "developer_ai_tools",
            "seo_github_devto",
            "freemium_tool_upsell",
            "Dev.to + GitHub Repo độc lập (URL không dính /apex50) đăng bài thành công cho nhóm Dev/AI (FastMCP, Token Cache); TUYỆT ĐỐI không đăng sản phẩm Etsy/HVAC/Agency lên Dev.to.",
            "WINNING",
            {"verified_posts": 2, "standalone_repos": 5},
            True,
            "VERIFIED",
            "SYSTEM_JUDGE",
            1,
        ),
        (
            "FAILURE_CAUSE",
            "ALL",
            "marketplace_gumroad",
            "one_time_toolkit",
            "MỆNH LỆNH #4 (ĐÃ KIỂM CHỨNG): Sản phẩm chung chung như máy tính HTML, SOP, checklist hay playbook chữ KHÔNG có sức mua thật trong năm 2026 vì người dùng hỏi ChatGPT miễn phí trong 10 giây. Chỉ sản phẩm Native Drop-In cài/kéo thẳng vào phần mềm nghề nghiệp (.jsx After Effects, .cube 3D LUT, .drfx DaVinci, 24-bit .wav SFX, 4K .mp4 Overlay, Blender Add-on, OBS/Figma/Chrome Plugin) kèm Demo MP4 Trước–Sau mới đáng tiền mua (học chuẩn đóng gói từ Cloooner & SoonQuys, nhưng 100% sáng tạo gốc).",
            "FAILED",
            {"owner_directive": 4, "benchmarks": ["ClooonerV3.3.zip (.jsxbin + Demo MP4 + Read Me)", "soonquys (LUTs, SFX WAV, Overlays, Premiere Extensions)"]},
            True,
            "VERIFIED",
            "OWNER_DIRECTIVE",
            1,
        ),
        (
            "OPEN_OPPORTUNITY",
            "ALL",
            "analytics_tracking",
            "ALL",
            "GoatCounter đã kích hoạt đo traffic độc lập (kindangtools.goatcounter.com); đòn bẩy chuyển đổi lớn nhất ở Phase 0 là tải 3 bộ Retail Pack hoàn chỉnh lên Gumroad và kéo đúng tệp từ GitHub/Dev.to/Pinterest/Reddit.",
            "OPPORTUNITY",
            {"goatcounter_configured": True, "gumroad_live_products": 0},
            True,
            "VERIFIED",
            "SYSTEM_JUDGE",
            1,
        ),
        (
            "FAILURE_CAUSE",
            "crypto_quant_lab",
            "quant_candle_benchmark",
            "paper_quant_alpha",
            "Mọi kết quả trading dùng nhiễu ngẫu nhiên (rng.gauss) đều bị Judge bác bỏ; chỉ lệnh mở/đóng trên nến OHLC thật của Binance/CoinGecko và đủ >=20 lệnh mới có ý nghĩa thống kê.",
            "FAILED",
            {"min_trades_required": 20},
            True,
            "VERIFIED",
            "TRADING_JUDGE",
            1,
        ),
        (
            "FUNNEL_HIGH_TOFU",
            "ALL",
            "multi_channel_acquisition",
            "full_funnel_marketing",
            "[HIGH FUNNEL / TOFU — NHẬN BIẾT & HÚT TRAFFIC LẠNH ($0)] Mục tiêu AARRR: Acquisition. Kênh ưu tiên theo ACV thấp ($9–$19): (1) Đa chợ Non-Exclusive có sẵn buyer traffic (Pond5, Envato VideoHive/AudioJungle, Motion Array, aescripts, FilterGrade, itch.io); (2) Video ngắn 9:16 hook 3 giây đầu trên YouTube Shorts / TikTok / Reels / Pinterest (skill: video, youtube, tiktok, pinterest); (3) Demand-Signal Outreach trên Reddit/X/Discord tìm người đang hỏi giải pháp & áp luật 80/20 (skill: cold-start, reddit, distribution-channels). Mọi link bắt buộc gắn utm_source/utm_medium/utm_campaign chữ thường đo về GoatCounter.",
            "WINNING",
            {
                "funnel_stage": "HIGH_FUNNEL_TOFU",
                "aarrr_stage": "Acquisition",
                "kostja_skills": ["cold-start", "distribution-channels", "video", "youtube", "tiktok", "pinterest", "reddit"],
                "built_in_traffic_marketplaces": ["Pond5", "Envato (VideoHive/AudioJungle)", "Motion Array", "aescripts", "FilterGrade", "itch.io", "AEJuice"],
                "source_repo": "https://github.com/kostja94/marketing-skills",
            },
            True,
            "VERIFIED",
            "OWNER_DIRECTIVE",
            1,
        ),
        (
            "FUNNEL_MIDDLE_MOFU",
            "ALL",
            "lead_magnet_nurture",
            "full_funnel_marketing",
            "[MIDDLE FUNNEL / MOFU — KÍCH HOẠT 'AHA MOMENT' & NUÔI DƯỠNG LEAD] Mục tiêu AARRR: Activation & Retention. Biến người xem lạnh thành người tin tưởng qua 3 bước: (1) Tách bản dùng thử miễn phí thật ($0+ Name a fair price — vd 3 tool AE Lite / 5 LUT mẫu / 25 WAV mẫu) để chia sẻ sạch luật cộng đồng Reddit/Discord mà không bị xóa bài; (2) Copy & trang bán chứng minh Trước–Sau rõ ràng, hướng dẫn cài 30 giây, bảng so sánh minh bạch (skill: copywriting, indie-hacker, product-launch, directory-submission); (3) Gom email sở hữu trên Gumroad/Payhip để gửi chuỗi email hướng dẫn dùng + nhắc nâng cấp gói Pro (skill: email-marketing).",
            "WINNING",
            {
                "funnel_stage": "MIDDLE_FUNNEL_MOFU",
                "aarrr_stage": "Activation & Retention",
                "kostja_skills": ["copywriting", "indie-hacker", "product-launch", "email-marketing", "directory-submission"],
                "lead_magnet_rule": "Free $0+ sample MUST deliver real usable value in <60s and embed clear upgrade CTA to Full Pro pack.",
                "source_repo": "https://github.com/kostja94/marketing-skills",
            },
            True,
            "VERIFIED",
            "OWNER_DIRECTIVE",
            1,
        ),
        (
            "FUNNEL_LOW_BOFU",
            "ALL",
            "conversion_checkout_upsell",
            "full_funnel_marketing",
            "[LOW FUNNEL / BOFU — CHUYỂN ĐỔI CHỐT ĐƠN, UPSELL & AFFILIATE] Mục tiêu AARRR: Revenue & Referral. Tối ưu chốt tiền thật: (1) Khung CRO 5 bước + chấm điểm ưu tiên PIE (Potential × Importance × Ease), A/B test 1 biến mỗi tuần, tách riêng Mobile vs Desktop và cắt mọi ma sát thanh toán (skill: conversion); (2) Chiến lược giá xâm nhập shop mới $9+/$12+ Name a fair price + neo giá với đối thủ $15–$29.99 + gói Combo Bundle (skill: pricing-strategy); (3) Mở Affiliate 25–40% cho creator YouTube/TikTok review & đo điểm nghẽn rơi rụng theo từng tầng phễu (skill: affiliate-marketing, growth-funnel, gtm).",
            "WINNING",
            {
                "funnel_stage": "LOW_FUNNEL_BOFU",
                "aarrr_stage": "Revenue & Referral",
                "kostja_skills": ["conversion", "pricing-strategy", "affiliate-marketing", "growth-funnel", "gtm"],
                "cro_framework": "PIE (Potential, Importance, Ease) + single-variable weekly test + cohort bottleneck audit",
                "source_repo": "https://github.com/kostja94/marketing-skills",
            },
            True,
            "VERIFIED",
            "OWNER_DIRECTIVE",
            1,
        ),
        (
            "MARKETING_SKILLS_KB",
            "ALL",
            "kostja94_marketing_skills",
            "agent_playbooks",
            "[BỘ SKILL MARKETING GỐC: github.com/kostja94/marketing-skills (MIT)] Đã tải 17 playbook chuẩn lưu tại config/marketing_skills/ (growth-funnel, cold-start, conversion, gtm, indie-hacker, product-launch, pricing-strategy, copywriting, video, reddit, youtube, tiktok, pinterest, email-marketing, directory-submission, distribution-channels, affiliate-marketing). 4 Kỷ luật bắt buộc: (1) Chỉ nạp 2–3 skill đúng tầng phễu mỗi lượt để tối ưu quota; (2) Đọc sự thật sản phẩm trước khi viết; (3) Cấm bịa review/ROI giả (tuân thủ FTC 16 CFR 465 & tách bạch Observed/Inferred/Proposed/Unverified); (4) Mọi link phải có UTM chuẩn.",
            "WINNING",
            {
                "source_repo": "https://github.com/kostja94/marketing-skills",
                "license": "MIT",
                "local_dir": "config/marketing_skills/",
                "playbook_file": "config/COLLECTIVE_MARKETING_FUNNEL_PLAYBOOK.md",
                "installed_core_count": 17,
                "upstream_total_skills": 177,
            },
            True,
            "VERIFIED",
            "OWNER_DIRECTIVE",
            1,
        ),
    ]
    count = 0
    for b in baselines:
        publish_collective_report(
            conn,
            report_type=b[0],
            market=b[1],
            channel=b[2],
            model=b[3],
            lesson=b[4],
            result=b[5],
            evidence=b[6],
            verified=b[7],
            confidence=b[8],
            source_agent=b[9],
            level=b[10],
        )
        count += 1
    return count
