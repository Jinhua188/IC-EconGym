'use strict';
const $ = id => document.getElementById(id);
const meta = JSON.parse($('dataset').textContent);
const observer = document.body.dataset.page === 'observer';
const params = new URLSearchParams(location.search);
const seriesLabels = [
  '最终需求履约率（%）', '产出指数', '价格指数', '总需求服务率（%）',
  '累计财政支出比（%）', '累计私人投入比（%）', '增加值指数'
];
const sectorLabels = [
  '产出指数', '产能存量指数', '价格指数', '需求缺口比（%）', '积压比（%）', '有效 AI', '技术水平'
];
const definitions = [
  '当期最终交付量占当期外生最终需求的比例。',
  '当期总产出相对于该基期季度总产出的指数，基期为 100。',
  '各部门价格用基期季度产出加权，初始价格指数为 100。',
  '包括内部订单在内的当期销售请求中，已满足的比例。',
  '截至当期的累计财政支出除以基期单季总产出。',
  '累计私人投资、研发与 AI 支出除以基期单季总产出。',
  '按基期系数计算的当期增加值指数，基期为 100。'
];
const sectorDefinitions = [
  '当期产出除以本部门基期季度产出，再乘以 100。',
  '当期产能存量除以本部门基期季度产出，再乘以 100。临时冲击另行作用。',
  '各部门初始价格指数均为 100。',
  '未满足的销售请求占本部门基期季度产出的比例。',
  '留至下期的积压占本部门基期季度产出的比例。',
  '结合吸收能力计算的模型状态，无量纲。', '模型中的技术状态，初始值为 1。'
];
const names = {
  base:'任务默认配置', baseline:'基线', low_absorption:'低吸收能力', baseline_low_ai:'低 AI 基线',
  high_ai_low_absorption:'高 AI、低吸收',high_ai_high_absorption:'高 AI、高吸收',
  conventional_forecast:'传统预测',ai_independent_forecast:'独立 AI 预测',ai_shared_model_forecast:'共享 AI 预测',
  rd_without_ai_complement:'研发与 AI 无互补',moderate_ai_rd_complement:'中等研发互补',strong_ai_rd_complement:'强研发互补',
  proportional_allocation:'按比例分配',moderate_ai_allocation:'中等匹配精度',strong_ai_allocation:'高匹配精度',
  no_ai_demand_shock:'无需求冲击',moderate_ai_demand:'中等需求增长',high_ai_demand:'高需求增长',
  no_shock:'无冲击',short_lag:'短时滞',short_capacity_lag:'短扩产时滞',benchmark_lag:'基准时滞',long_capacity_lag:'长扩产时滞',
  high_absorption:'高吸收能力',balanced_ai_absorption:'均衡吸收',front_end_ai_low_absorption:'前端 AI、低吸收',
  mismatch_with_coordination:'错配与协同',independent_errors:'独立误差',diversified_models:'多样化模型',
  moderate_common_model:'中等模型共用',highly_homogeneous_models:'高度同质模型',
  low_precision:'低搜索精度',heterogeneous_procurement:'异质采购',moderate_ai_herding:'中等趋同',strong_ai_herding:'高度趋同',
  no_market_power:'无市场势力',balanced_ai:'均衡 AI',core_sector_ai_advantage:'核心部门 AI 优势',
  core_advantage_high_markup:'核心优势与高加价',no_policy:'无政策',manufacturing_target:'制造与封测优先',
  uniform:'均匀配置',output_scale:'产出规模加权',ai_gap:'AI 缺口加权',backward_linkage:'后向关联加权',
  linkage_stress_proxy:'关联与压力加权',ai_only:'仅 AI 支持',physical_only:'仅实体能力',coordinated_mix:'协同组合',
  low_audit:'低核验',no_contract:'无契约',low_verifiability:'低可核验性',medium_verifiability:'中等可核验性',
  high_verifiability:'高可核验性',inventory_only:'仅库存',edge_only:'仅关系修复',inventory_buffer_bias:'库存缓冲优先',
  joint_verification_bias:'联合核验优先',recovery_bias:'修复优先',balanced_adaptive:'动态均衡',
  capacity_only:'仅产能',ai_department_only:'仅 AI 工具',industry_department_only:'仅产业工具',
  science_department_only:'仅科技工具',fixed_uncoordinated_mix:'固定组合',structured_adaptive_mix:'结构化动态组合'
};
let bundle, timer, serial = 0;
const labels = observer ? sectorLabels : seriesLabels;
function select(id, value, fallback) {
  $(id).value = [...$(id).options].some(o => o.value === value) ? value : fallback;
}
function choices(id, options) {
  $(id).replaceChildren(...options.map(([value, label]) => new Option(label, value)));
}
choices('metric', labels.map((v,i) => [i, v]));
select('task',params.get('task'),'ic_r1');
select('year',params.get('year'),'2023');
select('allocation',params.get('case'),'proportional');
select('seed',params.get('seed'),'0');
select('metric',params.get('metric'),'0');
if (/^([0-9]|[12][0-9])$/.test(params.get('period'))) $('period').value = params.get('period');
function save() {
  const query = new URLSearchParams({
    task:bundle.task, year:bundle.year, case:bundle.case, arm:$('arm').value,
    seed:$('seed').value, period:$('period').value
  });
  const compare = observer ? params.get('compare') : $('compare').value;
  if (compare && Object.hasOwn(bundle.arms,compare)) query.set('compare',compare);
  $('other-view').href = (observer?'demo':'observer') + '.html?' + query;
  query.set('metric',$('metric').value);
  history.replaceState(null,'','?' + query);
}
const getRun = arm => bundle.arms[arm][+$('seed').value];
const path = (run, n) => bundle.series[run.paths[n]];
const current = () => getRun($('arm').value);
const control = () => getRun($('compare').value);
const format = (v, n=2) => v.toFixed(n).replace(/^-0\.00$/,'0.00');
function stop() {
  clearInterval(timer);
  timer = null;
  $('play').textContent = '播放';
}
function play() {
  if (timer) return stop();
  if (+$('period').value === meta.periods-1) $('period').value = 0;
  $('play').textContent = '暂停';
  timer = setInterval(() => {
    $('period').stepUp();
    draw();
    if (+$('period').value >= meta.periods-1) stop();
  }, 620);
}
function tiles(items) {
  $('tiles').innerHTML = items.map(([label,value])=>`<div><span>${label}</span><strong>${value}</strong></div>`).join('');
}
function drawSectors(t, metric) {
  const run = current(), unit = labels[metric].includes('%') ? '%' : '';
  const values = meta.sectors.map((_,i) => path(run,seriesLabels.length+metric*15+i)[t]);
  const max = Math.max(...values, metric < 3 ? 100 : 1e-9);
  $('node-bars').innerHTML = values.map((v,i) =>
    `<div class="node"><span><b>${String(i+1).padStart(2,'0')}</b>${meta.sectors[i]}</span><div><i style="width:${100*v/max}%"></i></div><strong>${format(v,metric>=5?4:2)}${unit}</strong></div>`).join('');
  tiles([['当期履约率',format(path(run,0)[t])+'%'],['当期产出指数',format(path(run,1)[t])],
         ['财政支出比',format(path(run,4)[t],3)+'%']]);
  $('unit').textContent = sectorDefinitions[metric] + ' 绿色为设计与关键投入，棕色为制造与封测，蓝色为系统与应用。';
}
const left = 56, right = 17;
function drawTrend(t, metric) {
  const a = current(), b = control();
  const first = path(a,metric), second = path(b,metric);
  const width = $('trend').clientWidth, height = $('trend').clientHeight;
  const low = Math.min(...first,...second), high = Math.max(...first,...second);
  const delta = high-low;
  const pad = Math.max(delta*.12, .00001, delta === 0 ? 1 : 0);
  const min = Math.max(0,low-pad), max = high+pad;
  const x = i => left + i*(width-left-right)/(meta.periods-1);
  const y = v => 17 + (max-v)*(height-48)/(max-min);
  const points = arr => arr.map((v,i)=>x(i)+','+y(v)).join(' ');
  const digits = delta===0 ? 2 : Math.max(2,Math.min(6,2-Math.floor(Math.log10(delta))));
  const same = first.every((v,i) => v===second[i]);
  const channels = [$('arm').value,$('compare').value];
  $('chart-title').innerHTML = channels.map(k=>`<span>${names[k]}</span>`).join('');
  const unit = labels[metric].includes('%') ? '%' : '';
  const label = `第 ${t+1} 期　${format(first[t], digits)}${unit} / ${format(second[t], digits)}${unit}${same?' · 两条曲线重合':''}`;
  $('tooltip').textContent = label;
  $('unit').textContent = definitions[metric];
  const guide = Array.from({length:5},(_,i) => {
    const v = min+(max-min)*i/4;
    const tick = format(v, Math.min(5,Math.max(0,1-Math.floor(Math.log10(max-min)))));
    return `<path d="M${left} ${y(v)}H${width-right}" stroke="#d7e4df"/><text x="${left-7}" y="${y(v)+4}" text-anchor="end">${tick}</text>`;
  }).join('');
  const axis = [0,4,9,14,19,24,29].map(i=>`<text x="${x(i)}" y="${height-7}" text-anchor="middle">${i+1}</text>`).join('');
  $('trend').innerHTML = `<svg role="img" aria-label="${labels[metric]}随模拟季度变化。${label}" width="100%" height="100%" font-size="11" font-family="Segoe UI, sans-serif" fill="#4a6560">
    ${guide}${axis}
    <path d="M${x(t)} 10V${height-25}" stroke="#647e79" stroke-dasharray="3 4"/>
    <polyline fill="none" stroke="#086753" stroke-width="2.8" stroke-linejoin="round" points="${points(first)}"/>
    <polyline fill="none" stroke="#be5928" stroke-width="2.4" stroke-dasharray="6 4" stroke-linejoin="round" points="${points(second)}"/>
    <circle cx="${x(t)}" cy="${y(first[t])}" r="5" fill="#086753" stroke="white" stroke-width="1.5"/>
    <circle cx="${x(t)}" cy="${y(second[t])}" r="4" fill="#be5928" stroke="white" stroke-width="1.5"/></svg>`;
  tiles([['全程履约率',format(a.fill,4)+'%'],['对照履约率',format(b.fill,4)+'%'],['差值（百分点）',format(a.fill-b.fill,4)]]);
}
function draw() {
  if (!bundle || $('scene').hidden) return;
  const t = +$('period').value, metric = +$('metric').value;
  $('quarter').value = `第 ${t+1} 期`;
  if (observer) drawSectors(t,metric); else drawTrend(t,metric);
  save();
}
function refresh() {
  stop();
  if (!observer) {
    const rows = Object.keys(bundle.arms).map(k=>{
      const run = getRun(k);
      return `<tr class="${k===$('arm').value?'focus':''}"><td><button data-arm="${k}" title="${k}">${names[k]}</button></td>
        <td>${format(run.fill,5)}</td><td>${format(Math.min(...path(run,0)),4)}</td><td>${format(path(run,4).at(-1),4)}</td>
        <td>${format(path(run,5).at(-1),4)}</td></tr>`;
    });
    $('results').innerHTML = `<table><thead><tr><th>模拟方案</th><th>全程履约率 %</th><th>最低单期履约率 %</th>
      <th>财政支出比 %</th><th>私人投入比 %</th></tr></thead><tbody>${rows.join('')}</tbody></table>
      <p class="fine">两项累计支出均以基期单季总产出为分母。均值视图中的最低履约率取平均曲线的最低值。</p>`;
  }
  draw();
}
async function load(initial=false) {
  stop();
  const id = ++serial;
  const task = $('task').value, year = $('year').value, allocation = $('allocation').value;
  const source = `replay/${task}-${year}-${allocation}.json`;
  $('scene').hidden = true;
  $('load').hidden = false;
  $('load').textContent = '正在读取轨迹…';
  try {
    const response = await fetch(source);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const next = await response.json();
    if (serial !== id) return;
    if (task!==next.task || year!==String(next.year) || allocation!==next.case) throw new Error('Replay mismatch');
    const keep = bundle?.task===task;
    bundle = next;
    const options = Object.keys(bundle.arms).map(k=>[k, names[k]]);
    for (const key of observer?['arm']:['arm','compare']) {
      const value = initial ? params.get(key) : keep ? $(key).value : null;
      choices(key, options);
      const baseline = options.find(([k])=>['baseline','no_shock','no_policy','balanced_ai','independent_errors','low_precision'].includes(k));
      select(key, value, key==='arm'?'base':(baseline || options[1])[0]);
    }
    $('question').textContent = meta.tasks[task].question;
    $('describe').textContent = `${year} 年表 · ${$('allocation').selectedOptions[0].textContent} · ${options.length} 个具名方案 · 15 部门与 1 个政府智能体`;
    $('config').href = `https://github.com/Jinhua188/IC-EconGym/blob/main/cfg_ic15/${task}.yaml`;
    $('load').hidden = true;
    $('scene').hidden = false;
    refresh();
  } catch (err) {
    if (serial !== id) return;
    $('scene').hidden = true;
    $('load').hidden = false;
    $('load').innerHTML = '暂时无法读取回放。请通过项目网站或本地 HTTP 服务访问。 <button class="text-link">重试</button>';
    $('load').querySelector('button').onclick=()=>load(initial);
    console.error(err);
  }
}
function download() {
  const arms = [...new Set(observer?[$('arm').value]:[$('arm').value,$('compare').value])];
  const header = ['task','io_year','import_case','arm','seed','overall_fill_pct','quarter',...seriesLabels];
  const rows = [observer ? [...header,'sector_id','sector',...sectorLabels.map(name=>'部门'+name)] : header];
  for (const arm of arms) {
    const run = getRun(arm);
    for (let t=0; t<meta.periods; t++) {
      const shared = [bundle.task,bundle.year,bundle.case,arm,+$('seed').value||'mean_1_10',run.fill,t+1,
                      ...seriesLabels.map((_,i)=>path(run,i)[t])];
      if (observer) meta.sectors.forEach((s,i) => rows.push([...shared,i+1,s,...sectorLabels.map(
        (_,j)=>path(run,seriesLabels.length+15*j+i)[t])]));
      else rows.push(shared);
    }
  }
  const csv = rows.map(r => r.map(v => '"' + String(v).replaceAll('"','""') + '"').join(',')).join('\r\n');
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob(['\uFEFF',csv], {type:'text/csv;charset=utf-8'}));
  a.download = `${bundle.task}_${bundle.year}_${bundle.case}_${observer?'sectors':'comparison'}.csv`;
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
for (const k of ['task','year','allocation']) $(k).onchange=()=>load();
for (const k of ['arm','seed','metric']) $(k).onchange=refresh;
if (!observer) {
  $('compare').onchange=refresh;
  $('results').onclick=e=>{
    if (!e.target.dataset.arm) return;
    $('arm').value=e.target.dataset.arm;
    refresh();
    $('arm').scrollIntoView({block:'center'});
  };
  $('trend').onclick=e=>{
    stop();
    const rect = $('trend').getBoundingClientRect();
    $('period').value = Math.round((e.clientX-rect.left-left)*(meta.periods-1)/(rect.width-left-right));
    draw();
  };
  new ResizeObserver(draw).observe($('trend'));
}
$('download').onclick=download;
$('period').oninput=()=>{ stop(); draw(); };
$('play').onclick=play;
document.addEventListener('visibilitychange',()=>{ if (document.hidden) stop(); });
load(true);
