// 本地验证用：CDP 驱动无头 Chrome，检查交互（3D / 造型 / 视角 / 贴图 / 拍板按钮），并给文档区截图。
// 用法： node verify.mjs
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const PAGE = join(HERE, '..', 'index.html');
const SHOTS = join(HERE, 'shots');
mkdirSync(SHOTS, { recursive: true });
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const PORT = 9341;
const prof = mkdtempSync(join(tmpdir(), 'uo-desk-cdp-'));

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
function check(name, cond, extra) {
  results.push((cond ? 'PASS  ' : 'FAIL  ') + name + (extra !== undefined ? '  [' + extra + ']' : ''));
  return cond;
}

const chrome = spawn(CHROME, [
  '--headless=new', '--remote-debugging-port=' + PORT, '--user-data-dir=' + prof,
  '--no-first-run', '--hide-scrollbars', '--force-device-scale-factor=1',
  '--window-size=1600,1000', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
  'about:blank'
], { stdio: 'ignore' });

let ws, msgId = 0;
const pending = new Map();
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++msgId;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
}
async function evaluate(expr) {
  const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error('evaluate failed: ' + JSON.stringify(r.exceptionDetails).slice(0, 300));
  return r.result ? r.result.value : undefined;
}
async function screenshot(name) {
  const r = await send('Page.captureScreenshot', { format: 'png' });
  writeFileSync(join(SHOTS, name + '.png'), Buffer.from(r.data, 'base64'));
}
async function scrollTo(id) {
  await evaluate(`(() => { const el = document.getElementById('${id}'); window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 46, behavior: 'instant' }); })()`);
  await sleep(450);
}

try {
  let target = null;
  for (let i = 0; i < 60 && !target; i++) {
    await sleep(250);
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      target = list.find((t) => t.type === 'page');
    } catch (e) { }
  }
  if (!target) throw new Error('devtools target not found');
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      const p = pending.get(m.id); pending.delete(m.id);
      m.error ? p.reject(new Error(JSON.stringify(m.error))) : p.resolve(m.result);
    }
  };
  await send('Page.enable');
  await send('Runtime.enable');
  const errors = [];
  ws.addEventListener('message', (ev) => {
    const m = JSON.parse(ev.data);
    if (m.method === 'Runtime.exceptionThrown') errors.push(JSON.stringify(m.params).slice(0, 300));
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errors.push('console.error: ' + JSON.stringify(m.params.args).slice(0, 300));
  });

  await send('Page.navigate', { url: fileURLToPath ? pathToFileURL(PAGE).href : '' });
  for (let i = 0; i < 80; i++) {
    await sleep(250);
    if (await evaluate('window.__ready === true').catch(() => false)) break;
  }
  await sleep(800);

  check('3D 就绪（window.__ready）', await evaluate('window.__ready === true'));
  check('无 JS 异常 / console.error', errors.length === 0, errors.slice(0, 2).join(' | '));
  check('贴图 9 张已载入 Three', await evaluate('window.__desk.getTexCount() === 9'), await evaluate('window.__desk.getTexCount()'));
  check('贴图卡片 9 张且 img 全部载入（16×16）', await evaluate(
    'document.querySelectorAll("#texSheet .texcard").length === 9 && Array.from(document.querySelectorAll("#texSheet img")).every(i => i.complete && i.naturalWidth === 16 && i.naturalHeight === 16)'));
  check('canvas 有尺寸', await evaluate('(() => { const c = document.getElementById("gl"); return c.width > 200 && c.height > 200; })()'),
    await evaluate('document.getElementById("gl").width + "x" + document.getElementById("gl").height'));
  check('默认（唯一）造型 A · 1 盒 16³', await evaluate('window.__desk.S.form === "A" && window.__desk.getDesk().children.length === 1'),
    await evaluate('window.__desk.S.form + " / " + window.__desk.getDesk().children.length'));
  check('形态按钮只有 A 且高亮', await evaluate('document.querySelectorAll("#formSeg button").length === 1 && document.querySelector("#formSeg button[data-form=A]").classList.contains("on")'));
  check('场景含 工坊 + 道具组', await evaluate('window.__desk.getScene().children.length >= 4'), await evaluate('window.__desk.getScene().children.length'));

  // 默认截图
  await screenshot('v_default');
  await scrollTo('s-tex'); await screenshot('v_tex');
  await evaluate('window.scrollTo(0, 0)'); await sleep(250);

  await sleep(100);

  // 视角
  await evaluate('document.querySelector("#viewSeg button[data-view=top]").click()');
  await sleep(250);
  check('俯视：el≈1.30', await evaluate('Math.abs(window.__desk.S.el - 1.30) < 0.01'), await evaluate('window.__desk.S.el'));
  await screenshot('v_top');
  await evaluate('document.querySelector("#viewSeg button[data-view=bottom]").click()');
  await sleep(250);
  check('底面：隐藏地面', await evaluate('window.__desk.getDiorama().visible === false'));
  check('底面：工作台组仍可见', await evaluate('window.__desk.getDesk().visible === true'));
  await screenshot('v_bottom');
  await evaluate('document.querySelector("#viewSeg button[data-view=persp]").click()');
  await sleep(250);
  check('透视：恢复可见', await evaluate('window.__desk.S.view === "persp"'));

  // 特写视角（台面 / 正面抽屉 / 侧面）
  await evaluate('document.querySelector("#viewSeg2 button[data-view=topdetail]").click()');
  await sleep(500);
  check('特写·台面：近景 + 隐藏地面 + 按钮高亮', await evaluate('window.__desk.S.view === "topdetail" && window.__desk.S.dist < 2.6 && window.__desk.getDiorama().visible === false && document.querySelector("#viewSeg2 button[data-view=topdetail]").classList.contains("on")'));
  await screenshot('v_topdetail');
  await evaluate('document.querySelector("#viewSeg2 button[data-view=frontdetail]").click()');
  await sleep(500);
  check('特写·正面抽屉', await evaluate('window.__desk.S.view === "frontdetail" && window.__desk.S.dist < 3.1'));
  await screenshot('v_frontdetail');
  await evaluate('document.querySelector("#viewSeg2 button[data-view=sidedetail]").click()');
  await sleep(500);
  check('特写·侧面', await evaluate('window.__desk.S.view === "sidedetail" && window.__desk.S.dist < 3.1'));
  await screenshot('v_sidedetail');
  await evaluate('document.querySelector("#viewSeg button[data-view=persp]").click()');
  await sleep(300);

  // 场景切换
  await evaluate('document.querySelector("#sceneSeg button[data-scene=plinth]").click()');
  await sleep(250);
  check('纯色展台：地面隐藏', await evaluate('window.__desk.getDiorama().visible === false'));
  await screenshot('v_plinth');
  await evaluate('document.querySelector("#sceneSeg button[data-scene=diorama]").click()');
  await sleep(150);

  // 拖拽 + 滚轮
  const az0 = await evaluate('window.__desk.S.az');
  const d0 = await evaluate('window.__desk.S.dist');
  await evaluate(`(() => {
    const c = document.getElementById('gl'); const r = c.getBoundingClientRect();
    const opt = (x, y) => ({ bubbles: true, pointerId: 7, pointerType: 'mouse', clientX: x, clientY: y, button: 0, buttons: 1 });
    c.dispatchEvent(new PointerEvent('pointerdown', opt(r.left + 300, r.top + 300)));
    c.dispatchEvent(new PointerEvent('pointermove', opt(r.left + 400, r.top + 330)));
    c.dispatchEvent(new PointerEvent('pointerup', Object.assign(opt(r.left + 400, r.top + 330), { buttons: 0 })));
    c.dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, deltaY: -240 }));
  })()`);
  await sleep(150);
  const az1 = await evaluate('window.__desk.S.az');
  const d1 = await evaluate('window.__desk.S.dist');
  check('拖拽改变方位角', Math.abs(az1 - az0) > 0.2, az0.toFixed(2) + ' -> ' + az1.toFixed(2));
  check('滚轮改变距离', Math.abs(d1 - d0) > 0.05, d0.toFixed(2) + ' -> ' + d1.toFixed(2));

  // 贴图放大 / 网格
  await scrollTo('s-tex');
  await evaluate('document.querySelector("#texSheet .texcard").click()');
  await sleep(150);
  check('点贴图卡片放大（.big）', await evaluate('document.querySelector("#texSheet .texcard").classList.contains("big")'));
  await evaluate('document.querySelector("#texSheet .texcard").click()');
  await evaluate('document.getElementById("texGridBtn").click()');
  check('像素网格开关', await evaluate('document.getElementById("texSheet").classList.contains("grid") && document.getElementById("texGridBtn").classList.contains("on")'));
  await screenshot('v_tex_grid');
  await evaluate('document.getElementById("texGridBtn").click()');

  // 各文档区截图
  for (const id of ['s-appear', 's-func', 's-recipe', 's-link', 's-impl', 's-q']) {
    await scrollTo(id);
    await screenshot('v_' + id);
  }

  // 拍板按钮 + 汇总
  await evaluate('document.querySelector(".opt[data-q=Q1][data-v=A]").click()');
  await evaluate('document.querySelector(".opt[data-q=Q2][data-v=A]").click()');
  await sleep(100);
  check('拍板按钮写入汇总', await evaluate('document.getElementById("vtext").textContent.includes("Q1=A") && document.getElementById("vtext").textContent.includes("Q2=A")'),
    await evaluate('document.getElementById("vtext").textContent'));
  await evaluate('document.getElementById("vclear").click()');
  await sleep(80);
  check('清空恢复默认提示', await evaluate('document.getElementById("vtext").textContent.includes("还没选")'));

  // 主题
  await evaluate('document.getElementById("themeToggle").click()');
  await sleep(120);
  check('主题切换 light', await evaluate('document.documentElement.dataset.theme === "light"'));
  await evaluate('window.scrollTo(0, 0)'); await sleep(200);
  await screenshot('v_light');
  await evaluate('document.getElementById("themeToggle").click()');

  // 移动端宽度
  await send('Emulation.setDeviceMetricsOverride', { width: 430, height: 900, deviceScaleFactor: 1, mobile: true });
  await sleep(400);
  check('窄屏无横向溢出', await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),
    await evaluate('document.documentElement.scrollWidth + " vs " + window.innerWidth'));
  await evaluate('window.scrollTo(0, 0)'); await sleep(200);
  await screenshot('v_mobile');
  await send('Emulation.clearDeviceMetricsOverride');

  check('无 JS 异常 / console.error（全程）', errors.length === 0, errors.slice(0, 3).join(' | '));
} catch (e) {
  results.push('ERROR ' + (e && e.stack || e));
} finally {
  console.log(results.join('\n'));
  const fails = results.filter((r) => !r.startsWith('PASS')).length;
  console.log('\n' + results.filter((r) => r.startsWith('PASS')).length + ' PASS / ' + fails + ' FAIL');
  try { ws && ws.close(); } catch (e) { }
  try { chrome.kill(); } catch (e) { }
  process.exit(fails ? 1 : 0);
}
