'use strict';
const byId = id => document.getElementById(id);
const data = JSON.parse(byId('dataset').textContent);
const number = n => n.toLocaleString('zh-CN');
const H = ['设备', '材料', '设计', '制造', '封测', '应用'];
let mode = 'disclosure';
let selectedPair = [4, 2];

function press(group, selected) {
  byId(group).querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b === selected));
}
function matrix() {
  const year = byId('matrix-year').value;
  const s = data.network[mode][year];
  byId('pair-note').textContent = `460 家企业 · ${s.pairs} 对关系`;
  const [i, j] = selectedPair;
  for (const b of byId('matrix').querySelectorAll('button')) {
    const u = +b.dataset.i, v = +b.dataset.j;
    const n = s.flows[u][v];
    b.className = 'tone' + [1, 4, 10, 20, 40, 65].filter(threshold => n >= threshold).length;
    b.textContent = n;
    b.setAttribute('aria-label', `${H[u]} → ${H[v]}　${n} 对`);
    b.setAttribute('aria-pressed', u === i && v === j);
  }
  byId('pair-focus').textContent = `${H[i]} → ${H[j]}　${s.flows[i][j]} 对`;
}
function showPair(b) {
  if (!b) return;
  selectedPair = [+b.dataset.i, +b.dataset.j];
  const current = byId('matrix').querySelector('[aria-pressed="true"]');
  if (current) current.setAttribute('aria-pressed', false);
  b.setAttribute('aria-pressed', true);
  byId('pair-focus').textContent = b.getAttribute('aria-label');
}
for (const event of ['click', 'focusin', 'pointerover']) {
  byId('matrix').addEventListener(event, e => showPair(e.target.closest('button')));
}
byId('matrix-year').onchange = matrix;
function setMode(value) {
  mode = value;
  byId('network-mode').value = mode;
  press('matrix-mode', document.querySelector(`[data-mode="${mode}"]`));
  matrix();
  network();
}
byId('matrix-mode').onclick = e => {
  if (e.target.dataset.mode) setMode(e.target.dataset.mode);
};
byId('network-mode').onchange = e => setMode(e.target.value);
function tab(name, scroll) {
  if (!['finance','network','io'].includes(name)) name = 'io';
  for (const key of ['finance', 'network', 'io']) byId(key + '-panel').hidden = key !== name;
  press('data-tabs', document.querySelector(`[data-tab="${name}"]`));
  if (scroll) byId('data').scrollIntoView();
}
byId('data-tabs').onclick = e => {
  const k = e.target.dataset.tab;
  if (!k) return;
  history.replaceState(null, '', k === 'io' ? '#data' : '#' + k);
  tab(k, false);
};
function hash() {
  const name = location.hash.slice(1);
  if (['data', 'network', 'finance'].includes(name)) tab(name, true);
}
window.addEventListener('hashchange', hash);
for (const link of document.querySelectorAll('.numbers a[href^="#"],.actions a[href="#data"]')) {
  link.addEventListener('click', e => {
    e.preventDefault();
    if (location.hash !== link.hash) history.pushState(null, '', link.hash);
    hash();
  });
}
function barRows(values, digits) {
  const hi = Math.max(...values.map(r => Math.abs(r[1])), 1e-12);
  return values.map(([label, val]) =>
    `<div class="bar-row"><span>${label}</span><div><i style="width:${Math.abs(val)/hi*100}%"></i></div><strong>${val.toFixed(digits)}</strong></div>`).join('');
}
byId('io-pick').onclick = e => {
  const key = e.target.dataset.key;
  if (!key) return;
  press('io-pick', e.target);
  byId('io-title').textContent = '15 个相关部门' + e.target.textContent;
  byId('io-bars').innerHTML = barRows(data.io.map(r => [r.year, r[key] / 1e8]), 2);
};
byId('io-year').onchange = e => {
  const {flows} = data.io.find(r => r.year === +e.target.value);
  byId('io-flows').querySelectorAll('td').forEach((cell, idx) => {
    cell.textContent = (flows[Math.floor(idx/3)][idx%3] / 1e8).toFixed(3);
  });
};
const definitions = {
  OperatingRevenue: '年度合并营业收入，按人民币亿元计。样本包含业务多元化的企业，营业收入涵盖其各项业务。',
  rd_intensity: '利润表研发费用除以营业收入。分子不包括资本化的研发投入。',
  leverage: '期末总负债除以期末总资产。',
  gross_margin: '营业收入减营业成本后，除以营业收入。',
  inventory_days_proxy: '期末存货除以年度营业成本，再乘以 365。该比率用于近似比较，不代表实际库存天数。'
};
function finance() {
  const h = byId('firm-group').value, key = byId('firm-metric').value;
  const years = data.finance.years.map(r => ({year:r.year, ...r.groups[h]}));
  byId('firm-title').textContent = byId('firm-metric').selectedOptions[0].textContent + '中位数';
  byId('firm-count').textContent = '样本 ' + years[0].size + ' 家';
  byId('firm-definition').textContent = definitions[key];
  byId('firm-bars').innerHTML = barRows(years.map(r => [r.year, r[key].median]), 2);
  byId('coverage').innerHTML = `<table><thead><tr><th>年度</th><th>指标有效</th><th>有营业收入</th><th>有产品记录</th></tr></thead>
    <tbody>${years.map(r=>`<tr><th scope="row">${r.year}</th><td>${r[key].n}</td><td>${r.OperatingRevenue.n}</td><td>${r.products}</td></tr>`).join('')}</tbody></table>`;
}
byId('firm-metric').onchange = byId('firm-group').onchange = finance;
function network() {
  const series = data.network[mode], union = series.union;
  const years = Object.keys(series).filter(k => k !== 'union');
  const max = Math.max(...years.map(y => series[y].pairs));
  byId('network-summary').textContent = `跨年并集有 ${number(union.pairs)} 对关系，覆盖 ${460-union.isolates} 家企业。另有 ${union.isolates} 家在样本内未观察到关系。`;
  byId('network-bars').innerHTML = years.map(y => `<button data-year="${y}" aria-label="${y} 年 ${series[y].pairs} 对，查看分环节矩阵">
    <b>${series[y].pairs}</b><i style="height:${series[y].pairs/max*72}%"></i><span>${y.slice(2)}</span></button>`).join('');
  byId('network-detail').textContent = '2010 至 2026 年（横轴显示年份末两位）。选择任一年份可查看上方矩阵。';
}
byId('network-bars').onclick = e => {
  const b = e.target.closest('button');
  if (!b) return;
  byId('matrix-year').value = b.dataset.year;
  matrix();
  byId('matrix-year').focus({preventScroll:true});
  byId('matrix-title').scrollIntoView({block:'start'});
};
finance();
network();
hash();
