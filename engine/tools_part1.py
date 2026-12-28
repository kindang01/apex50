"""
APEX-50 v4 Bespoke Interactive Browser Tool Widgets (Part 1 of 2):
  - ScopeGuard Studio (4 tools)
  - OpsFoundry (3 tools)
  - MakerMargin (5 tools)
Each widget uses semantic HTML, brand CSS custom properties (--surface, --surface-2, --accent, --ink, --muted, --border),
1-click realistic presets, live KPI cards, visual ratio bars, and copyable client clauses/recipes/exports.
"""

from __future__ import annotations

TOOLS_PART_1: dict[str, str] = {
    # 1. ScopeGuard — Kill Fee, Pause & Rush Surcharge Calculator
    "Freelance Kill Fee, Pause & Rush Surcharge Calculator": r"""
<div class="tw-wrap" data-tool="kill-fee">
  <div class="tw-presets">
    <span class="tw-plabel">Quick presets:</span>
    <button type="button" class="tw-chip" data-p="kill">Mid-Draft Cancel ($8k Web Build)</button>
    <button type="button" class="tw-chip" data-p="pause">21-Day Client Ghost ($5k Brand)</button>
    <button type="button" class="tw-chip" data-p="rush">48-Hour Rush Launch ($6k SaaS)</button>
  </div>
  <div class="tw-grid">
    <label>Scenario Mode
      <select id="mode">
        <option value="kill">Mid-Project Cancellation (Kill Fee)</option>
        <option value="pause">Client Stall / Dormancy (Pause Fee)</option>
        <option value="rush">Compressed Deadline (Rush Surcharge)</option>
      </select>
    </label>
    <label>Fixed Project Value ($)<input id="val" type="number" value="8000" min="100" step="100"></label>
    <label>Deposit Already Paid ($)<input id="dep" type="number" value="3200" min="0" step="100"></label>
    <label>Work Completed (%)<input id="pct" type="number" value="45" min="0" max="100"></label>
    <label>Phase Kill Multiplier (%)
      <select id="pmult">
        <option value="25">Kickoff / Discovery (25%)</option>
        <option value="40" selected>First Draft / Build (40%)</option>
        <option value="50">Revision / Pre-Launch (50%)</option>
      </select>
    </label>
    <label>Client Stall Days (>14d)<input id="stall" type="number" value="21" min="0" max="180"></label>
    <label>Standard Lead Time (Days)<input id="std" type="number" value="14" min="1"></label>
    <label>Requested Turnaround (Days)<input id="req" type="number" value="6" min="1"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Ready-to-Paste Client Clause &amp; Notice</strong>
    <button type="button" class="tw-copy" id="copy">Copy Clause</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root = document.querySelector('[data-tool="kill-fee"]'); if(!root) return;
  const $ = id => root.querySelector('#'+id);
  const presets = {
    kill: {mode:'kill',val:8000,dep:3200,pct:45,pmult:'40',stall:0,std:14,req:14},
    pause:{mode:'pause',val:5000,dep:2500,pct:30,pmult:'40',stall:28,std:14,req:14},
    rush: {mode:'rush',val:6000,dep:3000,pct:0,pmult:'25',stall:0,std:14,req:3}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>{ if($(k)) $(k).value=p[k]; }); calc();
  }));
  function calc(){
    const mode=$('mode').value, val=+$('val').value||0, dep=+$('dep').value||0,
          pct=Math.min(100,Math.max(0,+$('pct').value||0))/100, pmult=(+$('pmult').value||40)/100,
          stall=Math.max(0,+$('stall').value||0), std=Math.max(1,+$('std').value||1), req=Math.max(1,+$('req').value||1);
    let totalDue=0, label='', extra='', clause='';
    if(mode==='kill'){
      const earned = val*pct, rem = Math.max(0,val-earned), killRem = rem*pmult;
      totalDue = earned + killRem;
      const netNow = Math.max(0, totalDue - dep);
      label = 'Total Cancellation Payout';
      extra = `Earned $${earned.toFixed(0)} + Kill Fee $${killRem.toFixed(0)}`;
      clause = `CANCELLATION / KILL FEE NOTICE\nTotal Contract Value: $${val.toLocaleString()}\nWork Completed (${Math.round(pct*100)}%): $${earned.toFixed(2)}\nDisplaced Capacity Kill Fee (${Math.round(pmult*100)}% of remaining $${rem.toFixed(2)}): $${killRem.toFixed(2)}\nTotal Settlement Due: $${totalDue.toFixed(2)} | Less Deposit Paid: -$${dep.toFixed(2)}\nNET BALANCE DUE WITHIN 7 BUSINESS DAYS: $${netNow.toFixed(2)}\nUpon receipt, all completed work-in-progress files will be delivered.`;
      render(totalDue, netNow, (totalDue/(val||1))*100, label, extra, clause);
    } else if(mode==='pause'){
      const blocks = stall > 14 ? Math.ceil((stall-14)/30) : 0;
      const fee = val * 0.15 * blocks;
      const shift = stall * 2;
      totalDue = fee;
      label = 'Dormancy / Restart Fee';
      extra = `Schedule shifts +${shift} calendar days`;
      clause = `PROJECT PAUSE & RESTART NOTICE\nActive feedback has been dormant for ${stall} days (exceeding our 14-day feedback window).\nPer our Agreement, a ${blocks}x 30-day dormancy/re-onboarding fee (15% per block) of $${fee.toFixed(2)} applies to re-reserve studio capacity.\nRevised Delivery Timeline: Shifted by +${shift} days upon payment and consolidated feedback receipt.`;
      render(fee, fee, Math.min(100,(stall/60)*100), label, extra, clause);
    } else {
      const comp = (std - req) / std;
      const tier = req <= 2 ? 1.0 : (comp >= 0.5 ? 0.5 : (comp >= 0.25 ? 0.25 : 0));
      const sur = val * tier;
      totalDue = val + sur;
      label = `Rush Total (+${Math.round(tier*100)}% Surcharge)`;
      extra = `Compression ratio: ${Math.max(0,comp*100).toFixed(0)}% faster`;
      clause = `EXPEDITED / RUSH DELIVERY ADDENDUM\nStandard Lead Time: ${std} days -> Requested Turnaround: ${req} days (${Math.max(0,comp*100).toFixed(0)}% compression).\nRush Capacity Surcharge (+${Math.round(tier*100)}%): +$${sur.toFixed(2)}\nRevised Total Project Fee: $${totalDue.toFixed(2)} (Balance after $${dep.toFixed(0)} deposit: $${Math.max(0,totalDue-dep).toFixed(2)}).\nReply "APPROVED" to lock priority weekend/after-hours production.`;
      render(totalDue, sur, tier*100, label, extra, clause);
    }
  }
  function render(primary, secondary, barPct, label, extra, clause){
    const val=+$('val').value||1, dep=+$('dep').value||0;
    const netNow = Math.max(0, primary - dep);
    $('kpis').innerHTML = `
      <div class="tw-kpi"><span>${label}</span><strong>$${primary.toLocaleString(undefined,{maximumFractionDigits:2})}</strong><em>${extra}</em></div>
      <div class="tw-kpi tw-ok"><span>Net Due Now (After Deposit)</span><strong>$${netNow.toLocaleString(undefined,{maximumFractionDigits:2})}</strong><em>Deposit credited: $${dep.toLocaleString()}</em></div>
      <div class="tw-kpi tw-warn"><span>Share of Contract Protected</span><strong>${Math.min(200,(primary/val)*100).toFixed(1)}%</strong><em>Baseline contract: $${val.toLocaleString()}</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(5, barPct)) + '%';
    $('out').textContent = clause;
  }
  root.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Clause',1600);});
  calc();
})();
</script>""",

    # 2. ScopeGuard — Retainer Capacity, Rollover Cap & Overage Calculator
    "Retainer Capacity, Rollover Cap & Overage Calculator": r"""
<div class="tw-wrap" data-tool="retainer-cap">
  <div class="tw-presets">
    <span class="tw-plabel">Quick presets:</span>
    <button type="button" class="tw-chip" data-p="burn">Hot Burn Warning (Day 18 / 28h used)</button>
    <button type="button" class="tw-chip" data-p="roll">Under-Used Rollover Cap Check</button>
    <button type="button" class="tw-chip" data-p="over">Heavy Month-End Overage (+9h)</button>
  </div>
  <div class="tw-grid">
    <label>Standard Hourly Rate ($)<input id="rate" type="number" value="125" min="10"></label>
    <label>Reserved Monthly Hours<input id="res" type="number" value="30" min="1"></label>
    <label>Retainer Commitment Discount (%)<input id="disc" type="number" value="10" min="0" max="40"></label>
    <label>Overage Multiplier
      <select id="omult">
        <option value="1.25">1.25x Priority Overage</option>
        <option value="1.35" selected>1.35x Standard Protection</option>
        <option value="1.5">1.50x Urgent Crunch Rate</option>
      </select>
    </label>
    <label>Current Billing Day (1–30)<input id="day" type="number" value="18" min="1" max="30"></label>
    <label>Hours Consumed So Far<input id="used" type="number" value="24" min="0" step="0.5"></label>
    <label>Max Allowed Rollover Cap (%)<input id="rcap" type="number" value="15" min="0" max="100"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Ready-to-Send Client Burn / Overage Update</strong>
    <button type="button" class="tw-copy" id="copy">Copy Email</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="retainer-cap"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    burn:{rate:125,res:30,disc:10,omult:'1.35',day:18,used:24,rcap:15},
    roll:{rate:150,res:25,disc:10,omult:'1.25',day:30,used:16,rcap:20},
    over:{rate:110,res:20,disc:10,omult:'1.5',day:27,used:29,rcap:10}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const rate=+$('rate').value||0, res=Math.max(1,+$('res').value||1), disc=(+$('disc').value||0)/100,
          omult=+$('omult').value||1.35, day=Math.min(30,Math.max(1,+$('day').value||1)),
          used=Math.max(0,+$('used').value||0), rcap=(+$('rcap').value||0)/100;
    const monthly = res * rate * (1 - disc);
    const effRate = monthly / res;
    const overRate = rate * omult;
    const projHrs = (used / day) * 30;
    const projOverHrs = Math.max(0, projHrs - res);
    const actualOverHrs = Math.max(0, used - res);
    const overInv = (actualOverHrs || projOverHrs) * overRate;
    const unused = Math.max(0, res - used);
    const allowedRoll = Math.min(unused, res * rcap);
    const expired = Math.max(0, unused - allowedRoll);
    const burnWarn = projHrs > res * 0.85;
    $('kpis').innerHTML = `
      <div class="tw-kpi"><span>Monthly Retainer</span><strong>$${monthly.toLocaleString(undefined,{maximumFractionDigits:0})}</strong><em>Effective $${effRate.toFixed(2)}/hr</em></div>
      <div class="tw-kpi ${burnWarn?'tw-danger':'tw-ok'}"><span>Projected Month-End</span><strong>${projHrs.toFixed(1)}h / ${res}h</strong><em>${burnWarn?'⚠ Early Burn Warning (>85%)':'✓ Healthy Pace'}</em></div>
      <div class="tw-kpi tw-warn"><span>Overage Rate (${omult}x)</span><strong>$${overRate.toFixed(0)}/hr</strong><em>${actualOverHrs>0?`Current overage: +$${(actualOverHrs*overRate).toFixed(0)}`:`Projected extra: +$${overInv.toFixed(0)}`}</em></div>
      <div class="tw-kpi"><span>Rollover Cap (${Math.round(rcap*100)}%)</span><strong>${allowedRoll.toFixed(1)}h max</strong><em>${expired>0?`${expired.toFixed(1)}h expires end of cycle`:`Next-mo cap load: ${(res+allowedRoll).toFixed(1)}h`}</em></div>`;
    $('bar').style.width = Math.min(100,(used/res)*100)+'%';
    $('out').textContent = burnWarn
      ? `Subject: Retainer Capacity Update — Day ${day} (${used}h of ${res}h used)\n\nHi team,\n\nQuick pacing update: we have logged ${used}h of your ${res}h monthly retainer by Day ${day} (projecting ~${projHrs.toFixed(1)}h by month-end).\n\nPlease let me know which option you prefer for remaining requests this cycle:\n  1. Authorize overage hours at $${overRate.toFixed(0)}/hr (${omult}x priority rate) — est. +$${overInv.toFixed(0)}.\n  2. Re-prioritize the current backlog to stay strictly inside the remaining ${Math.max(0,res-used).toFixed(1)}h.\n  3. Queue lower-priority tasks for Day 1 of next month's fresh ${res}h cycle.\n\nReply with Option 1, 2, or 3 so we keep delivery smooth.`
      : `Subject: Monthly Retainer Summary — ${used}h / ${res}h Utilized\n\nHi team,\n\nWe are on a healthy pace at ${used}h of ${res}h used (${unused.toFixed(1)}h remaining).\nPer our retainer rollover policy (${Math.round(rcap*100)}% cap, valid 1 cycle), up to ${allowedRoll.toFixed(1)}h can carry into next month (next-cycle max load: ${(res+allowedRoll).toFixed(1)}h). Send any priority tickets before Day 28 to maximize this month's allocation!`;
  }
  root.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Email',1600);});
  calc();
})();
</script>""",

    # 3. ScopeGuard — 2026 1099 Quarterly Tax & S-Corp Breakeven Calculator
    "2026 1099 Quarterly Tax & S-Corp Breakeven Calculator": r"""
<div class="tw-wrap" data-tool="tax-1099">
  <div class="tw-presets">
    <span class="tw-plabel">2026 Scenarios:</span>
    <button type="button" class="tw-chip" data-p="solo90">$90k Solo Designer</button>
    <button type="button" class="tw-chip" data-p="dev150">$150k Freelance Dev (S-Corp Check)</button>
    <button type="button" class="tw-chip" data-p="con240">$240k Consultant (Above $184.5k Cap)</button>
  </div>
  <div class="tw-grid">
    <label>2026 Gross 1099 Revenue ($)<input id="gross" type="number" value="150000" step="1000"></label>
    <label>Business Deductions ($)<input id="ded" type="number" value="18000" step="500"></label>
    <label>Other W-2 Wages ($)<input id="w2" type="number" value="0" step="1000"></label>
    <label>Filing Status
      <select id="fs">
        <option value="single" selected>Single ($200k Add'l Med)</option>
        <option value="mfj">Married Filing Jointly ($250k)</option>
      </select>
    </label>
    <label>Eff. Federal Income Tax (%)<input id="fed" type="number" value="16" step="0.5"></label>
    <label>State Income Tax (%)<input id="st" type="number" value="5" step="0.5"></label>
    <label>Proposed S-Corp W-2 Salary ($)<input id="sal" type="number" value="72000" step="1000"></label>
    <label>Annual S-Corp Payroll + CPA Cost ($)<input id="adm" type="number" value="2400" step="100"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>2026 1040-ES Quarterly Voucher &amp; S-Corp Verdict</strong>
    <button type="button" class="tw-copy" id="copy">Copy Summary</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="tax-1099"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    solo90:{gross:90000,ded:12000,w2:0,fs:'single',fed:12,st:4.5,sal:52000,adm:2200},
    dev150:{gross:150000,ded:18000,w2:0,fs:'single',fed:16,st:5,sal:72000,adm:2400},
    con240:{gross:240000,ded:24000,w2:0,fs:'single',fed:21,st:6,sal:105000,adm:2800}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const SS_CAP = 184500; // Verified 2026 OASDI Wage Base
    const gross=+$('gross').value||0, ded=+$('ded').value||0, w2=+$('w2').value||0,
          fs=$('fs').value, fed=(+$('fed').value||0)/100, st=(+$('st').value||0)/100,
          sal=+$('sal').value||0, adm=+$('adm').value||0;
    const netC = Math.max(0, gross - ded);
    const seBase = netC * 0.9235;
    const ssTaxable = Math.max(0, Math.min(seBase, SS_CAP - w2));
    const addMedThresh = fs==='mfj' ? 250000 : 200000;
    const addMed = Math.max(0, (seBase + w2) - addMedThresh) * 0.009;
    const seTax = ssTaxable * 0.124 + seBase * 0.029 + addMed;
    const halfSE = seTax * 0.5;
    const taxableBase = Math.max(0, netC - halfSE);
    const fedTax = taxableBase * fed, stTax = taxableBase * st;
    const totalTax = seTax + fedTax + stTax;
    const qVoucher = totalTax / 4;
    const keepPct = netC > 0 ? ((netC - totalTax)/netC)*100 : 0;
    // S-Corp FICA comparison
    const scSal = Math.min(netC, Math.max(0, sal));
    const scSS = Math.min(scSal, Math.max(0, SS_CAP - w2));
    const scFica = scSS * 0.124 + scSal * 0.029 + Math.max(0, (scSal + w2) - addMedThresh) * 0.009;
    const scNetBenefit = (seTax - scFica) - adm;
    $('kpis').innerHTML = `
      <div class="tw-kpi tw-warn"><span>Quarterly 1040-ES Reserve</span><strong>$${qVoucher.toLocaleString(undefined,{maximumFractionDigits:0})}/qtr</strong><em>Set aside ${((totalTax/(gross||1))*100).toFixed(1)}% of every invoice</em></div>
      <div class="tw-kpi"><span>2026 Self-Employment Tax</span><strong>$${seTax.toLocaleString(undefined,{maximumFractionDigits:0})}</strong><em>1/2 SE Deduction: $${halfSE.toFixed(0)}</em></div>
      <div class="tw-kpi ${scNetBenefit>1500?'tw-ok':'tw-danger'}"><span>S-Corp Net Annual Savings</span><strong>${scNetBenefit>=0?'+':''}$${scNetBenefit.toLocaleString(undefined,{maximumFractionDigits:0})}/yr</strong><em>${scNetBenefit>1500?'✓ S-Corp Clears Breakeven':'✗ Stay Sole Prop / LLC for now'}</em></div>
      <div class="tw-kpi"><span>Estimated Take-Home</span><strong>$${(netC-totalTax).toLocaleString(undefined,{maximumFractionDigits:0})}</strong><em>${keepPct.toFixed(1)}% net keep rate</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(5, keepPct)) + '%';
    $('out').textContent =
`2026 CONTRACTOR TAX RESERVE PLAN (SS Cap: $184,500)
Schedule C Net Profit:     $${netC.toLocaleString()} (SE Base 92.35%: $${seBase.toLocaleString(undefined,{maximumFractionDigits:0})})
Self-Employment Tax:       $${seTax.toFixed(2)} (OASDI 12.4% on $${ssTaxable.toFixed(0)} + Medicare 2.9%)
Est. Federal + State Tax:  $${(fedTax+stTax).toFixed(2)}
Total Annual Tax Reserve:  $${totalTax.toFixed(2)} -> Quarterly Vouchers: $${qVoucher.toFixed(2)} (Apr 15, Jun 15, Sep 15, Jan 15)
--------------------------------------------------------
S-CORP BREAKEVEN CHECK (W-2 Salary $${scSal.toLocaleString()} / Distribution $${Math.max(0,netC-scSal).toLocaleString()}):
Gross Payroll Tax Savings: $${(seTax-scFica).toFixed(2)} - Admin/CPA $${adm.toFixed(0)} = ${scNetBenefit>=0?'+':''}$${scNetBenefit.toFixed(2)}/yr
Verdict: ${scNetBenefit>1500?'STRONG CANDIDATE — discuss Form 2553 with CPA.':'BELOW BREAKEVEN — payroll overhead eats savings.'}`;
  }
  root.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Summary',1600);});
  calc();
})();
</script>""",

    # 4. ScopeGuard — Subcontractor Markup vs. Margin & Bid Estimator
    "Subcontractor Markup vs. Margin & Bid Estimator": r"""
<div class="tw-wrap" data-tool="sub-margin">
  <div class="tw-presets">
    <span class="tw-plabel">Quick presets:</span>
    <button type="button" class="tw-chip" data-p="wl">White-Label Dev Sub ($6,500)</button>
    <button type="button" class="tw-chip" data-p="trade">Electrical Sub Bid ($14,000)</button>
    <button type="button" class="tw-chip" data-p="thin">Thin-Margin Trap Stress Test</button>
  </div>
  <div class="tw-grid">
    <label>Subcontractor Base Quote ($)<input id="sub" type="number" value="6500" step="100"></label>
    <label>Internal PM / QA Hours<input id="pmh" type="number" value="12" min="0" step="0.5"></label>
    <label>Internal Loaded Cost ($/hr)<input id="pmr" type="number" value="75" min="0"></label>
    <label>Company Overhead Load (%)<input id="ovh" type="number" value="12" min="0" max="50"></label>
    <label>Scope Contingency Buffer (%)<input id="cnt" type="number" value="8" min="0" max="30"></label>
    <label>Target True Gross Margin (%)<input id="tm" type="number" value="35" min="5" max="75"></label>
    <label>Sub Overrun Stress Test (%)<input id="ovr" type="number" value="15" min="0" max="50"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Bundled vs. Transparent Client Quote Breakdown</strong>
    <button type="button" class="tw-copy" id="copy">Copy Bid Breakdown</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="sub-margin"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    wl:{sub:6500,pmh:12,pmr:75,ovh:12,cnt:8,tm:35,ovr:15},
    trade:{sub:14000,pmh:16,pmr:85,ovh:15,cnt:10,tm:30,ovr:10},
    thin:{sub:10000,pmh:20,pmr:90,ovh:14,cnt:5,tm:20,ovr:20}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const sub=+$('sub').value||0, pmh=+$('pmh').value||0, pmr=+$('pmr').value||0,
          ovh=(+$('ovh').value||0)/100, cnt=(+$('cnt').value||0)/100,
          tm=Math.min(0.85,Math.max(0.01,(+$('tm').value||35)/100)), ovr=(+$('ovr').value||0)/100;
    const direct = sub + pmh*pmr;
    const breakeven = direct * (1+ovh) * (1+cnt);
    const markupFactor = 1 / (1 - tm);
    const bid = breakeven * markupFactor;
    const effMarkupPct = (markupFactor - 1) * 100;
    const netProfit = bid - breakeven;
    const stressedCost = (sub*(1+ovr) + pmh*pmr) * (1+ovh);
    const stressedProfit = bid - stressedCost;
    const stressedMargin = bid > 0 ? (stressedProfit/bid)*100 : 0;
    $('kpis').innerHTML = `
      <div class="tw-kpi tw-ok"><span>Required Client Bid</span><strong>$${bid.toLocaleString(undefined,{maximumFractionDigits:0})}</strong><em>Required markup on cost: +${effMarkupPct.toFixed(1)}%</em></div>
      <div class="tw-kpi"><span>True Net Profit</span><strong>$${netProfit.toLocaleString(undefined,{maximumFractionDigits:0})}</strong><em>Breakeven cost: $${breakeven.toLocaleString(undefined,{maximumFractionDigits:0})}</em></div>
      <div class="tw-kpi ${stressedMargin<15?'tw-danger':'tw-warn'}"><span>Stressed Margin (+${Math.round(ovr*100)}% Overrun)</span><strong>${stressedMargin.toFixed(1)}% ($${stressedProfit.toFixed(0)})</strong><em>${stressedMargin<15?'⚠ RED ALERT: Margin < 15%':'✓ Survives Overrun'}</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(5, tm*100)) + '%';
    $('out').textContent =
`OPTION A — BUNDLED WHITE-LABEL QUOTE (Recommended)
  Fixed Turnkey Delivery (incl. Architecture, QA & PM): $${bid.toFixed(2)}

OPTION B — TRANSPARENT PASS-THROUGH + COORDINATION
  Specialist Execution Pass-Through:                    $${sub.toFixed(2)}
  PM Oversight, QA Gate & Risk Coordination Fee:        $${(bid-sub).toFixed(2)}
  Total Client Bid:                                     $${bid.toFixed(2)}

INTERNAL AUDIT: Direct $${direct.toFixed(0)} | Breakeven $${breakeven.toFixed(0)} | True Margin ${(tm*100).toFixed(1)}% (requires ${effMarkupPct.toFixed(1)}% markup, NOT ${(tm*100).toFixed(0)}%!)`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Bid Breakdown',1600);});
  calc();
})();
</script>""",

    # 5. OpsFoundry — Field Tech Burdened Labor & Utilization Calculator
    "Field Tech Burdened Labor & Utilization Calculator": r"""
<div class="tw-wrap" data-tool="tech-labor">
  <div class="tw-presets">
    <span class="tw-plabel">Trade Presets:</span>
    <button type="button" class="tw-chip" data-p="hvac">Residential HVAC (6 Vans)</button>
    <button type="button" class="tw-chip" data-p="plumb">Service Plumbing (4 Vans)</button>
    <button type="button" class="tw-chip" data-p="bleed">High-Callback Bleed Audit</button>
  </div>
  <div class="tw-grid">
    <label>Tech Base Hourly Wage ($)<input id="wage" type="number" value="34" step="1"></label>
    <label>Payroll/Workers-Comp Burden (%)<input id="bur" type="number" value="28" step="1"></label>
    <label>Paid Hours / Week<input id="ph" type="number" value="40"></label>
    <label>Billable Hours / Week<input id="bh" type="number" value="28"></label>
    <label>Monthly Shop Overhead ($)<input id="ovh" type="number" value="28000" step="500"></label>
    <label>Active Service Techs<input id="techs" type="number" value="6" min="1"></label>
    <label>Target Gross Margin (%)<input id="gm" type="number" value="52" min="10" max="80"></label>
    <label>Monthly Callbacks (#)<input id="cbs" type="number" value="5" min="0"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Flat-Rate Pricebook Floor &amp; RPTD Target</strong>
    <button type="button" class="tw-copy" id="copy">Copy Pricebook Floor</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="tech-labor"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    hvac:{wage:34,bur:28,ph:40,bh:28,ovh:28000,techs:6,gm:52,cbs:4},
    plumb:{wage:38,bur:30,ph:40,bh:30,ovh:22000,techs:4,gm:55,cbs:3},
    bleed:{wage:32,bur:26,ph:40,bh:23,ovh:26000,techs:5,gm:50,cbs:14}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const wage=+$('wage').value||0, bur=(+$('bur').value||0)/100, ph=Math.max(1,+$('ph').value||40),
          bh=Math.max(1,+$('bh').value||28), ovh=+$('ovh').value||0, techs=Math.max(1,+$('techs').value||1),
          gm=Math.min(0.85,Math.max(0.1,(+$('gm').value||50)/100)), cbs=Math.max(0,+$('cbs').value||0);
    const loaded = wage * (1 + bur);
    const util = Math.min(1, bh / ph);
    const effLabor = loaded / util;
    const fleetBillMo = techs * bh * 4.33;
    const ovhPerHr = ovh / fleetBillMo;
    const breakevenHr = effLabor + ovhPerHr;
    const billableRate = breakevenHr / (1 - gm);
    const rptd = billableRate * (bh / 5);
    const jobsMo = fleetBillMo / 2;
    const cbRate = jobsMo > 0 ? (cbs / jobsMo) * 100 : 0;
    const cbLoss = cbs * (2 * breakevenHr + 28 + 185);
    $('kpis').innerHTML = `
      <div class="tw-kpi"><span>Break-Even Billable Cost</span><strong>$${breakevenHr.toFixed(2)}/hr</strong><em>Loaded $${loaded.toFixed(2)} ÷ ${(util*100).toFixed(0)}% util + $${ovhPerHr.toFixed(0)} ovh</em></div>
      <div class="tw-kpi tw-ok"><span>Flat-Rate Labor Price (${Math.round(gm*100)}% GM)</span><strong>$${billableRate.toFixed(0)}/hr</strong><em>2-hr task labor floor: $${(billableRate*2).toFixed(0)}</em></div>
      <div class="tw-kpi tw-warn"><span>Required RPTD / Tech</span><strong>$${rptd.toFixed(0)}/day</strong><em>Utilization: ${(util*100).toFixed(1)}% (Target 70–80%)</em></div>
      <div class="tw-kpi ${cbRate>3?'tw-danger':'tw-ok'}"><span>Monthly Callback Bleed</span><strong>-$${cbLoss.toLocaleString(undefined,{maximumFractionDigits:0})}</strong><em>Callback rate: ${cbRate.toFixed(1)}% ${cbRate>3?'⚠ >3% RED ALERT':'✓ Controlled'}</em></div>`;
    $('bar').style.width = Math.min(100, util*100)+'%';
    $('out').textContent =
`FLAT-RATE PRICEBOOK BENCHMARK (${techs} Techs | ${(util*100).toFixed(1)}% Billable Utilization)
Base Wage $${wage}/hr -> Loaded Wage $${loaded.toFixed(2)}/hr -> Productive Labor Cost $${effLabor.toFixed(2)}/hr
Shop Overhead per Billable Hour: $${ovhPerHr.toFixed(2)}/hr
TRUE BREAK-EVEN RATE:            $${breakevenHr.toFixed(2)}/hr
TARGET SELLING RATE (${Math.round(gm*100)}% GM):   $${billableRate.toFixed(2)}/hr | Daily RPTD Target: $${rptd.toFixed(0)}/tech/day
Callback Audit (${cbs}/mo, ${cbRate.toFixed(1)}%): Est. $${cbLoss.toFixed(0)}/mo lost in re-roll labor, fuel & displaced revenue.`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Pricebook Floor',1600);});
  calc();
})();
</script>""",

    # 6. OpsFoundry — Weighted Agency Hiring Scorecard & Paid Test Grader
    "Weighted Agency Hiring Scorecard & Paid Test Grader": r"""
<div class="tw-wrap" data-tool="hiring-score">
  <div class="tw-presets">
    <span class="tw-plabel">Role Presets:</span>
    <button type="button" class="tw-chip" data-p="am">Account Manager Finalist</button>
    <button type="button" class="tw-chip" data-p="veto">Charismatic Veto Trap (Score ≤2)</button>
    <button type="button" class="tw-chip" data-p="ops">Ops / Delivery Lead</button>
  </div>
  <div class="tw-grid">
    <label>Candidate Name<input id="cname" type="text" value="Jordan M. — Finalist A"></label>
    <label>Target Annual Salary ($)<input id="sal" type="number" value="72000" step="2000"></label>
    <label>Paid Test Project Budget ($)<input id="tbud" type="number" value="350" step="50"></label>
    <label>Ops Rigor (25% wt) [1–5]<input id="s1" type="number" value="4.5" min="1" max="5" step="0.5"></label>
    <label>Client EQ (25% wt) [1–5]<input id="s2" type="number" value="4.5" min="1" max="5" step="0.5"></label>
    <label>Paid Test Execution (25% wt) [1–5]<input id="s3" type="number" value="5" min="1" max="5" step="0.5"></label>
    <label>Proactive Solving (15% wt) [1–5]<input id="s4" type="number" value="4" min="1" max="5" step="0.5"></label>
    <label>Velocity &amp; QA (10% wt) [1–5]<input id="s5" type="number" value="4.5" min="1" max="5" step="0.5"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Panel Hiring Verdict &amp; Bad-Hire ROI Memo</strong>
    <button type="button" class="tw-copy" id="copy">Copy Scorecard</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="hiring-score"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    am:{cname:'Jordan M. — Account Manager',sal:72000,tbud:350,s1:4.5,s2:4.5,s3:5,s4:4,s5:4.5},
    veto:{cname:'Alex K. — Great Talker / Weak QA',sal:75000,tbud:350,s1:2,s2:5,s3:2.5,s4:4.5,s5:3},
    ops:{cname:'Sam T. — Delivery Lead',sal:85000,tbud:450,s1:5,s2:4,s3:4.5,s4:4,s5:4}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const name=$('cname').value||'Candidate', sal=+$('sal').value||0, tbud=Math.max(1,+$('tbud').value||1);
    const sc=[+$('s1').value||1,+$('s2').value||1,+$('s3').value||1,+$('s4').value||1,+$('s5').value||1];
    const w=[0.25,0.25,0.25,0.15,0.10];
    const weighted = sc.reduce((a,v,i)=>a+v*w[i],0);
    const minS = Math.min(...sc);
    const veto = minS <= 2;
    const verdict = (veto || weighted < 3.8) ? 'NO HIRE' : (weighted >= 4.5 ? 'STRONG HIRE' : 'CONDITIONAL DEEP-DIVE');
    const badCost = (sal * 1.25 / 12) * 4 + 3500;
    const roi = badCost / tbud;
    $('kpis').innerHTML = `
      <div class="tw-kpi ${verdict==='STRONG HIRE'?'tw-ok':(verdict==='NO HIRE'?'tw-danger':'tw-warn')}"><span>Final Decision</span><strong>${verdict}</strong><em>Weighted: ${weighted.toFixed(2)} / 5.00</em></div>
      <div class="tw-kpi ${veto?'tw-danger':'tw-ok'}"><span>Veto Floor Check (≤2.0)</span><strong>${veto?'⚠ VETO TRIGGERED':'✓ No Red Flags'}</strong><em>Lowest trait: ${minS.toFixed(1)} / 5</em></div>
      <div class="tw-kpi"><span>Paid Test Risk Protection</span><strong>${roi.toFixed(0)}x ROI</strong><em>Est. 4-mo bad-hire cost: $${badCost.toLocaleString(undefined,{maximumFractionDigits:0})}</em></div>`;
    $('bar').style.width = Math.min(100, (weighted/5)*100)+'%';
    $('out').textContent =
`AGENCY HIRING SCORECARD — ${name}
Weighted Score: ${weighted.toFixed(2)} / 5.00 | Verdict: ${verdict}
  - Ops Rigor (25%):        ${sc[0]}/5
  - Client EQ (25%):        ${sc[1]}/5
  - Paid Test Quality (25%):${sc[2]}/5
  - Problem Solving (15%):  ${sc[3]}/5
  - Velocity & QA (10%):    ${sc[4]}/5
${veto?'DISQUALIFIER: One or more core competencies scored <= 2.0. Do not override paid-test evidence with interview charm.':'NEXT STEP: Verify 2 past-manager references on deadline ownership before extending offer.'}`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Scorecard',1600);});
  calc();
})();
</script>""",

    # 7. OpsFoundry — Retainer Churn Risk & Revenue-at-Risk Scorer
    "Retainer Churn Risk & Revenue-at-Risk Scorer": r"""
<div class="tw-wrap" data-tool="churn-scorer">
  <div class="tw-presets">
    <span class="tw-plabel">Account Profiles:</span>
    <button type="button" class="tw-chip" data-p="crit">Silent Drift Crisis ($6,500/mo)</button>
    <button type="button" class="tw-chip" data-p="watch">Watch Account ($4,500/mo)</button>
    <button type="button" class="tw-chip" data-p="good">Expansion-Ready VIP ($8,000/mo)</button>
  </div>
  <div class="tw-grid">
    <label>Client Monthly Retainer ($)<input id="mrr" type="number" value="6500" step="250"></label>
    <label>Gross Margin (%)<input id="gm" type="number" value="58" min="5" max="95"></label>
    <label>Remaining Expected Months<input id="mos" type="number" value="9" min="1" max="36"></label>
    <label>Step-Down Maint. Option ($/mo)<input id="sd" type="number" value="2000" step="250"></label>
    <label>Exec Engagement (1=Red, 3=Green)<select id="d1"><option value="1" selected>1 — Sponsor Missing Calls</option><option value="2">2 — Occasional Check-Ins</option><option value="3">3 — Active Monthly Sponsor</option></select></label>
    <label>Approval Velocity<select id="d2"><option value="1" selected>1 — Stalled >7 Days</option><option value="2">2 — Slow 3–6 Days</option><option value="3">3 — Fast <48 Hours</option></select></label>
    <label>ROI Perception<select id="d3"><option value="1">1 — Questioning Value</option><option value="2" selected>2 — Neutral / Unclear</option><option value="3">3 — Quantified Wins</option></select></label>
    <label>Support Friction &amp; Champion<select id="d4"><option value="2">2 — Minor Friction / Stable</option><option value="4" selected>4 — Mixed (Watch)</option><option value="6">6 — Smooth + Strong Champion</option></select></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Matched COO Rescue Protocol (Next 7 Days)</strong>
    <button type="button" class="tw-copy" id="copy">Copy Rescue Plan</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="churn-scorer"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    crit:{mrr:6500,gm:58,mos:9,sd:2000,d1:'1',d2:'1',d3:'2',d4:'4'},
    watch:{mrr:4500,gm:60,mos:12,sd:1500,d1:'2',d2:'2',d3:'2',d4:'4'},
    good:{mrr:8000,gm:62,mos:12,sd:2500,d1:'3',d2:'3',d3:'3',d4:'6'}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const mrr=+$('mrr').value||0, gm=(+$('gm').value||55)/100, mos=+$('mos').value||6, sd=+$('sd').value||0;
    const score = (+$('d1').value) + (+$('d2').value) + (+$('d3').value) + (+$('d4').value);
    const band = score < 10 ? 'CRITICAL' : (score <= 11 ? 'WATCH / INTERVENE' : 'HEALTHY');
    const prob = score < 10 ? 0.70 : (score <= 11 ? 0.35 : 0.08);
    const mrrRisk = mrr * prob;
    const gpRisk = mrrRisk * gm * mos;
    const stepLtv = sd * 12;
    $('kpis').innerHTML = `
      <div class="tw-kpi ${score<10?'tw-danger':(score<=11?'tw-warn':'tw-ok')}"><span>Health Score (5–15)</span><strong>${score} / 15 — ${band}</strong><em>Est. churn probability: ${Math.round(prob*100)}%</em></div>
      <div class="tw-kpi tw-danger"><span>Expected MRR at Risk</span><strong>$${mrrRisk.toLocaleString(undefined,{maximumFractionDigits:0})}/mo</strong><em>Gross Profit exposed (${mos}m): $${gpRisk.toLocaleString(undefined,{maximumFractionDigits:0})}</em></div>
      <div class="tw-kpi tw-ok"><span>Step-Down Save Value</span><strong>$${stepLtv.toLocaleString()}/yr</strong><em>Keeps account warm vs full cancellation</em></div>`;
    $('bar').style.width = ((score/15)*100)+'%';
    const play = score < 10
      ? `CRITICAL PROTOCOL (<10/15):\n1. Founder/COO sends direct 15-min Executive Alignment invite within 24h (bypass task-level thread).\n2. Ship 1 visible high-ROI quick win inside 7 days to reset momentum.\n3. Prepare $${sd}/mo Step-Down Maintenance option ($${stepLtv.toLocaleString()}/yr retained LTV) if budget is frozen.`
      : (score <= 11
      ? `WATCH PROTOCOL (10–11/15):\n1. Send 3-minute ROI Proof Loom tying deliverables to pipeline/savings.\n2. Cut approval bottlenecks with a 48h auto-approve staging rule.\n3. Schedule early QBR 30 days ahead of renewal date.`
      : `EXPANSION PROTOCOL (12–15/15):\n1. Capture 2-sentence quantified testimonial & case study now.\n2. Pitch Phase-2 expansion retainer (+25–40%) during next QBR.`);
    $('out').textContent = `ACCOUNT CHURN DIAGNOSTIC | MRR: $${mrr.toLocaleString()} | Score: ${score}/15 (${band})\nExpected GP at Risk: $${gpRisk.toFixed(0)}\n\n${play}`;
  }
  root.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Rescue Plan',1600);});
  calc();
})();
</script>""",

    # 8. MakerMargin — Etsy True Profit & Offsite Ads Fee Calculator
    "Etsy True Profit & Offsite Ads Fee Calculator": r"""
<div class="tw-wrap" data-tool="etsy-profit">
  <div class="tw-presets">
    <span class="tw-plabel">Shop Scenarios:</span>
    <button type="button" class="tw-chip" data-p="candle">Handmade Candle ($34 + Free Ship)</button>
    <button type="button" class="tw-chip" data-p="jewel">Silver Ring ($68, >$10k Mandatory 12% Ads)</button>
    <button type="button" class="tw-chip" data-p="mug">Ceramic Mug ($28, Under $10k 15% Ads)</button>
  </div>
  <div class="tw-grid">
    <label>Listing Price ($)<input id="price" type="number" value="34" step="0.5"></label>
    <label>Buyer-Paid Shipping ($)<input id="bship" type="number" value="0" step="0.5"></label>
    <label>Your Actual Postage + Box ($)<input id="aship" type="number" value="5.60" step="0.1"></label>
    <label>Materials + Packaging ($)<input id="mat" type="number" value="6.80" step="0.1"></label>
    <label>Craft Minutes &amp; Hourly Wage ($)<input id="mins" type="number" value="18" min="0" placeholder="Minutes"></label>
    <label>Your Target Bench Wage ($/hr)<input id="wage" type="number" value="25" min="0"></label>
    <label>Buyer Sales Tax Est. (%)<input id="tax" type="number" value="7.5" step="0.5"></label>
    <label>Offsite Ads Tier
      <select id="oa">
        <option value="0">Opted Out (0%)</option>
        <option value="0.12" selected>Over $10k Mandatory (12%)</option>
        <option value="0.15">Under $10k Standard (15%)</option>
      </select>
    </label>
    <label>Target Net Margin (%)<input id="tm" type="number" value="30" min="5" max="70"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>2026 Etsy Fee Breakdown &amp; Safe Listing Price</strong>
    <button type="button" class="tw-copy" id="copy">Copy Pricing Sheet</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="etsy-profit"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    candle:{price:34,bship:0,aship:5.6,mat:6.8,mins:18,wage:25,tax:7.5,oa:'0.12',tm:30},
    jewel:{price:68,bship:4.95,aship:4.8,mat:14.5,mins:35,wage:32,tax:8,oa:'0.12',tm:32},
    mug:{price:28,bship:0,aship:6.2,mat:5.5,mins:22,wage:24,tax:7,oa:'0.15',tm:28}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const price=+$('price').value||0, bship=+$('bship').value||0, aship=+$('aship').value||0,
          mat=+$('mat').value||0, mins=+$('mins').value||0, wage=+$('wage').value||0,
          tax=(+$('tax').value||0)/100, oa=+$('oa').value||0, tm=(+$('tm').value||30)/100;
    const rev = price + bship;
    const labor = (mins / 60) * wage;
    const cogs = mat + labor + aship;
    const salesTaxAmt = rev * tax;
    const listFee = 0.20;
    const txFee = rev * 0.065;
    const payFee = (rev + salesTaxAmt) * 0.03 + 0.25;
    const orgFees = listFee + txFee + payFee;
    const oaFee = rev * oa;
    const orgProfit = rev - cogs - orgFees;
    const oaProfit = orgProfit - oaFee;
    const orgMargin = rev > 0 ? (orgProfit/rev)*100 : 0;
    const oaMargin = rev > 0 ? (oaProfit/rev)*100 : 0;
    const blendedFeeRate = 0.065 + 0.03*(1+tax) + oa*0.25; // ~25% orders attributed
    const recPrice = Math.max(0, (cogs + 0.45) / Math.max(0.15, 1 - blendedFeeRate - tm) - bship);
    $('kpis').innerHTML = `
      <div class="tw-kpi ${orgProfit>0?'tw-ok':'tw-danger'}"><span>Organic Order Net Profit</span><strong>$${orgProfit.toFixed(2)}</strong><em>${orgMargin.toFixed(1)}% margin (after $${labor.toFixed(2)} bench labor)</em></div>
      <div class="tw-kpi ${oaProfit>0?'tw-warn':'tw-danger'}"><span>Offsite Ads Order (${Math.round(oa*100)}%)</span><strong>$${oaProfit.toFixed(2)}</strong><em>${oaMargin.toFixed(1)}% margin ${oaProfit<0?'⚠ LOSING MONEY ON AD ORDERS!':''}</em></div>
      <div class="tw-kpi"><span>Total Etsy Fees (Organic / Ad)</span><strong>$${orgFees.toFixed(2)} / $${(orgFees+oaFee).toFixed(2)}</strong><em>Incl. 3%+$0.25 on $${salesTaxAmt.toFixed(2)} sales tax</em></div>
      <div class="tw-kpi tw-ok"><span>Target-Margin Price (${Math.round(tm*100)}%)</span><strong>$${recPrice.toFixed(2)}</strong><em>Buffers 25% blended Offsite Ads share</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(5, orgMargin))+'%';
    $('out').textContent =
`ETSY 2026 ORDER ECONOMICS — Listing $${price.toFixed(2)} + Buyer Shipping $${bship.toFixed(2)}
  Listing Fee: $0.20 | 6.5% Tx Fee: $${txFee.toFixed(2)} | Payment (3%+$0.25 incl. tax): $${payFee.toFixed(2)}
  Materials: $${mat.toFixed(2)} | Bench Labor (${mins}m @ $${wage}/hr): $${labor.toFixed(2)} | Postage: $${aship.toFixed(2)}
  -> Organic Net Profit:     $${orgProfit.toFixed(2)} (${orgMargin.toFixed(1)}%)
  -> Offsite Ads Net Profit: $${oaProfit.toFixed(2)} (${oaMargin.toFixed(1)}%) [Offsite Ad fee: $${oaFee.toFixed(2)}]
  -> RECOMMENDED PRICE FOR ${Math.round(tm*100)}% BLENDED MARGIN: $${recPrice.toFixed(2)}`;
  }
  root.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Pricing Sheet',1600);});
  calc();
})();
</script>""",

    # 9. MakerMargin — Candle & Soap Multi-Oil Batch & IFRA Cost Calculator
    "Candle & Soap Multi-Oil Batch & IFRA Cost Calculator": r"""
<div class="tw-wrap" data-tool="candle-batch">
  <div class="tw-presets">
    <span class="tw-plabel">Batch Presets:</span>
    <button type="button" class="tw-chip" data-p="soy">8 oz Soy Candle (24 Jars, 9% FO)</button>
    <button type="button" class="tw-chip" data-p="soap">Cold-Process Soap Loaf (12 Bars, 5% FO)</button>
    <button type="button" class="tw-chip" data-p="ifra">IFRA Over-Limit Warning Test</button>
  </div>
  <div class="tw-grid">
    <label>Net Fill Weight / Unit (oz)<input id="fill" type="number" value="8" step="0.5"></label>
    <label>Units in Batch (Jars/Bars)<input id="qty" type="number" value="24" min="1"></label>
    <label>Fragrance Load % (on Wax)<input id="fo" type="number" value="9" step="0.5" min="0" max="20"></label>
    <label>Wax/Base Cost ($ per lb)<input id="waxc" type="number" value="3.40" step="0.1"></label>
    <label>Oil 1 Share (%) &amp; $/16oz<input id="o1s" type="number" value="60" min="0" max="100"></label>
    <label>Oil 1 Bottle ($/16oz) &amp; IFRA Max %<input id="o1p" type="number" value="32" step="1"></label>
    <label>Oil 1 IFRA Max (%)<input id="o1i" type="number" value="12" step="0.5"></label>
    <label>Oil 2 Share (%) [Remainder=Oil 3]<input id="o2s" type="number" value="40" min="0" max="100"></label>
    <label>Oil 2 Bottle ($/16oz)<input id="o2p" type="number" value="38" step="1"></label>
    <label>Oil 2 IFRA Max (%)<input id="o2i" type="number" value="10" step="0.5"></label>
    <label>Jar + Wick + Label / Unit ($)<input id="pkg" type="number" value="2.85" step="0.05"></label>
    <label>Spill / Cure Waste (%)<input id="wst" type="number" value="5" min="0" max="30"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Exact Gram Pour Recipe &amp; IFRA Safety Audit</strong>
    <button type="button" class="tw-copy" id="copy">Copy Batch Sheet</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="candle-batch"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const OZ_G = 28.3495;
  const presets={
    soy:{fill:8,qty:24,fo:9,waxc:3.4,o1s:60,o1p:32,o1i:12,o2s:40,o2p:38,o2i:10,pkg:2.85,wst:5},
    soap:{fill:4.5,qty:12,fo:5,waxc:4.2,o1s:70,o1p:44,o1i:6,o2s:30,o2p:52,o2i:4.5,pkg:0.75,wst:8},
    ifra:{fill:9,qty:18,fo:11,waxc:3.6,o1s:80,o1p:36,o1i:6,o2s:20,o2p:40,o2i:10,pkg:3.1,wst:5}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const fillOz=+$('fill').value||0, qty=Math.max(1,+$('qty').value||1), foPct=(+$('fo').value||0)/100,
          waxLb=+$('waxc').value||0, o1s=Math.min(100,Math.max(0,+$('o1s').value||0))/100,
          o2s=Math.min(1-o1s,Math.max(0,+$('o2s').value||0)/100), o3s=Math.max(0,1-o1s-o2s),
          o1p=+$('o1p').value||0, o2p=+$('o2p').value||0, o1i=+$('o1i').value||100, o2i=+$('o2i').value||100,
          pkg=+$('pkg').value||0, wst=(+$('wst').value||0)/100;
    const totalFillG = fillOz * OZ_G * qty;
    const waxG = totalFillG / (1 + foPct);
    const foG = totalFillG - waxG;
    const o1G = foG * o1s, o2G = foG * o2s, o3G = foG * o3s;
    const o1PctFinished = (o1G / (totalFillG||1)) * 100;
    const o2PctFinished = (o2G / (totalFillG||1)) * 100;
    const ifraFail = (o1PctFinished > o1i) || (o2PctFinished > o2i);
    const waxCost = (waxG / 453.592) * waxLb;
    const foCost = (o1G/(16*OZ_G))*o1p + (o2G/(16*OZ_G))*o2p + (o3G/(16*OZ_G))*((o1p+o2p)/2);
    const batchCost = waxCost + foCost + qty * pkg;
    const goodUnits = Math.max(1, qty * (1 - wst));
    const unitCogs = batchCost / goodUnits;
    $('kpis').innerHTML = `
      <div class="tw-kpi"><span>Exact Wax / Base Weight</span><strong>${waxG.toFixed(0)} g (${(waxG/OZ_G).toFixed(1)} oz)</strong><em>True Wax = Total Fill ÷ (1 + ${(foPct*100).toFixed(1)}%)</em></div>
      <div class="tw-kpi"><span>Total Fragrance Blend</span><strong>${foG.toFixed(1)} g</strong><em>O1: ${o1G.toFixed(1)}g | O2: ${o2G.toFixed(1)}g${o3G>0.1?` | O3: ${o3G.toFixed(1)}g`:''}</em></div>
      <div class="tw-kpi ${ifraFail?'tw-danger':'tw-ok'}"><span>IFRA Compliance Check</span><strong>${ifraFail?'⚠ EXCEEDS IFRA CAP':'✓ SAFE WITHIN IFRA'}</strong><em>O1 ${o1PctFinished.toFixed(2)}%/${o1i}% • O2 ${o2PctFinished.toFixed(2)}%/${o2i}%</em></div>
      <div class="tw-kpi tw-ok"><span>True Unit COGS (After ${Math.round(wst*100)}% Waste)</span><strong>$${unitCogs.toFixed(2)}/unit</strong><em>Wholesale 2.3x: $${(unitCogs*2.3).toFixed(2)} • Retail 4.5x: $${(unitCogs*4.5).toFixed(2)}</em></div>`;
    $('bar').style.width = Math.min(100, (foPct*100/12)*100)+'%';
    $('out').textContent =
`BATCH POUR SHEET — ${qty} Units x ${fillOz} oz @ ${(foPct*100).toFixed(1)}% Fragrance Load
  Pure Wax / Base Oils:  ${waxG.toFixed(1)} g (${(waxG/453.592).toFixed(2)} lb) — $${waxCost.toFixed(2)}
  Oil 1 (${Math.round(o1s*100)}%):         ${o1G.toFixed(1)} g (${o1PctFinished.toFixed(2)}% finished vs ${o1i}% IFRA max)
  Oil 2 (${Math.round(o2s*100)}%):         ${o2G.toFixed(1)} g (${o2PctFinished.toFixed(2)}% finished vs ${o2i}% IFRA max)${o3G>0.1?`\n  Oil 3 (${Math.round(o3s*100)}%):         ${o3G.toFixed(1)} g`:''}
  Packaging (${qty}x):       $${(qty*pkg).toFixed(2)}
  TOTAL BATCH COST:      $${batchCost.toFixed(2)} -> True COGS: $${unitCogs.toFixed(2)}/sellable unit
  STATUS: ${ifraFail?'REDUCE FRAGRANCE LOAD OR OIL RATIO BEFORE POURING!':'COMPLIANT — ready for pouring pot.'}`;
  }
  root.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Batch Sheet',1600);});
  calc();
})();
</script>""",

    # 10. MakerMargin — Shopify POD Bundle & 2026 DDP Tariff Margin Tool
    "Shopify POD Bundle & 2026 DDP Tariff Margin Tool": r"""
<div class="tw-wrap" data-tool="shopify-pod">
  <div class="tw-presets">
    <span class="tw-plabel">POD Presets:</span>
    <button type="button" class="tw-chip" data-p="tee">Graphic Tee ($32 + Meta $16 CPA)</button>
    <button type="button" class="tw-chip" data-p="hood">Heavy Hoodie ($58 Cross-Border DDP)</button>
    <button type="button" class="tw-chip" data-p="mug">Ceramic Mug Bundle ($22)</button>
  </div>
  <div class="tw-grid">
    <label>Single Item Retail ($)<input id="ret" type="number" value="32" step="1"></label>
    <label>POD Blank + Print Cost ($)<input id="pod" type="number" value="10.80" step="0.2"></label>
    <label>1st Item Shipping ($)<input id="sh1" type="number" value="4.75" step="0.25"></label>
    <label>Add'l Item Shipping ($)<input id="sh2" type="number" value="2.10" step="0.1"></label>
    <label>Shopify Plan Gateway
      <select id="plan">
        <option value="0.029" selected>Basic (2.9% + $0.30)</option>
        <option value="0.027">Grow (2.7% + $0.30)</option>
        <option value="0.025">Advanced (2.5% + $0.30)</option>
      </select>
    </label>
    <label>Cross-Border Share (%)<input id="xbs" type="number" value="30" min="0" max="100"></label>
    <label>DDP Tariff + Handling (%)<input id="tar" type="number" value="14" min="0" max="60"></label>
    <label>2-Pack / 3-Pack Discount (%)<input id="bdisc" type="number" value="12" min="0" max="40"></label>
    <label>Paid Ad CPA ($ / Order)<input id="cpa" type="number" value="16" step="1"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>1-Pack vs. 2-Pack vs. 3-Pack Unit Economics</strong>
    <button type="button" class="tw-copy" id="copy">Copy Bundle Matrix</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="shopify-pod"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    tee:{ret:32,pod:10.8,sh1:4.75,sh2:2.1,plan:'0.029',xbs:30,tar:14,bdisc:12,cpa:16},
    hood:{ret:58,pod:22.5,sh1:7.99,sh2:3.25,plan:'0.029',xbs:45,tar:18,bdisc:10,cpa:24},
    mug:{ret:22,pod:6.4,sh1:5.5,sh2:2.2,plan:'0.027',xbs:20,tar:12,bdisc:15,cpa:12}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function tierCalc(n, disc){
    const ret=+$('ret').value||0, pod=+$('pod').value||0, sh1=+$('sh1').value||0, sh2=+$('sh2').value||0,
          plan=+$('plan').value||0.029, xbs=(+$('xbs').value||0)/100, tar=(+$('tar').value||0)/100, cpa=+$('cpa').value||0;
    const aov = ret * n * (1 - disc);
    const fulf = pod*n + sh1 + sh2*(n-1);
    const ddp = (pod*n) * xbs * tar;
    const gw = aov * plan + 0.30;
    const preAd = aov - fulf - ddp - gw;
    const postAd = preAd - cpa;
    return {n, aov, fulf, ddp, gw, preAd, postAd, maxCpa: preAd};
  }
  function calc(){
    const bd = (+$('bdisc').value||0)/100;
    const t1 = tierCalc(1, 0), t2 = tierCalc(2, bd), t3 = tierCalc(3, Math.min(0.45, bd*1.45));
    $('kpis').innerHTML = `
      <div class="tw-kpi ${t1.postAd>0?'tw-ok':'tw-danger'}"><span>1-Pack Post-Ad Net</span><strong>${t1.postAd>=0?'+':''}$${t1.postAd.toFixed(2)}</strong><em>Max safe CPA: $${t1.maxCpa.toFixed(2)}</em></div>
      <div class="tw-kpi ${t2.postAd>0?'tw-ok':'tw-warn'}"><span>2-Pack (-${Math.round(bd*100)}%) Post-Ad Net</span><strong>${t2.postAd>=0?'+':''}$${t2.postAd.toFixed(2)}</strong><em>AOV $${t2.aov.toFixed(2)} • Max CPA $${t2.maxCpa.toFixed(2)}</em></div>
      <div class="tw-kpi tw-ok"><span>3-Pack (-${Math.round(Math.min(0.45,bd*1.45)*100)}%) Post-Ad Net</span><strong>+$${t3.postAd.toFixed(2)}</strong><em>AOV $${t3.aov.toFixed(2)} • DDP drag $${t3.ddp.toFixed(2)}</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(8, (t2.preAd/(t2.aov||1))*100))+'%';
    $('out').textContent =
`SHOPIFY POD 2026 BUNDLE & DDP MATRIX (Ad CPA: $${(+$('cpa').value||0).toFixed(2)})
Tier   | AOV     | POD+Ship | DDP Duty | Gateway | Pre-Ad Profit | Post-Ad Net
1-Pack | $${t1.aov.toFixed(2).padEnd(6)} | $${t1.fulf.toFixed(2).padEnd(7)} | $${t1.ddp.toFixed(2).padEnd(7)} | $${t1.gw.toFixed(2).padEnd(6)} | $${t1.preAd.toFixed(2).padEnd(12)} | $${t1.postAd.toFixed(2)}
2-Pack | $${t2.aov.toFixed(2).padEnd(6)} | $${t2.fulf.toFixed(2).padEnd(7)} | $${t2.ddp.toFixed(2).padEnd(7)} | $${t2.gw.toFixed(2).padEnd(6)} | $${t2.preAd.toFixed(2).padEnd(12)} | $${t2.postAd.toFixed(2)}
3-Pack | $${t3.aov.toFixed(2).padEnd(6)} | $${t3.fulf.toFixed(2).padEnd(7)} | $${t3.ddp.toFixed(2).padEnd(7)} | $${t3.gw.toFixed(2).padEnd(6)} | $${t3.preAd.toFixed(2).padEnd(12)} | $${t3.postAd.toFixed(2)}
INSIGHT: Moving a buyer from 1-Pack to 2-Pack adds +$${(t2.postAd-t1.postAd).toFixed(2)} net profit on the exact same ad click.`;
  }
  root.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Bundle Matrix',1600);});
  calc();
})();
</script>""",

    # 11. MakerMargin — Amazon FBA 2026 Low-Inventory & 3PL Prep Calculator
    "Amazon FBA 2026 Low-Inventory & 3PL Prep Calculator": r"""
<div class="tw-wrap" data-tool="fba-2026">
  <div class="tw-presets">
    <span class="tw-plabel">2026 FNSKU Scenarios:</span>
    <button type="button" class="tw-chip" data-p="low">Low-Stock Penalty (<28d FNSKU)</button>
    <button type="button" class="tw-chip" data-p="q4">Q4 Peak Storage + 3PL Poly-Bag</button>
    <button type="button" class="tw-chip" data-p="safe">Optimal 50-Day Corridor SKU</button>
  </div>
  <div class="tw-grid">
    <label>Amazon Selling Price ($)<input id="sp" type="number" value="29.99" step="0.5"></label>
    <label>Landed COGS ($/unit)<input id="cogs" type="number" value="6.20" step="0.1"></label>
    <label>Referral Fee (%)<input id="ref" type="number" value="15" step="0.5"></label>
    <label>Base FBA Fulfillment ($)<input id="fba" type="number" value="4.15" step="0.05"></label>
    <label>3PL Prep Cost ($/unit)<input id="prep" type="number" value="0.95" step="0.05"></label>
    <label>Child-FNSKU Units on Hand<input id="stk" type="number" value="180" min="0"></label>
    <label>Daily FNSKU Sales Velocity<input id="vel" type="number" value="9" step="0.5" min="0.1"></label>
    <label>Unit Volume (cu ft)<input id="cuft" type="number" value="0.08" step="0.01"></label>
    <label>Season Storage Tier
      <select id="sea">
        <option value="0.78" selected>Jan–Sep ($0.78 / cu ft)</option>
        <option value="2.40">Oct–Dec Q4 ($2.40 / cu ft)</option>
      </select>
    </label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>2026 Child-FNSKU Corridor &amp; Restock Order Plan</strong>
    <button type="button" class="tw-copy" id="copy">Copy FBA Audit</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="fba-2026"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    low:{sp:29.99,cogs:6.2,ref:15,fba:4.15,prep:0.95,stk:180,vel:9,cuft:0.08,sea:'0.78'},
    q4:{sp:34.99,cogs:7.5,ref:15,fba:4.75,prep:1.35,stk:420,vel:10,cuft:0.14,sea:'2.40'},
    safe:{sp:27.99,cogs:5.4,ref:15,fba:3.85,prep:0.85,stk:450,vel:9,cuft:0.06,sea:'0.78'}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const sp=+$('sp').value||0, cogs=+$('cogs').value||0, ref=(+$('ref').value||15)/100,
          fba=+$('fba').value||0, prep=+$('prep').value||0, stk=+$('stk').value||0,
          vel=Math.max(0.1,+$('vel').value||1), cuft=+$('cuft').value||0.05, sea=+$('sea').value||0.78;
    const dos = stk / vel;
    const lowPen = dos < 14 ? 0.89 : (dos < 21 ? 0.63 : (dos < 28 ? 0.32 : 0));
    const agedPen = dos > 180 ? 0.45 : 0;
    const effFba = fba * 1.035 + lowPen; // 2026 3.5% logistics fuel surcharge + low-inv fee
    const refFee = sp * ref;
    const storUnit = cuft * sea * (dos / 30);
    const totalFees = refFee + effFba + prep + storUnit + agedPen;
    const netUnit = sp - cogs - totalFees;
    const roi = cogs > 0 ? (netUnit / (cogs + prep)) * 100 : 0;
    const restock55 = Math.max(0, Math.ceil(vel * 55 - stk));
    $('kpis').innerHTML = `
      <div class="tw-kpi ${dos<28||dos>180?'tw-danger':'tw-ok'}"><span>Child-FNSKU Days of Supply</span><strong>${dos.toFixed(0)} days</strong><em>${dos<28?`⚠ Low-Inv Penalty +$${lowPen.toFixed(2)}/unit`:(dos>180?'⚠ 181d Aged Risk':'✓ Safe 35–90d Corridor')}</em></div>
      <div class="tw-kpi ${netUnit>0?'tw-ok':'tw-danger'}"><span>2026 Net Unit Profit</span><strong>$${netUnit.toFixed(2)}</strong><em>ROI: ${roi.toFixed(0)}% • Margin: ${((netUnit/(sp||1))*100).toFixed(1)}%</em></div>
      <div class="tw-kpi tw-warn"><span>Effective FBA + 3PL Prep</span><strong>$${(effFba+prep).toFixed(2)}/u</strong><em>Incl. 3.5% fuel surcharge + $${prep.toFixed(2)} 3PL</em></div>
      <div class="tw-kpi"><span>Ideal 55-Day Restock Qty</span><strong>${restock55.toLocaleString()} units</strong><em>Avoids <28d penalty &amp; aged fees</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(5, (netUnit/(sp||1))*100))+'%';
    $('out').textContent =
`AMAZON FBA 2026 UNIT AUDIT — Price $${sp.toFixed(2)} | Stock ${stk} u (${dos.toFixed(1)} Days Supply)
  Referral (${Math.round(ref*100)}%): $${refFee.toFixed(2)} | FBA x 1.035 Fuel: $${(fba*1.035).toFixed(2)} | Low-Inv Fee: $${lowPen.toFixed(2)}
  3PL Prep (FNSKU/Poly): $${prep.toFixed(2)} | Storage: $${storUnit.toFixed(2)} | Landed COGS: $${cogs.toFixed(2)}
  -> NET PROFIT / UNIT: $${netUnit.toFixed(2)} (${((netUnit/(sp||1))*100).toFixed(1)}% margin, ${roi.toFixed(0)}% ROI)
  -> ACTION: Ship ${restock55} units via 3PL to restore the safe 35–90 day inventory corridor.`;
  }
  root.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy FBA Audit',1600);});
  calc();
})();
</script>""",

    # 12. MakerMargin — Handmade Holiday & BFCM Discount Break-Even Tool
    "Handmade Holiday & BFCM Discount Break-Even Tool": r"""
<div class="tw-wrap" data-tool="bfcm-maker">
  <div class="tw-presets">
    <span class="tw-plabel">Holiday Scenarios:</span>
    <button type="button" class="tw-chip" data-p="20off">20% Off Storewide ($48 Leather Wallet)</button>
    <button type="button" class="tw-chip" data-p="30trap">30% Off + Offsite Ads Burnout Trap</button>
    <button type="button" class="tw-chip" data-p="tier">Safe 10% Spend-Threshold Check</button>
  </div>
  <div class="tw-grid">
    <label>Regular Price ($)<input id="pr" type="number" value="48" step="1"></label>
    <label>Promo Discount (%)<input id="disc" type="number" value="20" min="0" max="60"></label>
    <label>Materials + Box + Shipping Subsidy ($)<input id="varc" type="number" value="15.50" step="0.5"></label>
    <label>Craft Minutes / Unit<input id="mins" type="number" value="25" min="1"></label>
    <label>Target Hourly Bench Wage ($)<input id="wage" type="number" value="24"></label>
    <label>Platform Fee % (Etsy 9.5% / Shopify 2.9%)<input id="fee" type="number" value="9.5" step="0.5"></label>
    <label>Add 12% Offsite Ads Stack?
      <select id="oa"><option value="0" selected>No (Organic Only)</option><option value="12">Yes (+12% Offsite Ads)</option></select>
    </label>
    <label>Baseline Monthly Orders<input id="ords" type="number" value="60" min="1"></label>
  </div>
  <div class="tw-kpis" id="kpis"></div>
  <div class="tw-bar-wrap"><div class="tw-bar" id="bar"></div></div>
  <div class="tw-out-head">
    <strong>Flat Coupon vs. Spend-Threshold Promo Verdict</strong>
    <button type="button" class="tw-copy" id="copy">Copy Promo Plan</button>
  </div>
  <pre class="tw-out" id="out"></pre>
</div>
<script>
(function(){
  const root=document.querySelector('[data-tool="bfcm-maker"]'); if(!root) return;
  const $=id=>root.querySelector('#'+id);
  const presets={
    '20off':{pr:48,disc:20,varc:15.5,mins:25,wage:24,fee:9.5,oa:'0',ords:60},
    '30trap':{pr:42,disc:30,varc:14,mins:30,wage:25,fee:9.5,oa:'12',ords:50},
    'tier':{pr:48,disc:10,varc:15.5,mins:25,wage:24,fee:9.5,oa:'0',ords:60}
  };
  root.querySelectorAll('.tw-chip').forEach(b=>b.addEventListener('click',()=>{
    const p=presets[b.dataset.p]; Object.keys(p).forEach(k=>$(k).value=p[k]); calc();
  }));
  function calc(){
    const pr=+$('pr').value||1, disc=(+$('disc').value||0)/100, varc=+$('varc').value||0,
          mins=+$('mins').value||1, wage=+$('wage').value||0,
          feeRate=((+$('fee').value||0)+(+$('oa').value||0))/100, ords=+$('ords').value||1;
    const labor = (mins/60)*wage;
    const baseNet = pr*(1-feeRate) - 0.45 - varc - labor;
    const salePr = pr*(1-disc);
    const saleNet = salePr*(1-feeRate) - 0.45 - varc - labor;
    const maxSafeDisc = Math.max(0, (1 - (varc + labor + 0.45) / (pr * Math.max(0.1, 1 - feeRate))) * 100);
    const reqLift = (saleNet > 0 && baseNet > 0) ? ((baseNet / saleNet) - 1) * 100 : 999;
    const extraOrds = (saleNet > 0 && baseNet > 0) ? Math.ceil(ords * (baseNet/saleNet - 1)) : 0;
    const extraHrs = (extraOrds * mins) / 60;
    // Compare with Spend $75 Save 10% (2-item cart)
    const tierCart = pr * 2 * 0.90;
    const tierProfit = tierCart*(1-feeRate) - 0.45 - (varc*1.75) - (labor*2);
    $('kpis').innerHTML = `
      <div class="tw-kpi ${saleNet>0?'tw-warn':'tw-danger'}"><span>Discounted Unit Profit</span><strong>$${saleNet.toFixed(2)}</strong><em>vs Full-Price $${baseNet.toFixed(2)} (after $${labor.toFixed(2)} labor)</em></div>
      <div class="tw-kpi ${reqLift>80?'tw-danger':'tw-warn'}"><span>Required Sales Lift to Break Even</span><strong>${saleNet<=0?'IMPOSSIBLE':'+'+reqLift.toFixed(0)+'%'}</strong><em>${saleNet<=0?'Losing money every order':'Needs +'+extraOrds+' orders (+'+extraHrs.toFixed(1)+'h studio labor)'}</em></div>
      <div class="tw-kpi tw-ok"><span>Max Safe Discount Ceiling</span><strong>${maxSafeDisc.toFixed(1)}%</strong><em>Above this wipes out your $${wage}/hr wage</em></div>
      <div class="tw-kpi tw-ok"><span>2-Item "10% Off" Cart Profit</span><strong>$${tierProfit.toFixed(2)}/cart</strong><em>Saves shipping &amp; protects bench rate</em></div>`;
    $('bar').style.width = Math.min(100, Math.max(5, (disc*100/Math.max(1,maxSafeDisc))*100))+'%';
    $('out').textContent =
`BFCM PROMO BREAK-EVEN AUDIT — Regular $${pr.toFixed(2)} -> Sale $${salePr.toFixed(2)} (-${Math.round(disc*100)}%)
  Full-Price Profit: $${baseNet.toFixed(2)} | Discounted Profit: $${saleNet.toFixed(2)}
  Max Safe Discount Ceiling: ${maxSafeDisc.toFixed(1)}%
  Required Sales Lift: ${saleNet<=0?'NEGATIVE MARGIN — DO NOT RUN!':`+${reqLift.toFixed(0)}% (+${extraOrds} extra units / +${extraHrs.toFixed(1)} extra craft hours)`}
  SMARTER ALTERNATIVE: Run "Spend $${(pr*1.6).toFixed(0)}+ Save 10%" -> Earns $${tierProfit.toFixed(2)} net profit per 2-item order without burning out your studio!`;
  }
  root.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',calc));
  $('copy').addEventListener('click',()=>{navigator.clipboard?.writeText($('out').textContent);$('copy').textContent='Copied ✓';setTimeout(()=>$('copy').textContent='Copy Promo Plan',1600);});
  calc();
})();
</script>""",
}
