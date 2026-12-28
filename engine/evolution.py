"""Harsh Weekly Darwinian Evolution Engine — Phase-0 Traffic & Real Sales Culling (Bottom 50% / Top 20%)."""

from __future__ import annotations

import hashlib
import json
import math
import random
import statistics
from typing import Any

from .config import load_config
from .db import db_session, get_state, init_db, set_state, utc_now_iso
from .execution import compute_agent_fitness, initialize_population, run_daily_cycle
from .genome import ARCHETYPE_LIST, ARCHETYPES, make_codename, mutate_genome
from .reporting import export_weekly_report


def _compute_lineage_metrics(conn: Any) -> None:
    rows = conn.execute(
        "SELECT id, parent_id, status, weeks_survived, reproduction_count FROM agents"
    ).fetchall()
    children_map: dict[str, list[str]] = {}
    status_map: dict[str, str] = {}
    for r in rows:
        status_map[r["id"]] = r["status"]
        if r["parent_id"]:
            children_map.setdefault(r["parent_id"], []).append(r["id"])

    memo_total: dict[str, int] = {}
    memo_active: dict[str, int] = {}

    def dfs(aid: str) -> tuple[int, int]:
        if aid in memo_total:
            return memo_total[aid], memo_active[aid]
        tot = 0
        act = 0
        for ch in children_map.get(aid, []):
            sub_t, sub_a = dfs(ch)
            tot += 1 + sub_t
            act += (1 if status_map.get(ch) == "ACTIVE" else 0) + sub_a
        memo_total[aid] = tot
        memo_active[aid] = act
        return tot, act

    for r in rows:
        aid = r["id"]
        tot_desc, act_desc = dfs(aid)
        rep_index = round(int(r["reproduction_count"]) * 1.5 + act_desc * 1.35 + tot_desc * 0.45 + int(r["weeks_survived"]) * 0.35, 2)
        conn.execute(
            "UPDATE agents SET total_descendants = ?, reproduction_index = ? WHERE id = ?",
            (tot_desc, rep_index, aid),
        )


def _auto_strategist_memo(
    week_number: int,
    selection_mode: str,
    total_real: float,
    total_paper: float,
    total_traffic: int,
    total_orders: int,
    killed: int,
    spawned: int,
    winning_arch: str,
    top_agent_id: str,
    top_reproducer_id: str | None,
) -> str:
    win_label = ARCHETYPES.get(winning_arch, {}).get("label_vi", winning_arch)
    return (
        f"[Tuần {week_number:02d} • Giai Đoạn 0 ({selection_mode})] "
        f"Traffic thật: {total_traffic:,} lượt | Đơn thật: {total_orders} đơn | Tiền thật: ${total_real:,.2f} USD "
        f"(70% tái đầu tư: ${total_real*0.7:,.2f} • 30% chủ nhân: ${total_real*0.3:,.2f}) | Paper/Rubric: ${total_paper:,.2f}. "
        f"Đã khai tử khắc nghiệt {killed} agent yếu nhất (Bottom 50%) và sản sinh {spawned} bản sao đột biến từ Top 20%. "
        f"Chiến lược dẫn đầu: {win_label} ({winning_arch}) • Quán quân tuần: {top_agent_id} • Huyết thống nhân bản mạnh nhất: {top_reproducer_id or top_agent_id}."
    )


def run_weekly_evolution(auto_run_daily_if_empty: bool = True, rebuild_site: bool = True) -> dict[str, Any]:
    """
    Execute Harsh Weekly Darwinian Selection & Cloning:
    - Ranks all 50 agents by Phase-0 Fitness (Real USD + Real Orders + Real Traffic, cold-start tiebreak).
    - Terminates bottom 50% (25 agents) EVERY week even if profitable (+ optional min traffic/USD floor).
    - Clones Top 20% Elites (10 agents) with small controlled mutations to spawn 25 replacements.
    - Tracks weekly strategy shifts, WoW deltas, reproduction indices, mutation deltas, and 70/30 treasury.
    - Rebuilds the live public site & mobile dashboard snapshot.
    """
    init_db()
    cfg = load_config()

    with db_session() as conn:
        active_cnt = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status = 'ACTIVE'").fetchone()["c"]
        week_number = int(get_state(conn, "current_week", "1"))
        daily_cnt = conn.execute("SELECT COUNT(*) AS c FROM daily_runs WHERE week_number = ?", (week_number,)).fetchone()["c"]

    if active_cnt == 0:
        initialize_population()
        daily_cnt = 0

    if auto_run_daily_if_empty and daily_cnt == 0:
        run_daily_cycle(prefer_live_market=True, materialize_top_assets=5, rebuild_site=False)

    now = utc_now_iso()
    digest = hashlib.sha256(f"APEX50-EVOLVE-W{week_number}-{now[:16]}".encode("utf-8")).digest()
    rng = random.Random(int.from_bytes(digest[:8], "big"))

    with db_session() as conn:
        week_number = int(get_state(conn, "current_week", "1"))
        raw_agents = [dict(r) for r in conn.execute("SELECT * FROM agents WHERE status = 'ACTIVE'").fetchall()]
        if not raw_agents:
            raise RuntimeError("Không có agent hoạt động để tiến hóa.")

        # Recompute fitness cleanly under current config before ranking
        for a in raw_agents:
            a["weekly_fitness_usd"] = compute_agent_fitness(
                cfg=cfg,
                weekly_real_usd=float(a["weekly_real_usd"]),
                weekly_orders=int(a["weekly_orders"]),
                weekly_traffic=int(a["weekly_traffic"]),
                weekly_clicks=int(a["weekly_outbound_clicks"]),
                weekly_paper_usd=float(a["weekly_paper_usd"]),
            )
            conn.execute("UPDATE agents SET weekly_fitness_usd = ? WHERE id = ?", (a["weekly_fitness_usd"], a["id"]))

        agents = sorted(
            raw_agents,
            key=lambda a: (
                float(a["weekly_fitness_usd"]),
                int(a["weekly_orders"]),
                float(a["weekly_real_usd"]),
                int(a["weekly_traffic"]),
                float(a["weekly_paper_usd"]),
                int(a["weeks_survived"]),
            ),
            reverse=True,
        )
        n = len(agents)

        # 1. Backfill mutation effectiveness for children born in previous week
        fitness_by_id = {a["id"]: float(a["weekly_fitness_usd"]) for a in agents}
        for pm in conn.execute("SELECT id, child_id, parent_weekly_usd FROM mutation_logs WHERE child_first_week_usd IS NULL").fetchall():
            cid = pm["child_id"]
            if cid in fitness_by_id:
                child_val = round(fitness_by_id[cid], 2)
                delta = round(child_val - float(pm["parent_weekly_usd"]), 2)
                conn.execute(
                    "UPDATE mutation_logs SET child_first_week_usd = ?, mutation_delta_usd = ? WHERE id = ?",
                    (child_val, delta, pm["id"]),
                )

        # 2. Weekly aggregate metrics
        fitness_vals = [float(a["weekly_fitness_usd"]) for a in agents]
        total_real = round(sum(float(a["weekly_real_usd"]) for a in agents), 2)
        total_paper = round(sum(float(a["weekly_paper_usd"]) for a in agents), 2)
        total_traffic = sum(int(a["weekly_traffic"]) for a in agents)
        total_orders = sum(int(a["weekly_orders"]) for a in agents)
        total_fitness = round(sum(fitness_vals), 2)
        avg_fitness = round(statistics.mean(fitness_vals), 2)
        median_fitness = round(statistics.median(fitness_vals), 2)

        # 3. Harsh Selection Rule (Bottom 50% eliminated)
        min_survivors = max(2, int(round(n * cfg.elite_clone_ratio)))
        terminated_agents: list[tuple[dict[str, Any], str]] = []
        surviving_agents: list[dict[str, Any]] = []

        if cfg.selection_mode in ("PHASE0_HARSH_TRAFFIC_SALES", "HARSH_50_TOP_20"):
            cull_target = int(round(n * cfg.cull_ratio))
            keep_count = max(min_survivors, n - cull_target)
            cutoff_usd = float(agents[keep_count - 1]["weekly_fitness_usd"])
            for idx, a in enumerate(agents):
                rank = idx + 1
                fit = float(a["weekly_fitness_usd"])
                tr = int(a["weekly_traffic"])
                od = int(a["weekly_orders"])
                if rank <= keep_count:
                    if cfg.min_weekly_target_usd > 0 and float(a["weekly_real_usd"]) < cfg.min_weekly_target_usd and rank > min_survivors:
                        terminated_agents.append((a, f"Dưới sàn doanh thu thật (${a['weekly_real_usd']:.2f} < ${cfg.min_weekly_target_usd:.2f})"))
                    elif cfg.min_weekly_traffic_target > 0 and tr < cfg.min_weekly_traffic_target and od == 0 and rank > min_survivors:
                        terminated_agents.append((a, f"Dưới sàn traffic Giai đoạn 0 ({tr} < {cfg.min_weekly_traffic_target} lượt)"))
                    else:
                        surviving_agents.append(a)
                else:
                    terminated_agents.append(
                        (a, f"Khai tử Bottom {int(cfg.cull_ratio*100)}% (Hạng #{rank}/{n} • Traffic {tr} • Đơn {od} • Điểm {fit:.2f})")
                    )
        elif cfg.selection_mode == "BELOW_MEAN":
            cutoff_usd = max(avg_fitness, cfg.min_weekly_target_usd)
            for idx, a in enumerate(agents):
                rank = idx + 1
                fit = float(a["weekly_fitness_usd"])
                if fit >= cutoff_usd or rank <= min_survivors:
                    surviving_agents.append(a)
                else:
                    terminated_agents.append((a, f"Dưới trung bình tuần ({fit:.2f} < {cutoff_usd:.2f})"))
        else:
            cutoff_usd = cfg.min_weekly_target_usd if cfg.min_weekly_target_usd > 0 else avg_fitness
            for idx, a in enumerate(agents):
                rank = idx + 1
                fit = float(a["weekly_fitness_usd"])
                if fit >= cutoff_usd or rank <= min_survivors:
                    surviving_agents.append(a)
                else:
                    terminated_agents.append((a, f"Không đạt chỉ tiêu tuần ({fit:.2f} < {cutoff_usd:.2f})"))

        # 4. Elite Cloning Pool (Top 20%)
        elite_count = max(1, min(len(surviving_agents), int(round(cfg.population_size * cfg.elite_clone_ratio))))
        elites = surviving_agents[:elite_count]
        elite_ids = {e["id"] for e in elites}
        slots_to_spawn = max(0, cfg.population_size - len(surviving_agents))
        clones_per_elite: dict[str, int] = {e["id"]: 0 for e in elites}

        if slots_to_spawn > 0 and elites:
            weights = [max(1.0, (elite_count - i) + 0.5) for i in range(elite_count)]
            weight_sum = sum(weights)
            raw_alloc = [slots_to_spawn * (w / weight_sum) for w in weights]
            int_alloc = [int(math.floor(x)) for x in raw_alloc]
            remainder = slots_to_spawn - sum(int_alloc)
            fracs = sorted(range(elite_count), key=lambda i: (raw_alloc[i] - int_alloc[i], weights[i]), reverse=True)
            for i in fracs[:remainder]:
                int_alloc[i] += 1
            for i, e in enumerate(elites):
                clones_per_elite[e["id"]] = int_alloc[i]

        # 5. Terminate culled agents & snapshot
        rank_map = {a["id"]: idx + 1 for idx, a in enumerate(agents)}
        killed_by_arch: dict[str, int] = {arch: 0 for arch in ARCHETYPE_LIST}
        before_by_arch: dict[str, list[dict[str, Any]]] = {arch: [] for arch in ARCHETYPE_LIST}
        for a in agents:
            before_by_arch.setdefault(a["archetype"], []).append(a)

        for a, reason in terminated_agents:
            killed_by_arch[a["archetype"]] = killed_by_arch.get(a["archetype"], 0) + 1
            conn.execute(
                "UPDATE agents SET status='TERMINATED', terminated_week=?, cause_of_death=?, last_rank=?, updated_at=? WHERE id=?",
                (week_number, reason, rank_map[a["id"]], now, a["id"]),
            )
            conn.execute(
                """
                INSERT INTO weekly_agent_snapshots (
                    week_number, agent_id, codename, archetype, generation, rank,
                    weekly_real_usd, weekly_paper_usd, weekly_traffic, weekly_orders,
                    weekly_fitness_usd, outcome, clones_produced, cause_of_death, genome_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'TERMINATED', 0, ?, ?)
                """,
                (
                    week_number, a["id"], a["codename"], a["archetype"], a["generation"],
                    rank_map[a["id"]], a["weekly_real_usd"], a["weekly_paper_usd"],
                    a["weekly_traffic"], a["weekly_orders"], a["weekly_fitness_usd"],
                    reason, a["genome_json"],
                ),
            )

        # 6. Update Survivors & Spawn Mutated Offspring
        next_seq = int(get_state(conn, "next_agent_seq", str(cfg.population_size + 1)))
        spawned_by_arch: dict[str, int] = {arch: 0 for arch in ARCHETYPE_LIST}
        spawned_count = 0

        for s in surviving_agents:
            num_clones = clones_per_elite.get(s["id"], 0)
            outcome = "ELITE_CLONED" if s["id"] in elite_ids and num_clones > 0 else "SURVIVED"
            conn.execute(
                """
                INSERT INTO weekly_agent_snapshots (
                    week_number, agent_id, codename, archetype, generation, rank,
                    weekly_real_usd, weekly_paper_usd, weekly_traffic, weekly_orders,
                    weekly_fitness_usd, outcome, clones_produced, cause_of_death, genome_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
                """,
                (
                    week_number, s["id"], s["codename"], s["archetype"], s["generation"],
                    rank_map[s["id"]], s["weekly_real_usd"], s["weekly_paper_usd"],
                    s["weekly_traffic"], s["weekly_orders"], s["weekly_fitness_usd"],
                    outcome, num_clones, s["genome_json"],
                ),
            )

            conn.execute(
                """
                UPDATE agents
                SET weeks_survived = weeks_survived + 1,
                    reproduction_count = reproduction_count + ?,
                    weekly_real_usd = 0.0, weekly_paper_usd = 0.0,
                    weekly_traffic = 0, weekly_orders = 0, weekly_outbound_clicks = 0,
                    weekly_fitness_usd = 0.0, last_rank = ?, updated_at = ?
                WHERE id = ?
                """,
                (num_clones, rank_map[s["id"]], now, s["id"]),
            )

            parent_genome = json.loads(s["genome_json"])
            for _ in range(num_clones):
                child_id = f"AGT-{next_seq:03d}"
                child_gen = int(s["generation"]) + 1
                child_genome, child_arch, diffs = mutate_genome(
                    parent_genome=parent_genome,
                    base_sigma=cfg.mutation_sigma,
                    archetype_mutation_prob=cfg.archetype_mutation_prob,
                    rng=rng,
                )
                child_codename = make_codename(child_arch, next_seq, child_gen)
                next_seq += 1

                conn.execute(
                    """
                    INSERT INTO agents (
                        id, codename, archetype, generation, parent_id, root_ancestor_id,
                        status, created_week, weeks_survived, reproduction_count, total_descendants,
                        reproduction_index, weekly_real_usd, weekly_paper_usd,
                        weekly_traffic, weekly_orders, weekly_outbound_clicks, weekly_fitness_usd,
                        total_real_usd, total_paper_usd, total_traffic, total_orders,
                        published_pages_count, genome_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 'ACTIVE', ?, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, ?, ?, ?)
                    """,
                    (
                        child_id, child_codename, child_arch, child_gen, s["id"], s["root_ancestor_id"],
                        week_number + 1, json.dumps(child_genome, ensure_ascii=False), now, now,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO mutation_logs (
                        week_number, parent_id, child_id, parent_archetype, child_archetype,
                        parent_weekly_usd, child_first_week_usd, mutation_delta_usd, mutations_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?)
                    """,
                    (
                        week_number, s["id"], child_id, s["archetype"], child_arch,
                        float(s["weekly_fitness_usd"]), json.dumps(diffs, ensure_ascii=False), now,
                    ),
                )
                spawned_by_arch[child_arch] = spawned_by_arch.get(child_arch, 0) + 1
                spawned_count += 1

        set_state(conn, "next_agent_seq", next_seq)
        _compute_lineage_metrics(conn)

        active_after_rows = conn.execute("SELECT archetype, COUNT(*) AS c FROM agents WHERE status='ACTIVE' GROUP BY archetype").fetchall()
        after_count_map = {r["archetype"]: int(r["c"]) for r in active_after_rows}
        active_after_total = sum(after_count_map.values())

        prev_avg_map = {
            r["archetype"]: float(r["avg_fitness_usd"])
            for r in conn.execute("SELECT archetype, avg_fitness_usd FROM weekly_strategy_stats WHERE week_number = ?", (week_number - 1,)).fetchall()
        }

        strategy_stats_out: list[dict[str, Any]] = []
        for arch in ARCHETYPE_LIST:
            cohort = before_by_arch.get(arch, [])
            cnt_before = len(cohort)
            cnt_after = after_count_map.get(arch, 0)
            share_after = round((cnt_after / max(1, active_after_total)) * 100.0, 2)
            a_real = round(sum(float(x["weekly_real_usd"]) for x in cohort), 2)
            a_paper = round(sum(float(x["weekly_paper_usd"]) for x in cohort), 2)
            a_tr = sum(int(x["weekly_traffic"]) for x in cohort)
            a_od = sum(int(x["weekly_orders"]) for x in cohort)
            a_avg_fit = round(sum(float(x["weekly_fitness_usd"]) for x in cohort) / cnt_before, 2) if cnt_before else 0.0
            killed_a = killed_by_arch.get(arch, 0)
            spawned_a = spawned_by_arch.get(arch, 0)
            surv_rate = round(((cnt_before - killed_a) / cnt_before) * 100.0, 2) if cnt_before else 0.0
            prev_avg = prev_avg_map.get(arch)
            wow = round(((a_avg_fit - prev_avg) / abs(prev_avg)) * 100.0, 2) if (prev_avg is not None and abs(prev_avg) > 0.01) else 0.0
            eff_score = round(a_avg_fit * 0.65 + surv_rate * 0.35 + (spawned_a - killed_a) * 1.5, 2)

            conn.execute(
                """
                INSERT INTO weekly_strategy_stats (
                    week_number, archetype, agent_count_before, agent_count_after,
                    market_share_after_pct, total_real_usd, total_paper_usd,
                    total_traffic, total_orders, avg_fitness_usd, survival_rate_pct,
                    killed_count, spawned_count, wow_delta_pct, effectiveness_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    week_number, arch, cnt_before, cnt_after, share_after,
                    a_real, a_paper, a_tr, a_od, a_avg_fit, surv_rate,
                    killed_a, spawned_a, wow, eff_score,
                ),
            )
            strategy_stats_out.append({"archetype": arch, "effectiveness_score": eff_score})

        winning_strat = max(strategy_stats_out, key=lambda x: x["effectiveness_score"])["archetype"]
        top_agent_id = agents[0]["id"]
        top_rep_row = conn.execute(
            "SELECT id FROM agents ORDER BY reproduction_index DESC, total_descendants DESC, total_real_usd DESC, total_traffic DESC LIMIT 1"
        ).fetchone()
        top_reproducer_id = top_rep_row["id"] if top_rep_row else top_agent_id

        reinvest_real = round(total_real * cfg.reinvest_ratio, 2)
        owner_real = round(total_real - reinvest_real, 2)
        positive_paper = max(0.0, total_paper)
        reinvest_paper = round(positive_paper * cfg.reinvest_ratio, 2)
        owner_paper = round(positive_paper - reinvest_paper, 2)

        conn.execute(
            """
            INSERT INTO treasury_ledger (
                week_number, ledger_type, source_type, agent_id, channel,
                gross_usd, reinvest_usd, owner_usd, note, created_at
            ) VALUES (?, 'PAPER', 'WEEKLY_SETTLEMENT', NULL, 'ALL_CHANNELS', ?, ?, ?, ?, ?)
            """,
            (
                week_number, round(total_paper, 2), reinvest_paper, owner_paper,
                f"Quyết toán Tuần {week_number:02d} (Traffic {total_traffic:,} • Đơn {total_orders} • 70/30)", now,
            ),
        )

        memo = _auto_strategist_memo(
            week_number, cfg.selection_mode, total_real, total_paper,
            total_traffic, total_orders, len(terminated_agents), spawned_count,
            winning_strat, top_agent_id, top_reproducer_id,
        )

        conn.execute(
            """
            INSERT INTO weekly_cycles (
                week_number, selection_mode, cull_ratio, elite_clone_ratio, min_weekly_target_usd,
                total_real_usd, total_paper_usd, total_traffic, total_orders, total_fitness_usd,
                avg_agent_usd, median_agent_usd, cutoff_usd, killed_count, survived_count,
                spawned_count, active_after_count, reinvest_70_real_usd, owner_30_real_usd,
                reinvest_70_paper_usd, owner_30_paper_usd, winning_archetype, top_agent_id,
                top_reproducer_id, ai_strategist_memo, report_path, executed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?)
            """,
            (
                week_number, cfg.selection_mode, cfg.cull_ratio, cfg.elite_clone_ratio, cfg.min_weekly_target_usd,
                total_real, total_paper, total_traffic, total_orders, total_fitness,
                avg_fitness, median_fitness, round(cutoff_usd, 2), len(terminated_agents),
                len(surviving_agents), spawned_count, active_after_total,
                reinvest_real, owner_real, reinvest_paper, owner_paper,
                winning_strat, top_agent_id, top_reproducer_id, memo, now,
            ),
        )

        set_state(conn, "current_week", week_number + 1)
        set_state(conn, "last_evolution_at", now)

    report_path = export_weekly_report(week_number)
    if rebuild_site:
        from .site_builder import build_public_site

        build_public_site()

    return {
        "week_number": week_number,
        "selection_mode": cfg.selection_mode,
        "total_real_usd": total_real,
        "total_paper_usd": total_paper,
        "total_traffic": total_traffic,
        "total_orders": total_orders,
        "avg_agent_usd": avg_fitness,
        "cutoff_usd": round(cutoff_usd, 2),
        "killed_count": len(terminated_agents),
        "survived_count": len(surviving_agents),
        "spawned_count": spawned_count,
        "active_after_count": active_after_total,
        "reinvest_70_real_usd": reinvest_real,
        "owner_30_real_usd": owner_real,
        "winning_archetype": winning_strat,
        "top_agent_id": top_agent_id,
        "top_reproducer_id": top_reproducer_id,
        "report_path": str(report_path),
    }
