/* APEX-50 Executive Command Dashboard — Zero-Dependency Modern JS */
"use strict";

const ARCH_COLORS = {
  QUANT_MOMENTUM: "#38bdf8",
  QUANT_MEAN_REV: "#a78bfa",
  DIGITAL_PRODUCT: "#10b981",
  CONTENT_AFFILIATE: "#f59e0b",
  MICRO_SAAS_FREELANCE: "#f43f5e",
};

const ARCH_SHORT = {
  QUANT_MOMENTUM: "Quant Xu Hướng",
  QUANT_MEAN_REV: "Quant Đảo Chiều",
  DIGITAL_PRODUCT: "Sản Phẩm Số",
  CONTENT_AFFILIATE: "Nội Dung & Aff",
  MICRO_SAAS_FREELANCE: "Micro-Tool/B2B",
};

let stateOverview = null;
let cachedAgents = [];

const collator = new Intl.Collator("vi", { numeric: true, sensitivity: "base" });

function esc(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function fmtUsd(val, signed = false) {
  const n = Number(val || 0);
  const abs = Math.abs(n).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  if (signed) return `${n >= 0 ? "+" : "-"}$${abs}`;
  return `${n < 0 ? "-" : ""}$${abs}`;
}

function showToast(msg, isError = false) {
  const bar = document.getElementById("toast-bar");
  bar.textContent = msg;
  bar.classList.toggle("error", isError);
  bar.hidden = false;
  document.getElementById("sr-status").textContent = msg;
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => { bar.hidden = true; }, 6000);
}

async function apiFetch(url, options = {}) {
  const resp = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await resp.json();
  if (!resp.ok) throw new Error(data.error || `HTTP ${resp.status}`);
  return data;
}

/* ---------- Modern Web Guidance: Accessible Tabs ---------- */
function setupTabs() {
  const tablist = document.getElementById("main-tablist");
  const tabs = [...tablist.querySelectorAll('[role="tab"]')];
  const panels = tabs.map((t) => document.querySelector(`[aria-labelledby="${t.id}"]`));

  function selectTab(targetTab, focusIt = false) {
    tabs.forEach((tab, idx) => {
      const selected = tab === targetTab;
      tab.setAttribute("aria-selected", String(selected));
      tab.tabIndex = selected ? 0 : -1;
      const panel = panels[idx];
      if (selected) {
        panel.removeAttribute("hidden");
        panel.tabIndex = 0;
      } else {
        panel.setAttribute("hidden", "until-found");
        panel.removeAttribute("tabindex");
      }
    });
    targetTab.scrollIntoView({ block: "nearest", inline: "nearest" });
    if (focusIt) targetTab.focus();
  }

  tabs.forEach((tab, idx) => {
    tab.addEventListener("click", () => selectTab(tab));
    tab.addEventListener("keydown", (e) => {
      let next = null;
      if (e.key === "ArrowRight") next = tabs[(idx + 1) % tabs.length];
      else if (e.key === "ArrowLeft") next = tabs[(idx - 1 + tabs.length) % tabs.length];
      else if (e.key === "Home") next = tabs[0];
      else if (e.key === "End") next = tabs[tabs.length - 1];
      if (next) {
        e.preventDefault();
        selectTab(next, true);
      }
    });
  });

  // Sync tab state when browser find-in-page matches hidden="until-found" content
  panels.forEach((panel, idx) => {
    panel.addEventListener("beforematch", () => selectTab(tabs[idx]));
  });
}

/* ---------- Modern Web Guidance: Sortable Tables (Invoker Commands + Fallback + moveBefore) ---------- */
function setupSortableTables() {
  const supportsCommand = "commandForElement" in HTMLButtonElement.prototype;
  const statusEl = document.getElementById("sr-status");

  for (const table of document.querySelectorAll("table")) {
    const tbody = table.tBodies[0];
    if (!tbody) continue;

    function sortBy(button) {
      const th = button.closest("th");
      const direction = th.getAttribute("aria-sort") === "ascending" ? "descending" : "ascending";
      for (const h of table.tHead.rows[0].cells) h.removeAttribute("aria-sort");
      th.setAttribute("aria-sort", direction);

      const idx = th.cellIndex;
      const type = th.dataset.type || "text";
      const factor = direction === "ascending" ? 1 : -1;
      const rows = [...tbody.rows];
      const keyed = rows.map((row) => {
        const cell = row.cells[idx];
        const raw = cell?.dataset.value ?? cell?.textContent.trim() ?? "";
        return { row, val: type === "number" ? Number(raw) : raw };
      });
      keyed.sort((a, b) =>
        factor * (type === "number" ? (a.val - b.val) : collator.compare(a.val, b.val))
      );

      for (const item of keyed) {
        if (typeof tbody.moveBefore === "function") {
          tbody.moveBefore(item.row, null);
        } else {
          tbody.appendChild(item.row);
        }
      }
      statusEl.textContent = `Đã sắp xếp theo ${button.textContent.trim()}, ${direction}, ${keyed.length} dòng`;
    }

    table.addEventListener("command", (ev) => {
      if (ev.command === "--sort" && ev.source) sortBy(ev.source);
    });

    if (!supportsCommand) {
      for (const btn of table.tHead.querySelectorAll('button[command="--sort"]')) {
        btn.addEventListener("click", () => sortBy(btn));
      }
    }
  }
}

/* ---------- Modern Web Guidance: Native Dialog Light-Dismiss Fallback ---------- */
function setupDialogFallbacks() {
  if ("closedBy" in HTMLDialogElement.prototype) return;
  const outside = (e, dialog) => {
    const r = dialog.getBoundingClientRect();
    return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
  };
  for (const dialog of document.querySelectorAll('dialog[closedby="any"]')) {
    let pressedOutside = false;
    dialog.addEventListener("pointerdown", (e) => { pressedOutside = outside(e, dialog); });
    dialog.addEventListener("pointerup", (e) => {
      if (pressedOutside && outside(e, dialog)) dialog.close();
    });
  }
}

/* ---------- Charts (Pure Inline SVG) ---------- */
function renderWeeklyEarningsChart(cycles) {
  const el = document.getElementById("chart-weekly-earnings");
  if (!cycles.length) {
    el.innerHTML = `<p class="muted">Chưa có tuần nào hoàn tất tiến hóa. Bấm "Tiến Hóa Tuần Ngay" để chốt tuần đầu tiên.</p>`;
    return;
  }
  const W = 620, H = 240, padL = 56, padR = 20, padT = 22, padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;

  const maxVal = Math.max(
    10,
    ...cycles.map((c) => Math.max(Number(c.total_paper_usd), Number(c.total_real_usd), Number(c.reinvest_70_paper_usd)))
  );
  const stepX = innerW / Math.max(1, cycles.length);
  const barW = Math.min(34, stepX * 0.28);

  let bars = "";
  let realPts = [];
  let xLabels = "";

  cycles.forEach((c, i) => {
    const cx = padL + stepX * i + stepX / 2;
    const yZero = padT + innerH;
    const pPaper = Math.max(0, Number(c.total_paper_usd));
    const pReinv = Math.max(0, Number(c.reinvest_70_paper_usd));
    const pOwner = Math.max(0, Number(c.owner_30_paper_usd));
    const pReal = Math.max(0, Number(c.total_real_usd));

    const hReinv = (pReinv / maxVal) * innerH;
    const hOwner = (pOwner / maxVal) * innerH;
    const yReinv = yZero - hReinv;
    const yOwner = yReinv - hOwner;

    bars += `
      <rect x="${cx - barW / 2}" y="${yReinv}" width="${barW}" height="${hReinv}" fill="#38bdf8" rx="3">
        <title>Tuần ${c.week_number} • Quỹ 70% Paper: ${fmtUsd(pReinv)}</title>
      </rect>
      <rect x="${cx - barW / 2}" y="${yOwner}" width="${barW}" height="${hOwner}" fill="#f59e0b" rx="3">
        <title>Tuần ${c.week_number} • Chủ nhân 30% Paper: ${fmtUsd(pOwner)}</title>
      </rect>
      <text x="${cx}" y="${Math.max(12, yOwner - 6)}" text-anchor="middle" fill="#cbd5e1" font-size="10">${fmtUsd(pPaper)}</text>
    `;

    const yReal = yZero - (pReal / maxVal) * innerH;
    realPts.push(`${cx},${yReal}`);
    xLabels += `<text x="${cx}" y="${H - 10}" text-anchor="middle" fill="#8fa3bf" font-size="11">W${c.week_number}</text>`;
  });

  const gridLines = [0, 0.25, 0.5, 0.75, 1].map((t) => {
    const y = padT + innerH * (1 - t);
    const val = maxVal * t;
    return `
      <line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#1f2d44" stroke-dasharray="3 3"/>
      <text x="${padL - 8}" y="${y + 4}" text-anchor="end" fill="#8fa3bf" font-size="10">$${val.toFixed(0)}</text>
    `;
  }).join("");

  const realLine = realPts.length > 1
    ? `<polyline fill="none" stroke="#10b981" stroke-width="2.5" points="${realPts.join(" ")}"/>`
    : "";
  const realDots = realPts.map((pt, i) => {
    const [x, y] = pt.split(",");
    return `<circle cx="${x}" cy="${y}" r="4" fill="#10b981" stroke="#080c12" stroke-width="1.5"><title>Tuần ${cycles[i].week_number} Thực thu: ${fmtUsd(cycles[i].total_real_usd)}</title></circle>`;
  }).join("");

  el.innerHTML = `
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Biểu đồ doanh thu và chia quỹ theo tuần">
      ${gridLines}
      ${bars}
      ${realLine}
      ${realDots}
      ${xLabels}
    </svg>
    <div class="legend-strip" style="margin-top:0.45rem;font-size:0.75rem;color:var(--muted)">
      <span><strong style="color:#38bdf8">■</strong> Quỹ Tái Đầu Tư 70% (Paper)</span>
      <span><strong style="color:#f59e0b">■</strong> Trích Chủ Nhân 30% (Paper)</span>
      <span><strong style="color:#10b981">●</strong> Thực Thu Tiền Thật (Real USD)</span>
    </div>
  `;
}

function renderStrategyShareChart(stratStats) {
  const el = document.getElementById("chart-strategy-share");
  if (!stratStats.length) {
    el.innerHTML = `<p class="muted">Chưa có dữ liệu tiến hóa chiến lược theo tuần.</p>`;
    return;
  }
  const weeks = [...new Set(stratStats.map((s) => s.week_number))].sort((a, b) => a - b);
  const archs = Object.keys(ARCH_COLORS);
  const W = 620, H = 240, padL = 44, padR = 18, padT = 18, padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const stepX = innerW / Math.max(1, weeks.length);
  const barW = Math.min(48, stepX * 0.52);

  let cols = "";
  weeks.forEach((wk, i) => {
    const cx = padL + stepX * i + stepX / 2;
    let yCursor = padT + innerH;
    const rows = stratStats.filter((s) => s.week_number === wk);
    archs.forEach((arch) => {
      const item = rows.find((r) => r.archetype === arch);
      const pct = item ? Number(item.market_share_after_pct) : 0;
      const h = (pct / 100) * innerH;
      if (h > 0.5) {
        yCursor -= h;
        cols += `<rect x="${cx - barW / 2}" y="${yCursor}" width="${barW}" height="${h}" fill="${ARCH_COLORS[arch]}">
          <title>Tuần ${wk} • ${ARCH_SHORT[arch]}: ${pct.toFixed(1)}% (${item.agent_count_after} agent, TB ${fmtUsd(item.avg_fitness_usd)})</title>
        </rect>`;
      }
    });
    cols += `<text x="${cx}" y="${H - 10}" text-anchor="middle" fill="#8fa3bf" font-size="11">W${wk}</text>`;
  });

  const yTicks = [0, 50, 100].map((v) => {
    const y = padT + innerH * (1 - v / 100);
    return `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#1f2d44" stroke-dasharray="3 3"/>
      <text x="${padL - 6}" y="${y + 4}" text-anchor="end" fill="#8fa3bf" font-size="10">${v}%</text>`;
  }).join("");

  const legend = archs.map((a) => `<span><strong style="color:${ARCH_COLORS[a]}">■</strong> ${ARCH_SHORT[a]}</span>`).join("");
  el.innerHTML = `
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Biểu đồ thị phần 5 chiến lược theo tuần">
      ${yTicks}
      ${cols}
    </svg>
    <div class="legend-strip" style="margin-top:0.45rem;font-size:0.75rem;color:var(--muted)">${legend}</div>
  `;
}

/* ---------- Render Overview & Tables ---------- */
function renderOverview(data) {
  stateOverview = data;
  const { config, state, treasury, current_week_live, latest_daily, weekly_cycles, weekly_strategy_stats, top_reproducers, mutations, deliverables, directives } = data;

  document.getElementById("week-badge").textContent = `GĐ0 Ngày ${state.phase0_day}/${state.phase0_duration_days} • Tuần ${state.current_week}`;
  document.getElementById("mode-badge").textContent = `${config.selection_mode} • -${Math.round(config.cull_ratio * 100)}% / +Top${Math.round(config.elite_clone_ratio * 100)}%`;
  document.getElementById("hero-subtitle").textContent =
    `Vốn tiền mặt khởi đầu: $${Number(config.starting_cash_usd).toFixed(2)} • Hạ tầng: ${config.infrastructure_stack} • Chế độ GĐ 0 (30 ngày): Lấy Traffic & Đơn thật làm chuẩn khai tử`;

  // KPIs
  document.getElementById("kpi-real-total").textContent = fmtUsd(treasury.real.gross_usd);
  document.getElementById("kpi-real-week").textContent = fmtUsd(current_week_live.real_usd);
  document.getElementById("kpi-reinvest-real").textContent = fmtUsd(treasury.real.reinvest_usd);
  document.getElementById("kpi-owner-real").textContent = fmtUsd(treasury.real.owner_usd);
  document.getElementById("kpi-paper-split").textContent = `${fmtUsd(treasury.paper.reinvest_usd)} / ${fmtUsd(treasury.paper.owner_usd)}`;

  const latestCycle = weekly_cycles[weekly_cycles.length - 1];
  document.getElementById("kpi-traffic-orders").textContent = `${Number(state.total_traffic || 0).toLocaleString("en-US")} lượt • ${state.total_orders || 0} đơn`;
  document.getElementById("kpi-live-pages").textContent = String(state.published_pages || 0);
  document.getElementById("kpi-connectors-ready").textContent = `${state.connectors_ready || 0}/${state.connectors_total || 9}`;
  document.getElementById("market-source-badge").textContent = latest_daily ? latest_daily.market_source : "CHƯA CHẠY";

  document.getElementById("gen-badge").textContent = `MAX GEN ${state.max_generation}`;
  document.getElementById("kpi-pop-active").innerHTML = `${state.active_agents} <span class="kpi-unit">sống</span>`;
  document.getElementById("kpi-total-killed").textContent = String(state.total_killed);
  document.getElementById("kpi-total-spawned").textContent = String(state.total_spawned);

  // Market Ticker
  const ticker = document.getElementById("market-ticker");
  if (latest_daily && latest_daily.market_snapshot) {
    const srcLabel = latest_daily.market_source === "LIVE_BINANCE" ? "LIVE BINANCE" :
                     latest_daily.market_source === "LIVE_COINGECKO" ? "LIVE COINGECKO" : "OFFLINE FALLBACK";
    const items = Object.entries(latest_daily.market_snapshot).map(([pair, m]) => {
      const chg = Number(m.return_24h || 0) * 100;
      const cls = chg >= 0 ? "text-green" : "text-red";
      return `<span class="ticker-item"><strong>${esc(pair)}</strong> $${Number(m.price).toLocaleString("en-US", { maximumFractionDigits: 4 })} <span class="${cls}">${chg >= 0 ? "+" : ""}${chg.toFixed(2)}%</span> <span class="muted">RSI ${Number(m.rsi_14).toFixed(0)}</span></span>`;
    }).join("");
    ticker.innerHTML = `<span class="ticker-item"><span class="badge badge-paper">${esc(srcLabel)}</span> ${esc(latest_daily.run_date)}</span>${items}`;
  } else {
    ticker.innerHTML = `<span class="muted">Chưa có dữ liệu thị trường. Bấm "Chạy Chu Kỳ Ngày" để quét giá Crypto thật và kích hoạt 50 Agent.</span>`;
  }

  // Strategist Memo
  const memoBtn = document.getElementById("btn-open-latest-report");
  if (latestCycle) {
    document.getElementById("strategist-memo-text").textContent = latestCycle.ai_strategist_memo || "Đã chốt tuần.";
    memoBtn.disabled = false;
    memoBtn.dataset.week = String(latestCycle.week_number);
  } else {
    document.getElementById("strategist-memo-text").textContent = "Đang ở Tuần 1. Chạy chu kỳ ngày hoặc bấm 'Tiến Hóa Tuần Ngay' để tạo bản phân tích chiến lược đầu tiên.";
    memoBtn.disabled = true;
  }

  // Charts
  renderWeeklyEarningsChart(weekly_cycles);
  renderStrategyShareChart(weekly_strategy_stats);

  // Weekly Table
  const wtBody = document.getElementById("weekly-table-body");
  if (!weekly_cycles.length) {
    wtBody.innerHTML = `<tr><td colspan="11" class="muted">Chưa có tuần tiến hóa nào được chốt.</td></tr>`;
  } else {
    wtBody.innerHTML = [...weekly_cycles].reverse().map((c) => `
      <tr>
        <th data-value="${c.week_number}">Tuần ${c.week_number}</th>
        <td data-value="${c.total_real_usd}" class="text-green"><strong>${fmtUsd(c.total_real_usd)}</strong></td>
        <td data-value="${c.total_paper_usd}">${fmtUsd(c.total_paper_usd)}</td>
        <td data-value="${c.reinvest_70_real_usd + c.reinvest_70_paper_usd}">${fmtUsd(c.reinvest_70_real_usd)} <span class="muted">(${fmtUsd(c.reinvest_70_paper_usd)} P)</span></td>
        <td data-value="${c.owner_30_real_usd + c.owner_30_paper_usd}" class="text-gold">${fmtUsd(c.owner_30_real_usd)} <span class="muted">(${fmtUsd(c.owner_30_paper_usd)} P)</span></td>
        <td data-value="${c.avg_agent_usd}">${fmtUsd(c.avg_agent_usd)}</td>
        <td data-value="${c.cutoff_usd}">${fmtUsd(c.cutoff_usd)}</td>
        <td data-value="${c.killed_count}" class="text-red">-${c.killed_count}</td>
        <td data-value="${c.spawned_count}" class="text-green">+${c.spawned_count}</td>
        <td data-value="${esc(c.winning_archetype)}"><span class="tag tag-arch">${esc(ARCH_SHORT[c.winning_archetype] || c.winning_archetype)}</span></td>
        <td>
          <button type="button" class="btn btn-ghost btn-sm" data-inspect-agent="${esc(c.top_agent_id)}">${esc(c.top_agent_id)}</button>
          <button type="button" class="btn btn-secondary btn-sm" data-open-report="${c.week_number}">Báo cáo</button>
        </td>
      </tr>
    `).join("");
  }

  // Latest Week Strategy Effectiveness Table
  const stBody = document.getElementById("strat-table-body");
  const maxWeek = latestCycle ? latestCycle.week_number : 0;
  const latestStrats = weekly_strategy_stats.filter((s) => s.week_number === maxWeek);
  if (!latestStrats.length) {
    stBody.innerHTML = `<tr><td colspan="9" class="muted">Chưa có bảng chiến lược tuần.</td></tr>`;
  } else {
    stBody.innerHTML = latestStrats.map((s) => {
      const wowCls = s.wow_delta_pct >= 0 ? "text-green" : "text-red";
      return `
        <tr>
          <th><span style="color:${ARCH_COLORS[s.archetype] || '#fff'}">●</span> ${esc(ARCH_SHORT[s.archetype] || s.archetype)} <span class="muted">(${esc(s.archetype)})</span></th>
          <td data-value="${s.agent_count_before}">${s.agent_count_before}</td>
          <td data-value="${s.agent_count_after}"><strong>${s.agent_count_after}</strong></td>
          <td data-value="${s.market_share_after_pct}">${Number(s.market_share_after_pct).toFixed(1)}%</td>
          <td data-value="${s.avg_fitness_usd}">${fmtUsd(s.avg_fitness_usd)}</td>
          <td data-value="${s.survival_rate_pct}">${Number(s.survival_rate_pct).toFixed(1)}%</td>
          <td data-value="${s.spawned_count - s.killed_count}"><span class="text-red">-${s.killed_count}</span> / <span class="text-green">+${s.spawned_count}</span></td>
          <td data-value="${s.wow_delta_pct}" class="${wowCls}">${s.wow_delta_pct >= 0 ? "+" : ""}${Number(s.wow_delta_pct).toFixed(1)}%</td>
          <td data-value="${s.effectiveness_score}"><strong>${Number(s.effectiveness_score).toFixed(1)}</strong></td>
        </tr>
      `;
    }).join("");
  }

  // Lineage & Mutations Tab
  document.getElementById("mut-eval-count").textContent = String(mutations.evaluated_count);
  document.getElementById("mut-win-rate").textContent = `${mutations.win_rate_pct}%`;
  const mdEl = document.getElementById("mut-avg-delta");
  mdEl.textContent = fmtUsd(mutations.avg_delta_usd, true);
  mdEl.className = mutations.avg_delta_usd >= 0 ? "text-green" : "text-red";

  document.getElementById("rep-table-body").innerHTML = top_reproducers.map((r) => `
    <tr>
      <th>${esc(r.id)} <span class="muted">${esc(r.codename)}</span></th>
      <td><span class="tag tag-arch">${esc(ARCH_SHORT[r.archetype] || r.archetype)}</span></td>
      <td data-value="${r.generation}">G${r.generation}</td>
      <td><span class="tag ${r.status === 'ACTIVE' ? 'tag-safe' : 'tag-dead'}">${esc(r.status)}</span></td>
      <td data-value="${r.weeks_survived}">${r.weeks_survived}</td>
      <td data-value="${r.reproduction_count}">+${r.reproduction_count}</td>
      <td data-value="${r.total_descendants}"><strong>${r.total_descendants}</strong></td>
      <td data-value="${r.reproduction_index}" class="text-gold"><strong>${Number(r.reproduction_index).toFixed(2)}</strong></td>
      <td><button type="button" class="btn btn-secondary btn-sm" data-inspect-agent="${esc(r.id)}">Soi Phả Hệ</button></td>
    </tr>
  `).join("");

  const mutBody = document.getElementById("mut-table-body");
  if (!mutations.recent.length) {
    mutBody.innerHTML = `<tr><td colspan="7" class="muted">Chưa có ca nhân bản đột biến nào.</td></tr>`;
  } else {
    mutBody.innerHTML = mutations.recent.map((m) => {
      const diffs = (m.mutations || []).map((d) => {
        const pct = d.delta_pct !== null && d.delta_pct !== undefined ? ` (${d.delta_pct >= 0 ? "+" : ""}${d.delta_pct}%)` : "";
        return `<code>${esc(d.gene)}</code>: ${esc(d.old)}→${esc(d.new)}${pct}`;
      }).join(" • ");
      const deltaCell = m.mutation_delta_usd === null || m.mutation_delta_usd === undefined
        ? `<span class="muted">Đang chạy tuần 1</span>`
        : `<strong class="${m.mutation_delta_usd >= 0 ? 'text-green' : 'text-red'}">${fmtUsd(m.mutation_delta_usd, true)}</strong>`;
      return `
        <tr>
          <th>W${m.week_number}</th>
          <td>
            <button type="button" class="btn btn-ghost btn-sm" data-inspect-agent="${esc(m.parent_id)}">${esc(m.parent_id)}</button>
            →
            <button type="button" class="btn btn-ghost btn-sm" data-inspect-agent="${esc(m.child_id)}">${esc(m.child_id)}</button>
          </td>
          <td><span class="tag tag-arch">${esc(ARCH_SHORT[m.child_archetype] || m.child_archetype)}</span></td>
          <td class="wrap-cell">${diffs}</td>
          <td>${fmtUsd(m.parent_weekly_usd)}</td>
          <td>${m.child_first_week_usd !== null && m.child_first_week_usd !== undefined ? fmtUsd(m.child_first_week_usd) : "--"}</td>
          <td>${deltaCell}</td>
        </tr>
      `;
    }).join("");
  }

  // Deliverables Tab
  const aBody = document.getElementById("assets-table-body");
  if (!deliverables.length) {
    aBody.innerHTML = `<tr><td colspan="9" class="muted">Chưa có tài sản số nào được sản xuất. Bấm "Chạy Chu Kỳ Ngày".</td></tr>`;
  } else {
    aBody.innerHTML = deliverables.map((d) => `
      <tr>
        <th>W${d.week_number}</th>
        <td class="wrap-cell"><strong>${esc(d.title)}</strong></td>
        <td><button type="button" class="btn btn-ghost btn-sm" data-inspect-agent="${esc(d.agent_id)}">${esc(d.agent_id)}</button></td>
        <td>${esc(d.channel)}</td>
        <td data-value="${d.price_usd}">${fmtUsd(d.price_usd)}</td>
        <td data-value="${d.quality_score}"><strong>${Number(d.quality_score).toFixed(1)}</strong>/100</td>
        <td data-value="${d.verified_real_usd}" class="text-green">${fmtUsd(d.verified_real_usd)}</td>
        <td><span class="tag ${d.status === 'EARNING' ? 'tag-elite' : (d.status === 'PUBLISHED' ? 'tag-safe' : 'tag-arch')}">${esc(d.status)}</span></td>
        <td><button type="button" class="btn btn-secondary btn-sm" data-open-dlv="${esc(d.id)}">Xem &amp; Xuất Bản</button></td>
      </tr>
    `).join("");
  }

  // Restructure Form Sync
  document.getElementById("cfg-selection_mode").value = config.selection_mode;
  document.getElementById("cfg-cull_ratio").value = config.cull_ratio;
  document.getElementById("cfg-elite_clone_ratio").value = config.elite_clone_ratio;
  document.getElementById("cfg-mutation_sigma").value = config.mutation_sigma;
  document.getElementById("cfg-min_weekly_target_usd").value = config.min_weekly_target_usd;
  document.getElementById("cfg-reinvest_ratio").value = config.reinvest_ratio;
  for (const [k, v] of Object.entries(config.channel_weights || {})) {
    const inp = document.getElementById(`cfg-cw-${k}`);
    if (inp) inp.value = v;
  }

  // Connectors readiness grid (secrets.env)
  const connGrid = document.getElementById("connectors-grid");
  if (connGrid && data.connectors) {
    connGrid.innerHTML = data.connectors.map((c) => `
      <div class="milestone-card ${c.configured ? 'unlocked' : ''}">
        <div class="kpi-head">
          <strong>${esc(c.name)}</strong>
          <span class="badge ${c.configured ? 'badge-real' : 'badge-warn'}">${c.configured ? 'ĐÃ KẾT NỐI' : 'CHƯA ĐIỀN KEY'}</span>
        </div>
        <span class="muted">${esc(c.detail)}</span>
      </div>
    `).join("");
  }

  // Self-Funding Milestones
  document.getElementById("milestones-grid").innerHTML = treasury.milestones.map((m) => `
    <div class="milestone-card ${m.unlocked ? 'unlocked' : ''}">
      <div class="kpi-head">
        <strong>${esc(m.name)}</strong>
        <span class="badge ${m.unlocked ? 'badge-real' : 'badge-paper'}">${m.unlocked ? 'ĐÃ MỞ KHÓA' : `$${m.required_reinvest_usd}`}</span>
      </div>
      <div class="progress-track"><div class="progress-fill" style="width:${m.progress_pct}%"></div></div>
      <span class="muted">${esc(m.unlocks)}</span>
    </div>
  `).join("");

  // Directives
  const dList = document.getElementById("directive-list");
  if (!directives.length) {
    dList.innerHTML = `<li class="muted">Chưa có mệnh lệnh nào. Hãy gửi lệnh để định hướng phiên chạy tự động tiếp theo.</li>`;
  } else {
    dList.innerHTML = directives.map((d) => `
      <li class="directive-item">
        <div>
          <span class="tag ${d.status === 'PENDING' ? 'tag-elite' : 'tag-safe'}">${esc(d.category)} • ${esc(d.status)}</span>
          <div style="margin-top:0.25rem">${esc(d.command_text)}</div>
          ${d.response_note ? `<div class="muted">↳ ${esc(d.response_note)}</div>` : ""}
        </div>
        ${d.status === "PENDING" ? `<button type="button" class="btn btn-ghost btn-sm" data-apply-dir="${d.id}">Đánh dấu xong</button>` : ""}
      </li>
    `).join("");
  }

  // Treasury Ledger
  document.getElementById("treasury-table-body").innerHTML = treasury.entries.map((t) => `
    <tr>
      <th>W${t.week_number}</th>
      <td><span class="badge ${t.ledger_type === 'REAL' ? 'badge-real' : 'badge-paper'}">${esc(t.ledger_type)}</span></td>
      <td>${esc(t.source_type)}</td>
      <td>${esc(t.agent_id || "ALL")}</td>
      <td><strong>${fmtUsd(t.gross_usd)}</strong></td>
      <td class="text-green">${fmtUsd(t.reinvest_usd)}</td>
      <td class="text-gold">${fmtUsd(t.owner_usd)}</td>
      <td class="wrap-cell">${esc(t.note)}</td>
    </tr>
  `).join("");
}

/* ---------- Render 50 Agents Roster ---------- */
async function loadAgentsTable() {
  const status = document.getElementById("filter-agent-status").value;
  const arch = document.getElementById("filter-agent-arch").value;
  const data = await apiFetch(`/api/agents?status=${encodeURIComponent(status)}&archetype=${encodeURIComponent(arch)}`);
  cachedAgents = data.agents || [];
  renderAgentsRows();
}

function renderAgentsRows() {
  const q = document.getElementById("filter-agent-search").value.trim().toLowerCase();
  const cfg = stateOverview?.config || { population_size: 50, cull_ratio: 0.5, elite_clone_ratio: 0.2 };
  const eliteCutoff = Math.max(1, Math.round(cfg.population_size * cfg.elite_clone_ratio));
  const safeCutoff = Math.max(eliteCutoff, Math.round(cfg.population_size * (1 - cfg.cull_ratio)));

  const filtered = cachedAgents.filter((a) => {
    if (!q) return true;
    const g = a.genome || {};
    const hay = `${a.id} ${a.codename} ${a.archetype} ${g.niche || ""} ${g.asset_pair || ""} ${g.hook_style || ""}`.toLowerCase();
    return hay.includes(q);
  });

  const tbody = document.getElementById("agents-table-body");
  if (!filtered.length) {
    tbody.innerHTML = `<tr><td colspan="12" class="muted">Không có agent nào khớp bộ lọc.</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map((a, idx) => {
    const rank = a.last_rank || (idx + 1);
    let zoneBadge = `<span class="tag tag-dead">ĐÃ KHAI TỬ (W${a.terminated_week || "?"})</span>`;
    if (a.status === "ACTIVE") {
      if (rank <= eliteCutoff) zoneBadge = `<span class="tag tag-elite">ELITE TOP ${Math.round(cfg.elite_clone_ratio*100)}%</span>`;
      else if (rank <= safeCutoff) zoneBadge = `<span class="tag tag-safe">AN TOÀN</span>`;
      else zoneBadge = `<span class="tag tag-danger">VÙNG KHAI TỬ</span>`;
    }
    return `
      <tr>
        <td data-value="${rank}">#${rank}</td>
        <th data-value="${esc(a.id)}">${esc(a.id)} <span class="muted">${esc(a.codename)}</span></th>
        <td data-value="${esc(a.archetype)}"><span class="tag tag-arch">${esc(ARCH_SHORT[a.archetype] || a.archetype)}</span></td>
        <td data-value="${a.generation}">G${a.generation}</td>
        <td data-value="${a.weekly_traffic || 0}"><strong>${Number(a.weekly_traffic || 0).toLocaleString("en-US")}</strong> <span class="muted">(${a.published_pages_count || 0} trg)</span></td>
        <td data-value="${a.weekly_orders || 0}"><strong>${a.weekly_orders || 0}</strong></td>
        <td data-value="${a.weekly_real_usd}" class="text-green"><strong>${fmtUsd(a.weekly_real_usd)}</strong></td>
        <td data-value="${a.weekly_fitness_usd}">${Number(a.weekly_fitness_usd || 0).toFixed(2)}</td>
        <td data-value="${a.weeks_survived}">${a.weeks_survived}</td>
        <td data-value="${a.reproduction_index}" class="text-gold"><strong>${Number(a.reproduction_index).toFixed(2)}</strong> <span class="muted">(${a.reproduction_count} con)</span></td>
        <td>${zoneBadge}</td>
        <td><button type="button" class="btn btn-secondary btn-sm" data-inspect-agent="${esc(a.id)}">Soi Gen</button></td>
      </tr>
    `;
  }).join("");
}

/* ---------- Modal Inspectors ---------- */
async function openAgentInspector(agentId) {
  const dlg = document.getElementById("agent-dialog");
  const title = document.getElementById("agent-dialog-title");
  const body = document.getElementById("agent-dialog-body");
  title.textContent = `Đang tải hồ sơ ${agentId}...`;
  body.innerHTML = `<p class="muted">Đang truy xuất bộ gen và phả hệ...</p>`;
  dlg.showModal();

  try {
    const d = await apiFetch(`/api/agents/${encodeURIComponent(agentId)}`);
    const a = d.agent;
    const g = a.genome || {};
    title.textContent = `${a.id} • ${a.codename} (G${a.generation} • ${a.status})`;

    const genomeCells = Object.entries(g).map(([k, v]) =>
      `<div class="genome-cell"><span>${esc(k)}</span><strong>${esc(v)}</strong></div>`
    ).join("");

    const mutHtml = d.birth_mutation && d.birth_mutation.mutations?.length
      ? `<div class="card"><strong>Đột biến sai số so với Cha/Mẹ (${esc(d.birth_mutation.parent_id)}):</strong><div style="margin-top:0.4rem">` +
        d.birth_mutation.mutations.map((m) => `<span class="tag tag-arch" style="margin:0.15rem">${esc(m.gene)}: ${esc(m.old)}→${esc(m.new)}</span>`).join("") +
        `</div></div>`
      : `<div class="muted">Agent thế hệ gốc (G1) — khởi tạo với sai số phân tầng ban đầu.</div>`;

    const childrenHtml = d.children.length
      ? d.children.map((c) => `<button type="button" class="btn btn-secondary btn-sm" data-inspect-agent="${esc(c.id)}">${esc(c.id)} G${c.generation} (${esc(c.status)})</button>`).join(" ")
      : `<span class="muted">Chưa sản sinh bản sao trực tiếp.</span>`;

    const logsHtml = d.daily_logs.slice(0, 7).map((l) =>
      `<li><code>W${l.week_number}</code> • <strong>${fmtUsd(l.paper_usd, true)}</strong> — ${esc(l.action_summary)}</li>`
    ).join("") || `<li class="muted">Chưa có nhật ký ngày.</li>`;

    body.innerHTML = `
      <div class="kpi-mini-row">
        <div class="mini-stat"><span class="muted">Thực thu tích lũy</span><strong class="text-green">${fmtUsd(a.total_real_usd)}</strong></div>
        <div class="mini-stat"><span class="muted">Paper/Eval tích lũy</span><strong>${fmtUsd(a.total_paper_usd)}</strong></div>
        <div class="mini-stat"><span class="muted">Chỉ số nhân bản</span><strong class="text-gold">${Number(a.reproduction_index).toFixed(2)}</strong></div>
        <div class="mini-stat"><span class="muted">Tổ tiên gốc / Cha mẹ</span><strong>${esc(a.root_ancestor_id)} / ${esc(a.parent_id || "GỐC")}</strong></div>
      </div>
      ${a.cause_of_death ? `<div class="toast-bar error" style="margin:0">Nguyên nhân khai tử (Tuần ${a.terminated_week}): ${esc(a.cause_of_death)}</div>` : ""}
      ${mutHtml}
      <div>
        <h2 style="margin:0 0 0.5rem;font-size:0.9rem">Bộ Gen Hiện Tại (Genome Parameters)</h2>
        <div class="genome-grid">${genomeCells}</div>
      </div>
      <div>
        <h2 style="margin:0 0 0.5rem;font-size:0.9rem">Bản Sao Trực Tiếp Đã Sản Sinh (${d.children.length})</h2>
        <div style="display:flex;flex-wrap:wrap;gap:0.4rem">${childrenHtml}</div>
      </div>
      <div>
        <h2 style="margin:0 0 0.5rem;font-size:0.9rem">Nhật Ký Hoạt Động Gần Nhất</h2>
        <ul style="margin:0;padding-left:1.2rem;font-size:0.82rem">${logsHtml}</ul>
      </div>
    `;
  } catch (err) {
    body.innerHTML = `<p class="text-red">Lỗi: ${esc(err.message)}</p>`;
  }
}

async function openDeliverableModal(dlvId) {
  const dlg = document.getElementById("doc-dialog");
  const title = document.getElementById("doc-dialog-title");
  const body = document.getElementById("doc-dialog-body");
  title.textContent = `Đang mở ${dlvId}...`;
  body.innerHTML = `<p class="muted">Đang đọc tệp từ ổ cứng...</p>`;
  dlg.showModal();

  try {
    const data = await apiFetch(`/api/deliverables/${encodeURIComponent(dlvId)}/content`);
    const d = data.deliverable;
    title.textContent = d.title;
    body.innerHTML = `
      <div class="toolbar" style="margin:0">
        <div class="muted">Tệp thật: <code>${esc(d.file_path)}</code></div>
        <div class="toolbar-group">
          <button type="button" class="btn btn-primary btn-sm" id="btn-mark-pub" data-dlv-id="${esc(d.id)}">Đánh Dấu Đã Xuất Bản</button>
        </div>
      </div>
      <pre class="doc-pre">${esc(data.content)}</pre>
    `;
    document.getElementById("btn-mark-pub").addEventListener("click", async () => {
      await apiFetch("/api/deliverables/status", {
        method: "POST",
        body: JSON.stringify({ id: d.id, status: "PUBLISHED" }),
      });
      showToast(`Đã cập nhật trạng thái PUBLISHED cho ${d.id}`);
      await refreshAll();
    });
  } catch (err) {
    body.innerHTML = `<p class="text-red">Lỗi: ${esc(err.message)}</p>`;
  }
}

async function openReportModal(weekNum) {
  const dlg = document.getElementById("doc-dialog");
  const title = document.getElementById("doc-dialog-title");
  const body = document.getElementById("doc-dialog-body");
  title.textContent = `Báo Cáo Tiến Hóa Tuần ${weekNum}`;
  body.innerHTML = `<p class="muted">Đang tải báo cáo...</p>`;
  dlg.showModal();

  try {
    const data = await apiFetch(`/api/reports/${weekNum}`);
    body.innerHTML = `
      <div class="muted">Đường dẫn tệp: <code>${esc(data.path)}</code></div>
      <pre class="doc-pre">${esc(data.content)}</pre>
    `;
  } catch (err) {
    body.innerHTML = `<p class="text-red">Lỗi: ${esc(err.message)}</p>`;
  }
}

/* ---------- Refresh & Event Wiring ---------- */
async function refreshAll() {
  try {
    const overview = await apiFetch("/api/overview");
    renderOverview(overview);
    await loadAgentsTable();
  } catch (err) {
    showToast(`Không thể tải dữ liệu: ${err.message}`, true);
  }
}

function wireEvents() {
  // Delegated clicks for dynamic buttons (agent inspector, report viewer, deliverables, directives)
  document.addEventListener("click", async (e) => {
    const inspectBtn = e.target.closest("[data-inspect-agent]");
    if (inspectBtn) {
      openAgentInspector(inspectBtn.dataset.inspectAgent);
      return;
    }
    const repBtn = e.target.closest("[data-open-report]");
    if (repBtn) {
      openReportModal(Number(repBtn.dataset.openReport));
      return;
    }
    const dlvBtn = e.target.closest("[data-open-dlv]");
    if (dlvBtn) {
      openDeliverableModal(dlvBtn.dataset.openDlv);
      return;
    }
    const applyDirBtn = e.target.closest("[data-apply-dir]");
    if (applyDirBtn) {
      await apiFetch(`/api/directives/${applyDirBtn.dataset.applyDir}/apply`, {
        method: "POST",
        body: JSON.stringify({ response_note: "Chủ nhân đánh dấu đã hoàn tất." }),
      });
      showToast("Đã đánh dấu hoàn tất mệnh lệnh.");
      await refreshAll();
    }
  });

  document.getElementById("btn-open-latest-report").addEventListener("click", (e) => {
    const wk = Number(e.currentTarget.dataset.week || 0);
    if (wk > 0) openReportModal(wk);
  });

  document.getElementById("btn-run-autopilot").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    try {
      const res = await apiFetch("/api/actions/autopilot", { method: "POST", body: JSON.stringify({ prefer_live_market: true }) });
      const r = res.result;
      showToast(`Autopilot 24/7 hoàn tất: ${r.site.tools_built} Micro-Tools, ${r.site.products_built} gói .ZIP, ${r.site.blogs_built} Blog SEO (${r.site.total_urls} URLs live).`);
      await refreshAll();
    } catch (err) {
      showToast(`Lỗi Autopilot: ${err.message}`, true);
    } finally {
      btn.disabled = false;
    }
  });

  document.getElementById("btn-run-evolve").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    try {
      const res = await apiFetch("/api/actions/evolve", { method: "POST", body: "{}" });
      const r = res.result;
      showToast(`Đã tiến hóa Tuần ${r.week_number}: Khai tử ${r.killed_count} • Sản sinh ${r.spawned_count} • Chiến lược thắng: ${r.winning_archetype}.`);
      await refreshAll();
    } catch (err) {
      showToast(`Lỗi tiến hóa: ${err.message}`, true);
    } finally {
      btn.disabled = false;
    }
  });

  document.getElementById("btn-reset-system").addEventListener("click", async () => {
    if (!window.confirm("Xóa toàn bộ lịch sử tiến hóa hiện tại và khởi tạo lại 50 Agent G1 sạch từ Tuần 1?")) return;
    await apiFetch("/api/actions/reset", { method: "POST", body: "{}" });
    showToast("Đã khởi tạo lại hệ thống 50 Agent Gen-1 sạch từ Tuần 1.");
    await refreshAll();
  });

  document.getElementById("filter-agent-status").addEventListener("change", loadAgentsTable);
  document.getElementById("filter-agent-arch").addEventListener("change", loadAgentsTable);
  document.getElementById("filter-agent-search").addEventListener("input", renderAgentsRows);

  document.getElementById("form-revenue").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      const res = await apiFetch("/api/revenue/ingest", {
        method: "POST",
        body: JSON.stringify({
          amount_usd: Number(fd.get("amount_usd")),
          agent_id: fd.get("agent_id") || null,
          deliverable_id: fd.get("deliverable_id") || null,
          channel: fd.get("channel"),
          note: fd.get("note") || "Ghi nhận doanh thu thật",
        }),
      });
      const r = res.result;
      e.currentTarget.reset();
      showToast(`Đã ghi nhận ${fmtUsd(r.gross_real_usd)} cho ${r.agent_id} → Quỹ 70%: ${fmtUsd(r.reinvest_70_usd)} | Chủ nhân 30%: ${fmtUsd(r.owner_30_usd)}`);
      await refreshAll();
    } catch (err) {
      showToast(`Lỗi ghi nhận doanh thu: ${err.message}`, true);
    }
  });

  document.getElementById("form-directive").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/api/directives", {
        method: "POST",
        body: JSON.stringify({
          category: fd.get("category"),
          command_text: fd.get("command_text"),
        }),
      });
      e.currentTarget.reset();
      showToast("Đã ban hành mệnh lệnh mới vào hàng đợi tự động!");
      await refreshAll();
    } catch (err) {
      showToast(`Lỗi gửi lệnh: ${err.message}`, true);
    }
  });

  document.getElementById("form-restructure").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/api/config", {
        method: "POST",
        body: JSON.stringify({
          selection_mode: fd.get("selection_mode"),
          cull_ratio: Number(fd.get("cull_ratio")),
          elite_clone_ratio: Number(fd.get("elite_clone_ratio")),
          mutation_sigma: Number(fd.get("mutation_sigma")),
          min_weekly_target_usd: Number(fd.get("min_weekly_target_usd")),
          reinvest_ratio: Number(fd.get("reinvest_ratio")),
          channel_weights: {
            QUANT_MOMENTUM: Number(fd.get("cw_QUANT_MOMENTUM")),
            QUANT_MEAN_REV: Number(fd.get("cw_QUANT_MEAN_REV")),
            DIGITAL_PRODUCT: Number(fd.get("cw_DIGITAL_PRODUCT")),
            CONTENT_AFFILIATE: Number(fd.get("cw_CONTENT_AFFILIATE")),
            MICRO_SAAS_FREELANCE: Number(fd.get("cw_MICRO_SAAS_FREELANCE")),
          },
        }),
      });
      showToast("Đã lưu cấu hình tái cấu trúc thành công!");
      await refreshAll();
    } catch (err) {
      showToast(`Lỗi lưu cấu hình: ${err.message}`, true);
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  setupTabs();
  setupSortableTables();
  setupDialogFallbacks();
  wireEvents();
  refreshAll();
  // Auto-refresh telemetry every 30s so background automations appear live
  setInterval(refreshAll, 30000);
});
