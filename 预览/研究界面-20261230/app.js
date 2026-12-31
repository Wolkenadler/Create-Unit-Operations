/* 研究界面现代风格预览 · 交互脚本（竖向树：前置在上、后续在下；横向为分支泳道） */
(() => {
  'use strict';

  const D = window.RESEARCH_DATA;
  const NODES = D.nodes;
  const BY = Object.fromEntries(NODES.map(n => [n.id, n]));
  const LANES = D.meta.lanes;
  const LANE_I = Object.fromEntries(LANES.map((l, i) => [l.id, i]));
  NODES.forEach((n, i) => { n._i = i; });

  const LANE_ICON = { root: 'i-star', chem: 'i-flask', gas: 'i-wind', metal: 'i-layers', fab: 'i-wafer', mask: 'i-shield', back: 'i-chip' };
  const STAGES = ['P0', 'P1', 'P2', 'P3', 'P4'];
  const FAULT_TEXT = {
    no_card: '缺卡', no_power: '缺电', overheat: '过热', conflict: '线缆冲突', unloaded: '网络未加载',
    missing: '缺少最低柜机', cpufailed: '计算柜全部失效', unformed: '未成型',
  };
  const ic = (id, cls = '') => `<svg class="ic ${cls}"><use href="#${id}"/></svg>`;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const rgba = (hex, a) => {
    const h = hex.replace('#', '');
    const r = parseInt(h.slice(0, 2), 16), g = parseInt(h.slice(2, 4), 16), b = parseInt(h.slice(4, 6), 16);
    return `rgba(${r},${g},${b},${a})`;
  };
  const fmt = n => Math.round(n).toLocaleString('en-US');
  const laneColor = b => (LANES[LANE_I[b]] || LANES[0]).color;

  // ── 机器配置 ───────────────────────────────────────────────────────────────
  const MACHINES = {
    desk: { name: '木质研究桌', en: 'RESEARCH DESK', sub: '手写推演 · 世界共享', icon: 'i-desk', theme: 'theme-desk', slots: 1, k: 1, queue: ['chemical_engineering'], q0: 0.36 },
    t1: { name: '1980 年代小型机终端', en: 'MINICOMPUTER TERMINAL', sub: 'T1 · 世界共享', icon: 'i-cpu', theme: 'theme-t1', slots: 8, k: 5, queue: ['mask_writer', 'inspect_station', 'gas_mixer'], q0: 0.58 },
    t2: { name: '晶体管计算机终端', en: 'RESEARCH TERMINAL', sub: 'T2 · 世界共享', icon: 'i-chip', theme: 'theme-t2', slots: 8, k: 8, queue: ['etch_station', 'sputter_station', 'package_station', 'lco_storage'], q0: 0.64 },
  };
  const M_ORDER = ['desk', 't1', 't2'];
  const SCENARIOS = [
    { id: 'normal', label: '正常', m: ['desk', 't1', 't2'] },
    { id: 'nopower', label: '缺电', m: ['t1', 't2'] },
    { id: 'lowpower', label: '供电不足', m: ['t1', 't2'], v6: true },
    { id: 'nocard', label: '缺卡', m: ['desk', 't1', 't2'] },
    { id: 'overheat', label: '过热', m: ['t1', 't2'] },
    { id: 'conflict', label: '线缆冲突', m: ['t1', 't2'], v6: true },
    { id: 'unloaded', label: '网络未加载', m: ['t1', 't2'], v6: true },
    { id: 'missing', label: '缺少最低柜机', m: ['t1', 't2'], v6: true },
    { id: 'cpufailed', label: '计算柜全部失效', m: ['t1', 't2'], v6: true },
    { id: 'unformed', label: '未成型', m: ['t1', 't2'] },
    { id: 'oldfixed', label: '旧固定模式', m: ['t1', 't2'] },
  ];

  // ── 三机分级可见范围：低级机看不到更高级节点（连同其连线/阶段带/计数）──────────
  // 分级依据现有 stage / rank / 成本口径（research_tree.json 无显式 tier 字段）：
  //   T0 木质研究桌（起步）  = P0 全部 + P1 基础（rank ≤ 2）；含 电解 / 电弧冶金 / 化学工程 / 有机化工 / 车床 等
  //                           —— 小型机 7 条配方所需材料链（精炼铜 / 冶金硅 / 酚醛树脂等）全部可研；
  //   T1 小型机终端（中后期）= P0–P3（含芯片 / 光刻 / 掩模 / 后道全部前置，不含 P4 终局）；
  //                           —— 进入 P4 所需前置全部在 T1 可见范围内，不卡死；
  //   T2 晶体管终端（完整）  = 全部 63 节点（含 P4 终局）。
  const TIERS = {
    desk: { rank: 0, label: 'T0', maxStage: 'P1', vis: n => n.stage === 'P0' || (n.stage === 'P1' && n.rank <= 2) },
    t1: { rank: 1, label: 'T1', maxStage: 'P3', vis: n => n.stage !== 'P4' },
    t2: { rank: 2, label: 'T2', maxStage: 'P4', vis: () => true },
  };
  const VIS = {};
  for (const k of Object.keys(TIERS)) VIS[k] = NODES.filter(TIERS[k].vis);

  const STAGE_META = {
    P0: { zh: '起步', en: 'START', color: '#cfd8e3' },
    P1: { zh: '基础工业', en: 'INDUSTRY', color: '#5fd6e8' },
    P2: { zh: '精密制造', en: 'PRECISION', color: '#6aa8ff' },
    P3: { zh: '芯片制程', en: 'LITHOGRAPHY', color: '#c792ea' },
    P4: { zh: '终局奇观', en: 'ENDPOINT', color: '#ffb454' },
  };

  // ── 树形布局参数（分层树：阶段分段 × 重心法/DP 列对齐；根在上，子节点在父节点下方）──
  // 列间通道宽度局部自适应 72–96px（卡片 256 + 通道；默认 8 轨，密处按 6px/轨加宽到 12 轨，轨距 6、距卡片 ≥15px）；
  // 左 176 = 深度标尺(10..50) + 左外侧走廊 12 轨(58..124) + 留白；右 104 = 右外侧走廊 12 轨 + 留白；
  // 行间带自适应 96–(8×轨数+24)，阶段间固定留白。
  const G = { cardW: 256, cardH: 68, left: 176, right: 104, top: 10, headH: 64, stageHead: 50, stageHeadGap: 40, stageGap: 180, bottom: 36 };
  const costShort = n => (n.root ? '起点' : `${n.cost.cards} 卡 · ${n.cost.seconds}s`);
  const TRACK_ORDER_SHORT = [2, 1, 3, 0, 4];
  const TRACK_ORDER_LONG = [0, 4, 2, 1, 3];

  // 重心法 + 动态规划（保序、列不重复、总偏移最小）
  function assignColumns(arr, desired, C) {
    const n = arr.length;
    const order = arr.map((_, i) => i).sort((i, j) => (desired[i] - desired[j]) || (arr[i]._i - arr[j]._i));
    if (n === 1) return [clamp(Math.round(desired[order[0]]), 0, C - 1)];
    const INF = 1e18;
    const dp = Array.from({ length: n }, () => new Array(C).fill(INF));
    const par = Array.from({ length: n }, () => new Array(C).fill(-1));
    for (let c = 0; c <= C - n; c++) dp[0][c] = Math.abs(c - desired[order[0]]);
    for (let i = 1; i < n; i++) {
      let best = INF, bestc = -1;
      for (let c = i; c <= C - n + i; c++) {
        if (dp[i - 1][c - 1] < best) { best = dp[i - 1][c - 1]; bestc = c - 1; }
        if (best < INF) { dp[i][c] = best + Math.abs(c - desired[order[i]]); par[i][c] = bestc; }
      }
    }
    let endc = n - 1, best = INF;
    for (let c = n - 1; c < C; c++) if (dp[n - 1][c] < best) { best = dp[n - 1][c]; endc = c; }
    const colOf = new Array(n);
    let c = endc;
    for (let i = n - 1; i >= 0; i--) { colOf[i] = c; c = par[i][c]; }
    const out = new Array(n);
    for (let i = 0; i < n; i++) out[order[i]] = colOf[i];
    return out;
  }

  function buildLayout(kind) {
    const vis = VIS[kind];
    const ids = new Set(vis.map(n => n.id));
    const rows = [];
    for (const st of STAGES) {
      const cols = [...new Set(vis.filter(n => n.stage === st).map(n => n.pos.col))].sort((a, b) => a - b);
      for (const c of cols) rows.push({ stage: st, col: c, nodes: vis.filter(n => n.stage === st && n.pos.col === c), first: false });
    }
    rows.forEach((r, ri) => { r.idx = ri; r.y = 0; r.nodes.forEach(n => { n._r = ri; }); });
    const C = Math.max(1, ...rows.map(r => r.nodes.length));
    const par = {}, ch = {};
    for (const n of vis) { par[n.id] = n.prereq.filter(p => ids.has(p)); ch[n.id] = []; }
    for (const n of vis) for (const p of par[n.id]) ch[p].push(n.id);
    const col = {};
    for (const n of vis) col[n.id] = Math.round(LANE_I[n.branch] * (C - 1) / 6);
    const passDown = () => {
      for (let ri = 0; ri < rows.length; ri++) {
        const arr = rows[ri].nodes;
        const des = arr.map(n => par[n.id].length ? par[n.id].reduce((s, p) => s + col[p], 0) / par[n.id].length : col[n.id]);
        const cs = assignColumns(arr, des, C);
        arr.forEach((n, i) => { col[n.id] = cs[i]; });
      }
    };
    const passUp = () => {
      for (let ri = rows.length - 1; ri >= 0; ri--) {
        const arr = rows[ri].nodes;
        const des = arr.map(n => ch[n.id].length ? ch[n.id].reduce((s, c) => s + col[c], 0) / ch[n.id].length : col[n.id]);
        const cs = assignColumns(arr, des, C);
        arr.forEach((n, i) => { col[n.id] = cs[i]; });
      }
    };
    for (let it = 0; it < 6; it++) { passDown(); passUp(); }
    passDown();

    // ── 显示层走线：传递归约（只简化科技树画的线；真实前置 n.prereq 原样保留给解锁门禁与详情）──
    // 若 p 另有子节点 m 可沿有向路径到达 b，则 p→b 在图上冗余：前置是「全部完成」且完成沿路径传递，
    // 归约后的边集与原始前置集合给出完全一致的解锁条件（只删显示线，不改数据）。
    const reachMemo = {};
    const reachOf = id => {
      if (reachMemo[id]) return reachMemo[id];
      const s = new Set();
      for (const c of ch[id]) { s.add(c); for (const d of reachOf(c)) s.add(d); }
      reachMemo[id] = s;
      return s;
    };
    let fullEdgeCount = 0;
    const edges = [];
    for (const b of vis) for (const p of b.prereq) {
      if (!ids.has(p)) continue;
      fullEdgeCount++;
      const redundant = ch[p].some(m => m !== b.id && reachOf(m).has(b.id));
      if (!redundant) edges.push({ a: BY[p], b });
    }

    // ── 走线参数与列间通道局部自适应 ─────────────────────────────────────────
    // 列的 x 由每段列间通道宽度累加：默认 72px（8 条专属轨、轨距 6、距卡片 ≥15px），
    // 需求大的通道按 6px/轨加宽到 78/84/90/96（9..12 轨），需求小的保持 72（疏紧密宽）。
    // 就近拐弯优先：同列无遮挡 → 直连线；源列/目标列在两点之间无遮挡 → 在该列中心直接拐弯（单折 L 形）；
    // 其余短跨走列间通道专属轨（每边独占一轨）；贴边/长跨与通道满时走左右外侧走廊（各 12 轨）。
    const TRACK_STEP = 6;        // 轨道间距
    const GAP_MIN_W = 72, GAP_MAX_W = 96;
    const gapCap = w => Math.max(2, Math.floor((w - 30) / TRACK_STEP) + 1);
    const EXT_K = 12;            // 左右外侧走廊各 12 轨（轨距 6）
    const LANE_STEP = 8;         // 行间水平轨距
    const BRIDGE_GAP = 4.5;      // 过桥缺口半宽
    const BAND_MIN = 96;         // 行间带最小高度（轨少时收紧；轨多时按 8×轨数+24 自适应加宽）
    const extLeftX = k => 58 + k * TRACK_STEP;
    const centerOrder = K => { const o = []; const mid = (K - 1) / 2; for (let k = 0; k < K; k++) o.push(k); return o.sort((a, b) => Math.abs(a - mid) - Math.abs(b - mid) || a - b); };
    const EXT_ORDER = centerOrder(EXT_K);
    // 每列每行最多一张卡：记录每列有卡的 row 集合，用于判断列中心竖向走廊是否畅通
    const colRows = new Map();
    for (const n of vis) {
      if (!colRows.has(col[n.id])) colRows.set(col[n.id], []);
      colRows.get(col[n.id]).push(n._r);
    }
    const freeCol = (c, r1, r2) => !(colRows.get(c) || []).some(r => r > r1 && r < r2);
    // 列中心竖线还会经过出线桩/入线桩所在的行间带：按闭区间 [a,b] 检查该列是否有卡（含端点行的桩）
    const freeCards = (c, a, b) => !(colRows.get(c) || []).some(r => r >= a && r <= b);
    const keyOf = e => e.a.id + '>' + e.b.id;
    for (const e of edges) e._r = { r1: e.a._r, r2: e.b._r, cs: col[e.a.id], ct: col[e.b.id] };
    const takeSlot = (arr, order) => {
      for (const k of order) if (!arr.includes(k)) { arr.push(k); return k; }
      return -1;
    };
    const assignRoutes = (geo, gapW, colLeft, extRightX) => {
      const centerOcc = new Map();
      const centerConflict = (c, r1, r2, from, to) => {
        const arr = centerOcc.get(c) || [];
        return arr.some(o => o.from !== from && o.to !== to && o.r1 < r2 && r1 < o.r2);
      };
      const reserveCenter = (c, r1, r2, from, to) => {
        if (!centerOcc.has(c)) centerOcc.set(c, []);
        centerOcc.get(c).push({ r1, r2, from, to });
      };
      const gapUsed = Array.from({ length: Math.max(0, C - 1) }, () => []);
      const extUsed = { L: [], R: [] };
      const gapCaps = gapW.map(gapCap);
      const gapX = (g, slot) => colLeft[g + 1] - gapW[g] / 2 + (slot - (gapCaps[g] - 1) / 2) * TRACK_STEP;
      const routeOf = {};
      const routes = { direct: 0, target: 0, source: 0, gap: 0, ext: 0 };
      for (const e of edges) e._done = false;
      // 第 1 遍：直连（同列且列中心无卡遮挡）
      for (const e of edges) {
        const { r1, r2, cs, ct } = e._r;
        if (cs === ct && freeCol(cs, r1, r2) && !centerConflict(cs, r1, r2, e.a.id, e.b.id)) {
          reserveCenter(cs, r1, r2, e.a.id, e.b.id);
          routeOf[keyOf(e)] = { type: 'direct', x: geo[e.a.id].cx };
          routes.direct++;
          e._done = true;
        }
      }
      // 第 2 遍：就近拐弯（目标列中心 / 源列中心），按跨列数从小到大
      const rest2 = edges.filter(e => !e._done).sort((x, y) => (Math.abs(x._r.cs - x._r.ct) - Math.abs(y._r.cs - y._r.ct)) || (x._r.r2 - y._r.r2) || (x.a._i - y.a._i));
      for (const e of rest2) {
        const { r1, r2, cs, ct } = e._r;
        if (cs === ct) continue;
        const from = e.a.id, to = e.b.id;
        // 目标列中心优先（线可直接落进卡顶；多前置同目标自动合并），其次源列中心（离开源卡后直接落线）
        if (freeCards(ct, r1, r2 - 1) && !centerConflict(ct, r1, r2, from, to)) {
          reserveCenter(ct, r1, r2, from, to);
          routeOf[keyOf(e)] = { type: 'target', x: geo[e.b.id].cx };
          routes.target++; e._done = true;
        } else if (freeCards(cs, r1 + 1, r2) && !centerConflict(cs, r1, r2, from, to)) {
          reserveCenter(cs, r1, r2, from, to);
          routeOf[keyOf(e)] = { type: 'source', x: geo[e.a.id].cx };
          routes.source++; e._done = true;
        }
      }
      // 第 3 遍：列间通道（短跨/同列绕障）与外侧走廊（贴边长跨/通道满）
      const rest3 = edges.filter(e => !e._done).sort((x, y) => (Math.abs(x._r.cs - x._r.ct) - Math.abs(y._r.cs - y._r.ct)) || (x.a._i - y.a._i));
      for (const e of rest3) {
        const { cs, ct } = e._r;
        const span = Math.abs(cs - ct);
        let placed = null;
        const tryGap = g => {
          if (g < 0 || g >= C - 1) return false;
          const slot = takeSlot(gapUsed[g], centerOrder(gapCaps[g]));
          if (slot < 0) return false;
          placed = { type: 'gap', x: gapX(g, slot), g, slot };
          return true;
        };
        const tryExt = () => {
          // 外侧走廊：选绕路增量更小的一侧（贴边的一侧优先）
          const loX = Math.min(geo[e.a.id].cx, geo[e.b.id].cx), hiX = Math.max(geo[e.a.id].cx, geo[e.b.id].cx);
          const exL = loX - extLeftX(0), exR = extRightX(0) - hiX;
          const sides = exL <= exR ? ['L', 'R'] : ['R', 'L'];
          for (const s of sides) {
            const slot = takeSlot(extUsed[s], EXT_ORDER);
            if (slot >= 0) { placed = { type: 'ext', x: s === 'L' ? extLeftX(slot) : extRightX(slot), side: s, slot }; return true; }
          }
          return false;
        };
        if (cs === ct) {
          // 同列被卡遮挡：选最近的空通道（左右交替由近到远），满则外侧走廊
          for (let d = 1; d <= C && !placed; d++) { tryGap(cs - d) || tryGap(cs + d - 1); }
          if (!placed) tryExt();
        } else {
          const a = Math.min(cs, ct), b = Math.max(cs, ct);
          const loX = Math.min(geo[e.a.id].cx, geo[e.b.id].cx), hiX = Math.max(geo[e.a.id].cx, geo[e.b.id].cx);
          const edgeDist = Math.min(loX - extLeftX(0), extRightX(0) - hiX);
          // 长跨且贴近树外侧 → 外侧走廊；否则先就近走内部列间通道，通道满时再由 tryExt 兜底
          const preferExt = span >= 2 && edgeDist <= 420 && extUsed.L.length + extUsed.R.length < 6;
          const tryInternalGaps = () => {
            const mid = (a + b - 1) / 2;
            const gs = Array.from({ length: b - a }, (_, i) => a + i).sort((x, y) => Math.abs(x - mid) - Math.abs(y - mid) || x - y);
            for (const g of gs) if (tryGap(g)) return true;
            return false;
          };
          if (preferExt && tryExt()) { /* placed */ }
          else if (!tryInternalGaps()) tryExt();
        }
        if (!placed) placed = { type: 'gap', x: geo[e.a.id].cx + 36, g: 0, slot: 0 };
        routeOf[keyOf(e)] = placed;
        routes[placed.type]++;
        e._done = true;
      }
      return { routeOf, routes, gapUsed, extUsed };
    };

    // 迭代收敛列间通道宽度（默认 72 → 按实际需求加宽，最多 96）
    let gapW = new Array(Math.max(0, C - 1)).fill(GAP_MIN_W);
    let state = null;
    for (let it = 0; it < 5; it++) {
      const colLeft = [G.left];
      for (let g = 0; g < C - 1; g++) colLeft.push(colLeft[g] + G.cardW + gapW[g]);
      const cxOfCol = c => colLeft[c] + G.cardW / 2;
      const geo = {};
      for (const n of vis) { const cx = cxOfCol(col[n.id]); geo[n.id] = { c: col[n.id], cx, x: cx - G.cardW / 2, y: 0, row: n._r }; }
      const rightCardRight = colLeft[C - 1] + G.cardW;
      const extRightX = k => rightCardRight + 22 + k * TRACK_STEP;
      const res = assignRoutes(geo, gapW, colLeft, extRightX);
      state = { geo, colLeft, gapW: [...gapW], rightCardRight, extRightX, ...res };
      if (it === 4) break;
      let changed = false;
      const nextW = gapW.map((w, g) => {
        const cap = gapCap(w), d = res.gapUsed[g].length;
        const need = d + (d >= cap ? 2 : 0);
        const want = Math.max(GAP_MIN_W, Math.min(GAP_MAX_W, need * TRACK_STEP + 30));
        if (want !== w) changed = true;
        return want;
      });
      if (!changed) break;
      gapW = nextW;
    }
    const { geo, colLeft, gapW: finalGapW, routeOf, gapUsed, extUsed } = state;
    const worldW = state.rightCardRight + G.right;

    // ── 行间水平轨：出线总线按源（同源共用一轨）、入线轨按目标（同目标共用一轨）──
    // 仅在水平段非零时占用：target 型需要出线轨，source 型需要入线轨，gap/ext 两者都要。
    const needsExitType = t => t === 'target' || t === 'gap' || t === 'ext';
    const needsEntryType = t => t === 'source' || t === 'gap' || t === 'ext';
    // 端口竖干（先走一段再分叉/汇合）：出线从卡底中点先垂直共干 20–40px（按出线扇出数自适应），
    // 同源多子共用这段竖干后再水平分叉；入线同理，同目标多前置在卡顶上方 ≥20px 处先汇成一根竖干再入卡顶，
    // 单条线也至少先直走 20px 再拐弯。带内轨序按竖干长度短→长、再按 x 排序；每轨偏移 = max(竖干长度, 上一轨+8)。
    const STEM_MIN = 20, STEM_MAX = 40, STEM_STEP = 5;
    const stemOf = deg => Math.max(STEM_MIN, Math.min(STEM_MAX, STEM_MIN + STEM_STEP * (Math.max(1, deg) - 1)));
    const nb = Math.max(0, rows.length - 1);
    const laneOffsets = (arr, degMap) => {
      const offs = []; let prev = -1e9;
      for (const n of arr) { const off = Math.max(stemOf(degMap[n.id]), prev + LANE_STEP); offs.push(off); prev = off; }
      return offs;
    };
    const intraBand = r => rows[r].stage === rows[r + 1].stage;

    // 依据当前 routeObj 完整重算：轨道/竖干偏移 → 行带高度/行 Y → 全部边线段 → 过桥缺口/弯折 → 几何合法性校验
    // 校验规则（不同源且不同目标才检查）：竖直/水平共线重叠或端点接触非法；横竖相交只有在「严格位于双方内部」时才合法（由过桥缺口断开），
    // 交点在任一段端点/任意一段端点在另一段上都算搭接（非法）。
    function finalizeLayout(routeObj, makeD) {
      const exitDeg = {}, entryDeg = {};
      for (const e of edges) {
        const tp = routeObj[keyOf(e)].type;
        if (needsExitType(tp)) exitDeg[e.a.id] = (exitDeg[e.a.id] || 0) + 1;
        if (needsEntryType(tp)) entryDeg[e.b.id] = (entryDeg[e.b.id] || 0) + 1;
      }
      const exitNodes = [], entryNodes = [];
      for (let r = 0; r < nb; r++) {
        const exitS = rows[r].nodes.filter(n => exitDeg[n.id]);
        exitS.sort((a, b) => (stemOf(exitDeg[b.id]) - stemOf(exitDeg[a.id])) || (geo[a.id].cx - geo[b.id].cx) || (a._i - b._i));
        exitNodes.push(exitS);
        const entryT = rows[r + 1].nodes.filter(n => entryDeg[n.id]);
        entryT.sort((a, b) => (stemOf(entryDeg[a.id]) - stemOf(entryDeg[b.id])) || (geo[a.id].cx - geo[b.id].cx) || (a._i - b._i));
        entryNodes.push(entryT);
      }
      const exitOffs = exitNodes.map(arr => laneOffsets(arr, exitDeg));
      const entryOffs = entryNodes.map(arr => laneOffsets(arr, entryDeg));
      const bandH = [];
      for (let r = 0; r < nb; r++) {
        const lo = exitOffs[r].length ? exitOffs[r][exitOffs[r].length - 1] : 0;
        const le = entryOffs[r].length ? entryOffs[r][entryOffs[r].length - 1] : 0;
        bandH[r] = intraBand(r) ? Math.max(BAND_MIN, lo + le + 12) : null;
      }
      const stageBands = [];
      let y = G.top + G.headH + 16;
      for (const st of STAGES) {
        const sr = rows.filter(r => r.stage === st);
        if (!sr.length) continue;
        const headerY = y;
        y += G.stageHead + G.stageHeadGap;
        sr.forEach((r, i) => {
          r.first = i === 0;
          r.y = y;
          r.bandH = bandH[r.idx];
          y += G.cardH;
          if (i < sr.length - 1) y += bandH[r.idx];
        });
        stageBands.push({ stage: st, headerY, lastEnd: y, count: vis.filter(n => n.stage === st).length });
        y += G.stageGap;
      }
      const worldH = y - G.stageGap + G.bottom;
      for (const n of vis) geo[n.id].y = rows[geo[n.id].row].y;

      const exitIdxOf = {}, entryIdxOf = {};
      for (let r = 0; r < nb; r++) {
        exitNodes[r].forEach((n, i) => { exitIdxOf[n.id] = { band: r, off: exitOffs[r][i] }; });
        entryNodes[r].forEach((n, i) => { entryIdxOf[n.id] = { band: r, off: entryOffs[r][i] }; });
      }
      const exitY = id => { const k = exitIdxOf[id]; return rows[k.band].y + G.cardH + k.off; };
      const entryY = id => { const k = entryIdxOf[id]; return rows[k.band + 1].y - k.off; };

      const rawEdges = [];
      for (const e of edges) {
        const s = e.a, t = e.b;
        const ga = geo[s.id], gb = geo[t.id];
        const rt = routeObj[keyOf(e)];
        const yTop = ga.y + G.cardH, yBot = gb.y;
        const vsegs = [], hsegs = [];
        const V = (x, y1, y2) => { if (Math.abs(y2 - y1) > 0.25) vsegs.push({ x, y1, y2 }); };
        const H = (yy, x1, x2) => { if (Math.abs(x2 - x1) > 0.25) hsegs.push({ y: yy, x1, x2 }); };
        if (rt.type === 'direct') {
          V(ga.cx, yTop, yBot);
        } else if (rt.type === 'target') {
          const yy = exitY(s.id);
          V(ga.cx, yTop, yy); H(yy, ga.cx, gb.cx); V(gb.cx, yy, yBot);
        } else if (rt.type === 'source') {
          const yy = entryY(t.id);
          V(ga.cx, yTop, yy); H(yy, ga.cx, gb.cx); V(gb.cx, yy, yBot);
        } else {
          const yEx = exitY(s.id), yEn = entryY(t.id), tx = rt.x;
          V(ga.cx, yTop, yEx); H(yEx, ga.cx, tx); V(tx, yEx, yEn); H(yEn, tx, gb.cx); V(gb.cx, yEn, yBot);
        }
        const allSegs = vsegs.map(v => ({ x1: v.x, y1: v.y1, x2: v.x, y2: v.y2 }))
          .concat(hsegs.map(h => ({ x1: h.x1, y1: h.y, x2: h.x2, y2: h.y })));
        rawEdges.push({ e, vsegs, hsegs, allSegs });
      }
      // 几何合法性校验（原始段，未开缺口；横竖交叉只允许严格内部交叉=随后由缺口断开）
      let badPairs = 0;
      outer:
      for (let i = 0; i < rawEdges.length; i++) for (let j = i + 1; j < rawEdges.length; j++) {
        const A = rawEdges[i], B = rawEdges[j];
        if (A.e.a.id === B.e.a.id || A.e.b.id === B.e.b.id) continue;
        for (const s of A.allSegs) for (const t of B.allSegs) {
          const sv = Math.abs(s.x1 - s.x2) < 0.01, tv = Math.abs(t.x1 - t.x2) < 0.01;
          let bad = false;
          if (sv && tv) {
            if (Math.abs(s.x1 - t.x1) <= 0.25) {
              const a1 = Math.min(s.y1, s.y2), a2 = Math.max(s.y1, s.y2), b1 = Math.min(t.y1, t.y2), b2 = Math.max(t.y1, t.y2);
              if (Math.min(a2, b2) - Math.max(a1, b1) > -0.25) bad = true;
            }
          } else if (!sv && !tv) {
            if (Math.abs(s.y1 - t.y1) <= 0.25) {
              const a1 = Math.min(s.x1, s.x2), a2 = Math.max(s.x1, s.x2), b1 = Math.min(t.x1, t.x2), b2 = Math.max(t.x1, t.x2);
              if (Math.min(a2, b2) - Math.max(a1, b1) > -0.25) bad = true;
            }
          } else {
            const H = sv ? t : s, V = sv ? s : t;
            const lo = Math.min(H.x1, H.x2), hi = Math.max(H.x1, H.x2), a1 = Math.min(V.y1, V.y2), a2 = Math.max(V.y1, V.y2);
            const x = V.x1, yy = H.y1;
            if (x >= lo - 0.25 && x <= hi + 0.25 && yy >= a1 - 0.25 && yy <= a2 + 0.25) {
              if (!(x > lo + 0.25 && x < hi - 0.25 && yy > a1 + 0.25 && yy < a2 - 0.25)) bad = true;
            }
          }
          if (bad) { badPairs++; continue outer; }
        }
      }
      // 竖直障碍（供水平段开过桥缺口）：不同源且不同目标才需要避让；同源/同目标可并线合并。
      const verticals = [];
      for (const re of rawEdges) for (const v of re.vsegs) verticals.push({ x: v.x, y1: v.y1, y2: v.y2, from: re.e.a.id, to: re.e.b.id });
      const gapCenters = (yy, xa, xb, owner) => {
        const lo = Math.min(xa, xb), hi = Math.max(xa, xb);
        const inside = x => x > lo + 0.25 && x < hi - 0.25;
        const xs = [];
        for (const v of verticals) {
          if (v.from === owner.from || v.to === owner.to) continue;
          if (v.y1 + 0.25 < yy && yy < v.y2 - 0.25 && inside(v.x)) xs.push(v.x);
        }
        xs.sort((a, b) => a - b);
        const out = [];
        for (const x of xs) if (!out.length || Math.abs(out[out.length - 1] - x) > 0.5) out.push(x);
        return out;
      };
      const horizPieces = (yy, xa, xb, gaps) => {
        const dir = xb >= xa ? 1 : -1;
        const lo = Math.min(xa, xb), hi = Math.max(xa, xb);
        let cur = lo;
        const pieces = [];
        for (const gx of gaps) {
          const a = gx - BRIDGE_GAP, b = gx + BRIDGE_GAP;
          if (a > cur + 0.25) pieces.push([cur, a]);
          cur = Math.max(cur, b);
        }
        if (hi > cur + 0.25) pieces.push([cur, hi]);
        return dir > 0 ? pieces : pieces.map(([a, b]) => [b, a]);
      };
      let bridges = 0;
      const outEdges = [];
      const bendDist = {};
      let bendMax = 0, bendSum = 0;
      for (const re of rawEdges) {
        const owner = { from: re.e.a.id, to: re.e.b.id };
        // 弯折数 = 正交段数 − 1（过桥缺口只是同一水平段内的共线断口，不计弯折）：
        // 直连 0 弯（1 段）；target/source 2 弯（3 段）；gap/ext 4 弯（5 段），所有边 ≤4 弯。
        const bends = Math.max(0, re.vsegs.length + re.hsegs.length - 1);
        bendDist[bends] = (bendDist[bends] || 0) + 1;
        bendMax = Math.max(bendMax, bends); bendSum += bends;
        let d = '';
        const addV = (x, ya, yb) => { if (Math.abs(yb - ya) > 0.25) d += `M${x},${ya} L${x},${yb} `; };
        if (makeD) for (const v of re.vsegs) addV(v.x, v.y1, v.y2);
        for (const h of re.hsegs) {
          const gp = gapCenters(h.y, h.x1, h.x2, owner);
          const pcs = horizPieces(h.y, h.x1, h.x2, gp);
          bridges += Math.max(0, pcs.length - 1);
          if (makeD) for (const [a, b] of pcs) if (Math.abs(b - a) > 0.25) d += `M${a},${h.y} L${b},${h.y} `;
        }
        outEdges.push({ from: owner.from, to: owner.to, d: d.trim(), bends });
      }
      return { outEdges, bridges, bendDist, bendMax, bendSum, badPairs, stageBands, worldH, bandH, exitOffs, entryOffs, exitNodes, entryNodes };
    }

    // ── 近距离优先 2 弯 Z 形升级：把当前 4 弯的 gap/ext 边按「近→远」逐一尝试改为
    // target（源底 ↓→ 出线轨水平到目标列中心 → ↓ 入目标顶）或 source（源列 ↓→ 入线轨水平到目标列 → ↓ 入目标顶）；
    // 仅要求两节点之间列中心无中间卡（自由列），并用整图几何校验（0 交叠/0 搭接/0 共线）与 ≤4 弯断言验收，失败则回退。
    const upgradeCands = edges
      .filter(e => { const tp = routeOf[keyOf(e)].type; return (tp === 'gap' || tp === 'ext') && e._r.cs !== e._r.ct; })
      .map(e => ({ e, span: Math.abs(e._r.cs - e._r.ct), dr: e._r.r2 - e._r.r1 }))
      .sort((a, b) => ((a.dr * 3 + a.span) - (b.dr * 3 + b.span)) || (a.e.a._i - b.e.a._i));
    let curRes = finalizeLayout(routeOf, false);
    for (let pass = 0; pass < 3; pass++) {
      let changed = false;
      for (const { e } of upgradeCands) {
        const key = keyOf(e), old = routeOf[key];
        if (old.type !== 'gap' && old.type !== 'ext') continue;
        const r1 = e._r.r1, r2 = e._r.r2, cs = e._r.cs, ct = e._r.ct;
        const opts = [];
        if (freeCol(ct, r1, r2)) opts.push({ type: 'target', x: geo[e.b.id].cx });
        if (freeCol(cs, r1, r2)) opts.push({ type: 'source', x: geo[e.a.id].cx });
        let best = null;
        for (const cand of opts) {
          routeOf[key] = cand;
          const res = finalizeLayout(routeOf, false);
          if (res.badPairs === 0 && res.bendMax <= 4) {
            // 优先选过桥缺口更少者；相同则优先 target（Z 形直接落目标顶）
            if (!best || res.bridges < best.res.bridges) best = { cand, res };
          }
        }
        if (best) {
          routeOf[key] = best.cand;
          curRes = finalizeLayout(routeOf, false);
          changed = true;
        } else {
          routeOf[key] = old;
        }
      }
      if (!changed) break;
    }

    const finalRes = finalizeLayout(routeOf, true);
    const bridgeCount = finalRes.bridges;
    const outEdges = finalRes.outEdges;
    const stageBands = finalRes.stageBands;
    const worldH = finalRes.worldH;
    const bandH = finalRes.bandH;
    const exitOffs = finalRes.exitOffs, entryOffs = finalRes.entryOffs;
    // 最终路线分布（按升级后的 routeOf 重算）
    const routes = { direct: 0, target: 0, source: 0, gap: 0, ext: 0 };
    for (const e of edges) routes[routeOf[keyOf(e)].type]++;
    const finalGapTracks = gapUsed.map((_, g) => edges.filter(e => { const rt = routeOf[keyOf(e)]; return rt.type === 'gap' && rt.g === g; }).length);
    const finalExtTracks = {
      L: edges.filter(e => { const rt = routeOf[keyOf(e)]; return rt.type === 'ext' && rt.side === 'L'; }).length,
      R: edges.filter(e => { const rt = routeOf[keyOf(e)]; return rt.type === 'ext' && rt.side === 'R'; }).length,
    };
    if (typeof window !== 'undefined') {
      const allExitOff = exitOffs.flat(), allEntryOff = entryOffs.flat();
      window.RU_LAYOUT_STATS = {
        kind, C, sources: new Set(edges.map(e => e.a.id)).size, K: C > 1 ? Math.max(...finalGapW.map(gapCap)) : 0, trackStep: TRACK_STEP, laneStep: LANE_STEP,
        bridges: bridgeCount, worldW, worldH,
        edges: outEdges.length, removedEdges: fullEdgeCount - outEdges.length, fullEdges: fullEdgeCount,
        routes: { ...routes }, gapTracks: finalGapTracks, gapWidths: finalGapW, extTracks: finalExtTracks,
        bands: bandH.filter(v => v != null),
        stems: { exitMin: allExitOff.length ? Math.min(...allExitOff) : 0, exitMax: allExitOff.length ? Math.max(...allExitOff) : 0, entryMin: allEntryOff.length ? Math.min(...allEntryOff) : 0, entryMax: allEntryOff.length ? Math.max(...allEntryOff) : 0 },
        bends: { max: finalRes.bendMax, avg: outEdges.length ? +(finalRes.bendSum / outEdges.length).toFixed(3) : 0, dist: finalRes.bendDist, maxAllowed: 4, allLe4: finalRes.bendMax <= 4 },
        validation: { badPairs: finalRes.badPairs },
      };
    }
    return { kind, vis, ids, rows, C, geo, stageBands, worldW, worldH, edges: outEdges, rungCount: 0, bridgeCount, straightCnt: 0, maxGap: Math.max(0, ...bandH.filter(v => v != null)) };
  }

  // 布局缓存 + 激活（切换机器时按该机可见范围重算/取缓存并盖章几何）
  const LAYOUTS = {};
  let L = null;
  function activateLayout(kind) {
    if (!LAYOUTS[kind]) LAYOUTS[kind] = buildLayout(kind);
    L = LAYOUTS[kind];
    for (const n of L.vis) {
      const g = L.geo[n.id];
      n._c = g.c; n._cx = g.cx; n._x = g.x; n._y = g.y; n._row = g.row;
    }
  }

  // ── DOM 引用 ───────────────────────────────────────────────────────────────
  const $ = id => document.getElementById(id);
  const stage = $('stage'), topbar = $('topbar');
  let chipsEl = null, topActions = null;
  const canvasHead = $('canvasHead'), viewport = $('viewport'), world = $('world');
  const edges = $('edges'), worldBg = $('worldBg'), nodesEl = $('nodes'), minimap = $('minimap'), toastEl = $('toast');
  const detail = $('detail'), statusEl = $('status'), qbar = $('queuebar');
  const modalBack = $('modalBack'), modal = $('modal');
  const scenarioSel = $('scenarioSel'), mtabs = $('mtabs'), playBtn = $('playBtn'), resetBtn = $('resetBtn');
  let nodeEls = {}, edgeEls = [];

  // ── 状态模型 ───────────────────────────────────────────────────────────────
  const inv = { transistors: 24, kits: 3 };
  const ui = { machine: 't2', stage: 'all', playing: true, recipesOpen: false, modal: false, mpage: 0 };
  const view = { x: 0, y: 0, k: 0.86 };
  const states = {};

  function makeUnits(kind, fixed) {
    if (kind === 'desk') return [];
    if (kind === 't2') {
      const life = fixed ? [88, 31, 12, 70] : [96, 88, 74, 22, 15, 68, 53, 41];
      return life.map((v, i) => ({
        name: fixed ? `CPU 柜 ${'ABCD'[i]}` : `计算柜 #${String(i + 1).padStart(2, '0')}`,
        role: fixed ? 'CPU 计算单元 · 2 列 / 柜' : '计算柜 · 1 列 · 100 W',
        pos: fixed ? `(10, 66, ${-4 + i * 3})` : `(${6 + (i % 4) * 3}, 64, ${-3 - Math.floor(i / 4) * 2})`,
        life: v,
      }));
    }
    const life = [95, 90, 82, 26, 71, 60, 48, 33];
    return life.map((v, i) => ({
      name: `处理器板 #${String(i + 1).padStart(2, '0')}`,
      role: 'CPU 计算单元 · 1 列',
      pos: `(${18 + (i % 4) * 3}, 64, ${-4 - Math.floor(i / 4) * 2})`,
      life: v,
    }));
  }

  function makeState(kind) {
    const cfg = MACHINES[kind];
    const done = new Set(NODES.filter(n => n.pos.col <= cfg.k).map(n => n.id));
    const baseCards = kind === 'desk' ? 18 : (kind === 't1' ? 42 : 36);
    const head = BY[cfg.queue[0]];
    const s = {
      kind, done, queue: [...cfg.queue], started: true, progress: cfg.q0, selected: cfg.queue[0],
      scenario: 'normal', cards: Math.max(0, baseCards - (head ? head.cost.cards : 0)),
      baseCards, spent: kind === 'desk' ? 4 : (kind === 't1' ? 12 : 20),
      feCap: kind === 't1' ? 32000 : (kind === 't2' ? 24000 : 0),
      heatCap: kind === 't1' ? 135 : (kind === 't2' ? 175 : 0),
      fe: kind === 't1' ? 21400 : (kind === 't2' ? 18400 : 0),
      temp: 42, load: 8, power: true,
      units: makeUnits(kind, false),
      hist: [],
      locked: new Set(),
    };
    for (let i = 0; i < 26; i++) s.hist.push(0.62 + Math.sin(i * 0.7) * 0.05 + i * 0.008);
    return s;
  }
  for (const k of M_ORDER) states[k] = makeState(k);
  const cur = () => states[ui.machine];

  function modeOf(S) { return S.kind === 'desk' ? 'desk' : (S.scenario === 'oldfixed' ? 'fixed' : 'v6'); }
  const isV6 = S => modeOf(S) === 'v6';
  const hostOf = S => (S.kind === 't1' ? [8, 4, 4, 8, 2, 2] : [8, 4, 3, 12, 3, 2]);
  const hostStr = S => hostOf(S).slice(0, 5).join('/');

  function powerOf(S) {
    const [cpu, st, psu, fan, tape, reader] = hostOf(S);
    const draw = 50 + 100 * cpu + 60 * st + 40 * fan + 30 * tape + 20 * reader;
    let activePsu = psu;
    if (S.scenario === 'lowpower') activePsu = 2;
    if (S.scenario === 'nopower') activePsu = 0;
    const supply = activePsu * 600;
    return { draw, psu, activePsu, supply, ratio: supply <= 0 ? 0 : Math.min(1, supply / draw), watts: supply / draw };
  }
  function speedOf(S) {
    if (S.kind === 'desk') return { speed: 0.5, ratio: 1 };
    const base = S.kind === 't1' ? 3.0 : 3.25;
    const hardStop = ['conflict', 'unloaded', 'missing', 'cpufailed', 'unformed', 'nopower'].includes(S.scenario);
    if (!isV6(S)) return { speed: hardStop ? 0 : base, ratio: hardStop ? 0 : 1 };
    const r = powerOf(S).ratio;
    return { speed: hardStop ? 0 : base * r, ratio: hardStop ? 0 : r };
  }

  function faultOf(S) {
    const sc = S.scenario;
    if (S.kind === 'desk') {
      if (sc === 'nocard') return 'no_card';
      if (!S.queue.length) return null;
      const h = BY[S.queue[0]];
      if (!S.started && S.cards < h.cost.cards) return 'no_card';
      return null;
    }
    if (sc === 'unformed') return 'unformed';
    if (sc === 'conflict') return 'conflict';
    if (sc === 'unloaded') return 'unloaded';
    if (sc === 'missing') return 'missing';
    if (sc === 'cpufailed') return 'cpufailed';
    if (sc === 'nopower') return 'no_power';
    if (sc === 'overheat') return 'overheat';
    if (sc === 'nocard') return 'no_card';
    if (!S.queue.length) return null;
    if (S.units.length && S.units.every(u => u.life <= 0)) return 'cpufailed';
    const h = BY[S.queue[0]];
    if (!S.started && S.cards < h.cost.cards) return 'no_card';
    return null;
  }
  function nodeStatus(S, id) {
    if (S.done.has(id)) return 'done';
    if (S.queue[0] === id) return faultOf(S) ? 'paused' : 'doing';
    if (S.queue.includes(id)) return 'queued';
    if (S.locked && S.locked.has(id)) return 'locked';
    const n = BY[id];
    return n.prereq.every(p => S.done.has(p)) ? 'ready' : 'locked';
  }
  const ancestors = id => {
    const out = new Set(); const st = [id];
    while (st.length) { const n = BY[st.pop()]; for (const p of n.prereq) if (!out.has(p)) { out.add(p); st.push(p); } }
    return out;
  };
  const REV = {};
  for (const n of NODES) for (const p of n.prereq) (REV[p] = REV[p] || []).push(n.id);
  const descendants = id => {
    const out = new Set(); const st = [id];
    while (st.length) { const c = st.pop(); for (const d of REV[c] || []) if (!out.has(d)) { out.add(d); st.push(d); } }
    return out;
  };

  // ── 世界构建（按当前分级布局 L 重建；隐藏节点不生成 DOM / 连线 / 阶段带）──────────
  function buildWorld() {
    const W = L.worldW, H = L.worldH;
    world.style.width = W + 'px';
    world.style.height = H + 'px';
    edges.setAttribute('width', W);
    edges.setAttribute('height', H);
    edges.setAttribute('viewBox', `0 0 ${W} ${H}`);

    let bg = '';
    L.stageBands.forEach(b => {
      const sm = STAGE_META[b.stage];
      bg += `<div class="stage-head" data-stage="${b.stage}" style="top:${b.headerY}px;width:${W}px;height:${G.stageHead}px;border-color:${rgba(sm.color, .5)};background:linear-gradient(90deg,${rgba(sm.color, .22)},${rgba(sm.color, .07)} 46%,rgba(255,255,255,.02) 100%)">
        <span class="sb" style="background:${sm.color}">${b.stage}</span>
        <span class="st">${sm.zh}</span>
        <span class="se">${sm.en}</span>
        <span class="sc">${b.count} 节点</span>
      </div>`;
    });
    for (let i = 0; i < L.rows.length; i++) {
      const r = L.rows[i];
      if (!r.first) {
        const prev = L.rows[i - 1];
        const ly = (prev.y + G.cardH + r.y) / 2;
        bg += `<div class="depth-line" style="top:${ly.toFixed(1)}px;width:${W}px"></div>`;
      }
      bg += `<div class="depth-lab" style="top:${r.y + G.cardH / 2 - 6}px">${String(r.col).padStart(2, '0')}</div>`;
    }
    worldBg.innerHTML = bg;

    let nh = '';
    for (const n of L.vis) {
      const g = L.geo[n.id];
      const ico = (window.NODE_ICONS && window.NODE_ICONS[n.id]) || { rel: '', name: '' };
      nh += `<button class="node" data-id="${n.id}" tabindex="-1" title="${esc(n.title + ' · ' + n.sub + (ico.name ? ' · 图标：' + ico.name : ''))}" style="left:${g.x}px;top:${g.y}px;--lc:${laneColor(n.branch)}" data-branch="${n.branch}">
        <span class="nic-box"><img class="nimg" src="${ico.rel}" alt="" draggable="false"></span>
        <span class="nmain"><span class="nt">${esc(n.title)}</span><span class="nc">${esc(costShort(n))}</span></span>
        <span class="nst"><svg class="nic ic"><use href="#i-lock"/></svg><span class="npc"></span><span class="nq"></span></span>
        <span class="np"><i></i></span>
      </button>`;
    }
    nodesEl.innerHTML = nh;
    nodeEls = {};
    nodesEl.querySelectorAll('.node').forEach(el => { nodeEls[el.dataset.id] = el; });

    let eh = '';
    for (const e of L.edges) eh += `<path class="edge" data-from="${e.from}" data-to="${e.to}" data-bends="${e.bends}" d="${e.d}"/>`;
    edges.innerHTML = eh;
    edgeEls = [...edges.querySelectorAll('.edge')];

    // 小地图
    let mm = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet">
      <rect x="0" y="0" width="${W}" height="${H}" fill="rgba(255,255,255,.02)"/>`;
    L.stageBands.forEach(b => {
      mm += `<rect x="0" y="${b.headerY}" width="${W}" height="${G.stageHead}" fill="rgba(255,255,255,.18)"/>`;
    });
    for (const n of L.vis) {
      const g = L.geo[n.id];
      mm += `<rect data-mid="${n.id}" x="${g.x}" y="${g.y}" width="${G.cardW}" height="${G.cardH}" rx="8" fill="#667"/>`;
    }
    mm += `<rect id="mmView" x="0" y="0" width="10" height="10" fill="rgba(95,216,255,.1)" stroke="#5fd8ff" stroke-width="1.5" vector-effect="non-scaling-stroke"/></svg>`;
    minimap.innerHTML = mm;
    mmViewEl = minimap.querySelector('#mmView');
  }
  let mmViewEl = null;

  // ── 视图（平移 / 缩放） ────────────────────────────────────────────────────
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  function updateStageTag() {
    const el = document.getElementById('stageTag');
    if (!el) return;
    if (!L || !L.stageBands.length) return;
    const vh = viewport.clientHeight || 440;
    const wy = (-view.y + vh * 0.42) / view.k;
    let curBand = L.stageBands[0];
    for (const b of L.stageBands) if (b.headerY <= wy) curBand = b;
    if (!curBand) return;
    const sm = STAGE_META[curBand.stage];
    el.innerHTML = `<span class="sb" style="background:${sm.color}">${curBand.stage}</span><b>${sm.zh}</b><em>${curBand.count} 节点</em>`;
  }
  function applyView() {
    world.style.transform = `translate(${view.x.toFixed(1)}px,${view.y.toFixed(1)}px) scale(${view.k.toFixed(4)})`;
    updateStageTag();
    if (mmViewEl) {
      mmViewEl.setAttribute('x', (-view.x / view.k).toFixed(1));
      mmViewEl.setAttribute('y', (-view.y / view.k).toFixed(1));
      mmViewEl.setAttribute('width', (viewport.clientWidth / view.k).toFixed(1));
      mmViewEl.setAttribute('height', (viewport.clientHeight / view.k).toFixed(1));
    }
  }
  function centerOn(id, k) {
    const n = BY[id];
    if (!n) return;
    const vw = viewport.clientWidth || 860, vh = viewport.clientHeight || 440;
    view.k = k != null ? k : clamp(view.k, 0.06, 1.8);
    const wx = n._x + G.cardW / 2, wy = n._y + G.cardH / 2;
    view.x = vw / 2 - wx * view.k;
    view.y = Math.min(vh * 0.42 - wy * view.k, 8);
    applyView();
  }
  function fitAll() {
    const vw = viewport.clientWidth || 860, vh = viewport.clientHeight || 440;
    const W = L.worldW, H = L.worldH;
    view.k = clamp(Math.min(vw / (W + 30), vh / (H + 30)), 0.06, 1.0);
    view.x = (vw - W * view.k) / 2;
    view.y = Math.max(4, (vh - H * view.k) / 2);
    applyView();
  }
  function zoomAt(cx, cy, factor) {
    const nk = clamp(view.k * factor, 0.06, 1.8);
    const wx = (cx - view.x) / view.k, wy = (cy - view.y) / view.k;
    view.x = cx - wx * nk; view.y = cy - wy * nk; view.k = nk;
    applyView();
  }

  // ── 渲染 ───────────────────────────────────────────────────────────────────
  function renderChips(S) {
    const cfg = MACHINES[S.kind];
    const sp = speedOf(S);
    const out = [];
    if (S.kind === 'desk') {
      out.push(`<span class="chip acc">桌面模式</span>`);
      out.push(`<span class="chip">${ic('i-card')}持有 <b>${S.cards}</b></span>`);
      out.push(`<span class="chip">免电 · 免过热</span>`);
      out.push(`<span class="chip">${ic('i-gauge')}速度 <b>×${sp.speed.toFixed(2)}</b></span>`);
      out.push(`<span class="chip">${ic('i-queue')}队列 <b>${S.queue.length}/1</b></span>`);
    } else {
      const p = powerOf(S);
      const v6 = isV6(S);
      out.push(`<span class="chip acc">${v6 ? 'v6 网络' : '旧固定模式'}</span>`);
      if (v6) out.push(`<span class="chip${p.ratio < 1 ? ' warn' : ''}">${ic('i-bolt')}供电 <b>${p.supply}</b> / ${p.draw} W</span>`);
      out.push(`<span class="chip">${ic('i-bolt')}FE <b>${fmt(S.fe)}</b> / ${fmt(S.feCap)}</span>`);
      out.push(`<span class="chip${S.temp > S.heatCap ? ' bad' : ''}">${ic('i-temp')}温度 <b>${Math.round(S.temp)}</b> / ${S.heatCap} °C</span>`);
      out.push(`<span class="chip">${ic('i-cpu')}主机 <b>${hostStr(S)}</b></span>`);
      out.push(`<span class="chip">${ic('i-gauge')}速度 <b>×${sp.speed.toFixed(2)}</b></span>`);
      out.push(`<span class="chip">${ic('i-queue')}队列 <b>${S.queue.length}/${cfg.slots}</b></span>`);
    }
    return out.join('');
  }
  function renderTop(S) {
    const cfg = MACHINES[S.kind];
    topbar.innerHTML = `<div class="brand">
        <span class="logo">${ic(cfg.icon)}</span>
        <div><div class="en">${cfg.en}</div><div class="zh"><b>${cfg.name}</b> · ${cfg.sub}</div></div>
      </div>
      <div class="chips" id="chips"></div>
      <div class="top-actions" id="topActions"></div>`;
    chipsEl = $('chips'); topActions = $('topActions');
    chipsEl.innerHTML = renderChips(S);
    let acts = '';
    if (S.kind !== 'desk') {
      const y = S.units.filter(u => u.life > 0 && u.life < 30).length;
      const r = S.units.filter(u => u.life <= 0).length;
      const badge = (y + r) > 0 ? `<span class="cnt" style="${r > 0 ? '' : 'background:rgba(255,200,87,.18);color:var(--warn)'}">${y + r}</span>` : '';
      acts += `<button class="tbtn" id="maintBtn" title="维护">${ic('i-wrench')}维护${badge}</button>`;
    }
    acts += `<button class="tbtn icon" id="closeBtn" title="关闭">${ic('i-close')}</button>`;
    topActions.innerHTML = acts;
  }

  function renderCanvasHead() {
    let tabs = `<span class="tab${ui.stage === 'all' ? ' on' : ''}" data-stage="all">全部</span>`;
    for (const st of STAGES) {
      if (L && !L.stageBands.some(b => b.stage === st)) continue;
      tabs += `<span class="tab${ui.stage === st ? ' on' : ''}" data-stage="${st}">${st}</span>`;
    }
    const S = cur();
    const tier = TIERS[S.kind];
    canvasHead.innerHTML = `<div class="ch-title">${ic('i-tree')}研究树</div>
      <div class="tabs">${tabs}</div>
      <div class="stage-tag" id="stageTag"></div>
      <div class="tier-chip" title="按机器等级过滤可见节点">${tier.label} · 可见 ${VIS[S.kind].length}/${NODES.length} · 最高 ${tier.maxStage}</div>
      <span class="head-sp"></span>
      <div class="zgroup">
        <button class="zbtn" data-z="out" title="缩小">${ic('i-minus')}</button>
        <span class="zval">${Math.round(view.k * 100)}%</span>
        <button class="zbtn" data-z="in" title="放大">${ic('i-plus')}</button>
      </div>
      <div class="zgroup">
        <button class="ztext" data-z="fit">${ic('i-fit')}全览</button>
        <button class="ztext" data-z="focus">${ic('i-focus')}聚焦</button>
      </div>`;
  }
  function renderZoomVal() {
    const el = canvasHead.querySelector('.zval');
    if (el) el.textContent = Math.round(view.k * 100) + '%';
  }

  function renderNodes(S) {
    const f = ui.stage;
    for (const n of NODES) {
      const el = nodeEls[n.id];
      if (!el) continue;
      const st = nodeStatus(S, n.id);
      el.className = 'node ' + st + (n.id === S.selected ? ' sel' : '') + ((f !== 'all' && n.stage !== f) ? ' dim' : '');
      const use = el.querySelector('.nic use');
      use.setAttribute('href', st === 'done' ? '#i-check' : '#i-lock');
      const qi = S.queue.indexOf(n.id);
      const q = el.querySelector('.nq');
      if (qi > 0) { q.style.display = ''; q.textContent = String(qi + 1); } else { q.style.display = 'none'; q.textContent = ''; }
      const pc = el.querySelector('.npc');
      const bar = el.querySelector('.np i');
      if (st === 'doing' || st === 'paused') {
        pc.style.display = ''; pc.textContent = Math.round(S.progress * 100) + '%';
        bar.style.width = (S.progress * 100).toFixed(1) + '%';
      } else {
        pc.style.display = 'none'; bar.style.width = '0%';
      }
    }
  }
  function renderEdges(S) {
    const sel = S.selected, f = ui.stage;
    const order = [];
    for (const e of edgeEls) {
      const a = BY[e.dataset.from], b = BY[e.dataset.to];
      const stB = nodeStatus(S, b.id);
      let cls = 'edge', prio = 1;
      if (b.id === sel || a.id === sel) { cls += ' sel'; prio = 5; }
      else if (stB === 'doing' || stB === 'paused' || stB === 'queued') { cls += ' active'; prio = 4; }
      else if (stB === 'ready') { cls += ' ready'; prio = 3; }
      else if (S.done.has(b.id)) { cls += ' done'; prio = 2; }
      if (f !== 'all' && (a.stage !== f || b.stage !== f)) cls += ' dim';
      e.setAttribute('class', cls);
      order.push([prio, e]);
    }
    // 共享主干上的叠画顺序：暗/锁定 → 已完成 → 可研 → 研究中 → 选中（实线高亮置顶）
    order.sort((x, y) => x[0] - y[0]);
    for (const [, e] of order) edges.appendChild(e);
  }
  function renderMinimap(S) {
    for (const n of NODES) {
      const r = minimap.querySelector(`[data-mid="${n.id}"]`);
      if (!r) continue;
      const st = nodeStatus(S, n.id);
      const c = laneColor(n.branch);
      r.setAttribute('fill', st === 'done' ? rgba('#56e0c4', .8) : st === 'ready' ? '#ffb454' : (st === 'doing' || st === 'paused' || st === 'queued') ? '#5fd8ff' : rgba(c, .28));
      if (n.id === S.selected) r.setAttribute('stroke', '#ffffff'); else r.removeAttribute('stroke');
    }
  }

  function renderDetail(S) {
    const n = BY[S.selected] || BY[D.meta.root];
    const st = nodeStatus(S, n.id);
    const cfg = MACHINES[S.kind];
    const sp = speedOf(S);
    const lane = LANES[LANE_I[n.branch]] || LANES[0];
    const idx = S.queue.indexOf(n.id);
    const isHead = idx === 0;
    const fault = faultOf(S);
    const pct = Math.round(S.progress * 100);

    let badge = '';
    if (st === 'done') badge = `<span class="st-badge done">${ic('i-check')}已完成</span>`;
    else if (st === 'doing') badge = `<span class="st-badge doing">研究中 ${pct}%</span>`;
    else if (st === 'paused') badge = `<span class="st-badge paused">停机 · ${FAULT_TEXT[fault] || '停机'}</span>`;
    else if (st === 'queued') badge = `<span class="st-badge queued">排队 · 第 ${idx + 1} 位</span>`;
    else if (st === 'ready') badge = `<span class="st-badge ready">可研究</span>`;
    else badge = `<span class="st-badge">${ic('i-lock')}锁定</span>`;

    // 前置
    let pre = '';
    if (n.prereq.length) {
      pre = n.prereq.map(p => {
        const ok = S.done.has(p);
        const pn = BY[p];
        return `<button class="pre-chip ${ok ? 'ok' : 'no'}" data-pre="${p}">${ic(ok ? 'i-check' : 'i-lock')}${esc(pn ? pn.title : p)}</button>`;
      }).join('');
    } else {
      pre = `<span class="pre-none">— 起点</span>`;
    }

    // 成本
    let cost = '';
    if (n.root) {
      cost = `<div class="cost-grid c2"><div class="cost"><div class="cl">成本</div><div class="cv acc">—</div></div><div class="cost"><div class="cl">解锁</div><div class="cv">${n.unlock.recipes.length} 条配方</div></div></div>`;
    } else if (S.kind === 'desk') {
      cost = `<div class="cost-grid">
        <div class="cost"><div class="cl">空白卡</div><div class="cv">${n.cost.cards}<small>张</small></div></div>
        <div class="cost"><div class="cl">能耗</div><div class="cv acc">免电</div></div>
        <div class="cost"><div class="cl">基准</div><div class="cv">${n.cost.seconds}<small>s</small></div></div>
        <div class="cost"><div class="cl">桌面时长</div><div class="cv">${Math.round(n.cost.seconds / 0.5)}<small>s</small></div></div>
      </div>`;
    } else {
      const eff = sp.speed > 0 ? Math.round(n.cost.seconds / sp.speed) : '—';
      const feEff = sp.speed > 0 ? fmt(Math.round(n.cost.fe / n.cost.seconds * sp.speed)) + ' FE/s' : '';
      cost = `<div class="cost-grid">
        <div class="cost"><div class="cl">空白卡</div><div class="cv">${n.cost.cards}<small>张</small></div></div>
        <div class="cost"><div class="cl">FE</div><div class="cv">${fmt(n.cost.fe)}</div></div>
        <div class="cost"><div class="cl">基准</div><div class="cv">${n.cost.seconds}<small>s</small></div></div>
        <div class="cost"><div class="cl">有效时长</div><div class="cv acc">${eff}<small>s</small></div></div>
      </div>`;
    }

    // 样件 / 解锁
    const sample = n.cost.itemName || (n.root ? '起点' : '—');
    const machineOr = n.unlock.machine ? n.unlock.machineName : '—';
    const rn = n.unlock.recipes.length;
    const loot = `<div class="loot">
      <div class="cost"><div class="cl">样件 ×1</div><div class="cv" title="${esc(n.cost.item || '')}">${esc(sample)}</div></div>
      <div class="cost"><div class="cl">解锁机器</div><div class="cv">${esc(machineOr)}</div></div>
      <div class="cost"><div class="cl">解锁配方</div><div class="cv ${rn ? 'linkish acc' : ''}" ${rn ? 'data-recipes="1"' : ''}>${rn}<small>条</small></div></div>
    </div>`;
    let recipes = '';
    if (rn) {
      recipes = `<div class="d-recipes${ui.recipesOpen ? ' on' : ''}">${n.unlock.recipes.map(r => `<div>${esc(String(r).replace(/^unit_operations:/, ''))}</div>`).join('')}</div>`;
    }

    // 按钮
    let acts = '';
    if (n.root) {
      acts = `<button class="btn primary done" disabled>${ic('i-check')}起点 · 已完成</button>`;
    } else if (st === 'done') {
      acts = `<button class="btn primary done" disabled>${ic('i-check')}已完成</button>`;
    } else if (st === 'doing') {
      acts = `<button class="btn primary doing" disabled><span class="prog" style="width:${pct}%"></span><span class="ptxt">研究中 ${pct}%</span></button>`;
    } else if (st === 'paused') {
      acts = `<button class="btn primary paused" disabled>${ic('i-close')}停机 · ${FAULT_TEXT[fault] || '停机'}</button>`;
    } else if (st === 'queued') {
      acts = `<button class="btn ghost" style="flex:1" data-act="dequeue">移出队列</button>`;
    } else if (st === 'ready') {
      const full = S.queue.length >= cfg.slots;
      acts = `<button class="btn primary" data-act="enqueue" ${full ? 'disabled' : ''}>${ic('i-plus')}${full ? '队列已满' : '加入研究队列'}</button>`;
    } else {
      const missing = n.prereq.filter(p => !S.done.has(p)).map(p => BY[p] ? BY[p].title : p);
      acts = `<button class="btn primary" disabled>${ic('i-lock')}锁定 · 缺前置</button>`;
      if (missing.length) acts = `<button class="btn primary" disabled>${ic('i-lock')}锁定 · 缺 ${esc(missing.slice(0, 2).join('、'))}${missing.length > 2 ? ' 等' : ''}</button>`;
    }

    detail.innerHTML = `
      <div class="d-top">
        <span class="bdot" style="background:${lane.color};box-shadow:0 0 6px ${lane.color}"></span>
        <span>${esc(lane.zh)}</span>
        <span class="pill acc">${n.stage || '—'}</span>
        <span class="pill">R${n.rank}</span>
        <span style="margin-left:auto">#${String(n._i + 1).padStart(2, '0')}</span>
      </div>
      <div class="d-head">
        <div><h2 class="d-title">${esc(n.title)}</h2><div class="d-sub">${esc(n.brief && n.brief !== n.sub ? n.brief : n.sub)}</div></div>
        ${badge}
      </div>
      ${n.key ? `<div class="d-key"><b>关键材料</b> · ${esc(n.key)}</div>` : ''}
      <div class="sec-label">前置</div>
      <div class="pre-chips">${pre}</div>
      <div class="sec-label">成本</div>
      ${cost}
      <div class="sec-label">产出</div>
      ${loot}
      ${recipes}
      <div class="acts">${acts}</div>
    `;
  }

  function sparkPath(hist, w, h) {
    if (!hist.length) return '';
    const min = 0, max = 1;
    const pts = hist.map((v, i) => `${(i / (hist.length - 1) * w).toFixed(1)},${(h - (v - min) / (max - min) * h).toFixed(1)}`);
    return `0,${h} ${pts.join(' ')} ${w},${h}`;
  }

  function renderStatusHTML(S) {
    const fault = faultOf(S);
    const sp = speedOf(S);
    let head = `<div class="st-head"><span class="lbl">状态</span>`;
    if (fault) head += `<span class="fault bad">${FAULT_TEXT[fault]}</span>`;
    else if (S.scenario === 'lowpower' && isV6(S)) head += `<span class="fault warn">供电不足 ×${Math.round(sp.ratio * 100)}%</span>`;
    else if (S.kind !== 'desk') head += `<span class="fault ok">系统正常</span>`;
    else head += `<span class="fault ok">手写推演</span>`;
    if (S.kind !== 'desk' && S.temp > S.heatCap) head += `<span class="fault bad">${Math.round(S.temp)} °C</span>`;
    head += `</div>`;

    let metrics = '', foot = '';
    const tile = (label, val, sub, ratio, barCls, extra = '') => `<div class="metric">${extra}<div class="ml"><span>${label}</span><span>${sub || ''}</span></div><div class="mv">${val}</div><div class="bar ${barCls || ''}"><i style="width:${clamp(ratio * 100, 0, 100).toFixed(1)}%"></i></div></div>`;

    if (S.kind === 'desk') {
      const pct = S.queue.length ? Math.round(S.progress * 100) : 0;
      metrics += tile('持有空白卡', `${S.cards}<small>/ 64</small>`, '', S.cards / 64, 'good');
      metrics += tile('持有废卡', `${S.spent}<small>张</small>`, '', S.spent / 64, '');
      metrics += tile('研究速度', `×${sp.speed.toFixed(2)}`, '桌面', sp.speed / 3.25, '');
      metrics += tile('队首进度', S.queue.length ? `${pct}<small>%</small>` : '—', '', S.queue.length ? S.progress : 0, 'good');
      foot = `<span>${ic('i-bolt')} 免电 · 免过热</span><span class="rm">1 槽队列 · 一次一项</span>`;
    } else {
      const p = powerOf(S);
      const v6 = isV6(S);
      const heatR = S.temp / S.heatCap;
      const heatCls = S.temp > S.heatCap ? 'bad' : heatR > 0.78 ? 'warn' : '';
      if (v6) {
        const pwCls = p.ratio < 0.999 ? (p.ratio <= 0 ? 'bad' : 'warn') : 'good';
        const spark = S.kind === 't2' ? `<svg class="spark" viewBox="0 0 58 22" preserveAspectRatio="none"><polygon id="sparkPoly" points="${sparkPath(S.hist, 58, 22)}" fill="rgba(95,216,255,.18)" stroke="rgba(95,216,255,.7)" stroke-width="1"/></svg>` : '';
        metrics += tile('供电', `${p.supply}<small>/ ${p.draw} W</small>`, `×${Math.round(p.ratio * 100)}%`, p.ratio, pwCls);
        metrics += tile('FE 储能', `${fmt(S.fe)}<small>/ ${fmt(S.feCap)}</small>`, '', S.fe / S.feCap, '', spark);
        metrics += tile('温度', `${Math.round(S.temp)}<small>/ ${S.heatCap} °C</small>`, '', heatR, heatCls);
        metrics += tile('CPU 负载', `${Math.round(S.load)}<small>%</small>`, '', S.load / 100, S.load > 90 ? 'warn' : '');
        const y = S.units.filter(u => u.life > 0 && u.life < 30).length;
        const r = S.units.filter(u => u.life <= 0).length;
        foot = `<span>卡槽 <b>${S.cards}</b> 空白 · <b>${S.spent}</b> 废卡</span><span class="rm">${ic('i-wrench')} 维护 <span class="dot ${y ? 'y' : ''}" style="${y ? '' : 'opacity:.3'}"></span><b>${y}</b> <span class="dot ${r ? 'r' : ''}" style="${r ? '' : 'opacity:.3'}"></span><b>${r}</b></span>`;
      } else {
        metrics += tile('FE 储能', `${fmt(S.fe)}<small>/ ${fmt(S.feCap)}</small>`, '', S.fe / S.feCap, '');
        metrics += tile('温度', `${Math.round(S.temp)}<small>/ ${S.heatCap} °C</small>`, '', heatR, heatCls);
        metrics += tile('CPU 负载', `${Math.round(S.load)}<small>%</small>`, '', S.load / 100, S.load > 90 ? 'warn' : '');
        metrics += tile('空白卡', `${S.cards}<small>张</small>`, '', S.cards / 64, 'good');
        const y = S.units.filter(u => u.life > 0 && u.life < 30).length;
        const r = S.units.filter(u => u.life <= 0).length;
        foot = `<span>主机 <b>${hostStr(S)}</b> · 废卡 <b>${S.spent}</b></span><span class="rm">${ic('i-wrench')} 维护 <span class="dot ${y ? 'y' : ''}" style="${y ? '' : 'opacity:.3'}"></span><b>${y}</b> <span class="dot ${r ? 'r' : ''}" style="${r ? '' : 'opacity:.3'}"></span><b>${r}</b></span>`;
      }
    }
    return head + `<div class="metrics">${metrics}</div><div class="st-foot">${foot}</div>`;
  }
  function renderStatus(S) { statusEl.innerHTML = renderStatusHTML(S); }

  function renderQueue(S) {
    const cfg = MACHINES[S.kind];
    const head = S.queue[0] ? BY[S.queue[0]] : null;
    const fault = faultOf(S);
    const sp = speedOf(S);
    const pct = head ? Math.round(S.progress * 100) : 0;
    const rClass = fault && head ? ' paused' : (head ? '' : ' done');
    const rTxt = head ? `${pct}<small>%</small>` : '—';
    let sub = fault ? `<div class="qf">停机：${FAULT_TEXT[fault]}</div>`
      : (head ? `<div class="qk">运行中 · ×${sp.speed.toFixed(2)}</div>` : `<div class="qc">待机</div>`);
    let slots = '';
    for (let i = 0; i < cfg.slots; i++) {
      const id = S.queue[i];
      if (id) {
        const n = BY[id];
        const isHead = i === 0;
        const cls = 'slot' + (isHead ? ' head' : ' queued') + (isHead && fault ? ' paused' : '') + (id === S.selected ? ' sel' : '');
        const w = isHead ? (S.progress * 100).toFixed(1) : 0;
        slots += `<div class="${cls}" data-sel="${id}" ${S.kind === 'desk' ? 'style="flex:0 0 300px"' : ''}>
          <div class="sh"><b>${String(i + 1).padStart(2, '0')}</b>${isHead ? (fault ? '停机' : '进行中') : '等待'}</div>
          <div class="st">${esc(n.title)}</div>
          <div class="sb"><i style="width:${w}%"></i></div>
          ${(!isHead) ? `<span class="x" data-deq="${id}" title="移出">${ic('i-x')}</span>` : ''}
        </div>`;
      } else {
        slots += `<div class="slot empty">空槽</div>`;
      }
    }
    qbar.innerHTML = `
      <div class="q-sum">
        <div class="ring ${rClass}">
          <svg viewBox="0 0 50 50"><circle class="rc" cx="25" cy="25" r="22"/><circle class="rv" cx="25" cy="25" r="22" style="stroke-dashoffset:${(138.23 * (1 - (head ? S.progress : 0))).toFixed(1)}"/></svg>
          <div class="rt">${rTxt}</div>
        </div>
        <div class="q-meta">
          <div class="qt">研究队列</div>
          <div class="qc">${S.queue.length} / ${cfg.slots} 槽</div>
          ${sub}
        </div>
      </div>
      <div class="q-slots">${slots}</div>`;
  }

  function syncScenarioOptions() {
    const S = cur();
    const opts = SCENARIOS.filter(sc => sc.m.includes(S.kind));
    scenarioSel.innerHTML = opts.map(sc => `<option value="${sc.id}" ${(sc.v6 && S.scenario === 'oldfixed') ? 'disabled' : ''}>${sc.label}</option>`).join('');
    scenarioSel.value = S.scenario;
  }
  function syncMTabs() {
    mtabs.innerHTML = M_ORDER.map(k => {
      const c = MACHINES[k];
      return `<button class="mtab${k === ui.machine ? ' on' : ''}" data-machine="${k}">${ic(c.icon)}${c.name}</button>`;
    }).join('');
  }
  function syncPlayBtn() {
    playBtn.innerHTML = ic(ui.playing ? 'i-pause' : 'i-play');
    playBtn.classList.toggle('on', ui.playing);
    playBtn.title = ui.playing ? '暂停推进' : '继续推进';
  }

  function render() {
    const S = cur();
    const cfg = MACHINES[S.kind];
    stage.className = cfg.theme;
    syncMTabs();
    syncScenarioOptions();
    renderTop(S);
    renderCanvasHead();
    renderNodes(S);
    renderEdges(S);
    renderMinimap(S);
    renderDetail(S);
    renderStatus(S);
    renderQueue(S);
    renderModal();
    updateStageHeads();
    applyView();
    renderZoomVal();
  }

  // ── 轻量实时刷新（进度 / 数值）────────────────────────────────────────────
  function renderLive() {
    const S = cur();
    if (!S) return;
    const headId = S.queue[0];
    const fault = faultOf(S);
    if (headId) {
      const el = nodeEls[headId];
      if (el) {
        const bar = el.querySelector('.np i'); if (bar) bar.style.width = (S.progress * 100).toFixed(1) + '%';
        const pc = el.querySelector('.npc'); if (pc && pc.style.display !== 'none') pc.textContent = Math.round(S.progress * 100) + '%';
      }
    }
    if (S.selected && S.selected !== headId) {
      const el = nodeEls[S.selected];
      if (el && (el.classList.contains('doing') || el.classList.contains('paused'))) {
        const bar = el.querySelector('.np i'); if (bar) bar.style.width = (S.progress * 100).toFixed(1) + '%';
        const pc = el.querySelector('.npc'); if (pc) pc.textContent = Math.round(S.progress * 100) + '%';
      }
    }
    const rv = qbar.querySelector('.ring .rv');
    if (rv) rv.style.strokeDashoffset = (138.23 * (1 - (headId ? S.progress : 0))).toFixed(1);
    const rt = qbar.querySelector('.ring .rt');
    if (rt) rt.innerHTML = headId ? `${Math.round(S.progress * 100)}<small>%</small>` : '—';
    const hs = qbar.querySelector('.slot.head .sb i');
    if (hs) hs.style.width = (S.progress * 100).toFixed(1) + '%';
    const dprog = detail.querySelector('.btn .prog');
    const dpt = detail.querySelector('.btn .ptxt');
    if (dprog && S.selected === headId && !fault) {
      dprog.style.width = (S.progress * 100).toFixed(1) + '%';
      if (dpt) dpt.textContent = '研究中 ' + Math.round(S.progress * 100) + '%';
    }
    if (chipsEl) chipsEl.innerHTML = renderChips(S);
    statusEl.innerHTML = renderStatusHTML(S);
  }

  // ── 模拟推进 ───────────────────────────────────────────────────────────────
  function simulate(S, dt) {
    if (S.kind !== 'desk') {
      const cpu = hostOf(S)[0];
      const head = S.queue[0] ? BY[S.queue[0]] : null;
      const fault = faultOf(S);
      const running = head && !fault;
      let tTarget = 40, lTarget = 8;
      if (S.scenario === 'overheat') { tTarget = S.heatCap + 12; lTarget = 8; }
      else if (S.scenario === 'nopower' || S.scenario === 'unloaded' || S.scenario === 'unformed' || S.scenario === 'conflict' || S.scenario === 'missing' || S.scenario === 'cpufailed') { tTarget = 40; lTarget = 8; }
      else if (running) {
        tTarget = 40 + 6 * head.rank * (0.5 + cpu / 4);
        lTarget = Math.min(100, 30 + 12 * head.rank + 4 * (cpu - 1));
      }
      const k = Math.min(1, dt * 1.2);
      if (S.scenario !== 'overheat') S.temp += (tTarget - S.temp) * k;
      S.load += (lTarget - S.load) * k;
      if (S.power && S.scenario !== 'nopower' && S.fe < S.feCap) S.fe = Math.min(S.feCap, S.fe + 1200 * dt);
    }
    const head = S.queue[0] ? BY[S.queue[0]] : null;
    if (!head) return;
    const fault = faultOf(S);
    if (fault) return;
    if (!S.started) {
      if (S.cards < head.cost.cards) return;
      S.cards -= head.cost.cards;
      S.started = true;
    }
    const sp = speedOf(S).speed;
    if (sp <= 0) return;
    const total = Math.max(0.001, head.cost.seconds);
    const dp = dt * sp / total;
    S.progress = Math.min(1, S.progress + dp);
    if (S.kind !== 'desk' && head.cost.fe > 0) {
      S.fe = Math.max(0, S.fe - dp * head.cost.fe);
      if (S.kind === 't2') {
        S.hist.push(clamp(S.fe / S.feCap, 0, 1));
        if (S.hist.length > 26) S.hist.shift();
        const spPoly = statusEl.querySelector('#sparkPoly');
        if (spPoly) spPoly.setAttribute('points', sparkPath(S.hist, 58, 22));
      }
    }
    if (S.progress >= 1) completeHead(S, head);
  }
  function completeHead(S, head) {
    S.done.add(head.id);
    S.queue.shift();
    S.progress = 0;
    S.started = false;
    S.spent = Math.min(64, S.spent + head.cost.cards);
    toast('完成：' + head.title);
    render();
  }

  // ── 交互动作 ───────────────────────────────────────────────────────────────
  let toastTimer = [];
  function toast(msg, bad = false) {
    const d = document.createElement('div');
    d.textContent = msg;
    if (bad) d.className = 'bad';
    toastEl.appendChild(d);
    if (toastEl.children.length > 3) toastEl.firstChild.remove();
    setTimeout(() => { d.style.opacity = '0'; setTimeout(() => d.remove(), 300); }, 2200);
  }

  function selectNode(id) {
    const S = cur();
    if (!BY[id]) return;
    S.selected = id;
    renderNodes(S); renderEdges(S); renderDetail(S); renderQueue(S); renderMinimap(S);
  }
  function updateStageHeads() {
    worldBg.querySelectorAll('.stage-head').forEach(el => {
      el.classList.toggle('dim', ui.stage !== 'all' && el.dataset.stage !== ui.stage);
    });
  }
  function focusStage(st) {
    const S = cur();
    if (st === 'all') { centerOn(S.selected, Math.max(0.86, view.k)); return; }
    const sel = BY[S.selected];
    if (sel && sel._stage === st) { centerOn(sel.id, Math.max(0.86, view.k)); return; }
    const band = L.stageBands.find(b => b.stage === st);
    if (!band) return;
    const vw = viewport.clientWidth || 860, vh = viewport.clientHeight || 440;
    const k = clamp(Math.max(view.k, 0.8), 0.3, 1.8);
    const wx = L.worldW / 2;
    const wy = band.headerY + G.stageHead + 24;
    view.k = k;
    view.x = vw / 2 - wx * k;
    view.y = 64 - wy * k;
    applyView();
  }
  function setStage(st) {
    ui.stage = st;
    const S = cur();
    renderCanvasHead();
    renderNodes(S); renderEdges(S);
    updateStageHeads();
    focusStage(st);
    renderZoomVal();
  }
  function syncHeadAfterQueueChange(S, oldHead) {
    if (S.queue[0] !== oldHead) { S.progress = 0; S.started = false; }
    if (!S.queue.length) { S.progress = 0; S.started = false; }
  }
  function enqueue(S, id) {
    const cfg = MACHINES[S.kind];
    const n = BY[id];
    if (S.queue.includes(id)) return;
    if (S.queue.length >= cfg.slots) { toast('队列已满', true); return; }
    const oldHead = S.queue[0];
    S.queue.push(id);
    syncHeadAfterQueueChange(S, oldHead);
    toast('已加入队列：' + n.title);
    render();
  }
  function dequeue(S, id) {
    const i = S.queue.indexOf(id);
    if (i <= 0) { if (i === 0) toast('队首已扣卡', true); return; }
    const oldHead = S.queue[0];
    S.queue.splice(i, 1);
    syncHeadAfterQueueChange(S, oldHead);
    toast('已移出队列：' + BY[id].title);
    render();
  }
  function applyScenario(S, id) {
    if (!SCENARIOS.some(sc => sc.id === id && sc.m.includes(S.kind))) id = 'normal';
    S.scenario = id;
    const baseCards = S.kind === 'desk' ? 18 : (S.kind === 't1' ? 42 : 36);
    S.baseCards = baseCards;
    if (S.kind !== 'desk') {
      S.power = id !== 'nopower';
      S.fe = id === 'nopower' ? 0 : (S.kind === 't1' ? 21400 : 18400);
      S.temp = id === 'overheat' ? S.heatCap + 12 : (S.kind === 't1' ? 78 : 92);
      S.load = 8;
      S.units = makeUnits(S.kind, id === 'oldfixed');
      if (id === 'cpufailed') S.units.forEach(u => { u.life = 0; });
    }
    const head = BY[S.queue[0]];
    if (id === 'nocard') {
      S.cards = 0; S.started = false; S.progress = 0;
    } else if (S.queue.length) {
      S.started = true;
      S.cards = Math.max(0, baseCards - (head ? head.cost.cards : 0));
    } else {
      S.started = false; S.progress = 0; S.cards = baseCards;
    }
  }
  function fixQueueHead(S) {
    if (!S.queue.length) { S.progress = 0; S.started = false; }
  }
  function nodeAction(act) {
    const S = cur();
    const id = S.selected;
    if (!id || !BY[id] || id === D.meta.root) { toast('请选择非起点节点', true); return; }
    const oldHead = S.queue[0];
    const desc = descendants(id);
    if (act === 'ready') {
      for (const a of ancestors(id)) { S.done.add(a); S.locked.delete(a); }
      S.done.delete(id);
      S.locked.delete(id);
      for (const d of desc) { S.done.delete(d); S.locked.delete(d); }
      S.queue = S.queue.filter(x => x !== id && !desc.has(x));
    } else if (act === 'done') {
      for (const a of ancestors(id)) { S.done.add(a); S.locked.delete(a); }
      S.done.add(id);
      S.locked.delete(id);
      for (const d of desc) S.locked.delete(d);
      S.queue = S.queue.filter(x => x !== id);
    } else if (act === 'locked') {
      S.done.delete(id);
      S.locked.add(id);
      for (const d of desc) S.done.delete(d);
      S.queue = S.queue.filter(x => x !== id && !desc.has(x));
    } else if (act === 'doing') {
      for (const a of ancestors(id)) { S.done.add(a); S.locked.delete(a); }
      S.done.delete(id);
      S.locked.delete(id);
      for (const d of desc) S.done.delete(d);
      if (S.scenario === 'nocard' || S.scenario === 'nopower' || S.scenario === 'cpufailed') applyScenario(S, 'normal');
      const cfg = MACHINES[S.kind];
      S.queue = [id, ...S.queue.filter(x => x !== id && !desc.has(x))].slice(0, cfg.slots);
      S.progress = 0.18; S.started = true;
      S.cards = Math.max(S.cards, 0);
    }
    syncHeadAfterQueueChange(S, oldHead);
    fixQueueHead(S);
    if (act !== 'doing') { /* 保持队首：若队首被移除则重排 */ }
    if (S.queue.length && S.queue[0] !== oldHead) { S.progress = 0; S.started = false; }
    if (act === 'doing') { S.progress = 0.18; S.started = true; }
    const label = { ready: '可研', done: '已完成', locked: '锁定', doing: '研究中' }[act];
    toast(`${BY[id].title} → ${label}`);
    if (!ui.playing) { ui.playing = true; syncPlayBtn(); }
    render();
    centerOn(id, view.k);
  }

  // 维护弹层
  function renderModal() {
    if (!ui.modal) { modalBack.classList.remove('on'); return; }
    const S = cur();
    if (S.kind === 'desk') { ui.modal = false; modalBack.classList.remove('on'); return; }
    const isT2 = S.kind === 't2';
    const needKey = isT2 ? 'transistors' : 'kits';
    const needName = isT2 ? '电子管' : '保养套件';
    const qty = isT2 ? 4 : 1;
    const pageSize = 8;
    const pages = Math.max(1, Math.ceil(S.units.length / pageSize));
    ui.mpage = clamp(ui.mpage, 0, pages - 1);
    const rows = S.units.slice(ui.mpage * pageSize, ui.mpage * pageSize + pageSize).map((u, k) => {
      const gi = ui.mpage * pageSize + k;
      const light = u.life <= 0 ? 'r' : u.life < 30 ? 'y' : 'g';
      const cls = u.life <= 0 ? 'bad' : u.life < 30 ? 'warn' : 'good';
      const miss = inv[needKey] < qty;
      const can = u.life < 100 && !miss;
      return `<div class="m-row">
        <span class="idx">${String(gi + 1).padStart(2, '0')}</span>
        <div class="nm"><b>${esc(u.name)}</b><small>${esc(u.pos)} · ${esc(u.role)}</small></div>
        <div class="m-life"><div class="bar ${cls}"><i style="width:${u.life}%"></i></div><span>${Math.round(u.life)}%</span></div>
        <span><span class="dot ${light}"></span></span>
        <span class="need ${miss ? 'miss' : ''}">${needName} ×${qty}</span>
        <button class="rep" data-rep="${gi}" ${can ? '' : 'disabled'}>更换</button>
      </div>`;
    }).join('');
    const y = S.units.filter(u => u.life > 0 && u.life < 30).length;
    const r = S.units.filter(u => u.life <= 0).length;
    const canAll = S.units.some(u => u.life < 100) && inv[needKey] >= qty;
    modal.innerHTML = `
      <div class="m-head">
        ${ic('i-wrench')}
        <div><div class="m-title">计算柜维护</div><div class="m-sub">${MACHINES[S.kind].name} · ${isV6(S) ? 'v6 网络' : '旧固定模式'} · 黄 ${y} · 红 ${r}</div></div>
        <div class="m-inv">
          <span class="chip">${needName} <b>×${inv[needKey]}</b></span>
          <button class="tbtn icon" data-mclose="1" title="关闭">${ic('i-close')}</button>
        </div>
      </div>
      <div class="m-cols"><span>#</span><span>柜机 / 位置</span><span>寿命</span><span>灯</span><span>需求</span><span></span></div>
      <div class="m-list">${rows}</div>
      <div class="m-foot">
        <button class="mfootbtn" data-mp="-1" ${ui.mpage <= 0 ? 'disabled' : ''}>上一页</button>
        <span class="pg">${ui.mpage + 1} / ${pages} 页 · 共 ${S.units.length} 单元</span>
        <button class="mfootbtn" data-mp="1" ${ui.mpage >= pages - 1 ? 'disabled' : ''}>下一页</button>
        <span class="sp"></span>
        <button class="mfootbtn pri" data-repall="1" ${canAll ? '' : 'disabled'}>全部更换</button>
      </div>`;
    modalBack.classList.add('on');
  }
  function repairUnit(S, gi) {
    const u = S.units[gi];
    if (!u) return;
    const isT2 = S.kind === 't2';
    const needKey = isT2 ? 'transistors' : 'kits';
    const qty = isT2 ? 4 : 1;
    if (u.life >= 100) return;
    if (inv[needKey] < qty) { toast('材料不足', true); return; }
    inv[needKey] -= qty;
    u.life = 100;
    if (S.scenario === 'cpufailed' && S.units.every(x => x.life > 0)) S.scenario = 'normal';
    toast('已更换：' + u.name);
    render(); renderModal();
  }
  function repairAll(S) {
    const isT2 = S.kind === 't2';
    const needKey = isT2 ? 'transistors' : 'kits';
    const qty = isT2 ? 4 : 1;
    let n = 0;
    for (const u of S.units) {
      if (u.life >= 100) continue;
      if (inv[needKey] < qty) break;
      inv[needKey] -= qty; u.life = 100; n++;
    }
    if (!n) { toast('无可更换', true); return; }
    if (S.scenario === 'cpufailed' && S.units.every(x => x.life > 0)) S.scenario = 'normal';
    toast(`已更换 ${n} 台`);
    render(); renderModal();
  }

  // ── 事件绑定 ───────────────────────────────────────────────────────────────
  nodesEl.addEventListener('click', e => {
    const el = e.target.closest('.node');
    if (el) selectNode(el.dataset.id);
  });
  viewport.addEventListener('pointerdown', e => {
    if (e.target.closest('.node, .minimap, .toast')) return;
    if (e.button !== 0) return;
    const sx = e.clientX, sy = e.clientY, ox = view.x, oy = view.y;
    viewport.classList.add('dragging');
    viewport.setPointerCapture(e.pointerId);
    const onMove = ev => {
      view.x = ox + (ev.clientX - sx); view.y = oy + (ev.clientY - sy); applyView();
    };
    const onUp = ev => {
      viewport.classList.remove('dragging');
      viewport.removeEventListener('pointermove', onMove);
      viewport.removeEventListener('pointerup', onUp);
      viewport.removeEventListener('pointercancel', onUp);
      try { viewport.releasePointerCapture(ev.pointerId); } catch (_) { /* noop */ }
    };
    viewport.addEventListener('pointermove', onMove);
    viewport.addEventListener('pointerup', onUp);
    viewport.addEventListener('pointercancel', onUp);
  });
  viewport.addEventListener('wheel', e => {
    e.preventDefault();
    const r = viewport.getBoundingClientRect();
    zoomAt(e.clientX - r.left, e.clientY - r.top, Math.exp(-e.deltaY * 0.0012));
    renderZoomVal();
  }, { passive: false });
  viewport.addEventListener('dblclick', e => {
    const el = e.target.closest('.node');
    if (el) centerOn(el.dataset.id, Math.max(view.k, 0.86));
  });
  canvasHead.addEventListener('click', e => {
    const tb = e.target.closest('[data-stage]');
    if (tb) { setStage(tb.dataset.stage); return; }
    const zb = e.target.closest('[data-z]');
    if (!zb) return;
    const z = zb.dataset.z;
    const cx = viewport.clientWidth / 2, cy = viewport.clientHeight / 2;
    if (z === 'in') { zoomAt(cx, cy, 1.2); renderZoomVal(); }
    else if (z === 'out') { zoomAt(cx, cy, 1 / 1.2); renderZoomVal(); }
    else if (z === 'fit') { fitAll(); renderZoomVal(); }
    else if (z === 'focus') { centerOn(cur().selected, Math.max(0.86, view.k)); renderZoomVal(); }
  });
  detail.addEventListener('click', e => {
    const S = cur();
    const pre = e.target.closest('[data-pre]');
    if (pre) { selectNode(pre.dataset.pre); centerOn(pre.dataset.pre, view.k); return; }
    if (e.target.closest('[data-recipes]')) { ui.recipesOpen = !ui.recipesOpen; renderDetail(S); return; }
    const act = e.target.closest('[data-act]');
    if (act) {
      if (act.dataset.act === 'enqueue') enqueue(S, S.selected);
      else if (act.dataset.act === 'dequeue') dequeue(S, S.selected);
    }
  });
  qbar.addEventListener('click', e => {
    const S = cur();
    const x = e.target.closest('[data-deq]');
    if (x) { e.stopPropagation(); dequeue(S, x.dataset.deq); return; }
    const sl = e.target.closest('[data-sel]');
    if (sl) { selectNode(sl.dataset.sel); centerOn(sl.dataset.sel, view.k); }
  });
  topbar.addEventListener('click', e => {
    if (e.target.closest('#maintBtn')) { ui.modal = true; ui.mpage = 0; renderModal(); return; }
    if (e.target.closest('#closeBtn')) toast('预览 · 界面关闭');
  });
  minimap.addEventListener('click', e => {
    const r = minimap.getBoundingClientRect();
    const mx = e.clientX - r.left, my = e.clientY - r.top;
    const s = Math.min(r.width / L.worldW, r.height / L.worldH);
    const ox = (r.width - L.worldW * s) / 2, oy = (r.height - L.worldH * s) / 2;
    const wx = (mx - ox) / s, wy = (my - oy) / s;
    view.x = viewport.clientWidth / 2 - wx * view.k;
    view.y = viewport.clientHeight / 2 - wy * view.k;
    applyView();
  });
  modalBack.addEventListener('click', e => {
    if (e.target === modalBack || e.target.closest('[data-mclose]')) { ui.modal = false; renderModal(); return; }
    const S = cur();
    const mp = e.target.closest('[data-mp]');
    if (mp) { ui.mpage += Number(mp.dataset.mp); renderModal(); return; }
    const rep = e.target.closest('[data-rep]');
    if (rep) { repairUnit(S, Number(rep.dataset.rep)); return; }
    if (e.target.closest('[data-repall]')) repairAll(S);
  });
  mtabs.addEventListener('click', e => {
    const b = e.target.closest('[data-machine]');
    if (!b) return;
    ui.machine = b.dataset.machine;
    ui.modal = false; ui.mpage = 0;
    activateLayout(ui.machine);
    if (ui.stage !== 'all' && !L.stageBands.some(sb => sb.stage === ui.stage)) ui.stage = 'all';
    buildWorld();
    render();
    const S = cur();
    if (ui.stage !== 'all') focusStage(ui.stage); else centerOn(S.selected, 0.86);
    renderZoomVal();
  });
  scenarioSel.addEventListener('change', () => {
    const S = cur();
    applyScenario(S, scenarioSel.value);
    ui.modal = false;
    render();
  });
  playBtn.addEventListener('click', () => { ui.playing = !ui.playing; syncPlayBtn(); });
  resetBtn.addEventListener('click', () => {
    const k = ui.machine;
    inv.transistors = 24; inv.kits = 3;
    states[k] = makeState(k);
    ui.modal = false; ui.stage = 'all'; ui.playing = true; ui.recipesOpen = false;
    syncPlayBtn();
    render();
    centerOn(states[k].selected, 0.86);
    renderZoomVal();
    toast('已重置');
  });
  document.querySelectorAll('#chrome [data-nact]').forEach(b => {
    b.addEventListener('click', () => nodeAction(b.dataset.nact));
  });

  // ── 主循环 ─────────────────────────────────────────────────────────────────
  let last = 0, acc = 0;
  function frame(ts) {
    const dt = Math.min(0.1, (ts - last) / 1000 || 0);
    last = ts;
    if (ui.playing && !ui.modal) {
      simulate(cur(), dt);
      acc += dt;
      if (acc >= 0.12) { acc = 0; renderLive(); }
    }
    requestAnimationFrame(frame);
  }

  // ── 启动（支持 ?machine=t1&scenario=conflict&node=xxx&stage=P2&fit=1&modal=1）──
  const qp = new URLSearchParams(location.search);
  if (qp.get('machine') && MACHINES[qp.get('machine')]) ui.machine = qp.get('machine');
  activateLayout(ui.machine);
  if (qp.get('scenario')) applyScenario(cur(), qp.get('scenario'));
  if (qp.get('node') && L.ids.has(qp.get('node'))) cur().selected = qp.get('node');
  if (qp.get('stage') && (qp.get('stage') === 'all' || L.stageBands.some(b => b.stage === qp.get('stage')))) ui.stage = qp.get('stage');
  if (qp.get('modal') === '1') { ui.modal = true; ui.mpage = 0; }
  buildWorld();
  syncPlayBtn();
  render();
  const qz = parseFloat(qp.get('zoom'));
  requestAnimationFrame(() => {
    if (qp.get('fit') === '1') fitAll();
    else if (ui.stage !== 'all') focusStage(ui.stage);
    else centerOn(cur().selected, (qz >= 0.06 && qz <= 1.8) ? qz : 0.86);
    renderZoomVal();
  });
  requestAnimationFrame(frame);
  window.addEventListener('resize', () => { applyView(); });
})();
