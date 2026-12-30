#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
芯片链 · HTML 3D 预览生成器（2026-11-21）
================================================

输出：预览/芯片链/index.html（自包含：三件 three.js + 全部贴图 base64 内嵌）。

展示口径（与 思路-芯片链.md 一致）：
  - 🔴 本轮 **0 新增方块**：显影 / 刻蚀 / 封装 三站全部复用
    「化学反应池 + Create 搅拌器 / 压床 / 加热器」；
  - 三站从左到右：显影（NaOH 溶液）→ 刻蚀（氯气 + 加热）→ 封装（压床 + 加热 + 金粒 + 黏土）；
  - 每站的输入 / 输出物品用物品贴图精灵表示；
  - 方块几何是 **示意盒子**（贴图盒子），不是最终模型 —— 因为没有新方块要建模。

跑法： cd 工具 && python gen_chip_chain_preview3d.py
"""

import base64
import io
import json
import os
import sys
import zipfile

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
MODEL_BLOCK = os.path.join(ASSETS, "models", "block")
OUT_DIR = os.path.join(ROOT, "预览", "芯片链")
OUT = os.path.join(OUT_DIR, "index.html")

CREATE_JAR = os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar")
MC_JAR = os.environ.get(
    "MC_CLIENT_JAR",
    os.path.join(os.path.expanduser("~"), ".gradle", "caches", "neoformruntime",
                 "artifacts", "minecraft_1.21.1_client.jar"),
)


def _b64_image(im):
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def tex_file(rel, crop=None):
    """读 assets/unit_operations 下的贴图。"""
    im = Image.open(os.path.join(ASSETS, rel)).convert("RGBA")
    if crop:
        im = im.crop(crop)
    return _b64_image(im)


def tex_zip(jar, name, crop=None):
    """从 jar 里读贴图。"""
    with zipfile.ZipFile(jar) as z:
        im = Image.open(io.BytesIO(z.read(name))).convert("RGBA")
    if crop:
        im = im.crop(crop)
    return _b64_image(im)


def build_textures():
    t = {
        # 本模组
        "pool": tex_file("textures/block/chemistry_pool.png"),
        "naoh": tex_file("textures/block/sodium_hydroxide_solution_still.png"),
        "chlorine": tex_file("textures/block/chlorine_still.png"),
        "exposed": tex_file("textures/item/exposed_wafer_10um.png"),
        "developed": tex_file("textures/item/developed_wafer_10um.png"),
        "etched": tex_file("textures/item/etched_wafer_10um.png"),
        "chip": tex_file("textures/item/chip_10um.png"),
        "coated": tex_file("textures/item/coated_wafer.png"),
        "mask_blank": tex_file("textures/item/mask_blank.png"),
    }
    # 四档 × 三族：后排 12 件逐一用本档贴图
    for key in ("10um", "6um", "3um", "1um"):
        t["developed_" + key] = tex_file("textures/item/developed_wafer_%s.png" % key)
        t["etched_" + key] = tex_file("textures/item/etched_wafer_%s.png" % key)
        t["chip_" + key] = tex_file("textures/item/chip_%s.png" % key)
    t.update({
        # Create
        "casing": tex_zip(CREATE_JAR, "assets/create/textures/block/andesite_casing.png"),
        "mixer_side": tex_zip(CREATE_JAR, "assets/create/textures/block/mixer_base_side.png"),
        "mixer_head": tex_zip(CREATE_JAR, "assets/create/textures/block/mixer_head.png"),
        "press_side": tex_zip(CREATE_JAR, "assets/create/textures/block/mechanical_press_side.png"),
        "press_top": tex_zip(CREATE_JAR, "assets/create/textures/block/mechanical_press_top.png"),
        "press_head": tex_zip(CREATE_JAR, "assets/create/textures/block/mechanical_press_head.png"),
        "blaze": tex_zip(CREATE_JAR, "assets/create/textures/block/blaze_active.png"),
        # 通用工位图集（64×64，4×4 tile）—— 直接交给 three.js 按模型 UV 取样
        "parts_atlas": tex_file("textures/block/process_station_parts.png"),
        # 轴 tile 单独裁出来给预览里的传动轴盒子用（实际游戏里由 BER 画 create:block/axis）
        "parts_shaft": tex_file("textures/block/process_station_parts.png", (0, 16, 16, 32)),
    })
    # 原版
    with zipfile.ZipFile(MC_JAR) as z:
        for key, name in (
                ("gold", "assets/minecraft/textures/item/gold_nugget.png"),
                ("clay", "assets/minecraft/textures/item/clay_ball.png")):
            t[key] = _b64_image(Image.open(io.BytesIO(z.read(name))).convert("RGBA"))
    return t


TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>机械动力：工法 · 芯片链通用工位 3D 预览</title>
<style>
  :root{
    --bg:#17161a; --panel:#201e24; --line:#322e39; --fg:#e8e3da;
    --dim:#9d978d; --acc:#f0b46a; --ok:#8fd6a0; --warn:#e0b48a;
  }
  *{box-sizing:border-box}
  html,body{height:100%}
  body{margin:0;background:var(--bg);color:var(--fg);
       font:14px/1.65 "Microsoft YaHei","Segoe UI",system-ui,sans-serif;
       display:flex;flex-direction:column}
  header{padding:18px 26px 10px;border-bottom:1px solid var(--line)}
  h1{margin:0 0 4px;font-size:20px;letter-spacing:.5px}
  .sub{color:var(--dim);font-size:13px}
  .sub b{color:var(--ok)}
  main{flex:1;display:flex;min-height:0}
  #stage{flex:1;position:relative;min-width:0}
  #stage canvas{display:block;width:100%;height:100%}
  aside{width:330px;flex:none;border-left:1px solid var(--line);background:var(--panel);
        padding:16px 18px;overflow:auto}
  aside h2{font-size:14px;color:var(--acc);margin:18px 0 8px;
           border-left:3px solid var(--acc);padding-left:9px}
  aside h2:first-child{margin-top:0}
  aside p{margin:6px 0;color:var(--dim);font-size:12.5px;line-height:1.7}
  code{color:var(--ok);background:#17161a;padding:1px 5px;border-radius:4px;
       font-family:Consolas,monospace;font-size:12px}
  .row{display:flex;gap:8px;align-items:flex-start;margin:7px 0;font-size:12.5px}
  .row .k{flex:none;width:52px;color:var(--acc);font-weight:700}
  .row .v{color:var(--dim)}
  .tag{display:inline-block;border:1px solid var(--line);border-radius:9px;
       padding:0 7px;font-size:11.5px;color:var(--dim);margin:2px 3px 0 0}
  .warn{border-left:3px solid var(--acc);background:#2c2118;border-radius:0 6px 6px 0;
        padding:8px 10px;margin:10px 0;color:#e2d5c2;font-size:12.5px}
  .bar{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0 4px}
  button{background:#2b2831;color:#d9d3c9;border:1px solid #413c49;border-radius:7px;
         padding:5px 11px;font:12.5px "Microsoft YaHei",sans-serif;cursor:pointer}
  button:hover{background:#38333f}
  button.on{background:var(--acc);border-color:var(--acc);color:#1a1712;font-weight:700}
  .legend{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}
  .legend span{border:1px solid var(--line);border-radius:9px;padding:1px 7px;
               font-size:11.5px;color:var(--dim)}
  footer{padding:8px 26px;color:#6f6a63;font-size:11.5px;border-top:1px solid var(--line)}
  @media (max-width:900px){
    main{flex-direction:column}
    aside{width:auto;border-left:none;border-top:1px solid var(--line);max-height:45vh}
    #stage{min-height:55vh}
  }
</style>
</head>
<body>
<header>
  <h1>芯片链 · 通用工位 3D 预览</h1>
  <div class="sub">已曝光的 Xμm 晶圆 → <b>显影</b> → <b>刻蚀</b> → <b>封装</b> → Xμm 芯片
    → <b>电子束直写</b>（芯片插槽）→ 掩模版
    · <b>4 个新增方块</b>：显影 / 封装 = 应力，刻蚀 / 直写 = FE；物品在传送带/置物台上经过时被处理</div>
</header>
<main>
  <div id="stage"></div>
  <aside>
    <h2>怎么读这张图</h2>
    <p>左键拖动旋转 · 滚轮缩放 · 右键平移。四站从左到右，箭头是物料流向。</p>
    <div class="bar">
      <button id="spin" class="on">自动旋转</button>
      <button data-focus="-7">① 显影</button>
      <button data-focus="0">② 刻蚀</button>
      <button data-focus="7">③ 封装</button>
      <button data-focus="14">④ 直写</button>
      <button id="overview">总览</button>
    </div>

    <h2>① 显影工位</h2>
    <div class="row"><span class="k">落点</span><span class="v">单方块工位 <code>develop_station</code></span></div>
    <div class="row"><span class="k">动力</span><span class="v">🔧 <b>应力</b>（旋转 / 搅拌）</span></div>
    <div class="row"><span class="k">输入</span><span class="v">已曝光的 Xμm 晶圆</span></div>
    <div class="row"><span class="k">耗材</span><span class="v">氢氧化钠溶液 250 mB（氯碱线既有）</span></div>
    <div class="row"><span class="k">产出</span><span class="v">显影后的 Xμm 晶圆</span></div>
    <p>现实正胶显影液就是碱性水溶液；工程已有 <code>sodium_hydroxide_solution</code>，不新增流体。</p>

    <h2>② 刻蚀工位</h2>
    <div class="row"><span class="k">落点</span><span class="v">单方块工位 <code>etch_station</code></span></div>
    <div class="row"><span class="k">动力</span><span class="v">⚡ <b>FE</b>（干法等离子 / 氯气）</span></div>
    <div class="row"><span class="k">输入</span><span class="v">显影后的 Xμm 晶圆</span></div>
    <div class="row"><span class="k">耗材</span><span class="v">氯气 250 mB（气体线既有）</span></div>
    <div class="row"><span class="k">产出</span><span class="v">刻蚀后的 Xμm 晶圆</span></div>
    <p>氯气是真实可用的硅刻蚀气体；应力 = 湿法搅拌，FE = 干法等离子。</p>

    <h2>③ 封装工位</h2>
    <div class="row"><span class="k">落点</span><span class="v">单方块工位 <code>package_station</code></span></div>
    <div class="row"><span class="k">动力</span><span class="v">🔧 <b>应力</b>（压合 / 塑封）</span></div>
    <div class="row"><span class="k">输入</span><span class="v">刻蚀后的 Xμm 晶圆</span></div>
    <div class="row"><span class="k">耗材</span><span class="v">金粒 ×1 + 黏土 ×1</span></div>
    <div class="row"><span class="k">产出</span><span class="v">Xμm 芯片</span></div>
    <p>金 = 引线键合；黏土 = 1970s 陶瓷封装。四档芯片都带 100 耐久，每块掩模版消耗 1（设计稿的 1%）。</p>

    <h2>④ 电子束直写站</h2>
    <div class="row"><span class="k">落点</span><span class="v">单方块工位 <code>mask_writer</code></span></div>
    <div class="row"><span class="k">动力</span><span class="v">⚡ <b>FE</b>（电子束）</span></div>
    <div class="row"><span class="k">输入</span><span class="v">掩模基板</span></div>
    <div class="row"><span class="k">插槽</span><span class="v">芯片档位决定可用制程</span></div>
    <div class="row"><span class="k">产出</span><span class="v">Xμm 掩模版</span></div>
    <p>芯片的第一个真实用途：空槽 / 10μm 芯片只能写 10μm；6μm 解锁 10/6；3μm 解锁 10/6/3；
      1μm 全部。每块掩模版消耗 1 点芯片耐久。</p>

    <h2>怎么接动力</h2>
    <div class="row"><span class="k">应力站</span><span class="v">🔧 <b>显影 / 封装</b>：机器左侧飞轮 + 4×4 传动轴（飞轮驱动卡盘/压头；可贴 <code>create:shaft</code> 或大/小齿轮）</span></div>
    <div class="row"><span class="k">FE 站</span><span class="v">⚡ <b>刻蚀 / 直写</b>：机器左侧齐平端子面板（创想附加连接器贴那一面）</span></div>
    <p>每站只有一种动力，端口也只留一种；FE 能力只在那一个面暴露（纯汇，只进不出）。</p>
    <p>预览把工位转了 180° 面向相机：飞轮/传动轴和 FE 端子都出现在你的右手边；工作口朝下，对着下面那条带上的物品。</p>

    <h2>序列合成</h2>
    <p>物品在 <b>Create 传送带 / 置物台</b>上经过工位时被处理（显影：曝光晶圆 → 显影晶圆；
      刻蚀：显影 → 刻蚀；封装：刻蚀 → 芯片；直写：掩模基板 → 掩模版）。
      工位仍保留手动塞料的独立加工作为兜底。</p>
    <p>真正的 <code>create:sequenced_assembly</code> 组件/JEI 序列页是下一步再评估的 B 形态。</p>

    <div class="warn"><b>为什么是四个独立单方块：</b>用户 2026-11-21 定案 ——
      生产链条用「通用部件」，每个工位 = 一个独立的单方块零件，各自接应力或 FE，
      工位之间用 Create 传送带串起来。三者共用同一套方块 / BE / 配方框架。</div>

    <h2>四档与物品族</h2>
    <div class="legend">
      <span>10μm</span><span>6μm</span><span>3μm</span><span>1μm</span>
    </div>
    <p>每档 3 件新物品：显影晶圆 / 刻蚀晶圆 / 芯片；后排地面上的 12 个精灵就是它们。
      档位在曝光那一步由掩模版定死，后三步不换档。</p>
  </aside>
</main>
<footer>四站按 <code>models/block/*.json</code> 的真实 elements + UV 渲染；数值口径见 思路-芯片链.md / StationBalance。</footer>

<script src="https://unpkg.com/three@0.128.0/build/three.min.js"></script>
<script src="https://unpkg.com/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
<script>
const TEX = __TEX__;
const MODELS = __MODELS__;

const stage = document.getElementById('stage');
const renderer = new THREE.WebGLRenderer({antialias:true});
renderer.outputEncoding = THREE.sRGBEncoding;   // r128 默认线性输出会把贴图压暗
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(stage.clientWidth, stage.clientHeight);
renderer.shadowMap.enabled = true;
stage.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x141414);

const camera = new THREE.PerspectiveCamera(46, stage.clientWidth / stage.clientHeight, 0.1, 200);
camera.position.set(18, 14, 23);

const controls = new THREE.OrbitControls(camera, renderer.domElement);
controls.target.set(3, 2.0, 1.5);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.autoRotate = true;
controls.autoRotateSpeed = 0.18;
controls.maxPolarAngle = Math.PI * 0.495;
controls.minDistance = 5;
controls.maxDistance = 46;

// ── 灯光 ────────────────────────────────────────────────────────────────
scene.add(new THREE.HemisphereLight(0xf0f0f0, 0x1a1a1a, 0.75));
const key = new THREE.DirectionalLight(0xfff6ea, 1.05);
key.position.set(9, 16, 10);
key.castShadow = true;
key.shadow.mapSize.set(1024, 1024);
key.shadow.camera.left = -18; key.shadow.camera.right = 18;
key.shadow.camera.top = 18; key.shadow.camera.bottom = -18;
scene.add(key);
// 正面补光：工位面板都在 +Z 这一侧，没有它会读成黑块。
const fill = new THREE.DirectionalLight(0xffffff, 0.55);
fill.position.set(2, 7, 20);
scene.add(fill);

// ── 地面 ────────────────────────────────────────────────────────────────
const floor = new THREE.Mesh(
  new THREE.PlaneGeometry(240, 240),
  new THREE.MeshStandardMaterial({color:0x1d1c1a, roughness:1.0, metalness:0.0})
);
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);

// ── 贴图 / 材质工具 ─────────────────────────────────────────────────────
const loader = new THREE.TextureLoader();
function tex(name){
  const t = loader.load(TEX[name]);
  t.magFilter = THREE.NearestFilter;
  t.minFilter = THREE.NearestFilter;
  t.anisotropy = 1;
  t.encoding = THREE.sRGBEncoding;
  return t;
}
function mat(name, opts={}){
  return new THREE.MeshStandardMaterial(Object.assign({
    map: tex(name), roughness: 0.82, metalness: 0.06
  }, opts));
}
function box(w,h,d, material, x,y,z){
  const m = new THREE.Mesh(new THREE.BoxGeometry(w,h,d), material);
  m.position.set(x,y,z);
  m.castShadow = true; m.receiveShadow = true;
  return m;
}
function cyl(r,h, material, x,y,z){
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r,r,h,20), material);
  m.position.set(x,y,z);
  m.castShadow = true; m.receiveShadow = true;
  return m;
}
function sprite(name, scale, x,y,z, depthTest=true){
  const m = new THREE.Sprite(new THREE.SpriteMaterial({
    map: tex(name), transparent:true, depthTest, depthWrite:false
  }));
  m.scale.set(scale, scale, 1);
  m.position.set(x,y,z);
  return m;
}
function smallLabel(text, color='#b9b2a6', size=44){
  const w = 240, h = 84;
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d');
  g.font = `600 ${size}px "Microsoft YaHei", sans-serif`;
  g.fillStyle = color; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(text, w/2, h/2);
  const t = new THREE.CanvasTexture(c);
  t.minFilter = THREE.LinearFilter;
  t.encoding = THREE.sRGBEncoding;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({map:t, transparent:true, depthWrite:false}));
  s.scale.set(1.5, 0.52, 1);
  return s;
}
function textSprite(text, sub, color='#f0b46a', size=52){
  const pad = 18, w = 640, h = sub ? 210 : 130;
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d');
  g.clearRect(0,0,w,h);
  g.font = `700 ${size}px "Microsoft YaHei", sans-serif`;
  g.fillStyle = color; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(text, w/2, sub ? 78 : h/2);
  if (sub){
    g.font = `400 ${Math.round(size*0.56)}px "Microsoft YaHei", sans-serif`;
    g.fillStyle = '#b9b2a6';
    g.fillText(sub, w/2, 150);
  }
  const t = new THREE.CanvasTexture(c);
  t.minFilter = THREE.LinearFilter;
  t.encoding = THREE.sRGBEncoding;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({map:t, transparent:true, depthWrite:false}));
  s.scale.set(w/80, h/80, 1);
  return s;
}

// ── 真实方块模型渲染（读 models/block/*.json 的 elements + 每面 UV）──────
// 图集是异步加载的：必须在 image.onload 之后再 clone，否则每面材质拿到空图 ⇒ 全黑。
let ATLAS = null;

function faceMaterial(uv){
  const t = ATLAS.clone();
  t.needsUpdate = true;
  t.encoding = THREE.sRGBEncoding;
  t.repeat.set((uv[2] - uv[0]) / 16, (uv[3] - uv[1]) / 16);
  // MC 的 V 轴朝下、three 的 V 轴朝上（flipY=true）⇒ 取 tile 的下边作为 offset。
  t.offset.set(uv[0] / 16, 1 - uv[3] / 16);
  return new THREE.MeshStandardMaterial({
    map: t, roughness: 0.82, metalness: 0.06, side: THREE.FrontSide
  });
}

function buildModel(model, x, y, z){
  const g = new THREE.Group();
  g.position.set(x, y, z);
  for (const e of model.elements || []){
    const x1 = e.from[0]/16, y1 = e.from[1]/16, z1 = e.from[2]/16;
    const x2 = e.to[0]/16,   y2 = e.to[1]/16,   z2 = e.to[2]/16;
    const cx = (x1+x2)/2, cy = (y1+y2)/2, cz = (z1+z2)/2;
    const w = x2-x1, h = y2-y1, d = z2-z1;
    for (const [face, data] of Object.entries(e.faces || {})){
      const uv = data.uv || [0,0,16,16];
      const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), faceMaterial(uv));
      if (face === 'north' || face === 'south'){
        m.scale.set(w, h, 1);
        m.position.set(cx, cy, face === 'north' ? z1 : z2);
        m.rotation.y = face === 'north' ? Math.PI : 0;
      } else if (face === 'east' || face === 'west'){
        m.scale.set(d, h, 1);
        m.position.set(face === 'east' ? x2 : x1, cy, cz);
        m.rotation.y = face === 'east' ? Math.PI/2 : -Math.PI/2;
      } else {
        m.scale.set(w, d, 1);
        m.position.set(cx, face === 'up' ? y2 : y1, cz);
        m.rotation.x = face === 'up' ? -Math.PI/2 : Math.PI/2;
      }
      m.castShadow = true; m.receiveShadow = true;
      g.add(m);
    }
  }
  // 正面朝 +Z（相机这一侧）
  g.rotation.y = Math.PI;
  return g;
}

// 工位架在传送带/置物台上方（block y=1），底面工作口对着带上的物品。
function stationModel(kind, x) { return buildModel(MODELS[kind], x, 1, 0); }

// ── 物料精灵 + 箭头 ─────────────────────────────────────────────────────
function makeArrow(from, to, color=0xc4602a){
  const dir = new THREE.Vector3().subVectors(to, from);
  const len = dir.length();
  const arrow = new THREE.ArrowHelper(dir.clone().normalize(), from, len,
      color, Math.min(0.45, len*0.28), 0.22);
  return arrow;
}

// ── 三站 ────────────────────────────────────────────────────────────────
const XS = [-7, 0, 7];

/** 预览里的传动轴：4×4×3px 的小盒子，贴在机器左侧（和 BER 的 station_shaft 同位置）。 */
function addPreviewShaft(x){
  const g = new THREE.Group();
  g.add(box(0.1875, 0.25, 0.25, mat('parts_shaft'), -0.09375, 0.5, 0.5));
  g.position.set(x, 1, 0);
  g.rotation.y = Math.PI;
  scene.add(g);
}

/** 工位下面的传送带/置物台（示意）：深色带面 + 两端滚轮。 */
function addBelt(x, itemTex){
  const g = new THREE.Group();
  g.position.set(x, 0, 0);
  const beltMat = new THREE.MeshStandardMaterial({color:0x24221f, roughness:0.95});
  const rollMat = new THREE.MeshStandardMaterial({color:0x8a8f92, roughness:0.5, metalness:0.4});
  g.add(box(2.4, 0.14, 1.45, beltMat, 0, 0.86, 0));
  const r1 = cyl(0.085, 1.45, rollMat, -1.1, 0.86, 0); r1.rotation.x = Math.PI/2; g.add(r1);
  const r2 = cyl(0.085, 1.45, rollMat,  1.1, 0.86, 0); r2.rotation.x = Math.PI/2; g.add(r2);
  // 带上的物品
  const it = sprite(itemTex, 0.62, 0, 1.08, 0);
  g.add(it);
  scene.add(g);
}

function buildStations(){
  // ① 显影工位（只吃应力）
  scene.add(stationModel('develop', XS[0]));
  scene.add(stationModel('develop_chuck', XS[0]));
  scene.add(stationModel('develop_flywheel', XS[0]));
  addPreviewShaft(XS[0]);
  addBelt(XS[0], 'exposed');
  const labShaft1 = smallLabel('传动轴', '#8fd6a0', 40);
  labShaft1.position.set(XS[0] + 1.0, 2.15, 0.5); scene.add(labShaft1);
  const t1 = textSprite('① 显影工位', '应力 · NaOH 250mB');
  t1.position.set(XS[0], 5.6, 0); scene.add(t1);

  // ② 刻蚀工位（应力或 FE）
  scene.add(stationModel('etch', XS[1]));
  scene.add(stationModel('etch_plasma', XS[1]));
  addBelt(XS[1], 'developed');
  const labFe2 = smallLabel('FE 端子', '#f0b46a', 40);
  labFe2.position.set(XS[1] + 1.0, 2.15, 0.5); scene.add(labFe2);
  const t2 = textSprite('② 刻蚀工位', 'FE · 氯气 250mB');
  t2.position.set(XS[1], 5.6, 0); scene.add(t2);

  // ③ 封装工位（只吃应力）
  scene.add(stationModel('package', XS[2]));
  scene.add(stationModel('package_head', XS[2]));
  scene.add(stationModel('package_flywheel', XS[2]));
  addPreviewShaft(XS[2]);
  addBelt(XS[2], 'etched');
  const labShaft3 = smallLabel('传动轴', '#8fd6a0', 40);
  labShaft3.position.set(XS[2] + 1.0, 2.15, 0.5); scene.add(labShaft3);
  const t3 = textSprite('③ 封装工位', '应力 · 金粒 + 黏土');
  t3.position.set(XS[2], 5.6, 0); scene.add(t3);

  // ④ 电子束直写站（芯片插槽的落点）
  scene.add(stationModel('mask_writer', 14));
  scene.add(stationModel('mask_beam', 14));
  addBelt(14, 'mask_blank');
  const labFe4 = smallLabel('FE 端子', '#f0b46a', 40);
  labFe4.position.set(14 + 1.0, 2.15, 0.5); scene.add(labFe4);
  const t4 = textSprite('④ 电子束直写站', 'FE · 芯片插槽 → 掩模版');
  t4.position.set(14, 5.6, 0); scene.add(t4);
  // 芯片插槽：把一枚芯片放在抽屉前，读作「芯片进这里」
  const chipSlot = sprite('chip', 0.9, 14, 2.05, -1.35);
  scene.add(chipSlot);
  const chipLab = smallLabel('芯片插槽', '#f0b46a', 40);
  chipLab.position.set(14, 1.35, -1.35);
  scene.add(chipLab);
}

// 等图集就绪再建三站（clone 出来的每面材质才会拿到真实像素）。
const atlasImg = new Image();
atlasImg.onload = () => {
  ATLAS = new THREE.Texture(atlasImg);
  ATLAS.needsUpdate = true;
  ATLAS.encoding = THREE.sRGBEncoding;
  ATLAS.magFilter = THREE.NearestFilter;
  ATLAS.minFilter = THREE.NearestFilter;
  ATLAS.wrapS = THREE.ClampToEdgeWrapping;
  ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  buildStations();
};
atlasImg.onerror = () => console.error('process_station_parts atlas failed to load');
atlasImg.src = TEX.parts_atlas;

// ── 物料流：输入/输出精灵 + 箭头 ────────────────────────────────────────
function placeItem(name, x, y, z, scale=1.15){
  const s = sprite(name, scale, x, y, z);
  scene.add(s);
  return s;
}
// 站内：输入在左、输出在右
placeItem('exposed',   XS[0]-1.9, 3.55, 0);
placeItem('developed', XS[0]+1.9, 3.55, 0);
placeItem('developed', XS[1]-1.9, 3.55, 0);
placeItem('etched',    XS[1]+1.9, 3.55, 0);
placeItem('etched',    XS[2]-1.9, 3.55, 0);
placeItem('chip',      XS[2]+1.9, 3.55, 0);
// 站间箭头
scene.add(makeArrow(new THREE.Vector3(XS[0]+1.2,3.55,0), new THREE.Vector3(XS[1]-1.2,3.55,0)));
scene.add(makeArrow(new THREE.Vector3(XS[1]+1.2,3.55,0), new THREE.Vector3(XS[2]-1.2,3.55,0)));

// 封装耗材：金粒 + 黏土（放在③站右前方）
placeItem('gold', XS[2]+0.55, 2.95, 1.15, 0.72);
placeItem('clay', XS[2]+1.25, 2.95, 1.15, 0.72);

// ── 后排：四档 × 三族 = 12 件物品 ───────────────────────────────────────
const TIERS = ['10μm','6μm','3μm','1μm'];
const FAM = ['developed','etched','chip'];
const FAM_CN = {developed:'显影晶圆', etched:'刻蚀晶圆', chip:'芯片'};
// 用四档贴图（各档贴图不同，取 10/6/3/1）
const KEYS = ['10um','6um','3um','1um'];
const TIER_TEX = {
  developed: KEYS.map(k => 'developed_' + k),
  etched:    KEYS.map(k => 'etched_' + k),
  chip:      KEYS.map(k => 'chip_' + k)
};
const GROUP_X = [-9.0, -2.6, 3.8];
for (let f=0; f<FAM.length; f++){
  // 族标题（每组上方）
  const head = smallLabel(FAM_CN[FAM[f]], '#f0b46a', 46);
  head.position.set(GROUP_X[f] + 2.0, 2.55, 8.4);
  head.scale.set(2.1, 0.62, 1);
  scene.add(head);
  for (let i=0; i<4; i++){
    const x = GROUP_X[f] + i*1.35;
    const z = 8.4;
    const s = sprite(TIER_TEX[FAM[f]][i], 1.05, x, 1.55, z);
    scene.add(s);
    const lab = smallLabel(TIERS[i], '#9d978d', 42);
    lab.position.set(x, 0.55, z);
    scene.add(lab);
  }
}

// ── 交互 ────────────────────────────────────────────────────────────────
const spinBtn = document.getElementById('spin');
spinBtn.onclick = () => {
  controls.autoRotate = !controls.autoRotate;
  spinBtn.classList.toggle('on', controls.autoRotate);
};
document.querySelectorAll('button[data-focus]').forEach(b => {
  b.onclick = () => {
    const x = parseFloat(b.dataset.focus);
    controls.target.set(x, 2.2, 0);
    camera.position.set(x + 6.6, 11, 10.2);
  };
});
document.getElementById('overview').onclick = () => {
  controls.target.set(3, 2.0, 1.5);
  camera.position.set(18, 14, 23);
};

function resize(){
  const w = stage.clientWidth, h = stage.clientHeight;
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
addEventListener('resize', resize);

(function animate(){
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
})();
</script>
</body>
</html>
"""


def build_models():
    """读四个工位的方块模型 JSON —— 预览按真实 elements + UV 渲染。"""
    files = {
        "develop": "develop_station.json",
        "etch": "etch_station.json",
        "package": "package_station.json",
        "mask_writer": "mask_writer.json",
        # 运动部件（BER 在游戏里画动画；预览里静态拼回去）
        "develop_chuck": "develop_chuck.json",
        "develop_flywheel": "develop_flywheel.json",
        "package_head": "package_head.json",
        "package_flywheel": "package_flywheel.json",
        "etch_plasma": "etch_plasma.json",
        "mask_beam": "mask_beam.json",
    }
    out = {}
    for kind, name in files.items():
        with open(os.path.join(MODEL_BLOCK, name), encoding="utf-8") as fp:
            out[kind] = json.load(fp)
    return out


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    tex = build_textures()
    models = build_models()
    html = TEMPLATE.replace("__TEX__", json.dumps(tex, ensure_ascii=False))
    html = html.replace("__MODELS__", json.dumps(models, ensure_ascii=False))
    with open(OUT, "w", encoding="utf-8", newline="\n") as fp:
        fp.write(html)
    print("OK -> %s（%.1f KB，%d 张贴图）" % (OUT, len(html) / 1024, len(tex)))


if __name__ == "__main__":
    main()
