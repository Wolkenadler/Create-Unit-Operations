#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""工具/gen_console_terminal_assets.py —— 48 台终端 clean-only 贴图/模型唯一生成器。

2026-12-30 用户确认：R2（五面区分版）实装，且「只要 clean 版本的，其他版本不做了」；
随后追加两池终端（化学反应池 / 电解池，「也改了吧」）。
本脚本是以下资产的**唯一写出点**（clean-only，全部只出 clean 一档）：
  · textures/block/console_term/<mid>_clean_<face>.png   48 × 5 = 240 张 16×16
    （46 台中控台 machine_console_* + 2 台池终端 chemistry_pool_terminal / electrolysis_pool_terminal）
  · models/block/machine_console_<mid>_clean.json         46 份整块 cube 模型（中控台）
  · models/block/<pool_id>.json                           2 份整块 cube 模型（池终端；north=front, south=back,
                                                           east/west=side, up=top, down=bottom, particle=front）
  · blockstates/machine_console_<mid>.json                46 份（facing × palette = 12 变体；
                                                               全部指向 <mid>_clean —— palette 属性保留、
                                                               游戏内统一 clean 外观）
  · models/item/machine_console_<mid>.json                46 份（parent = <mid>_clean）
  · loot_table 缺失时补（已有则不动）
  · 清理旧三档时代遗留且不再被引用的 per-machine
    console_term/<mid>_{neutral,steel}_<face>.png 与 models/block/machine_console_<mid>_{neutral,steel}.json
    （先扫全 src/main/resources 的 JSON 确认零引用；3 份共享旧模型
     machine_console_{neutral,clean,steel}.json 与 v4_console_* 贴图不属本脚本，保留不动）
  · 预览/终端贴图-clean-20261230/index.html（clean-only：48 台 clean 五面放大 + clean 3D 等距；
    旧 预览/终端贴图-20261230/、R2 46 台预览与池终端预览目录不再写入）

活跃设计真值：工具/console_designs/r2_*.py（R2 九组 46 台，来自 预览/终端贴图重置-R2-20261230/
group_*/designs.py；加 r2_pools.py 两池，来自 预览/池终端贴图重置-R2-20261230/designs.py；
仅依赖 console_term_lib；旧 group_*.py / m*.py / s*.py 仅作历史保留，loader 只加载 r2_*.py）。
46 台目录仍以 工具/console_term_catalog.py 的 CATALOG 为准（不改），两池用 console_designs.POOL_IDS
独立清单（不并入 46 台统计）。公共画布/色板在 工具/console_term_lib.py；两池主体色已补入
工具/console_term_body.py 的 BODY_COLORS。

与旧生成器的边界：
  · gen_v4_blocks_assets.py 仍负责 v4 通用件、v4_console_* 贴图与 3 份共享旧中控台模型
    （machine_console_{neutral,clean,steel}.json，历史资产保留）；它已**不再写/覆盖**两池终端模型
    （chemistry_pool_terminal.json / electrolysis_pool_terminal.json 由本脚本唯一写出）。
    本题的 machine_console_* per-machine 资产与两池终端模型由本脚本独占。
  · gen_machine_console.py 已改为调用本脚本，不再覆盖 machine_console_* 资源。
  · 各机器专属旧生成器（endgame / machining / metallurgy / thermal / fuel_cell / solar）
    里的 blockstate/item 写出点已改为复用本脚本的命名（见各自文件注释）。

幂等：先在内存构建 {路径: bytes}，只写内容有变化的文件；连跑两次第二次 wrote 0、legacy cleaned 0。
跑法：python 工具/gen_console_terminal_assets.py               # 全量（48 台：落盘 + 清理旧档 + 预览）
      python 工具/gen_console_terminal_assets.py --preview     # 只出预览（不写 src）
      python 工具/gen_console_terminal_assets.py --no-preview  # 只落盘/清理，不写预览
"""
import base64
import hashlib
import io
import json
import os
import sys

sys.dont_write_bytecode = True

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import console_term_catalog as CAT       # noqa: E402
import console_term_body as BODY         # noqa: E402
import console_term_lib as LIB           # noqa: E402
from console_designs import DESIGNS, POOL_IDS      # noqa: E402

ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
DATA = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
TEXDIR = os.path.join(ASSETS, "textures", "block")   # tex_name 自带 console_term/ 子目录
MODELDIR = os.path.join(ASSETS, "models", "block")
ITEMDIR = os.path.join(ASSETS, "models", "item")
BSDIR = os.path.join(ASSETS, "blockstates")
LOOTDIR = os.path.join(DATA, "loot_table", "blocks")
# 2026-12-30 R2 clean-only：预览写新目录，绝不覆盖旧 预览/终端贴图-20261230/ 或 R2 预览目录。
PREVIEW = os.path.join(ROOT, "预览", "终端贴图-clean-20261230")

# 只产出 clean 资产（用户 2026-12-30：「我只要 clean 版本的，其他版本不做了」）。
PALETTES = ("clean",)
# blockstate 的 palette 属性仍保留 3 值（存档/成型刷色逻辑不变）：facing × palette = 12 变体，
# 全部指向 clean 模型。这里只用于生成变体键，不再产出 neutral/steel 资产。
BLOCKSTATE_PALETTES = ("neutral", "clean", "steel")
# 旧三档时代需要清理的 per-machine 档位（不生成、只清遗留）。
LEGACY_PALETTES = ("neutral", "steel")
FACINGS = (("north", 0), ("east", 90), ("south", 180), ("west", 270))
FACE_KEYS = ("front", "side", "top", "back", "bottom")
# 48 台 = 46 台中控台（CATALOG）+ 2 台池终端（独立清单，不进 CATALOG）。
ALL_IDS = tuple(CAT.IDS) + tuple(POOL_IDS)
# 生成器自带预览页（新目录）里两池终端的卡片行（不属于 CATALOG 的 46 台，仅用于展示）。
POOL_PREVIEW_ROWS = (
    ("chemistry_pool_terminal", "池终端", "clean",
     "化学反应池终端——池体工艺的控制器与监视面（青绿反应液 / 琥珀产物 / 温度监测）。",
     "R2 clean-only 池终端专用五面：front 搅拌反应釜窗 + 温度表 + 双液位管；side 双立管横盘管；"
     "top 圆搅拌电机罩；back 大百叶；bottom 双底梁鞍座"),
    ("electrolysis_pool_terminal", "池终端", "clean",
     "电解池终端——电解工艺的控制器与监视面（青蓝电解液 / 氢氧产物 / 电流与流量）。",
     "R2 clean-only 池终端专用五面：front 电解槽窗 + 电流表 + H₂ 流量条 + 高压警示带；"
     "side 双母排 + 电解液视管；top 母排电极阵；back 大检修门；bottom 双滑轨鞍座"),
)


def png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def model_name(mid, palette="clean"):
    return "machine_console_%s_%s" % (mid, palette)


def tex_name(mid, palette, face):
    return "console_term/%s_%s_%s" % (mid, palette, face)


def block_model(mid, palette="clean"):
    texs = {
        "particle": "unit_operations:block/" + tex_name(mid, palette, "front"),
        "north": "unit_operations:block/" + tex_name(mid, palette, "front"),
        "south": "unit_operations:block/" + tex_name(mid, palette, "back"),
        "east": "unit_operations:block/" + tex_name(mid, palette, "side"),
        "west": "unit_operations:block/" + tex_name(mid, palette, "side"),
        "up": "unit_operations:block/" + tex_name(mid, palette, "top"),
        "down": "unit_operations:block/" + tex_name(mid, palette, "bottom"),
    }
    faces = {f: {"uv": [0, 0, 16, 16], "texture": "#" + f}
             for f in ("north", "south", "east", "west", "up", "down")}
    return {
        "parent": "block/block",
        "textures": texs,
        "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}],
    }


def blockstate(mid):
    # 2026-12-30 用户要求：所有中控台游戏内统一使用 clean 版外观（R2 实装后仍沿用）。
    # palette 属性仍保留 12 变体（存档/成型刷色逻辑不变），但所有 palette 都指向本台 clean 模型。
    variants = {}
    for facing, y in FACINGS:
        for pal in BLOCKSTATE_PALETTES:
            variants["facing=%s,palette=%s" % (facing, pal)] = {
                "model": "unit_operations:block/" + model_name(mid, "clean"),
                "y": y,
            }
    return {"variants": variants}


def item_model(mid):
    return {"parent": "unit_operations:block/" + model_name(mid, "clean")}


def loot_table(cid):
    return {
        "type": "minecraft:block",
        "pools": [{
            "rolls": 1,
            "bonus_rolls": 0,
            "entries": [{"type": "minecraft:item", "name": "unit_operations:" + cid}],
            "conditions": [{"condition": "minecraft:survives_explosion"}],
        }],
    }


def preview_iso(front, side, top, back, bottom, W=240, az=45.0, el=30.0):
    import machine_render as R
    texs = []
    idx = {}

    def ti(im):
        k = id(im)
        if k not in idx:
            idx[k] = len(texs)
            texs.append(R.to_tex(im))
        return idx[k]

    faces = {
        "south": {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(front), "rotation": 0},
        "north": {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(back), "rotation": 0},
        "east": {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(side), "rotation": 0},
        "west": {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(side), "rotation": 0},
        "up": {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(top), "rotation": 0},
        "down": {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti(bottom), "rotation": 0},
    }
    tris = R.model_tris([{"frm": [0, 0, 0], "to": [16, 16, 16], "faces": faces}])
    return R.render(texs, tris, W=W, ss=2, az=az, el=el, bg=(20, 22, 26),
                    center=(8.0, 8.0, 8.0), fit=(0.0, 0.0, 0.0, 16.0, 16.0, 16.0),
                    margin=0.86)


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def build_assets():
    """构建全部 clean 资源 {路径: bytes}（46 中控台 + 2 池终端）。缺失/多余的机器、重复贴图都断言。"""
    assert set(DESIGNS) == set(ALL_IDS), (
        "设计清单与目录/池清单不一致：缺 %s / 多 %s" % (
            sorted(set(ALL_IDS) - set(DESIGNS)), sorted(set(DESIGNS) - set(ALL_IDS))))
    files = {}
    # 每台单独校验设计 + 收集 clean PNG 用于唯一性检查（48 台 × 5 面 = 240 张，同面/全局唯一）
    sig_by_face = {f: {} for f in FACE_KEYS}
    sig_all = {}
    for mid in ALL_IDS:
        design = DESIGNS[mid]
        # R2 机壳色仍由该机器主体色派生（细节色不变）；validate_design 内部三档冒烟只在内存，不落盘。
        LIB.set_machine_body(mid, BODY.BODY_COLORS[mid][0])
        LIB.validate_design(mid, design)
        face_sigs = {}
        for face in FACE_KEYS:
            im = LIB.render_face(design, face, "clean", mid=mid)
            grid = [[im.getpixel((x, y)) for x in range(16)] for y in range(16)]
            max_ch = max(v for row in grid for c in row for v in c)
            assert max_ch <= LIB.MAXLUM, "%s_clean_%s 亮部超 238" % (mid, face)
            # R2 交付口径：每面 3–7 色、4 邻孤立像素 0、通道 ≤238（与 R2 合并校验同尺）。
            LIB.audit_rgb_grid(grid, "%s_clean_%s" % (mid, face))
            sig = hashlib.sha256(im.tobytes()).hexdigest()
            if sig in sig_by_face[face]:
                raise AssertionError(
                    "贴图重复：%s 与 %s 的 %s 面完全相同" % (
                        mid, sig_by_face[face][sig], face))
            if sig in sig_all:
                raise AssertionError(
                    "贴图重复：%s 的 %s 面与 %s 的 %s 面完全相同" % (
                        mid, face, sig_all[sig][0], sig_all[sig][1]))
            sig_by_face[face][sig] = mid
            sig_all[sig] = (mid, face)
            face_sigs[face] = sig
            raw = png_bytes(im)
            files[os.path.join(
                TEXDIR, tex_name(mid, "clean", face).replace("/", os.sep) + ".png")] = raw
        assert len(set(face_sigs.values())) == len(FACE_KEYS), (
            "%s 五面存在相同贴图" % mid)
        if mid in POOL_IDS:
            # 两池终端：模型名 / blockstate / item 都不变，整块 cube 模型的六面与 particle
            # 改指各自的 console_term/<mid>_clean_<face>；本脚本是唯一写出点。
            files[os.path.join(MODELDIR, mid + ".json")] = json_bytes(
                block_model(mid, "clean"))
            continue
        files[os.path.join(MODELDIR, model_name(mid, "clean") + ".json")] = json_bytes(
            block_model(mid, "clean"))
        files[os.path.join(BSDIR, "machine_console_" + mid + ".json")] = json_bytes(
            blockstate(mid))
        files[os.path.join(ITEMDIR, "machine_console_" + mid + ".json")] = json_bytes(
            item_model(mid))
        cid = "machine_console_" + mid
        if not os.path.isfile(os.path.join(LOOTDIR, cid + ".json")):
            files[os.path.join(LOOTDIR, cid + ".json")] = json_bytes(loot_table(cid))
    return files


def write_files(files):
    wrote = 0
    unchanged = 0
    for path, data in sorted(files.items()):
        cur = None
        if os.path.isfile(path):
            with open(path, "rb") as f:
                cur = f.read()
        if cur == data:
            unchanged += 1
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        wrote += 1
    return wrote, unchanged


def _iter_resource_json():
    res = os.path.join(ROOT, "src", "main", "resources")
    for dirpath, _dirnames, filenames in os.walk(res):
        for fn in filenames:
            if fn.endswith(".json"):
                yield os.path.join(dirpath, fn)


def legacy_asset_paths():
    """旧三档时代的 per-machine neutral/steel 贴图与模型。

    不含两池终端仍在用的共享旧模型 machine_console_{neutral,clean,steel}.json
    与 machine_console_<palette>_<face>.png（本脚本从不拥有它们）。
    """
    paths = []
    for mid in CAT.IDS:
        for pal in LEGACY_PALETTES:
            paths.append(os.path.join(MODELDIR, model_name(mid, pal) + ".json"))
            for face in FACE_KEYS:
                paths.append(os.path.join(
                    TEXDIR, tex_name(mid, pal, face).replace("/", os.sep) + ".png"))
    return paths


def prune_legacy_assets():
    """删除旧三档时代遗留的 per-machine neutral/steel 资产。

    先扫描 src/main/resources 下全部 JSON：只要还有任何 JSON 引用这些模型 id 或
    console_term/<mid>_<pal>_ 贴图前缀就拒绝清理（抛错、不删任何文件）。
    清完即零遗留；再跑一次 cleaned = 0，保证幂等。
    """
    existing = [p for p in legacy_asset_paths() if os.path.isfile(p)]
    if not existing:
        return 0
    legacy_norm = {os.path.normcase(os.path.abspath(p)) for p in existing}
    tokens = set()
    for mid in CAT.IDS:
        for pal in LEGACY_PALETTES:
            tokens.add(model_name(mid, pal))                  # 模型 id
            tokens.add("console_term/%s_%s_" % (mid, pal))    # 贴图前缀
    refs = []
    for path in _iter_resource_json():
        if os.path.normcase(os.path.abspath(path)) in legacy_norm:
            continue
        with open(path, encoding="utf-8") as f:
            text = f.read()
        if "machine_console_" not in text and "console_term/" not in text:
            continue
        for tok in tokens:
            if tok in text:
                refs.append((os.path.relpath(path, ROOT), tok))
                break
    if refs:
        raise AssertionError(
            "仍有 JSON 引用旧 neutral/steel 资产，拒绝清理（先查引用）：%r" % refs[:5])
    removed = 0
    for p in existing:
        os.remove(p)
        removed += 1
    return removed


def write_preview():
    os.makedirs(PREVIEW, exist_ok=True)
    for mid in ALL_IDS:
        LIB.set_machine_body(mid, BODY.BODY_COLORS[mid][0])
    rows = list(CAT.CATALOG) + list(POOL_PREVIEW_ROWS)
    cards = []
    for mid, group, formed, desc, motif in rows:
        cid = ("machine_console_" + mid) if mid in CAT.IDS else mid
        zh, en = CAT.names(cid)
        design = DESIGNS[mid]
        faces = {f: LIB.render_face(design, f, "clean", mid=mid) for f in FACE_KEYS}
        iso = preview_iso(faces["front"], faces["side"], faces["top"],
                          faces["back"], faces["bottom"], W=236)
        thumbs = []
        for f in FACE_KEYS:
            big = faces[f].resize((16 * 7, 16 * 7), Image.NEAREST)
            thumbs.append(
                "<div class='t'><img src='data:image/png;base64,%s'><div class='lab'>%s</div></div>"
                % (b64(big), {"front": "正面 front", "side": "侧面 side", "top": "顶面 top",
                              "back": "背面 back", "bottom": "底面 bottom"}[f]))
        cards.append("""
<section class="card" id="m-%(mid)s">
  <div class="chead">
    <div class="ctitle"><h2>%(zh)s</h2><div class="en">%(en)s</div></div>
    <div class="badges"><span class="badge grp">%(group)s</span>
      <span class="badge formed">成型 %(formed)s</span>
      <span class="badge body">主体 <i class="chip" style="background:%(bodyhex)s"></i>%(bodyhex)s</span>
      <span class="badge pal">贴图 palette：clean（唯一）</span>
      <code>%(cid)s</code></div>
  </div>
  <p class="desc">%(desc)s</p>
  <p class="motif">贴图要素：%(motif)s</p>
  <div class="body">
    <div class="isos">
      <div class='iso'><img src='data:image/png;base64,%(iso)s'><div class='lab'>clean 3D 等距</div></div>
    </div>
    <div class="facecols"><div class="palrow"><div class="faces">%(faces)s</div></div></div>
  </div>
</section>""" % dict(
            mid=mid, zh=zh, en=en, group=group, formed=formed, cid=cid,
            desc=desc, motif=motif,
            bodyhex=BODY.BODY_COLORS[mid][0],
            iso=b64(iso),
            faces="".join(thumbs)))

    toc = []
    last_group = None
    for mid, group, formed, _desc, _motif in rows:
        if group != last_group:
            toc.append("<div class='tocgrp'>%s</div>" % group)
            last_group = group
        zh, _en = CAT.names(("machine_console_" + mid) if mid in CAT.IDS else mid)
        toc.append("<a href='#m-%s'>%s</a>" % (mid, zh.replace("中控台", "")))

    css = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a;--gold:#d9a441}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 8px;font-size:24px}
.wrap{max-width:1480px;margin:0 auto;padding:0 20px 60px}
.sub{color:var(--dim);font-size:13px}
nav.toc{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;padding:12px 0 18px;border-bottom:1px solid var(--line);margin-bottom:18px}
nav.toc a{color:var(--dim);text-decoration:none;font-size:12px;padding:2px 6px;border-radius:5px;background:var(--panel)}
nav.toc a:hover{color:var(--tx);background:var(--panel2)}
.tocgrp{color:var(--gold);font-size:12px;font-weight:700;margin-left:6px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:0 0 18px;scroll-margin-top:12px}
.chead{display:flex;justify-content:space-between;gap:12px;align-items:flex-start;flex-wrap:wrap}
h2{margin:0;font-size:19px}
.en{color:var(--dim);font-size:12px}
.badges{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.badge{font-size:12px;padding:2px 8px;border-radius:20px;border:1px solid var(--line);background:var(--panel2)}
.badge.grp{color:#9fd0ff}.badge.formed{color:var(--gold)}.badge.pal{color:#9be3b0}
.badge.body{color:var(--dim)}.chip{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 4px;vertical-align:middle;border:1px solid #0006}
code{color:var(--acc);font-size:12px}
.desc{margin:8px 0 2px}
.motif{margin:0 0 10px;color:var(--dim);font-size:12.5px}
.body{display:grid;grid-template-columns:230px 1fr;gap:14px}
.isos{display:flex;flex-direction:column;gap:8px}
.iso img{width:100%;display:block;border-radius:8px;background:#14161a}
.lab{font-size:11px;color:var(--dim);margin-top:2px;text-align:center}
.palrow{display:flex;gap:10px;align-items:center;background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:6px 8px}
.faces{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;flex:1}
.t{text-align:center}
.t img{width:100%;max-width:112px;image-rendering:pixelated;display:block;margin:0 auto;border-radius:4px;border:1px solid var(--line)}
@media(max-width:980px){.body{grid-template-columns:1fr}.isos{flex-direction:row}.faces{grid-template-columns:repeat(5,1fr)}}
"""
    html = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>工法 · 终端贴图 clean-only（48 台 R2 五面区分版：46 中控台 + 2 池终端）</title><style>%s</style></head><body>
<header><div class="wrap"><h1>机械动力：工法 · 终端贴图 clean-only（R2 五面区分版 · 48 台）</h1>
<div class="sub">2026-12-30 R2 实装（用户确认：只做 clean 版本）· 48 台（46 台 machine_console_* + 2 台池终端）只产出/校验/预览 clean 一档：
每台 5 面（front / side / top / back / bottom）16×16 贴图 + 1 张 clean 3D 等距图；机壳底色由机器主体色派生。
五面语法：正面唯一操作面（主功能窗 + 仪表）· 背面检修散热（大百叶/检修门）· 侧面纵向管路 ·
顶面俯视大机构 · 底面暗色承重底座。本页由 gen_console_terminal_assets.py 写入新目录
预览/终端贴图-clean-20261230/；旧 预览/终端贴图-20261230/、R2 46 台中控台预览与池终端预览目录不再写入。</div></div></header>
<div class="wrap">
<nav class="toc">%s</nav>
<p class="sub">每张卡片：clean 3D 等距渲染 + clean 五面 16×16 贴图（nearest 7× 放大）。
neutral / steel 已按用户口径停止产出（旧文件不再保留于 src）。</p>
%s
</div></body></html>""" % (css, "".join(toc), "".join(cards))
    path = os.path.join(PREVIEW, "index.html")
    text = html.encode("utf-8")
    cur = open(path, "rb").read() if os.path.isfile(path) else None
    if cur != text:
        open(path, "wb").write(text)
    print("preview:", path, "%.1f KB" % (len(text) / 1024.0), "(changed)" if cur != text else "(unchanged)")


def main():
    preview_only = "--preview" in sys.argv
    if not preview_only:
        files = build_assets()
        wrote, unchanged = write_files(files)
        cleaned = prune_legacy_assets()
        print("console terminal assets (clean-only): %d files total, wrote %d, unchanged %d, legacy cleaned %d"
              % (len(files), wrote, unchanged, cleaned))
    if "--no-preview" not in sys.argv:
        write_preview()


if __name__ == "__main__":
    main()
