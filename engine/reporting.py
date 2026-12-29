"""Weekly Markdown & CSV executive audit report exporter + AI Strategist Memo updater."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .config import REPORTS_DIR, ensure_directories
from .db import db_session
from .genome import ARCHETYPES


def export_weekly_report(week_number: int) -> Path:
    ensure_directories()
    with db_session() as conn:
        cycle = conn.execute("SELECT * FROM weekly_cycles WHERE week_number = ?", (week_number,)).fetchone()
        if not cycle:
            raise ValueError(f"Chưa có dữ liệu quyết toán Tuần {week_number}.")

        strat_rows = conn.execute(
            "SELECT * FROM weekly_strategy_stats WHERE week_number = ? ORDER BY effectiveness_score DESC",
            (week_number,),
        ).fetchall()
        top_agents = conn.execute(
            "SELECT * FROM weekly_agent_snapshots WHERE week_number = ? ORDER BY rank ASC LIMIT 10",
            (week_number,),
        ).fetchall()
        top_reproducers = conn.execute(
            """
            SELECT id, codename, archetype, generation, status, weeks_survived,
                   reproduction_count, total_descendants, reproduction_index,
                   total_real_usd, total_traffic, total_orders
            FROM agents
            ORDER BY reproduction_index DESC, total_descendants DESC
            LIMIT 10
            """
        ).fetchall()
        mutations = conn.execute(
            "SELECT * FROM mutation_logs WHERE week_number = ? ORDER BY id ASC LIMIT 25",
            (week_number,),
        ).fetchall()
        all_cycles = conn.execute("SELECT * FROM weekly_cycles ORDER BY week_number ASC").fetchall()

        report_path = REPORTS_DIR / f"week_{week_number:03d}_report.md"

        lines: list[str] = [
            f"# Báo Cáo Tiến Hóa & Tài Chính Tuần {week_number:02d} — APEX-50 (Giai Đoạn 0: 30 Ngày)",
            "",
            f"- **Thời điểm chốt sổ**: `{cycle['executed_at']}`",
            f"- **Chế độ chọn lọc**: `{cycle['selection_mode']}` (Khai tử {int(cycle['cull_ratio']*100)}% • Nhân bản Top {int(cycle['elite_clone_ratio']*100)}%)",
            f"- **Traffic thật tuần**: `{cycle['total_traffic']:,}` lượt | **Đơn đã bán thật**: `{cycle['total_orders']}` đơn",
            "",
            "## 1. Bảng Chỉ Số Tài Chính & Chia Quỹ 70/30",
            "",
            "| Chỉ tiêu | Doanh thu Thật (Verified Real) | Hiệu suất Paper / Rubric |",
            "| :--- | ---: | ---: |",
            f"| **Tổng kiếm được trong tuần** | **${cycle['total_real_usd']:,.2f}** | **${cycle['total_paper_usd']:,.2f}** |",
            f"| **Quỹ Tái Cấu Trúc Hệ Thống (70%)** | ${cycle['reinvest_70_real_usd']:,.2f} | ${cycle['reinvest_70_paper_usd']:,.2f} |",
            f"| **Trích Về Chủ Nhân (30%)** | ${cycle['owner_30_real_usd']:,.2f} | ${cycle['owner_30_paper_usd']:,.2f} |",
            "",
            f"- **Trung bình điểm/Agent**: `{cycle['avg_agent_usd']:,.2f}` | **Ngưỡng cắt sống sót**: `{cycle['cutoff_usd']:,.2f}`",
            f"- **Biến động quần thể**: Sống sót `{cycle['survived_count']}` • Khai tử `{cycle['killed_count']}` • Sản sinh mới `{cycle['spawned_count']}` • Hoạt động `{cycle['active_after_count']}`",
            "",
            "## 2. Nhận Định Chiến Lược (Antigravity Pro Strategist Memo)",
            "",
            f"> {cycle['ai_strategist_memo']}",
            "",
            "## 3. Hiệu Quả Chiến Lược Theo Tuần",
            "",
            "| Chiến lược | Trước | Sau | Thị phần | Traffic | Đơn | Tỷ lệ sống | Mất | Sinh | WoW % | Hiệu quả |",
            "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for s in strat_rows:
            label = ARCHETYPES.get(s["archetype"], {}).get("label_vi", s["archetype"])
            lines.append(
                f"| {label} (`{s['archetype']}`) | {s['agent_count_before']} | {s['agent_count_after']} | "
                f"{s['market_share_after_pct']:.1f}% | {s['total_traffic']:,} | {s['total_orders']} | "
                f"{s['survival_rate_pct']:.1f}% | {s['killed_count']} | {s['spawned_count']} | {s['wow_delta_pct']:+.1f}% | {s['effectiveness_score']:.1f} |"
            )

        lines.extend([
            "",
            "## 4. Top 10 Elite Tuần Này (Nhóm Được Nhân Bản)",
            "",
            "| Hạng | Agent | Gen | Chiến lược | Traffic | Đơn | Tiền Thật | Điểm Fitness | Số con đẻ |",
            "| ---: | :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |",
        ])
        for a in top_agents:
            lines.append(
                f"| #{a['rank']} | `{a['agent_id']}` ({a['codename']}) | G{a['generation']} | `{a['archetype']}` | "
                f"{a['weekly_traffic']:,} | {a['weekly_orders']} | ${a['weekly_real_usd']:,.2f} | {a['weekly_fitness_usd']:,.2f} | +{a['clones_produced']} |"
            )

        lines.extend([
            "",
            "## 5. Top Agent Có Chỉ Số Nhân Bản Cao Nhất",
            "",
            "| Agent | Chiến lược | Trạng thái | Tuần sống | Đẻ trực tiếp | Tổng hậu duệ | Chỉ số nhân bản |",
            "| :--- | :--- | :--- | ---: | ---: | ---: | ---: |",
        ])
        for r in top_reproducers:
            lines.append(
                f"| `{r['id']}` ({r['codename']}) | `{r['archetype']}` | {r['status']} | {r['weeks_survived']} | "
                f"{r['reproduction_count']} | {r['total_descendants']} | **{r['reproduction_index']:.2f}** |"
            )

        lines.extend(["", "## 6. Nhật Ký Đột Biến Kiến Trúc & Lai Ghép DNA (Parent → Child)", ""])
        for m in mutations[:15]:
            diffs = json.loads(m["mutations_json"])
            parts = []
            for d in diffs:
                if "old" in d and "new" in d:
                    parts.append(
                        f"`{d.get('group','')}.{d['gene']}`: {d['old']} → {d['new']}"
                        + (f" ({d['delta_pct']:+.1f}%)" if d.get("delta_pct") is not None else "")
                    )
                elif d.get("kind") == "CROSSOVER_TRAIT":
                    parts.append(f"Lai `{d.get('group')}` từ `{d.get('source_parent')}`")
                else:
                    parts.append(f"`{d.get('gene','DNA')}`: {d.get('note') or d.get('kind','')}")
            diff_str = "; ".join(parts)
            lines.append(f"- `{m['parent_id']}` → `{m['child_id']}` (`{m['child_archetype']}`): {diff_str}")

        report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        conn.execute("UPDATE weekly_cycles SET report_path = ? WHERE week_number = ?", (str(report_path), week_number))

        csv_path = REPORTS_DIR / "weekly_summary.csv"
        fieldnames = [
            "week_number", "executed_at", "selection_mode", "total_real_usd", "total_paper_usd",
            "total_traffic", "total_orders", "avg_agent_usd", "cutoff_usd", "killed_count",
            "survived_count", "spawned_count", "reinvest_70_real_usd", "owner_30_real_usd",
            "reinvest_70_paper_usd", "owner_30_paper_usd", "winning_archetype", "top_agent_id", "top_reproducer_id",
        ]
        with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for c in all_cycles:
                writer.writerow({k: c[k] for k in fieldnames})

    return report_path


def save_strategist_memo(week_number: int, memo_text: str) -> Path:
    with db_session() as conn:
        conn.execute(
            "UPDATE weekly_cycles SET ai_strategist_memo = ? WHERE week_number = ?",
            (memo_text.strip(), week_number),
        )
    return export_weekly_report(week_number)
