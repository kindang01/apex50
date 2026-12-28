"""
APEX-50 v4 Bespoke Interactive Browser Tool Widgets (Part 2 of 2):
  - DevPilot (5 tools)
  - GrowthDesk (5 tools)
  - TradeEdge Quant (1 tool — Crypto Position Size & Risk/Reward)
  - Shared `render_tool_widget(...)` + `wrap_standalone_tool_html(...)` helpers
"""

from __future__ import annotations

import html
from typing import Any

from .brands import BRANDS
from .tools_part1 import TOOLS_PART_1

TOOLS_PART_2: dict[str, str] = {
    # 13. DevPilot — AI Agent Multi-Turn Token & Prompt Cache Estimator
    "AI Agent Multi-Turn Token & Prompt Cache Estimator": r"""
<div class="tw-wrap" data-tool="agent-tokens">
  <div class="tw-presets">
    <span class="tw-plabel">Model Presets:</span>
    <button type="button" class="tw-chip" data-p="claude">Claude Sonnet Coding Agent (12 turns)</button>
    <button type="button" class="tw-chip" data-p="gemini">Gemini Flash Support Agent (8 turns)</button>
    <button type="button" class="tw-chip" data-p="gpt">GPT-4o Deep Research (15 turns)</button>
  </div>
  <div class="tw-grid">
    <label>Static Prefix (System+Tools tok)<input id="stat" type="number" value="4500" step="250"></label>
    <label>New Tool Output / Turn (tok)<input id="dtok" type="number" value="900" step="100"></label>
    <label>Avg Output / Turn (tok)<input id="otok" type="number" value="450" step="50"></label>
    <label>Agent Loop Depth (Turns N)<input id="turns" type="number" value="12" min="1" max="60"></label>
    <label>Input Price ($ / 1M tok)<input id="pin" type="number" value="3.00" step="0.05"></label>
    <label>Output Price ($ / 1M tok)<input id="pout" type="number" value="15.00" step="0.1"></label>
    <label>Cache Read Multiplier (0.10 = 90% off)<input id="cread" type="number" value="0.10" step="0.05" min="0.05" max="1"></label>
    <label>Cache Hit Rate (%)<input id="chit" type="number" value="85" min="0" max="100"></label>
    <label>Async Batch Share (50% off, %)<input id="batch" type="number" value="20" min="0" max="100"></label>
    <label>Monthly Agent Runs<input id="runs" type="number" value="10000" step="500"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Quadratic Context Curve &amp; Monthly Margin Summary</strong>
    <button type="button" class="tw-copy" id="copy">Copy Cost Spec</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="agent-tokens"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    claude:{stat:4500,dtok:900,otok:450,turns:12,pin:3.0,pout:15.0,cread:0.10,chit:85,batch:20,runs:10000},
    gemini:{stat:3500,dtok:700,otok:350,turns:8,pin:0.30,pout:1.20,cread:0.10,chit:90,batch:30,runs:50000},
    gpt:{stat:5000,dtok:1200,otok:600,turns:15,pin:2.50,pout:10.0,cread:0.50,chit:80,batch:15,runs:10000}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const S=+$('stat').value||0, d=+$('dtok').value||0, o=+$('otok').value||0, N=Math.max(1,+$('turns').value||1),
          pin=+$('pin').value||0, pout=+$('pout').value||0, cread=+$('cread').value||0.1,
          chit=(+$('chit').value||0)/100, batch=(+$('batch').value||0)/100, runs=+$('runs').value||0;
    const unoptIn = N * S + (d + o) * N * (N - 1) / 2;
    const totOut = N * o;
    const rawPerRun = (unoptIn/1e6)*pin + (totOut/1e6)*pout;
    // Turn 1 writes prefix at 1.25x; turns 2..N read cached prefix + growing history at cread
    const writeCost = (S/1e6)*pin*(1 + 0.25*chit);
    const cachedReuseIn = Math.max(0, unoptIn - S);
    const effInCost = writeCost + (cachedReuseIn/1e6)*pin*((1-chit) + chit*cread);
    const batchMult = 1 - 0.5*batch;
    const optPerRun = (effInCost + (totOut/1e6)*pout) * batchMult;
    const savingsPct = rawPerRun > 0 ? ((rawPerRun - optPerRun)/rawPerRun)*100 : 0;
    const rawMo = rawPerRun * runs, optMo = optPerRun * runs;
    $('kpis').innerHTML = `
      <div class="tw-kpi tw-ok"><span>Optimized Cost / Run</span><strong>$${optPerRun.toFixed(4)}</strong><em>vs Uncached $${rawPerRun.toFixed(4)} (-${savingsPct.toFixed(1)}%)</em></div>
      <div class="tw-kpi tw-warn"><span>Monthly Burn (${runs.toLocaleString()} runs)</span><strong>$${optMo.toLocaleString(undefined,{maximumFractionDigits:2})}</strong><em>Uncached bill: $${rawMo.toLocaleString(undefined,{maximumFractionDigits:2})}</em></div>
      <div class="tw-kpi"><span>Quadratic Input / Run</span><strong>${(unoptIn/1000).toFixed(1)}k tok</strong><em>Output: ${(totOut/1000).toFixed(1)}k tok across ${N} turns</em></div>
      <div class="tw-kpi tw-ok"><span>Monthly Cache + Batch Savings</span><strong>$${(rawMo-optMo).toLocaleString(undefined,{maximumFractionDigits:0})}/mo</strong><em>Safe SaaS floor (75% GM): $${(optPerRun*4*100).toFixed(2)}/100 runs</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(5, savingsPct))+'%';
    $('out').textContent =
`MULTI-TURN AI AGENT COST MODEL (${N} Turns | Static ${S} tok + ${d} tool tok/turn)
  Total Unoptimized Input Tokens / Run: ${unoptIn.toLocaleString()} (Quadratic Growth!)
  Uncached Cost:  $${rawPerRun.toFixed(4)}/run -> $${rawMo.toFixed(2)}/mo
  Cached + Batch: $${optPerRun.toFixed(4)}/run -> $${optMo.toFixed(2)}/mo (Saves $${(rawMo-optMo).toFixed(2)}/mo / ${savingsPct.toFixed(1)}%)
  TIP: Pin static system prompt + JSON tool schemas at the top of messages[] so Turn 2..${N} hit ${Math.round((1-cread)*100)}% cache discounts.`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Cost Spec',1600);});
  calc();
})();
</script>""",

    # 14. DevPilot — GPU Self-Hosting vs. LLM API Break-Even Calculator
    "GPU Self-Hosting vs. LLM API Break-Even Calculator": r"""
<div class="tw-wrap" data-tool="gpu-tco">
  <div class="tw-presets">
    <span class="tw-plabel">Infra Presets:</span>
    <button type="button" class="tw-chip" data-p="h100">1x H100 vs Flagship API ($6/1M)</button>
    <button type="button" class="tw-chip" data-p="l40">2x L40S vs Budget API ($0.80/1M)</button>
    <button type="button" class="tw-chip" data-p="scale">4x H100 High-Volume (400M tok/mo)</button>
  </div>
  <div class="tw-grid">
    <label>Monthly Token Volume (Millions)<input id="vol" type="number" value="120" step="10"></label>
    <label>Managed API Blended ($ / 1M)<input id="api" type="number" value="6.00" step="0.25"></label>
    <label>GPU Hourly Rate ($/hr)<input id="ghr" type="number" value="3.25" step="0.1"></label>
    <label>Active GPUs (incl. Replicas)<input id="gcnt" type="number" value="1" min="1"></label>
    <label>vLLM Throughput (tok/sec/GPU)<input id="tps" type="number" value="180" min="10"></label>
    <label>Effective Avg Utilization (%)<input id="util" type="number" value="35" min="5" max="95"></label>
    <label>MLOps Eng Hours / Month<input id="ops" type="number" value="12" min="0"></label>
    <label>Eng Fully Loaded Rate ($/hr)<input id="engr" type="number" value="110" min="0"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>12-Month TCO Crossover Verdict</strong>
    <button type="button" class="tw-copy" id="copy">Copy TCO Memo</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="gpu-tco"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    h100:{vol:120,api:6.0,ghr:3.25,gcnt:1,tps:180,util:35,ops:12,engr:110},
    l40:{vol:80,api:0.8,ghr:1.15,gcnt:2,tps:110,util:30,ops:14,engr:100},
    scale:{vol:400,api:4.5,ghr:3.10,gcnt:4,tps:200,util:55,ops:20,engr:120}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const vol=+$('vol').value||1, api=+$('api').value||0, ghr=+$('ghr').value||0, gcnt=Math.max(1,+$('gcnt').value||1),
          tps=Math.max(1,+$('tps').value||100), util=Math.max(0.05,(+$('util').value||30)/100),
          ops=+$('ops').value||0, engr=+$('engr').value||0;
    const apiMo = vol * api;
    const gpuMo = ghr * 730 * gcnt;
    const opsMo = ops * engr + 180; // +storage/networking baseline
    const selfMo = gpuMo + opsMo;
    const maxCapM = (tps * gcnt * 2628000 * util) / 1e6;
    const selfPerM = selfMo / Math.max(1, vol);
    const beVolM = api > 0 ? selfMo / api : 9999;
    const diff12 = (apiMo - selfMo) * 12;
    const winSelf = selfMo < apiMo && vol <= maxCapM;
    $('kpis').innerHTML = `
      <div class="tw-kpi ${winSelf?'tw-ok':'tw-danger'}"><span>Recommendation</span><strong>${winSelf?'SELF-HOST GPU WINS':'STAY ON MANAGED API'}</strong><em>${vol>maxCapM?`⚠ Exceeds ${maxCapM.toFixed(0)}M capacity — add GPUs`:`12-mo delta: ${diff12>=0?'+':''}$${diff12.toLocaleString(undefined,{maximumFractionDigits:0})}`}</em></div>
      <div class="tw-kpi"><span>Managed API vs Self-Host / Mo</span><strong>$${apiMo.toLocaleString(undefined,{maximumFractionDigits:0})} vs $${selfMo.toLocaleString(undefined,{maximumFractionDigits:0})}</strong><em>GPU $${gpuMo.toFixed(0)} + MLOps $${opsMo.toFixed(0)}</em></div>
      <div class="tw-kpi tw-warn"><span>Break-Even Volume</span><strong>${beVolM.toFixed(0)}M tok/mo</strong><em>True Self-Host Rate: $${selfPerM.toFixed(2)}/1M</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(5, (vol/Math.max(1,beVolM))*50))+'%';
    $('out').textContent =
`GPU SELF-HOSTING VS. MANAGED LLM API — ${vol}M Tokens/Month
  Managed API Spend (@ $${api.toFixed(2)}/1M):    $${apiMo.toFixed(2)}/mo
  Self-Hosted GPU (${gcnt}x @ $${ghr}/hr x 730h): $${gpuMo.toFixed(2)}/mo
  Hidden MLOps Labor + Egress/Storage:   $${opsMo.toFixed(2)}/mo
  TOTAL SELF-HOSTED TCO:                 $${selfMo.toFixed(2)}/mo ($${selfPerM.toFixed(2)}/1M effective)
  EXACT BREAK-EVEN THRESHOLD:            ${beVolM.toFixed(1)}M tokens/month (Cluster usable capacity at ${Math.round(util*100)}% util: ${maxCapM.toFixed(0)}M tok/mo)
  12-MONTH NET IMPACT OF SELF-HOSTING:   ${diff12>=0?'SAVES ':'COSTS EXTRA '}$${Math.abs(diff12).toLocaleString(undefined,{maximumFractionDigits:0})}/yr`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy TCO Memo',1600);});
  calc();
})();
</script>""",

    # 15. DevPilot — Micro-SaaS Churn, Net LTV & MoR Fee Simulator
    "Micro-SaaS Churn, Net LTV & MoR Fee Simulator": r"""
<div class="tw-wrap" data-tool="saas-ltv">
  <div class="tw-presets">
    <span class="tw-plabel">SaaS Archetypes:</span>
    <button type="button" class="tw-chip" data-p="b2c">$19/mo Prosumer SaaS (60% Intl)</button>
    <button type="button" class="tw-chip" data-p="b2b">$49/mo B2B DevTool (45% Intl)</button>
    <button type="button" class="tw-chip" data-p="scale">$35k MRR MoR vs Stripe Crossover</button>
  </div>
  <div class="tw-grid">
    <label>Monthly ARPU ($)<input id="arpu" type="number" value="29" step="1"></label>
    <label>Active Subscribers<input id="subs" type="number" value="250" step="10"></label>
    <label>International Buyers (%)<input id="intl" type="number" value="55" min="0" max="100"></label>
    <label>Voluntary Monthly Churn (%)<input id="vch" type="number" value="4.5" step="0.2"></label>
    <label>Involuntary Card Churn (%)<input id="ich" type="number" value="2.0" step="0.2"></label>
    <label>Dunning Recovery Rate (%)<input id="rec" type="number" value="60" min="0" max="100"></label>
    <label>Variable COGS / User ($)<input id="vcogs" type="number" value="2.50" step="0.25"></label>
    <label>Customer Acquisition Cost ($)<input id="cac" type="number" value="85" step="5"></label>
    <label>Annual VAT/Tax Filing Cost ($)<input id="taxc" type="number" value="4200" step="200"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Stripe Full-Stack vs. Paddle/MoR Unit Economics</strong>
    <button type="button" class="tw-copy" id="copy">Copy SaaS Model</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="saas-ltv"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    b2c:{arpu:19,subs:300,intl:60,vch:5.5,ich:2.2,rec:55,vcogs:1.8,cac:55,taxc:3800},
    b2b:{arpu:49,subs:200,intl:45,vch:3.2,ich:1.5,rec:70,vcogs:4.0,cac:160,taxc:4800},
    scale:{arpu:49,subs:750,intl:50,vch:3.0,ich:1.4,rec:75,vcogs:3.5,cac:140,taxc:5500}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const arpu=+$('arpu').value||1, subs=+$('subs').value||1, intl=(+$('intl').value||0)/100,
          vch=(+$('vch').value||1)/100, ich=(+$('ich').value||0)/100, rec=(+$('rec').value||0)/100,
          vcogs=+$('vcogs').value||0, cac=+$('cac').value||0, taxc=+$('taxc').value||0;
    const effChurn = Math.max(0.005, vch + ich * (1 - rec));
    const lifeMo = 1 / effChurn;
    const stripeFeeUnit = arpu * (0.029 + 0.007 + intl * (0.015 + 0.010)) + 0.30;
    const morFeeUnit = arpu * 0.05 + 0.50;
    const netArpuStripe = arpu - stripeFeeUnit - vcogs;
    const netArpuMor = arpu - morFeeUnit - vcogs;
    const ltvStripe = netArpuStripe * lifeMo, ltvMor = netArpuMor * lifeMo;
    const mrr = arpu * subs;
    const stripeAnnualTotal = stripeFeeUnit * subs * 12 + taxc;
    const morAnnualTotal = morFeeUnit * subs * 12;
    const morBetter = morAnnualTotal < stripeAnnualTotal;
    const spreadRate = Math.max(0.001, (morFeeUnit - stripeFeeUnit) / arpu);
    const crossoverMrr = (taxc / 12) / spreadRate;
    $('kpis').innerHTML = `
      <div class="tw-kpi tw-ok"><span>Net LTV (MoR / Stripe)</span><strong>$${ltvMor.toFixed(0)} / $${ltvStripe.toFixed(0)}</strong><em>Avg life: ${lifeMo.toFixed(1)} mo (${(effChurn*100).toFixed(2)}% eff. churn)</em></div>
      <div class="tw-kpi ${(ltvMor/(cac||1))>=3?'tw-ok':'tw-warn'}"><span>LTV : CAC &amp; Payback</span><strong>${(ltvMor/(cac||1)).toFixed(1)}x (${(cac/Math.max(1,netArpuMor)).toFixed(1)} mo)</strong><em>Target ≥ 3.0x LTV:CAC</em></div>
      <div class="tw-kpi"><span>Stack Winner at $${mrr.toLocaleString()} MRR</span><strong>${morBetter?'MoR (Paddle) Wins':'Direct Stripe Wins'}</strong><em>Saves $${Math.abs(stripeAnnualTotal-morAnnualTotal).toLocaleString(undefined,{maximumFractionDigits:0})}/yr</em></div>
      <div class="tw-kpi tw-warn"><span>MoR → Stripe Crossover</span><strong>$${crossoverMrr.toLocaleString(undefined,{maximumFractionDigits:0})} MRR</strong><em>Below this, MoR beats tax/VAT overhead</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(10, (mrr/Math.max(1,crossoverMrr))*50))+'%';
    $('out').textContent =
`MICRO-SAAS UNIT ECONOMICS — $${arpu}/mo x ${subs} subs ($${mrr.toLocaleString()} MRR | ${Math.round(intl*100)}% Intl)
  Stripe Full Stack (2.9%+$0.30 + 0.7% Billing + Intl/FX): $${stripeFeeUnit.toFixed(2)}/u (${((stripeFeeUnit/arpu)*100).toFixed(2)}%) + $${taxc}/yr Tax/VAT = $${stripeAnnualTotal.toFixed(0)}/yr
  Merchant of Record (5% + $0.50, Tax Handled):            $${morFeeUnit.toFixed(2)}/u (${((morFeeUnit/arpu)*100).toFixed(2)}%) = $${morAnnualTotal.toFixed(0)}/yr
  Effective Churn: ${(effChurn*100).toFixed(2)}%/mo -> Avg Lifetime ${lifeMo.toFixed(1)} months -> Net LTV $${ltvMor.toFixed(0)} | CAC Payback ${(cac/Math.max(1,netArpuMor)).toFixed(1)} mos`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy SaaS Model',1600);});
  calc();
})();
</script>""",

    # 16. DevPilot — Indie Cloud Hosting & Egress Bill-Shock Estimator
    "Indie Cloud Hosting & Egress Bill-Shock Estimator": r"""
<div class="tw-wrap" data-tool="cloud-egress">
  <div class="tw-presets">
    <span class="tw-plabel">Traffic Profiles:</span>
    <button type="button" class="tw-chip" data-p="mvp">Early Indie SaaS (5k MAU)</button>
    <button type="button" class="tw-chip" data-p="viral">10x Product Hunt Viral Spike!</button>
    <button type="button" class="tw-chip" data-p="media">Heavy Media / PDF App (30k MAU)</button>
  </div>
  <div class="tw-grid">
    <label>Monthly Active Users (MAU)<input id="mau" type="number" value="15000" step="1000"></label>
    <label>Sessions / User / Month<input id="sess" type="number" value="12" min="1"></label>
    <label>Dynamic SSR/API Hit Ratio (%)<input id="ssr" type="number" value="45" min="0" max="100"></label>
    <label>Media Stored (GB)<input id="stor" type="number" value="80" step="10"></label>
    <label>Monthly Media Egress (GB)<input id="egr" type="number" value="1600" step="100"></label>
    <label>Postgres DB Size (GB)<input id="dbgb" type="number" value="14" step="2"></label>
    <label>Viral Traffic Spike Toggle
      <select id="spike">
        <option value="1" selected>1x Normal Month</option>
        <option value="5">5x Reddit Front-Page</option>
        <option value="10">10x Viral Launch Shock</option>
      </select>
    </label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>3-Architecture Monthly Bill Comparison</strong>
    <button type="button" class="tw-copy" id="copy">Copy Cloud Audit</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="cloud-egress"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    mvp:{mau:5000,sess:10,ssr:40,stor:20,egr:300,dbgb:4,spike:'1'},
    viral:{mau:15000,sess:12,ssr:55,stor:80,egr:1600,dbgb:14,spike:'10'},
    media:{mau:30000,sess:15,ssr:35,stor:250,egr:4500,dbgb:25,spike:'1'}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const mult=+$('spike').value||1, mau=(+$('mau').value||0)*mult, sess=+$('sess').value||1,
          ssr=(+$('ssr').value||40)/100, stor=+$('stor').value||0, egr=(+$('egr').value||0)*mult,
          dbgb=+$('dbgb').value||1;
    const reqsM = (mau * sess * 3 * ssr) / 1e6;
    // Stack A: Vercel Pro ($20 + $0.15/GB over 1TB + $0.60/1M extra fn) + Supabase Pro ($25 + $0.125/GB over 8GB + $0.09/GB egress over 250GB)
    const vEgr = Math.max(0, egr - 1000) * 0.15;
    const vFn = Math.max(0, reqsM - 1) * 0.60;
    const sbDb = Math.max(0, dbgb - 8) * 0.125;
    const sbEgr = Math.max(0, egr*0.3 - 250) * 0.09;
    const stackA = 20 + vEgr + vFn + 25 + sbDb + sbEgr;
    // Stack B: Cloudflare Workers ($5 incl 10M reqs + $0.30/M) + R2 ($0.015/GB, $0 egress!) + D1 ($5 est)
    const cfFn = 5 + Math.max(0, reqsM - 10) * 0.30;
    const cfR2 = Math.max(0, stor - 10) * 0.015;
    const stackB = cfFn + cfR2 + Math.max(0, dbgb - 5) * 0.75;
    // Stack C: Hybrid (Vercel Pro + Supabase Pro + Cloudflare R2 media offload -> wipes out media egress!)
    const stackC = 20 + vFn + 25 + sbDb + cfR2;
    $('kpis').innerHTML = `
      <div class="tw-kpi ${stackA>150?'tw-danger':'tw-warn'}"><span>Vercel Pro + Supabase Pro</span><strong>$${stackA.toFixed(0)}/mo</strong><em>Egress overage: $${(vEgr+sbEgr).toFixed(0)}</em></div>
      <div class="tw-kpi tw-ok"><span>Cloudflare Workers + R2 + D1</span><strong>$${stackB.toFixed(0)}/mo</strong><em>$0.00 egress on ${egr.toLocaleString()} GB!</em></div>
      <div class="tw-kpi tw-ok"><span>Hybrid (Vercel + Supa + R2)</span><strong>$${stackC.toFixed(0)}/mo</strong><em>Saves $${Math.max(0,stackA-stackC).toFixed(0)}/mo immediately</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(6, (stackB/Math.max(1,stackA))*100))+'%';
    $('out').textContent =
`INDIE CLOUD EGRESS AUDIT (${mult}x Load: ${mau.toLocaleString()} MAU | ${egr.toLocaleString()} GB Egress | ${reqsM.toFixed(2)}M Dynamic Hits)
  1. Pure Vercel Pro + Supabase Pro:    $${stackA.toFixed(2)}/mo (Media egress shock: $${(vEgr+sbEgr).toFixed(2)})
  2. Hybrid Vercel + Supabase + CF R2:  $${stackC.toFixed(2)}/mo (Zero R2 egress; keeps DX fast!)
  3. Full Cloudflare Workers + R2 + D1: $${stackB.toFixed(2)}/mo ($${(stackB/(mau/1000||1)).toFixed(2)} per 1,000 MAU)
  CHEAPEST FIX: Offload user uploads/PDFs/images to Cloudflare R2 ($0 egress) to cut bill by $${Math.max(0,stackA-stackC).toFixed(0)}/mo.`;
  }
  root.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Cloud Audit',1600);});
  calc();
})();
</script>""",

    # 17. DevPilot — Webhook HMAC, Backoff & DST Cron Schedule Builder
    "Webhook HMAC, Backoff & DST Cron Schedule Builder": r"""
<div class="tw-wrap" data-tool="webhook-hmac">
  <div class="tw-presets">
    <span class="tw-plabel">Debug Presets:</span>
    <button type="button" class="tw-chip" data-p="stripe">Stripe Webhook HMAC + Retry Storm</button>
    <button type="button" class="tw-chip" data-p="dst">2:30 AM DST Cron Danger Check</button>
    <button type="button" class="tw-chip" data-p="redos">ReDoS Nested Quantifier Alert</button>
  </div>
  <div class="tw-grid">
    <label>Shared Webhook Secret<input id="sec" type="text" value="whsec_test_9a8f7e6d5c4b"></label>
    <label>Unix Timestamp<input id="ts" type="text" value="1767225600"></label>
    <label>Raw JSON Payload<input id="pay" type="text" value='{"id":"evt_123","amount":2900,"currency":"usd"}'></label>
    <label>Max Retries &amp; Base Delay (s)<input id="ret" type="number" value="5" min="1" max="10"></label>
    <label>Provider Timeout (s) vs Handler (s)<input id="to" type="number" value="5" min="1"></label>
    <label>Your Handler Latency (s)<input id="lat" type="number" value="7" min="1"></label>
    <label>5-Field Cron Expression<input id="cron" type="text" value="30 2 * * *"></label>
    <label>Regex Pattern (ReDoS Check)<input id="rgx" type="text" value="^(a+)+$"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-out-head">
    <strong>Live Web Crypto HMAC-SHA256, Retry Schedule &amp; Diagnostics</strong>
    <button type="button" class="tw-copy" id="copy">Copy Debug Output</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="webhook-hmac"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    stripe:{sec:'whsec_live_9a8f7e6d',ts:'1767225600',pay:'{"id":"evt_901","type":"invoice.paid","amount":4900}',ret:5,to:5,lat:7,cron:'15 9 * * 1-5',rgx:'^evt_[a-zA-Z0-9]+$'},
    dst:{sec:'whsec_cron_sync',ts:'1767225600',pay:'{"job":"billing_sweep"}',ret:4,to:10,lat:3,cron:'30 2 * * *',rgx:'^[a-z0-9_-]{3,32}$'},
    redos:{sec:'whsec_regex_audit',ts:'1767225600',pay:'{"log":"aaaaaaaaaaaaaaaaaaaa!"}',ret:3,to:5,lat:2,cron:'0 */6 * * *',rgx:'^(a+)+$'}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  async function hmacSha256(secret, msg){
    const enc = new TextEncoder();
    const key = await crypto.subtle.importKey('raw', enc.encode(secret), {name:'HMAC', hash:'SHA-256'}, false, ['sign']);
    const sig = new Uint8Array(await crypto.subtle.sign('HMAC', key, enc.encode(msg)));
    const hex = Array.from(sig).map(b=>b.toString(16).padStart(2,'0')).join('');
    const b64 = btoa(String.fromCharCode(...sig));
    return {hex, b64};
  }
  async function calc(){
    const sec=$('sec').value||'', ts=$('ts').value||'', pay=$('pay').value||'',
          ret=Math.min(10,Math.max(1,+$('ret').value||5)), to=+$('to').value||5, lat=+$('lat').value||2,
          cron=$('cron').value.trim(), rgx=$('rgx').value.trim();
    const signedInput = `${ts}.${pay}`;
    let hex='(WebCrypto unavailable)', b64='';
    try { const h = await hmacSha256(sec, signedInput); hex=h.hex; b64=h.b64; } catch(e){}
    // Retry schedule
    let cum=0, rows=[];
    for(let i=1;i<=ret;i++){ const d = Math.pow(2, i-1) * 5; cum += d; rows.push(`  Attempt #${i}: +${d}s (T+${cum}s)`); }
    const storm = lat > to;
    // DST check on hour field
    const parts = cron.split(/\s+/);
    const hr = parts[1] || '*';
    const dstRisk = hr === '2' || hr === '02' || (hr.includes('-') && hr.includes('2'));
    // ReDoS heuristic (nested quantifiers)
    const redosRisk = /(\([^)]*[+*][^)]*\)[+*]|\(\?[^)]*[+*][^)]*\)[+*])/.test(rgx);
    $('kpis').innerHTML = `
      <div class="tw-kpi ${storm?'tw-danger':'tw-ok'}"><span>Retry Storm Risk</span><strong>${storm?'⚠ DUPLICATE OVERLAP':'✓ Safe Timeout Margin'}</strong><em>Handler ${lat}s vs Timeout ${to}s</em></div>
      <div class="tw-kpi ${dstRisk?'tw-danger':'tw-ok'}"><span>DST Cron Transition Audit</span><strong>${dstRisk?'⚠ 2AM DST SKIP/DOUBLE-FIRE':'✓ DST-Safe Hour'}</strong><em>Cron: ${cron}</em></div>
      <div class="tw-kpi ${redosRisk?'tw-danger':'tw-ok'}"><span>ReDoS Backtracking Scan</span><strong>${redosRisk?'⚠ NESTED QUANTIFIER':'✓ Linear-Safe Pattern'}</strong><em>Pattern: ${rgx.slice(0,24)}</em></div>`;
    $('out').textContent =
`STRIPE-STYLE SIGNATURE HEADER (Computed 100% locally via Web Crypto):
  Stripe-Signature: t=${ts},v1=${hex}
  Base64 (Standard Webhooks): v1,${b64}
  NOTE: Always hash raw req.body bytes (never JSON.stringify(parsed)) and use crypto.timingSafeEqual().

EXPONENTIAL BACKOFF SCHEDULE (${ret} Retries, Total Window ${cum}s):
${rows.join('\n')}
${storm?'\nWARNING: Handler latency ('+lat+'s) > provider timeout ('+to+'s)! Store event_id with UNIQUE DB constraint for idempotency.':''}
${dstRisk?'\nDST ALERT: Cron fires in the 02:00-02:59 window (skipped in Spring Forward, double-fired in Fall Back). Anchor cron in UTC!':''}
${redosRisk?'\nREDOS ALERT: Nested quantifier detected in /'+rgx+'/ — malicious input can freeze Node/Python event loop!':''}`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Debug Output',1600);});
  calc();
})();
</script>""",

    # 18. GrowthDesk — YouTube Shorts & TikTok RPM vs. Sponsorship Bridge Calculator
    "YouTube Shorts & TikTok RPM vs. Sponsorship Bridge Calculator": r"""
<div class="tw-wrap" data-tool="shorts-bridge">
  <div class="tw-presets">
    <span class="tw-plabel">Creator Tiers:</span>
    <button type="button" class="tw-chip" data-p="fin">Personal Finance (1.5M Shorts + 420k TT)</button>
    <button type="button" class="tw-chip" data-p="tech">AI / Tech Explainer (800k Shorts)</button>
    <button type="button" class="tw-chip" data-p="ent">Entertainment Viral (5M Shorts)</button>
  </div>
  <div class="tw-grid">
    <label>Monthly YT Shorts Views<input id="ytv" type="number" value="1500000" step="100000"></label>
    <label>YT Shorts RPM ($ / 1k)<input id="ytr" type="number" value="0.08" step="0.01"></label>
    <label>Monthly TikTok 60s+ Views<input id="ttv" type="number" value="420000" step="20000"></label>
    <label>TikTok Qualified Share (%)<input id="ttq" type="number" value="58" min="10" max="100"></label>
    <label>TikTok Creator Rewards RPM ($)<input id="ttr" type="number" value="0.65" step="0.05"></label>
    <label>Related Video Bridge CTR (%)<input id="ctr" type="number" value="3.2" step="0.2"></label>
    <label>Long-Form RPM ($ / 1k)<input id="lfr" type="number" value="11.50" step="0.5"></label>
    <label>Companion Short Sponsor Rate ($)<input id="spon" type="number" value="750" step="50"></label>
    <label>Target Monthly Income ($)<input id="goal" type="number" value="5000" step="250"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Monthly Short-Form Revenue &amp; Sponsorship Bridge Plan</strong>
    <button type="button" class="tw-copy" id="copy">Copy Revenue Plan</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="shorts-bridge"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    fin:{ytv:1500000,ytr:0.08,ttv:420000,ttq:58,ttr:0.65,ctr:3.2,lfr:11.5,spon:750,goal:5000},
    tech:{ytv:800000,ytr:0.07,ttv:250000,ttq:62,ttr:0.75,ctr:4.0,lfr:10.0,spon:900,goal:4500},
    ent:{ytv:5000000,ytr:0.03,ttv:1800000,ttq:42,ttr:0.35,ctr:1.8,lfr:3.5,spon:650,goal:4000}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const ytv=+$('ytv').value||0, ytr=+$('ytr').value||0, ttv=+$('ttv').value||0, ttq=(+$('ttq').value||50)/100,
          ttr=+$('ttr').value||0, ctr=(+$('ctr').value||0)/100, lfr=+$('lfr').value||0,
          spon=Math.max(1,+$('spon').value||500), goal=+$('goal').value||5000;
    const ytAds = (ytv/1000)*ytr;
    const ttAds = ((ttv*ttq)/1000)*ttr;
    const bridgeViews = ytv * ctr;
    const bridgeAds = (bridgeViews/1000)*lfr;
    const totalAds = ytAds + ttAds + bridgeAds;
    const gap = Math.max(0, goal - totalAds);
    const dealsNeeded = Math.ceil(gap / spon);
    $('kpis').innerHTML = `
      <div class="tw-kpi"><span>Shorts + TikTok Direct Ads</span><strong>$${(ytAds+ttAds).toFixed(0)}/mo</strong><em>YT $${ytAds.toFixed(0)} + TT $${ttAds.toFixed(0)}</em></div>
      <div class="tw-kpi tw-ok"><span>Long-Form Bridge Bonus</span><strong>+$${bridgeAds.toFixed(0)}/mo</strong><em>${bridgeViews.toLocaleString(undefined,{maximumFractionDigits:0})} bridged clicks @ $${lfr}/1k</em></div>
      <div class="tw-kpi tw-warn"><span>Deals Needed for $${goal.toLocaleString()}</span><strong>${dealsNeeded} sponsor slot${dealsNeeded===1?'':'s'}</strong><em>Covers $${gap.toFixed(0)} gap @ $${spon}/deal</em></div>`;
    $('bar').style.width = Math.min(100, (totalAds/(goal||1))*100)+'%';
    $('out').textContent =
`SHORT-FORM MONETIZATION BRIDGE (Goal: $${goal.toLocaleString()}/mo)
  1. YouTube Shorts Pool (${(ytv/1e6).toFixed(2)}M @ $${ytr} RPM): $${ytAds.toFixed(2)}
  2. TikTok Creator Rewards (${Math.round(ttv*ttq).toLocaleString()} qual. @ $${ttr}): $${ttAds.toFixed(2)}
  3. Related-Video Long-Form Funnel (${(ctr*100).toFixed(1)}% CTR): +$${bridgeAds.toFixed(2)}
  Total Platform Ad Payout: $${totalAds.toFixed(2)} (${((totalAds/(goal||1))*100).toFixed(0)}% of goal)
  ACTION: Pitch ${dealsNeeded} companion-Short sponsor bundles (+25-35% add-on) at $${spon} each to cross $${goal.toLocaleString()}/mo.`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Revenue Plan',1600);});
  calc();
})();
</script>""",

    # 19. GrowthDesk — Creator Whitelisting, Usage Rights & Exclusivity Rate Calculator
    "Creator Whitelisting, Usage Rights & Exclusivity Rate Calculator": r"""
<div class="tw-wrap" data-tool="creator-rights">
  <div class="tw-presets">
    <span class="tw-plabel">Deal Templates:</span>
    <button type="button" class="tw-chip" data-p="spark">TikTok + 60d Spark Ads ($1,500 Base)</button>
    <button type="button" class="tw-chip" data-p="agency">Agency Q4 Bundle + 90d Exclusivity</button>
    <button type="button" class="tw-chip" data-p="raw">UGC Paid Usage + Raw B-Roll</button>
  </div>
  <div class="tw-grid">
    <label>Base Video Deliverable ($)<input id="base" type="number" value="1500" step="100"></label>
    <label>Paid Whitelisting (Spark Ads)
      <select id="wl"><option value="0">None (0 days)</option><option value="1">30 Days (+25%)</option><option value="2" selected>60 Days (+50%)</option><option value="3">90 Days (+75%)</option></select>
    </label>
    <label>Organic Brand Repost Rights
      <select id="org"><option value="0" selected>30 Days Included ($0)</option><option value="1">60 Days (+15%)</option><option value="2">90 Days (+30%)</option></select>
    </label>
    <label>Category Exclusivity (30d Blocks)
      <select id="exc"><option value="0">None</option><option value="1">30d Narrow SKU (+15%)</option><option value="2" selected>60d Narrow SKU (+30%)</option><option value="3">90d Broad Category (+60%)</option></select>
    </label>
    <label>Raw Footage / B-Roll Buyout?
      <select id="raw"><option value="0" selected>No</option><option value="0.30">Yes (+30%)</option></select>
    </label>
    <label>48-Hour Rush Turnaround?
      <select id="rush"><option value="0" selected>Standard</option><option value="0.20">Yes (+20%)</option></select>
    </label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Itemized Brand Deal Quote &amp; Licensing Clause</strong>
    <button type="button" class="tw-copy" id="copy">Copy Brand Quote</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="creator-rights"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    spark:{base:1500,wl:'2',org:'0',exc:'2',raw:'0',rush:'0'},
    agency:{base:3000,wl:'3',org:'2',exc:'3',raw:'0.30',rush:'0.20'},
    raw:{base:1200,wl:'1',org:'1',exc:'0',raw:'0.30',rush:'0'}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const base=+$('base').value||0, wl=(+$('wl').value)*0.25*base, org=(+$('org').value)*0.15*base,
          excMult=[0,0.15,0.30,0.60][+$('exc').value]||0, exc=excMult*base,
          raw=(+$('raw').value)*base, rush=(+$('rush').value)*base;
    const licTotal = wl + org + exc + raw + rush;
    const grand = base + licTotal;
    const liftPct = base > 0 ? (licTotal/base)*100 : 0;
    $('kpis').innerHTML = `
      <div class="tw-kpi tw-ok"><span>Total Itemized Quote</span><strong>$${grand.toLocaleString()}</strong><em>+${liftPct.toFixed(0)}% licensing lift above base rate</em></div>
      <div class="tw-kpi"><span>Paid Whitelisting + Usage</span><strong>$${(wl+org).toLocaleString()}</strong><em>Includes $15k/mo ad-spend cap clause</em></div>
      <div class="tw-kpi tw-warn"><span>Exclusivity + Add-Ons</span><strong>$${(exc+raw+rush).toLocaleString()}</strong><em>Perpetual buyout warning: never bundle free</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(10, (licTotal/(grand||1))*100))+'%';
    $('out').textContent =
`ITEMIZED CREATOR PARTNERSHIP QUOTE
  1. Base Content Deliverable (1x Integration):        $${base.toLocaleString()}
  2. Paid Whitelisting / Spark Ads Licensing:          $${wl.toLocaleString()}
  3. Extended Organic Brand Repost Rights:             $${org.toLocaleString()}
  4. Category Exclusivity Lockup:                      $${exc.toLocaleString()}
  5. Raw Footage / Rush Add-Ons:                       $${(raw+rush).toLocaleString()}
  ------------------------------------------------------------------
  TOTAL PACKAGE INVESTMENT:                            $${grand.toLocaleString()} USD

LICENSING CLAUSE: Paid whitelisting/allowlisting is granted strictly for the licensed window above and capped at $15,000 paid media spend per 30 days. Renewal available at 25% of base rate per additional 30-day block.`;
  }
  root.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Brand Quote',1600);});
  calc();
})();
</script>""",

    # 20. GrowthDesk — Newsletter MPP-Adjusted Sponsor CPM & Flight Bundle Calculator
    "Newsletter MPP-Adjusted Sponsor CPM & Flight Bundle Calculator": r"""
<div class="tw-wrap" data-tool="news-mpp">
  <div class="tw-presets">
    <span class="tw-plabel">Newsletter Presets:</span>
    <button type="button" class="tw-chip" data-p="b2b">14.5k B2B SaaS (52% Apple MPP)</button>
    <button type="button" class="tw-chip" data-p="small">3.2k Niche Founder List (Flat-Rate)</button>
    <button type="button" class="tw-chip" data-p="big">45k AI Engineering Daily</button>
  </div>
  <div class="tw-grid">
    <label>Active Subscribers<input id="subs" type="number" value="14500" step="500"></label>
    <label>Reported Open Rate (%)<input id="rop" type="number" value="48" min="5" max="95"></label>
    <label>Apple Mail (MPP) Share (%)<input id="mpp" type="number" value="52" min="0" max="90"></label>
    <label>Verified Sponsor CTR (%)<input id="ctr" type="number" value="3.4" step="0.2"></label>
    <label>Target Primary Slot CPM ($)<input id="cpm" type="number" value="65" step="5"></label>
    <label>Target Verified CPC ($)<input id="cpc" type="number" value="3.25" step="0.25"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>MPP-Transparent Sponsor Rate Card (1x / 4x / 8x Flights)</strong>
    <button type="button" class="tw-copy" id="copy">Copy Rate Card</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="news-mpp"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    b2b:{subs:14500,rop:48,mpp:52,ctr:3.4,cpm:65,cpc:3.25},
    small:{subs:3200,rop:54,mpp:45,ctr:4.2,cpm:80,cpc:3.50},
    big:{subs:45000,rop:44,mpp:58,ctr:2.8,cpm:55,cpc:3.00}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const subs=+$('subs').value||1, rop=(+$('rop').value||40)/100, mpp=(+$('mpp').value||50)/100,
          ctr=(+$('ctr').value||2)/100, cpm=+$('cpm').value||50, cpc=+$('cpc').value||3;
    const trueOpenRate = rop * (1 - mpp * 0.42);
    const trueOpens = Math.round(subs * trueOpenRate);
    const clicks = Math.round(trueOpens * ctr);
    const cpmPrice = Math.max(150, Math.round((trueOpens / 1000) * cpm / 10) * 10);
    const cpcPrice = Math.max(150, Math.round((clicks * cpc) / 10) * 10);
    const recSingle = Math.round((cpmPrice + cpcPrice) / 2 / 5) * 5;
    const f4 = Math.round(recSingle * 4 * 0.85);
    const f8 = Math.round(recSingle * 8 * 0.82);
    $('kpis').innerHTML = `
      <div class="tw-kpi"><span>MPP-Adjusted Human Opens</span><strong>${trueOpens.toLocaleString()} (${(trueOpenRate*100).toFixed(1)}%)</strong><em>vs ${Math.round(subs*rop).toLocaleString()} inflated raw opens</em></div>
      <div class="tw-kpi tw-ok"><span>Verified Sponsor Clicks</span><strong>~${clicks} clicks/send</strong><em>CPC valuation: $${cpcPrice} • Eff. CPC: $${(recSingle/Math.max(1,clicks)).toFixed(2)}</em></div>
      <div class="tw-kpi tw-ok"><span>Primary Slot Rate</span><strong>$${recSingle.toLocaleString()}/issue</strong><em>4-Flight (-15%): $${f4.toLocaleString()} • 8-Flight (-18%): $${f8.toLocaleString()}</em></div>`;
    $('bar').style.width = Math.min(100, trueOpenRate*100)+'%';
    $('out').textContent =
`NEWSLETTER DIRECT SPONSOR RATE CARD (${subs.toLocaleString()} Subscribers)
  Verified Transparency: ${(trueOpenRate*100).toFixed(1)}% MPP-adjusted human opens (~${trueOpens.toLocaleString()} readers) | ~${clicks} unique clicks/send
  • Single Primary Placement:       $${recSingle.toLocaleString()} (Eff. $${(recSingle/Math.max(1,clicks)).toFixed(2)} CPC)
  • 4-Issue Flight Bundle (-15%):   $${f4.toLocaleString()} ($${Math.round(f4/4)}/issue) — Recommended for recall
  • 8-Issue Quarterly Pack (-18%):  $${f8.toLocaleString()} ($${Math.round(f8/8)}/issue)
  • Footer Classified Slot:         $${Math.round(recSingle*0.35)}/issue`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Rate Card',1600);});
  calc();
})();
</script>""",

    # 21. GrowthDesk — Indie Podcast Baked-In vs. Dynamic Ad (DAI) Sponsorship Calculator
    "Indie Podcast Baked-In vs. Dynamic Ad (DAI) Sponsorship Calculator": r"""
<div class="tw-wrap" data-tool="podcast-dai">
  <div class="tw-presets">
    <span class="tw-plabel">Show Profiles:</span>
    <button type="button" class="tw-chip" data-p="b2b">B2B SaaS Show (6.5k New + 19k Back)</button>
    <button type="button" class="tw-chip" data-p="indie">Small Niche Show (2k New + 7k Back)</button>
    <button type="button" class="tw-chip" data-p="big">Scaling Tech Pod (18k New + 55k Back)</button>
  </div>
  <div class="tw-grid">
    <label>New Episode 30d IAB Downloads<input id="n30" type="number" value="6500" step="500"></label>
    <label>Monthly Back-Catalog Downloads<input id="back" type="number" value="19000" step="1000"></label>
    <label>Host-Read Mid-Roll CPM ($)<input id="mcpm" type="number" value="60" step="5"></label>
    <label>Pre-Roll CPM ($)<input id="pcpm" type="number" value="30" step="5"></label>
    <label>DAI Back-Catalog CPM ($)<input id="dcpm" type="number" value="28" step="2"></label>
    <label>Episodes / Month<input id="eps" type="number" value="4" min="1" max="12"></label>
    <label>YouTube Video Avg Views / Ep<input id="yt" type="number" value="2400" step="200"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>3-Episode Minimum &amp; 30-Day DAI Takeover Quote</strong>
    <button type="button" class="tw-copy" id="copy">Copy Podcast Quote</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="podcast-dai"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    b2b:{n30:6500,back:19000,mcpm:60,pcpm:30,dcpm:28,eps:4,yt:2400},
    indie:{n30:2000,back:7000,mcpm:55,pcpm:28,dcpm:24,eps:4,yt:800},
    big:{n30:18000,back:55000,mcpm:65,pcpm:32,dcpm:30,eps:4,yt:6000}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const n30=+$('n30').value||0, back=+$('back').value||0, mcpm=+$('mcpm').value||50,
          pcpm=+$('pcpm').value||25, dcpm=+$('dcpm').value||25, eps=+$('eps').value||4, yt=+$('yt').value||0;
    const perEpBaked = ((n30+yt)/1000)*(mcpm + pcpm);
    const arc3 = Math.max(400, Math.round(perEpBaked * 3 * 0.90 / 10) * 10);
    const daiMo = Math.round((back/1000)*dcpm);
    const fullMo = Math.round(perEpBaked * eps + daiMo);
    $('kpis').innerHTML = `
      <div class="tw-kpi"><span>Baked-In Value / Episode</span><strong>$${perEpBaked.toFixed(0)}</strong><em>Audio ${n30.toLocaleString()} + YT ${yt.toLocaleString()} views</em></div>
      <div class="tw-kpi tw-ok"><span>3-Episode Minimum Package</span><strong>$${arc3.toLocaleString()}</strong><em>10% multi-ep recall bundle</em></div>
      <div class="tw-kpi tw-ok"><span>30-Day DAI Back-Catalog</span><strong>+$${daiMo.toLocaleString()}/mo</strong><em>Resellable every 30 days (${back.toLocaleString()} dls)</em></div>
      <div class="tw-kpi tw-warn"><span>Full Monthly Inventory Cap</span><strong>$${fullMo.toLocaleString()}/mo</strong><em>${eps} eps baked-in + DAI takeover</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(12, (daiMo/Math.max(1,fullMo))*100))+'%';
    $('out').textContent =
`INDIE PODCAST SPONSORSHIP RATE CARD
  Audience: ${n30.toLocaleString()} 30-day IAB downloads/ep + ${yt.toLocaleString()} YouTube video views + ${back.toLocaleString()} monthly archive downloads
  • 3-Episode Host-Read Arc (Mid + Pre-Roll + Show Notes): $${arc3.toLocaleString()}
  • 30-Day Dynamic Ad (DAI) Back-Catalog Takeover:         $${daiMo.toLocaleString()}/month
  • Full Monthly Category Ownership (${eps} eps + DAI):        $${fullMo.toLocaleString()}/month`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Podcast Quote',1600);});
  calc();
})();
</script>""",

    # 22. GrowthDesk — Creator Dark-Social UTM & Vanity Redirect Attribution Builder
    "Creator Dark-Social UTM & Vanity Redirect Attribution Builder": r"""
<div class="tw-wrap" data-tool="dark-utm">
  <div class="tw-presets">
    <span class="tw-plabel">Channel Presets:</span>
    <button type="button" class="tw-chip" data-p="pod">Podcast Host Mid-Roll</button>
    <button type="button" class="tw-chip" data-p="li">LinkedIn PDF Carousel</button>
    <button type="button" class="tw-chip" data-p="news">Beehiiv Primary Slot</button>
  </div>
  <div class="tw-grid">
    <label>Sponsor Landing URL<input id="url" type="url" value="https://acmecloud.io/demo"></label>
    <label>Vanity Spoken Slug<input id="van" type="text" value="stacktalk"></label>
    <label>utm_source<input id="src" type="text" value="podcast"></label>
    <label>utm_medium<input id="med" type="text" value="host-midroll"></label>
    <label>utm_campaign<input id="cmp" type="text" value="q2-pipeline"></label>
    <label>utm_content<input id="cnt" type="text" value="ep-48-cto"></label>
    <label>Spoken Promo Code<input id="code" type="text" value="STACK20"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-out-head">
    <strong>Locked UTM Link, 301 Redirect Rule &amp; GA4 Filter</strong>
    <button type="button" class="tw-copy" id="copy">Copy Attribution Pack</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="dark-utm"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const clean=s=>String(s||'').trim().toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
  const presets={
    pod:{url:'https://acmecloud.io/demo',van:'stacktalk',src:'podcast',med:'host-midroll',cmp:'q2-pipeline',cnt:'ep-48-cto',code:'STACK20'},
    li:{url:'https://acmecloud.io/audit',van:'li-guide',src:'linkedin',med:'creator-carousel',cmp:'q2-b2b',cnt:'pdf-slide-9-cta',code:'LINKEDIN15'},
    news:{url:'https://acmecloud.io/trial',van:'aiweekly',src:'beehiiv-aiweekly',med:'primary-slot',cmp:'may-flight-2',cnt:'hero-cta-btn',code:'AIWEEKLY20'}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const rawUrl=$('url').value.trim(), van=clean($('van').value)||'show',
          src=clean($('src').value), med=clean($('med').value), cmp=clean($('cmp').value), cnt=clean($('cnt').value),
          code=($('code').value||'').toUpperCase().replace(/[^A-Z0-9]/g,'');
    let fullUrl = rawUrl, host = 'sponsor.com';
    try {
      const u = new URL(rawUrl); host = u.host;
      if(src) u.searchParams.set('utm_source', src);
      if(med) u.searchParams.set('utm_medium', med);
      if(cmp) u.searchParams.set('utm_campaign', cmp);
      if(cnt) u.searchParams.set('utm_content', cnt);
      fullUrl = u.toString();
    } catch(e){ fullUrl = 'Enter a valid https:// URL'; }
    $('kpis').innerHTML = `
      <div class="tw-kpi tw-ok"><span>Spoken Vanity URL</span><strong>${host}/${van}</strong><em>301 redirects to tagged UTM URL</em></div>
      <div class="tw-kpi"><span>Offline Promo Code</span><strong>${code||'NONE'}</strong><em>Captures Google-search dark social</em></div>
      <div class="tw-kpi tw-ok"><span>Case-Hygiene Check</span><strong>100% Lowercase</strong><em>Prevents GA4/HubSpot split rows</em></div>`;
    $('out').textContent =
`CLEAN UTM DESTINATION URL:
  ${fullUrl}

NETLIFY / CLOUDFLARE PAGES _redirects RULE:
  /${van}  ${fullUrl}  301!

NGINX 301 REDIRECT RULE:
  location = /${van} { return 301 ${fullUrl}; }

HOST READ SPOKEN CTA:
  "Go to ${host}/${van} and enter code ${code} at checkout."`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Attribution Pack',1600);});
  calc();
})();
</script>""",

    # Bonus 23. TradeEdge Quant — Crypto Position Size & Risk/Reward Calculator
    "Crypto Position Size & Risk/Reward Calculator": r"""
<div class="tw-wrap" data-tool="trade-pos">
  <div class="tw-presets">
    <span class="tw-plabel">Setup Presets:</span>
    <button type="button" class="tw-chip" data-p="btc">BTC Swing (1.5% Risk)</button>
    <button type="button" class="tw-chip" data-p="eth">ETH Breakout (2% Risk)</button>
    <button type="button" class="tw-chip" data-p="sol">SOL Tight Stop (1% Risk)</button>
  </div>
  <div class="tw-grid">
    <label>Account Equity ($)<input id="bal" type="number" value="10000" step="500"></label>
    <label>Max Risk per Trade (%)<input id="rsk" type="number" value="1.5" step="0.25" min="0.1" max="10"></label>
    <label>Entry Price ($)<input id="ent" type="number" value="95000" step="10"></label>
    <label>Stop-Loss Price ($)<input id="sl" type="number" value="92200" step="10"></label>
    <label>Take-Profit Price ($)<input id="tp" type="number" value="103500" step="10"></label>
    <label>Round-Trip Fee + Slippage (%)<input id="fee" type="number" value="0.12" step="0.02"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Order Ticket &amp; Risk Checklist (Educational Paper Research)</strong>
    <button type="button" class="tw-copy" id="copy">Copy Trade Ticket</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="trade-pos"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    btc:{bal:10000,rsk:1.5,ent:95000,sl:92200,tp:103500,fee:0.12},
    eth:{bal:10000,rsk:2.0,ent:3400,sl:3240,tp:3880,fee:0.12},
    sol:{bal:5000,rsk:1.0,ent:195,sl:184,tp:228,fee:0.15}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const bal=+$('bal').value||0, rsk=(+$('rsk').value||1)/100, ent=+$('ent').value||1,
          sl=+$('sl').value||0, tp=+$('tp').value||0, fee=(+$('fee').value||0)/100;
    const maxLoss = bal * rsk;
    const stopDist = Math.abs(ent - sl);
    const stopPct = (stopDist / ent) * 100;
    const qty = stopDist > 0 ? maxLoss / (stopDist + ent * fee) : 0;
    const notional = qty * ent;
    const lev = bal > 0 ? notional / bal : 0;
    const reward = Math.abs(tp - ent) * qty - notional * fee;
    const rr = maxLoss > 0 ? reward / maxLoss : 0;
    const winBe = rr > 0 ? (1 / (1 + rr)) * 100 : 100;
    $('kpis').innerHTML = `
      <div class="tw-kpi tw-warn"><span>Exact Position Size</span><strong>${qty.toFixed(4)} units</strong><em>Notional: $${notional.toLocaleString(undefined,{maximumFractionDigits:0})} (${lev.toFixed(2)}x lev)</em></div>
      <div class="tw-kpi"><span>Max Dollar Risk</span><strong>$${maxLoss.toFixed(2)}</strong><em>Stop distance: ${stopPct.toFixed(2)}%</em></div>
      <div class="tw-kpi ${rr>=2?'tw-ok':'tw-danger'}"><span>Net Risk : Reward</span><strong>1 : ${rr.toFixed(2)}</strong><em>Target +$${reward.toFixed(2)} • Min Win Rate ${winBe.toFixed(0)}%</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(10, (rr/4)*100))+'%';
    $('out').textContent =
`RISK-MANAGED ORDER PLAN (Educational / Paper Simulation Only)
  Direction: ${tp>=ent?'LONG':'SHORT'} | Entry: $${ent} | Stop: $${sl} (${stopPct.toFixed(2)}%) | Target: $${tp}
  Max Risk (${(rsk*100).toFixed(2)}% of $${bal.toLocaleString()}): $${maxLoss.toFixed(2)}
  Position Qty: ${qty.toFixed(5)} units ($${notional.toFixed(2)} notional, ${lev.toFixed(2)}x effective leverage)
  Net R:R (after ${(fee*100).toFixed(2)}% fees): 1 : ${rr.toFixed(2)} | Break-Even Win Rate: ${winBe.toFixed(1)}%`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Trade Ticket',1600);});
  calc();
})();
</script>""",
}

ALL_TOOLS: dict[str, str] = {**TOOLS_PART_1, **TOOLS_PART_2}


TOOL_WIDGET_CSS = """
.tw-wrap{display:flex;flex-direction:column;gap:1rem}
.tw-presets{display:flex;flex-wrap:wrap;align-items:center;gap:.45rem}
.tw-plabel{font-size:.78rem;font-weight:700;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.tw-chip{background:var(--surface-2);color:var(--ink);border:1px solid var(--border);border-radius:999px;padding:.35rem .75rem;font-size:.78rem;font-weight:600;cursor:pointer;transition:border-color .15s,background .15s}
.tw-chip:hover,.tw-chip:focus-visible{border-color:var(--accent);background:var(--accent-soft);color:var(--ink);outline:none}
.tw-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(195px,1fr));gap:.85rem}
.tw-grid label{display:flex;flex-direction:column;gap:.35rem;font-size:.8rem;font-weight:600;color:var(--muted)}
.tw-grid input,.tw-grid select,.tw-grid textarea{background:var(--bg);color:var(--ink);border:1px solid var(--border);border-radius:10px;padding:.6rem .75rem;font:inherit;font-size:.92rem;font-weight:500;width:100%}
.tw-grid input:focus,.tw-grid select:focus,.tw-grid textarea:focus{outline:2px solid var(--accent);outline-offset:1px;border-color:var(--accent)}
.tw-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(195px,1fr));gap:.8rem}
.tw-kpi{background:var(--surface-2);border:1px solid var(--border);border-radius:12px;padding:.95rem 1.05rem;display:flex;flex-direction:column;gap:.2rem}
.tw-kpi span{font-size:.73rem;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}
.tw-kpi strong{font-size:1.35rem;line-height:1.2;color:var(--ink)}
.tw-kpi em{font-style:normal;font-size:.78rem;color:var(--muted)}
.tw-kpi.tw-ok{border-color:rgba(16,185,129,.45)}.tw-kpi.tw-ok strong{color:#059669}
.tw-kpi.tw-warn{border-color:rgba(217,119,6,.45)}.tw-kpi.tw-warn strong{color:#d97706}
.tw-kpi.tw-danger{border-color:rgba(225,29,72,.45)}.tw-kpi.tw-danger strong{color:#e11d48}
[data-dark="true"] .tw-kpi.tw-ok strong{color:#34d399}
[data-dark="true"] .tw-kpi.tw-warn strong{color:#fbbf24}
[data-dark="true"] .tw-kpi.tw-danger strong{color:#fb7185}
.tw-bar-wrap{height:8px;background:var(--surface-2);border-radius:999px;overflow:hidden;border:1px solid var(--border)}
.tw-bar{height:100%;background:linear-gradient(90deg,var(--accent),var(--accent-2));border-radius:999px;transition:width .25s ease}
.tw-out-head{display:flex;align-items:center;justify-content:space-between;gap:.75rem;flex-wrap:wrap;margin-top:.25rem}
.tw-out-head strong{font-size:.86rem;color:var(--ink)}
.tw-copy{background:var(--accent);color:#fff;border:0;border-radius:8px;padding:.45rem .9rem;font-size:.8rem;font-weight:700;cursor:pointer}
.tw-copy:hover{background:var(--accent-2)}
.tw-out{margin:0;background:var(--bg);border:1px solid var(--border);border-radius:12px;padding:1rem;font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:.81rem;line-height:1.55;white-space:pre-wrap;overflow-x:auto;color:var(--ink)}
"""


def get_tool_widget_html(title: str) -> str | None:
    return ALL_TOOLS.get(title)


def wrap_standalone_tool_html(title: str, brand_slug: str, widget_html: str) -> str:
    b = BRANDS.get(brand_slug) or BRANDS["scope-guard"]
    is_dark = "true" if b["theme"].startswith("dark") else "false"
    return f"""<!DOCTYPE html>
<html lang="en" data-dark="{is_dark}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{html.escape(title)}</title>
<style>
:root{{--bg:{b['bg']};--surface:{b['surface']};--surface-2:{b['surface_2']};--ink:{b['ink']};--muted:{b['muted']};--border:{b['border']};--accent:{b['accent']};--accent-2:{b['accent_2']};--accent-soft:{b['accent_soft']}}}
*{{box-sizing:border-box}}body{{margin:0;padding:18px;background:var(--surface);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",Inter,sans-serif;line-height:1.5}}
{TOOL_WIDGET_CSS}
</style>
</head>
<body>
<!-- APEX50_INLINE_WIDGET_START -->
{widget_html.strip()}
<!-- APEX50_INLINE_WIDGET_END -->
</body>
</html>
"""
