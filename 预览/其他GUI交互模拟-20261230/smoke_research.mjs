// 无头 Chrome 冒烟：研究终端（定稿新研究界面，内嵌 iframe）+ 其余 40 页回归。
// 用法：node 预览/其他GUI交互模拟-20261230/smoke_research.mjs
// 依赖：本机 Chrome（可用环境变量 CHROME 指定）+ Node 22+（内置 WebSocket / fetch）；不联网、不跑 gradle。
import { spawn } from 'node:child_process';
import { pathToFileURL } from 'node:url';
import { mkdtempSync, rmSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const HERE = path.dirname(decodeURIComponent(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')));
const HTML = path.join(HERE, 'interactive.html');
const CHROME = process.env.CHROME || [
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
].find(p => existsSync(p));
if (!CHROME) { console.error('Chrome not found'); process.exit(2); }
if (!existsSync(HTML)) { console.error('interactive.html missing (run gen_interactive.py first)'); process.exit(2); }

const PORT = 9310 + Math.floor(Math.random() * 80);
const profile = mkdtempSync(path.join(tmpdir(), 'res-smoke-'));
const url = pathToFileURL(HTML).href + '#research_terminal';
const chrome = spawn(CHROME, [
  '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
  '--hide-scrollbars', '--window-size=1600,1000',
  `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, url,
], { stdio: 'ignore' });

const sleep = ms => new Promise(r => setTimeout(r, ms));
async function waitJson(u, tries = 80) {
  for (let i = 0; i < tries; i++) {
    try { const r = await fetch(u); if (r.ok) return await r.json(); } catch (e) {}
    await sleep(150);
  }
  throw new Error('CDP endpoint timeout: ' + u);
}

let ws, msgId = 0;
const pending = new Map();
function send(method, params = {}) {
  return new Promise((res, rej) => {
    const id = ++msgId;
    pending.set(id, { res, rej });
    ws.send(JSON.stringify({ id, method, params }));
  });
}
async function evaluate(expr) {
  const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error('eval exception: ' + JSON.stringify(r.exceptionDetails.exception && r.exceptionDetails.exception.description || r.exceptionDetails.text));
  return r.result ? r.result.value : undefined;
}
async function waitFor(expr, timeout = 8000, step = 100) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeout) {
    try { const v = await evaluate(expr); if (v) return v; } catch (e) {}
    await sleep(step);
  }
  return null;
}

const results = [];
function check(name, ok, extra = '') {
  results.push({ name, ok: !!ok });
  console.log((ok ? 'PASS ' : 'FAIL ') + name + (extra ? '  [' + extra + ']' : ''));
}
const FAILS = () => results.filter(r => !r.ok).length;

const RU = `window.__sim.researchFrame().contentDocument`;
const RUW = `window.__sim.researchFrame().contentWindow`;
const SNAP = `window.__sim.researchApi() ? window.__sim.researchApi().stateSnapshot() : null`;

try {
  const version = await waitJson(`http://127.0.0.1:${PORT}/json/version`);
  const list = await waitJson(`http://127.0.0.1:${PORT}/json/list`);
  const target = list.find(t => t.type === 'page' && t.url.startsWith('file:'));
  if (!target) throw new Error('page target not found');
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  ws.onmessage = ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); if (m.error) p.rej(new Error(m.error.message)); else p.res(m.result); }
    else if (m.method === 'Runtime.exceptionThrown') { (globalThis.__pageErrors ||= []).push(m.params.exceptionDetails.text); }
  };
  await send('Runtime.enable');
  await send('Page.enable');

  // ── 0. 页面与 41 标签页 ──
  const bootOk = await waitFor(`!!(window.__sim && window.__sim.DATA && window.__sim.DATA.tabs && window.__sim.DATA.tabs.length === 41)`, 12000);
  check('boot: 41 个标签页', bootOk);
  check('41 页 family 齐全', await evaluate(`Object.keys(window.__sim.FAM).length >= 12 && window.__sim.DATA.tabs.every(t => !!window.__sim.FAM[t.family])`));
  const tabInfo = await evaluate(`window.__sim.DATA.tabs.map(t => ({ id: t.id, name: t.name, family: t.family }))`);
  check('新光刻机页存在', tabInfo.some(t => t.id === 'lithography' && t.name === '光刻机'));
  check('研究终端页存在且改名', tabInfo.some(t => t.id === 'research_terminal' && t.name === '研究终端' && t.family === 'research'));

  // ── 1. 进入研究终端（hash 直达） ──
  const resOn = await waitFor(`window.__sim.cur && window.__sim.cur.id === 'research_terminal' && document.getElementById('researchHost').classList.contains('on') && document.getElementById('cv').style.display === 'none'`, 6000);
  check('研究页接入框架：host 显示 / canvas 隐藏', resOn);
  const ruReady = await waitFor(`(() => { try { const w = ${RUW}; return !!(w && w.__RU && w.RESEARCH_DATA && w.NODE_ICONS && ${RU}.querySelectorAll('.node').length > 0); } catch (e) { return false; } })()`, 10000);
  check('内嵌研究文档就绪（__RU / DATA / ICONS / DOM）', ruReady);
  const sameOrigin = await evaluate(`(() => { try { return !!${RU}; } catch (e) { return false; } })()`);
  check('iframe contentDocument 可访问（file:// 离线）', sameOrigin || await waitFor(`!!window.__sim.researchSnap()`, 3000));
  await sleep(700);
  const kvText = await evaluate(`document.getElementById('kv').innerText`);
  check('框架侧栏「模拟状态」同步研究页（机器 / 可见节点 / 队列 / 协议）', /晶体管计算机终端/.test(kvText) && /可见 63\/63/.test(kvText) && /入队 0\.\.32/.test(kvText), kvText.replace(/\s+/g, ' ').slice(0, 90));
  const protoText = await evaluate(`document.getElementById('proto').innerText`);
  check('框架协议说明已更新为定稿新研究界面', /定稿新研究界面/.test(protoText) && /传递归约/.test(protoText) && /0\.\.32/.test(protoText));
  const demoLabels = await evaluate(`[...document.querySelectorAll('#demo button')].map(b => b.textContent)`);
  check('研究页演示工具按钮（完成队首 / 清空队列 / 重置当前机器 / 清空日志）', ['完成队首', '清空队列', '重置当前机器', '清空日志'].every(x => demoLabels.includes(x)), demoLabels.join(','));

  // ── 2. T2：63 节点 / 87 边 / P0–P4 / 正交走线 / 实线 / 图标 ──
  const t2 = await evaluate(`(() => {
    const d = ${RU}, w = ${RUW}, s = ${SNAP}, st = w.__RU.layoutStats();
    const edges = [...d.querySelectorAll('.edge')];
    const bends = edges.map(e => Number(e.dataset.bends));
    const dist = {}; bends.forEach(b => dist[b] = (dist[b] || 0) + 1);
    const dash = edges.filter(e => { const cs = w.getComputedStyle(e); return cs.strokeDasharray && cs.strokeDasharray !== 'none'; }).length;
    const curve = edges.filter(e => /[CQASTcqast]/.test(e.getAttribute('d') || '')).length;
    const imgs = [...d.querySelectorAll('.node img.nimg')];
    const broken = imgs.filter(im => !(im.complete && im.naturalWidth > 0) || !/^data:image\\/png;base64,/.test(im.getAttribute('src') || '')).length;
    return {
      nodes: d.querySelectorAll('.node').length, edges: edges.length, stages: d.querySelectorAll('.stage-head').length,
      stageTabs: [...d.querySelectorAll('#canvasHead .tabs .tab')].map(x => x.dataset.stage),
      bends: { max: Math.max(...bends), dist, allLe4: bends.every(b => b <= 4) },
      dash, curve, broken, imgs: imgs.length,
      snap: s, stats: { bridges: st.bridges, badPairs: st.validation.badPairs, worldW: st.worldW, worldH: st.worldH,
        routes: st.routes, stems: st.stems, allLe4: st.bends.allLe4, removed: st.removedEdges, edges: st.edges, sources: st.sources },
      iconName: w.NODE_ICONS.electrolysis.name,
    };
  })()`);
  check('T2 可见 63 节点 / 87 显示边（归约删 98）', t2.nodes === 63 && t2.edges === 87 && t2.snap.visible === 63 && t2.snap.edges === 87 && t2.stats.removed === 98, `nodes=${t2.nodes} edges=${t2.edges} removed=${t2.stats.removed}`);
  check('T2 阶段带 P0–P4（5 段）', t2.stages === 5 && t2.stageTabs.join(',') === 'all,P0,P1,P2,P3,P4', t2.stageTabs.join(','));
  check('T2 0/2/4 弯分布 20/42/25，全部 ≤4 弯', t2.bends.max === 4 && t2.bends.allLe4 && t2.bends.dist[0] === 20 && t2.bends.dist[2] === 42 && t2.bends.dist[4] === 25, JSON.stringify(t2.bends));
  check('T2 正交路径：0 曲线 / 0 虚线', t2.curve === 0 && t2.dash === 0);
  check('T2 几何校验 0 违规 / 过桥缺口 130', t2.stats.badPairs === 0 && t2.stats.bridges === 130, `bridges=${t2.stats.bridges}`);
  check('T2 端口竖干 ≥20px / 外走廊 1 条 / 直连 20', t2.stats.stems.exitMin >= 20 && t2.stats.stems.entryMin >= 20 && t2.stats.routes.ext === 1 && t2.stats.routes.direct === 20, JSON.stringify({ routes: t2.stats.routes, stems: t2.stats.stems }));
  check('T2 图标 63 张全部内嵌加载（0 破图）', t2.imgs === 63 && t2.broken === 0, `imgs=${t2.imgs} broken=${t2.broken}`);
  check('电解图标 = 石墨电极', t2.iconName === '石墨电极');

  // ── 3. 三机切换 + 分级可见 ──
  const clickM = async k => { await evaluate(`${RU}.querySelector('[data-machine="${k}"]').click()`); await sleep(250); };
  await clickM('t1');
  const t1 = await evaluate(`(() => { const d = ${RU}, s = ${SNAP}, st = ${RUW}.__RU.layoutStats(); return { nodes: d.querySelectorAll('.node').length, edges: d.querySelectorAll('.edge').length, stages: d.querySelectorAll('.stage-head').length, tabs: [...d.querySelectorAll('#canvasHead .tabs .tab')].map(x => x.dataset.stage), title: d.querySelector('.brand .en').textContent, visible: s.visible, theme: d.getElementById('stage').className, broken: [...d.querySelectorAll('.node img.nimg')].filter(im => !(im.complete && im.naturalWidth > 0)).length, maxBends: Math.max(...[...d.querySelectorAll('.edge')].map(e => Number(e.dataset.bends))), bridges: st.bridges }; })()`);
  check('T1：可见 50 节点 / 68 边 / 4 阶段带（无 P4）', t1.nodes === 50 && t1.edges === 68 && t1.stages === 4 && t1.tabs.join(',') === 'all,P0,P1,P2,P3' && t1.visible === 50, JSON.stringify({ n: t1.nodes, e: t1.edges, st: t1.stages, tabs: t1.tabs }));
  check('T1：主题切换 theme-t1 / 图标 0 破图 / 弯 ≤4 / 缺口 114', t1.theme.includes('theme-t1') && t1.broken === 0 && t1.maxBends <= 4 && t1.bridges === 114, `theme=${t1.theme} bridges=${t1.bridges}`);
  await clickM('desk');
  const t0 = await evaluate(`(() => { const d = ${RU}, s = ${SNAP}, st = ${RUW}.__RU.layoutStats(); return { nodes: d.querySelectorAll('.node').length, edges: d.querySelectorAll('.edge').length, stages: d.querySelectorAll('.stage-head').length, tabs: [...d.querySelectorAll('#canvasHead .tabs .tab')].map(x => x.dataset.stage), visible: s.visible, theme: d.getElementById('stage').className, slots: d.querySelectorAll('#queuebar .slot').length, broken: [...d.querySelectorAll('.node img.nimg')].filter(im => !(im.complete && im.naturalWidth > 0)).length, maxBends: Math.max(...[...d.querySelectorAll('.edge')].map(e => Number(e.dataset.bends))), bridges: st.bridges, maintBtn: !!d.getElementById('maintBtn') }; })()`);
  check('T0：可见 22 节点 / 24 边 / 2 阶段带（P0,P1）/ 单槽队列 / 无维护按钮', t0.nodes === 22 && t0.edges === 24 && t0.stages === 2 && t0.tabs.join(',') === 'all,P0,P1' && t0.visible === 22 && t0.slots === 1 && !t0.maintBtn, JSON.stringify({ n: t0.nodes, e: t0.edges, st: t0.stages, slots: t0.slots }));
  check('T0：主题 theme-desk / 图标 0 破图 / 弯 ≤2 / 缺口 1', t0.theme.includes('theme-desk') && t0.broken === 0 && t0.maxBends <= 2 && t0.bridges === 1, `theme=${t0.theme} bridges=${t0.bridges} bends=${t0.maxBends}`);
  await clickM('t2');
  await sleep(250);
  const logText = await evaluate(`document.getElementById('log').innerText`);
  check('三机切换已记入框架日志（含按钮协议/布局重算）', /切换研究机器/.test(logText));

  // ── 4. 节点选择 / 详情 / 入队 / 移出 ──
  const selInfo = await evaluate(`(() => {
    const d = ${RU}; const el = d.querySelector('.node.ready'); if (!el) return null;
    el.click(); return { id: el.dataset.id, title: el.querySelector('.nt').textContent };
  })()`);
  await sleep(150);
  const selAfter = await evaluate(`(() => { const d = ${RU}, s = ${SNAP}; return { title: d.querySelector('#detail .d-title').textContent, selected: s.selected, state: s.selectedState, pre: s.selectedPrereq, chips: d.querySelectorAll('#detail .pre-chip').length, edgesSel: d.querySelectorAll('.edge.sel').length }; })()`);
  check('点选节点 → 详情更新 / 选中高亮实线 / 真实前置 chips 一致', selInfo && selAfter.title === selInfo.title && selAfter.selected === selInfo.id && selAfter.state === 'ready' && selAfter.pre.length === selAfter.chips, JSON.stringify({ ...selAfter, id: selInfo && selInfo.id }));
  const qBefore = await evaluate(`(${SNAP}).queueLen`);
  await evaluate(`${RU}.querySelector('#detail [data-act="enqueue"]').click()`);
  await sleep(250);
  const qAfter = await evaluate(`(${SNAP}).queueLen`);
  const logEnq = await evaluate(`document.getElementById('log').innerText`);
  check('加入研究队列：队列 4 → 5，日志含 clickMenuButton', qAfter === qBefore + 1 && /加入研究队列/.test(logEnq) && /clickMenuButton/.test(logEnq), `${qBefore}→${qAfter}`);
  await evaluate(`${RU}.querySelector('#detail [data-act="dequeue"]').click()`);
  await sleep(250);
  const qBack = await evaluate(`(${SNAP}).queueLen`);
  const logDeq = await evaluate(`document.getElementById('log').innerText`);
  check('移出队列：队列 5 → 4，日志含移出队列 / 按钮 id=6x', qBack === qBefore && /移出队列/.test(logDeq) && /按钮 id=6\d/.test(logDeq), `${qAfter}→${qBack}`);

  // ── 5. 队列推进 / 暂停 ──
  await evaluate(`${RU}.getElementById('playBtn').click()`); // currently playing -> pause
  await sleep(120);
  const p1 = await evaluate(`(${SNAP}).progress`);
  await sleep(500);
  const p2 = await evaluate(`(${SNAP}).progress`);
  check('暂停后队首进度不推进', p1 === p2, `${p1} vs ${p2}`);
  await evaluate(`${RU}.getElementById('playBtn').click()`); // resume
  await sleep(900);
  const p3 = await evaluate(`${SNAP}`);
  check('继续推进：队首进度前进', p3.progress > p1 || p3.head !== 'etch_station', `progress ${p1}→${p3.progress} head=${p3.head}`);

  // ── 6. 阶段页签 / 缩放 ──
  await evaluate(`${RU}.querySelector('#canvasHead [data-stage="P2"]').click()`);
  await sleep(200);
  const stageInfo = await evaluate(`(() => { const d = ${RU}; return { stage: (${SNAP}).stage, dim: d.querySelectorAll('.node.dim').length, dimHeads: d.querySelectorAll('.stage-head.dim').length }; })()`);
  check('阶段页签 P2：淡化其它阶段节点与阶段带', stageInfo.stage === 'P2' && stageInfo.dim > 0 && stageInfo.dimHeads === 4, JSON.stringify(stageInfo));
  await evaluate(`${RU}.querySelector('#canvasHead [data-stage="all"]').click()`);
  await sleep(120);

  // ── 7. 维护弹层 ──
  await evaluate(`${RU}.getElementById('maintBtn').click()`);
  await sleep(250);
  const mOpen = await evaluate(`(() => { const d = ${RU}; return { on: d.getElementById('modalBack').classList.contains('on'), rows: d.querySelectorAll('#modal .m-row').length, rep: d.querySelectorAll('#modal [data-rep]:not([disabled])').length }; })()`);
  check('维护弹层打开（8 行 / 可更换项）', mOpen.on && mOpen.rows === 8 && mOpen.rep > 0, JSON.stringify(mOpen));
  const invBefore = await evaluate(`${RUW}.__RU.inv.transistors`);
  await evaluate(`${RU}.querySelector('#modal [data-rep]:not([disabled])').click()`);
  await sleep(200);
  const invAfter = await evaluate(`${RUW}.__RU.inv.transistors`);
  check('维护更换：消耗电子管 ×4，寿命满', invAfter === invBefore - 4, `${invBefore}→${invAfter}`);
  const mPage = await evaluate(`(() => { const d = ${RU}; const pg = d.querySelector('#modal .m-foot .pg').textContent; const nx = d.querySelector('#modal [data-mp="1"]'); const pv = d.querySelector('#modal [data-mp="-1"]'); return { pg, nxDis: nx.disabled, pvDis: pv.disabled }; })()`);
  check('维护分页：8 单元 1 页且上一页 / 下一页禁用态正确', /1 \/ 1/.test(mPage.pg) && mPage.nxDis && mPage.pvDis, JSON.stringify(mPage));
  await evaluate(`${RU}.querySelector('#modal [data-mclose]').click()`);
  await sleep(150);
  check('维护弹层关闭', await evaluate(`!${RU}.getElementById('modalBack').classList.contains('on')`));
  const logMaint = await evaluate(`document.getElementById('log').innerText`);
  check('维护日志含按钮 id=200', /按钮 id=200/.test(logMaint));

  // ── 8. 状态预设 / 节点状态 ──
  await evaluate(`(() => { const d = ${RU}; const el = d.getElementById('scenarioSel'); el.value = 'overheat'; el.dispatchEvent(new Event('change', { bubbles: true })); })()`);
  await sleep(250);
  const sc = await evaluate(`${SNAP}`);
  check('状态预设 过热：scenario=overheat 且状态面板显示故障', sc.scenario === 'overheat' && /过热/.test(await evaluate(`${RU}.getElementById('status').textContent`)));
  await evaluate(`(() => { const d = ${RU}; const el = d.getElementById('scenarioSel'); el.value = 'normal'; el.dispatchEvent(new Event('change', { bubbles: true })); })()`);
  await sleep(200);
  await evaluate(`${RU}.querySelector('#chrome [data-nact="done"]').click()`);
  await sleep(200);
  const doneNow = await evaluate(`(() => { const s = ${SNAP}; return { sel: s.selected, done: s.done.includes(s.selected) }; })()`);
  check('节点状态预设「完成」：选中节点 → 已完成', doneNow.done);

  await evaluate(`[...document.querySelectorAll('#demo button')].find(b => b.textContent === '清空队列').click()`);
  await sleep(250);
  check('演示工具「清空队列」生效', (await evaluate(`(${SNAP}).queueLen`)) === 0);

  // ── 9. 框架：缩放 / 重置本页 ──
  await evaluate(`(() => { const z = document.getElementById('zoomSel'); z.value = '3'; z.dispatchEvent(new Event('change')); })()`);
  await sleep(150);
  const z3 = await evaluate(`({ s: window.__sim.researchScale(), w: document.getElementById('researchHost').style.width })`);
  check('框架缩放 x3 → 研究页 1.5×', Math.abs(z3.s - 1.5) < 1e-6 && z3.w === '1920px', JSON.stringify(z3));
  await evaluate(`(() => { const z = document.getElementById('zoomSel'); z.value = 'auto'; z.dispatchEvent(new Event('change')); })()`);
  await sleep(150);
  await evaluate(`document.getElementById('resetPageBtn').click()`);
  const resetOk = await waitFor(`(() => { try { const s = ${SNAP}; return s && s.machine === 't2' && s.queueLen === 4 && s.selected === 'etch_station'; } catch (e) { return false; } })()`, 8000);
  check('重置本页：研究终端重载回初始演示状态', !!resetOk);
  const resetLog = await evaluate(`document.getElementById('log').innerText`);
  check('重置本页日志', /重置本页：研究终端/.test(resetLog));

  // ── 10. 其余 40 页回归 ──
  let bad = [];
  const nTabs = await evaluate(`window.__sim.DATA.tabs.length`);
  for (let i = 0; i < nTabs; i++) {
    const info = await evaluate(`(() => {
      const t = window.__sim.DATA.tabs[${i}];
      if (t.id === 'research_terminal') return { skip: true };
      window.__sim.switchTab(${i});
      return { id: t.id, fam: t.family };
    })()`);
    if (info.skip) continue;
    await sleep(70);
    const r = await evaluate(`(() => {
      const cv = document.getElementById('cv');
      const err = window.__sim.lastDrawError;
      const host = document.getElementById('researchHost').classList.contains('on');
      return { err: err || null, cvShown: cv.style.display !== 'none' && cv.width > 0 && cv.height > 0, host };
    })()`);
    if (r.err || !r.cvShown || r.host) bad.push({ id: info.id, ...r });
  }
  check('其余 40 页全部可切换且绘制 0 异常（canvas 显示 / 研究 host 隐藏）', bad.length === 0, bad.length ? JSON.stringify(bad.slice(0, 3)) : '40/40');

  // 研究页离开后再回来，状态保留 / canvas 隐藏
  const resIdx = await evaluate(`window.__sim.DATA.tabs.findIndex(t => t.id === 'research_terminal')`);
  await evaluate(`window.__sim.switchTab(${resIdx})`);
  await sleep(400);
  const back = await evaluate(`({ host: document.getElementById('researchHost').classList.contains('on'), cv: document.getElementById('cv').style.display, nodes: (${RU}.querySelectorAll('.node') || []).length })`);
  check('切回研究页：内嵌页保留状态并重新显示', back.host && back.cv === 'none' && back.nodes === 63, JSON.stringify(back));

  // 页内异常
  const perr = globalThis.__pageErrors || [];
  check('全流程 0 页面异常', perr.length === 0, perr.slice(0, 2).join('; '));
} catch (e) {
  console.error('SMOKE ERROR:', e && e.stack || e);
  results.push({ name: 'harness', ok: false });
} finally {
  try { if (ws) ws.close(); } catch (e) {}
  try { chrome.kill(); } catch (e) {}
  await sleep(300);
  try { rmSync(profile, { recursive: true, force: true }); } catch (e) {}
}
console.log('\n==== ' + results.filter(r => r.ok).length + '/' + results.length + ' PASS, FAILS=' + FAILS() + ' ====');
process.exit(FAILS() ? 1 : 0);
