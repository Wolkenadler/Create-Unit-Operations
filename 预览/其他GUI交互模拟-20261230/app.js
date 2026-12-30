'use strict';
/* ═══════════════════════════════════════════════════════════════════════
   其他 GUI 交互模拟 —— 核心框架 + 绘制原语
   （与 预览/终局奇观GUI-20261230-按钮图标/gen_interactive.py 同风格，
     全部坐标 / 配色 / 协议均取自 src/main/java 对应 Screen / Menu 源码）
   ═══════════════════════════════════════════════════════════════════════ */
let SCALE = 3;
let zoomMode = 'auto';   // auto / 2 / 3 / 4
let sfxOn = false;
let audioCtx = null;
const L = DATA.lang;
const ITEMS = DATA.items;
const IMGS = {};
const BASES = {};

let curTab = null;
const STATES = {};
let carried = null;      // {id, count}
let logs = [];
let mouse = { x: -100, y: -100, in: false };
let hoverSlot = null;
let hoverTip = null;
let dragSep = false;     // 分离模态滚动条拖动
let mouseDown = false;
let dragState = null;    // 原版拖放平分：{ button, defs: [slotDef], start }
let lastPickup = null;   // 双击收集：{ id, t }
let pressRect = null;    // 画布按钮按下态反馈 { x, y, w, h }
let _captureRects = false;
let _hitRectCapture = null;

const cv = document.getElementById('cv');
const ctx = cv.getContext('2d');
const tipEl = document.getElementById('tip');

// 通用颜色（与 MachinePanelScreen / ProcessStationScreen 同字面量）
const COL = {
  INK: '#0d1013', SCR_S: '#0d1013', SCR_T: '#1c2630', SCR_A: '#d9a441', SCR_G: '#4e9a5a',
  SCR_C: '#5fb3b8', HOT2: '#cf6230', HOT3: '#e8853f', HOT4: '#eea055', ALARM: '#b24a26',
  LASER_G: '#63c06c', CYAN_C: '#5fb3b8', CYAN_HI: '#8fd0d4',
  BRASS_D: '#75511e', BRASS_M: '#ad7c32', BRASS_L: '#d6a75c', BRASS_H: '#ecc883',
  COPPER_D: '#733d1e', COPPER_M: '#a75f38', COPPER_L: '#cf8353', COPPER_H: '#e6a87a',
  GBLUE_D: '#2a5873', GBLUE_M: '#417a98', GBLUE_K: '#6fa6c0', GBLUE_L: '#a8d2e2', GBLUE_H: '#cfe6ee',
  GRAPHITE_E: '#333b46', GRAPHITE_D: '#545f6c', GRAPHITE_M: '#687382', GRAPHITE_L: '#798695',
  GRAPHITE_H: '#8997a6', STEEL_M: '#8f9488', STEEL_L: '#a3a89b', STEEL_H: '#b2b6a8',
  LCHEM_L: '#a8ae5c', LCHEM_H: '#cfd486', QUARTZ_L: '#dcd5bd', WATER: '#3f76e4',
  CREAM_HI: '#eee7c9', INK_D: '#333b46', INK_SUB: '#545f6c', HIGHLIGHT: '#ffcc33',
  // MachinePanelScreen
  BORDER: '#4c5c6c', BORDER_HI: '#8997a6', PANEL_BG: '#18202a', PANEL_BG2: '#222d3a',
  TITLE_BG: '#2a3a4a', WELL: '#1c2630', CREAM: '#eee7c9', TEXT: '#d6dee6', SUB: '#8a97a3',
  GREEN: '#4e9a5a', GREEN_HI: '#63c06c', BLUE: '#4a86c8', BLUE_HI: '#8fd0d4',
  AMBER: '#d9a441', AMBER_HI: '#eea055', RED: '#b24a26', RED_HI: '#cf6230', COMP: '#c9c3aa',
};

function cl01(v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
function jr(x) { return Math.floor(x + 0.5); }
function ratio(v, mx) { return mx <= 0 ? 0 : cl01(v / mx); }
function fmt(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }

function fill(x, y, w, h, c) {
  if (w <= 0 || h <= 0) return;
  ctx.fillStyle = c;
  ctx.fillRect(x, y, w, h);
}
function border(x, y, w, h, c) {
  fill(x, y, w, 1, c); fill(x, y + h - 1, w, 1, c); fill(x, y, 1, h, c); fill(x + w - 1, y, 1, h, c);
}
function fillSpans(x, y, w, h, cut, c) {
  for (let i = 0; i < h; i++) {
    const k = Math.min(cut, Math.min(i, Math.min(h - 1 - i, Math.floor((w - 1) / 2))));
    const xa = x + k, xb = x + w - k;
    if (xb > xa) fill(xa, y + i, xb - xa, 1, c);
  }
}
function plate(x, y, w, h, fillC, out, hi, lo, cut) {
  fillSpans(x, y, w, h, cut, out);
  fillSpans(x + 1, y + 1, w - 2, h - 2, Math.max(0, cut - 1), lo);
  fillSpans(x + 1, y + 1, w - 2, h - 3, Math.max(0, cut - 1), hi);
  fillSpans(x + 2, y + 2, w - 4, h - 4, Math.max(0, cut - 2), fillC);
}

let _fontKey = '';
function setFont(scale, bold) {
  const px = Math.max(4, 8.6 * scale);
  const key = (bold ? 'b' : 'n') + px.toFixed(2);
  if (key !== _fontKey) {
    ctx.font = (bold ? 'bold ' : '') + px.toFixed(2) + 'px "Microsoft YaHei", sans-serif';
    _fontKey = key;
  }
}
function txtW(s, scale, bold) {
  setFont(scale, bold);
  return ctx.measureText(s).width;
}
function clipStr(s, maxW, scale, bold) {
  if (!s) return '';
  setFont(scale, bold);
  if (ctx.measureText(s).width <= maxW) return s;
  let str = s;
  while (str.length > 1 && ctx.measureText(str).width > maxW) str = str.slice(0, -1);
  return str;
}
/** 标准文本：x/y 左上角（y 为缩放后顶边）；align 0 左 / 1 中 / 2 右。scale 为 MC 字体缩放。 */
function txt(s, x, y, color, scale, align, bold, maxW) {
  if (s === null || s === undefined || s === '') return;
  s = String(s);
  scale = scale || 1;
  if (maxW) s = clipStr(s, maxW, scale, bold);
  setFont(scale, bold);
  ctx.fillStyle = color;
  ctx.textBaseline = 'top';
  ctx.textAlign = align === 1 ? 'center' : (align === 2 ? 'right' : 'left');
  ctx.fillText(s, x, y);
  ctx.textAlign = 'left';
}
/** ProcessStationScreen 口径：size 是「预览字号」，映射到 MC scale=clamp(size/9,0.5,1)。 */
function stTxt(s, x, y, color, size, align, bold, maxW) {
  const sc = clamp(size / 9, 0.5, 1.0);
  if (maxW) {
    const unMax = Math.max(1, maxW / sc);
    txt(clipStr(String(s || ''), unMax, sc, bold), x, y, color, sc, align, bold, 0);
  } else {
    txt(s, x, y, color, sc, align, bold, 0);
  }
}
function stTxtW(s, size, bold) {
  const sc = clamp(size / 9, 0.5, 1.0);
  return txtW(String(s), sc, bold);
}

/** MachinePanelScreen.drawBar（scale 默认 1.0，紧凑 0.75）。 */
function bar(x, y, w, h, frac, color, hi, label, right, scale) {
  scale = scale || 1;
  fill(x, y, w, h, COL.INK);
  fill(x + 1, y + 1, w - 2, h - 2, COL.PANEL_BG);
  const f = cl01(frac);
  const fw = Math.round((w - 2) * f);
  if (fw > 0) {
    fill(x + 1, y + 1, fw, h - 2, color);
    fill(x + 1, y + 1, fw, 1, hi);
  }
  const ty = y + Math.round((h - 9 * scale) / 2);
  if (label) {
    const maxW = Math.max(4, (w - 6) * (right ? 0.6 : 1.0));
    txt(clipStr(label, maxW, scale, false), x + 3, ty, COL.CREAM, scale, 0, false, 0);
  }
  if (right) {
    txt(String(right), x + w - 3, ty, COL.CREAM, scale, 2, false, 0);
  }
}

/** 嵌入式读数条（ProcessStationScreen.slimBar）。 */
function slimBar(x, y, w, h, label, right, frac, color, hi, showLabel) {
  fill(x, y, w, h, COL.INK);
  fill(x + 1, y + 1, w - 2, h - 2, COL.SCR_S);
  const f = cl01(frac);
  const fw = Math.round((w - 2) * f);
  if (fw > 0) {
    fill(x + 1, y + 1, fw, h - 2, color);
    fill(x + 1, y + 1, fw, 1, hi);
  }
  const ty = y + Math.floor((h - 5) / 2);
  const ls = label || '';
  if (showLabel && ls) stTxt(ls, x + 3, ty, COL.CREAM_HI, 5, 0, true);
  if (right) {
    if (!showLabel || !ls) {
      const sc = clamp(5 / 9, 0.5, 1);
      const tw = txtW(right, sc, true);
      stTxt(right, x + (w - tw) / 2, ty, COL.CREAM_HI, 5, 0, true);
    } else {
      stTxt(right, x + w - 3, ty, COL.CREAM_HI, 5, 2, false);
    }
  }
}

// ── 原版物品栏（176×96 独立框；与 ProcessStationScreen / MachinePanelScreen 逐像素同款）──
function vanillaSlot(x, y) {
  fill(x, y, 18, 18, '#8b8b8b');
  fill(x, y, 18, 1, '#373737'); fill(x, y, 1, 18, '#373737');
  fill(x + 1, y + 17, 17, 1, '#ffffff'); fill(x + 17, y + 1, 1, 17, '#ffffff');
}
function drawVanillaInv(x, y) {
  fillSpans(x, y, 176, 96, 2, '#000000');
  fillSpans(x + 1, y + 1, 174, 94, 1, '#555555');
  fillSpans(x + 1, y + 1, 174, 93, 1, '#ffffff');
  fillSpans(x + 2, y + 2, 172, 92, 2, '#c6c6c6');
  for (let r = 0; r < 3; r++) for (let c = 0; c < 9; c++) vanillaSlot(x + 7 + c * 18, y + 17 + r * 18);
  for (let c = 0; c < 9; c++) vanillaSlot(x + 7 + c * 18, y + 75);
}

function itemName(id) {
  const it = ITEMS[id];
  if (it) return it.name;
  return id || '?';
}
function itemColor(id) {
  let h = 0;
  for (const ch of String(id)) h = (h * 31 + ch.codePointAt(0)) >>> 0;
  return `rgb(${110 + (h % 90)},${110 + ((h >> 8) % 90)},${110 + ((h >> 16) % 90)})`;
}
function mkStack(id, count) { return { id: id, count: count || 1 }; }
function cloneStack(s) { return s ? { id: s.id, count: s.count, dmg: s.dmg } : null; }

/** 在 16×16 的物品坐标 (x,y) 画物品。 */
function drawItem(x, y, stack, hover) {
  if (!stack) return;
  const img = IMGS[stack.id];
  if (img && img.complete !== false && img.width) {
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(img, x, y, 16, 16);
  } else {
    fill(x, y, 16, 16, itemColor(stack.id));
    fill(x, y, 16, 1, 'rgba(255,255,255,0.35)');
    fill(x, y + 15, 16, 1, 'rgba(0,0,0,0.4)');
    const nm = itemName(stack.id);
    setFont(0.75, true);
    ctx.fillStyle = '#0d1013'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(nm.slice(0, 2), x + 8, y + 8);
    ctx.textAlign = 'left';
  }
  if (stack.count > 1) {
    ctx.save();
    ctx.font = 'bold 8px Consolas, monospace';
    ctx.fillStyle = '#fff'; ctx.strokeStyle = '#000'; ctx.lineWidth = 1.8;
    ctx.textAlign = 'right'; ctx.textBaseline = 'bottom';
    ctx.strokeText(String(stack.count), x + 16, y + 16);
    ctx.fillText(String(stack.count), x + 16, y + 16);
    ctx.restore();
  }
  if (hover) fill(x, y, 16, 16, 'rgba(255,255,255,0.28)');
}

/** 槽井（MachinePanelScreen.drawSlotWell）：wellX,wellY 为 18×18 槽井左上角。 */
function drawWell(x, y) {
  fill(x, y, 18, 18, COL.BORDER);
  fill(x + 1, y + 1, 16, 16, COL.INK);
  fill(x + 2, y + 2, 14, 14, COL.WELL);
}
function drawStationWell(x, y, finH, interactive) {
  if (interactive) {
    fill(x, y, 18, 18, COL.BRASS_H);
    fill(x + 1, y + 1, 16, 16, COL.BRASS_L);
    fill(x + 2, y + 2, 14, 14, COL.SCR_S);
    fill(x + 3, y + 3, 12, 12, COL.SCR_T);
    for (let k = 0; k < 4; k++) {
      const cx = x + ((k & 1) === 0 ? 0 : 15), cy = y + ((k & 2) === 0 ? 0 : 15);
      fill(cx, cy, 3, 1, COL.BRASS_H); fill(cx, cy, 1, 3, COL.BRASS_H);
    }
    return;
  }
  fill(x, y, 18, 18, finH);
  fill(x, y, 17, 17, COL.INK_D);
  fill(x + 1, y + 1, 16, 16, COL.SCR_S);
  fill(x + 2, y + 2, 14, 14, COL.SCR_T);
}

// ── 槽位模型 ─────────────────────────────────────────────────────────────
function mkSlot(st, x, y, role, arr, idx, label, max) {
  const lab = label || (role + '槽 ' + (idx + 1));
  return {
    x: x, y: y, role: role, idx: idx, get: () => arr[idx], set: v => { arr[idx] = v; },
    label: lab, key: role + '|' + lab + '|' + x + ',' + y, max: max || 64, st: st,
  };
}
function slotMaxOf(d) { return d.max || 64; }
function slotAccepts(d, stack) {
  switch (d.role) {
    case 'out': return false;
    case 'chip': return /^unit_operations:chip_/.test(stack.id);
    case 'tool': return d.st && d.st.toolId ? stack.id === d.st.toolId : /tool|cutter/.test(stack.id);
    case 'anode': return /anode/.test(stack.id) || /copper_anode|alumina|neodymium_oxide/.test(stack.id);
    case 'cathode': return /cathode/.test(stack.id);
    case 'reticle': return /reticle/.test(stack.id);
    case 'wafer': return stack.id === 'unit_operations:coated_wafer' || /coated_wafer/.test(stack.id);
    default: return true;
  }
}
function slotDefsOf(tab, st) {
  return FAM[tab.family].slots ? FAM[tab.family].slots(tab, st) : [];
}
function invSlots(st, invX, invY) {
  const out = [];
  for (let i = 0; i < 36; i++) {
    const col = i % 9, row = Math.floor(i / 9);
    const x = invX + 7 + col * 18, y = row < 3 ? invY + 17 + row * 18 : invY + 75;
    out.push(mkSlot(st, x, y, 'inv', st.inv, i, '背包槽 ' + (i + 1)));
  }
  return out;
}

// ── 原版容器交互（左键 / 右键 / Shift+左键 / 1–9 / Q / 拖拽平分 / 双击收集）──
function hitSlotDef(defs, x, y) {
  for (const d of defs) {
    if (x >= d.x && x < d.x + 18 && y >= d.y && y < d.y + 18) return d;
  }
  return null;
}
function defsOfCur() { return curTab ? slotDefsOf(curTab, STATES[curTab.id]) : []; }

/** 拾起/放下/合并/交换。right=鼠标右键；shift 已在外层处理。 */
function slotClick(d, st, right, shift) {
  if (shift) { quickMove(d); return; }
  let cur = d.get();
  if (cur && cur.count === 0) { d.set(null); cur = null; }
  if (!carried) {
    if (!cur) return;
    if (right && cur.count > 1) {
      const take = Math.ceil(cur.count / 2);
      carried = mkStack(cur.id, take);
      cur.count -= take;
      cur.dmg && (carried.dmg = cur.dmg);
      log(`右键 ${d.label} → 拿起 ${itemName(carried.id)}×${carried.count}（留 ${cur.count}）`, 's');
    } else {
      carried = cur; d.set(null);
      log(`${right ? '右键' : '左键'} ${d.label} → 拿起 ${itemName(carried.id)}×${carried.count}`, 's');
    }
    lastPickup = { id: carried.id, t: Date.now(), key: d.key };
    sfx('pick');
    return;
  }
  // 双击收集：左键拿起后 300ms 内再左键同一槽（原版双击），把其它槽里的同类收进光标（最多 64）
  if (!right && lastPickup && lastPickup.key === d.key && lastPickup.id === carried.id && Date.now() - lastPickup.t < 300 && carried.count < 64) {
    let total = 0;
    for (const t of defsOfCur()) {
      if (t.role === 'out' || t.key === d.key) continue;
      const s = t.get();
      if (s && s.id === carried.id && s.count > 0) {
        const take = Math.min(s.count, 64 - carried.count);
        if (take > 0) {
          s.count -= take; carried.count += take; total += take;
          if (s.count <= 0) t.set(null);
          if (carried.count >= 64) break;
        }
      }
    }
    lastPickup = null;
    if (total > 0) {
      log(`双击收集 → ${itemName(carried.id)} 共 ${carried.count}（本次收 ${total}）`, 's');
      sfx('pick');
      return;
    }
  }
  if (!slotAccepts(d, carried)) {
    log(`${d.label} 拒放：${itemName(carried.id)}（槽位角色 ${d.role}）`, '');
    sfx('deny');
    return;
  }
  if (!cur) {
    if (right) {
      d.set(mkStack(carried.id, 1));
      if (carried.dmg) d.get().dmg = carried.dmg;
      carried.count--;
      if (carried.count <= 0) carried = null;
      log(`右键 ${d.label} → 放入 1 个 ${itemName(d.get().id)}`, 's');
    } else {
      d.set(carried); carried = null;
      log(`左键 ${d.label} → 放入 ${itemName(d.get().id)}×${d.get().count}`, 's');
    }
    sfx('place');
    return;
  }
  if (cur.id === carried.id) {
    const add = right ? 1 : Math.min(slotMaxOf(d) - cur.count, carried.count);
    if (add > 0) {
      cur.count += add; carried.count -= add;
      if (carried.count <= 0) carried = null;
      log(`${right ? '右键' : '左键'}并入 ${d.label} → ${itemName(cur.id)}×${cur.count}`, 's');
      sfx('place');
    } else if (right) {
      log(`${d.label} 已满（${slotMaxOf(d)}）`, '');
      sfx('deny');
    }
    return;
  }
  // 不同类：原版交换（输出/受限槽在不接受手中物品时拒绝交换）
  d.set(carried); carried = cur;
  log(`交换 ${d.label} ↔ 手中 ${itemName(d.get().id)}`, 's');
  sfx('place');
}

/** Shift+左键：背包 ↔ 机器输入槽；输出槽/机器槽 → 背包。先合并同类，再填空槽，直到放不下。 */
function quickMove(d) {
  const st = STATES[curTab.id];
  const defs = slotDefsOf(curTab, st);
  let cur = d.get();
  if (cur && cur.count === 0) { d.set(null); cur = null; }
  if (!cur) return;
  const fromInv = d.role === 'inv';
  const targets = defs.filter(t => t.key !== d.key && (fromInv ? (t.role !== 'inv' && t.role !== 'out') : t.role === 'inv'));
  let remaining = cur.count;
  for (let pass = 0; pass < 2 && remaining > 0; pass++) {
    for (const t of targets) {
      if (remaining <= 0) break;
      if (!slotAccepts(t, cur)) continue;
      const s = t.get();
      if (pass === 0) {
        if (s && s.count > 0 && s.id === cur.id && s.count < slotMaxOf(t)) {
          const add = Math.min(slotMaxOf(t) - s.count, remaining);
          s.count += add; remaining -= add;
        }
      } else if (!s || s.count === 0) {
        const add = Math.min(slotMaxOf(t), remaining);
        t.set(mkStack(cur.id, add)); remaining -= add;
      }
    }
  }
  const moved = cur.count - remaining;
  if (moved <= 0) {
    log(`${d.label}：Shift+左键无可用目标槽（${itemName(cur.id)}）`, '');
    sfx('deny');
    return;
  }
  if (remaining <= 0) d.set(null); else cur.count = remaining;
  log(`Shift+左键 ${d.label} → ${fromInv ? '机器槽' : '背包'} 快速移动 ${itemName(cur.id)}×${moved}`, 's');
  sfx('place');
}

/** 鼠标悬停槽位时按 1–9：与快捷栏对应槽交换 / 放入 / 合并（输出槽只允许把物品拿进空快捷栏）。 */
function hotbarSwap(d, n) {
  const defs = defsOfCur();
  const h = defs.find(t => t.role === 'inv' && t.idx === 27 + n);
  if (!h) return;
  const hs = h.get(), ds = d.get();
  if (!hs || hs.count === 0) {
    if (!ds || ds.count === 0) return;
    h.set(ds); d.set(null);
    log(`数字键 ${n + 1} → ${d.label} 的物品移入快捷栏 ${n + 1}`, 's');
    sfx('place');
    return;
  }
  if (!ds || ds.count === 0) {
    if (!slotAccepts(d, hs)) {
      log(`数字键 ${n + 1} → ${d.label} 拒放：${itemName(hs.id)}（槽位角色 ${d.role}）`, '');
      sfx('deny');
      return;
    }
    d.set(hs); h.set(null);
    log(`数字键 ${n + 1} → 快捷栏物品放入 ${d.label}`, 's');
    sfx('place');
    return;
  }
  if (hs.id === ds.id) {
    if (!slotAccepts(d, hs)) { sfx('deny'); return; }
    const add = Math.min(slotMaxOf(d) - ds.count, hs.count);
    if (add > 0) {
      ds.count += add; hs.count -= add;
      if (hs.count <= 0) h.set(null);
      log(`数字键 ${n + 1} → 并入 ${d.label}：${itemName(ds.id)}×${ds.count}`, 's');
      sfx('place');
    } else sfx('deny');
    return;
  }
  if (!slotAccepts(d, hs)) {
    log(`数字键 ${n + 1} → ${d.label} 拒放：${itemName(hs.id)}（槽位角色 ${d.role}）`, '');
    sfx('deny');
    return;
  }
  d.set(hs); h.set(ds);
  log(`数字键 ${n + 1} ↔ ${d.label} 交换`, 's');
  sfx('place');
}

/** 悬停槽位按 Q：丢弃 1 个；Shift+Q 丢弃整叠（演示里直接消失，可「重置本页」恢复）。 */
function dropSlot(d, all) {
  const s = d.get();
  if (!s || s.count <= 0) return;
  const n = all ? s.count : 1;
  s.count -= n;
  if (s.count <= 0) d.set(null);
  log(`${all ? 'Shift+Q 丢弃整叠' : 'Q 丢弃'} ${d.label} → ${itemName(s.id)}×${n}`, '');
  sfx('drop');
}

/** 拖拽分发：左键拖每格均分（余数从前往后各 +1），右键拖每格 1 个。 */
function finishDrag(ds, button) {
  if (!carried) return;
  const valid = [];
  for (const d of ds.defs) {
    if (!slotAccepts(d, carried)) continue;
    const s = d.get();
    if (s && s.count > 0) {
      if (s.id !== carried.id) continue;
      if (s.count >= slotMaxOf(d)) continue;
    }
    valid.push(d);
  }
  if (!valid.length) { sfx('deny'); return; }
  const total = carried.count;
  let moved = 0;
  for (let i = 0; i < valid.length && carried; i++) {
    const d = valid[i];
    const want = button === 0 ? Math.floor(total / valid.length) + (i < total % valid.length ? 1 : 0) : 1;
    const s0 = d.get();
    const space = slotMaxOf(d) - (s0 && s0.id === carried.id ? s0.count : 0);
    const add = Math.max(0, Math.min(want, space, carried.count));
    if (add <= 0) continue;
    if (s0 && s0.id === carried.id) s0.count += add;
    else d.set(mkStack(carried.id, add));
    carried.count -= add; moved += add;
    if (carried.count <= 0) carried = null;
  }
  log(`${button === 0 ? '左键拖拽均分' : '右键拖拽'} ${valid.length} 格 → ${itemName(valid[0].get() ? valid[0].get().id : '')} ${moved} 件`, 's');
  sfx('place');
}

/** 取消携带：把光标物品放回背包（放不下的部分继续留在光标上）。 */
function returnCarried() {
  if (!carried || !curTab) return;
  const st = STATES[curTab.id];
  const rem = pushStack(st.inv, carried.id, carried.count);
  const moved = carried.count - rem;
  if (moved > 0) log(`取消携带 → 放回背包 ${itemName(carried.id)}×${moved}`, 's');
  if (rem > 0) {
    carried.count = rem;
    log(`背包已满：${itemName(carried.id)}×${rem} 仍在光标上`, '');
  } else carried = null;
  sfx('drop');
}

function drawCarried() {
  if (carried && mouse.in) drawItem(Math.floor(mouse.x) - 8, Math.floor(mouse.y) - 8, carried, false);
}

/** 通用物品堆叠添加（玩家背包 / 输出槽）。 */
function pushStack(arr, id, count, max) {
  max = max || 64;
  let rem = count;
  for (let i = 0; i < arr.length && rem > 0; i++) {
    if (arr[i] && arr[i].id === id && arr[i].count < max) {
      const add = Math.min(max - arr[i].count, rem); arr[i].count += add; rem -= add;
    }
  }
  for (let i = 0; i < arr.length && rem > 0; i++) {
    if (!arr[i]) { const add = Math.min(max, rem); arr[i] = mkStack(id, add); rem -= add; }
  }
  return rem;
}
function countItem(arr, id) {
  let n = 0;
  for (const s of arr) if (s && s.id === id) n += s.count;
  return n;
}
function consumeItem(arr, id, count) {
  let need = count;
  for (let i = 0; i < arr.length && need > 0; i++) {
    const s = arr[i];
    if (s && s.id === id) {
      const take = Math.min(s.count, need);
      s.count -= take; need -= take;
      if (s.count <= 0) arr[i] = null;
    }
  }
  return need === 0;
}

// ── 轻量点击音效（WebAudio，离线可用；默认关闭，角落可开）──
function sfx(kind) {
  if (!sfxOn) return;
  try {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    if (!audioCtx) audioCtx = new AC();
    if (audioCtx.state === 'suspended') audioCtx.resume();
    const t = audioCtx.currentTime;
    const o = audioCtx.createOscillator(), g = audioCtx.createGain();
    const freq = kind === 'pick' ? 640 : kind === 'place' ? 460 : kind === 'deny' ? 150 : kind === 'drop' ? 240 : 520;
    const dur = kind === 'deny' ? 0.10 : 0.055;
    o.type = 'square';
    o.frequency.setValueAtTime(freq, t);
    if (kind === 'pick') o.frequency.setValueAtTime(freq * 1.22, t + 0.028);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.045, t + 0.006);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g); g.connect(audioCtx.destination);
    o.start(t); o.stop(t + dur + 0.02);
  } catch (e) { /* 音效失败不影响交互 */ }
}

// ── 日志 / 侧栏 ─────────────────────────────────────────────────────────
function log(html, cls) {
  const now = new Date();
  const t = String(now.getHours()).padStart(2, '0') + ':' + String(now.getMinutes()).padStart(2, '0') + ':' + String(now.getSeconds()).padStart(2, '0');
  logs.unshift(`<div><span style="color:#5c6773">${t}</span> ${cls ? `<span class="${cls}">${html}</span>` : html}</div>`);
  if (logs.length > 250) logs.length = 250;
  document.getElementById('log').innerHTML = logs.join('');
}

function loadImages(cb) {
  const keys = Object.keys(ITEMS).filter(k => ITEMS[k] && ITEMS[k].img);
  const baseTabs = DATA.tabs.filter(t => t.spec && t.spec.base);
  let left = keys.length + baseTabs.length;
  if (!left) { cb(); return; }
  let done = false;
  const fin = () => { if (--left <= 0 && !done) { done = true; cb(); } };
  for (const k of keys) {
    const img = new Image();
    img.onload = fin;
    img.onerror = fin;
    img.src = 'data:image/png;base64,' + ITEMS[k].img;
    IMGS[k] = img;
  }
  for (const tab of baseTabs) {
    const img = new Image();
    img.onload = fin;
    img.onerror = fin;
    img.src = 'data:image/png;base64,' + tab.spec.base;
    BASES[tab.id] = img;
  }
}

// 页面尺寸 / 标签页
function tabWidth(tab) { return tab.spec.w ? tab.spec.w : (tab.spec.panelW || 200); }
function tabHeight(tab) {
  const sp = tab.spec;
  if (sp.h) return sp.h;
  return (sp.panelH || 108) + 10 + 96;
}

function buildTabs() {
  const box = document.getElementById('tabs');
  box.innerHTML = '';
  let lastGroup = 0;
  const names = { 1: '19 工位', 2: '气体机 ×8', 3: '池', 4: '压机/分选/机床', 5: '发电/光刻', 6: '维护/研究/选气' };
  DATA.tabs.forEach((tab, i) => {
    if (tab.group !== lastGroup) {
      const g = document.createElement('span');
      g.className = 'grp'; g.textContent = names[tab.group] || ('组 ' + tab.group);
      box.appendChild(g); lastGroup = tab.group;
    }
    const b = document.createElement('div');
    b.className = 'tab' + (tab === curTab ? ' on' : '');
    b.dataset.idx = String(i);
    b.textContent = tab.name;
    b.onclick = () => switchTab(i);
    box.appendChild(b);
  });
}
function computeScaleFor(tab) {
  if (zoomMode !== 'auto') return parseInt(zoomMode, 10) || 3;
  const w = tabWidth(tab);
  const winW = (typeof window !== 'undefined' && window.innerWidth) || 1280;
  const sideW = winW >= 1000 ? 340 : 0;
  const avail = Math.min(1284, winW - 44) - sideW;
  return clamp(Math.floor(avail / w), 1, 3);
}
function applyCanvasSize() {
  if (!curTab) return;
  const w = tabWidth(curTab), h = tabHeight(curTab);
  SCALE = computeScaleFor(curTab);
  cv.width = w * SCALE;
  cv.height = h * SCALE;
  cv.style.width = (w * SCALE) + 'px';
  cv.style.height = (h * SCALE) + 'px';
  cv.style.imageRendering = 'pixelated';
  try { syncResearchView(); } catch (e) { /* 研究内嵌页同步失败不应影响 canvas 页 */ }
}

/** 重置本页：当前标签页回到初始演示状态（不动其它标签页）。 */
function resetCurrent() {
  if (!curTab) return;
  const tab = curTab;
  carried = null; dragState = null; hoverSlot = null; hoverTip = null;
  pressRect = null; lastPickup = null; dragSep = false; mouseDown = false;
  STATES[tab.id] = FAM[tab.family].init(tab);
  if (FAM[tab.family].onEnter) FAM[tab.family].onEnter(tab, STATES[tab.id]);
  logs = []; document.getElementById('log').innerHTML = '';
  log(`重置本页：${tab.name} 回到初始演示状态`, 's');
  buildDemo(); buildPalette(); buildProto(); refreshSide();
  sfx('drop');
}

function switchTab(i) {
  curTab = DATA.tabs[i];
  carried = null; hoverSlot = null; hoverTip = null;
  dragSep = false; mouseDown = false;
  dragState = null; pressRect = null; lastPickup = null;
  STATES[curTab.id] = STATES[curTab.id] || FAM[curTab.family].init(curTab);
  const st = STATES[curTab.id];
  if (FAM[curTab.family].onEnter) FAM[curTab.family].onEnter(curTab, st);
  document.querySelectorAll('.tab').forEach(x => x.classList.toggle('on', x.dataset.idx === String(i)));
  applyCanvasSize();
  try {
    if (typeof location !== 'undefined' && location.hash !== '#' + curTab.id && history && history.replaceState) {
      history.replaceState(null, '', '#' + curTab.id);
    }
  } catch (e) { /* file:// 下部分浏览器不允许改 hash，忽略 */ }
  logs = []; document.getElementById('log').innerHTML = '';
  buildDemo(); buildPalette(); buildProto(); refreshSide();
}

function refreshSide() {
  if (!curTab) return;
  const st = STATES[curTab.id];
  const fam = FAM[curTab.family];
  document.getElementById('kv').innerHTML = fam.kv ? fam.kv(curTab, st) : '';
  syncDemo(curTab, st);
}
let demoButtons = [];
/** 同步演示工具按钮的禁用态 / 悬停提示 / 开关高亮（不重建 DOM，避免点击时闪烁）。 */
function syncDemo(tab, st) {
  const fam = FAM[tab.family];
  if (!fam.demo || !demoButtons.length) return;
  let items;
  try { items = fam.demo(tab, st); } catch (e) { return; }
  if (items.length !== demoButtons.length) return;
  for (let i = 0; i < items.length; i++) {
    const d = items[i], b = demoButtons[i];
    if (b.disabled !== !!d.disabled) b.disabled = !!d.disabled;
    const tip = d.title || '';
    if (b.title !== tip) b.title = tip;
    b.classList.toggle('on', !!d.on);
  }
}
function buildDemo() {
  const box = document.getElementById('demo');
  box.innerHTML = '';
  demoButtons = [];
  const fam = FAM[curTab.family];
  const st = STATES[curTab.id];
  const items = fam.demo ? fam.demo(curTab, st) : [];
  for (const d of items) {
    const b = document.createElement('button');
    b.textContent = d.label;
    if (d.on) b.classList.add('on');
    if (d.disabled) b.disabled = true;
    if (d.title) b.title = d.title;
    b.onclick = () => { d.fn(); sfx('click'); refreshSide(); };
    box.appendChild(b);
    demoButtons.push(b);
  }
}
function buildPalette() {
  const pal = document.getElementById('pal');
  pal.innerHTML = '';
  const fam = FAM[curTab.family];
  const st = STATES[curTab.id];
  const ids = fam.palette ? fam.palette(curTab, st) : [];
  const seen = {};
  for (const id of ids) {
    if (!id || seen[id]) continue; seen[id] = 1;
    const b = document.createElement('button');
    b.textContent = itemName(id);
    if (ITEMS[id] && ITEMS[id].img) {
      const img = document.createElement('img');
      img.src = 'data:image/png;base64,' + ITEMS[id].img;
      img.style.cssText = 'width:14px;height:14px;image-rendering:pixelated;vertical-align:-2px;margin-right:4px';
      b.insertBefore(img, b.firstChild);
    }
    b.onclick = () => {
      if (carried) returnCarried();
      carried = mkStack(id, 8);
      log(`演示物品：拿起 ${itemName(id)}×8`, 's'); sfx('pick'); refreshSide();
    };
    pal.appendChild(b);
  }
}
function buildProto() {
  const fam = FAM[curTab.family];
  document.getElementById('proto').innerHTML = fam.proto ? fam.proto(curTab, STATES[curTab.id]) : '';
}

// ── 事件 ────────────────────────────────────────────────────────────────
function toLogical(ev) {
  const r = cv.getBoundingClientRect();
  return {
    x: (ev.clientX - r.left) / (r.width || 1) * tabWidth(curTab),
    y: (ev.clientY - r.top) / (r.height || 1) * tabHeight(curTab),
  };
}
function updateHover(ev, p) {
  const st = STATES[curTab.id];
  const fam = FAM[curTab.family];
  hoverSlot = null; hoverTip = null;
  if (fam.hover) hoverTip = fam.hover(curTab, st, p.x, p.y);
  if (!hoverTip) {
    const d = hitSlotDef(slotDefsOf(curTab, st), p.x, p.y);
    if (d) {
      hoverSlot = d;
      const s = d.get();
      if (s) hoverTip = `${itemName(s.id)} × ${s.count}`;
    }
  }
  if (hoverTip) {
    const r = cv.getBoundingClientRect();
    tipEl.textContent = hoverTip; tipEl.style.display = 'block';
    tipEl.style.left = Math.min(cv.clientWidth - 4, ev.clientX - r.left + 14) + 'px';
    tipEl.style.top = (ev.clientY - r.top + 14) + 'px';
  } else tipEl.style.display = 'none';
  cv.style.cursor = (hoverTip || hoverSlot) ? 'pointer' : 'default';
}
cv.addEventListener('mousemove', ev => {
  if (!curTab) return;
  const p = toLogical(ev); mouse.x = p.x; mouse.y = p.y; mouse.in = true;
  updateHover(ev, p);
  if (dragState && curTab) {
    const d = hitSlotDef(slotDefsOf(curTab, STATES[curTab.id]), p.x, p.y);
    if (d && !dragState.defs.some(x => x.key === d.key)) dragState.defs.push(d);
  }
  if (mouseDown && FAM[curTab.family].drag) FAM[curTab.family].drag(curTab, STATES[curTab.id], p.x, p.y);
});
cv.addEventListener('mouseleave', () => {
  mouse.in = false; hoverSlot = null; hoverTip = null; tipEl.style.display = 'none';
  mouseDown = false; dragSep = false; pressRect = null;
});
cv.addEventListener('contextmenu', ev => ev.preventDefault());
cv.addEventListener('mousedown', ev => {
  if (!curTab) return;
  const p = toLogical(ev);
  const st = STATES[curTab.id], tab = curTab, fam = FAM[tab.family];
  mouseDown = true; pressRect = null;
  if (ev.button === 0 || ev.button === 2) {
    let handled = false;
    if (fam.click) {
      _captureRects = true; _hitRectCapture = null;
      try { handled = fam.click(tab, st, p.x, p.y, ev.button); } finally { _captureRects = false; }
    }
    if (handled) {
      if (ev.button === 0) { pressRect = _hitRectCapture; sfx('click'); }
      refreshSide(); return;
    }
    if (ev.button === 0 && fam.onDown && fam.onDown(tab, st, p.x, p.y)) { refreshSide(); return; }
    const d = hitSlotDef(slotDefsOf(tab, st), p.x, p.y);
    if (d) {
      ev.preventDefault();
      if (ev.button === 0 && ev.shiftKey) { quickMove(d); refreshSide(); return; }
      const cur = d.get();
      if (!carried) { slotClick(d, st, ev.button === 2, false); refreshSide(); return; }
      // 光标上有物品：先记下起点，松开鼠标时再决定「单击放置」还是「拖拽分发」
      dragState = { button: ev.button, defs: [d], start: d };
      return;
    }
    if (carried) { returnCarried(); refreshSide(); }
  }
});
window.addEventListener('mouseup', ev => {
  mouseDown = false; pressRect = null;
  if (dragSep) dragSep = false;
  if (dragState && curTab && STATES[curTab.id]) {
    const ds = dragState; dragState = null;
    const st = STATES[curTab.id];
    if (carried && ds.defs.length >= 2) {
      finishDrag(ds, ds.button);
    } else if (curTab) {
      let target = ds.start;
      if (ev && typeof ev.clientX === 'number') {
        const p = toLogical(ev);
        const d = hitSlotDef(slotDefsOf(curTab, st), p.x, p.y);
        if (d) target = d;
      }
      if (carried) slotClick(target, st, ds.button === 2, false);
    }
    refreshSide();
  }
  if (curTab && STATES[curTab.id]) {
    const fam = FAM[curTab.family];
    if (fam.onUp) { try { fam.onUp(curTab, STATES[curTab.id]); } catch (e) {} }
  }
});
window.addEventListener('keydown', ev => {
  if (!curTab) return;
  if (ev.key === 'Escape') {
    if (carried) { returnCarried(); refreshSide(); ev.preventDefault(); }
    return;
  }
  if (!hoverSlot || !mouse.in) return;
  if (/^[1-9]$/.test(ev.key)) {
    ev.preventDefault();
    hotbarSwap(hoverSlot, parseInt(ev.key, 10) - 1);
    refreshSide();
  } else if (ev.key === 'q' || ev.key === 'Q') {
    ev.preventDefault();
    dropSlot(hoverSlot, ev.shiftKey);
    refreshSide();
  }
});
cv.addEventListener('wheel', ev => {
  if (!curTab) return;
  const p = toLogical(ev);
  const fam = FAM[curTab.family];
  if (fam.wheel && fam.wheel(curTab, STATES[curTab.id], p.x, p.y, ev.deltaY)) {
    ev.preventDefault(); refreshSide();
  }
}, { passive: false });

function clearLogBtn() { logs = []; document.getElementById('log').innerHTML = ''; }

// 通用绘制：槽位物品 + 原版式悬停高亮（空槽也高亮）
function drawSlots(st, defs) {
  for (const d of defs) {
    const s = d.get();
    const hov = hoverSlot && hoverSlot.key === d.key;
    if (s) drawItem(d.x + 1, d.y + 1, s, false);
    if (hov) fill(d.x + 1, d.y + 1, 16, 16, 'rgba(255,255,255,0.5)');
  }
}

/* ═══════════════════════════════════════════════════════════════════════
   FAM：各屏幕族（后面追加）
   ═══════════════════════════════════════════════════════════════════════ */
const FAM = {};

/* ─────────────────────────────────────────────────────────────────────
   1. 19 工位 ProcessStationScreen
   ───────────────────────────────────────────────────────────────────── */
const MICRON = ['10μm', '6μm', '3μm', '1μm'];
function chipTierUnlocked(st) {
  if (!st.chip) return 0;
  const m = /chip_(10|6|3|1)um/.exec(st.chip.id);
  if (!m) return 0;
  const t = { '10': 0, '6': 1, '3': 2, '1': 3 }[m[1]];
  return Math.min(3, t + 1);
}
function stationEffTier(st) {
  const unlocked = chipTierUnlocked(st);
  let sel = st.ebeamSel < 0 ? unlocked : st.ebeamSel;
  return Math.min(sel, unlocked);
}
function stationHasOutput(st) { return st.out.some(s => s && s.count > 0); }
function stationRecipeReady(st, sp) {
  const rec = sp.recipe;
  if (!rec || !rec.inputs || !rec.inputs.length) return false;
  for (const inp of rec.inputs) {
    if (countItem(st.in, inp.id) < inp.count) return false;
  }
  return true;
}
function stationOutCanFit(st, sp) {
  const rec = sp.recipe;
  if (!rec || !rec.output || !rec.output.id) return true;
  for (const s of st.out) {
    if (!s) return true;
    if (s.id === rec.output.id && s.count + rec.output.count <= 64) return true;
  }
  return false;
}
function stationPowered(st, sp) {
  if (!st.powerOn) return false;
  if (sp.power === 'fe') return st.energy >= 64;
  if (sp.power === 'stress') return st.rpmInput >= 32;
  return st.energy >= 64 && st.rpmInput >= 32;
}
function stationStatus(st, sp) {
  const running = st.running;
  const noStruct = st.structure === 2;
  const statusTxt = running ? '运行中' : (noStruct ? '结构不完整' : '已停机');
  const structureTxt = st.structure === 0 ? '结构：待核对'
    : st.structure === 1 ? '结构：已成型' : ('结构：缺 ' + st.mismatch + ' 格');
  return { running: running, statusTxt: statusTxt, structureTxt: structureTxt };
}
function stationFluidName(sp) {
  const f = sp.recipe && sp.recipe.fluid;
  if (!f) return '';
  return DATA.fluids[f] || f.split(':').pop();
}
function stationStep(tab, st, dt) {
  const sp = tab.spec;
  const powered = stationPowered(st, sp);
  const ready = stationRecipeReady(st, sp);
  const fit = stationOutCanFit(st, sp);
  const tankOk = !sp.hasTank || st.tank > 0;
  const furnaceBlock = sp.isFurnace ? !st.furnaceOk : false;
  st.running = st.structure === 1 && powered && ready && fit && tankOk && !st.paused && !furnaceBlock;
  if (st.running) {
    st.progress += dt * 26;
    if (sp.power === 'fe' || sp.power === 'hybrid') {
      st.energy = Math.max(0, st.energy - dt * 900);
    }
    if (st.progress >= st.required) {
      const rec = sp.recipe;
      for (const inp of rec.inputs) consumeItem(st.in, inp.id, inp.count);
      if (rec.output && rec.output.id) pushStack(st.out, rec.output.id, rec.output.count);
      if (sp.hasTank) st.tank = Math.max(0, st.tank - 250);
      if (sp.isEbeam && st.chip) st.chipDur = Math.max(0, st.chipDur - 5);
      st.progress = 0;
      if (st.structure === 1 && sp.isFurnace) {
        st.furnaceProg = (st.furnaceProg + 1) % Math.max(1, st.furnaceProgMax);
        st.control = clamp(st.control + 7, 0, 100);
      }
      log(`模拟加工完成：消耗 ${rec.inputs.map(i => itemName(i.id) + '×' + i.count).join(' + ')} → 产出 ${itemName(rec.output.id)}×${rec.output.count}` + (sp.isEbeam ? '（芯片耐久 -5）' : ''), 'ok');
    }
  }
}
function stationChipOn(st, sp, key) {
  if (key.endsWith('.incomplete')) return st.structure === 2;
  if (key.endsWith('.nopower')) return (sp.power === 'fe' || sp.power === 'hybrid') && st.structure !== 2 && !stationPowered(st, sp);
  if (key.endsWith('.nostress')) return sp.power === 'stress' && st.structure !== 2 && !stationPowered(st, sp);
  return false;
}

FAM.station = {
  init(tab) {
    const sp = tab.spec;
    const rec = sp.recipe;
    const st = {
      inv: new Array(36).fill(null), in: new Array(6).fill(null), out: new Array(2).fill(null),
      chip: null, energy: 24000, rpmInput: 64, tank: 1800, progress: 0, required: 100,
      running: false, structure: 1, mismatch: 3, powerOn: true, paused: false,
      ebeamSel: -1, chipDur: 180, chipMax: 200, toolId: null,
      control: 62, quality: 0.91, maint: 4, bandMin: sp.isFurnace ? (sp.id === 'zone' ? 40 : 26) : 0,
      bandMax: sp.isFurnace ? (sp.id === 'zone' ? 60 : 48) : 0,
      furnaceProg: 1, furnaceProgMax: 3, furnaceOk: true,
    };
    if (rec) {
      let k = 0;
      for (const inp of rec.inputs) {
        if (k < 6) st.in[k++] = mkStack(inp.id, Math.max(inp.count, 2));
      }
      if (rec.output && rec.output.id) st.out[0] = mkStack(rec.output.id, rec.output.count);
    }
    if (sp.isEbeam) {
      st.chip = mkStack('unit_operations:chip_3um', 1);
      st.ebeamSel = 2; st.chipDur = 180; st.chipMax = 200;
    }
    return st;
  },
  onEnter(tab, st) { st.toolId = null; },
  slots(tab, st) {
    const sp = tab.spec, defs = [];
    for (let r = 0; r < 2; r++) for (let c = 0; c < 3; c++) {
      const i = r * 3 + c;
      defs.push(mkSlot(st, 7 + c * 18, 30 + r * 18, 'input', st.in, i, '输入槽 ' + (i + 1)));
    }
    for (let i = 0; i < 2; i++) {
      defs.push(mkSlot(st, 67, 30 + i * 18, 'out', st.out, i, '输出槽 ' + (i + 1)));
    }
    if (sp.isEbeam) {
      const d = mkSlot(st, 128, 30, 'chip', { get: () => st.chip, set: v => { st.chip = v; }, 0: null }, 0, '芯片槽');
      d.get = () => st.chip; d.set = v => { st.chip = v; };
      defs.push(d);
    }
    const invX = Math.floor((sp.w - 176) / 2);
    return defs.concat(invSlots(st, invX, 144));
  },
  click(tab, st, x, y, button) {
    const sp = tab.spec, art = sp.art;
    if (button !== 0) return false;
    // 底部「取出产物」按钮（只有 footOutIndex 那颗可点）
    const oi = art.footOutIndex;
    if (oi >= 0 && oi * 4 + 3 < art.footRects.length) {
      const rx = art.footRects[oi * 4], ry = art.footRects[oi * 4 + 1],
        rw = art.footRects[oi * 4 + 2], rh = art.footRects[oi * 4 + 3];
      if (inRect(x, y, rx, ry, rw, rh)) {
        if (stationHasOutput(st)) {
          let moved = 0;
          for (let i = 0; i < st.out.length; i++) {
            const s = st.out[i]; if (!s) continue;
            const rem = pushStack(st.inv, s.id, s.count);
            moved += s.count - rem;
            if (rem <= 0) st.out[i] = null; else s.count = rem;
          }
          log(`点击「${art.footKeys[oi]}」 → <span class="b">按钮 id=0</span> → <span class="s">clickMenuButton(0)</span> → BUTTON_TAKE_OUTPUT：输出槽 → 玩家背包 ${moved} 件`, 'ok');
        } else {
          log(`点击「${art.footKeys[oi]}」→ 禁用态（hasAnyOutput=false）：吃掉点击，不发送按钮包`, '');
        }
        return true;
      }
    }
    // EBEAM 档位按钮 (7+tier*29, 70, 27, 12)
    if (sp.isEbeam) {
      for (let t = 0; t < 4; t++) {
        const bx = 7 + t * 29, by = 70, bw = 27, bh = 12;
        if (inRect(x, y, bx, by, bw, bh)) {
          const unlocked = chipTierUnlocked(st);
          if (t <= unlocked) {
            st.ebeamSel = t;
            log(`点击档位「${MICRON[t]}」 → <span class="b">按钮 id=${10 + t}</span> → <span class="s">clickMenuButton(${10 + t})</span> → selectTier(${t})（unlocked=${unlocked}）`, 'ok');
          } else {
            log(`点击档位「${MICRON[t]}」→ 禁用态（Button.active=false，tier ${t} > unlocked ${unlocked}）：吃掉点击，不发送按钮包`, '');
          }
          return true;
        }
      }
    }
    return false;
  },
  hover(tab, st, x, y) {
    const sp = tab.spec, art = sp.art;
    const oi = art.footOutIndex;
    if (oi >= 0 && oi * 4 + 3 < art.footRects.length) {
      const rx = art.footRects[oi * 4], ry = art.footRects[oi * 4 + 1],
        rw = art.footRects[oi * 4 + 2], rh = art.footRects[oi * 4 + 3];
      if (x >= rx && x < rx + rw && y >= ry && y < ry + rh) {
        return art.footKeys[oi] + (stationHasOutput(st) ? '（可点）' : '（禁用：无产物）');
      }
    }
    if (sp.isEbeam) {
      for (let t = 0; t < 4; t++) {
        if (x >= 7 + t * 29 && x < 7 + t * 29 + 27 && y >= 70 && y < 82) {
          const unlocked = chipTierUnlocked(st);
          return `EBEAM 档位 ${MICRON[t]} · ` + (t <= unlocked ? '可点（按钮 id=' + (10 + t) + '）' : '未解锁（禁用）');
        }
      }
    }
    return null;
  },
  wheel() { return false; },
  demo(tab, st) {
    const sp = tab.spec, rec = sp.recipe;
    return [
      { label: '装填配方原料', fn: () => {
        if (!rec) return;
        st.in.fill(null); let k = 0;
        for (const inp of rec.inputs) { if (k < 6) st.in[k++] = mkStack(inp.id, Math.max(inp.count, 4)); }
        log(`演示：装填 ${rec.inputs.map(i => itemName(i.id) + '×' + Math.max(i.count, 4)).join(' + ')}`, 's');
      } },
      { label: '补满 FE / 液罐', fn: () => { st.energy = 32000; st.tank = 4000; log('演示：FE=32000，罐=4000 mB', 's'); } },
      { label: '电源 / 应力：' + (st.powerOn ? '正常' : '断开'), on: !st.powerOn, fn: () => { st.powerOn = !st.powerOn; log('演示：动力' + (st.powerOn ? '恢复' : '断开'), 's'); } },
      { label: '结构：' + (st.structure === 0 ? '待核对' : st.structure === 1 ? '已成型' : '未成型'), fn: () => { st.structure = (st.structure + 1) % 3; log('演示：结构状态 → ' + st.structure, 's'); } },
      { label: '清空机器', fn: () => { st.in.fill(null); st.out.fill(null); st.progress = 0; log('演示：清空输入/输出与进度', 's'); } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette(tab, st) {
    const sp = tab.spec;
    const out = ['unit_operations:quartz_dust', 'unit_operations:silicon_ingot', 'unit_operations:photoresist',
      'unit_operations:polished_wafer', 'unit_operations:mask_blank', 'unit_operations:written_mask'];
    if (sp.isEbeam) out.push('unit_operations:chip_10um', 'unit_operations:chip_6um', 'unit_operations:chip_3um', 'unit_operations:chip_1um');
    if (sp.recipe) {
      sp.recipe.inputs.forEach(i => out.push(i.id));
      if (sp.recipe.output) out.push(sp.recipe.output.id);
    }
    return out;
  },
  kv(tab, st) {
    const sp = tab.spec;
    const stt = stationStatus(st, sp);
    const ins = st.in.map((s, i) => s ? `[${i + 1}] ${itemName(s.id)}×${s.count}` : null).filter(Boolean).join('，') || '（空）';
    const outs = st.out.map((s, i) => s ? `[${i + 1}] ${itemName(s.id)}×${s.count}` : null).filter(Boolean).join('，') || '（空）';
    const pwrTxt = sp.power === 'fe' ? `FE ${st.energy}/32000` : sp.power === 'stress' ? `应力 ${st.rpmInput} RPM` : `FE ${st.energy}/32000 · 应力 ${st.rpmInput} RPM`;
    let extra = '';
    if (sp.isEbeam) {
      const u = chipTierUnlocked(st), eff = stationEffTier(st);
      extra += `<div class="k">芯片槽</div><div class="v">${st.chip ? itemName(st.chip.id) + ' · 耐久 ' + st.chipDur + '/' + st.chipMax : '（空 → 仅 10μm）'}</div>`;
      extra += `<div class="k">档位</div><div class="v">unlocked=${u}（≤${MICRON[u]}） · 选中 ${MICRON[eff]}${st.ebeamSel < 0 ? '（自动）' : ''}</div>`;
    }
    if (sp.hasTank) extra += `<div class="k">液罐</div><div class="v">${stationFluidName(sp)} ${st.tank}/4000 mB</div>`;
    if (sp.isFurnace) extra += `<div class="k">控制量</div><div class="v">${st.control}% · 纯度/品质 ${Math.round(st.quality * 100)}% · 维护 ${st.maint}/5 · 绿区 ${st.bandMin}–${st.bandMax}</div>`;
    return `
      <div class="k">工位</div><div class="v">${sp.zh}（${sp.id} / ${sp.blockId}）</div>
      <div class="k">动力</div><div class="v">${{ fe: 'FE 电力', stress: '应力', hybrid: 'FE + 应力（双接口）' }[sp.power]} · ${pwrTxt}</div>
      <div class="k">状态</div><div class="v">${stt.statusTxt} · LED ${stt.running ? '绿' : '琥珀'}</div>
      <div class="k">结构</div><div class="v">${stt.structureTxt}</div>
      <div class="k">进度</div><div class="v">${Math.round(st.progress)}/${st.required}（${Math.round(cl01(st.progress / st.required) * 100)}%）</div>
      <div class="k">输入槽</div><div class="v">${ins}</div>
      <div class="k">输出槽</div><div class="v">${outs}</div>
      ${extra}
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    const sp = tab.spec;
    return `<p>按钮协议：底部只有「取出产物」可点 → <code>按钮 id=0</code>（<code>BUTTON_TAKE_OUTPUT</code>）；无产物时 {@code hasAnyOutput()==false} → 客户端吃掉点击、不发包。</p>
      <p>EBEAM 档位按钮（<code>EnamelTierButton</code> 4 颗）：可写最高档 <code>unlocked = 芯片档位 + 1</code>（空槽 0 ⇒ 只能 10μm）；点已解锁档 → <code>按钮 id = 10 + tier</code>（<code>BUTTON_TIER_BASE + tier</code>）；未解锁 <code>Button.active=false</code> → 不发包。芯片被取走后选中档被夹回 unlocked。</p>
      <p>槽位：6 输入（3×2，可放任意）/ 2 输出（拒放）/ EBEAM 芯片槽（只收 <code>unit_operations:chip_*um</code>）。</p>
      <p>配方演示：${sp.recipe ? sp.recipe.inputs.map(i => itemName(i.id) + '×' + i.count).join(' + ') + ' → ' + itemName(sp.recipe.output.id) + '×' + sp.recipe.output.count + (sp.recipe.fluid ? '（耗 ' + stationFluidName(sp) + ' 250 mB/批）' : '') : '（无）'}</p>`;
  },
  step: stationStep,
  draw(tab, st, t) {
    const sp = tab.spec, art = sp.art, fin = art.fin;
    const base = BASES[tab.id];
    if (base && base.width) {
      ctx.imageSmoothingEnabled = true;
      ctx.drawImage(base, 0, 0, sp.w, 240);
      ctx.imageSmoothingEnabled = false;
    }
    const finH = '#' + fin[2].toString(16).padStart(6, '0');
    const finE = '#' + fin[1].toString(16).padStart(6, '0');
    const finM = '#' + fin[5].toString(16).padStart(6, '0');
    const finL = '#' + fin[4].toString(16).padStart(6, '0');
    const finD = '#' + fin[3].toString(16).padStart(6, '0');
    // 左侧动力强调条
    const pcol = sp.power === 'hybrid' ? '#8a6fc8' : (sp.power === 'fe' ? COL.BLUE : '#c58a3a');
    fill(3, 23, 3, 134 - 30, pcol);
    // 槽位井
    for (let r = 0; r < 2; r++) for (let c = 0; c < 3; c++) drawStationWell(7 + c * 18, 30 + r * 18, finH, false);
    for (let i = 0; i < 2; i++) drawStationWell(67, 30 + i * 18, finH, false);
    if (sp.isEbeam) drawStationWell(128, 30, finH, true);
    const invX = Math.floor((sp.w - 176) / 2);
    drawVanillaInv(invX, 144);

    // 液罐
    const liquidName = stationFluidName(sp);
    if (sp.hasTank) {
      const frac = cl01(st.tank / 4000);
      const tankBody = (x, y, w, h, f, color, hi) => {
        fill(x - 1, y - 1, w + 2, h + 2, COL.BRASS_D);
        fill(x, y, w, h, COL.SCR_S);
        for (const p of [25, 50, 75]) fill(x, y + h - 1 - Math.floor((h - 2) * p / 100), w, 1, COL.SCR_T);
        const fh = Math.round((h - 2) * cl01(f));
        if (fh > 0) { fill(x + 1, y + h - 1 - fh, w - 2, Math.min(fh, h - 2), color); fill(x + 1, y + h - 1 - fh, w - 2, 1, hi); }
      };
      if (sp.id === 'polish') {
        tankBody(176, 40, 16, 38, frac, COL.WATER, COL.GBLUE_H);
        stTxt(st.tank + '/4000', 184, 81, COL.SCR_A, 4.5, 1);
      } else if (sp.id === 'clean') {
        tankBody(134, 43, 18, 34, frac, COL.WATER, COL.GBLUE_H);
        tankBody(158, 43, 18, 34, 0, COL.CYAN_C, COL.CYAN_HI);
        stTxt(st.tank + ' / 4000 mB · 250/批', 131, 86, COL.GRAPHITE_L, 4.5, 0, false, 66);
      } else if (sp.id === 'furnace') {
        tankBody(182, 37, 14, 38, frac, COL.GBLUE_L, COL.GBLUE_H);
        stTxt(st.tank + '/4000', 189, 76, COL.SCR_A, 4.5, 1);
      } else if (sp.id === 'develop') {
        tankBody(135, 43, 20, 38, frac, COL.CYAN_C, COL.CYAN_HI);
        stTxt(String(st.tank), 163, 40, COL.SCR_A, 7, 0, true);
        stTxt('/ 4000 mB', 163, 49, COL.GRAPHITE_L, 4.5, 0);
      } else if (sp.id === 'etch') {
        tankBody(181, 38, 14, 36, frac, COL.LCHEM_L, COL.LCHEM_H);
        stTxt(st.tank + '/4000', 189, 77, COL.SCR_A, 4.5, 1);
      } else if (sp.id === 'strip') {
        tankBody(181, 38, 14, 36, frac, COL.GBLUE_L, COL.GBLUE_H);
        stTxt(st.tank + '/4000', 189, 77, COL.SCR_A, 4.5, 1);
      }
    }

    // 读条 / 竖炉控制台
    const powered = stationPowered(st, sp);
    const energyFrac = sp.power === 'fe' || sp.power === 'hybrid' ? cl01(st.energy / 32000) : 0;
    const rpmFrac = sp.power === 'stress' || sp.power === 'hybrid' ? cl01(st.rpmInput / Math.max(1, art.rpmMax)) : 0;
    const progFrac = cl01(st.progress / Math.max(1, st.required));
    const pctTxt = Math.round(progFrac * 100) + '%';
    const feBar = (x, y, w, h) => {
      if (!(sp.power === 'fe' || sp.power === 'hybrid')) {
        slimBar(x, y, w, h, w >= 100 ? 'FE 缓冲' : 'FE', '—', 0, COL.BLUE, COL.GBLUE_L, false); return;
      }
      slimBar(x, y, w, h, w >= 100 ? 'FE 缓冲' : 'FE', Math.round(energyFrac * 100) + '%', energyFrac, COL.BLUE, COL.GBLUE_L, true);
    };
    const stressBar = (x, y, w, h) => {
      if (sp.power === 'fe') { slimBar(x, y, w, h, '应力', '—', 0, COL.COPPER_L, COL.COPPER_H, false); return; }
      slimBar(x, y, w, h, '应力', Math.round(st.rpmInput) + ' RPM', rpmFrac, COL.COPPER_L, COL.COPPER_H, true);
    };
    const progBar = (x, y, w, h) => slimBar(x, y, w, h, '进度', pctTxt, progFrac, COL.SCR_G, COL.LASER_G, true);

    if (sp.isFurnace) {
      const zone = sp.id === 'zone';
      const bandFull = Math.max(1, st.bandMax * 1.5);
      const frac = zone ? cl01(st.control / 100) : cl01(st.control / 100);
      const bandBar = (x, y, w, h, label, right, f) => {
        fill(x, y, w, h, COL.INK_D);
        fill(x + 1, y + 1, w - 2, h - 2, COL.SCR_S);
        const inner = w - 2;
        const bx0 = x + 1 + Math.round(inner * cl01(st.bandMin / bandFull));
        const bx1 = x + 1 + Math.round(inner * cl01(st.bandMax / bandFull));
        if (bx1 > bx0) { fill(bx0, y + 1, bx1 - bx0, h - 2, COL.SCR_G); fill(bx0, y + 1, bx1 - bx0, 1, COL.LASER_G); }
        const px = x + 1 + Math.round(inner * cl01(f));
        fill(px, y + 1, 1, h - 2, COL.CREAM_HI); fill(px, y, 1, 1, COL.CREAM_HI);
        const ty = y + Math.floor((h - 5) / 2);
        stTxt(label, x + 3, ty, COL.CREAM_HI, 5, 0, true);
        if (right) stTxt(right, x + w - 3, ty, COL.CREAM_HI, 5, 2);
      };
      const fbar = (x, y, w, h, label, right, f, color, hi) => slimBar(x, y, w, h, label, right, f, color, hi, true);
      if (zone) {
        bandBar(7, 68, 114, 7, '熔区', Math.round(frac * 100) + '% · ' + st.bandMin + '–' + st.bandMax, frac);
        fbar(7, 76, 114, 7, '纯度', Math.round(st.quality * 100) + '%', st.quality, COL.SCR_A, COL.BRASS_H);
        fbar(7, 84, 114, 7, '维护', st.maint + ' / 5', st.maint / 5, COL.HOT3, COL.HOT4);
      } else {
        bandBar(91, 23, 58, 7, '晶长', Math.round(frac * 100) + '%', frac);
        fbar(91, 31, 58, 7, '品质', Math.round(st.quality * 100) + '%', st.quality, COL.SCR_A, COL.BRASS_H);
        fbar(91, 39, 58, 7, '维护', st.maint + ' / 5', st.maint / 5, COL.HOT3, COL.HOT4);
      }
    } else {
      if (sp.id === 'ebeam') {
        feBar(7, 86, 62, 7); stressBar(73, 86, 62, 7); progBar(139, 86, 62, 7);
      } else if (sp.id === 'develop') {
        stressBar(7, 67, 114, 7); progBar(7, 75, 114, 7);
      } else if (sp.id === 'inspect' || sp.id === 'test') {
        feBar(7, 67, 114, 7); stressBar(7, 75, 114, 7);
        slimBar(7, 83, 114, 7, '良品率', '—', 0, COL.SCR_A, COL.BRASS_H, true);
      } else if (['arc', 'saw', 'polish', 'clean', 'furnace', 'spin', 'etch', 'strip', 'sputter', 'pellicle', 'die_attach', 'wire_bond', 'mold'].includes(sp.id)) {
        feBar(7, 67, 114, 7); stressBar(7, 75, 114, 7); progBar(7, 83, 114, 7);
      }
      // 签名仪表窗
      if (sp.id === 'arc') {
        slimBar(132, 83, 56, 7, '炉温', '—', 0, COL.HOT3, COL.HOT4, true);
      } else if (sp.id === 'saw') {
        slimBar(131, 77, 66, 6, '片盒 A', '—', 0, COL.GBLUE_K, COL.GBLUE_L, true);
        slimBar(131, 84, 66, 6, '片盒 B', '—', 0, COL.GBLUE_K, COL.GBLUE_L, true);
      } else if (sp.id === 'inspect') {
        slimBar(132, 78, 28, 7, '', pctTxt, progFrac, COL.SCR_G, COL.LASER_G, false);
        slimBar(169, 78, 28, 7, '', '—', 0, COL.SCR_A, COL.BRASS_H, false);
      } else if (sp.id === 'test') {
        progBar(131, 68, 66, 7);
        slimBar(131, 77, 66, 7, '良品率', '—', 0, COL.SCR_A, COL.BRASS_H, true);
      }
    }

    // EBEAM 芯片耐久 / 解锁 / 选中高亮 + 档位按钮
    if (sp.isEbeam) {
      const u = chipTierUnlocked(st);
      if (!st.chip) {
        stTxt('耐久 —', 152, 23, COL.INK_D, 5, 0, true);
        slimBar(152, 30, 49, 7, '', '—', 0, COL.SCR_G, COL.LASER_G, false);
      } else {
        stTxt(`耐久 ${st.chipDur}/${st.chipMax}`, 152, 23, COL.INK_D, 5, 0, true);
        slimBar(152, 30, 49, 7, '', `${st.chipDur}/${st.chipMax}`, st.chipDur / Math.max(1, st.chipMax), COL.SCR_G, COL.LASER_G, false);
      }
      stTxt('已解锁 ' + MICRON[u] + ' 档', 152, 40, COL.INK_SUB, 5, 0);
      const eff = stationEffTier(st);
      border(7 + eff * 29 - 1, 69, 29, 14, COL.HIGHLIGHT);
      for (let ti = 0; ti < 4; ti++) {
        const bx = 7 + ti * 29, by = 70, bw = 27, bh = 12;
        const unlocked = ti <= u, selected = ti === eff;
        const hov = unlocked && mouse.in && mouse.x >= bx && mouse.x < bx + bw && mouse.y >= by && mouse.y < by + bh;
        if (!unlocked) {
          plate(bx, by, bw, bh, finM, finE, finD, finE, 1);
          stTxt(MICRON[ti], bx + 9, by + 2, COL.INK_SUB, 5, 1, false);
          // ✕
          fill(bx + 19, by + 4, 2, 2, COL.INK_SUB); fill(bx + 21, by + 6, 2, 2, COL.INK_SUB);
          fill(bx + 23, by + 4, 2, 2, COL.INK_SUB); fill(bx + 21, by + 8, 2, 2, COL.INK_SUB);
        } else if (selected) {
          plate(bx, by, bw, bh, COL.BRASS_L, COL.COPPER_D, COL.BRASS_H, COL.BRASS_M, 1);
          for (let k = 0; k < 4; k++) fill(bx + 3, by + 3 + k, 4 - k, 1, COL.INK_D);
          stTxt(MICRON[ti], bx + 17, by + 2, COL.INK_D, 5, 1, true);
        } else {
          plate(bx, by, bw, bh, finL, finE, finH, finD, 1);
          if (hov) border(bx - 1, by - 1, bw + 2, bh + 2, COL.CREAM_HI);
          stTxt(MICRON[ti], bx + bw / 2, by + 2, COL.INK_D, 5, 1, true);
        }
      }
    }

    // 状态行
    const stt = stationStatus(st, sp);
    fill(7, 96, 5, 5, COL.INK_D);
    fill(8, 97, 3, 3, stt.running ? COL.SCR_G : COL.SCR_A);
    fill(8, 97, 3, 1, stt.running ? COL.LASER_G : COL.HOT4);
    stTxt(stt.statusTxt, 16, 96, COL.INK_D, 6, 0, true);
    stTxt(stt.structureTxt, sp.w - 7, 97, COL.INK_SUB, 5, 2, false, 100);

    // chips（原始语言键判点亮；译文用于显示）
    if (art.chipKeys && art.chipKeys.length) {
      const labels = art.chipKeys, rawKeys = art.chipKeysRaw || [];
      const gapMax = 2, maxW = sp.w - 14;
      const ws = labels.map(k => Math.max(10, Math.ceil(stTxtW(k, 5, false)) + 4));
      let total = ws.reduce((a, b) => a + b, 0) + gapMax * (labels.length - 1);
      const gap = total > maxW ? 1 : gapMax;
      let cx = 7; const cy = 106;
      for (let i = 0; i < labels.length; i++) {
        let cw = ws[i];
        if (cx + cw > 7 + maxW) cw = Math.max(4, 7 + maxW - cx);
        const on = stationChipOn(st, sp, rawKeys[i] || labels[i]);
        if (on) {
          fill(cx, cy, cw, 7, COL.INK_D); fill(cx + 1, cy + 1, cw - 2, 5, COL.ALARM); fill(cx + 1, cy + 1, cw - 2, 1, COL.HOT2);
          stTxt(labels[i], cx + cw / 2, cy + 1, COL.CREAM_HI, 5, 1, true, cw - 2);
        } else {
          fill(cx, cy, cw, 7, finE); fill(cx + 1, cy + 1, cw - 2, 5, finM);
          stTxt(labels[i], cx + cw / 2, cy + 1, COL.INK_D, 5, 1, false, cw - 2);
        }
        cx += cw + gap;
      }
    }

    // 底部按钮
    const rects = art.footRects, keys = art.footKeys;
    if (rects && rects.length >= 4 && keys) {
      const hasOut = stationHasOutput(st);
      let active = 0;
      if (!stt.running) {
        const rawK = art.footKeysRaw || keys;
        for (let i = 0; i < rawK.length; i++) if (rawK[i].endsWith('.pause')) { active = i; break; }
      }
      const count = Math.min(keys.length, Math.floor(rects.length / 4));
      for (let i = 0; i < count; i++) {
        const x = rects[i * 4], y = rects[i * 4 + 1], w = rects[i * 4 + 2], h = rects[i * 4 + 3];
        const isOut = i === art.footOutIndex;
        const hover = isOut && hasOut && mouse.in && mouse.x >= x && mouse.x < x + w && mouse.y >= y && mouse.y < y + h;
        plate(x, y, w, h, isOut && !hasOut ? finE : finL, hover ? COL.COPPER_D : finE, finH, finD, 1);
        let tx = x + art.footPad;
        if (i === active) {
          fill(tx, y + 5, 3, 3, stt.running ? COL.SCR_G : COL.SCR_A);
          fill(tx, y + 5, 3, 1, stt.running ? COL.LASER_G : COL.HOT4);
          tx += 6;
        }
        stTxt(keys[i], tx, y + 4, COL.INK_D, 6, 0, i === active, Math.max(4, (x + w - 2) - tx));
        if (isOut && hover) border(x, y, w, h, COL.HIGHLIGHT);
      }
    }

    // 运动示意（简化：区域炉 9 格 / 直拉炉晶棒）
    if (sp.isFurnace) {
      const zone = sp.id === 'zone';
      if (zone) {
        fill(130, 42, 68, 9, COL.INK_D);
        const baseCell = clamp(Math.round(st.control / 100 * 8), 0, 8);
        const wave = stt.running ? Math.round(Math.sin(t / 300)) : 0;
        const cellN = clamp(baseCell + wave, 0, 8);
        for (let i = 0; i < 9; i++) {
          const cx = 133 + i * 7, hot = i === cellN, mid = i >= 3 && i <= 5;
          fill(cx, 44, 5, 7, COL.INK_D); fill(cx + 1, 45, 3, 5, hot ? COL.HOT3 : (mid ? COL.COPPER_M : COL.GBLUE_D));
          fill(cx + 1, 45, 3, 1, hot ? COL.HOT4 : (mid ? COL.COPPER_L : COL.GBLUE_M));
        }
        const mcx = 133 + cellN * 7 + 2;
        fill(mcx - 3, 42, 6, 1, COL.SCR_A); fill(mcx - 1, 43, 2, 1, COL.SCR_A); fill(mcx - 1, 44, 2, 7, COL.SCR_A);
      } else {
        fill(180, 34, 7, 44, COL.INK_D);
        const frac = cl01(st.control / 100);
        const ty = clamp(80 - Math.round(frac * 46), 34, 77);
        const hh = 78 - ty;
        fill(181, ty, 6, hh, COL.INK_D); fill(182, ty, 4, hh, COL.GBLUE_K); fill(182, ty, 1, hh, COL.GBLUE_L); fill(186, ty, 1, hh, COL.GBLUE_D);
        fill(180, ty + 4, 6, 2, COL.GBLUE_K);
        if (ty > 34) { fill(182, 34, 4, ty - 34, COL.INK_D); if (ty > 35) fill(183, 35, 2, ty - 35, COL.STEEL_H); }
      }
      // 竖炉只读文字
      const rpm = st.rpmInput;
      const axisOk = st.powerOn && rpm >= 32;
      const feOk = st.powerOn && st.energy >= 64;
      let ftxt;
      if (st.structure === 2) ftxt = '结构不完整';
      else if (st.isFurnace && st.furnaceOk && false) ftxt = '待收获';
      else if (!axisOk && !feOk) ftxt = '缺轴 + 缺电';
      else if (!axisOk) ftxt = '缺轴（需 ≥32 RPM）';
      else if (!feOk) ftxt = '缺电（需 64 FE/t）';
      else if (zone) ftxt = stt.running ? '加热中' : '缺料';
      else ftxt = !st.chip && false ? '缺籽晶' : (stt.running ? '生长中' : '缺熔料');
      const struct = stt.structureTxt.replace('结构：', '');
      if (zone) {
        stTxt(`道次 ${st.furnaceProg}/${st.furnaceProgMax} · 转速 ${Math.round(rpm)} · ${ftxt}`, 127, 84, COL.INK_D, 4.5, 0, false, sp.w - 127 - 8);
        stTxt(`FE ${Math.round(st.energy)}/32000 · ${struct}`, 127, 89, COL.INK_D, 4.5, 0, false, sp.w - 127 - 8);
      } else {
        stTxt(`转速 ${Math.round(rpm)} · 绿区 ${st.bandMin}–${st.bandMax}`, 91, 77, COL.INK_D, 4, 0, false, 74);
        stTxt(`熔体 ${st.furnaceProg} 格 · 状态 ${ftxt}`, 91, 82, COL.INK_D, 4.5, 0, false, 74);
        stTxt(`FE ${Math.round(st.energy)}/32000 · ${struct}`, 91, 87, COL.INK_D, 4.5, 0, false, 74);
      }
    }

    // 槽位物品 + 鼠标携带
    drawSlots(st, FAM.station.slots(tab, st));
    drawCarried();
  },
};

/* ─────────────────────────────────────────────────────────────────────
   2. 8 台气体机 GasMachineScreen（含深冷空分塔「分离控制」模态）
   ───────────────────────────────────────────────────────────────────── */
function fluidName(id) {
  if (!id) return '—';
  if (DATA.fluids[id]) return DATA.fluids[id];
  if (id.indexOf(':') < 0) return DATA.fluids['unit_operations:' + id] || id;
  return id.split(':')[1];
}
function gasShort(row) { return DATA.gasAll[row] ? DATA.gasAll[row].short : ''; }
function gasTint(row) { return DATA.gasAll[row] ? DATA.gasAll[row].tint : '#9a9a9a'; }
const GAS_STATUS = ['idle', 'running', 'paused_heat', 'paused_stress', 'paused_fe',
  'waiting_output', 'unformed', 'missing_recipe', 'paused_coolant', 'paused_tool'];
function gasStatusText(st) {
  const key = GAS_STATUS[clamp(st.statusOrd || 0, 0, GAS_STATUS.length - 1)];
  return L['tooltip.unit_operations.gas_machine.status.' + key] || key;
}
function gasStatusColor(st) {
  if (st.structure === 2) return COL.RED_HI;
  if (st.structure === 0) return COL.AMBER;
  const ord = st.statusOrd || 0;
  if (ord === 1) return COL.GREEN_HI;
  return ord === 0 ? COL.TEXT : COL.AMBER;
}

// ── 深冷空分塔纯数学（镜像 CryoFractionation.plan / CryoSepLayout）──────
function permilleAfterExtraction(comp, amount, extracted, dropped) {
  let removed = 0;
  for (const k in extracted) removed += extracted[k] || 0;
  const remaining = amount - removed;
  if (remaining <= 0 || !comp) return {};
  const n = {}, keys = [];
  let total = 0;
  for (const k in comp) {
    const p = comp[k];
    if (!p || p <= 0) continue;
    if (dropped && dropped.has(k)) continue;
    const ni = amount * p - (extracted[k] || 0) * 1000;
    if (ni <= 0) continue;
    n[k] = ni; keys.push(k); total += ni;
  }
  if (total <= 0) return {};
  const out = {}, rems = {};
  let assigned = 0;
  for (const k of keys) {
    const q = n[k] * 1000 / total;
    out[k] = Math.floor(q);
    rems[k] = n[k] * 1000 - out[k] * total;
    assigned += out[k];
  }
  let deficit = 1000 - assigned;
  const order = keys.slice().sort((a, b) => (rems[b] - rems[a]) || (keys.indexOf(a) - keys.indexOf(b)));
  for (let i = 0; deficit > 0 && order.length; i++, deficit--) out[order[i % order.length]] += 1;
  const res = {};
  for (const g of DATA.gasAll) if (out[g.id] > 0) res[g.id] = out[g.id];
  for (const k of keys) if (!(k in res) && out[k] > 0) res[k] = out[k];
  return res;
}
function pickInputTank(inGas, targetGas) {
  let best = -1, bestP = -1, bestAmt = 1e9;
  for (let i = 0; i < inGas.length && i < 2; i++) {
    const t = inGas[i];
    if (!t || t.amt <= 0 || t.id !== 'mixed_gas' || !t.comp || !Object.keys(t.comp).length) continue;
    const p = t.comp[targetGas] || 0;
    if (best < 0 || p > bestP || (p === bestP && t.amt < bestAmt)) { best = i; bestP = p; bestAmt = t.amt; }
  }
  return best;
}
function canFitGasOutputs(outGas, cap, outputs) {
  const tanks = outGas.map(t => ({ id: t.amt > 0 ? t.id : '', amt: t.amt }));
  for (const o of outputs) {
    let need = o.amount;
    for (const t of tanks) if (t.amt > 0 && t.id === o.id && t.amt < cap) {
      const add = Math.min(cap - t.amt, need); t.amt += add; need -= add;
    }
    for (const t of tanks) if (t.amt === 0 && need > 0) {
      t.id = o.id; const add = Math.min(cap, need); t.amt += add; need -= add;
    }
    if (need > 0) return false;
  }
  return true;
}
function applyGasOutputs(outGas, cap, outputs) {
  for (const o of outputs) {
    let need = o.amount;
    for (const t of outGas) if (t.amt > 0 && t.id === o.id && t.amt < cap) {
      const add = Math.min(cap - t.amt, need); t.amt += add; need -= add;
      if (o.comp && Object.keys(o.comp).length) t.comp = o.comp;
    }
    for (const t of outGas) if (t.amt === 0 && need > 0) {
      t.id = o.id; const add = Math.min(cap, need); t.amt += add; need -= add;
      t.comp = o.comp || {};
    }
  }
}
function cryoPlan(inGas, targetRow, mask, outGas, outCap) {
  const tGas = DATA.gasAll[targetRow].id;
  const ti = pickInputTank(inGas, tGas);
  if (ti < 0) return { reject: 'NO_MIXED_GAS', targetRow: targetRow };
  const tank = inGas[ti], batch = tank.amt, comp = tank.comp;
  if (!(comp[tGas] > 0)) return { reject: 'TARGET_ABSENT', tank: ti, batch: batch, targetRow: targetRow };
  const targetAmount = Math.floor(batch * comp[tGas] / 1000);
  if (targetAmount <= 0) return { reject: 'TOO_DILUTE', tank: ti, batch: batch, targetRow: targetRow };
  let m = (mask & ((1 << 18) - 1)) & ~(1 << targetRow);
  const vents = {}, extracted = {}, dropped = new Set();
  for (let row = 0; row < 18; row++) {
    if (!(m & (1 << row))) continue;
    const g = DATA.gasAll[row].id;
    if (g === tGas) continue;
    const p = comp[g] || 0;
    if (p <= 0) continue;
    const vent = Math.floor(batch * p / 1000);
    if (vent <= 0) continue;
    vents[g] = vent; extracted[g] = vent; dropped.add(g);
  }
  extracted[tGas] = targetAmount;
  let ventTotal = 0;
  for (const k in vents) ventTotal += vents[k];
  let remAmt = batch - targetAmount - ventTotal;
  let remComp = {};
  if (remAmt > 0) {
    remComp = permilleAfterExtraction(comp, batch, extracted, dropped);
    if (!Object.keys(remComp).length) {
      const ks = Object.keys(vents);
      if (ks.length) { const tk = ks[ks.length - 1]; vents[tk] += remAmt; ventTotal += remAmt; }
      remAmt = 0;
    }
  }
  if (remAmt <= 0) { remAmt = 0; remComp = {}; }
  const outputs = [];
  if (targetAmount > 0) outputs.push({ id: tGas, amount: targetAmount, comp: {} });
  if (remAmt > 0) outputs.push({ id: 'mixed_gas', amount: remAmt, comp: remComp });
  if (!canFitGasOutputs(outGas, outCap, outputs)) {
    return { reject: 'OUTPUT_FULL', tank: ti, batch: batch, targetRow: targetRow,
      targetAmount: targetAmount, remAmt: remAmt, remComp: remComp, vents: vents, outputs: [] };
  }
  return { reject: 'NONE', tank: ti, batch: batch, targetRow: targetRow, targetAmount: targetAmount,
    remAmt: remAmt, remComp: remComp, vents: vents, outputs: outputs };
}
function cryoFmt(key, args) {
  let s = L[key] || key;
  for (const a of args) s = s.replace('%s', a);
  return s;
}
function allocMb(amount, comp) {
  const keys = Object.keys(comp || {}).filter(k => comp[k] > 0);
  if (!amount || !keys.length) return [];
  const floors = {}, rems = {};
  let assigned = 0;
  for (const k of keys) {
    const q = amount * comp[k];
    floors[k] = Math.floor(q / 1000); rems[k] = q % 1000; assigned += floors[k];
  }
  let deficit = amount - assigned;
  const order = keys.slice().sort((a, b) => (rems[b] - rems[a]) || (keys.indexOf(a) - keys.indexOf(b)));
  for (let i = 0; deficit > 0 && order.length; i++, deficit--) floors[order[i % order.length]] += 1;
  return keys.map(k => ({ g: k, mb: floors[k] })).filter(x => x.mb > 0);
}
function cryoWrap(prefix, tokens, sep, avail) {
  const sc = 7.6 / 9;
  const lines = [];
  let cur = prefix, first = true;
  const cont = '  ' + sep.trim();
  for (const t of tokens) {
    const cand = cur + (first ? t : sep + t);
    if (txtW(cand, sc, false) > avail && cur !== prefix) { lines.push(cur); cur = cont + t; }
    else cur = cand;
    first = false;
  }
  if (cur) lines.push(cur);
  return lines;
}
function cryoResultLines(plan) {
  const out = [];
  const avail = 134;
  if (!plan || plan.reject === 'NO_MIXED_GAS') {
    out.push({ text: L['gui.unit_operations.cryo_sep.wait1'], kind: 'HINT' });
    out.push({ text: L['gui.unit_operations.cryo_sep.wait2'], kind: 'HINT' });
    return out;
  }
  const ts = gasShort(plan.targetRow);
  if (plan.reject === 'TARGET_ABSENT') {
    out.push({ text: cryoFmt('gui.unit_operations.cryo_sep.absent_fmt', [ts]), kind: 'WARN' });
    out.push({ text: cryoFmt('gui.unit_operations.cryo_sep.absent2', [ts]), kind: 'HINT' });
    return out;
  }
  if (plan.reject === 'TOO_DILUTE') {
    out.push({ text: L['gui.unit_operations.cryo_sep.dilute1'], kind: 'WARN' });
    out.push({ text: L['gui.unit_operations.cryo_sep.dilute2'], kind: 'HINT' });
    return out;
  }
  if (plan.reject === 'OUTPUT_FULL') {
    out.push({ text: L['gui.unit_operations.cryo_sep.full1'], kind: 'WARN' });
    out.push({ text: L['gui.unit_operations.cryo_sep.full2'], kind: 'HINT' });
    return out;
  }
  out.push({ text: cryoFmt('gui.unit_operations.cryo_sep.pure_fmt', [ts, plan.targetAmount]), kind: 'PURE' });
  let restLines = [];
  if (plan.remAmt > 0) {
    const rc = plan.remComp || {};
    const keys = Object.keys(rc);
    if (keys.length === 1) {
      restLines.push(cryoFmt('gui.unit_operations.cryo_sep.rest_one_fmt', [gasShort(gasRowOf(keys[0])), plan.remAmt]));
    } else {
      const tokens = allocMb(plan.remAmt, rc).map(x => gasShort(gasRowOf(x.g)) + ' ' + x.mb);
      const prefix = cryoFmt('gui.unit_operations.cryo_sep.rest_multi_prefix', [plan.remAmt]);
      restLines = cryoWrap(prefix, tokens, ' · ', avail);
      if (restLines.length > 3) restLines = cryoWrap(prefix, tokens, ' ', avail);
      if (restLines.length > 4) restLines = [prefix + tokens.join(' ')];
    }
  } else restLines.push(L['gui.unit_operations.cryo_sep.rest_empty']);
  let ventLines = [];
  const vkeys = Object.keys(plan.vents || {});
  if (vkeys.length) {
    const tokens = vkeys.map(k => gasShort(gasRowOf(k)) + ' ' + plan.vents[k]);
    const prefix = L['gui.unit_operations.cryo_sep.vent_prefix'];
    ventLines = cryoWrap(prefix, tokens, ' · ', avail);
    if (ventLines.length > 2) ventLines = [prefix + tokens.join(' ')];
    const last = ventLines.length - 1;
    ventLines[last] = ventLines[last] + L['gui.unit_operations.cryo_sep.mb_suffix'];
  } else ventLines.push(L['gui.unit_operations.cryo_sep.vent_none']);
  let guard = 0;
  while (1 + restLines.length + ventLines.length > 8 && guard++ < 8) {
    if (ventLines.length > 1) {
      const tokens = vkeys.map(k => gasShort(gasRowOf(k)) + ' ' + plan.vents[k]);
      ventLines = [L['gui.unit_operations.cryo_sep.vent_prefix'] + tokens.join(' ') + L['gui.unit_operations.cryo_sep.mb_suffix']];
    } else if (restLines.length > 1) {
      const tokens = allocMb(plan.remAmt, plan.remComp || {}).map(x => gasShort(gasRowOf(x.g)) + ' ' + x.mb);
      restLines = [cryoFmt('gui.unit_operations.cryo_sep.rest_multi_prefix', [plan.remAmt]) + tokens.join(' ')];
    } else break;
  }
  for (const s of restLines) out.push({ text: s, kind: 'LINE' });
  for (const s of ventLines) out.push({ text: s, kind: 'VENT' });
  return out.slice(0, 8);
}
function gasRowOf(id) {
  for (let i = 0; i < DATA.gasAll.length; i++) if (DATA.gasAll[i].id === id) return i;
  return -1;
}
function allocMbOne(amount, comp, key) {
  let tot = 0; for (const k in comp) tot += comp[k];
  if (tot <= 0) return 0;
  return Math.floor(amount * comp[key] / tot);
}
function cryoEntryText(st) {
  const target = clamp(st.sepTarget, 0, 7);
  const t = gasShort(target);
  const names = [];
  for (let k = 0; k < 18; k++) {
    if (k === target || !(st.sepDiscard & (1 << k))) continue;
    names.push(gasShort(k));
  }
  const disc = names.length ? names.join(' ') : L['gui.unit_operations.cryo_sep.entry_none'];
  return cryoFmt('gui.unit_operations.cryo_sep.entry_fmt', [t, disc]);
}
// CryoSepLayout 纯函数
const SEP = {
  PANEL_W: 176, EDGE: 2, TITLE_H: 18, TITLE_X: 12, TITLE_Y: 5,
  BAR_X: 14, BAR_Y: 34, BAR_W: 148, BAR_H: 9, BAR_SEG_GAP: 1, BAR_MIN_SEG: 3,
  GROOVE_X: 14, GROOVE_Y: 50, GROOVE_W: 148, GROOVE_H: 164,
  ROW_Y0: 53, ROW_H: 18, ROW_PITCH: 20, VISIBLE_ROWS: 8, MAX_SCROLL: 10,
  PLATE_X: 17, PLATE_W: 66, SEP_TILE_X: 85, VENT_TILE_X: 121, TILE_W: 34, TILE_H: 18,
  BAR_TINT_X: 21, FORMULA_X: 26, AMT_RX: 81,
  SB_X: 156, SB_W: 3, SB_Y0: 53, SB_H: 158, SB_THUMB_H: 70,
  RES_X: 14, RES_Y: 218, RES_W: 148, RES_LINE_DY0: 18, RES_LINE_PITCH: 11,
  HINT_X: 14, HINT_W: 92, HINT_H: 16, CLOSE_X: 110, CLOSE_W: 52, CLOSE_H: 16, BOTTOM_GAP: 4,
  BOTTOM_MARGIN: 14, RES_BASE_SLOTS: 4, RES_MAX_LINES: 8,
  COL_FACE: '#e6e1d3', COL_HI: '#f2eee3', COL_EDGE: '#26231f', COL_TITLE_BG: '#3a3631',
  COL_TITLE_TEXT: '#f2eee3', COL_LABEL: '#26231f', COL_HINT: '#4a453e', COL_GROOVE: '#bdb6a3',
  COL_GROOVE_SHADOW: '#a29a86', COL_SLOT: '#d5cfbe', COL_SLOT_EDGE: '#7c7768',
  COL_SELECT: '#c4602a', COL_SELECT_EDGE: '#96481e', COL_SELECT_TEXT: '#f2eee3',
  COL_BTN: '#d5cfbe', COL_BTN_EDGE: '#26231f', COL_BTN_TEXT: '#26231f',
  COL_CURRENT_BG: '#f2eee3', COL_CURRENT_EDGE: '#4a453e', COL_DISCARD: '#4a453e',
  COL_DISCARD_EDGE: '#26231f', COL_DISCARD_TEXT: '#f2eee3', COL_LOCKED: '#bdb6a3', COL_DIM: '#847e71',
};
function sepResHFor(n) { return Math.round(SEP.RES_LINE_DY0 - SEP.RES_LINE_PITCH + 4 + 5 + SEP.RES_LINE_PITCH * Math.max(4, n)); }
function sepBottomY(n) { return SEP.RES_Y + sepResHFor(n) + SEP.BOTTOM_GAP; }
function sepPanelH(n) { return sepBottomY(n) + SEP.HINT_H + SEP.BOTTOM_MARGIN; }
function sepClampScroll(s) { return clamp(s, 0, SEP.MAX_SCROLL); }
function sepThumbY(s) { return SEP.SB_Y0 + Math.round((SEP.SB_H - SEP.SB_THUMB_H) * (sepClampScroll(s) / SEP.MAX_SCROLL)); }
function sepScrollFromThumb(top) {
  const t = clamp(top, SEP.SB_Y0, SEP.SB_Y0 + SEP.SB_H - SEP.SB_THUMB_H);
  return sepClampScroll(Math.round((t - SEP.SB_Y0) * SEP.MAX_SCROLL / (SEP.SB_H - SEP.SB_THUMB_H)));
}
function sepRowVisAt(lx, ly) {
  if (lx < SEP.GROOVE_X || lx >= SEP.GROOVE_X + SEP.GROOVE_W) return -1;
  if (ly < SEP.ROW_Y0 || ly >= SEP.ROW_Y0 + (SEP.VISIBLE_ROWS - 1) * SEP.ROW_PITCH + SEP.ROW_H) return -1;
  const rel = ly - SEP.ROW_Y0;
  const vis = Math.floor(rel / SEP.ROW_PITCH);
  if (vis < 0 || vis >= SEP.VISIBLE_ROWS || rel - vis * SEP.ROW_PITCH >= SEP.ROW_H) return -1;
  return vis;
}
function inRect(x, y, rx, ry, rw, rh) {
  const hit = x >= rx && x < rx + rw && y >= ry && y < ry + rh;
  if (hit && _captureRects && !_hitRectCapture) _hitRectCapture = { x: rx, y: ry, w: rw, h: rh };
  return hit;
}
function mixHex(a, b, t) {
  const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
  const r = Math.round(((pa >> 16) & 255) + ((((pb >> 16) & 255) - ((pa >> 16) & 255)) * t));
  const g = Math.round(((pa >> 8) & 255) + ((((pb >> 8) & 255) - ((pa >> 8) & 255)) * t));
  const bl = Math.round((pa & 255) + (((pb & 255) - (pa & 255)) * t));
  return '#' + ((1 << 24) | (r << 16) | (g << 8) | bl).toString(16).slice(1);
}
function orderedComp(comp) {
  const out = {};
  for (const g of DATA.gasAll) if (comp && comp[g.id] > 0) out[g.id] = comp[g.id];
  return out;
}
function compLine(comp, amount) {
  const keys = Object.keys(comp);
  if (!keys.length) return '';
  const items = allocMb(amount, comp);
  if (!items.length) return '';
  if (items.length === 1) return gasShort(gasRowOf(items[0].g)) + ' ' + items[0].mb + ' mB';
  const full = items.map(x => gasShort(gasRowOf(x.g)) + ' ' + x.mb).join(' · ') + ' mB';
  const sc = 6.2 / 9;
  return txtW(full, sc, false) <= 170 ? full : items.map(x => gasShort(gasRowOf(x.g)) + ' ' + x.mb).join(' ') + ' mB';
}
function gasModalGeom(st, tab) {
  const plan = cryoPlan(st.inGas, st.sepTarget, st.sepDiscard, st.outGas, tab.spec.outCap);
  const lines = cryoResultLines(plan);
  const nslots = Math.max(4, lines.length);
  const ph = sepPanelH(nslots);
  const imageH = tabHeight(tab);
  return { plan: plan, lines: lines, nslots: nslots, ph: ph, ox: 10, oy: Math.floor((imageH - ph) / 2) };
}
function gasCanCraft(st, sp) {
  const rec = sp.recipe;
  if (!rec) return false;
  for (const it of rec.inItems) if (countItem(st.in, it.id) < it.count) return false;
  for (const g of rec.inGases) {
    const gg = g.id.split(':').pop();
    if (!st.inGas.some(t => t.amt >= g.amount && (t.id === gg || (gg === 'mixed_gas' && t.id === 'mixed_gas')))) return false;
  }
  for (const f of rec.inFluids) {
    if (!st.inFluid.some(t => t.amt >= f.amount && t.id === f.id)) return false;
  }
  return true;
}
function gasOutputsFit(st, sp) {
  const rec = sp.recipe;
  if (!rec) return true;
  for (const it of rec.outItems) {
    let ok = false;
    for (const s of st.out) if (!s || (s.id === it.id && s.count + it.count <= 64)) { ok = true; break; }
    if (!ok) return false;
  }
  const outs = rec.outGases.map(g => ({ id: g.id.split(':').pop(), amount: g.amount }));
  if (outs.length && !canFitGasOutputs(st.outGas, sp.outCap, outs)) return false;
  for (const f of rec.outFluids) {
    if (st.outFluid.length === 0) return false;
    let ok = false;
    for (const t of st.outFluid) if (!t.amt || (t.id === f.id && t.amt + f.amount <= 4000)) { ok = true; break; }
    if (!ok) return false;
  }
  return true;
}
function gasStep(tab, st, dt) {
  const sp = tab.spec;
  if (sp.sep) {
    st.sepTank = pickInputTank(st.inGas, DATA.gasAll[clamp(st.sepTarget, 0, 7)].id);
    const plan = cryoPlan(st.inGas, st.sepTarget, st.sepDiscard, st.outGas, sp.outCap);
    const rec = sp.recipe;
    const feOk = st.powerOn && st.energy >= Math.ceil(rec.fe / rec.ticks);
    const stressOk = st.powerOn && st.stressOk;
    const can = st.structure === 1 && feOk && stressOk && plan.reject === 'NONE';
    st.running = can && st.progress < st.required;
    if (can) {
      st.progress += dt * (st.required / 4);
      if (st.progress >= st.required) {
        const tank = st.inGas[plan.tank];
        tank.amt -= plan.batch;
        if (tank.amt <= 0) { tank.amt = 0; tank.id = ''; tank.comp = {}; }
        applyGasOutputs(st.outGas, sp.outCap, plan.outputs);
        st.energy = Math.max(0, st.energy - rec.fe);
        st.progress = 0;
        log(`模拟分离完成（${gasShort(plan.targetRow)} 目标）：进罐 -${plan.batch} mB → ` +
          plan.outputs.map(o => fluidName(o.id) + ' ' + o.amount + ' mB' + (o.comp && Object.keys(o.comp).length ? '（' + compLine(o.comp, o.amount) + '）' : '')).join(' + ') +
          (Object.keys(plan.vents).length ? '；放空 ' + Object.keys(plan.vents).join(' ') : ''), 'ok');
      }
    } else if (!can) {
      st.progress = Math.min(st.progress, st.required);
    }
    // 状态序数
    if (st.structure === 0) st.statusOrd = 0;
    else if (st.structure === 2) st.statusOrd = 6;
    else if (!stressOk) st.statusOrd = 3;
    else if (!feOk) st.statusOrd = 4;
    else if (plan.reject === 'OUTPUT_FULL') st.statusOrd = 5;
    else if (plan.reject !== 'NONE') st.statusOrd = 0;
    else st.statusOrd = st.running ? 1 : 0;
    return;
  }
  // 普通气体机状态机
  const rec = sp.recipe;
  const fePerTick = rec.fe > 0 ? Math.ceil(rec.fe / Math.max(1, rec.ticks)) : 0;
  const feOk = st.powerOn && st.energy >= fePerTick;
  const stressOk = st.powerOn && st.stressOk;
  const heatOk = rec.heat === '—' || st.powerOn;
  const hasIn = gasCanCraft(st, sp);
  const fit = gasOutputsFit(st, sp);
  let status = 0;
  if (st.structure === 0) status = 0;
  else if (st.structure === 2) status = 6;
  else if (!feOk) status = 4;
  else if (!stressOk) status = 3;
  else if (!heatOk) status = 2;
  else if (!hasIn) status = 0;
  else if (!fit) status = 5;
  else status = 1;
  st.statusOrd = status;
  st.running = status === 1;
  if (st.running) {
    st.progress += dt * (st.required / 4);
    if (st.progress >= st.required) {
      for (const it of rec.inItems) consumeItem(st.in, it.id, it.count);
      for (const g of rec.inGases) {
        const gg = g.id.split(':').pop();
        const tank = st.inGas.find(t => t.amt >= g.amount && t.id === gg);
        if (tank) { tank.amt -= g.amount; if (tank.amt <= 0) { tank.amt = 0; tank.id = ''; tank.comp = {}; } }
      }
      for (const f of rec.inFluids) {
        const tank = st.inFluid.find(t => t.amt >= f.amount && t.id === f.id);
        if (tank) { tank.amt -= f.amount; if (tank.amt <= 0) { tank.amt = 0; tank.id = ''; } }
      }
      for (const it of rec.outItems) pushStack(st.out, it.id, it.count);
      const outG = rec.outGases.map(g => ({ id: g.id.split(':').pop(), amount: g.amount }));
      if (outG.length) applyGasOutputs(st.outGas, sp.outCap, outG);
      for (const f of rec.outFluids) {
        const tank = st.outFluid.find(t => !t.amt || t.id === f.id);
        if (tank) { tank.id = f.id; tank.amt = Math.min(4000, tank.amt + f.amount); }
      }
      if (rec.fe > 0) st.energy = Math.max(0, st.energy - rec.fe);
      st.progress = 0;
      log(`模拟完成：${itemName(rec.inItems[0] ? rec.inItems[0].id : (rec.inGases[0] ? rec.inGases[0].id : rec.inFluids[0] ? rec.inFluids[0].id : '进气'))} → ` +
        rec.outItems.map(i => itemName(i.id) + '×' + i.count).concat(rec.outGases.map(g => fluidName(g.id) + ' ' + g.amount + ' mB')).concat(rec.outFluids.map(f => fluidName(f.id) + ' ' + f.amount + ' mB')).join(' + '), 'ok');
    }
  }
}

FAM.gas = {
  init(tab) {
    const sp = tab.spec, rec = sp.recipe;
    const st = {
      inv: new Array(36).fill(null), in: new Array(4).fill(null), out: new Array(4).fill(null),
      energy: 16000, progress: 0, required: Math.max(20, rec ? rec.ticks : 100),
      structure: 1, mismatch: 2, powerOn: true, stressOk: true, running: false, statusOrd: 1,
      inGas: [], outGas: [], inFluid: [], outFluid: [],
      sepTarget: 1, sepDiscard: 1 << 2, sepTank: -1, sepOpen: false, sepScroll: 0,
    };
    if (sp.sep) {
      st.inGas = [
        { amt: 4000, id: 'mixed_gas', comp: { nitrogen: 780, oxygen: 210, argon: 9, carbon_dioxide: 1 } },
        { amt: 2400, id: 'mixed_gas', comp: { nitrogen: 700, oxygen: 250, argon: 40, carbon_dioxide: 10 } },
      ];
      st.outGas = [
        { amt: 1200, id: 'oxygen', comp: {} },
        { amt: 800, id: 'mixed_gas', comp: { nitrogen: 930, oxygen: 45, argon: 20, carbon_dioxide: 5 } },
      ];
      st.inFluid = [{ amt: 0, id: '' }];
      st.outFluid = [];
      st.required = 200;
      st.progress = 0;
    } else {
      st.inGas = [0, 1].map(() => ({ amt: 0, id: '', comp: {} }));
      st.outGas = [0, 1].map(() => ({ amt: 0, id: '', comp: {} }));
      st.inFluid = [];
      for (let i = 0; i < sp.rows.inFluid; i++) st.inFluid.push({ amt: 0, id: '' });
      for (let i = 0; i < sp.rows.outFluid; i++) st.outFluid.push({ amt: 0, id: '' });
      // 按配方预填
      rec.inGases.forEach((g, i) => {
        if (i < 2) st.inGas[i] = { amt: Math.max(g.amount * 2, 2000), id: g.id.split(':').pop(), comp: {} };
      });
      rec.inFluids.forEach((f, i) => {
        if (i < st.inFluid.length) st.inFluid[i] = { amt: Math.max(f.amount, 2000), id: f.id };
      });
      rec.outGases.forEach((g, i) => {
        if (i < 2) st.outGas[i] = { amt: 0, id: '', comp: {} };
      });
      let k = 0;
      for (const it of rec.inItems) if (k < 4) st.in[k++] = mkStack(it.id, Math.max(it.count, 4));
      if (rec.outItems.length && rec.outItems[0].id) st.out[0] = mkStack(rec.outItems[0].id, rec.outItems[0].count);
    }
    return st;
  },
  onEnter(tab, st) { dragSep = false; },
  slots(tab, st) {
    const defs = [];
    for (let i = 0; i < 4; i++) defs.push(mkSlot(st, 9 + i * 18, 25, 'input', st.in, i, '输入槽 ' + (i + 1)));
    for (let i = 0; i < 4; i++) defs.push(mkSlot(st, 109 + i * 18, 25, 'out', st.out, i, '输出槽 ' + (i + 1)));
    return defs.concat(invSlots(st, 10, tab.spec.panelH + 10));
  },
  click(tab, st, x, y, button) {
    const sp = tab.spec;
    if (!sp.sep) return false;
    if (st.sepOpen) {
      const g = gasModalGeom(st, tab);
      const sx = x - g.ox, sy = y - g.oy;
      const by = sepBottomY(g.nslots);
      if (inRect(sx, sy, SEP.CLOSE_X, by, SEP.CLOSE_W, SEP.CLOSE_H)) {
        st.sepOpen = false; dragSep = false;
        log('分离控制模态：关闭（sepOpen=false，纯客户端状态）', 's');
        return true;
      }
      const inside = sx >= 0 && sx < SEP.PANEL_W && sy >= 0 && sy < sepPanelH(g.nslots);
      if (inside) {
        if (button === 0) {
          if (sx >= SEP.SB_X - 2 && sx < SEP.SB_X + SEP.SB_W + 2 && sy >= SEP.SB_Y0 && sy < SEP.SB_Y0 + SEP.SB_H) {
            dragSep = true;
            st.sepScroll = sepScrollFromThumb(sy - SEP.SB_THUMB_H / 2);
            return true;
          }
          const vis = sepRowVisAt(sx, sy);
          if (vis >= 0) {
            const k = sepClampScroll(st.sepScroll) + vis;
            if (k < 18) {
              const rowY = SEP.ROW_Y0 + vis * SEP.ROW_PITCH;
              if (inRect(sx, sy, SEP.SEP_TILE_X, rowY, SEP.TILE_W, SEP.TILE_H)) {
                if (k < 8 && k !== st.sepTarget) {
                  st.sepTarget = k;
                  log(`点击行 ${k}「分出」(${gasShort(k)}) → <span class="b">按钮 id=${k}</span> → <span class="s">clickMenuButton(${k})</span> → setSepTarget(${k})`, 'ok');
                } else if (k >= 8) {
                  log(`点击行 ${k}「分出」→ 不可分种（行 ≥ 8）：无命中，不发包`, '');
                } else if (k === st.sepTarget) {
                  log(`点击行 ${k}「分出」→ 已是当前目标：按钮不命中 / 不发包`, '');
                }
              } else if (inRect(sx, sy, SEP.VENT_TILE_X, rowY, SEP.TILE_W, SEP.TILE_H)) {
                if (k !== st.sepTarget) {
                  st.sepDiscard ^= (1 << k);
                  log(`点击行 ${k}「放掉」(${gasShort(k)}) → <span class="b">按钮 id=${8 + k}</span> → <span class="s">clickMenuButton(${8 + k})</span> → toggleSepDiscard(${k}) → mask=0x${(st.sepDiscard >>> 0).toString(16)}`, 'ok');
                } else {
                  log(`点击行 ${k}「放掉」→ 目标行不可放掉：按钮不命中 / 不发包`, '');
                }
              }
            }
          }
        }
        return true;
      }
      return true; // 点模态外：不关闭不透传
    }
    // 入口按钮 (8,187,180,16)
    if (button === 0 && inRect(x, y, 8, 187, 180, 16)) {
      st.sepOpen = true;
      st.sepScroll = sepClampScroll(st.sepTarget - 2);
      log(`点击入口「${cryoEntryText(st)}」→ sepOpen=true（客户端模态，不发包）；sepScroll=${st.sepScroll}`, 's');
      return true;
    }
    return false;
  },
  hover(tab, st, x, y) {
    const sp = tab.spec;
    if (!sp.sep) return null;
    if (st.sepOpen) {
      const g = gasModalGeom(st, tab);
      const sx = x - g.ox, sy = y - g.oy;
      const by = sepBottomY(g.nslots);
      if (inRect(sx, sy, SEP.CLOSE_X, by, SEP.CLOSE_W, SEP.CLOSE_H)) return '关闭分离控制';
      const vis = sepRowVisAt(sx, sy);
      if (vis >= 0) {
        const k = sepClampScroll(st.sepScroll) + vis;
        if (k < 18) {
          const rowY = SEP.ROW_Y0 + vis * SEP.ROW_PITCH;
          if (inRect(sx, sy, SEP.SEP_TILE_X, rowY, SEP.TILE_W, SEP.TILE_H))
            return k < 8 ? `分出 ${gasShort(k)}（按钮 id=${k}${k === st.sepTarget ? '，当前目标不可点' : ''}）` : '不可分种（只能放掉 / 留余气）';
          if (inRect(sx, sy, SEP.VENT_TILE_X, rowY, SEP.TILE_W, SEP.TILE_H))
            return k === st.sepTarget ? '目标行不可放掉' : `放掉 ${gasShort(k)}（按钮 id=${8 + k}）`;
        }
      }
      return null;
    }
    if (inRect(x, y, 8, 187, 180, 16)) return '打开「分离控制」模态（点击）';
    return null;
  },
  wheel(tab, st, x, y, dy) {
    if (!tab.spec.sep || !st.sepOpen) return false;
    const g = gasModalGeom(st, tab);
    const sx = x - g.ox, sy = y - g.oy;
    if (sx >= 0 && sx < SEP.PANEL_W && sy >= 0 && sy < sepPanelH(g.nslots)) {
      const dir = dy > 0 ? 1 : (dy < 0 ? -1 : 0);   // 浏览器 deltaY>0 = 滚轮向下 → 列表向下滚
      if (dir) st.sepScroll = sepClampScroll(st.sepScroll + dir);
      return true;
    }
    return false;
  },
  drag(tab, st, x, y) {
    if (!st.sepOpen || !dragSep) return;
    const g = gasModalGeom(st, tab);
    st.sepScroll = sepScrollFromThumb(y - g.oy - SEP.SB_THUMB_H / 2);
  },
  demo(tab, st) {
    const sp = tab.spec, rec = sp.recipe;
    const list = [
      { label: '补满气罐 / FE', fn: () => {
        st.energy = 20000;
        if (sp.sep) {
          st.inGas[0] = { amt: 4000, id: 'mixed_gas', comp: { nitrogen: 780, oxygen: 210, argon: 9, carbon_dioxide: 1 } };
          st.inGas[1] = { amt: 2400, id: 'mixed_gas', comp: { nitrogen: 700, oxygen: 250, argon: 40, carbon_dioxide: 10 } };
          log('演示：重置两只混合气进气罐（4000 / 2400 mB）· FE=20000', 's');
        } else {
          rec.inGases.forEach((g, i) => { if (i < 2) st.inGas[i] = { amt: Math.max(g.amount * 2, 2000), id: g.id.split(':').pop(), comp: {} }; });
          rec.inFluids.forEach((f, i) => { if (i < st.inFluid.length) st.inFluid[i] = { amt: Math.max(f.amount, 2000), id: f.id }; });
          if (!rec.inGases.length && rec.inFluids.length === 0) st.inGas[0] = { amt: 2000, id: 'oxygen', comp: {} };
          rec.inItems.forEach((it, i) => { if (i < 4) st.in[i] = mkStack(it.id, Math.max(it.count, 4)); });
          log('演示：补满进气罐 / 进液罐 / 输入槽 · FE=20000', 's');
        }
      } },
      { label: '电源 / 应力：' + (st.powerOn ? '正常' : '断开'), on: !st.powerOn, fn: () => { st.powerOn = !st.powerOn; st.stressOk = st.powerOn; log('演示：电源/应力' + (st.powerOn ? '恢复' : '断开'), 's'); } },
      { label: '结构：' + (st.structure === 0 ? '待核对' : st.structure === 1 ? '已成型' : '未成型'), fn: () => { st.structure = (st.structure + 1) % 3; log('演示：结构状态 → ' + st.structure, 's'); } },
      { label: '清空输出 / 进度', fn: () => { st.out.fill(null); st.outGas.forEach(t => { t.amt = 0; t.id = ''; t.comp = {}; }); st.outFluid.forEach(t => { t.amt = 0; t.id = ''; }); st.progress = 0; log('演示：清空输出与进度', 's'); } },
      { label: '清空日志', fn: clearLogBtn },
    ];
    return list;
  },
  palette(tab, st) {
    const sp = tab.spec, rec = sp.recipe, out = ['unit_operations:gas_bottle', 'unit_operations:quartz_dust', 'unit_operations:silicon_ingot'];
    if (rec) {
      rec.inItems.forEach(i => out.push(i.id));
      rec.outItems.forEach(i => out.push(i.id));
    }
    return out;
  },
  kv(tab, st) {
    const sp = tab.spec, rec = sp.recipe;
    const tankTxt = (t) => t.amt > 0 ? `${t.id ? fluidName(t.id) : '空'} ${t.amt} mB` : '空';
    let rows = '';
    st.inGas.forEach((t, i) => rows += `<div class="k">进气罐 ${i + 1}</div><div class="v">${tankTxt(t)}${t.comp && Object.keys(t.comp).length ? '（' + compLine(t.comp, t.amt) + '）' : ''}</div>`);
    st.outGas.forEach((t, i) => rows += `<div class="k">出气罐 ${i + 1}</div><div class="v">${tankTxt(t)} / ${sp.outCap}${t.comp && Object.keys(t.comp).length ? '（' + compLine(t.comp, t.amt) + '）' : ''}</div>`);
    st.inFluid.forEach((t, i) => rows += `<div class="k">进液罐 ${i + 1}</div><div class="v">${tankTxt(t)} / 4000</div>`);
    st.outFluid.forEach((t, i) => rows += `<div class="k">出液罐 ${i + 1}</div><div class="v">${tankTxt(t)} / 4000</div>`);
    const ins = st.in.map((s, i) => s ? `[${i + 1}] ${itemName(s.id)}×${s.count}` : null).filter(Boolean).join('，') || '（空）';
    const outs = st.out.map((s, i) => s ? `[${i + 1}] ${itemName(s.id)}×${s.count}` : null).filter(Boolean).join('，') || '（空）';
    let extra = '';
    if (sp.sep) {
      extra += `<div class="k">分离目标</div><div class="v">${st.sepTarget} · ${gasShort(st.sepTarget)} · 放掉掩码 0x${(st.sepDiscard >>> 0).toString(16)} · 进气罐 #${st.sepTank + 1}</div>`;
      extra += `<div class="k">模态</div><div class="v">${st.sepOpen ? '打开（sepScroll=' + st.sepScroll + '）' : '关闭'}</div>`;
    }
    return `
      <div class="k">机器</div><div class="v">${sp.zh}（${sp.id}）${sp.sep ? ' · 通用分离塔' : ''}</div>
      <div class="k">状态</div><div class="v">${gasStatusText(st)} · LED ${gasStatusColor(st) === COL.GREEN_HI ? '绿' : (gasStatusColor(st) === COL.TEXT ? '纸色' : '琥珀/红')}</div>
      <div class="k">进度</div><div class="v">${Math.round(st.progress)} / ${st.required}（${Math.round(cl01(st.progress / st.required) * 100)}%）</div>
      <div class="k">电量</div><div class="v">${Math.round(st.energy)} / 20000 FE</div>
      ${rows}
      <div class="k">输入槽</div><div class="v">${ins}</div>
      <div class="k">输出槽</div><div class="v">${outs}</div>
      ${extra}
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    const sp = tab.spec, rec = sp.recipe;
    let p = '';
    if (sp.sep) {
      p += `<p><b>深冷空分塔（cryo_air_tower）</b>：面板 196×218（4 只气体罐行各带成分副行），底部入口按钮 (8,187,180×16) 打开 176×312 模态「分离控制」。</p>
      <p>模态协议（<code>GasMachineMenu.clickMenuButton</code>）：<code>0..7</code> = 设分出目标（<code>setSepTarget(k)</code>，仅 8 种可分种）；<code>8..25</code> = 翻转放掉位（<code>toggleSepDiscard(id - 8)</code>，18 位掩码，目标行不可放掉）。滚轮 / 拖动滚动条滚 18 行（视口 8 行，scroll 0..10）。</p>
      <p>本批结果由 <code>CryoFractionation.plan</code> 现算：分出 = floor(批次 × 千分比 / 1000)，放掉同式，余气 = 批次 − 分出 − Σ放掉（mixed_gas 带归一成分）。</p>`;
    } else {
      p += `<p><b>${sp.zh}</b>：4 入 / 4 出物品槽；罐区 2 进气罐 + 2 出气罐 + 进液罐（+ 出液罐），进度 / 电量 / 状态。<code>Tooltip 文案</code>：${gasStatusText(st)}。</p>`;
    }
    p += `<p>配方演示：${rec ? ([].concat(rec.inItems.map(i => itemName(i.id) + '×' + i.count), rec.inGases.map(g => fluidName(g.id) + ' ' + g.amount + ' mB'), rec.inFluids.map(f => fluidName(f.id) + ' ' + f.amount + ' mB')).join(' + ') || '无输入') + ' → ' + ([].concat(rec.outItems.map(i => itemName(i.id) + '×' + i.count), rec.outGases.map(g => fluidName(g.id) + ' ' + g.amount + ' mB'), rec.outFluids.map(f => fluidName(f.id) + ' ' + f.amount + ' mB')).join(' + ') || '无输出') + ` · ${rec.ticks} 刻 · ${rec.fe} FE · ${rec.stress} SU · 热档 ${rec.heat}` : '（无）'}</p>`;
    return p;
  },
  step: gasStep,
  draw(tab, st, t) {
    const sp = tab.spec, w = 196, ph = sp.panelH;
    // MachinePanelScreen 默认底板
    fill(0, 0, w, ph, COL.BORDER);
    fill(1, 1, w - 2, ph - 2, COL.PANEL_BG);
    fill(2, 2, w - 4, 12, COL.TITLE_BG);
    fill(2, 13, w - 4, 1, COL.BORDER_HI);
    txt(sp.title || sp.zh, 8, 3, COL.CREAM, 1.0, 0);
    // 槽位 + 标签
    txt(L['gui.unit_operations.machine_panel.input'], 10, 14, COL.SUB, 1.0, 0);
    txt(L['gui.unit_operations.machine_panel.output'], 110, 14, COL.SUB, 1.0, 0);
    for (let i = 0; i < 4; i++) drawWell(9 + i * 18, 25);
    for (let i = 0; i < 4; i++) drawWell(109 + i * 18, 25);
    txt('->', 86, 30, COL.SUB, 1.0, 0);

    const gasStepPx = sp.sep ? 21 : 12;
    let y = 48;
    const fmt2 = (n) => n;
    for (let i = 0; i < 2; i++) {
      const tk = st.inGas[i];
      bar(8, y, 180, 11, ratio(tk.amt, 4000), COL.AMBER, COL.AMBER_HI,
        cryoFmt1(L['gui.unit_operations.machine_panel.gas_in_fmt'], i + 1) + ' · ' + (tk.amt > 0 && tk.id ? fluidName(tk.id) : '—'),
        tk.amt + ' / 4000 mB');
      if (sp.sep && tk.amt > 0 && tk.comp && Object.keys(tk.comp).length) {
        const line = compLine(orderedComp(tk.comp), tk.amt);
        if (line) txt(clipStr(line, 170, 6.2 / 9, false), 12, y + 12, COL.COMP, 6.2 / 9, 0);
      }
      y += gasStepPx;
    }
    for (let i = 0; i < 2; i++) {
      const tk = st.outGas[i];
      bar(8, y, 180, 11, ratio(tk.amt, sp.outCap), COL.GREEN_HI, COL.GREEN_HI,
        cryoFmt1(L['gui.unit_operations.machine_panel.gas_out_fmt'], i + 1) + ' · ' + (tk.amt > 0 && tk.id ? fluidName(tk.id) : '—'),
        tk.amt + ' / ' + sp.outCap + ' mB');
      if (sp.sep && tk.amt > 0 && tk.comp && Object.keys(tk.comp).length) {
        const line = compLine(orderedComp(tk.comp), tk.amt);
        if (line) txt(clipStr(line, 170, 6.2 / 9, false), 12, y + 12, COL.COMP, 6.2 / 9, 0);
      }
      y += gasStepPx;
    }
    for (let i = 0; i < Math.max(1, st.inFluid.length); i++) {
      const tk = st.inFluid[i] || { amt: 0, id: '' };
      bar(8, y, 180, 11, ratio(tk.amt, 4000), COL.BLUE, COL.BLUE_HI,
        cryoFmt1(L['gui.unit_operations.machine_panel.fluid_in_fmt'], i + 1) + ' · ' + (tk.amt > 0 && tk.id ? fluidName(tk.id) : '—'),
        tk.amt + ' / 4000 mB');
      y += 12;
    }
    for (let i = 0; i < st.outFluid.length; i++) {
      const tk = st.outFluid[i];
      bar(8, y, 180, 11, ratio(tk.amt, 4000), COL.GREEN_HI, COL.GREEN_HI,
        cryoFmt1(L['gui.unit_operations.machine_panel.fluid_out_fmt'], i + 1) + ' · ' + (tk.amt > 0 && tk.id ? fluidName(tk.id) : '—'),
        tk.amt + ' / 4000 mB');
      y += 12;
    }
    const progY = y + 2;
    const pctS = Math.round(cl01(st.progress / Math.max(1, st.required)) * 100) + '%';
    bar(8, progY, 180, 11, ratio(st.progress, st.required), COL.GREEN, COL.GREEN_HI,
      L['gui.unit_operations.machine_panel.progress'], Math.round(st.progress) + ' / ' + st.required + ' (' + pctS + ')');
    bar(8, progY + 13, 180, 11, ratio(st.energy, 20000), COL.BLUE, COL.BLUE_HI,
      L['gui.unit_operations.machine_panel.energy'], Math.round(st.energy) + ' / 20000 FE');
    const stc = gasStatusColor(st);
    txt(clipStr(cryoFmt1(L['tooltip.unit_operations.gas_machine.status'], gasStatusText(st)), 180, 1.0, false), 8, progY + 27, stc, 1.0, 0);

    if (sp.sep) {
      // 入口按钮 (8,187,180×16)
      fill(8, 187, 180, 16, COL.BORDER_HI);
      fill(9, 188, 178, 14, COL.TITLE_BG);
      fill(10, 189, 176, 1, COL.BORDER_HI);
      const et = cryoEntryText(st);
      const sc = 7.8 / 9;
      txt(clipStr(et, 170, sc, false), 8 + 90, 187 + (16 - 7.8) / 2, COL.CREAM, sc, 1, false, 0);
    }

    // 物品栏（面板下方 10px 缝）
    drawVanillaInv(10, ph + 10);
    drawSlots(st, FAM.gas.slots(tab, st));

    // 分离控制模态
    if (sp.sep && st.sepOpen) drawSepModal(tab, st);
    drawCarried();
  },
};
function cryoFmt1(key, a) {
  return (L[key] || key).replace('%s', a);
}

function drawSepModal(tab, st) {
  const sp = tab.spec;
  const g = gasModalGeom(st, tab);
  const plan = g.plan, lines = g.lines, nslots = g.nslots, ox = g.ox, oy = g.oy;
  const imageH = tabHeight(tab);
  fill(0, 0, 196, imageH, 'rgba(0,0,0,0.6)');
  const ph = sepPanelH(nslots);
  fill(ox, oy, SEP.PANEL_W, ph, SEP.COL_EDGE);
  fill(ox + 2, oy + 2, SEP.PANEL_W - 4, ph - 4, SEP.COL_FACE);
  fill(ox + 2, oy + 2, SEP.PANEL_W - 4, 1, SEP.COL_HI);
  fill(ox + 2, oy + 2, 1, ph - 4, SEP.COL_HI);
  fill(ox + 2, oy + 2, SEP.PANEL_W - 4, SEP.TITLE_H, SEP.COL_TITLE_BG);
  txt(L['gui.unit_operations.cryo_sep.title'], ox + 12, oy + 5, SEP.COL_TITLE_TEXT, 8.6 / 9, 0);

  // ① 进气段
  const sepTank = plan.tank !== undefined && plan.tank >= 0 ? plan.tank : st.sepTank;
  let amount = 0, comp = {};
  if (sepTank === 0 || sepTank === 1) {
    amount = st.inGas[sepTank].amt;
    comp = st.inGas[sepTank].comp || {};
  }
  if (sepTank !== 0 && sepTank !== 1) { amount = 0; comp = {}; }
  const midText = (s, x, yc, color, px, align, maxW) => {
    const sc = px / 9;
    const top = yc - px / 2;
    s = String(s);
    if (maxW) s = clipStr(s, maxW, sc, false);
    txt(s, x, top, color, sc, align, false, 0);
  };
  midText(L['gui.unit_operations.cryo_sep.in_label'], ox + 14, oy + 29, SEP.COL_HINT, 7.4, 0, 0);
  if (amount > 0) {
    const right = cryoFmt('gui.unit_operations.cryo_sep.tank_fmt', [sepTank + 1]) + ' · ' + cryoFmt('gui.unit_operations.cryo_sep.mixed_fmt', [amount]);
    midText(right, ox + 14 + 148, oy + 29, SEP.COL_LABEL, 7.4, 2, 148 - 26);
  } else {
    midText(L['gui.unit_operations.cryo_sep.in_empty'], ox + 14 + 148, oy + 29, SEP.COL_HINT, 7.4, 2, 148 - 26);
  }
  // 成分堆叠条
  {
    const segs = Object.keys(orderedComp(comp)).filter(k => comp[k] > 0).map(k => ({ id: k, v: comp[k] }));
    if (!segs.length) {
      fill(ox + 14, oy + 34, 148, 9, SEP.COL_SLOT_EDGE); fill(ox + 15, oy + 35, 146, 7, SEP.COL_GROOVE);
    } else {
      const n = segs.length, inner = 148 - 1 * (n - 1);
      let tot = 0; segs.forEach(s => tot += s.v);
      const raw = segs.map(s => Math.max(3, inner * s.v / Math.max(1, tot)));
      const rawSum = raw.reduce((a, b) => a + b, 0), sc = inner / rawSum;
      const iw = raw.map(r => Math.max(3, Math.round(r * sc)));
      let sum = 0, maxI = 0;
      iw.forEach((w, i) => { sum += w; if (w > iw[maxI]) maxI = i; });
      iw[maxI] += Math.round(inner) - sum;
      let x = ox + 14;
      for (let i = 0; i < n; i++) {
        fill(x, oy + 34, iw[i], 9, DATA.speciesTint[segs[i].id] || '#9a9a9a');
        x += iw[i] + 1;
      }
      border(ox + 14, oy + 34, 148, 9, SEP.COL_SLOT_EDGE);
    }
  }
  midText(L['gui.unit_operations.cryo_sep.col_amount'], ox + 81, oy + 46.5, SEP.COL_HINT, 6.8, 2, 0);
  fill(ox + 14, oy + 50, 148, 164, SEP.COL_GROOVE);
  fill(ox + 14, oy + 50, 148, 2, SEP.COL_GROOVE_SHADOW);
  fill(ox + 14, oy + 50, 2, 164, SEP.COL_GROOVE_SHADOW);

  const target = st.sepTarget, discard = st.sepDiscard;
  const hoverVis = sepRowVisAt(mouse.x - ox, mouse.y - oy);
  for (let vis = 0; vis < SEP.VISIBLE_ROWS; vis++) {
    const k = sepClampScroll(st.sepScroll) + vis;
    if (k >= 18) break;
    const gas = DATA.gasAll[k].id;
    const permille = comp[gas] || 0;
    const mb = amount > 0 && permille > 0 ? Math.floor(amount * permille / 1000) : 0;
    const isSep = k < 8, isT = k === target, isD = !isT && !!(discard & (1 << k)), present = permille > 0;
    const ry = SEP.ROW_Y0 + vis * SEP.ROW_PITCH, cy = ry + 9;
    const yAbs = oy + ry;
    let pf, pe, pt;
    if (isT) { pf = SEP.COL_SELECT; pe = SEP.COL_SELECT_EDGE; pt = SEP.COL_SELECT_TEXT; }
    else if (isD) { pf = SEP.COL_DISCARD; pe = SEP.COL_DISCARD_EDGE; pt = SEP.COL_DISCARD_TEXT; }
    else { pf = SEP.COL_SLOT; pe = SEP.COL_SLOT_EDGE; pt = !present ? SEP.COL_DIM : (isSep ? SEP.COL_LABEL : SEP.COL_HINT); }
    const box = (x, y, w, h, f, e) => { fill(ox + x, oy + y, w, h, e); if (w > 2 && h > 2) fill(ox + x + 1, oy + y + 1, w - 2, h - 2, f); };
    box(SEP.PLATE_X, ry, SEP.PLATE_W, SEP.ROW_H, pf, pe);
    let tint = gasTint(k);
    if (!present && !isT && !isD) tint = mixHex(tint, SEP.COL_SLOT, 0.55);
    fill(ox + SEP.BAR_TINT_X, yAbs + 4, 3, SEP.ROW_H - 8, tint);
    midText(gasShort(k), ox + SEP.FORMULA_X, oy + cy, pt, 8.2, 0, 0);
    midText(String(mb), ox + SEP.AMT_RX, oy + cy, pt, 7.4, 2, 0);
    // [分出]
    const sepHover = hoverVis === vis && !isT && isSep;
    if (isT) {
      box(SEP.SEP_TILE_X, ry, SEP.TILE_W, SEP.TILE_H, SEP.COL_SELECT, SEP.COL_SELECT_EDGE);
      midText(L['gui.unit_operations.cryo_sep.tile_sep'], ox + SEP.SEP_TILE_X + 17, oy + cy, SEP.COL_SELECT_TEXT, 7.8, 1, 0);
    } else if (!isSep) {
      box(SEP.SEP_TILE_X, ry, SEP.TILE_W, SEP.TILE_H, SEP.COL_LOCKED, SEP.COL_SLOT_EDGE);
      midText(L['gui.unit_operations.cryo_sep.tile_sep'], ox + SEP.SEP_TILE_X + 17, oy + cy, SEP.COL_HINT, 7.8, 1, 0);
    } else {
      box(SEP.SEP_TILE_X, ry, SEP.TILE_W, SEP.TILE_H, SEP.COL_BTN, sepHover ? SEP.COL_SELECT_EDGE : SEP.COL_BTN_EDGE);
      midText(L['gui.unit_operations.cryo_sep.tile_sep'], ox + SEP.SEP_TILE_X + 17, oy + cy, SEP.COL_HINT, 7.8, 1, 0);
    }
    // [放掉]
    const ventHover = hoverVis === vis && !isT && !isD;
    if (isT) {
      box(SEP.VENT_TILE_X, ry, SEP.TILE_W, SEP.TILE_H, SEP.COL_LOCKED, SEP.COL_SLOT_EDGE);
      midText(L['gui.unit_operations.cryo_sep.tile_vent'], ox + SEP.VENT_TILE_X + 17, oy + cy, SEP.COL_HINT, 7.8, 1, 0);
    } else if (isD) {
      box(SEP.VENT_TILE_X, ry, SEP.TILE_W, SEP.TILE_H, SEP.COL_DISCARD, SEP.COL_DISCARD_EDGE);
      midText(L['gui.unit_operations.cryo_sep.tile_vent'], ox + SEP.VENT_TILE_X + 17, oy + cy, SEP.COL_DISCARD_TEXT, 7.8, 1, 0);
    } else {
      box(SEP.VENT_TILE_X, ry, SEP.TILE_W, SEP.TILE_H, SEP.COL_BTN, ventHover ? SEP.COL_SELECT_EDGE : SEP.COL_BTN_EDGE);
      midText(L['gui.unit_operations.cryo_sep.tile_vent'], ox + SEP.VENT_TILE_X + 17, oy + cy, SEP.COL_HINT, 7.8, 1, 0);
    }
  }
  // 滚动条
  fill(ox + SEP.SB_X, oy + SEP.SB_Y0, SEP.SB_W, SEP.SB_H, SEP.COL_GROOVE_SHADOW);
  fill(ox + SEP.SB_X, oy + sepThumbY(st.sepScroll), SEP.SB_W, SEP.SB_THUMB_H, SEP.COL_HINT);

  // ③ 本批结果框
  const resH = sepResHFor(nslots);
  const bx = ox + SEP.RES_X, byy = oy + SEP.RES_Y;
  fill(bx, byy, SEP.RES_W, resH, SEP.COL_CURRENT_EDGE);
  fill(bx + 1, byy + 1, SEP.RES_W - 2, resH - 2, SEP.COL_CURRENT_BG);
  midText(L['gui.unit_operations.cryo_sep.res_label'], bx + 4, byy + 6.5, SEP.COL_HINT, 6.8, 0, 0);
  for (let i = 0; i < lines.length && i < SEP.RES_MAX_LINES; i++) {
    const rl = lines[i];
    if (!rl.text) continue;
    const col = rl.kind === 'WARN' ? SEP.COL_SELECT_EDGE : (rl.kind === 'HINT' ? SEP.COL_HINT : SEP.COL_LABEL);
    let x = bx + 4;
    const yy = byy + SEP.RES_LINE_DY0 + SEP.RES_LINE_PITCH * i;
    if (rl.kind === 'PURE') {
      fill(x, Math.round(yy - 4.5), 2, 9, gasTint(plan.targetRow));
      x += 4;
    }
    const avail = bx + SEP.RES_W - 4 - x;
    const sc = 7.6 / 9;
    txt(clipStr(rl.text, avail, sc, false), x, yy - 7.6 / 2, col, sc, 0, false, 0);
  }
  // ④ 提示 / 关闭
  const bY = sepBottomY(nslots);
  midText(L['gui.unit_operations.cryo_sep.hint'], ox + SEP.HINT_X, oy + bY + 8, SEP.COL_HINT, 7.6, 0, 92);
  const cx0 = ox + SEP.CLOSE_X, cy0 = oy + bY;
  fill(cx0, cy0, SEP.CLOSE_W, SEP.CLOSE_H, SEP.COL_BTN_EDGE);
  fill(cx0 + 1, cy0 + 1, SEP.CLOSE_W - 2, SEP.CLOSE_H - 2, SEP.COL_BTN);
  midText(L['gui.unit_operations.cryo_sep.close'], cx0 + 26, cy0 + 8, SEP.COL_BTN_TEXT, 8.5, 1, 0);
}

/* ─────────────────────────────────────────────────────────────────────
   3. 化学反应池 ChemistryPoolScreen
   ───────────────────────────────────────────────────────────────────── */
function chemStatusKey(st) {
  if (st.structure === 0) return 'pending';
  if (st.structure === 2) return 'missing';
  if (st.running) return 'running';
  if (!st.powerOn) return 'paused_fe';
  if (st.outputFull) return 'waiting_output';
  return 'idle';
}
function chemStatusText(st) {
  const k = chemStatusKey(st);
  if (k === 'missing') return cryoFmt('tooltip.unit_operations.chemistry_pool.status.missing', [st.mismatch]);
  return L['tooltip.unit_operations.chemistry_pool.status.' + k] || k;
}
function chemStatusColor(st) {
  if (st.structure === 2) return COL.RED_HI;
  if (st.structure === 0) return COL.AMBER;
  const k = chemStatusKey(st);
  if (k === 'running') return COL.GREEN_HI;
  if (k === 'idle') return COL.TEXT;
  return COL.AMBER;
}
function chemCanRun(st, rec) {
  for (const it of rec.inItems) if (countItem(st.in, it.id) < it.count) return false;
  for (const f of rec.inFluids) {
    const grp = 0;
    if (!st.tanks[grp].some(t => t.amt >= f.amount && t.id === f.id)) return false;
  }
  for (const g of rec.inGases) {
    if (!st.tanks[1].some(t => t.amt >= g.amount && t.id === g.id)) return false;
  }
  return true;
}
function chemOutFit(st, rec) {
  for (const it of rec.outItems) {
    let ok = false;
    for (const s of st.out) if (!s || (s.id === it.id && s.count + it.count <= 64)) { ok = true; break; }
    if (!ok) return false;
  }
  for (const f of rec.outFluids) {
    if (!st.tanks[2].some(t => !t.amt || (t.id === f.id && t.amt + f.amount <= 4000))) return false;
  }
  for (const g of rec.outGases) {
    if (!st.tanks[3].some(t => !t.amt || (t.id === g.id && t.amt + g.amount <= 4000))) return false;
  }
  return true;
}
function chemStep(tab, st, dt) {
  const rec = tab.spec.recipe;
  const feOk = st.powerOn && st.energy >= Math.max(1, Math.ceil(rec.fe / Math.max(1, rec.ticks)));
  const canIn = chemCanRun(st, rec);
  const fit = chemOutFit(st, rec);
  st.outputFull = canIn && !fit;
  st.running = st.structure === 1 && feOk && canIn && fit;
  if (st.running) {
    st.progress += dt * (st.required / 4);
    if (st.progress >= st.required) {
      for (const it of rec.inItems) consumeItem(st.in, it.id, it.count);
      for (const f of rec.inFluids) {
        const t = st.tanks[0].find(x => x.amt >= f.amount && x.id === f.id);
        t.amt -= f.amount; if (t.amt <= 0) { t.amt = 0; t.id = ''; }
      }
      for (const g of rec.inGases) {
        const t = st.tanks[1].find(x => x.amt >= g.amount && x.id === g.id);
        t.amt -= g.amount; if (t.amt <= 0) { t.amt = 0; t.id = ''; }
      }
      for (const it of rec.outItems) pushStack(st.out, it.id, it.count);
      for (const f of rec.outFluids) {
        const t = st.tanks[2].find(x => !x.amt || x.id === f.id);
        t.id = f.id; t.amt = Math.min(4000, t.amt + f.amount);
      }
      for (const g of rec.outGases) {
        const t = st.tanks[3].find(x => !x.amt || x.id === g.id);
        t.id = g.id; t.amt = Math.min(4000, t.amt + g.amount);
      }
      if (rec.fe > 0) st.energy = Math.max(0, st.energy - rec.fe * rec.ticks);
      st.progress = 0;
      log(`模拟反应完成：${rec.inItems.map(i => itemName(i.id) + '×' + i.count).concat(rec.inFluids.map(f => fluidName(f.id) + ' ' + f.amount + ' mB'), rec.inGases.map(g => fluidName(g.id) + ' ' + g.amount + ' mB')).join(' + ')} → ` +
        rec.outItems.map(i => itemName(i.id) + '×' + i.count).concat(rec.outFluids.map(f => fluidName(f.id) + ' ' + f.amount + ' mB'), rec.outGases.map(g => fluidName(g.id) + ' ' + g.amount + ' mB')).join(' + '), 'ok');
    }
  }
}

FAM.chem = {
  init(tab) {
    const rec = tab.spec.recipe;
    const st = {
      inv: new Array(36).fill(null), in: new Array(18).fill(null), out: new Array(9).fill(null),
      tanks: [[{ amt: 4000, id: 'unit_operations:hydrofluoric_acid' }, { amt: 1000, id: 'unit_operations:dimethyl_carbonate' }],
        [{ amt: 2000, id: 'unit_operations:chlorine' }, { amt: 0, id: '' }],
        [{ amt: 600, id: 'unit_operations:battery_electrolyte' }, { amt: 0, id: '' }],
        [{ amt: 900, id: 'unit_operations:hydrogen_chloride' }, { amt: 0, id: '' }]],
      energy: 14000, progress: 42, required: rec.ticks, structure: 1, mismatch: 2,
      powerOn: true, running: true, outputFull: false,
    };
    let k = 0;
    for (const it of rec.inItems) if (k < 18) st.in[k++] = mkStack(it.id, Math.max(it.count, 2));
    return st;
  },
  slots(tab, st) {
    const defs = [];
    for (let r = 0; r < 3; r++) for (let c = 0; c < 6; c++) {
      const i = r * 6 + c;
      defs.push(mkSlot(st, 7 + c * 18, 23 + r * 18, 'input', st.in, i, '输入槽 ' + (i + 1)));
    }
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) {
      const i = r * 3 + c;
      defs.push(mkSlot(st, 129 + c * 18, 23 + r * 18, 'out', st.out, i, '输出槽 ' + (i + 1)));
    }
    return defs.concat(invSlots(st, 72, 140));
  },
  click() { return false; },
  hover() { return null; },
  wheel() { return false; },
  demo(tab, st) {
    const rec = tab.spec.recipe;
    return [
      { label: '补满原料 / 罐 / FE', fn: () => {
        st.in.fill(null); let k = 0;
        for (const it of rec.inItems) if (k < 18) st.in[k++] = mkStack(it.id, Math.max(it.count, 4));
        rec.inFluids.forEach((f, i) => { st.tanks[0][i] = { amt: 4000, id: f.id }; });
        rec.inGases.forEach((g, i) => { st.tanks[1][i] = { amt: 4000, id: g.id }; });
        st.energy = 20000;
        log('演示：补满反应物槽 / 反应液 / 反应气罐 / FE', 's');
      } },
      { label: '电源：' + (st.powerOn ? '正常' : '断开'), on: !st.powerOn, fn: () => { st.powerOn = !st.powerOn; log('演示：电源' + (st.powerOn ? '恢复' : '断开'), 's'); } },
      { label: '结构：' + (st.structure === 0 ? '待核对' : st.structure === 1 ? '已成型' : '未成型'), fn: () => { st.structure = (st.structure + 1) % 3; log('演示：结构状态 → ' + st.structure, 's'); } },
      { label: '清空生成物 / 进度', fn: () => { st.out.fill(null); st.tanks[2].forEach(t => { t.amt = 0; t.id = ''; }); st.tanks[3].forEach(t => { t.amt = 0; t.id = ''; }); st.progress = 0; log('演示：清空生成物与进度', 's'); } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette(tab, st) {
    const rec = tab.spec.recipe, out = ['unit_operations:sulfur_dust', 'unit_operations:oxygen', 'unit_operations:sulfuric_acid'];
    rec.inItems.forEach(i => out.push(i.id));
    rec.outItems.forEach(i => out.push(i.id));
    return out;
  },
  kv(tab, st) {
    const rec = tab.spec.recipe;
    const ins = st.in.map((s, i) => s ? `[${i + 1}] ${itemName(s.id)}×${s.count}` : null).filter(Boolean).join('，') || '（空）';
    const outs = st.out.map((s, i) => s ? `[${i + 1}] ${itemName(s.id)}×${s.count}` : null).filter(Boolean).join('，') || '（空）';
    const names = ['反应液', '反应气', '产物液', '产气'];
    let tanks = '';
    for (let g = 0; g < 4; g++) tanks += `<div class="k">${names[g]}</div><div class="v">${st.tanks[g].map((t, i) => `[${i + 1}] ${t.id ? fluidName(t.id) + ' ' + t.amt + ' mB' : '空'}`).join('；')}</div>`;
    return `
      <div class="k">机器</div><div class="v">化学反应池 · 18 输入（6×3）+ 9 输出（3×3）</div>
      <div class="k">状态</div><div class="v">${chemStatusText(st)}（结构 ${st.structure}）</div>
      <div class="k">进度</div><div class="v">${Math.round(st.progress)} / ${st.required}（${Math.round(cl01(st.progress / st.required) * 100)}%）</div>
      <div class="k">电量</div><div class="v">${Math.round(st.energy)} / 20000 FE · ${st.powerOn ? '供电正常' : '已断电'}</div>
      ${tanks}
      <div class="k">输入槽</div><div class="v">${ins}</div>
      <div class="k">输出槽</div><div class="v">${outs}</div>
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    const rec = tab.spec.recipe;
    return `<p>化学反应池面板 320×130（+ 10px 缝 + 原版物品栏 176×96）：18 输入槽（6×3，可放任意）、9 输出槽（3×3，拒放）；4 组罐各 2 只（反应液 / 反应气 / 产物液 / 产气，各 4000 mB）；右列进度 / 电量 / 状态（<code>ChemistryPoolScreen.drawMachine</code>）。</p>
      <p>演示配方 <code>${rec.file}</code>：${rec.inItems.map(i => itemName(i.id) + '×' + i.count).join(' + ')} + ${rec.inFluids.map(f => fluidName(f.id) + ' ' + f.amount + ' mB').join(' + ')} + ${rec.inGases.map(g => fluidName(g.id) + ' ' + g.amount + ' mB').join(' + ')} → ${(rec.outFluids.map(f => fluidName(f.id) + ' ' + f.amount + ' mB').concat(rec.outGases.map(g => fluidName(g.id) + ' ' + g.amount + ' mB')).join(' + '))} · ${rec.ticks} 刻 · ${rec.fe} FE/t。</p>
      <p>本界面无按钮（<code>MachinePanelScreen.handlePanelClick</code> 默认不消费）。</p>`;
  },
  step: chemStep,
  draw(tab, st, t) {
    const sp = tab.spec, w = sp.panelW, ph = sp.panelH;
    fill(0, 0, w, ph, COL.BORDER);
    fill(1, 1, w - 2, ph - 2, COL.PANEL_BG);
    fill(2, 2, w - 4, 12, COL.TITLE_BG);
    fill(2, 13, w - 4, 1, COL.BORDER_HI);
    txt('化学反应池', 8, 3, COL.CREAM, 1.0, 0);
    txt('反应物', 8, 14, COL.SUB, 1.0, 0);
    txt('生成物', 130, 14, COL.SUB, 1.0, 0);
    for (let r = 0; r < 3; r++) for (let c = 0; c < 6; c++) drawWell(7 + c * 18, 23 + r * 18);
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) drawWell(129 + c * 18, 23 + r * 18);
    // 4 组罐 × 2 列
    const gColors = [[COL.BLUE, COL.BLUE_HI], [COL.AMBER, COL.AMBER_HI], [COL.GREEN, COL.GREEN_HI], [COL.GREEN_HI, COL.GREEN_HI]];
    const gKeys = ['chem_fluid_in_fmt', 'chem_gas_in_fmt', 'chem_fluid_out_fmt', 'chem_gas_out_fmt'];
    for (let g = 0; g < 4; g++) {
      for (let tk = 0; tk < 2; tk++) {
        const x = tk === 0 ? 8 : 164, y = 82 + g * 11;
        const tank = st.tanks[g][tk];
        const label = cryoFmt1(L['gui.unit_operations.machine_panel.' + gKeys[g]], tk + 1) + ' · ' + (tank.amt > 0 && tank.id ? fluidName(tank.id) : '—');
        bar(x, y, 148, 10, ratio(tank.amt, 4000), gColors[g][0], gColors[g][1], label, tank.amt + ' / 4000 mB', 0.75);
      }
    }
    // 右列
    const pct = Math.round(cl01(st.progress / Math.max(1, st.required)) * 100) + '%';
    bar(196, 24, 116, 11, ratio(st.progress, st.required), COL.GREEN, COL.GREEN_HI, '进度', Math.round(st.progress) + '/' + st.required + ' ' + pct);
    bar(196, 38, 116, 11, ratio(st.energy, 20000), COL.BLUE, COL.BLUE_HI, '电力', Math.round(st.energy) + ' / 20000 FE');
    const line = cryoFmt1(L['tooltip.unit_operations.chemistry_pool.status'], chemStatusText(st));
    const col = chemStatusColor(st);
    // 自动换行
    let rest = line, yy = 54;
    ctx.font = '9.2px "Microsoft YaHei", sans-serif';
    while (rest.length && yy < 126) {
      let take = rest.length;
      while (take > 1 && ctx.measureText(rest.slice(0, take)).width > 116) take--;
      txt(rest.slice(0, take), 196, yy, col, 1.0, 0);
      rest = rest.slice(take); yy += 10;
    }
    _fontKey = '';
    drawVanillaInv(72, 140);
    drawSlots(st, FAM.chem.slots(tab, st));
    drawCarried();
  },
};

/* ─────────────────────────────────────────────────────────────────────
   4. 电解池 ElectrolysisPoolScreen
   ───────────────────────────────────────────────────────────────────── */
function elecStatusText(st) {
  const code = st.statusCode;
  const key = ['pending', 'missing', 'running', 'paused_fe', 'waiting', 'idle'][clamp(code, 0, 5)];
  if (code === 1) return cryoFmt('gui.unit_operations.machine_panel.electrolysis.missing', [st.mismatch]);
  return L['gui.unit_operations.machine_panel.electrolysis.' + key] || key;
}
function elecStatusColor(st) {
  switch (st.statusCode) {
    case 0: return COL.AMBER;
    case 1: return COL.RED_HI;
    case 2: return COL.GREEN_HI;
    case 3: case 4: return COL.AMBER;
    default: return COL.TEXT;
  }
}
function elecStep(tab, st, dt) {
  const sp = tab.spec;
  const rec = st.mode === 'ref' ? sp.refRecipe : sp.gasRecipe;
  const feOk = st.powerOn && st.energy >= Math.max(1, Math.ceil(rec.fe / Math.max(1, rec.ticks)));
  let hasE = false, hasAn = false, hasCa = false;
  if (st.mode === 'ref') {
    hasAn = st.anode && st.anode.id === rec.anode;
    hasCa = !!st.cathode;
    hasE = st.electrolyte.some(t => t.amt >= rec.electrolyteAmount && t.id === rec.electrolyte);
  } else {
    hasAn = !!st.anode; hasCa = !!st.cathode;
    hasE = st.electrolyte.some(t => t.amt >= rec.electrolyteAmount && t.id === rec.electrolyte);
  }
  const hasIn = hasAn && hasCa && hasE;
  let fit = true;
  if (st.mode === 'ref') {
    for (const k of Object.keys(rec.products || {})) {
      const p = rec.products[k];
      let ok = false;
      for (const s of st.out) if (!s || (s.id === p.id && s.count + p.count <= 64)) { ok = true; break; }
      if (!ok) fit = false;
    }
  } else fit = st.byproduct.amt + rec.byproductAmount <= 4000 && st.gas.amt + rec.anodeGasAmount <= 4000;
  if (st.structure === 0) st.statusCode = 0;
  else if (st.structure === 2) st.statusCode = 1;
  else if (!feOk) st.statusCode = 3;
  else if (!hasIn) st.statusCode = 4;
  else if (!fit) st.statusCode = 4;
  else if (st.statusCode === 2 && st.running) st.statusCode = 2;
  // running 状态由结构化条件决定
  if (st.structure === 1 && feOk && hasIn && fit) {
    st.statusCode = 2; st.running = true;
  } else {
    st.running = false;
    if (st.structure === 1 && feOk && hasIn && !fit) st.statusCode = 4;
  }
  if (st.running) {
    st.progress += dt * (st.required / 4);
    if (st.progress >= st.required) {
      const t = st.electrolyte.find(x => x.amt >= rec.electrolyteAmount && x.id === rec.electrolyte);
      t.amt -= rec.electrolyteAmount; if (t.amt <= 0) { t.amt = 0; t.id = ''; }
      st.energy = Math.max(0, st.energy - rec.fe * rec.ticks);
      if (st.mode === 'ref') {
        if (st.anode) { st.anode.count -= rec.anodeCount; if (st.anode.count <= 0) st.anode = null; }
        for (const k of Object.keys(rec.products || {})) {
          const p = rec.products[k]; pushStack(st.out, p.id, p.count);
        }
        log(`模拟电解精炼完成：${itemName(rec.anode)} ×${rec.anodeCount} + ${fluidName(rec.electrolyte)} ${rec.electrolyteAmount} mB → ` +
          Object.values(rec.products || {}).map(p => itemName(p.id) + '×' + p.count).join(' + '), 'ok');
      } else {
        st.byproduct.id = rec.byproduct; st.byproduct.amt = Math.min(4000, st.byproduct.amt + rec.byproductAmount);
        st.gas.id = rec.anodeGas; st.gas.amt = Math.min(4000, st.gas.amt + rec.anodeGasAmount);
        log(`模拟电解完成：${fluidName(rec.electrolyte)} ${rec.electrolyteAmount} mB → 副产 ${fluidName(rec.byproduct)} ${rec.byproductAmount} mB + 积气 ${fluidName(rec.anodeGas)} ${rec.anodeGasAmount} mB`, 'ok');
      }
      st.progress = 0;
    }
  }
}

FAM.electro = {
  init(tab) {
    const sp = tab.spec;
    return {
      inv: new Array(36).fill(null), in: new Array(18).fill(null), out: new Array(9).fill(null),
      anode: mkStack('unit_operations:copper_anode', 1), cathode: mkStack('unit_operations:copper_cathode', 1),
      electrolyte: [{ amt: 3000, id: 'unit_operations:sodium_chloride_solution' }, { amt: 2000, id: 'unit_operations:copper_sulfate_solution' }],
      byproduct: { amt: 700, id: 'unit_operations:sodium_hydroxide_solution' },
      gas: { amt: 800, id: 'unit_operations:chlorine' },
      energy: 14000, progress: 40, required: 100, structure: 1, mismatch: 1,
      powerOn: true, running: true, statusCode: 2, mode: 'gas',
    };
  },
  slots(tab, st) {
    const defs = [];
    for (let r = 0; r < 3; r++) for (let c = 0; c < 6; c++) {
      const i = r * 6 + c;
      defs.push(mkSlot(st, 9 + c * 18, 17 + r * 18, 'input', st.in, i, '输入槽 ' + (i + 1)));
    }
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) {
      const i = r * 3 + c;
      defs.push(mkSlot(st, 149 + c * 18, 17 + r * 18, 'out', st.out, i, '输出槽 ' + (i + 1)));
    }
    const da = mkSlot(st, 9, 77, 'anode', null, 0, '阳极槽');
    da.get = () => st.anode; da.set = v => { st.anode = v; }; defs.push(da);
    const dc = mkSlot(st, 95, 77, 'cathode', null, 0, '阴极槽');
    dc.get = () => st.cathode; dc.set = v => { st.cathode = v; }; defs.push(dc);
    return defs.concat(invSlots(st, 32, 174));
  },
  click() { return false; },
  hover() { return null; },
  wheel() { return false; },
  demo(tab, st) {
    const sp = tab.spec;
    return [
      { label: '演示配方：氯碱', on: st.mode !== 'ref', fn: () => {
        st.mode = 'gas'; st.required = sp.gasRecipe.ticks; st.progress = 0;
        st.electrolyte[0] = { amt: 3000, id: 'unit_operations:sodium_chloride_solution' };
        st.anode = mkStack('unit_operations:copper_anode', 1);
        log('演示：切换配方 → electrolysis_gas / chlor_alkali（NaCl 溶液 → Cl₂ + H₂ + NaOH）', 's');
      } },
      { label: '演示配方：精铜', on: st.mode === 'ref', fn: () => {
        st.mode = 'ref'; st.required = sp.refRecipe.ticks; st.progress = 0;
        st.electrolyte[0] = { amt: 2000, id: 'unit_operations:copper_sulfate_solution' };
        st.anode = mkStack('unit_operations:copper_anode', 2);
        log('演示：切换配方 → electrolysis_refining / electrolytic_copper（铜阳极 + CuSO₄ → 电解铜 3 + 阳极泥）', 's');
      } },
      { label: '补满电解液 / FE', fn: () => {
        st.electrolyte[0] = { amt: 4000, id: st.mode === 'ref' ? 'unit_operations:copper_sulfate_solution' : 'unit_operations:sodium_chloride_solution' };
        st.electrolyte[1] = { amt: 4000, id: 'unit_operations:copper_sulfate_solution' };
        st.energy = 20000;
        if (!st.anode) st.anode = mkStack('unit_operations:copper_anode', 2);
        if (!st.cathode) st.cathode = mkStack('unit_operations:copper_cathode', 1);
        log('演示：补满电解液罐 / FE / 两极', 's');
      } },
      { label: '电源：' + (st.powerOn ? '正常' : '断开'), on: !st.powerOn, fn: () => { st.powerOn = !st.powerOn; log('演示：电源' + (st.powerOn ? '恢复' : '断开'), 's'); } },
      { label: '结构：' + (st.structure === 0 ? '待核对' : st.structure === 1 ? '已成型' : '未成型'), fn: () => { st.structure = (st.structure + 1) % 3; log('演示：结构状态 → ' + st.structure, 's'); } },
      { label: '清空输出 / 进度', fn: () => { st.out.fill(null); st.progress = 0; log('演示：清空输出与进度', 's'); } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette(tab, st) {
    return ['unit_operations:copper_anode', 'unit_operations:copper_cathode', 'unit_operations:electrolytic_copper',
      'unit_operations:spent_anode', 'unit_operations:anode_slime', 'unit_operations:copper_sulfate_solution'];
  },
  kv(tab, st) {
    const sp = tab.spec;
    const rec = st.mode === 'ref' ? sp.refRecipe : sp.gasRecipe;
    const ins = st.in.map((s, i) => s ? `[${i + 1}] ${itemName(s.id)}×${s.count}` : null).filter(Boolean).join('，') || '（空）';
    const outs = st.out.map((s, i) => s ? `[${i + 1}] ${itemName(s.id)}×${s.count}` : null).filter(Boolean).join('，') || '（空）';
    return `
      <div class="k">机器</div><div class="v">电解池 · 18 输入（6×3）+ 9 输出（3×3）+ 阳极 / 阴极槽</div>
      <div class="k">演示配方</div><div class="v">${st.mode === 'ref' ? '电解精炼（' + rec.file + '）' : '电解产气（' + rec.file + '）'}</div>
      <div class="k">状态</div><div class="v">${elecStatusText(st)}（statusCode=${st.statusCode}）</div>
      <div class="k">进度</div><div class="v">${Math.round(st.progress)} / ${st.required}（${Math.round(cl01(st.progress / st.required) * 100)}%）</div>
      <div class="k">电量</div><div class="v">${Math.round(st.energy)} / 20000 FE</div>
      <div class="k">阳极槽</div><div class="v">${st.anode ? itemName(st.anode.id) + '×' + st.anode.count : '（空）'}</div>
      <div class="k">阴极槽</div><div class="v">${st.cathode ? itemName(st.cathode.id) + '×' + st.cathode.count : '（空）'}</div>
      <div class="k">电解液 1/2</div><div class="v">${st.electrolyte.map(t => t.id ? fluidName(t.id) + ' ' + t.amt + ' mB' : '空').join('；')}</div>
      <div class="k">副产 / 积气</div><div class="v">${st.byproduct.id ? fluidName(st.byproduct.id) + ' ' + st.byproduct.amt + ' mB' : '空'}；${st.gas.id ? fluidName(st.gas.id) + ' ' + st.gas.amt + ' mB' : '空'}</div>
      <div class="k">输入槽</div><div class="v">${ins}</div>
      <div class="k">输出槽</div><div class="v">${outs}</div>
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    const sp = tab.spec;
    const g = sp.gasRecipe, r = sp.refRecipe;
    return `<p>电解池面板 240×164（+ 10px 缝 + 原版物品栏 176×96）：18 输入槽、9 输出槽（拒放）、阳极槽（只收 <code>isAnodeItem</code>：铜阳极 / 氧化铝 / 氧化钕 等）、阴极槽（只收 <code>isCathodeItem</code>：<code>unit_operations:copper_cathode</code>）。</p>
      <p>电解液 2 罐（各 4000 mB）/ 副产 / 积气读数 + 进度 / 电量（/20000 FE）+ 状态（6 态：pending / missing / running / paused_fe / waiting / idle）。</p>
      <p>演示配方① <code>${g.file}</code>：${fluidName(g.electrolyte)} ${g.electrolyteAmount} mB + 两极 → 副产 ${fluidName(g.byproduct)} ${g.byproductAmount} mB + 积气 ${fluidName(g.anodeGas)} ${g.anodeGasAmount} mB（另阴极气 ${fluidName(g.cathodeGas)} ${g.cathodeGasAmount} mB）。</p>
      <p>演示配方② <code>${r.file}</code>：${itemName(r.anode)} ×${r.anodeCount} + ${fluidName(r.electrolyte)} ${r.electrolyteAmount} mB + 阴极 → ${Object.values(r.products || {}).map(p => itemName(p.id) + '×' + p.count).join(' + ')}。</p>
      <p>本界面无按钮（<code>MachinePanelScreen.handlePanelClick</code> 默认不消费）。</p>`;
  },
  step: elecStep,
  draw(tab, st, t) {
    const sp = tab.spec, w = sp.panelW, ph = sp.panelH;
    fill(0, 0, w, ph, COL.BORDER);
    fill(1, 1, w - 2, ph - 2, COL.PANEL_BG);
    fill(2, 2, w - 4, 12, COL.TITLE_BG);
    fill(2, 13, w - 4, 1, COL.BORDER_HI);
    txt('电解池', 8, 3, COL.CREAM, 1.0, 0);
    for (let r = 0; r < 3; r++) for (let c = 0; c < 6; c++) drawWell(9 + c * 18, 17 + r * 18);
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) drawWell(149 + c * 18, 17 + r * 18);
    drawWell(9, 77); drawWell(95, 77);
    txt('阳极', 32, 82, COL.AMBER_HI, 1.0, 0);
    txt('阴极', 118, 82, COL.BLUE_HI, 1.0, 0);
    // 电解液 2 罐（上排）
    for (let i = 0; i < 2; i++) {
      const tk = st.electrolyte[i] || { amt: 0, id: '' };
      const label = cryoFmt1(L['gui.unit_operations.machine_panel.electrolyte_fmt'], i + 1) + ' · ' + (tk.amt > 0 && tk.id ? fluidName(tk.id) : '—');
      bar(i === 0 ? 8 : 122, 98, 110, 10, ratio(tk.amt, 4000), COL.BLUE, COL.BLUE_HI, label, tk.amt + ' / 4000 mB', 0.75);
    }
    // 副产 / 积气（下排）
    bar(8, 110, 110, 10, ratio(st.byproduct.amt, 4000), COL.GREEN, COL.GREEN_HI,
      '副产 · ' + (st.byproduct.amt > 0 && st.byproduct.id ? fluidName(st.byproduct.id) : '—'), st.byproduct.amt + ' / 4000 mB', 0.75);
    bar(122, 110, 110, 10, ratio(st.gas.amt, 4000), COL.AMBER, COL.AMBER_HI,
      '积气 · ' + (st.gas.amt > 0 && st.gas.id ? fluidName(st.gas.id) : '—'), st.gas.amt + ' / 4000 mB', 0.75);
    // 进度 / 电量
    const pct = Math.round(cl01(st.progress / Math.max(1, st.required)) * 100) + '%';
    bar(8, 124, w - 16, 11, ratio(st.progress, st.required), COL.GREEN, COL.GREEN_HI,
      '进度', st.required <= 0 ? '—' : Math.round(st.progress) + ' / ' + st.required + ' (' + pct + ')');
    bar(8, 137, w - 16, 11, ratio(st.energy, 20000), COL.BLUE, COL.BLUE_HI, '电力', Math.round(st.energy) + ' / 20000 FE');
    // 状态
    const line = cryoFmt1(L['gui.unit_operations.machine_panel.status'], elecStatusText(st));
    txt(clipStr(line, w - 16, 1.0, false), 8, 152, elecStatusColor(st), 1.0, 0);
    drawVanillaInv(32, 174);
    drawSlots(st, FAM.electro.slots(tab, st));
    drawCarried();
  },
};

/* ─────────────────────────────────────────────────────────────────────
   5. 磁压机 / 分选机 / 机床
   ───────────────────────────────────────────────────────────────────── */
function pressStep(tab, st, dt) {
  const rec = tab.spec.recipe;
  const fePerTick = Math.max(1, Math.ceil(rec.fe / Math.max(1, rec.ticks)));
  const hasIn = st.in[0] && st.in[0].id === rec.input && st.in[0].count >= rec.count;
  const outOk = !st.out[0] || (st.out[0].id === rec.output && st.out[0].count + rec.outCount <= 64);
  if (st.structure === 0) st.statusCode = 0;
  else if (st.structure === 2) st.statusCode = 1;
  else if (!st.powerOn || st.rpm < 32) st.statusCode = 3;
  else if (st.energy < fePerTick) st.statusCode = 4;
  else if (!hasIn) st.statusCode = 5;
  else if (!outOk) st.statusCode = 6;
  else st.statusCode = 7;
  st.running = st.statusCode === 7;
  if (st.running) {
    st.progress += dt * (st.required / 3.2);
    if (st.progress >= st.required) {
      consumeItem(st.in, rec.input, rec.count);
      if (!st.out[0]) st.out[0] = mkStack(rec.output, rec.outCount);
      else st.out[0].count += rec.outCount;
      st.energy = Math.max(0, st.energy - rec.fe);
      st.progress = 0;
      log(`模拟压制完成：${itemName(rec.input)}×${rec.count} → ${itemName(rec.output)}×${rec.outCount}（-${rec.fe} FE）`, 'ok');
    }
  }
}
const PRESS_STATUS = ['结构核对中…', '结构不完整', '待机（无料或无配方）', '转速不足 / 过载', '缺电', '原料不足或不匹配', '输出满', '压制中'];
FAM.press = {
  init(tab) {
    const rec = tab.spec.recipe;
    const st = { inv: new Array(36).fill(null), in: [null], out: [null], energy: 5000, rpm: 48,
      progress: 30, required: rec.ticks, structure: 1, mismatch: 2, powerOn: true, running: true, statusCode: 7 };
    st.in[0] = mkStack(rec.input, Math.max(2, rec.count * 2));
    return st;
  },
  slots(tab, st) {
    return [mkSlot(st, 45, 27, 'input', st.in, 0, '输入槽'), mkSlot(st, 135, 27, 'out', st.out, 0, '输出槽')]
      .concat(invSlots(st, 12, 118));
  },
  click() { return false; },
  hover() { return null; },
  wheel() { return false; },
  demo(tab, st) {
    const rec = tab.spec.recipe;
    return [
      { label: '装填原料', fn: () => { st.in[0] = mkStack(rec.input, 8); log('演示：输入槽放入 ' + itemName(rec.input) + '×8', 's'); } },
      { label: '补满 FE', fn: () => { st.energy = 8000; log('演示：FE = 8000', 's'); } },
      { label: '电源 / 转速：' + (st.powerOn ? '48 RPM' : '0 RPM'), on: !st.powerOn, fn: () => { st.powerOn = !st.powerOn; st.rpm = st.powerOn ? 48 : 0; log('演示：转速 → ' + st.rpm + ' RPM', 's'); } },
      { label: '结构：' + (st.structure === 0 ? '待核对' : st.structure === 1 ? '已成型' : '未成型'), fn: () => { st.structure = (st.structure + 1) % 3; log('演示：结构状态 → ' + st.structure, 's'); } },
      { label: '清空输出', fn: () => { st.out[0] = null; st.progress = 0; log('演示：清空输出与进度', 's'); } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette(tab, st) { const r = tab.spec.recipe; return [r.input, r.output, 'unit_operations:ndfeb_powder', 'unit_operations:ndfeb_green_compact']; },
  kv(tab, st) {
    const rec = tab.spec.recipe;
    return `
      <div class="k">机器</div><div class="v">磁场取向压机（1 入 / 1 出）</div>
      <div class="k">状态</div><div class="v">${PRESS_STATUS[st.statusCode]}（code=${st.statusCode}）</div>
      <div class="k">进度</div><div class="v">${Math.round(st.progress)} / ${st.required}（${Math.round(cl01(st.progress / st.required) * 100)}%）</div>
      <div class="k">电量 / 转速</div><div class="v">${Math.round(st.energy)} / 8000 FE · ${(st.rpm / 10).toFixed(1)} RPM</div>
      <div class="k">输入槽</div><div class="v">${st.in[0] ? itemName(st.in[0].id) + '×' + st.in[0].count : '（空）'}</div>
      <div class="k">输出槽</div><div class="v">${st.out[0] ? itemName(st.out[0].id) + '×' + st.out[0].count : '（空）'}</div>
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    return `<p>磁场取向压机面板 200×108（+ 10px 缝 + 原版物品栏 176×96）：1 输入槽 (46,28)、1 输出槽 (136,28，拒放)；电量条（/8000 FE）、进度条、转速行、状态行（<code>MagneticPressScreen.drawMachine</code>）。</p>
      <p>演示配方：${itemName(tab.spec.recipe.input)} ×${tab.spec.recipe.count} → ${itemName(tab.spec.recipe.output)} ×${tab.spec.recipe.outCount}（约 ${tab.spec.recipe.ticks} 刻 · 每次 ${tab.spec.recipe.fe} FE）。无按钮。</p>`;
  },
  step: pressStep,
  draw(tab, st, t) {
    const sp = tab.spec, w = sp.panelW, ph = sp.panelH;
    fill(0, 0, w, ph, COL.BORDER);
    fill(1, 1, w - 2, ph - 2, COL.PANEL_BG);
    fill(2, 2, w - 4, 12, COL.TITLE_BG);
    fill(2, 13, w - 4, 1, COL.BORDER_HI);
    txt('磁场取向压机', 8, 3, COL.CREAM, 1.0, 0);
    txt('输入', 46, 16, COL.SUB, 1.0, 0);
    txt('输出', 136, 16, COL.SUB, 1.0, 0);
    drawWell(45, 27); drawWell(135, 27);
    txt('->', 96, 32, COL.SUB, 1.0, 0);
    bar(10, 54, 180, 11, ratio(st.energy, 8000), COL.BLUE, COL.BLUE_HI, '电力', Math.round(st.energy) + ' / 8000 FE');
    const pct = Math.round(cl01(st.progress / Math.max(1, st.required)) * 100) + '%';
    bar(10, 67, 180, 11, ratio(st.progress, st.required), COL.GREEN, COL.GREEN_HI, '进度', Math.round(st.progress) + ' / ' + st.required + ' (' + pct + ')');
    txt('转速：' + (st.rpm / 10).toFixed(1) + ' RPM', 10, 82, COL.TEXT, 1.0, 0);
    const stc = st.statusCode === 0 ? COL.AMBER : st.statusCode === 1 ? COL.RED_HI : st.statusCode === 2 ? COL.TEXT : st.statusCode === 7 ? COL.GREEN_HI : COL.AMBER;
    txt(clipStr('状态: ' + PRESS_STATUS[st.statusCode], 180, 1.0, false), 10, 94, stc, 1.0, 0);
    drawVanillaInv(12, 118);
    drawSlots(st, FAM.press.slots(tab, st));
    drawCarried();
  },
};

function sortingStep(tab, st, dt) {
  const rec = tab.spec.recipe;
  const powerOk = st.powerOn && st.rpm >= 32;
  if (st.structure === 0) st.statusCode = 0;
  else if (st.structure === 2) st.statusCode = 1;
  else if (st.sorting && powerOk) st.statusCode = 2;
  else if ((st.progress > 0) && !powerOk) st.statusCode = 3;
  else st.statusCode = 4;
  if (st.statusCode === 2) {
    st.progress += dt * (st.required / 3.2);
    if (st.progress >= st.required) { st.progress = 0; st.crafts = (st.crafts || 0) + 1; }
  }
}
const SORT_STATUS = { 0: '结构核对中…', 1: '结构不完整', 2: '分选中', 3: '缺动力（转速不足或过载）', 4: '待料（传送带 / 置物台）' };
FAM.sorting = {
  init(tab) {
    return { inv: new Array(36).fill(null), structure: 1, mismatch: 2, sorting: true, powerOn: true,
      rpm: 64, progress: 22, required: tab.spec.recipe.ticks, statusCode: 2, crafts: 0 };
  },
  slots(tab, st) { return invSlots(st, 12, 98); },
  click() { return false; },
  hover() { return null; },
  wheel() { return false; },
  demo(tab, st) {
    return [
      { label: '投料 / 启动：' + (st.sorting ? '分选中' : '待料'), on: !st.sorting, fn: () => { st.sorting = !st.sorting; if (st.sorting) st.progress = 0; log('演示：投料 / 启动 → ' + (st.sorting ? '分选中' : '待料'), 's'); } },
      { label: '动力：' + (st.powerOn ? '64 RPM' : '0 RPM'), on: !st.powerOn, fn: () => { st.powerOn = !st.powerOn; st.rpm = st.powerOn ? 64 : 0; log('演示：转速 → ' + st.rpm + ' RPM', 's'); } },
      { label: '结构：' + (st.structure === 0 ? '待核对' : st.structure === 1 ? '已成型' : '未成型'), fn: () => { st.structure = (st.structure + 1) % 3; log('演示：结构状态 → ' + st.structure, 's'); } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette(tab, st) { return ['unit_operations:stone_grit', 'unit_operations:tailings', 'unit_operations:low_grade_cassiterite', 'unit_operations:low_grade_galena']; },
  kv(tab, st) {
    return `
      <div class="k">机器</div><div class="v">分选摇床中控台（无物品槽）</div>
      <div class="k">状态</div><div class="v">${SORT_STATUS[st.statusCode]}（code=${st.statusCode}）</div>
      <div class="k">进度</div><div class="v">${Math.round(st.progress)} / ${st.required}（${Math.round(cl01(st.progress / st.required) * 100)}%）</div>
      <div class="k">转速</div><div class="v">${(st.rpm / 10).toFixed(1)} RPM</div>
      <div class="k">应力门槛</div><div class="v">≥ 32 RPM，占用 8 SU</div>
      <div class="k">总出矿概率</div><div class="v">1.00%（其余为尾矿）</div>
      <div class="k">模拟分选次数</div><div class="v">${st.crafts || 0}</div>
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    const rec = tab.spec.recipe;
    return `<p>分选摇床中控台面板 200×88（+ 10px 缝 + 原版物品栏 176×96，无机器槽）：状态文字 / 进度条 / 转速条（量程 256 RPM）/ 应力门槛行 / 总出矿概率行（<code>SortingTableScreen.drawMachine</code>）。</p>
      <p>演示配方 ${rec.file}：${itemName(rec.input)} → ${(rec.results || []).slice(0, 4).map(r => itemName(r.id) + (r.chance < 0.01 ? '（0.1%?）' : '')).join(' / ')} 等 12 项（总出矿 1%）。无按钮。</p>`;
  },
  step: sortingStep,
  draw(tab, st, t) {
    const sp = tab.spec, w = sp.panelW, ph = sp.panelH;
    fill(0, 0, w, ph, COL.BORDER);
    fill(1, 1, w - 2, ph - 2, COL.PANEL_BG);
    fill(2, 2, w - 4, 12, COL.TITLE_BG);
    fill(2, 13, w - 4, 1, COL.BORDER_HI);
    txt('分选摇床中控台', 8, 3, COL.CREAM, 1.0, 0);
    const col = st.statusCode === 0 ? COL.AMBER : st.statusCode === 1 ? COL.RED_HI : st.statusCode === 2 ? COL.GREEN_HI : st.statusCode === 3 ? COL.AMBER : COL.TEXT;
    txt(clipStr('状态: ' + SORT_STATUS[st.statusCode], 180, 1.0, false), 10, 18, col, 1.0, 0);
    const pct = Math.round(cl01(st.progress / Math.max(1, st.required)) * 100) + '%';
    bar(10, 31, 180, 11, ratio(st.progress, st.required), COL.GREEN, COL.GREEN_HI, '进度', Math.round(st.progress) + ' / ' + st.required + ' (' + pct + ')');
    const rpm = st.rpm / 10;
    bar(10, 44, 180, 11, cl01(rpm / 256), COL.AMBER, COL.AMBER_HI, '转速', rpm.toFixed(1) + ' RPM');
    txt('应力驱动：≥ 32 RPM，占用 8 SU', 10, 59, COL.TEXT, 1.0, 0);
    txt('总出矿概率：1.00%（其余为尾矿）', 10, 71, COL.SUB, 1.0, 0);
    drawVanillaInv(12, 98);
    drawSlots(st, FAM.sorting.slots(tab, st));
    drawCarried();
  },
};

function machiningStep(tab, st, dt) {
  const rec = tab.spec.recipe, sp = tab.spec;
  const fePerTick = Math.max(1, Math.ceil(rec.fe / Math.max(1, rec.ticks)));
  let hasIn = true;
  for (const it of rec.inItems) if (countItem(st.in, it.id) < it.count) hasIn = false;
  const coolantNeed = rec.inFluids.length ? rec.inFluids[0].amount : 0;
  const coolantOk = coolantNeed === 0 || st.coolant.amt >= coolantNeed;
  const toolOk = st.tool && st.tool.id === sp.toolId && st.toolUses > 0;
  let outOk = true;
  for (const it of rec.outItems) {
    let ok = false;
    for (const s of st.out) if (!s || (s.id === it.id && s.count + it.count <= 64)) { ok = true; break; }
    if (!ok) outOk = false;
  }
  const ord = { IDLE: 0, RUNNING: 1, PAUSED_HEAT: 2, PAUSED_STRESS: 3, PAUSED_FE: 4, WAITING_OUTPUT: 5, UNFORMED: 6, MISSING_RECIPE: 7, PAUSED_COOLANT: 8, PAUSED_TOOL: 9 };
  if (st.structure === 0) st.statusOrd = 0;
  else if (st.structure === 2) st.statusOrd = 6;
  else if (!st.powerOn || st.rpm < 1) st.statusOrd = 3;
  else if (!coolantOk) st.statusOrd = 8;
  else if (!toolOk) st.statusOrd = 9;
  else if (st.energy < fePerTick) st.statusOrd = 4;
  else if (!hasIn) st.statusOrd = 0;
  else if (!outOk) st.statusOrd = 5;
  else st.statusOrd = 1;
  st.running = st.statusOrd === 1;
  if (st.running) {
    st.progress += dt * (st.required / 4);
    if (st.progress >= st.required) {
      for (const it of rec.inItems) consumeItem(st.in, it.id, it.count);
      if (coolantNeed > 0) { st.coolant.amt = Math.max(0, st.coolant.amt - coolantNeed); if (st.coolant.amt <= 0) st.coolant.id = ''; }
      st.toolUses = Math.max(0, st.toolUses - 10);
      for (const it of rec.outItems) pushStack(st.out, it.id, it.count);
      st.energy = Math.max(0, st.energy - rec.fe);
      st.progress = 0;
      log(`模拟加工完成：${rec.inItems.map(i => itemName(i.id) + '×' + i.count).join(' + ')} + 冷却液 ${coolantNeed} mB → ${rec.outItems.map(i => itemName(i.id) + '×' + i.count).join(' + ')}（刀头 -10 次 · -${rec.fe} FE）`, 'ok');
    }
  }
}
FAM.machining = {
  init(tab) {
    const sp = tab.spec, rec = sp.recipe;
    const st = { inv: new Array(36).fill(null), in: new Array(4).fill(null), out: new Array(4).fill(null),
      tool: mkStack(sp.toolId, 1), energy: 14000, progress: 30, required: rec.ticks,
      structure: 1, mismatch: 2, powerOn: true, rpm: 48, statusOrd: 1, running: true,
      coolant: { amt: 2400, id: 'unit_operations:coolant' }, toolUses: 800, toolMax: 1000, toolId: sp.toolId };
    let k = 0;
    for (const it of rec.inItems) if (k < 4) st.in[k++] = mkStack(it.id, Math.max(it.count, 4));
    return st;
  },
  slots(tab, st) {
    const defs = [];
    for (let i = 0; i < 4; i++) defs.push(mkSlot(st, 9 + i * 18, 25, 'input', st.in, i, '输入槽 ' + (i + 1)));
    for (let i = 0; i < 4; i++) defs.push(mkSlot(st, 109 + i * 18, 25, 'out', st.out, i, '输出槽 ' + (i + 1)));
    const dt = mkSlot(st, 87, 25, 'tool', null, 0, '刀头槽');
    dt.get = () => st.tool; dt.set = v => { st.tool = v; }; defs.push(dt);
    return defs.concat(invSlots(st, 10, 150));
  },
  click() { return false; },
  hover() { return null; },
  wheel() { return false; },
  demo(tab, st) {
    const rec = tab.spec.recipe, sp = tab.spec;
    return [
      { label: '装填原料', fn: () => { st.in.fill(null); let k = 0; for (const it of rec.inItems) if (k < 4) st.in[k++] = mkStack(it.id, Math.max(it.count, 4)); log('演示：装填原料槽', 's'); } },
      { label: '补液 / 补电', fn: () => { st.coolant = { amt: 4000, id: 'unit_operations:coolant' }; st.energy = 20000; log('演示：冷却液 4000 mB · FE 20000', 's'); } },
      { label: '补刀头', fn: () => { st.tool = mkStack(sp.toolId, 1); st.toolUses = st.toolMax; log('演示：补满 ' + itemName(sp.toolId) + '（1000 次）', 's'); } },
      { label: '电源 / 转速：' + (st.powerOn ? '48 RPM' : '0 RPM'), on: !st.powerOn, fn: () => { st.powerOn = !st.powerOn; st.rpm = st.powerOn ? 48 : 0; log('演示：转速 → ' + st.rpm + ' RPM', 's'); } },
      { label: '结构：' + (st.structure === 0 ? '待核对' : st.structure === 1 ? '已成型' : '未成型'), fn: () => { st.structure = (st.structure + 1) % 3; log('演示：结构状态 → ' + st.structure, 's'); } },
      { label: '清空输出', fn: () => { st.out.fill(null); st.progress = 0; log('演示：清空输出与进度', 's'); } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette(tab, st) {
    const sp = tab.spec, rec = sp.recipe;
    const out = [sp.toolId, 'unit_operations:special_steel_part', 'unit_operations:ball_screw'];
    rec.inItems.forEach(i => out.push(i.id)); rec.outItems.forEach(i => out.push(i.id));
    return out;
  },
  kv(tab, st) {
    const sp = tab.spec, rec = sp.recipe;
    const stKey = GAS_STATUS[clamp(st.statusOrd, 0, GAS_STATUS.length - 1)];
    const ins = st.in.map((s, i) => s ? `[${i + 1}] ${itemName(s.id)}×${s.count}` : null).filter(Boolean).join('，') || '（空）';
    const outs = st.out.map((s, i) => s ? `[${i + 1}] ${itemName(s.id)}×${s.count}` : null).filter(Boolean).join('，') || '（空）';
    return `
      <div class="k">机器</div><div class="v">${sp.device === 'lathe' ? '车床 · LATHE' : '卧式铣床 · MILL'}（4 入 / 4 出 / 刀头槽）</div>
      <div class="k">状态</div><div class="v">${L['tooltip.unit_operations.gas_machine.status.' + stKey] || stKey}（ordinal=${st.statusOrd}）</div>
      <div class="k">进度</div><div class="v">${Math.round(st.progress)} / ${st.required}（${Math.round(cl01(st.progress / st.required) * 100)}%）</div>
      <div class="k">电量 / 转速</div><div class="v">${Math.round(st.energy)} / 20000 FE · ${st.rpm} RPM</div>
      <div class="k">冷却液</div><div class="v">${st.coolant.amt > 0 ? fluidName(st.coolant.id) + ' ' + st.coolant.amt + ' / 4000 mB' : '无冷却液'}</div>
      <div class="k">刀头槽</div><div class="v">${st.tool ? itemName(st.tool.id) + ' · 耐久 ' + st.toolUses + ' / ' + st.toolMax + ' 次' : '（空）'}</div>
      <div class="k">输入槽</div><div class="v">${ins}</div>
      <div class="k">输出槽</div><div class="v">${outs}</div>
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    const sp = tab.spec, rec = sp.recipe;
    return `<p>${sp.device === 'lathe' ? '车床 · LATHE' : '卧式铣床 · MILL'} 面板 196×140（+ 10px 缝 + 原版物品栏 176×96）：4 输入（10+i×18, 26）、1 刀头槽（88,26，只收本机刀头：<code>${sp.toolId}</code>）、4 输出（110+i×18, 26，拒放）；冷却液条（/4000 mB）/ 进度 / 电量（/20000 FE）/ 转速行 / 刀头耐久条 / 状态行（<code>MachiningScreen.drawMachine</code>）。</p>
      <p>演示配方 <code>${rec.file}</code>：${rec.inItems.map(i => itemName(i.id) + '×' + i.count).join(' + ')} + ${rec.inFluids.map(f => fluidName(f.id) + ' ' + f.amount + ' mB').join(' + ')} → ${rec.outItems.map(i => itemName(i.id) + '×' + i.count).join(' + ')} · ${rec.ticks} 刻 · ${rec.fe} FE · ${rec.stress} SU。状态枚举同 GasMachineBalance.Status（含 PAUSED_COOLANT / PAUSED_TOOL）。无按钮。</p>`;
  },
  step: machiningStep,
  draw(tab, st, t) {
    const sp = tab.spec, w = sp.panelW, ph = sp.panelH;
    fill(0, 0, w, ph, COL.BORDER);
    fill(1, 1, w - 2, ph - 2, COL.PANEL_BG);
    fill(2, 2, w - 4, 12, COL.TITLE_BG);
    fill(2, 13, w - 4, 1, COL.BORDER_HI);
    txt(sp.device === 'lathe' ? '车床' : '卧式铣床', 8, 3, COL.CREAM, 1.0, 0);
    txt(sp.device === 'lathe' ? '车床 · LATHE' : '卧式铣床 · MILL', w - 6, 4, COL.AMBER, 0.75, 2);
    txt('输入', 10, 14, COL.SUB, 1.0, 0);
    txt('刀头', 88, 14, COL.SUB, 0.75, 1);
    txt('输出', 110, 14, COL.SUB, 1.0, 0);
    for (let i = 0; i < 4; i++) drawWell(9 + i * 18, 25);
    for (let i = 0; i < 4; i++) drawWell(109 + i * 18, 25);
    drawWell(87, 25);
    // 冷却液条
    const isWater = st.coolant.id === 'minecraft:water';
    let cLabel = st.coolant.amt > 0 && st.coolant.id ? fluidName(st.coolant.id) : '无冷却液';
    if (st.coolant.amt > 0 && isWater) cLabel = cLabel + '（×8 耗液 · ×20 磨损）';
    bar(8, 48, 180, 11, ratio(st.coolant.amt, 4000), isWater ? COL.BLUE : '#2f9e8a', isWater ? COL.BLUE_HI : '#67d8c4',
      cLabel, st.coolant.amt + ' / 4000 mB');
    const pct = Math.round(cl01(st.progress / Math.max(1, st.required)) * 100) + '%';
    bar(8, 63, 180, 11, ratio(st.progress, st.required), COL.GREEN, COL.GREEN_HI, '进度', Math.round(st.progress) + ' / ' + st.required + ' (' + pct + ')');
    bar(8, 77, 180, 11, ratio(st.energy, 20000), COL.BLUE, COL.BLUE_HI, '电力', Math.round(st.energy) + ' / 20000 FE');
    // 转速行
    let rpmState, rpmColor;
    if (st.rpm < 1) { rpmState = '无应力'; rpmColor = COL.RED_HI; }
    else if (st.statusOrd === 3) { rpmState = '应力 / 转速不足'; rpmColor = COL.AMBER_HI; }
    else { rpmState = '应力达标'; rpmColor = st.running ? COL.GREEN_HI : COL.TEXT; }
    txt(clipStr('转速: ' + st.rpm + ' RPM · ' + rpmState, 176, 1.0, false), 10, 91, rpmColor, 1.0, 0);
    // 刀头耐久
    const toolLeft = st.tool && st.tool.id === sp.toolId ? st.toolUses : 0;
    const toolMax = Math.max(1, st.toolMax);
    if (toolLeft <= 0) {
      bar(8, 105, 180, 11, 0, COL.RED, COL.RED_HI, '缺刀头', '0 / ' + toolMax + ' 次');
    } else {
      const low = toolLeft * 5 < toolMax;
      bar(8, 105, 180, 11, ratio(toolLeft, toolMax), low ? COL.RED_HI : COL.AMBER, low ? '#ff8a5a' : COL.AMBER_HI, '刀头耐久', toolLeft + ' / ' + toolMax + ' 次');
    }
    // 状态
    const stKey = GAS_STATUS[clamp(st.statusOrd, 0, GAS_STATUS.length - 1)];
    let stTxt2;
    if (st.structure === 0) stTxt2 = L['tooltip.unit_operations.gas_machine.status.pending'];
    else if (st.structure === 2) stTxt2 = cryoFmt(L['tooltip.unit_operations.gas_machine.status.missing'], [st.mismatch]);
    else stTxt2 = L['tooltip.unit_operations.gas_machine.status.' + stKey] || stKey;
    const sCol = st.structure === 2 ? COL.RED_HI : st.structure === 0 ? COL.AMBER : (st.statusOrd === 1 ? COL.GREEN_HI : (st.statusOrd === 0 ? COL.TEXT : COL.AMBER));
    txt(clipStr(cryoFmt1(L['tooltip.unit_operations.gas_machine.status'], stTxt2), 180, 1.0, false), 8, 120, sCol, 1.0, 0);
    drawVanillaInv(10, 150);
    drawSlots(st, FAM.machining.slots(tab, st));
    drawCarried();
  },
};

/* ─────────────────────────────────────────────────────────────────────
   6. 火力发电 ThermalPowerScreen（1970s 暖色仪表盘）
   ───────────────────────────────────────────────────────────────────── */
const TH = { BASE_FE: 64000, EXPONENT: 1.2, MAX_POWER: 8192, CAP: 128000, WATER_CAP: 4000,
  FUEL_CAP: 4000, REF: 1600, WATER_TICKS_PER_MB: 8 };
function thTotalFeLong(b) {
  b = clamp(b, 0, 1000000);
  if (b <= 0) return 0;
  return jr(TH.BASE_FE * Math.pow(b / TH.REF, TH.EXPONENT));
}
function thBurnDuration(b) {
  b = clamp(b, 0, 1000000);
  if (b <= 0) return 0;
  let d = Math.max(1, jr(b / 128));
  const e = thTotalFeLong(b);
  if (e > TH.MAX_POWER * d) d = Math.max(d, Math.ceil(e / TH.MAX_POWER));
  return d;
}
function thDisplayPower(b) {
  const d = thBurnDuration(b);
  return d <= 0 ? 0 : jr(thTotalFeLong(b) / d);
}
function thWaterCost(b) { b = clamp(b, 0, 1000000); return b <= 0 ? 0 : Math.ceil(b / TH.WATER_TICKS_PER_MB); }
const TH_STATUS = ['idele', 'running', 'unformed', 'no_fuel', 'no_water', 'output_full'];
const TH_STATUS_KEY = ['idle', 'running', 'unformed', 'no_fuel', 'no_water', 'output_full'];
function thermalStep(tab, st, dt) {
  const itemFuel = !!st.fuel[0];
  const fluidFuelOk = st.fuelFluid >= 1000;
  const hasFuel = itemFuel || fluidFuelOk;
  st.burning = st.burnRemain > 0 && st.burnDuration > 0;
  const wCost = thWaterCost(st.burnDuration);
  const power = st.burning ? thDisplayPower(st.burnDuration) : 0;
  if (st.structure === 0) { st.burnRemain = st.burnRemain; st.statusCode = 0; st.running = false; st.powerNow = 0; return; }
  if (st.structure === 2) { st.statusCode = 2; st.running = false; st.powerNow = 0; return; }
  if (st.burning) {
    if (st.energy >= TH.CAP) { st.statusCode = 5; st.running = false; st.powerNow = 0; return; }
    if (st.water <= 0) { st.statusCode = 4; st.running = false; st.powerNow = 0; return; }
    st.statusCode = 1; st.running = true; st.powerNow = power;
    const dtTicks = dt * 20 * 4;
    const adv = Math.min(st.burnRemain, dtTicks);
    st.burnRemain -= adv;
    st.water = Math.max(0, st.water - adv / TH.WATER_TICKS_PER_MB);
    st.energy = Math.min(TH.CAP, st.energy + power * adv * 0.25);
    if (st.burnRemain <= 0) st.burnRemain = 0;
    return;
  }
  // 没在烧：尝试起烧
  if (!hasFuel) { st.statusCode = 3; st.running = false; st.powerNow = 0; return; }
  if (st.water < thWaterCost(1600)) { st.statusCode = 4; st.running = false; st.powerNow = 0; return; }
  if (st.energy >= TH.CAP) { st.statusCode = 5; st.running = false; st.powerNow = 0; return; }
  // 起烧：优先液体燃料（1000 mB 一份）再物品燃料
  if (fluidFuelOk) { st.fuelFluid -= 1000; st.burnDuration = 1600; }
  else { consumeItem(st.fuel, st.fuel[0].id, 1); st.burnDuration = 1600; }
  st.burnRemain = st.burnDuration;
  log(`模拟起烧：燃料 → 燃烧 ${st.burnDuration} 刻 · ${thDisplayPower(st.burnDuration)} FE/t（总 ${thTotalFeLong(st.burnDuration)} FE，耗水 ${thWaterCost(st.burnDuration)} mB）`, 's');
  st.statusCode = 1; st.running = true; st.powerNow = thDisplayPower(st.burnDuration);
}
FAM.thermal = {
  init(tab) {
    return { inv: new Array(36).fill(null), fuel: [mkStack('minecraft:coal', 12)], fuelFluid: 2600,
      fuelFluidId: 'unit_operations:coal_tar', water: 2400, energy: 64000, burnDuration: 1600,
      burnRemain: 900, structure: 1, mismatch: 2, statusCode: 1, running: true, powerNow: thDisplayPower(1600),
      burning: true, powerOn: true };
  },
  slots(tab, st) {
    const defs = [mkSlot(st, 23, 43, 'fuel', st.fuel, 0, '燃料槽')];
    return defs.concat(invSlots(st, 10, 200));
  },
  click() { return false; },
  hover() { return null; },
  wheel() { return false; },
  demo(tab, st) {
    return [
      { label: '放 1 个煤', fn: () => { pushStack(st.fuel, 'minecraft:coal', 4); log('演示：燃料槽放入 煤炭×4', 's'); } },
      { label: '水 +1000 mB', fn: () => { st.water = Math.min(4000, st.water + 1000); log('演示：蓄水罐 +1000 mB', 's'); } },
      { label: '液体燃料 +1000 mB', fn: () => { st.fuelFluid = Math.min(4000, st.fuelFluid + 1000); log('演示：液体燃料 +1000 mB', 's'); } },
      { label: '排出电力', disabled: Math.round(st.energy) <= 0,
        title: `对外排出电力：把发电缓冲当前 ${fmt(Math.round(st.energy))} / ${fmt(TH.CAP)} FE 一次性清零（不凭空造电）`,
        fn: () => {
          const n = Math.round(st.energy);
          st.energy = 0;
          // 立即刷新状态/输出读数（缓冲满 → 恢复烧水发电；下一步 thermalStep 会按实际继续推进）
          if (st.structure === 1 && st.statusCode === 5) {
            if (st.burnRemain > 0 && st.burnDuration > 0 && st.water > 0) {
              st.statusCode = 1; st.running = true; st.powerNow = thDisplayPower(st.burnDuration);
            } else {
              st.running = false; st.powerNow = 0;
            }
          }
          if (n > 0) log(`演示：排出电力 ${fmt(n)} FE（发电缓冲 ${fmt(TH.CAP)} → 0 FE，对外输出 ${fmt(n)} FE）`, 's');
          else log('演示：排出电力 0 FE（发电缓冲已空，无可排出电力）', '');
        } },
      { label: '排空水 / 燃料 / 缓冲', fn: () => { st.water = 0; st.fuelFluid = 0; st.fuel[0] = null; st.burnRemain = 0; st.energy = 0; log('演示：水 / 燃料 / FE 缓冲清零（进入缺燃料/缺水/空转）', 's'); } },
      { label: '结构：' + (st.structure === 0 ? '待校验' : st.structure === 1 ? '已成型' : '未成型'), fn: () => { st.structure = (st.structure + 1) % 3; log('演示：结构状态 → ' + st.structure, 's'); } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette(tab, st) { return ['minecraft:coal', 'unit_operations:coal_tar', 'unit_operations:coal_tar_pitch', 'unit_operations:activated_carbon']; },
  kv(tab, st) {
    const burning = st.burnRemain > 0 && st.burnDuration > 0;
    const done = burning ? Math.min(st.burnDuration, st.burnDuration - st.burnRemain) : 0;
    return `
      <div class="k">机器</div><div class="v">火力发电机组（196×190 暖色仪表盘；1 燃料槽 + 物品栏）</div>
      <div class="k">状态</div><div class="v">${st.structure === 0 ? '待校验结构' : st.structure === 2 ? '未成型（对不上 ' + st.mismatch + ' 格）' : (L['gui.unit_operations.thermal_power.status.' + TH_STATUS_KEY[st.statusCode]] || TH_STATUS_KEY[st.statusCode])}（ordinal=${st.statusCode}）</div>
      <div class="k">发电缓冲</div><div class="v">${Math.round(st.energy)} / 128,000 FE · 当前输出 ${st.running ? fmt(st.powerNow) : 0} FE/t</div>
      <div class="k">蓄水 / 液燃</div><div class="v">${Math.round(st.water)} / 4000 mB · 液体燃料 ${st.fuelFluid} / 4000 mB（${st.fuelFluid > 0 ? fluidName(st.fuelFluidId) : '空'}）</div>
      <div class="k">燃烧</div><div class="v">${burning ? `本轮 ${done} / ${st.burnDuration} 刻 · 剩余 ${Math.round(st.burnRemain)} 刻 · 总电量 ${fmt(thTotalFeLong(st.burnDuration))} FE` : '无燃料在烧'}</div>
      <div class="k">燃料槽</div><div class="v">${st.fuel[0] ? itemName(st.fuel[0].id) + '×' + st.fuel[0].count : '（空）'}</div>
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    return `<p>火力发电机组面板 196×190（+ 10px 缝 + 原版物品栏 176×96，invY=200）：<code>ThermalPowerScreen.drawMachine</code> 先把父类底板整块重涂成 1970s 暖色仪表盘（炭黑外框 + 米灰内板 + 砖红标题条），再画：状态凹槽（待校验 / 未成型 / 空转 / 运行中 / 缺燃料 / 缺水 / 输出缓冲满）、燃料区（装饰锅炉 + 燃料槽 (24,44) + 提示）、发电缓冲条（/128,000 FE）、当前输出 / 额定 8192 FE/t、蓄水罐（/4000 mB）、液体燃料罐（/4000 mB）、燃烧进度条 + 本轮明细、页脚铭牌。</p>
      <p>数值口径镜像 <code>ThermalPowerBalance</code>：总电量 = round(64000 × (burn/1600)^1.2)，刻数 = max(1, round(burn/128))，展示功率 = round(E/d)，耗水 = ceil(burn/8) mB。无按钮。</p>`;
  },
  step: thermalStep,
  draw(tab, st, t) {
    const w = 196, h = 190;
    const CF = '#26231f', CP = '#a8a292', CPH = '#b8b2a2', CPE = '#6e685c', COR = '#b8702e', CORH = '#e0a050',
      CBR = '#8b3a2a', CBU = '#c4602a', CR = '#1e1c1a', CRD = '#0f0e0d', CPA = '#eeddbe', CI = '#26231f',
      CSI = '#4a443a', CGH = '#63c06c', CAH = '#eea055', CRH = '#cf6230', CFL = '#ffb347', CBL = '#3e7cb8', CBLH = '#7fc4e8';
    fill(0, 0, w, h, CF);
    fill(2, 2, w - 4, h - 4, CP);
    fill(2, 2, w - 4, 1, CPH);
    fill(2, 2, w - 4, 14, CBR);
    fill(2, 16, w - 4, 1, CBU);
    txt('火力发电机组  THERMAL POWER UNIT', w / 2, 4, CPA, 1.0, 1);
    fill(4, 183, 2, 2, CF); fill(w - 6, 183, 2, 2, CF);
    // 状态凹槽
    let stTxt2, stCol;
    if (st.structure === 0) { stTxt2 = '待校验结构'; stCol = CAH; }
    else if (st.structure === 2) { stTxt2 = '未成型（对不上 ' + st.mismatch + ' 格）'; stCol = CRH; }
    else {
      stTxt2 = L['gui.unit_operations.thermal_power.status.' + TH_STATUS_KEY[st.statusCode]] || TH_STATUS_KEY[st.statusCode];
      stCol = st.statusCode === 1 ? CGH : st.statusCode === 2 ? CRH : st.statusCode === 0 ? CPA : CAH;
    }
    fill(8, 19, 180, 12, CR); fill(8, 19, 180, 1, CRD);
    fill(11, 22, 6, 6, CF); fill(12, 23, 4, 4, stCol);
    txt(clipStr('状态：' + stTxt2, 176, 1.0, false), 20, 21, stCol, 1.0, 0);
    // 燃料区
    fill(10, 44, 8, 3, CF); fill(8, 47, 12, 14, CF); fill(9, 48, 10, 12, CBU);
    fill(9, 48, 10, 1, CORH); fill(11, 53, 6, 5, CR); fill(12, 55, 4, 3, CFL);
    drawWell(23, 43);
    txt('燃料', 24, 64, CI, 1.0, 0);
    txt('物品燃料（可燃物）', 48, 45, CI, 1.0, 0);
    txt(clipStr('液体燃料 ≥ 1000 mB 可起烧', 140, 0.9, false), 48, 57, CSI, 0.9, 0);
    // 发电缓冲 + 功率行
    const burning = st.burnRemain > 0 && st.burnDuration > 0;
    bar(8, 76, 180, 12, ratio(st.energy, TH.CAP), COR, CORH, '发电缓冲', Math.round(st.energy) + ' / ' + TH.CAP + ' FE');
    const power = st.running ? st.powerNow : 0;
    txt('当前输出 ' + fmt(power) + ' FE/t', 8, 91, CI, 1.0, 0);
    txt('额定 ' + TH.MAX_POWER + ' FE/t', 8 + 180, 91, CSI, 1.0, 2);
    // 蓄水 / 液燃
    bar(8, 104, 180, 12, ratio(st.water, TH.WATER_CAP), CBL, CBLH, '蓄水罐', Math.round(st.water) + ' / ' + TH.WATER_CAP + ' mB');
    bar(8, 120, 180, 12, ratio(st.fuelFluid, TH.FUEL_CAP), COR, CORH,
      '液体燃料 · ' + (st.fuelFluid > 0 ? fluidName(st.fuelFluidId) : '空'), st.fuelFluid + ' / ' + TH.FUEL_CAP + ' mB');
    // 燃烧进度
    const done = burning ? Math.min(st.burnDuration, st.burnDuration - st.burnRemain) : 0;
    bar(8, 136, 180, 12, burning ? ratio(done, st.burnDuration) : 0, CBR, CBU, '燃烧进度',
      burning ? '剩余 ' + Math.round(st.burnRemain) + ' 刻' : '无燃料在烧');
    const detail = burning ? `本轮 ${Math.round(done)} / ${st.burnDuration} 刻 · 总电量 ${fmt(thTotalFeLong(st.burnDuration))} FE` : '放入燃料并通水后自动起烧';
    txt(clipStr(detail, 180, 0.9, false), 8, 151, CSI, 0.9, 0);
    // 页脚
    fill(8, 170, 180, 1, CPE);
    txt('UNIT OPERATIONS · 火力发电机组', w / 2, 173, CSI, 0.75, 1);
    drawVanillaInv(10, 200);
    drawSlots(st, FAM.thermal.slots(tab, st));
    drawCarried();
  },
};

/* ─────────────────────────────────────────────────────────────────────
   7. 氢氧燃料电池 FuelCellPlantScreen
   ───────────────────────────────────────────────────────────────────── */
const FC = { H2_CAP: 32000, O2_CAP: 16000, WATER_CAP: 32000, FE_CAP: 128000, MAX_UNITS: 1024,
  FE_PER_UNIT: 16, H2_PER_UNIT: 2, O2_PER_UNIT: 1, WATER_PER_UNIT: 2, MAX_POWER: 16384, STRESS_SU: 128 };
const FC_STATUS = ['UNFORMED', 'NO_H2', 'NO_O2', 'WATER_FULL', 'FE_FULL', 'NO_STRESS', 'RUNNING', 'FULL'];
function fcUnits(st) {
  return Math.max(0, Math.min(FC.MAX_UNITS, Math.floor((FC.FE_CAP - st.energy) / FC.FE_PER_UNIT),
    Math.floor(st.h2 / FC.H2_PER_UNIT), Math.floor(st.o2 / FC.O2_PER_UNIT), Math.floor((FC.WATER_CAP - st.water) / FC.WATER_PER_UNIT)));
}
function fcStatus(st) {
  if (st.structure !== 1) return 0;
  if (st.h2 < 2) return 1;
  if (st.o2 < 1) return 2;
  if (st.water >= FC.WATER_CAP) return 3;
  if (st.energy >= FC.FE_CAP) return 4;
  if (st.stressSu <= 0) return 5;
  const u = fcUnits(st);
  if (u >= FC.MAX_UNITS) return 7;
  return 6;
}
function fuelCellStep(tab, st, dt) {
  st.statusOrd = fcStatus(st);
  const active = st.statusOrd === 6 || st.statusOrd === 7;
  st.units = active ? fcUnits(st) : 0;
  if (active && st.units > 0) {
    const u = st.units * Math.min(1, dt * 0.5);   // 演示：约 0.5 刻/秒推进，肉眼可见
    st.energy = Math.min(FC.FE_CAP, st.energy + u * FC.FE_PER_UNIT);
    st.h2 = Math.max(0, st.h2 - u * FC.H2_PER_UNIT);
    st.o2 = Math.max(0, st.o2 - u * FC.O2_PER_UNIT);
    st.water = Math.min(FC.WATER_CAP, st.water + u * FC.WATER_PER_UNIT);
  }
  st.power = active ? st.units * FC.FE_PER_UNIT : 0;
}
FAM.fuelcell = {
  init(tab) {
    return { inv: new Array(36).fill(null), structure: 1, mismatch: 2, energy: 64000, h2: 20000,
      o2: 9000, water: 12000, stressRpm: 200, stressSu: 100, statusOrd: 6, units: 512, power: 8192 };
  },
  slots(tab, st) { return invSlots(st, 10, 200); },
  click() { return false; },
  hover() { return null; },
  wheel() { return false; },
  demo(tab, st) {
    return [
      { label: '补满 H2 / O2', fn: () => { st.h2 = FC.H2_CAP; st.o2 = FC.O2_CAP; log('演示：H2=32,000 mB，O2=16,000 mB', 's'); } },
      { label: '排空 H2（→ 缺氢）', fn: () => { st.h2 = 0; log('演示：H2 罐排空 → 状态 缺氢', 's'); } },
      { label: '排空 O2（→ 缺氧）', fn: () => { st.o2 = 0; log('演示：O2 罐排空 → 状态 缺氧', 's'); } },
      { label: '应力：' + st.stressRpm + ' RPM / ' + st.stressSu + ' SU', fn: () => {
        if (st.stressSu > 0) { st.stressRpm = 0; st.stressSu = 0; } else { st.stressRpm = 200; st.stressSu = 100; }
        log('演示：应力 → ' + st.stressRpm + ' RPM · ' + st.stressSu + ' SU', 's');
      } },
      { label: '水罐：' + (st.water >= FC.WATER_CAP ? '满' : Math.round(st.water)), fn: () => {
        if (st.water >= FC.WATER_CAP) st.water = 0; else st.water = FC.WATER_CAP;
        log('演示：副产水罐 → ' + st.water + ' mB', 's');
      } },
      { label: '排出电力', disabled: Math.round(st.energy) <= 0,
        title: `对外排出电力：把 FE 缓冲当前 ${fmt(Math.round(st.energy))} / ${fmt(FC.FE_CAP)} FE 一次性清零（不凭空造电）`,
        fn: () => {
          const n = Math.round(st.energy);
          st.energy = 0;
          // 立即刷新电堆读数与状态（缓冲从「满」变为可继续发电：u / power 按新余量重算）
          st.statusOrd = fcStatus(st);
          const active = st.statusOrd === 6 || st.statusOrd === 7;
          st.units = active ? fcUnits(st) : 0;
          st.power = active ? st.units * FC.FE_PER_UNIT : 0;
          if (n > 0) log(`演示：排出电力 ${fmt(n)} FE（FE 缓冲 ${fmt(FC.FE_CAP)} → 0 FE，对外输出 ${fmt(n)} FE）`, 's');
          else log('演示：排出电力 0 FE（FE 缓冲已空，无可排出电力）', '');
        } },
      { label: 'FE 缓冲：' + (st.energy >= FC.FE_CAP ? '满' : '正常'), fn: () => {
        if (st.energy >= FC.FE_CAP) st.energy = 0; else st.energy = FC.FE_CAP;
        log('演示：FE 缓冲 → ' + st.energy + ' FE', 's');
      } },
      { label: '结构：' + (st.structure === 0 ? '待校验' : st.structure === 1 ? '已成型' : '未成型'), fn: () => { st.structure = (st.structure + 1) % 3; log('演示：结构状态 → ' + st.structure, 's'); } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette(tab, st) { return []; },
  kv(tab, st) {
    const order = ['UNFORMED', 'NO_H2', 'NO_O2', 'WATER_FULL', 'FE_FULL', 'NO_STRESS', 'RUNNING', 'FULL'];
    return `
      <div class="k">机器</div><div class="v">氢氧燃料电池发电机组（196×190 暗色蓝青面板 + 物品栏）</div>
      <div class="k">状态</div><div class="v">${st.structure === 0 ? '待校验结构' : st.structure === 2 ? '未成型（对不上 ' + st.mismatch + ' 格）' : (L['gui.unit_operations.fuel_cell_plant.state.' + order[st.statusOrd].toLowerCase()] || order[st.statusOrd])}（${order[st.statusOrd]}）</div>
      <div class="k">电堆 / 功率</div><div class="v">u = ${fmt(st.units)} / 1,024 · ${fmt(st.power)} / 16,384 FE/t</div>
      <div class="k">FE 缓冲</div><div class="v">${fmt(Math.round(st.energy))} / 128,000 FE</div>
      <div class="k">H2 / O2</div><div class="v">${fmt(Math.round(st.h2))} / 32,000 mB · ${fmt(Math.round(st.o2))} / 16,000 mB</div>
      <div class="k">副产水</div><div class="v">${fmt(Math.round(st.water))} / 32,000 mB</div>
      <div class="k">应力</div><div class="v">${st.stressRpm} RPM · ${st.stressSu} / 128 SU</div>
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    return `<p>氢氧燃料电池发电机组面板 196×190（+ 10px 缝 + 原版物品栏 176×96，只读 · 无机器槽位 · 无按钮）：暗色蓝青仪表盘，FE 缓冲条（/128,000 FE）、当前功率 / 满功率 16,384 FE/t、电堆单元条（u = U/1,024）、H2 罐（/32,000 mB）、O2 罐（/16,000 mB）、副产水罐（/32,000 mB）、应力条（R RPM · SU/128 SU）、两行配平提示、页脚铭牌（<code>FuelCellPlantScreen.drawMachine</code>）。</p>
      <p>8 态枚举：UNFORMED / NO_H2 / NO_O2 / WATER_FULL / FE_FULL / NO_STRESS / RUNNING / FULL（满功率）。每单元 2 H₂ + 1 O₂ → 2 水 + 16 FE。</p>`;
  },
  step: fuelCellStep,
  draw(tab, st, t) {
    const w = 196, h = 190;
    const CF = '#14181b', CP = '#232b31', CPH = '#313b43', CPE = '#3b464e', CTB = '#16383a', CTL = '#3fa7a3',
      CR = '#12161a', CRD = '#0a0d10', CTEXT = '#ece6d6', CINK = '#e8edf0', CSI = '#94a2ac',
      CFE = '#d9a441', CFEH = '#f2cd72', CCOP = '#cf8353', CCOPH = '#edb48f',
      CHYD = '#3fa7a3', CHYDH = '#a9e6e8', COXY = '#4f8fd0', COXYH = '#8fc2ee', CWAT = '#4fa3b8', CWATH = '#a8d2e2',
      CSTR = '#6d93ae', CSTRH = '#a9c6da', CGH = '#63c06c', CTH = '#6fe0da', CAH = '#e0a84a', CRH = '#cf6230';
    fill(0, 0, w, h, CF);
    fill(2, 2, w - 4, h - 4, CP);
    fill(2, 2, w - 4, 1, CPH);
    fill(2, 2, w - 4, 14, CTB);
    fill(2, 16, w - 4, 1, CTL);
    txt('氢氧燃料电池发电机组  FUEL CELL PLANT', w / 2, 4, CTEXT, 1.0, 1);
    fill(4, 183, 2, 2, CF); fill(w - 6, 183, 2, 2, CF);
    // 状态
    let text, color;
    const order = FC_STATUS;
    const stIdx = st.statusOrd;
    if (st.structure === 0) { text = '待校验结构'; color = CAH; }
    else if (st.structure === 2) { text = '未成型（对不上 ' + st.mismatch + ' 格）'; color = CRH; }
    else {
      switch (order[stIdx]) {
        case 'UNFORMED': text = '未成型（对不上 ' + st.mismatch + ' 格）'; color = CRH; break;
        case 'NO_H2': text = '缺氢 · H2 ' + fmt(Math.round(st.h2)) + ' mB'; color = CAH; break;
        case 'NO_O2': text = '缺氧 · O2 ' + fmt(Math.round(st.o2)) + ' mB'; color = CAH; break;
        case 'WATER_FULL': text = '水满 · 水罐 ' + fmt(Math.round(st.water)) + ' mB'; color = CAH; break;
        case 'FE_FULL': text = 'FE 满 · 缓冲 ' + fmt(Math.round(st.energy)) + ' FE'; color = CAH; break;
        case 'NO_STRESS': text = '应力不足 · ' + st.stressRpm + ' RPM'; color = CAH; break;
        case 'FULL': text = '满功率 · u=' + fmt(st.units) + '/' + fmt(FC.MAX_UNITS); color = CTH; break;
        default: text = '运行中 · u=' + fmt(st.units) + '/' + fmt(FC.MAX_UNITS); color = CGH;
      }
    }
    fill(8, 19, 180, 12, CR); fill(8, 19, 180, 1, CRD);
    fill(11, 22, 6, 6, CF); fill(12, 23, 4, 4, color);
    txt(clipStr('状态：' + text, 176, 1.0, false), 20, 21, color, 1.0, 0);
    // FE 缓冲
    bar(8, 36, 180, 12, ratio(st.energy, FC.FE_CAP), CFE, CFEH, 'FE 缓冲', fmt(Math.round(st.energy)) + ' / ' + fmt(FC.FE_CAP) + ' FE');
    txt('当前功率 ' + fmt(st.power) + ' FE/t', 8, 51, CINK, 1.0, 0);
    txt('满功率 ' + fmt(FC.MAX_POWER) + ' FE/t', 8 + 180, 51, CSI, 0.9, 2);
    const pct = Math.round(100 * st.units / FC.MAX_UNITS);
    bar(8, 62, 180, 12, ratio(st.units, FC.MAX_UNITS), CCOP, CCOPH, '电堆 ' + pct + '%', 'u = ' + fmt(st.units) + ' / ' + fmt(FC.MAX_UNITS));
    bar(8, 80, 180, 12, ratio(st.h2, FC.H2_CAP), CHYD, CHYDH, 'H2 罐', fmt(Math.round(st.h2)) + ' / ' + fmt(FC.H2_CAP) + ' mB');
    bar(8, 96, 180, 12, ratio(st.o2, FC.O2_CAP), COXY, COXYH, 'O2 罐', fmt(Math.round(st.o2)) + ' / ' + fmt(FC.O2_CAP) + ' mB');
    bar(8, 112, 180, 12, ratio(st.water, FC.WATER_CAP), CWAT, CWATH, '副产水罐', fmt(Math.round(st.water)) + ' / ' + fmt(FC.WATER_CAP) + ' mB');
    bar(8, 128, 180, 12, ratio(st.stressSu, FC.STRESS_SU), CSTR, CSTRH, '应力', st.stressRpm + ' RPM · ' + st.stressSu + ' / ' + FC.STRESS_SU + ' SU');
    txt(clipStr('2 H2 + O2 → 2 H2O + 16 FE · 8 FE/mB H2', 180, 0.9, false), w / 2, 144, CSI, 0.9, 1);
    txt(clipStr('电解往返 62.5% · 满功率产水 2,048 mB/t', 180, 0.9, false), w / 2, 153, CSI, 0.9, 1);
    fill(8, 170, 180, 1, CPE);
    txt('UNIT OPERATIONS · 氢氧燃料电池发电机组', w / 2, 173, CSI, 0.75, 1);
    drawVanillaInv(10, 200);
    drawSlots(st, FAM.fuelcell.slots(tab, st));
    drawCarried();
  },
};

/* ─────────────────────────────────────────────────────────────────────
   8. 太阳能光伏电站 SolarPvPlantScreen
   ───────────────────────────────────────────────────────────────────── */
const SOL = { PEAK: 65536, CAP: 262144, NIGHT: 12000, DAY: 24000 };
function solPower(dayTime) {
  const t = ((dayTime % SOL.DAY) + SOL.DAY) % SOL.DAY;
  if (t < 0 || t >= SOL.NIGHT) return 0;
  const s = Math.sin(Math.PI * t / SOL.NIGHT);
  return Math.round(SOL.PEAK * s * s);
}
function solClock(dayTime) {
  const t = ((dayTime % SOL.DAY) + SOL.DAY) % SOL.DAY;
  const totalMin = (6 * 60 + Math.floor(t * 60 / 1000)) % (24 * 60);
  const hh = Math.floor(totalMin / 60), mm = totalMin % 60;
  return String(hh).padStart(2, '0') + ':' + String(mm).padStart(2, '0');
}
function solarStep(tab, st, dt) {
  if (st.flow) st.dayTime = (st.dayTime + dt * 20 * st.speed) % SOL.DAY;
  const raw = solPower(st.dayTime);
  st.power = (st.formed && !st.occluded) ? raw : 0;
  if (!st.formed) st.statusOrd = 0;
  else if (st.occluded) st.statusOrd = 1;
  else if (st.dayTime >= SOL.NIGHT) st.statusOrd = 2;
  else if (st.energy >= SOL.CAP) st.statusOrd = 3;
  else st.statusOrd = 4;
  if (st.statusOrd === 4) {
    st.energy += st.power * dt * 0.22;
    if (st.energy > SOL.CAP) st.energy = SOL.CAP;
  }
  st.peak = raw === SOL.PEAK;
}
FAM.solar = {
  init(tab) {
    const p0 = solPower(4800);
    return { dayTime: 4800, energy: 120000, formed: true, occluded: false, flow: true, speed: 4,
      power: p0, statusOrd: 4, peak: p0 === SOL.PEAK };
  },
  slots() { return []; },
  click() { return false; },
  hover() { return null; },
  wheel() { return false; },
  demo(tab, st) {
    return [
      { label: '时间流动：' + (st.flow ? '开（' + st.speed + '×）' : '暂停'), on: !st.flow, fn: () => { st.flow = !st.flow; log('演示：世界日钟' + (st.flow ? '流动' : '暂停'), 's'); } },
      { label: '跳到正午', fn: () => { st.dayTime = 6000; log('演示：dayTime=6000 → 12:00 正午（峰值 65,536 FE/t）', 's'); } },
      { label: '跳到夜间', fn: () => { st.dayTime = 14000; log('演示：dayTime=14000 → 20:00 夜间（0 FE/t）', 's'); } },
      { label: '时间 +1h', fn: () => { st.dayTime = (st.dayTime + 1000) % SOL.DAY; log('演示：dayTime +1000（+1h）→ ' + solClock(st.dayTime), 's'); } },
      { label: '遮挡：' + (st.occluded ? '开' : '关'), on: st.occluded, fn: () => { st.occluded = !st.occluded; log('演示：遮挡 → ' + (st.occluded ? '开（OCCLUDED）' : '关'), 's'); } },
      { label: '结构：' + (st.formed ? '已成型' : '未成型'), fn: () => { st.formed = !st.formed; log('演示：结构 → ' + (st.formed ? '已成型' : '未成型'), 's'); } },
      { label: '排出电力', disabled: Math.round(st.energy) <= 0,
        title: `对外排出电力：把内置电池当前 ${fmt(Math.round(st.energy))} / ${fmt(SOL.CAP)} FE 一次性清零（不凭空造电）`,
        fn: () => {
          const n = Math.round(st.energy);
          st.energy = 0;
          // 立即刷新状态（缓冲满 → 运行中 / 夜间 / 遮挡 / 未成型）
          if (!st.formed) st.statusOrd = 0;
          else if (st.occluded) st.statusOrd = 1;
          else if (st.dayTime >= SOL.NIGHT) st.statusOrd = 2;
          else st.statusOrd = 4;
          if (n > 0) log(`演示：排出电力 ${fmt(n)} FE（内置电池 ${fmt(SOL.CAP)} → 0 FE，对外输出 ${fmt(n)} FE）`, 's');
          else log('演示：排出电力 0 FE（内置电池已空，无可排出电力）', '');
        } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette() { return []; },
  kv(tab, st) {
    const order = ['UNFORMED', 'OCCLUDED', 'NIGHT', 'FE_FULL', 'RUNNING'];
    return `
      <div class="k">机器</div><div class="v">太阳能光伏电站（180×108 只读单面板；无物品栏 / 无槽位 / 无按钮）</div>
      <div class="k">状态</div><div class="v">${L['gui.unit_operations.solar_pv_plant.state.' + order[st.statusOrd].toLowerCase()] || order[st.statusOrd]}${st.statusOrd === 4 && st.peak ? '（正午峰值）' : ''}</div>
      <div class="k">世界时间</div><div class="v">${solClock(st.dayTime)}（dayTime=${Math.round(st.dayTime)}） · ${st.flow ? '流动 ' + st.speed + '×' : '暂停'}</div>
      <div class="k">当前发电量</div><div class="v">${fmt(st.power)} FE/t（峰值 65,536）</div>
      <div class="k">内置电池</div><div class="v">${fmt(Math.round(st.energy))} / ${fmt(SOL.CAP)} FE</div>`;
  },
  proto(tab, st) {
    return `<p>太阳能光伏电站中控台 180×108（全屏只读，无物品栏）：深蓝标题条、24h 制时间（1.8×）、当前发电量（2.2× 大号 + FE/t）、内置电池读数 + 细琥珀电量条（/262,144 FE）、5 态状态凹槽（未成型 / 遮挡 / 夜间 / 缓冲满 / 运行中 · 正午峰值）。（<code>SolarPvPlantScreen.drawPanel</code>）</p>
      <p>发电公式：<code>0 ≤ t &lt; 12000 → round(65536 × sin²(πt/12000))</code>，否则 0；时钟 = 06:00 + t/1000 小时回绕。无按钮。</p>`;
  },
  step: solarStep,
  draw(tab, st, t) {
    const w = 180, h = 108;
    const CF = '#0d1218', CP = '#16202a', CPH = '#263646', CHD = '#12304a', CHDH = '#1d4a6b', CAC = '#3f86b8',
      CR = '#0a0f14', CRD = '#05080b', CTP = '#e7f1f5', CCY = '#6fb3c9', CCYH = '#a8d2e2',
      CAM = '#d9a441', CAMH = '#ffd29a', CGR = '#7fc98a', CRED = '#e08b5a', CDIM = '#93a0ad';
    fill(0, 0, w, h, CF);
    fill(2, 2, w - 4, h - 4, CP);
    fill(2, 2, w - 4, 1, CPH);
    fill(2, 2, w - 4, 14, CHD);
    fill(2, 2, w - 4, 1, CHDH);
    fill(2, 16, w - 4, 1, CAC);
    txt('太阳能光伏电站  中控台', w / 2, 4.4, CTP, 1.0, 1);
    // 时间
    txt(solClock(st.dayTime), 8, 21, CCYH, 1.8, 0);
    // 发电量
    const power = clamp(st.power, 0, SOL.PEAK);
    txt('当前发电量', 8, 41, CDIM, 0.8, 0);
    const pstr = fmt(power);
    txt(pstr, 8, 48, power > 0 ? CCYH : CDIM, 2.2, 0);
    const pw = txtW(pstr, 2.2, false);
    txt('FE/t', 8 + pw + 4, 59, power > 0 ? CCY : CDIM, 1.0, 0);
    // 电池
    const cap = SOL.CAP, fe = clamp(Math.round(st.energy), 0, cap), full = fe >= cap;
    txt('内置电池', 8, 72, CDIM, 0.8, 0);
    txt(fmt(fe) + ' / ' + fmt(cap) + ' FE', 8 + 164, 72, full ? CAMH : CTP, 0.8, 2);
    fill(8, 82, 164, 7, CR); fill(8, 82, 164, 1, CRD);
    const fw = Math.round(162 * cl01(fe / cap));
    if (fw > 0) { fill(9, 83, fw, 5, full ? CAMH : CAM); fill(9, 83, fw, 1, full ? CTP : CAMH); }
    // 状态
    let stxt, scol;
    switch (st.statusOrd) {
      case 0: stxt = '未成型'; scol = CRED; break;
      case 1: stxt = '遮挡'; scol = CAM; break;
      case 2: stxt = '夜间'; scol = CCY; break;
      case 3: stxt = '缓冲满'; scol = CAM; break;
      default: if (st.peak) { stxt = '运行中 · 正午峰值'; scol = CAMH; } else { stxt = '运行中'; scol = CGR; }
    }
    fill(8, 93, 164, 11, CR); fill(8, 93, 164, 1, CRD);
    fill(11, 96, 5, 5, CF); fill(12, 97, 3, 3, scol);
    txt(clipStr(stxt, 150, 0.85, false), 19, 94.4, scol, 0.85, 0);
  },
};

/* ─────────────────────────────────────────────────────────────────────
   9. 光刻机 · 投影曝光台 LithographyScreen（2026-12-30 新界面）
      208×190 面板 + 10px 缝 + 176×96 物品栏 = 208×296；
      与 预览/光刻机GUI-20261230/gen_preview.py、LithographyScreen.java 同几何 / 同色板
   ───────────────────────────────────────────────────────────────────── */
const LITHO = {
  PANEL_W: 208, PANEL_H: 190, INV_X: 16, INV_Y: 200,
  RETICLE_X: 95, RETICLE_Y: 55, WAFER_X: 95, WAFER_Y: 120, OUT_X: 159, OUT_Y: 92,
  FE_PER_TICK: 1024, TICKS: 200, CAP: 400000, MICRONS: [10, 6, 3, 1],
};
const LITHO_PHASE = {
  unformed: { key: 'gui.unit_operations.lithography.status.unformed', col: '#cf6230', hi: '#e8853f' },
  no_reticle: { key: 'gui.unit_operations.lithography.status.no_reticle', col: '#eea055', hi: '#f2c078' },
  no_wafer: { key: 'gui.unit_operations.lithography.status.no_wafer', col: '#eea055', hi: '#f2c078' },
  no_power: { key: 'gui.unit_operations.lithography.status.no_power', col: '#eea055', hi: '#f2c078' },
  output_full: { key: 'gui.unit_operations.lithography.status.output_full', col: '#e8853f', hi: '#f2c078' },
  exposing: { key: 'gui.unit_operations.lithography.status.exposing', col: '#63c06c', hi: '#8fe08f' },
  ready: { key: 'gui.unit_operations.lithography.status.ready', col: '#eee7c9', hi: '#eee7c9' },
};
function lithoMicron(st) {
  if (!st.reticle) return 0;
  const m = /reticle_(10|6|3|1)um/.exec(st.reticle.id);
  return m ? parseInt(m[1], 10) : 0;
}
function lithoOutputFull(st) { return !!st.out && st.out.count >= 64; }
function lithoPhase(st) {
  if (!st.formed) return 'unformed';
  const micron = lithoMicron(st);
  if (micron <= 0) return 'no_reticle';
  const low = st.energy < LITHO.FE_PER_TICK;
  if (st.progress > 0) {
    if (lithoOutputFull(st)) return 'output_full';
    if (low) return 'no_power';
    return 'exposing';
  }
  if (lithoOutputFull(st)) return 'output_full';
  if (!st.wafer || st.wafer.count <= 0) return 'no_wafer';
  if (low) return 'no_power';
  return 'ready';
}
function lithoResultFor(tab, micron) {
  const rec = tab && tab.spec.recipes ? tab.spec.recipes.find(r => r.micron === String(micron)) : null;
  return rec ? rec.result : 'unit_operations:exposed_wafer_' + (micron || 10) + 'um';
}
function lithoTryFinish(tab, st) {
  const micron = lithoMicron(st);
  const r = lithoResultFor(tab, micron);
  if (st.out && (st.out.id !== r || st.out.count >= 64)) return false; // 产物槽被占 / 已满：停在 200 刻等取出
  if (st.out) st.out.count += 1; else st.out = mkStack(r, 1);
  if (st.wafer) { st.wafer.count -= 1; if (st.wafer.count <= 0) st.wafer = null; }
  log(`模拟曝光完成：${st.reticle ? itemName(st.reticle.id) : '掩模版'} + 涂胶晶圆 → ${itemName(r)}×1（-${fmt(LITHO.TICKS * LITHO.FE_PER_TICK)} FE，掩模版不消耗）`, 'ok');
  return true;
}
function lithoStep(tab, st, dt) {
  const micron = lithoMicron(st);
  st.micron = micron;
  st.required = LITHO.TICKS;
  // 换掩模版 = 换配方：档位变了就清进度；未插掩模版只是冻结（保留进度，插回同一档可续跑）
  if (micron > 0 && st.activeMicron !== micron) {
    if (st.activeMicron && st.activeMicron !== micron && st.progress > 0)
      log(`光刻机：掩模版切到 ${micron}μm → 切换配方，曝光进度清零`, 's');
    st.progress = 0;
    st.activeMicron = micron;
  }
  const rec = tab.spec.recipes.find(r => r.micron === String(micron));
  const canWork = st.formed && micron > 0 && !!rec && st.wafer && st.wafer.count > 0;
  st.running = false;
  if (!canWork) return;
  if (st.progress >= LITHO.TICKS - 0.001) {
    if (lithoTryFinish(tab, st)) st.progress = 0;
    return;
  }
  if (st.energy < LITHO.FE_PER_TICK) return;
  const dtTicks = dt * (LITHO.TICKS / 4); // 演示：约 4 秒跑完一片
  st.energy = Math.max(0, st.energy - LITHO.FE_PER_TICK * dtTicks);
  st.progress = Math.min(LITHO.TICKS, st.progress + dtTicks);
  st.running = true;
  if (st.progress >= LITHO.TICKS - 0.001) {
    st.progress = LITHO.TICKS;
    if (lithoTryFinish(tab, st)) st.progress = 0;
  }
}
FAM.lithography = {
  init(tab) {
    return { inv: new Array(36).fill(null), reticle: mkStack('unit_operations:reticle_10um', 1),
      wafer: mkStack('unit_operations:coated_wafer', 8), out: null, energy: 204800, maxEnergy: LITHO.CAP,
      progress: 60, required: LITHO.TICKS, formed: true, micron: 10, activeMicron: 10, running: true };
  },
  slots(tab, st) {
    const defs = [];
    const r = mkSlot(st, LITHO.RETICLE_X - 1, LITHO.RETICLE_Y - 1, 'reticle', null, 0, '掩模版槽');
    r.get = () => st.reticle; r.set = v => { st.reticle = v; }; defs.push(r);
    const w = mkSlot(st, LITHO.WAFER_X - 1, LITHO.WAFER_Y - 1, 'wafer', null, 0, '涂胶晶圆槽');
    w.get = () => st.wafer; w.set = v => { st.wafer = v; }; defs.push(w);
    const o = mkSlot(st, LITHO.OUT_X - 1, LITHO.OUT_Y - 1, 'out', null, 0, '产出槽');
    o.get = () => st.out; o.set = v => { st.out = v; }; defs.push(o);
    return defs.concat(invSlots(st, LITHO.INV_X, LITHO.INV_Y));
  },
  click() { return false; },
  hover() { return null; },
  wheel() { return false; },
  demo(tab, st) {
    const curMic = lithoMicron(st);
    const cyc = [10, 6, 3, 1, 0];
    return [
      { label: '装填涂胶晶圆 ×8', fn: () => { st.wafer = mkStack('unit_operations:coated_wafer', 8); log('演示：涂胶晶圆槽放入 coated_wafer×8', 's'); } },
      { label: '补满 FE', fn: () => { st.energy = st.maxEnergy; log('演示：FE = 400,000', 's'); } },
      { label: '换掩模版（' + (curMic > 0 ? curMic + 'μm' : '空') + ' → 下一档）', fn: () => {
        const i = cyc.indexOf(curMic);
        const next = cyc[(i + 1) % cyc.length];
        st.reticle = next > 0 ? mkStack('unit_operations:reticle_' + next + 'um', 1) : null;
        log('演示：掩模版槽 → ' + (next > 0 ? next + 'μm 掩模版' : '空'), 's');
      } },
      { label: '填满产出槽 ×64', fn: () => {
        const r = lithoResultFor(tab, curMic || 10);
        st.out = mkStack(r, 64);
        log('演示：产出槽 → ' + itemName(r) + '×64（输出满）', 's');
      } },
      { label: '清空产出槽', fn: () => { st.out = null; log('演示：产出槽清空', 's'); } },
      { label: '结构：' + (st.formed ? '已成型' : '未成型'), fn: () => { st.formed = !st.formed; log('演示：结构 → ' + (st.formed ? '已成型' : '未成型'), 's'); } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette(tab, st) {
    return ['unit_operations:reticle_10um', 'unit_operations:reticle_6um', 'unit_operations:reticle_3um',
      'unit_operations:reticle_1um', 'unit_operations:coated_wafer', 'unit_operations:exposed_wafer_10um',
      'unit_operations:exposed_wafer_6um', 'unit_operations:exposed_wafer_3um', 'unit_operations:exposed_wafer_1um'];
  },
  kv(tab, st) {
    const ph = lithoPhase(st);
    const micron = lithoMicron(st);
    const stKey = ph;
    return `
      <div class="k">机器</div><div class="v">光刻机 · 投影曝光台（208×190 面板 + 物品栏 176×96；槽位 3 + 背包 36）</div>
      <div class="k">状态</div><div class="v">${L[LITHO_PHASE[stKey].key] || stKey}（phase=${ph}）${st.running ? ' · 推进中' : ''}</div>
      <div class="k">掩模版槽</div><div class="v">${st.reticle ? itemName(st.reticle.id) + '×' + st.reticle.count : '（空）'}</div>
      <div class="k">涂胶晶圆槽</div><div class="v">${st.wafer ? itemName(st.wafer.id) + '×' + st.wafer.count : '（空）'}（只收 coated_wafer）</div>
      <div class="k">产出槽</div><div class="v">${st.out ? itemName(st.out.id) + '×' + st.out.count : '（空）'}（拒放，可取出）</div>
      <div class="k">曝光进度</div><div class="v">${Math.round(st.progress)} / ${LITHO.TICKS} 刻（${Math.round(cl01(st.progress / LITHO.TICKS) * 100)}%）</div>
      <div class="k">电力</div><div class="v">${fmt(Math.round(st.energy))} / ${fmt(st.maxEnergy)} FE · ${fmt(LITHO.FE_PER_TICK)} FE/t · 制程 ${micron > 0 ? micron + ' μm' : '—（未插掩模版）'}</div>
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    const micron = lithoMicron(st);
    return `<p>光刻机 · 投影曝光台：面板 208×190 + 10px 缝 + 原版物品栏 176×96 = 整屏 208×296。暖瓷标题条 + 黄铜下沿 + 掩模版徽标；状态凹槽 (8,20) LED 告示 + UV 徽标；左侧 FE 玻璃竖条 (10,40,14×112) + 电力读数；光路腔 (76,34,56×124)：灯室 → 掩模版槽 (95,55) → 三环投影物镜 + 紫外光束（束高 = 曝光进度，缺电暗紫）→ 涂胶晶圆槽 (95,120) → 晶圆台 + 对准十字；右侧曝光进度 (136,38) + 产出槽 (159,92) + 流向箭头 + 制程档位 pip（10/6/3/1 μm）；底部 4 chips（未成型 / 缺电 / 缺晶圆 / 输出满）。（<code>LithographyScreen.drawMachine</code>）</p>
      <p>槽位规则（<code>LithographyMenu</code>）：掩模版槽只收 <code>*reticle_*</code>（循环件，不消耗；换不同 μm = 切配方并清进度）；涂胶晶圆槽只收 <code>coated_wafer</code>；产出槽拒放、可取出；Shift+左键：掩模版 / 涂胶晶圆自动进对应机器槽（其余物品不动），机器槽 → 背包。数值：200 刻 × 1024 FE/t = 204,800 FE / 片，容量 400,000 FE。无面板按钮。当前制程：${micron > 0 ? micron + ' μm → ' + itemName(lithoResultFor(tab, micron)) : '未插掩模版'}。</p>`;
  },
  step: lithoStep,
  draw(tab, st, t) {
    const W = 208, H = 296, PW = LITHO.PANEL_W, PH = LITHO.PANEL_H;
    const ph = lithoPhase(st);
    const P = LITHO_PHASE[ph];
    const formed = st.formed;
    const micron = lithoMicron(st);
    const progress = st.progress || 0;
    const required = st.required || LITHO.TICKS;
    const energy = Math.max(0, Math.round(st.energy));
    const cap = Math.max(0, Math.round(st.maxEnergy));
    const wafer = st.wafer;
    const out = st.out;
    const lowPower = energy < LITHO.FE_PER_TICK;
    const frac = cl01(progress / Math.max(1, required));
    const lampOn = formed && micron > 0 && (!!wafer || progress > 0);
    const exposing = ph === 'exposing';
    const aligned = formed && micron > 0 && !!wafer;
    const R = (x, y, w, h, c) => fill(x, y, w, h, c);
    const T = (s, x, ytop, ts, color, align, maxW) => txt(s, x, ytop, color, ts, align === 1 ? 1 : (align === 2 ? 2 : 0), false, maxW || 0);

    // 背景（暖黑纵向渐变）
    for (let y = 0; y < H; y++) {
      const k = y / (H - 1);
      const r0 = Math.round(26 + (10 - 26) * k), g0 = Math.round(22 + (9 - 22) * k), b0 = Math.round(18 + (8 - 18) * k);
      fill(0, y, W, 1, `rgb(${r0},${g0},${b0})`);
    }

    // ── 底盘 / 暖瓷标题条 ──
    R(0, 0, PW, PH, '#1b1813');
    R(2, 2, PW - 4, PH - 4, '#23262b');
    R(2, 2, PW - 4, 1, '#333840');
    R(2, 2, PW - 4, 15, '#dcd2b4');
    R(2, 2, PW - 4, 1, '#eee7c9');
    R(2, 16, PW - 4, 1, '#b7ab8c');
    R(2, 17, PW - 4, 1, '#b9833a');
    R(2, 18, PW - 4, 1, '#15120e');
    R(8, 5, 10, 10, '#75511e');
    R(9, 6, 8, 8, '#e8dcbc');
    for (const [px, py] of [[10, 8], [13, 8], [10, 11], [13, 11]]) R(px, py, 2, 2, '#75511e');
    T(L['gui.unit_operations.lithography.header'] || '光刻机 · LITHOGRAPHY', PW / 2, 5, 1.0, '#2a251e', 1, 168);
    R(194, 8, 3, 3, '#75511e');
    R(194, 8, 1, 1, '#ecc883');

    // ── 状态凹槽 ──
    R(8, 20, 192, 12, '#0e1114');
    R(8, 20, 192, 1, '#07090b');
    R(8, 31, 192, 1, '#1b232a');
    R(11, 23, 6, 6, '#1b1813');
    R(12, 24, 4, 4, P.col);
    R(12, 24, 4, 1, P.hi);
    T(L[P.key] || ph, 20, 22, 1.0, P.col, 0, 156);
    R(181, 22, 16, 9, '#1a1024');
    R(181, 22, 16, 1, '#5a3a78');
    T('UV', 189, 24, 0.62, '#d8a6f5', 1);

    // ── 左侧 FE 电力竖条 + 读数 + 对准靶标 ──
    R(10, 40, 14, 112, '#3a4650');
    R(11, 41, 12, 110, '#07090b');
    R(12, 42, 10, 108, '#10141a');
    let fh = jr(108 * cl01(cap > 0 ? energy / cap : 0));
    if (energy > 0 && fh === 0) fh = 1;
    fh = Math.max(0, Math.min(108, fh));
    const lowF = energy > 0 && lowPower;
    if (fh > 0) {
      R(12, 150 - fh, 10, fh, lowF ? '#cf6230' : '#d9a441');
      R(12, 150 - fh, 10, 1, lowF ? '#e8853f' : '#f2cd72');
    }
    for (const p of [25, 50, 75]) R(12, 150 - jr(108 * p / 100), 10, 1, '#2a323a');
    T(L['gui.unit_operations.lithography.energy'] || '电力', 28, 40, 0.95, '#eee7c9', 0);
    T(fmt(energy), 28, 51, 0.85, '#f2cd72', 0, 44);
    T('/ ' + fmt(cap), 28, 61, 0.75, '#8a97a3', 0, 44);
    T('FE', 28, 70, 0.7, '#8a97a3', 0);
    R(28, 82, 40, 1, '#3a4650');
    T((L['gui.unit_operations.lithography.draw_value'] || '%s FE/t').replace('%s', fmt(LITHO.FE_PER_TICK)), 28, 88, 0.72, '#eee7c9', 0, 44);
    // 对准靶标
    (() => {
      const cx = 50, cy = 125, line = '#3a4650', ring = '#6e5a36';
      R(cx - 12, cy, 25, 1, line); R(cx, cy - 12, 1, 25, line);
      for (let dy = -8; dy <= 8; dy++) for (let dx = -8; dx <= 8; dx++) {
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist >= 7.0 && dist <= 8.4) R(cx + dx, cy + dy, 1, 1, ring);
      }
      const inner = aligned ? '#5fb3b8' : '#3c4a52';
      const hi = aligned ? '#a8d2e2' : '#4e5c64';
      for (let dy = -3; dy <= 3; dy++) for (let dx = -3; dx <= 3; dx++) {
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist >= 2.4 && dist <= 3.4) R(cx + dx, cy + dy, 1, 1, inner);
      }
      R(cx, cy, 1, 1, hi);
    })();

    // ── 中央光路腔 ──
    R(76, 34, 56, 124, '#0d1115');
    R(76, 34, 56, 1, '#3a4650');
    R(76, 157, 56, 1, '#3a4650');
    R(76, 34, 1, 124, '#3a4650');
    R(131, 34, 1, 124, '#3a4650');
    for (const [cx, cy, cw, ch] of [[79, 37, 4, 1], [79, 37, 1, 4], [126, 37, 4, 1], [129, 37, 1, 4],
      [79, 153, 4, 1], [79, 150, 1, 4], [126, 153, 4, 1], [129, 150, 1, 4]]) R(cx, cy, cw, ch, '#3f4e5a');
    // 汞灯灯室
    R(88, 36, 4, 8, '#d6a75c'); R(116, 36, 4, 8, '#d6a75c');
    R(88, 36, 4, 1, '#ecc883'); R(116, 36, 4, 1, '#ecc883');
    R(88, 42, 4, 1, '#75511e'); R(116, 42, 4, 1, '#75511e');
    R(91, 37, 26, 6, '#262e36');
    R(91, 37, 26, 1, '#3b4650');
    R(94, 38, 20, 4, '#1a1024');
    if (lampOn) {
      R(96, 39, 16, 2, exposing ? '#d8a6f5' : '#9b5bd0');
      R(100, 39, 8, 2, exposing ? '#f4e6ff' : '#d8a6f5');
    } else R(96, 39, 16, 2, '#2a1e36');
    const rail = lampOn ? '#5a3a78' : '#2a1f33';
    R(88, 44, 2, 10, rail); R(118, 44, 2, 10, rail);
    T(L['gui.unit_operations.lithography.slot.reticle'] || '掩模版', 104, 45, 0.85, '#eee7c9', 1);
    drawWell(LITHO.RETICLE_X - 1, LITHO.RETICLE_Y - 1);
    const LFR = (x, y, w, h, ln, c) => {
      R(x, y, ln, 1, c); R(x, y, 1, ln, c);
      R(x + w - ln, y, ln, 1, c); R(x + w - 1, y, 1, ln, c);
      R(x, y + h - 1, ln, 1, c); R(x, y + h - ln, 1, ln, c);
      R(x + w - ln, y + h - 1, ln, 1, c); R(x + w - 1, y + h - ln, 1, ln, c);
    };
    LFR(92, 52, 24, 24, 5, '#d6a75c');
    // 投影物镜三环
    for (const cy of [83, 95, 107]) {
      R(86, cy - 2, 36, 1, '#2a2118');
      R(85, cy - 1, 38, 1, '#b9833a');
      R(84, cy, 40, 1, '#d6a75c');
      R(85, cy + 1, 38, 1, '#8a5f26');
      R(86, cy + 2, 36, 1, '#2a2118');
      R(87, cy - 1, 6, 1, '#ecc883');
      R(117, cy - 1, 4, 1, '#ecc883');
    }
    // 紫外光束（束高 = 曝光进度；缺电暗紫）
    R(101, 75, 6, 42, '#1a1024');
    for (let gy = 75; gy < 117; gy += 4) R(103, gy, 1, 2, '#2a1d3a');
    const bfh = Math.max(0, Math.min(42, Math.round(42 * frac)));
    if (bfh > 0) {
      const stall = lowPower;
      const by = 117 - bfh;
      R(101, by, 6, bfh, stall ? '#6b4a85' : '#9b5bd0');
      R(103, by, 2, bfh, stall ? '#9b7ab8' : '#d8a6f5');
      R(101, by, 6, 1, stall ? '#9b7ab8' : '#f4e6ff');
    }
    // 对准十字
    const ac = aligned ? '#5fb3b8' : '#3c4a52';
    const ahi = aligned ? '#a8d2e2' : '#4e5c64';
    for (const cx of [80, 127]) {
      R(cx, 93, 1, 5, ac); R(cx - 2, 95, 5, 1, ac); R(cx, 95, 1, 1, ahi);
    }
    drawWell(LITHO.WAFER_X - 1, LITHO.WAFER_Y - 1);
    LFR(92, 117, 24, 24, 5, '#d6a75c');
    T(L['gui.unit_operations.lithography.slot.wafer_full'] || '涂胶晶圆', 104, 143, 0.85, '#eee7c9', 1);
    R(86, 153, 36, 1, '#d6a75c');
    R(86, 154, 36, 2, '#2a2118');

    // ── 右上：曝光进度 ──
    T(L['gui.unit_operations.lithography.progress'] || '曝光进度', 136, 38, 0.78, '#8a97a3', 0);
    T(Math.round(100 * frac) + '%', 200, 38, 0.9, '#d8a6f5', 2);
    R(136, 49, 64, 10, '#0d1013');
    R(137, 50, 62, 8, '#0b0e12');
    const fw = Math.round(62 * frac);
    if (fw > 0) {
      R(137, 50, fw, 8, lowPower ? '#6b4a85' : '#9b5bd0');
      R(137, 50, fw, 1, lowPower ? '#9b7ab8' : '#d8a6f5');
    }
    for (const p of [25, 50, 75]) R(137 + Math.round(62 * p / 100), 51, 1, 6, '#241a30');
    T((L['gui.unit_operations.lithography.ticks'] || '%s / %s 刻').replace('%s', Math.round(progress)).replace('%s', required), 136, 62, 0.75, '#eee7c9', 0, 64);
    R(136, 73, 64, 1, '#343e48');

    // ── 右中：产出槽 + 流向箭头 ──
    T(L['gui.unit_operations.lithography.slot.output'] || '产出', 136, 78, 0.8, '#8a97a3', 0);
    let outTxt, outCol;
    if (!out) { outTxt = L['gui.unit_operations.lithography.output.empty'] || '空'; outCol = '#7e8a96'; }
    else if (out.count >= 64) { outTxt = L['gui.unit_operations.lithography.output.full'] || '已满'; outCol = '#eea055'; }
    else { outTxt = L['gui.unit_operations.lithography.output.ready'] || '待取'; outCol = '#eee7c9'; }
    T(outTxt, 200, 78, 0.72, outCol, 2);
    const arrowCol = out ? '#63c06c' : ((formed && micron > 0) ? '#d6a75c' : '#4a4034');
    R(133, 99, 19, 2, arrowCol);
    R(152, 96, 1, 8, arrowCol); R(153, 97, 1, 6, arrowCol); R(154, 98, 1, 4, arrowCol); R(155, 99, 1, 2, arrowCol);
    drawWell(LITHO.OUT_X - 1, LITHO.OUT_Y - 1);
    LFR(156, 89, 22, 22, 4, '#d6a75c');
    if (out) T(itemName(out.id), 168, 111, 0.68, '#eee7c9', 1, 62);
    R(136, 122, 64, 1, '#343e48');

    // ── 右下：制程档位 ──
    T(L['gui.unit_operations.lithography.process'] || '制程', 136, 126, 0.8, '#8a97a3', 0);
    T(micron > 0 ? ((L['gui.unit_operations.lithography.process.readout'] || '%s μm').replace('%s', String(micron))) : '—',
      200, 131, 1.5, micron > 0 ? '#ecc883' : '#5a6570', 2, 62);
    for (let i = 0; i < 4; i++) {
      const x = 136 + 15 * i;
      const on = micron === LITHO.MICRONS[i];
      R(x, 146, 14, 8, on ? '#75511e' : '#343e48');
      R(x + 1, 147, 12, 6, on ? '#d6a75c' : '#1e242b');
      if (on) R(x + 1, 147, 12, 1, '#ecc883');
      T(String(LITHO.MICRONS[i]), x + 7, 148, 0.55, on ? '#2a251e' : '#7e8a96', 1, 12);
    }

    // ── 底部状态 chips ──
    const chips = [
      [L['gui.unit_operations.lithography.chip.unformed'] || '未成型', !formed, '#b24a26', '#cf6230'],
      [L['gui.unit_operations.lithography.chip.no_power'] || '缺电', formed && micron > 0 && (!!wafer || progress > 0) && lowPower, '#b8702e', '#eea055'],
      [L['gui.unit_operations.lithography.chip.no_wafer'] || '缺晶圆', formed && micron > 0 && !wafer && progress === 0, '#9a7428', '#d9a441'],
      [L['gui.unit_operations.lithography.chip.output_full'] || '输出满', lithoOutputFull(st), '#a04a24', '#e8853f'],
    ];
    const ts = 0.8, gap = 3;
    const widths = chips.map(c => Math.round(txtW(c[0], ts, false)) + 10);
    const total = widths.reduce((a, b) => a + b, 0) + gap * (chips.length - 1);
    let cx = Math.floor((PW - total) / 2);
    for (let i = 0; i < chips.length; i++) {
      const [name, on, bg, hi] = chips[i], w = widths[i];
      if (on) {
        R(cx, 161, w, 10, '#0d1013');
        R(cx + 1, 162, w - 2, 8, bg);
        R(cx + 1, 162, w - 2, 1, hi);
        T(name, cx + w / 2, 163, ts, '#eee7c9', 1, w - 4);
      } else {
        R(cx, 161, w, 10, '#343e48');
        R(cx + 1, 162, w - 2, 8, '#1e242b');
        T(name, cx + w / 2, 163, ts, '#7e8a96', 1, w - 4);
      }
      cx += w + gap;
    }

    // ── 页脚 ──
    R(8, 175, 192, 1, '#343e48');
    T(L['gui.unit_operations.lithography.footer'] || 'UNIT OPERATIONS · LITHOGRAPHY', 104, 178, 0.68, '#7c8792', 1);
    R(4, 184, 3, 3, '#100d0a'); R(5, 185, 2, 2, '#b9833a');
    R(201, 184, 3, 3, '#100d0a'); R(202, 185, 2, 2, '#b9833a');

    // ── 原版物品栏 + 槽内物品 ──
    drawVanillaInv(LITHO.INV_X, LITHO.INV_Y);
    txt('物品栏', LITHO.INV_X + 8, LITHO.INV_Y + 4, '#404040', 1.0, 0, false, 0);
    drawSlots(st, FAM.lithography.slots(tab, st));
    drawCarried();
  },
};

/* ─────────────────────────────────────────────────────────────────────
   10. 计算柜维护 ComputerMaintenanceScreen（520×348 纯界面）
   ───────────────────────────────────────────────────────────────────── */
const MAINT_DUR = [100, 72, 0, 88, 41, 100, 0, 65, 100, 22, 0, 54];
const MAINT_KIND = [0, 0, 0, 1, 1, 1, 0, 0, 1, 1, 1, 0];
const MAINT_NEED = [2, 1, 2, 1, 1, 1, 2, 2, 1, 1, 1, 2];
function maintLight(d) { return d <= 0 ? 2 : (d < 30 ? 1 : 0); }
function maintItemId(kind) { return kind === 0 ? 'create:electron_tube' : 'unit_operations:maintenance_kit'; }
function maintItemName(kind) { return kind === 0 ? '电子管' : itemName('unit_operations:maintenance_kit'); }
FAM.maint = {
  init(tab) {
    return { page: 0, dur: MAINT_DUR.slice(), have: { tube: 4, kit: 2 },
      rects: {}, logs: [] };
  },
  slots() { return []; },
  onEnter(tab, st) { st.page = 0; },
  click(tab, st, x, y, button) {
    if (button !== 0) return false;
    const P = 520, H = 348;
    const count = st.dur.length, pages = Math.max(1, Math.ceil(count / 8));
    if (inRect(x, y, P - 28, 8, 20, 18)) { log('点击「x」→ onClose()（关闭界面）', 's'); return true; }
    if (inRect(x, y, 14, H - 28, 46, 18)) {
      if (st.page > 0) { st.page--; log(`点击「上一页」→ page=${st.page}（本地翻页，不发包）`, 's'); }
      else log('点击「上一页」→ 禁用态（已在第 1 页）', '');
      return true;
    }
    if (inRect(x, y, 64, H - 28, 46, 18)) {
      if (st.page + 1 < pages) { st.page++; log(`点击「下一页」→ page=${st.page}（本地翻页，不发包）`, 's'); }
      else log('点击「下一页」→ 禁用态（已是最后一页）', '');
      return true;
    }
    if (inRect(x, y, P - 14 - 90, H - 28, 90, 18)) {
      let anyWorn = st.dur.some(d => d < 100);
      if (!anyWorn) { log('点击「全部更换」→ 禁用态（replaceAllEnabled=false）：吃掉点击，不发送按钮包', ''); return true; }
      const need = { tube: 0, kit: 0 };
      st.dur.forEach((d, i) => { if (d < 100) need[MAINT_KIND[i] === 0 ? 'tube' : 'kit'] += MAINT_NEED[i]; });
      let ok = true;
      for (const k of ['tube', 'kit']) if (need[k] > st.have[k]) {
        ok = false;
        log(`点击「全部更换」→ <span class="b">按钮 id=64</span>（BTN_REPLACE_ALL）→ 服务端拒绝：更换全部需要 ${k === 'tube' ? '电子管' : '保养套件'} ×${need[k]}，现有 ${st.have[k]}`, '');
      }
      if (ok) {
        st.dur = st.dur.map(() => 100);
        st.have.tube -= need.tube; st.have.kit -= need.kit;
        log(`点击「全部更换」→ <span class="b">按钮 id=64</span> → <span class="s">clickMenuButton(64)</span> → BTN_REPLACE_ALL：全部寿命回满（消耗 电子管×${need.tube}、保养套件×${need.kit}）`, 'ok');
      }
      return true;
    }
    const rowY = 56;
    for (let row = 0; row < 8; row++) {
      const idx = st.page * 8 + row;
      if (idx >= count) continue;
      const bx = P - 8 - 58, by = rowY + row * 30 + 5;
      if (inRect(x, y, bx, by, 58, 18)) {
        if (st.dur[idx] >= 100) { log(`点击计算柜 #${idx + 1}「已满」→ 禁用态（durability=100）：吃掉点击，不发送按钮包`, ''); return true; }
        const kind = MAINT_KIND[idx], need = MAINT_NEED[idx];
        const key = kind === 0 ? 'tube' : 'kit';
        if (st.have[key] < need) {
          log(`点击计算柜 #${idx + 1}「更换」→ <span class="b">按钮 id=${idx}</span> → 服务端拒绝：缺少 ${maintItemName(kind)}（需 ${need}，现有 ${st.have[key]}）`, '');
        } else {
          st.have[key] -= need; st.dur[idx] = 100;
          log(`点击计算柜 #${idx + 1}「更换」→ <span class="b">按钮 id=${idx}</span> → <span class="s">clickMenuButton(${idx})</span> → 更换 1 台（消耗 ${maintItemName(kind)}×${need}，寿命回满）`, 'ok');
        }
        return true;
      }
    }
    return true;
  },
  hover(tab, st, x, y) {
    const P = 520, H = 348;
    if (inRect(x, y, P - 14 - 90, H - 28, 90, 18)) return '全部更换（按钮 id=64；无磨损柜时禁用）';
    const rowY = 56;
    for (let row = 0; row < 8; row++) {
      const idx = st.page * 8 + row;
      if (idx >= st.dur.length) continue;
      if (inRect(x, y, P - 8 - 58, rowY + row * 30 + 5, 58, 18)) {
        return st.dur[idx] < 100 ? `更换计算柜 #${idx + 1}（按钮 id=${idx}）` : '已满（禁用）';
      }
    }
    return null;
  },
  wheel() { return false; },
  demo(tab, st) {
    return [
      { label: '补维护物品', fn: () => { st.have.tube += 4; st.have.kit += 2; log('演示：背包 +电子管×4，+保养套件×2', 's'); } },
      { label: '全部磨损到 0', fn: () => { st.dur = st.dur.map(() => 0); log('演示：全部计算柜寿命 → 0（红灯）', 's'); } },
      { label: '所有红灯换新', fn: () => { st.dur = st.dur.map(d => d <= 0 ? 100 : d); log('演示：红柜寿命回满', 's'); } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette(tab, st) { return ['unit_operations:maintenance_kit', 'create:electron_tube']; },
  kv(tab, st) {
    const pages = Math.max(1, Math.ceil(st.dur.length / 8));
    const worn = st.dur.filter(d => d < 100).length;
    return `
      <div class="k">界面</div><div class="v">计算柜维护 / 更换（520×348 纯界面，8 行一页）</div>
      <div class="k">页 / 单元</div><div class="v">第 ${st.page + 1} / ${pages} 页 · 共 ${st.dur.length} 个维护单元 · 磨损 ${worn} 台</div>
      <div class="k">背包维护物品</div><div class="v">电子管 ×${st.have.tube} · 保养套件 ×${st.have.kit}</div>
      <div class="k">红/黄/绿</div><div class="v">红 ${st.dur.filter(d => d <= 0).length} · 黄 ${st.dur.filter(d => d > 0 && d < 30).length} · 绿 ${st.dur.filter(d => d >= 30).length}</div>
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    return `<p>计算柜维护界面 520×348：逐柜列出 位置编号 / 寿命条与百分比 / 指示灯（绿·黄&lt;30%·红=0）/ 所需维护物品与数量（缺件红字）/「更换」按钮；底栏「上一页 / 下一页 / 全部更换」，右上「x」关闭。</p>
      <p>按钮协议（<code>ComputerMaintenanceScreen.mouseClicked</code>）：单柜「更换」→ <code>按钮 id = 该柜下标</code>（仅 <code>durabilityPct &lt; 100</code> 才发；已满 / 缺件不发或服务端拒绝）；「全部更换」→ <code>按钮 id = 64</code>（<code>BTN_REPLACE_ALL</code>，无磨损柜时禁用态不发包）；翻页为客户端本地状态、不发包。</p>`;
  },
  step() {},
  draw(tab, st, t) {
    const P = 520, H = 348;
    const COL_BG = '#0e2238', COL_PANEL = '#143452', COL_ROW = '#0e2945', COL_LINE = '#2a5578', COL_TEXT = '#d6e9fa',
      COL_DIM = '#7fa3c4', COL_CYAN = '#6fd3ff', COL_AMBER = '#ffd166', COL_RED = '#ff6b6b', COL_GREEN = '#5fe0c8',
      COL_BTN = '#1c4469', COL_BTN_HOVER = '#275480', COL_BTN_DISABLED = '#1a2c3e';
    fill(0, 0, P, H, COL_BG);
    fill(0, 0, P, H, '#0e2238');
    // 面板
    fill(0, 0, P, H, COL_PANEL);
    fill(0, 0, P, 2, COL_CYAN);
    border(0, 0, P, H, COL_LINE);
    txt('计算柜维护 / 更换', 14, 10, COL_TEXT, 1.0, 0, true);
    const pages = Math.max(1, Math.ceil(st.dur.length / 8));
    txt(`第 ${st.page + 1} / ${pages} 页 · 共 ${st.dur.length} 个维护单元`, 14, 24, COL_DIM, 1.0, 0);
    // 关闭
    const closeHov = inRect(mouse.x, mouse.y, P - 28, 8, 20, 18) && mouse.in;
    fill(P - 28, 8, 20, 18, closeHov ? COL_BTN_HOVER : COL_BTN);
    txt('x', P - 18, 13, closeHov ? COL_AMBER : COL_TEXT, 1.0, 1);
    // 表头
    const hy = 42;
    txt('维护单元 / 位置', 14, hy, COL_CYAN, 1.0, 0);
    txt('寿命', 170, hy, COL_CYAN, 1.0, 0);
    txt('指示灯', 300, hy, COL_CYAN, 1.0, 0);
    txt('所需维护物品', 352, hy, COL_CYAN, 1.0, 0);
    // 行
    const rowY = 56;
    for (let row = 0; row < 8; row++) {
      const idx = st.page * 8 + row;
      if (idx >= st.dur.length) continue;
      const rx = 8, rw = P - 16, ry = rowY + row * 30;
      fill(rx, ry, rw, 28, COL_ROW);
      const pct = st.dur[idx];
      txt(`计算柜 #${idx + 1} (${(idx % 4) * 2}, ${1 + (idx >> 2) * 2}, 0)`, rx + 6, ry + 4, COL_TEXT, 1.0, 0);
      txt('计算柜处理器', rx + 6, ry + 15, COL_DIM, 1.0, 0);
      // 寿命条
      fill(170, ry + 10, 100, 8, '#05101d');
      const light = maintLight(pct);
      const fillCol = light === 2 ? COL_RED : light === 1 ? COL_AMBER : COL_GREEN;
      const fw = Math.round(100 * pct / 100);
      if (fw > 0) fill(170, ry + 10, fw, 8, fillCol);
      txt(pct + '%', 276, ry + 10, light === 2 ? COL_RED : light === 1 ? COL_AMBER : COL_TEXT, 1.0, 0);
      // 灯
      fill(300, ry + 6, 8, 8, fillCol);
      txt(light === 2 ? '红灯 需更换' : light === 1 ? '黄灯 低寿命' : '绿灯 正常', 312, ry + 6, COL_TEXT, 1.0, 0);
      // 所需物品
      const kind = MAINT_KIND[idx], need = MAINT_NEED[idx];
      const iid = maintItemId(kind);
      const have = st.have[kind === 0 ? 'tube' : 'kit'];
      const enough = have >= need;
      drawItem(352, ry + 6, mkStack(iid, 1), false);
      txt(maintItemName(kind) + ' x' + need, 372, ry + 4, enough ? COL_TEXT : COL_RED, 1.0, 0);
      txt('背包 ' + have, 372, ry + 15, enough ? COL_DIM : COL_RED, 1.0, 0);
      // 更换按钮
      const bx = P - 8 - 58, by = ry + 5;
      const worn = pct < 100;
      const hov = inRect(mouse.x, mouse.y, bx, by, 58, 18) && mouse.in;
      fill(bx, by, 58, 18, !worn ? COL_BTN_DISABLED : (hov ? COL_BTN_HOVER : COL_BTN));
      border(bx, by, 58, 18, worn ? COL_CYAN : COL_LINE);
      txt(worn ? '更换' : '已满', bx + 29, by + 5, worn ? COL_TEXT : COL_DIM, 1.0, 1);
    }
    // 缺件提示
    let anyMissing = false;
    for (let row = 0; row < 8; row++) {
      const idx = st.page * 8 + row;
      if (idx >= st.dur.length) continue;
      if (st.dur[idx] < 100 && st.have[MAINT_KIND[idx] === 0 ? 'tube' : 'kit'] < MAINT_NEED[idx]) anyMissing = true;
    }
    if (anyMissing) txt('背包缺少维护物品（红色项），无法更换', 14, H - 46, COL_RED, 1.0, 0);
    // 底栏
    const fy = H - 28;
    const drawBtn = (r, label, enabled) => {
      const hov = enabled && mouse.in && inRect(mouse.x, mouse.y, r[0], r[1], r[2], r[3]);
      fill(r[0], r[1], r[2], r[3], enabled ? (hov ? COL_BTN_HOVER : COL_BTN) : COL_BTN_DISABLED);
      border(r[0], r[1], r[2], r[3], enabled ? COL_CYAN : COL_LINE);
      txt(label, r[0] + r[2] / 2, r[1] + 5, enabled ? COL_TEXT : COL_DIM, 1.0, 1);
    };
    drawBtn([14, fy, 46, 18], '上一页', st.page > 0);
    drawBtn([64, fy, 46, 18], '下一页', st.page + 1 < pages);
    const anyWorn = st.dur.some(d => d < 100);
    drawBtn([P - 14 - 90, fy, 90, 18], '全部更换', anyWorn);
  },
};

/* ─────────────────────────────────────────────────────────────────────
   11. 研究终端（定稿新研究界面 · 内嵌独立文档 iframe srcdoc：
       竖向树 / 三机分级 T0 T1 T2 / 传递归约显示边 / 直角正交走线 /
       详情 / 队列 / 维护 / 状态预设）
   ───────────────────────────────────────────────────────────────────── */
let RES_SNAP = null;
if (typeof window !== 'undefined') {
  window.addEventListener('message', ev => {
    const d = ev && ev.data;
    if (!d || d.__research !== 1) return;
    if (d.type === 'log') { log(d.html, d.cls || ''); try { refreshSide(); } catch (e) {} }
    else if (d.type === 'snap') RES_SNAP = d.snap;
  });
}
function resFrame() { return document.getElementById('researchFrame'); }
function resHost() { return document.getElementById('researchHost'); }
function resApi() {
  try { const f = resFrame(); return f && f.contentWindow ? (f.contentWindow.__RU || null) : null; } catch (e) { return null; }
}
function resSnap() {
  const a = resApi();
  if (a) { try { return a.stateSnapshot(); } catch (e) { /* 退化读 postMessage 快照 */ } }
  return RES_SNAP;
}
function resLoadDoc() {
  const f = resFrame();
  if (!f || !DATA.research || !DATA.research.html) return;
  f.setAttribute('srcdoc', DATA.research.html);
}
/** 研究内嵌页的显示倍率：自适应 = 按可用宽度等比缩到 ≤1（最大 1280×720）；x2/x3/x4 = 1.0 / 1.5 / 2.0 */
function researchScale() {
  if (zoomMode !== 'auto') {
    const m = parseInt(zoomMode, 10) || 3;
    return m === 2 ? 1 : (m === 3 ? 1.5 : 2);
  }
  const winW = (typeof window !== 'undefined' && window.innerWidth) || 1280;
  return clamp(Math.min(1284, winW - 44) / 1280, 0.45, 1);
}
/** 切换当前标签页 / 缩放时同步：研究页显示内嵌 iframe 并隐藏 canvas，其余 40 页反之 */
function syncResearchView() {
  const cvEl = document.getElementById('cv'), host = resHost(), f = resFrame();
  if (!cvEl || !host || !f) return;
  const isRes = !!(curTab && curTab.family === 'research');
  host.classList.toggle('on', isRes);
  cvEl.style.display = isRes ? 'none' : 'block';
  if (!isRes) return;
  if (!f.getAttribute('srcdoc')) resLoadDoc();
  const s = researchScale();
  host.style.width = Math.round(1280 * s) + 'px';
  host.style.height = Math.round(720 * s) + 'px';
  f.style.transform = 'scale(' + s + ')';
}
function resStateZh(s) {
  return { done: '已完成', ready: '可研究', doing: '研究中', queued: '排队中', paused: '停机', locked: '锁定' }[s] || s;
}
FAM.research = {
  init(tab) {
    return { booted: false };
  },
  onEnter(tab, st) {
    if (!st.booted) { st.booted = true; resLoadDoc(); }
    syncResearchView();
  },
  slots() { return []; },
  click() { return false; },
  hover() { return null; },
  wheel() { return false; },
  demo(tab, st) {
    const api = () => resApi();
    return [
      { label: '完成队首', fn: () => {
        const a = api();
        if (!a) { log('研究终端尚未就绪（稍候再点）', ''); return; }
        const S = a.cur();
        if (!S.queue.length) { log('演示：队列为空', ''); return; }
        const id = S.queue[0];
        a.completeHead(S, a.BY[id]);
        log(`演示：直接完成队首「${a.BY[id].title}」`, 's');
      } },
      { label: '清空队列', fn: () => {
        const a = api();
        if (a) { a.clearQueue(); log('演示：清空研究队列', 's'); }
      } },
      { label: '重置当前机器', fn: () => {
        const a = api();
        if (a) { a.resetMachine(); log('演示：重置当前研究机器（含模拟库存）', 's'); }
      } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette() { return []; },
  kv(tab, st) {
    const s = resSnap();
    if (!s) return `<div class="k">界面</div><div class="v">研究终端（定稿新研究界面，内嵌加载中…）</div>`;
    const units = s.units || [];
    const y = units.filter(u => u.life > 0 && u.life < 30).length;
    const r = units.filter(u => u.life <= 0).length;
    const sel = s.selectedTitle ? `${s.selectedTitle} · ${resStateZh(s.selectedState)} · ${s.selectedCards} 卡 · ${s.selectedSec} s` : '—';
    const pre = (s.selectedPrereq || []).length ? s.selectedPrereq.join('，') : '— 起点';
    return `
      <div class="k">界面</div><div class="v">研究终端 · 定稿新研究界面（竖向树 / 三机分级 / 正交走线 / 详情 / 队列 / 维护；内嵌 1280×720）</div>
      <div class="k">机器</div><div class="v">${s.machineName} · ${s.tier} · 可见 ${s.visible}/${s.total} 节点 · 显示边 ${s.edges}（过桥缺口 ${s.bridges}）</div>
      <div class="k">选中节点</div><div class="v">${sel}</div>
      <div class="k">真实前置</div><div class="v">${pre}${s.selectedPrereq.length ? '（' + s.selectedPrereq.length + ' 项；树上仅画传递归约后的显示边）' : ''}</div>
      <div class="k">队列</div><div class="v">${s.queueLen} / ${s.slots}${s.queueLen ? ' · 队首 ' + s.headTitle + ' ' + Math.round(s.progress * 100) + '%' : ''}</div>
      <div class="k">已完成</div><div class="v">${s.done.length} / ${s.total}${s.machine !== 'desk' ? ' · 维护 黄 ' + y + ' · 红 ' + r : ' · 桌面模式（免电·免过热）'}</div>
      <div class="k">状态预设</div><div class="v">${s.scenario} · ${s.playing ? '推进中' : '已暂停'} · 阶段 ${s.stage}</div>
      <div class="k">按钮协议</div><div class="v">入队 0..32（研究节点下标，不含起点）· 移出 64..96（64 + 队列位下标）· 维护 200</div>
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    return `<p><b>定稿新研究界面</b>（<code>预览/研究界面-20261230/</code> 定案，已内嵌进本页，单文件离线可用）：现代非像素排版，三台机器共用同一套竖向树（根在上、前置在上、后继在下，P0→P4 阶段分段）。</p>
      <ul>
        <li><b>三机分级可见</b>：木质研究桌 T0（22/63，P0 + P1 rank≤2）/ 1980 小型机 T1（50/63，P0–P3）/ 晶体管终端 T2（63/63，含 P4）；低级机不显示高级节点及其连线、阶段带、计数。</li>
        <li><b>显示边</b>：仅显示层传递归约后 T2 87 / T1 68 / T0 24 条；直角正交走线（卡底出 / 卡顶入，0/2/4 弯且 ≤4，近边 2 弯 Z 形、同源/同目标共干、两侧外走廊、过桥缺口）；纯实线高亮，无虚线动画。</li>
        <li><b>节点图标</b>：63 个节点全部用真实物品贴图（电解固定用石墨电极）+ 13 张自绘 16×16 图标（<code>textures/gui/research_nodes/</code>），PNG 全部 base64 内嵌。</li>
        <li><b>交互</b>：点选节点 → 右侧详情（前置 chips / 成本 / 产出 / 解锁配方展开）；详情主按钮「加入研究队列 / 移出队列」；底部队列条（队首进度环 + 8 槽，T0 单槽）；阶段页签 P0–P4 / 小地图 / 滚轮缩放 / 拖动平移 / 双击聚焦；顶栏机器切换、状态预设（正常 / 缺电 / 供电不足 / 缺卡 / 过热 / 线缆冲突 / 网络未加载 / 缺少最低柜机 / 计算柜全部失效 / 未成型 / 旧固定模式）、播放暂停、重置、节点状态（可研 / 完成 / 锁定 / 研究中）、维护弹层（逐柜更换 / 分页 / 全部更换）。</li>
        <li><b>按钮协议</b>（<code>ResearchTerminalMenu</code> / <code>ResearchUiLayout</code>）：入队 <code>0..32</code>（研究节点下标，不含起点）→ <code>clickMenuButton(id)</code>；移出队列 <code>64..96</code>（64 + 队列位下标）；维护 <code>200</code>（<code>BTN_OPEN_MAINTENANCE</code> → <code>ComputerMaintenanceScreen</code>）；锁定（缺前置）/ 已完成 / 队列满 / 队首已扣卡时不发按钮包。</li>
      </ul>
      <p>数据来自真实 <code>research_tree.json</code>（63 节点 / 7 分支 / 成本 / 真实前置 / 解锁配方）与 <code>zh_cn.json</code>；数值状态机为演示简化。外框「缩放」对该页按 1.0 / 1.5 / 2.0 等比缩放内嵌页；「重置本页」重载研究终端初始状态。</p>`;
  },
  step() { },
  draw(tab, st, t) {
    fill(0, 0, 1280, 720, '#05080d');
    txt('研究终端 · 定稿新研究界面（内嵌加载中…）', 24, 24, '#7890ad', 1.4, 0);
  },
};

/* ─────────────────────────────────────────────────────────────────────
   12. 智能流体管道过滤 SmartPipeFilterScreen（FluidChoiceScreen · 铜框深底）
   ───────────────────────────────────────────────────────────────────── */
FAM.fluidchoice = {
  init(tab) {
    return { selected: 0, drag: false, pointerX: 0, wheelCount: 0 };
  },
  slots() { return []; },
  onEnter(tab, st) { st.drag = false; st.dragSlot = null; },
  onUp(tab, st) {
    if (!st.drag) return;
    st.drag = false;
    const target = st.dragSlot == null ? st.selected : st.dragSlot;
    st.dragSlot = null;
    if (target !== st.selected) {
      st.selected = target;
      log(`拖动松手吸附到档位 ${target}「${DATA.fluidShort[DATA.fluidChoices[target].id] || DATA.fluidChoices[target].name}」→ <span class="b">按钮 id=${target}</span> → <span class="s">clickMenuButton(${target})</span> → select(${target})`, 'ok');
    }
    refreshSide();
  },
  click(tab, st, x, y, button) {
    if (button !== 0) return false;
    const opts = DATA.fluidChoices;
    // 关闭 (110,96,52,16)
    if (inRect(x, y, 110, 96, 52, 16)) { log('点击「关闭」→ onClose()（关闭面板）', 's'); return true; }
    // 档位格：SLOT_XS [17,53,89,125], y 41, 34x18
    const xs = [17, 53, 89, 125];
    for (let i = 0; i < 4; i++) {
      if (inRect(x, y, xs[i], 41, 34, 18)) {
        if (i === st.selected) { log(`点击档位 ${i}「${DATA.fluidShort[opts[i].id] || opts[i].name}」→ 已是当前选中：不发包`, ''); return true; }
        st.selected = i;
        log(`点击档位 ${i}「${DATA.fluidShort[opts[i].id] || opts[i].name}」→ <span class="b">按钮 id=${i}</span> → <span class="s">clickMenuButton(${i})</span> → select(${i}) → 真值源更新，高亮下一帧落到新档`, 'ok');
        return true;
      }
    }
    // 凹槽上（点空位吸附最近格）
    if (inRect(x, y, 14, 38, 148, 24)) {
      let best = 0, bd = 1e9;
      for (let i = 0; i < 4; i++) { const c = xs[i] + 17, d = Math.abs(x - c); if (d < bd) { bd = d; best = i; } }
      if (best !== st.selected) {
        st.selected = best;
        log(`凹槽点击吸附 → <span class="b">按钮 id=${best}</span> → clickMenuButton(${best}) → select(${best})`, 'ok');
      }
      st.drag = true; st.pointerX = x; st.dragSlot = best;
      return true;
    }
    return true;
  },
  drag(tab, st, x, y) {
    if (!st.drag) return;
    st.pointerX = x;
    const xs = [17, 53, 89, 125];
    let best = 0, bd = 1e9;
    for (let i = 0; i < 4; i++) { const c = xs[i] + 17, d = Math.abs(x - c); if (d < bd) { bd = d; best = i; } }
    st.dragSlot = best;
  },
  hover(tab, st, x, y) {
    const xs = [17, 53, 89, 125];
    for (let i = 0; i < 4; i++) if (inRect(x, y, xs[i], 41, 34, 18)) return (DATA.fluidShort[DATA.fluidChoices[i].id] || DATA.fluidChoices[i].name) + '（点选 / 按住拖 · 松手吸附）';
    if (inRect(x, y, 110, 96, 52, 16)) return '关闭';
    return null;
  },
  wheel(tab, st, x, y, dy) {
    if (!inRect(x, y, 0, 0, 176, 126)) return false;
    const n = DATA.fluidChoices.length;
    if (dy > 0) st.selected = (st.selected + 1) % n; else if (dy < 0) st.selected = (st.selected - 1 + n) % n;
    log(`滚轮切档 → <span class="b">按钮 id=${st.selected}</span> → clickMenuButton(${st.selected}) → select(${st.selected})`, 'ok');
    return true;
  },
  demo(tab, st) {
    return [
      { label: '选第 1 档', fn: () => { if (st.selected !== 1) { st.selected = 1; log('演示：点击第 1 档（按钮 id=1）', 's'); } } },
      { label: '选第 3 档', fn: () => { if (st.selected !== 3) { st.selected = 3; log('演示：点击第 3 档（按钮 id=3）', 's'); } } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette() { return []; },
  kv(tab, st) {
    const o = DATA.fluidChoices[st.selected];
    return `
      <div class="k">界面</div><div class="v">智能流体管道「过滤哪种液体」176×126（FluidChoiceScreen 外壳 + PALETTE_PIPE 铜框深底）</div>
      <div class="k">当前选中</div><div class="v">#${st.selected} ${DATA.fluidShort[o.id] || o.name}（${o.name}）</div>
      <div class="k">可选清单</div><div class="v">${DATA.fluidChoices.map((c, i) => i + ':' + (DATA.fluidShort[c.id] || c.name)).join(' · ')}</div>
      <div class="k">交互</div><div class="v">点档位格 / 按住拖动松手吸附 / 滚轮逐档 / 关闭</div>
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    return `<p>智能流体管道过滤面板 176×126（<code>SmartPipeFilterScreen</code> 继承 <code>FluidChoiceScreen</code>，配色 <code>FluidChoiceTrack.PALETTE_PIPE</code>「铜框深底」；无物品槽、无物品栏）：标题「智能流体管道 · 过滤液体」、标签「要过滤的液体」、凹槽 4 档（SLOT_XS = 17/53/89/125，y=41，34×18）、吸附刻度线、「当前选中」读数框 (14,72,148×18)、底部提示 (14,96) 与「关闭」按钮 (110,96,52×16)。</p>
      <p>交互口径：点某档 → 立刻提交；按住左右拖 → 高亮跟手、松手吸附到最近格才提交（拖动中不提交，画虚线框 + 指针钮）；滚轮逐档。提交唯一入口 <code>commit(i) → handleInventoryButtonClick(i) → 菜单 clickMenuButton(i) → select(i)</code>，按钮号 = 档位下标；与当前选中相同不发包。</p>`;
  },
  step() {},
  draw(tab, st, t) {
    const w = 176, h = 126;
    const E = '#5b2924', F = '#4b4948', HI = '#6b6a69', TB = '#5b2924', TT = '#f7cb6c', LAB = '#f2eee3',
      GR = '#5b2924', GS = '#4b4948', SLOT = '#d67b5b', EDGE = '#5b2924', STX = '#5b2924', SEL = '#f7cb6c',
      TICK = '#c26b4c', BTN = '#c26b4c', CUR = '#c26b4c', FRAME = '#c26b4c';
    fill(0, 0, w, h, E);
    fill(3, 3, w - 6, h - 6, F);  // 3px 铜框
    fill(2, 2, w - 4, 1, HI); fill(2, 2, 1, h - 4, HI);
    fill(3, 3, w - 6, 18, TB);
    txt('智能流体管道 · 过滤液体', 12, 8, TT, 1.0, 0, true);
    txt('要过滤的液体', 14, 24, LAB, 0.85, 0);
    // 凹槽
    fill(14, 38, 148, 24, E); fill(15, 39, 146, 22, GR); fill(15, 39, 146, 1, GS);
    // 吸附刻度
    const xs = [17, 53, 89, 125];
    for (const x of xs) fill(x + 16, 38, 2, 4, TICK);
    // 拖动状态
    const dragSlot = st.drag ? st.dragSlot : -1;
    for (let i = 0; i < 4; i++) {
      const on = i === st.selected, x = xs[i], y = 41;
      if (on) {
        fill(x - 1, y - 1, 36, 20, EDGE);
        fill(x, y, 34, 18, SEL);
        if (st.drag) border(x - 2, y - 2, 38, 22, '#f7cb6c');
      } else {
        fill(x, y, 34, 18, EDGE);
        fill(x + 1, y + 1, 32, 16, SLOT);
      }
      const nm = DATA.fluidShort[DATA.fluidChoices[i].id] || DATA.fluidChoices[i].name;
      txt(clipStr(nm, 30, 0.85, true), x + 17, y + 5, STX, 0.85, 1, true);
      if (st.drag && dragSlot === i && !on) border(x - 2, y - 2, 38, 22, '#f7cb6c');
    }
    if (st.drag) {
      // 指针钮
      const px = clamp(st.pointerX, 17, 142);
      fill(px - 3, 36, 6, 6, E); fill(px - 1, 38, 2, 2, '#f7cb6c');
    }
    // 当前选中读数框
    const o = DATA.fluidChoices[st.selected];
    fill(14, 72, 148, 18, EDGE);
    fill(15, 73, 146, 16, CUR);
    fill(15, 73, 18, 16, E);
    fill(17, 76, 14, 10, o.tint);
    txt('当前选中', 36, 73, STX, 0.6, 0);
    txt(clipStr(o.name, 104, 0.8, true), 36, 81, STX, 0.8, 0, true);
    // 提示 / 关闭
    txt('点击选择 · 滚轮切换', 14, 98, LAB, 0.7, 0);
    fill(110, 96, 52, 16, EDGE);
    fill(111, 97, 50, 14, BTN);
    txt('关闭', 136, 100, STX, 0.85, 1, true);
  },
};

/* ─────────────────────────────────────────────────────────────────────
   13. 智能气体管道选气网格 GasSmartPipeFilterGridScreen（简化 4×5 网格）
   ───────────────────────────────────────────────────────────────────── */
FAM.gasgrid = {
  init(tab) {
    return { selected: 0, page: 0 };
  },
  slots() { return []; },
  options() {
    const out = [{ short: '全部', name: '全部', tint: '#f2eee3' }];
    for (const g of DATA.gasAll) out.push({ short: g.short, name: g.name, tint: g.tint });
    out.push({ short: '空', name: '空（不选）', tint: '#7c7768' });
    return out;
  },
  tileRect(pos) {
    const col = pos % 4, row = Math.floor(pos / 4);
    return [17 + col * 36, 40 + row * 20, 34, 18];
  },
  click(tab, st, x, y, button) {
    if (button !== 0) return false;
    const total = this.options().length;
    if (inRect(x, y, 110, 162, 52, 16)) { log('点击「关闭」→ onClose()', 's'); return true; }
    for (let pos = 0; pos < 20; pos++) {
      const r = this.tileRect(pos), idx = st.page * 20 + pos;
      if (idx >= total) break;
      if (inRect(x, y, r[0], r[1], r[2], r[3])) {
        if (idx === st.selected) { log(`点击格 ${idx}「${this.options()[idx].short}」→ 已是当前选中：不发包`, ''); return true; }
        st.selected = idx;
        log(`点击格 ${idx}「${this.options()[idx].short}」→ <span class="b">按钮 id=${idx}</span> → <span class="s">clickMenuButton(${idx})</span> → 选中=${idx}`, 'ok');
        return true;
      }
    }
    return true;
  },
  hover(tab, st, x, y) {
    const total = this.options().length;
    if (inRect(x, y, 110, 162, 52, 16)) return '关闭';
    for (let pos = 0; pos < 20; pos++) {
      const r = this.tileRect(pos), idx = st.page * 20 + pos;
      if (idx >= total) break;
      if (inRect(x, y, r[0], r[1], r[2], r[3])) return this.options()[idx].name + '（按钮 id=' + idx + '）';
    }
    if (inRect(x, y, 14, 22, 148, 14)) return '搜索框（简化：不支持键入）';
    return null;
  },
  wheel(tab, st, x, y, dy) { return false; },
  demo(tab, st) {
    const opts = this.options();
    return [
      { label: '选 氧 O2', fn: () => { const i = opts.findIndex(o => o.short === 'O2'); if (i >= 0) { st.selected = i; log(`演示：选中格 ${i}（O2，按钮 id=${i}）`, 's'); } } },
      { label: '选 氢 H2', fn: () => { const i = opts.findIndex(o => o.short === 'H2'); if (i >= 0) { st.selected = i; log(`演示：选中格 ${i}（H2，按钮 id=${i}）`, 's'); } } },
      { label: '回「全部」', fn: () => { st.selected = 0; log('演示：选中格 0（全部）', 's'); } },
      { label: '清空日志', fn: clearLogBtn },
    ];
  },
  palette() { return []; },
  kv(tab, st) {
    const o = this.options()[st.selected];
    return `
      <div class="k">界面</div><div class="v">智能气体管道「过滤哪种气体」176×194（GasSmartPipeFilterGridScreen · GasChoiceGrid 4×5 格）</div>
      <div class="k">当前选中</div><div class="v">#${st.selected} ${o.short}（${o.name}）</div>
      <div class="k">格位总数</div><div class="v">${this.options().length} 格（0 = 全部；1..18 气体；19 = 空）</div>
      <div class="k">交互</div><div class="v">点格子选中（按钮号 = 全局下标）；与当前相同不发包；搜索框 / 翻页为简化</div>
      <div class="k">鼠标携带</div><div class="v">${carried ? itemName(carried.id) + '×' + carried.count : '（空）'}</div>`;
  },
  proto(tab, st) {
    return `<p>智能气体管道选气网格 176×194（<code>GasSmartPipeFilterGridScreen</code> + <code>GasChoiceGrid</code>）：标题条、搜索框 (14,22,148×14)、4×5 网格凹槽 (14,37,148×104；格 34×18、间距 2；GRID_X=17 / GRID_Y=40)、翻页行、「当前选中」读数框 (14,142,148×18)、提示 (14,162) 与「关闭」按钮 (110,162,52×16)。</p>
      <p>格序：0 = 全部（none）；1..18 = 18 种气体（短名 O2 / H2 / N2 …）；19 = 空。提交唯一入口 <code>commit(index) → handleInventoryButtonClick(index)</code>，按钮号 = 全局下标，与当前选中相同不发包。本页为简化版：不实现搜索键入与多页翻页。</p>`;
  },
  step() {},
  draw(tab, st, t) {
    const w = 176, h = 194;
    const E = '#26231f', F = '#e6e1d3', HI = '#f2eee3', TB = '#3a3631', TT = '#f2eee3', LAB = '#26231f', HINT = '#4a453e',
      GR = '#bdb6a3', GS = '#a29a86', SLOT = '#d5cfbe', SEDGE = '#7c7768', SEL = '#c4602a', SELEDGE = '#96481e', SELTXT = '#f2eee3',
      BTN = '#d5cfbe', BTXT = '#26231f';
    fill(0, 0, w, h, E);
    fill(2, 2, w - 4, h - 4, F);
    fill(2, 2, w - 4, 1, HI);
    fill(2, 2, w - 4, 18, TB);
    txt('智能气体管道 · 选气', 12, 8, TT, 1.0, 0, true);
    // 搜索框
    fill(14, 22, 148, 14, SEDGE); fill(15, 23, 146, 12, HI);
    txt('搜索气体…（简化：不支持键入）', 17, 25, '#847e71', 0.7, 0);
    txt(String(this.options().length), 160, 25, HINT, 0.7, 2);
    // 网格
    fill(14, 37, 148, 104, GR); fill(14, 37, 148, 2, GS); fill(14, 37, 2, 104, GS);
    const opts = this.options();
    for (let pos = 0; pos < 20; pos++) {
      const r = this.tileRect(pos), idx = st.page * 20 + pos;
      if (idx >= opts.length) break;
      const o = opts[idx], on = idx === st.selected;
      fill(r[0], r[1], r[2], r[3], on ? SELEDGE : SEDGE);
      fill(r[0] + 1, r[1] + 1, r[2] - 2, r[3] - 2, on ? SEL : SLOT);
      fill(r[0] + 3, r[1] + 4, 4, 10, o.tint);
      txt(clipStr(o.short, 24, 0.75, true), r[0] + 10, r[1] + 5, on ? SELTXT : LAB, 0.75, 0, true);
    }
    // 当前选中读数框
    const o = opts[st.selected];
    fill(14, 142, 148, 18, '#4a453e');
    fill(15, 143, 146, 16, HI);
    fill(15, 143, 18, 16, E);
    fill(17, 146, 14, 10, o.tint);
    txt('当前选中', 36, 143, HINT, 0.6, 0);
    txt(clipStr(o.name, 104, 0.8, true), 36, 151, LAB, 0.8, 0, true);
    // 提示 / 关闭
    txt('点击选择', 14, 166, HINT, 0.7, 0);
    fill(110, 162, 52, 16, E); fill(111, 163, 50, 14, BTN);
    txt('关闭', 136, 166, BTXT, 0.85, 1, true);
  },
};

/* ═══════════════════════════════════════════════════════════════════════
   主循环 / 初始化
   ═══════════════════════════════════════════════════════════════════════ */
let lastT = 0, lastSide = 0, rafOn = false, frameNo = 0;
function frame(now) {
  if (!lastT) lastT = now;
  let dt = (now - lastT) / 1000; lastT = now;
  if (dt > 0.2) dt = 0.2;
  if (curTab) {
    const st = STATES[curTab.id], fam = FAM[curTab.family];
    try { if (fam.step) fam.step(curTab, st, dt); } catch (e) { /* 模拟状态机异常不应拖垮绘制 */ }
    const w = tabWidth(curTab), h = tabHeight(curTab);
    ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
    ctx.imageSmoothingEnabled = false;
    fill(0, 0, w, h, '#0d1013');
    _fontKey = '';
    try {
      fam.draw(curTab, st, now);
      // 画布按钮按下态：1px 下压 + 暗化（通用，不依赖各屏绘制细节）
      if (mouseDown && pressRect) {
        const r = pressRect;
        fill(r.x, r.y + 1, r.w, 1, 'rgba(0,0,0,0.45)');
        fill(r.x, r.y, r.w, r.h, 'rgba(0,0,0,0.16)');
        fill(r.x, r.y + r.h - 1, r.w, 1, 'rgba(0,0,0,0.28)');
      }
      if (typeof window !== 'undefined' && window.__sim) window.__sim.lastDrawError = null;
    } catch (e) {
      if (typeof window !== 'undefined' && window.__sim) {
        window.__sim.lastDrawError = curTab.id + ': ' + (e && e.message ? e.message : e) + '\n' + (e && e.stack ? e.stack : '');
      }
      fill(0, 0, w, 30, '#7a1f1f');
      txt('draw error: ' + (e && e.message ? e.message : e), 6, 6, '#fff', 1.0, 0, true);
    }
    frameNo++;
    if (frameNo < 3 || frameNo % 12 === 0) { lastSide = now; try { refreshSide(); } catch (e) {} }
  }
  if (rafOn) requestAnimationFrame(frame);
}

function wireToolbar() {
  const rb = document.getElementById('resetPageBtn');
  if (rb) rb.onclick = () => resetCurrent();
  const zs = document.getElementById('zoomSel');
  if (zs) {
    zoomMode = zs.value || 'auto';
    zs.onchange = () => { zoomMode = zs.value || 'auto'; applyCanvasSize(); };
  }
  const sc = document.getElementById('sfxChk');
  if (sc) {
    sfxOn = !!sc.checked;
    sc.onchange = () => { sfxOn = !!sc.checked; if (sfxOn) sfx('click'); };
  }
  window.addEventListener('resize', () => { if (zoomMode === 'auto' && curTab) applyCanvasSize(); });
}

function boot() {
  if (!DATA || !DATA.tabs || !DATA.tabs.length) return;
  wireToolbar();
  buildTabs();
  let startIdx = 0;
  try {
    const h = (typeof location !== 'undefined' && location.hash ? location.hash.slice(1) : '');
    if (h) {
      const hp = h.split('!');
      const k = DATA.tabs.findIndex(t => t.id === hp[0]);
      if (k >= 0) {
        startIdx = k;
        if (hp[1] === 'sep' && DATA.tabs[k].spec && DATA.tabs[k].spec.sep) {
          STATES[DATA.tabs[k].id] = FAM[DATA.tabs[k].family].init(DATA.tabs[k]);
          STATES[DATA.tabs[k].id].sepOpen = true;
        }
      }
    }
  } catch (e) {}
  switchTab(startIdx);
  loadImages(() => {
    if (!rafOn) { rafOn = true; lastT = 0; requestAnimationFrame(frame); }
  });
  // 若图片加载慢，也先跑一帧（底图可能暂时未就绪，加载完自动重绘）
  if (!rafOn) { rafOn = true; lastT = 0; requestAnimationFrame(frame); }
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
else boot();

if (typeof window !== 'undefined') {
  window.__sim = {
    DATA: DATA, STATES: STATES, FAM: FAM, switchTab: switchTab, frame: frame,
    resetCurrent: resetCurrent, applyCanvasSize: applyCanvasSize, refreshSide: refreshSide,
    setZoom: m => { zoomMode = m; applyCanvasSize(); },
    get cur() { return curTab; },
    get carried() { return carried; },
    set carried(v) { carried = v; },
    get hoverSlot() { return hoverSlot; },
    get scale() { return SCALE; },
    defs: defsOfCur,
    hitSlotAt: (x, y) => { const d = hitSlotDef(defsOfCur(), x, y); if (d) hoverSlot = d; return d; },
    clickSlot: (d, right, shift) => { slotClick(d, STATES[curTab.id], right, !!shift); refreshSide(); },
    quickMove: quickMove, hotbarSwap: hotbarSwap, dropSlot: dropSlot,
    returnCarried: returnCarried, finishDrag: finishDrag,
    researchFrame: () => resFrame(),
    researchApi: () => resApi(),
    researchSnap: () => resSnap(),
    researchScale: () => researchScale(),
    syncResearch: () => syncResearchView(),
    keyAt: (key, shift) => {
      if (!hoverSlot) return;
      if (/^[1-9]$/.test(key)) hotbarSwap(hoverSlot, parseInt(key, 10) - 1);
      else if (key === 'q' || key === 'Q') dropSlot(hoverSlot, !!shift);
      refreshSide();
    },
  };
}

