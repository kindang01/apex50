"""
APEX-50 v3 Natural Selection Evolution Engine:
  1. Two Strict Divisions:
     - BUSINESS SWARM (Real Money): culled & proportionally cloned strictly by Real USD + Orders + Traffic.
       Population dynamically scales with 70% Net Reinvestment Pool (+1 business agent per $5 earned after 30% owner cut, up to 500!).
     - VIRTUAL TRADING LAB (Paper Money ONLY): isolated 10-agent quant sandbox evolving on real-price virtual P&L.
       NEVER steals survival slots or cloning rewards from Real-Money Business agents!
  2. Proportional Cloning Reward: top survivors spawn offspring proportional to their verified effectiveness score,
     passing down their discovered AI niche (`ai_niche`) + controlled small gene mutations.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import statistics
from typing import Any

from .config import SystemConfig, load_config
from .db import db_session, get_state, init_db, set_state, utc_now_iso
from .execution import BUSINESS_ARCHETYPES, TRADING_ARCHETYPES, compute_agent_fitness, initialize_population, run_daily_cycle
from .genome import ARCHETYPE_LIST, ARCHETYPES, make_codename, mutate_genome
from .reporting import export_weekly_report


def _compute_lineage_metrics(conn: Any) -> None:
    rows = conn.execute("SELECT id, parent_id, status, weeks_survived, reproduction_count FROM agents").fetchall()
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
        tot, act = 0, 0
        for ch in children_map.get(aid, []):
            st, sa = dfs(ch)
            tot += 1 + st
            act += (1 if status_map.get(ch) == "ACTIVE" else 0) + sa
        memo_total[aid], memo_active[aid] = tot, act
        return tot, act

    for r in rows:
        aid = r["id"]
        tot_desc, act_desc = dfs(aid)
        rep_index = round(int(r["reproduction_count"]) * 1.5 + act_desc * 1.35 + tot_desc * 0.45 + int(r["weeks_survived"]) * 0.35, 2)
        conn.execute("UPDATE agents SET total_descendants=?, reproduction_index=? WHERE id=?", (tot_desc, rep_index, aid))


def _allocate_proportional_clones(elites: list[dict[str, Any]], slots_to_spawn: int) -> dict[str, int]:
    """Allocate replacement + expansion slots strictly proportional to each elite's effectiveness score."""
    if slots_to_spawn <= 0 or not elites:
        return {}
    # Shift fitness so lowest elite has positive weight, while strong earners dominate proportionally!
    fits = [float(e["weekly_fitness_usd"]) for e in elites]
    min_f = min(fits)
    shift = abs(min_f) + 1.0 if min_f <= 0 else 0.0
    weights = [max(0.5, f + shift) for f in fits]
    # If all elites tied (e.g. cold-start 0 revenue), blend rank preference gently
    if max(weights) - min(weights) < 0.05:
        n = len(elites)
        weights = [float(n - i) for i in range(n)]

    w_sum = sum(weights)
    raw_alloc = [slots_to_spawn * (w / w_sum) for w in weights]
    int_alloc = [int(math.floor(x)) for x in raw_alloc]
    rem = slots_to_spawn - sum(int_alloc)
    fracs = sorted(range(len(elites)), key=lambda i: (raw_alloc[i] - int_alloc[i], weights[i]), reverse=True)
    for i in fracs[:rem]:
        int_alloc[i] += 1
    return {elites[i]["id"]: int_alloc[i] for i in range(len(elites))}


def _evolve_division(
    division_name: str,
    agents: list[dict[str, Any]],
    target_after_pop: int,
    allowed_archetypes: list[str],
    cfg: SystemConfig,
) -> tuple[list[dict[str, Any]], list[tuple[dict[str, Any], str]], dict[str, int], float]:
    """Cull bottom cohort of a division and compute proportional cloning allocation for top elites."""
    n = len(agents)
    if n == 0:
        return [], [], {}, 0.0

    min_survivors = max(2, int(round(n * cfg.elite_clone_ratio)))
    cull_count = int(round(n * cfg.cull_ratio))
    keep_count = max(min_survivors, min(n, n - cull_count))
    cutoff = float(agents[keep_count - 1]["weekly_fitness_usd"])

    survivors: list[dict[str, Any]] = []
    terminated: list[tuple[dict[str, Any], str]] = []

    for idx, a in enumerate(agents):
        rank = idx + 1
        fit = float(a["weekly_fitness_usd"])
        zero_rev_guillotine = (
            division_name == "BUSINESS"
            and int(a.get("weeks_survived") or 0) >= 2
            and float(a.get("total_real_usd") or 0.0) <= 0.0
            and rank > max(4, int(round(n * 0.20)))
        )
        if rank <= keep_count and not zero_rev_guillotine:
            survivors.append(a)
        else:
            if division_name == "TRADING_SANDBOX":
                reason = f"[Virtual Lab] SHUTDOWN Bottom {int(cfg.cull_ratio*100)}% (#{rank}/{n} • Paper P&L {fit:+.2f}$ ảo)"
            elif zero_rev_guillotine:
                reason = (
                    f"[ZERO-REVENUE GUILLOTINE] SHUTDOWN vĩnh viễn: sống {a.get('weeks_survived')} tuần nhưng $0.00 tiền thật "
                    f"(#{rank}/{n} • Traffic {a['weekly_traffic']})"
                )
            else:
                reason = (
                    f"[Business Swarm] SHUTDOWN Bottom {int(cfg.cull_ratio*100)}% "
                    f"(#{rank}/{n} • Thực thu ${a['weekly_real_usd']:.2f} • Đơn {a['weekly_orders']} • Traffic {a['weekly_traffic']})"
                )
            terminated.append((a, reason))

    # Elite cloning pool: top 20%-40% of survivors (minimum 2, proportional to real effectiveness!)
    elite_n = max(2, min(len(survivors), max(int(round(n * cfg.elite_clone_ratio)), 2)))
    elites = survivors[:elite_n]
    slots_to_spawn = max(0, target_after_pop - len(survivors))
    clones_map = _allocate_proportional_clones(elites, slots_to_spawn)
    return survivors, terminated, clones_map, cutoff


def compute_dynamic_target_populations(conn: Any, cfg: SystemConfig) -> tuple[int, int, float]:
    """
    Calculate dynamic population capacity from verified 70% Net Reinvestment Pool:
      +1 new Real-Money Business Agent per `$cfg.usd_per_new_agent` ($5.00 default) after deducting 30% owner payout!
      Capped at `cfg.max_population_size` (500).
    """
    real_reinvest = float(
        conn.execute("SELECT COALESCE(SUM(reinvest_usd), 0.0) AS r FROM treasury_ledger WHERE ledger_type='REAL'").fetchone()["r"]
    )
    bonus_agents = int(math.floor(max(0.0, real_reinvest) / cfg.usd_per_new_agent))
    max_biz = max(cfg.base_business_population, cfg.max_population_size - cfg.trading_sandbox_population)
    target_biz = min(max_biz, cfg.base_business_population + bonus_agents)
    return target_biz, cfg.trading_sandbox_population, round(real_reinvest, 2)


def run_weekly_evolution(auto_run_daily_if_empty: bool = True, rebuild_site: bool = True) -> dict[str, Any]:
    """Run Weekly Evolution: routes automatically to APEX-50 v7 Evolution Controller & War Room by default."""
    init_db()
    cfg = load_config()
    if cfg.selection_mode == "V7_EVOLUTION_CONTROLLER":
        from .controller import run_v7_weekly_evolution

        return run_v7_weekly_evolution(rebuild_site=rebuild_site)

    with db_session() as conn:
        active_cnt = conn.execute("SELECT COUNT(*) AS c FROM agents WHERE status='ACTIVE'").fetchone()["c"]
        week_number = int(get_state(conn, "current_week", "1"))
        daily_cnt = conn.execute("SELECT COUNT(*) AS c FROM daily_runs WHERE week_number=?", (week_number,)).fetchone()["c"]

    if active_cnt == 0:
        initialize_population()
        daily_cnt = 0
    if auto_run_daily_if_empty and daily_cnt == 0:
        run_daily_cycle(prefer_live_market=True, materialize_top_assets=5, rebuild_site=False)

    now = utc_now_iso()
    digest = hashlib.sha256(f"APEX50-V3-EVOLVE-W{week_number}-{now[:16]}".encode("utf-8")).digest()
    rng = random.Random(int.from_bytes(digest[:8], "big"))

    with db_session() as conn:
        week_number = int(get_state(conn, "current_week", "1"))
        raw_agents = [dict(r) for r in conn.execute("SELECT * FROM agents WHERE status='ACTIVE'").fetchall()]
        if not raw_agents:
            raise RuntimeError("Không có agent hoạt động để tiến hóa.")

        for a in raw_agents:
            a["weekly_fitness_usd"] = compute_agent_fitness(
                cfg=cfg,
                weekly_real_usd=float(a["weekly_real_usd"]),
                weekly_orders=int(a["weekly_orders"]),
                weekly_traffic=int(a["weekly_traffic"]),
                weekly_clicks=int(a["weekly_outbound_clicks"]),
                weekly_paper_usd=float(a["weekly_paper_usd"]),
                archetype=a["archetype"],
            )
            conn.execute("UPDATE agents SET weekly_fitness_usd=? WHERE id=?", (a["weekly_fitness_usd"], a["id"]))

        # Backfill mutation effectiveness for previous week's offspring
        fit_by_id = {a["id"]: float(a["weekly_fitness_usd"]) for a in raw_agents}
        for pm in conn.execute("SELECT id, child_id, parent_weekly_usd FROM mutation_logs WHERE child_first_week_usd IS NULL").fetchall():
            if pm["child_id"] in fit_by_id:
                cval = round(fit_by_id[pm["child_id"]], 2)
                conn.execute(
                    "UPDATE mutation_logs SET child_first_week_usd=?, mutation_delta_usd=? WHERE id=?",
                    (cval, round(cval - float(pm["parent_weekly_usd"]), 2), pm["id"]),
                )

        # Split into 2 STRICTLY ISOLATED DIVISIONS
        biz_agents = sorted(
            [a for a in raw_agents if a["archetype"] not in TRADING_ARCHETYPES],
            key=lambda a: (float(a["weekly_fitness_usd"]), float(a["weekly_real_usd"]), int(a["weekly_orders"]), int(a["weekly_traffic"]), int(a["weeks_survived"])),
            reverse=True,
        )
        quant_agents = sorted(
            [a for a in raw_agents if a["archetype"] in TRADING_ARCHETYPES],
            key=lambda a: (float(a["weekly_paper_usd"]), int(a["weeks_survived"])),
            reverse=True,
        )

        # Compute Dynamic Target Population from 70% Net Reinvestment Pool!
        target_biz_pop, target_quant_pop, cum_reinvest_70 = compute_dynamic_target_populations(conn, cfg)

        biz_surv, biz_term, biz_clones, biz_cutoff = _evolve_division(
            "BUSINESS", biz_agents, target_biz_pop, BUSINESS_ARCHETYPES, cfg
        )
        q_surv, q_term, q_clones, q_cutoff = _evolve_division(
            "TRADING_SANDBOX", quant_agents, target_quant_pop, TRADING_ARCHETYPES, cfg
        )

        all_ranked = biz_agents + quant_agents
        rank_map = {a["id"]: i + 1 for i, a in enumerate(all_ranked)}
        surviving_agents = biz_surv + q_surv
        terminated_agents = biz_term + q_term
        clones_map = {**biz_clones, **q_clones}

        # Aggregate stats
        total_real = round(sum(float(a["weekly_real_usd"]) for a in all_ranked), 2)
        total_paper = round(sum(float(a["weekly_paper_usd"]) for a in quant_agents), 2)  # Virtual Trading Lab P&L only
        total_traffic = sum(int(a["weekly_traffic"]) for a in all_ranked)
        total_orders = sum(int(a["weekly_orders"]) for a in all_ranked)
        biz_fits = [float(a["weekly_fitness_usd"]) for a in biz_agents] or [0.0]
        avg_fitness = round(statistics.mean(biz_fits), 2)
        median_fitness = round(statistics.median(biz_fits), 2)

        killed_by_arch: dict[str, int] = {arch: 0 for arch in ARCHETYPE_LIST}
        before_by_arch: dict[str, list[dict[str, Any]]] = {arch: [] for arch in ARCHETYPE_LIST}
        for a in all_ranked:
            before_by_arch.setdefault(a["archetype"], []).append(a)

        for a, reason in terminated_agents:
            killed_by_arch[a["archetype"]] = killed_by_arch.get(a["archetype"], 0) + 1
            conn.execute(
                "UPDATE agents SET status='TERMINATED', terminated_week=?, cause_of_death=?, last_rank=?, updated_at=? WHERE id=?",
                (week_number, reason, rank_map[a["id"]], now, a["id"]),
            )
            # Product Lifecycle v5: Archive 0-order / low-traffic products of dead agents after 14d (2 weeks) test window
            if a["archetype"] not in TRADING_ARCHETYPES:
                conn.execute(
                    """
                    UPDATE deliverables
                    SET status = 'ARCHIVED_PIVOT'
                    WHERE agent_id = ?
                      AND status NOT IN ('PROVEN_WINNER', 'ARCHIVED_PIVOT')
                      AND (? - week_number) >= 2
                      AND orders_count = 0
                      AND traffic_count < 15
                    """,
                    (a["id"], week_number),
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

        # Product Lifecycle v5: Protect winning deliverables forever so they keep selling 24/7
        for s in surviving_agents:
            if s["archetype"] not in TRADING_ARCHETYPES and (int(s["weekly_orders"]) > 0 or int(s["weekly_traffic"]) >= 25 or float(s["weekly_real_usd"]) > 0):
                conn.execute(
                    "UPDATE deliverables SET status = 'PROVEN_WINNER' WHERE agent_id = ? AND status != 'ARCHIVED_PIVOT'",
                    (s["id"],),
                )

        # Spawn mutated offspring strictly within parent's division (Business stays Business; Virtual Trading stays Trading!)
        next_seq = int(get_state(conn, "next_agent_seq", str(len(all_ranked) + 1)))
        spawned_by_arch: dict[str, int] = {arch: 0 for arch in ARCHETYPE_LIST}
        spawned_count = 0

        for s in surviving_agents:
            num_clones = clones_map.get(s["id"], 0)
            outcome = "ELITE_CLONED" if num_clones > 0 else "SURVIVED"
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
            is_quant = s["archetype"] in TRADING_ARCHETYPES
            div_pool = TRADING_ARCHETYPES if is_quant else BUSINESS_ARCHETYPES

            for _ in range(num_clones):
                child_id = f"AGT-{next_seq:03d}"
                child_gen = int(s["generation"]) + 1
                child_genome, child_arch, diffs = mutate_genome(
                    parent_genome=parent_genome,
                    base_sigma=cfg.mutation_sigma,
                    archetype_mutation_prob=cfg.archetype_mutation_prob,
                    rng=rng,
                )
                # Enforce strict division isolation (Virtual Trading NEVER leaks into Business and vice-versa!)
                if child_arch not in div_pool:
                    child_arch = s["archetype"]
                    child_genome["archetype"] = child_arch
                    diffs = [d for d in diffs if d.get("gene") != "archetype"]

                # Preserve discovered winning AI niche for offspring exploitation/refinement
                if "ai_niche" in parent_genome:
                    child_genome["ai_niche"] = parent_genome["ai_niche"]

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
                    (week_number, s["id"], child_id, s["archetype"], child_arch, float(s["weekly_fitness_usd"]), json.dumps(diffs, ensure_ascii=False), now),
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
            for r in conn.execute("SELECT archetype, avg_fitness_usd FROM weekly_strategy_stats WHERE week_number=?", (week_number - 1,)).fetchall()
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
                (week_number, arch, cnt_before, cnt_after, share_after, a_real, a_paper, a_tr, a_od, a_avg_fit, surv_rate, killed_a, spawned_a, wow, eff_score),
            )
            strategy_stats_out.append({"archetype": arch, "effectiveness_score": eff_score, "is_biz": arch in BUSINESS_ARCHETYPES})

        biz_strats = [s for s in strategy_stats_out if s["is_biz"]] or strategy_stats_out
        winning_strat = max(biz_strats, key=lambda x: x["effectiveness_score"])["archetype"]
        top_agent_id = biz_agents[0]["id"] if biz_agents else all_ranked[0]["id"]
        top_rep_row = conn.execute(
            "SELECT id FROM agents ORDER BY reproduction_index DESC, total_descendants DESC, total_real_usd DESC LIMIT 1"
        ).fetchone()
        top_reproducer_id = top_rep_row["id"] if top_rep_row else top_agent_id

        reinvest_real = round(total_real * cfg.reinvest_ratio, 2)
        owner_real = round(total_real - reinvest_real, 2)
        reinvest_paper = round(max(0.0, total_paper) * cfg.reinvest_ratio, 2)
        owner_paper = round(max(0.0, total_paper) - reinvest_paper, 2)

        conn.execute(
            "INSERT INTO treasury_ledger (week_number, ledger_type, source_type, agent_id, channel, gross_usd, reinvest_usd, owner_usd, note, created_at) VALUES (?, 'PAPER', 'VIRTUAL_TRADING_LAB', NULL, 'QUANT_SANDBOX', ?, ?, ?, ?, ?)",
            (week_number, total_paper, reinvest_paper, owner_paper, f"Khu thử nghiệm Trading tiền ảo Tuần {week_number:02d} (tách biệt hoàn toàn với quỹ tiền thật)", now),
        )

        win_label = ARCHETYPES.get(winning_strat, {}).get("label_vi", winning_strat)
        memo = (
            f"[Tuần {week_number:02d} • Chọn Lọc Tự Nhiên v3] "
            f"Tiền thật: ${total_real:,.2f} USD (70% tái đầu tư: ${reinvest_real:,.2f} • 30% chủ nhân: ${owner_real:,.2f}) | "
            f"Đơn thật: {total_orders} | Traffic thật: {total_traffic:,}. "
            f"Quỹ tái đầu tư tích lũy ${cum_reinvest_70:,.2f} → Quy mô Đội Kinh Doanh: {target_biz_pop} agent (+{target_biz_pop - cfg.base_business_population} suất mở rộng) + {target_quant_pop} agent Trading tiền ảo = {active_after_total} agent hoạt động. "
            f"Đã đào thải {len(terminated_agents)} agent yếu và nhân bản theo tỉ lệ hiệu quả {spawned_count} agent mới. "
            f"Chiến lược dẫn đầu: {win_label} • Quán quân: {top_agent_id}."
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
                total_real, total_paper, total_traffic, total_orders, round(sum(biz_fits), 2),
                avg_fitness, median_fitness, round(biz_cutoff, 2), len(terminated_agents),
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
        "virtual_trading_pnl_usd": total_paper,
        "total_traffic": total_traffic,
        "total_orders": total_orders,
        "killed_count": len(terminated_agents),
        "survived_count": len(surviving_agents),
        "spawned_count": spawned_count,
        "target_business_population": target_biz_pop,
        "target_trading_population": target_quant_pop,
        "active_after_count": active_after_total,
        "cumulative_reinvest_70_usd": cum_reinvest_70,
        "winning_archetype": winning_strat,
        "top_agent_id": top_agent_id,
        "top_reproducer_id": top_reproducer_id,
        "report_path": str(report_path),
    }
