/* 机械动力：工法 · 木质研究桌（第三版 · 朴素工作台）预览 —— 交互脚本（主题 / 拍板按钮 / 贴图放大 / Three.js 3D 场景） */
(function () {
  'use strict';
  var D = window.__DESK_DATA__ || { tex: {}, forms: {}, palette: {} };
  function $(id) { return document.getElementById(id); }

  // ── 主题 ──────────────────────────────────────────────────────────────────
  var root = document.documentElement;
  try { var t0 = localStorage.getItem('uo.preview.theme'); if (t0) root.dataset.theme = t0; } catch (e) {}
  var tg = $('themeToggle');
  if (tg) tg.addEventListener('click', function () {
    var n = (root.dataset.theme === 'light') ? 'dark' : 'light';
    root.dataset.theme = n;
    try { localStorage.setItem('uo.preview.theme', n); } catch (e) {}
  });

  // ── 贴图大图（把 data-tex 的 img 填上 PNG data URL） ────────────────────────
  Array.prototype.forEach.call(document.querySelectorAll('img[data-tex]'), function (img) {
    var n = img.getAttribute('data-tex');
    if (D.tex[n] && D.tex[n].png) img.src = D.tex[n].png;
  });
  document.addEventListener('click', function (ev) {
    var card = ev.target.closest ? ev.target.closest('.texcard') : null;
    if (card && !ev.target.closest('.texcard a')) card.classList.toggle('big');
  });
  var gridBtn = $('texGridBtn');
  if (gridBtn) gridBtn.addEventListener('click', function () {
    var sheet = $('texSheet');
    if (!sheet) return;
    var on = sheet.classList.toggle('grid');
    gridBtn.classList.toggle('on', on);
    gridBtn.textContent = on ? '像素网格：开' : '像素网格：关';
  });

  // ── 待拍板按钮（本机浏览器记忆；与前期方案页同一套交互） ────────────────────
  var KEY = 'uo.preview.desk.decisions.20261228';
  var state = {};
  try { state = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { state = {}; }
  function renderDecisions() {
    var parts = [];
    Object.keys(state).sort(function (a, b) { return parseInt(a.slice(1), 10) - parseInt(b.slice(1), 10); })
      .forEach(function (q) { parts.push(q + '=' + state[q]); });
    var el = $('vtext');
    if (el) el.textContent = parts.join('、') || '（还没选；点上面的选项，或直接回：Q1=B、Q2=A）';
    Array.prototype.forEach.call(document.querySelectorAll('.opt'), function (b) {
      var on = state[b.getAttribute('data-q')] === b.getAttribute('data-v');
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {}
  }
  Array.prototype.forEach.call(document.querySelectorAll('.opt'), function (b) {
    b.addEventListener('click', function () {
      var q = b.getAttribute('data-q'), v = b.getAttribute('data-v');
      if (state[q] === v) { delete state[q]; } else { state[q] = v; }
      renderDecisions();
    });
  });
  var cp = $('vcopy');
  if (cp) cp.addEventListener('click', function () {
    var el = $('vtext'); var s = el ? el.textContent : '';
    if (!s || s.indexOf('还没选') >= 0) return;
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(s);
      else {
        var ta = document.createElement('textarea'); ta.value = s; document.body.appendChild(ta);
        ta.select(); document.execCommand('copy'); document.body.removeChild(ta);
      }
      cp.textContent = '已复制'; setTimeout(function () { cp.textContent = '复制答案'; }, 1200);
    } catch (e) {}
  });
  var cl = $('vclear');
  if (cl) cl.addEventListener('click', function () { state = {}; renderDecisions(); });
  renderDecisions();

  // ── 3D 场景 ────────────────────────────────────────────────────────────────
  var canvas = $('gl');
  if (!canvas) return;
  if (!window.THREE) {
    var nt0 = $('stageNote'); if (nt0) nt0.textContent = 'Three.js 未加载（three.min.js 内嵌失败）';
    canvas.style.display = 'none';
    return;
  }
  var T = window.THREE;

  var FACE_ORDER = ['east', 'west', 'up', 'down', 'south', 'north'];   // BoxGeometry 材质组顺序
  var VIEWS = {
    persp:  { az: Math.PI - 0.72, el: 0.50, dist: 4.9, tx: 0, ty: 0.36, tz: 0 },
    top:    { az: Math.PI,        el: 1.30, dist: 7.0, tx: 0, ty: 0.20, tz: 0 },
    front:  { az: Math.PI,        el: 0.14, dist: 5.0, tx: 0, ty: 0.36, tz: 0 },
    side:   { az: Math.PI - 1.57, el: 0.16, dist: 5.0, tx: 0, ty: 0.36, tz: 0 },
    back:   { az: 0,              el: 0.17, dist: 5.0, tx: 0, ty: 0.36, tz: 0 },
    bottom: { az: Math.PI - 0.62, el: -0.78, dist: 4.2, tx: 0, ty: 0.50, tz: 0 },
    topdetail:   { az: Math.PI,        el: 1.18, dist: 2.45, tx: 0, ty: 0.78, tz: 0 },
    frontdetail: { az: Math.PI,        el: 0.16, dist: 2.75, tx: 0, ty: 0.50, tz: -0.35 },
    sidedetail:  { az: Math.PI - 1.57, el: 0.18, dist: 2.75, tx: 0.35, ty: 0.50, tz: 0 }
  };
  var S = { form: 'A', view: 'persp', scene: 'diorama', rot: false,
            az: VIEWS.persp.az, el: VIEWS.persp.el, dist: VIEWS.persp.dist,
            tx: 0, ty: 0.34, tz: 0 };

  var renderer, scene, camera, texes = {}, mats = {}, deskGroup, dioramaGroup;

  function loadTextures(cb) {
    var names = Object.keys(D.tex), pending = names.length, out = {};
    if (!pending) { cb(out); return; }
    names.forEach(function (n) {
      var img = new Image();
      img.onload = function () {
        var t = new T.Texture(img);
        t.magFilter = T.NearestFilter;
        t.minFilter = T.NearestFilter;
        t.generateMipmaps = false;
        t.encoding = T.sRGBEncoding;
        t.needsUpdate = true;
        out[n] = t;
        if (--pending === 0) cb(out);
      };
      img.onerror = function () { if (--pending === 0) cb(out); };
      img.src = D.tex[n].png;
    });
  }

  function mat(name) {
    if (mats[name]) return mats[name];
    var t = texes[name] || texes.bench_top || texes[Object.keys(texes)[0]];
    var m = new T.MeshLambertMaterial({ map: t });
    mats[name] = m;
    return m;
  }

  function buildElement(e) {
    var b = e.box;
    var w = (b[3] - b[0]) / 16, h = (b[4] - b[1]) / 16, d = (b[5] - b[2]) / 16;
    var geo = new T.BoxGeometry(w, h, d);
    var mlist = [], uvs = geo.attributes.uv;
    for (var fi = 0; fi < 6; fi++) {
      var f = e.faces[FACE_ORDER[fi]] || e.faces.up || [Object.keys(texes)[0], 0, 0, 16, 16];
      mlist.push(mat(f[0]));
      var u0 = f[1] / 16, v0 = f[2] / 16, u1 = f[3] / 16, v1 = f[4] / 16;
      var base = fi * 4;
      uvs.setXY(base + 0, u0, 1 - v0);
      uvs.setXY(base + 1, u1, 1 - v0);
      uvs.setXY(base + 2, u0, 1 - v1);
      uvs.setXY(base + 3, u1, 1 - v1);
    }
    uvs.needsUpdate = true;
    var mesh = new T.Mesh(geo, mlist);
    mesh.position.set((b[0] + b[3]) / 32, (b[1] + b[4]) / 32, (b[2] + b[5]) / 32);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    return mesh;
  }

  function solidBox(w, h, d, top, side, bottom, side2) {
    var g = new T.BoxGeometry(w, h, d);
    var mSide = mat(side), mTop = mat(top), mBot = mat(bottom), mSide2 = mat(side2 || side);
    var mesh = new T.Mesh(g, [mSide, mSide, mTop, mBot, mSide2, mSide2]);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    return mesh;
  }

  function buildDesk(form) {
    var g = new T.Group();
    var els = D.forms[form] || [];
    els.forEach(function (e) { g.add(buildElement(e)); });
    g.position.set(-0.5, 0, -0.5);     // 让台面中心落在原点（正面 = -z）
    return g;
  }

  function buildDiorama() {
    var g = new T.Group();
    // 顶层（y -1..0）：外圈草方块 + 内圈工坊木地板
    for (var ix = -3; ix <= 3; ix++) {
      for (var iz = -2; iz <= 2; iz++) {
        var ring = (ix === -3 || ix === 3 || iz === -2 || iz === 2);
        var m = ring ? solidBox(1, 1, 1, 'g_grass', 'g_dirt', 'g_dirt')
                     : solidBox(1, 1, 1, 'g_planks', 'g_planks', 'g_dirt');
        m.position.set(ix, -0.5, iz);
        g.add(m);
      }
    }
    // 底层（y -2..-1）：泥土
    for (var jx = -3; jx <= 3; jx++) {
      for (var jz = -2; jz <= 2; jz++) {
        var d = solidBox(1, 1, 1, 'g_dirt', 'g_dirt', 'g_dirt');
        d.position.set(jx, -1.5, jz);
        g.add(d);
      }
    }
    return g;
  }

  function init() {
    var W = canvas.clientWidth || 800, H = canvas.clientHeight || 520;
    renderer = new T.WebGLRenderer({ canvas: canvas, antialias: true, alpha: false, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(W, H, false);
    renderer.outputEncoding = T.sRGBEncoding;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = T.PCFSoftShadowMap;

    scene = new T.Scene();
    var bg = document.createElement('canvas'); bg.width = 2; bg.height = 256;
    var g2 = bg.getContext('2d');
    var grd = g2.createLinearGradient(0, 0, 0, 256);
    grd.addColorStop(0, '#243447'); grd.addColorStop(0.55, '#17222f'); grd.addColorStop(1, '#0e151d');
    g2.fillStyle = grd; g2.fillRect(0, 0, 2, 256);
    var bgTex = new T.CanvasTexture(bg);
    bgTex.encoding = T.sRGBEncoding;
    scene.background = bgTex;
    scene.fog = new T.Fog(0x17222f, 12, 26);

    camera = new T.PerspectiveCamera(38, W / H, 0.05, 80);

    scene.add(new T.HemisphereLight(0xe4edf8, 0x6a5a48, 0.78));
    var sun = new T.DirectionalLight(0xfff3dd, 0.85);
    sun.position.set(-3.6, 6.5, -4.6);
    sun.castShadow = true;
    sun.shadow.mapSize.set(1024, 1024);
    sun.shadow.camera.left = -4.5; sun.shadow.camera.right = 4.5;
    sun.shadow.camera.top = 4.5; sun.shadow.camera.bottom = -4.5;
    sun.shadow.camera.near = 0.5; sun.shadow.camera.far = 18;
    sun.shadow.bias = -0.0006;
    scene.add(sun); scene.add(sun.target);
    var fill = new T.DirectionalLight(0xa8c8e8, 0.38);
    fill.position.set(4.5, 2.4, 4.2);
    scene.add(fill);

    dioramaGroup = buildDiorama();
    scene.add(dioramaGroup);
    setForm(S.form);
    bindStageControls();
    window.addEventListener('resize', onResize);
    applyVisibility();
    animate();
    window.__ready = true;
    window.__desk = { S: S, setForm: setForm, setView: setView, applyVisibility: applyVisibility,
                      getScene: function () { return scene; }, getDesk: function () { return deskGroup; },
                      getDiorama: function () { return dioramaGroup; },
                      getTexCount: function () { return Object.keys(texes).length; } };
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  function setForm(f) {
    if (!D.forms[f]) f = 'A';
    S.form = f;
    if (deskGroup) { scene.remove(deskGroup); deskGroup = null; }
    deskGroup = buildDesk(f);
    scene.add(deskGroup);
    Array.prototype.forEach.call(document.querySelectorAll('#formSeg button'), function (b) {
      b.classList.toggle('on', b.getAttribute('data-form') === f);
    });
    var fd = D.formMeta && D.formMeta[f];
    var box = $('formDesc');
    if (box && fd) {
      box.innerHTML = '<b>' + esc(fd.name) + '</b><br>' + esc(fd.desc) +
        '<div class="form-meta">' + esc(fd.tag) + ' · ' + esc(fd.audit) + '</div>';
    }
  }

  function setView(v) {
    if (!VIEWS[v]) v = 'persp';
    S.view = v;
    var p = VIEWS[v];
    S.az = p.az; S.el = p.el; S.dist = p.dist; S.tx = p.tx; S.ty = p.ty; S.tz = p.tz;
    Array.prototype.forEach.call(document.querySelectorAll('#viewSeg button, #viewSeg2 button'), function (b) {
      b.classList.toggle('on', b.getAttribute('data-view') === v);
    });
    applyVisibility();
  }

  function applyVisibility() {
    var bottom = (S.view === 'bottom');
    var flat = ['topdetail', 'frontdetail', 'sidedetail'].indexOf(S.view) >= 0;
    if (dioramaGroup) dioramaGroup.visible = (S.scene === 'diorama') && !bottom && !flat;
    if (scene) scene.fog = (S.scene === 'diorama' && !bottom && !flat) ? new T.Fog(0x17222f, 12, 26) : null;
    Array.prototype.forEach.call(document.querySelectorAll('#sceneSeg button'), function (b) {
      b.classList.toggle('on', b.getAttribute('data-scene') === S.scene);
    });
    var rt = $('chkRot'); if (rt) rt.checked = !!S.rot;
    var nt = $('stageNote');
    if (nt) {
      var bits = [];
      if (bottom) bits.push('底面视角（已隐藏地面，看底板与腿根）');
      else if (flat) bits.push('特写（已隐藏地面，右键拖动旋转 / 滚轮缩放）');
      else bits.push(S.scene === 'diorama' ? '工坊场景（木地板 + 草皮；左键拖动旋转 / 滚轮缩放 / 双击回透视）' : '展台（纯色背景；左键拖动旋转 / 滚轮缩放）');
      if (D.formMeta && D.formMeta[S.form]) bits.push(D.formMeta[S.form].short);
      nt.textContent = bits.join(' · ');
    }
  }

  function bindStageControls() {
    Array.prototype.forEach.call(document.querySelectorAll('#formSeg button'), function (b) {
      b.addEventListener('click', function () { setForm(b.getAttribute('data-form')); });
    });
    Array.prototype.forEach.call(document.querySelectorAll('#viewSeg button, #viewSeg2 button'), function (b) {
      b.addEventListener('click', function () { setView(b.getAttribute('data-view')); });
    });
    Array.prototype.forEach.call(document.querySelectorAll('#sceneSeg button'), function (b) {
      b.addEventListener('click', function () { S.scene = b.getAttribute('data-scene'); applyVisibility(); });
    });
    var rt = $('chkRot');
    if (rt) rt.addEventListener('change', function () { S.rot = rt.checked; applyVisibility(); });

    var dragging = false, lx = 0, ly = 0;
    canvas.addEventListener('pointerdown', function (ev) {
      dragging = true; lx = ev.clientX; ly = ev.clientY;
      if (canvas.setPointerCapture) { try { canvas.setPointerCapture(ev.pointerId); } catch (e) {} }
      canvas.classList.add('drag');
    });
    canvas.addEventListener('pointermove', function (ev) {
      if (!dragging) return;
      var dx = ev.clientX - lx, dy = ev.clientY - ly;
      lx = ev.clientX; ly = ev.clientY;
      S.az -= dx * 0.0078;
      S.el = Math.max(-1.15, Math.min(1.45, S.el + dy * 0.0078));
    });
    function up(ev) {
      dragging = false; canvas.classList.remove('drag');
      if (canvas.releasePointerCapture && ev.pointerId != null) { try { canvas.releasePointerCapture(ev.pointerId); } catch (e) {} }
    }
    canvas.addEventListener('pointerup', up);
    canvas.addEventListener('pointercancel', up);
    canvas.addEventListener('wheel', function (ev) {
      ev.preventDefault();
      S.dist = Math.max(1.2, Math.min(8.5, S.dist * Math.exp(ev.deltaY * 0.0009)));
    }, { passive: false });
    canvas.addEventListener('dblclick', function () { setView('persp'); });
  }

  function onResize() {
    if (!renderer) return;
    var W = canvas.clientWidth || 800, H = canvas.clientHeight || 520;
    renderer.setSize(W, H, false);
    camera.aspect = W / H;
    camera.updateProjectionMatrix();
  }

  var lastT = 0;
  function animate(ts) {
    requestAnimationFrame(animate);
    var now = ts || 0;
    var dt = lastT ? Math.min(0.05, (now - lastT) / 1000) : 0;
    lastT = now;
    if (S.rot) S.az += dt * 0.45;
    var ce = Math.cos(S.el), se = Math.sin(S.el);
    camera.position.set(S.tx + S.dist * ce * Math.sin(S.az), S.ty + S.dist * se, S.tz + S.dist * ce * Math.cos(S.az));
    camera.lookAt(S.tx, S.ty, S.tz);
    renderer.render(scene, camera);
  }

  // URL 参数（本地截图 / 复查用）：?form=B&view=persp&scene=diorama&rot=0&az=..&el=..&dist=..&tx=..&ty=..&tz=..
  function readQuery() {
    var q = {};
    try { q = new URLSearchParams(location.search); } catch (e) { return; }
    if (q.get('form') && D.forms[q.get('form')]) S.form = q.get('form');
    if (q.get('view') && VIEWS[q.get('view')]) S.view = q.get('view');
    if (q.get('scene')) S.scene = q.get('scene');
    if (q.get('rot') != null) S.rot = q.get('rot') === '1';
    var p = VIEWS[S.view];
    S.az = p.az; S.el = p.el; S.dist = p.dist; S.tx = p.tx; S.ty = p.ty; S.tz = p.tz;
    ['az', 'el', 'dist', 'tx', 'ty', 'tz'].forEach(function (k) {
      if (q.get(k) != null && q.get(k) !== '') { var v = parseFloat(q.get(k)); if (!isNaN(v)) S[k] = v; }
    });
  }

  readQuery();
  loadTextures(function (tx) {
    texes = tx;
    init();
  });
})();
