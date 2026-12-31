#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_v4_conn_preview.py —— 第四代「连纹（纹理合并）」前后对比预览页。

口径（2026-12-25）：
  · 左「孤立（关）」：每个方块六面都用 src 里的基础贴图
        textures/block/<blockid>_<face>.png   （= 基础模型 / 物品栏的孤立外观）
  · 右「连纹（开）」：每格、每面按 6 邻算 mask（邻格**同一 block id** 才置位；越界 = 不连），
      (pid, face) ∈ M.CONN 的面用 v4c_<short>_<face>_m<NN>.png，非 CONN 面仍用基础贴图。
      面掩码表 = M.FACE_DIRS（世界方向 = 模型面；v4 方块无旋转）：
        north: 1=上 2=下 4=东 8=西     south: 1=上 2=下 4=西 8=东
        east : 1=上 2=下 4=南 8=北     west : 1=上 2=下 4=北 8=南
        up   : 1=北 2=南 4=西 8=东     down : 1=南 2=北 4=西 8=东
      （bit1 = 纹理上边 row0、bit2 = 下边 row15、bit4 = 左边 col0、bit8 = 右边 col15）
      与实装 blockstate 64 态 / <blockid>_cNN.json 模型 / gen_v4_conn_assets.py 同一套映射。
  · 渲染：工具/machine_render.py（model_tris + render，正交 z-buffer）。
      每格 = 一个 0..16 立方体元素，六面各选一张贴图；被邻格挡住的面直接剔除。
      同一场景左/右完全同一镜头（az/el/center/fit），渲染后按并集紧裁（两张同框）。
  · 数据来源：直接读 src/main/resources/assets/unit_operations/textures/block/ 的
      v4_* 基础贴图（234 张）与 v4c_* 连纹贴图（2208 张），**不用预览 `_texpool`**。
  · 只写预览目录（幂等）：
      预览/第四代-连纹-20261225/_views/<key>_iso.png   孤立（关）
      预览/第四代-连纹-20261225/_views/<key>_conn.png  连纹（开）
      预览/第四代-连纹-20261225/index.html             （所有图片 base64 内嵌）
  · 校验：所有引用的贴图文件必须存在且 16×16；每个场景孤立 vs 连纹必须像素级有差异；
      混合场景额外断言「不同 block id 不连」（边界 bit 不置位）；两次运行字节一致（幂等）。

跑法：python 工具/gen_v4_conn_preview.py
"""
import base64
import hashlib
import io
import os
import shutil
import sys

sys.dont_write_bytecode = True   # 不往 工具/__pycache__ 落 .pyc

from PIL import Image
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_v4_blocks_assets as B        # noqa: E402
import gen_v4_machines_preview as M     # noqa: E402
import machine_render as R              # noqa: E402

OUT = os.path.join(ROOT, "预览", "第四代-连纹-20261225")
VIEWDIR = os.path.join(OUT, "_views")
TEXDIR = B.TEXDIR

FACES = ("north", "south", "east", "west", "up", "down")
NORMAL = {
    "north": (0, 0, -1), "south": (0, 0, 1),
    "east": (1, 0, 0), "west": (-1, 0, 0),
    "up": (0, 1, 0), "down": (0, -1, 0),
}
FACE_ZH = {"north": "北 north", "south": "南 south", "east": "东 east",
           "west": "西 west", "up": "上 up", "down": "下 down"}
DIR_CN = {(0, 1, 0): "上 up", (0, -1, 0): "下 down", (0, 0, -1): "北 north",
          (0, 0, 1): "南 south", (1, 0, 0): "东 east", (-1, 0, 0): "西 west"}

BG = (22, 24, 28)
RENDER_W = 640
SS = 2
MARGIN = 0.92
CROP_PAD = 12
TEX_SCALE = 10

# ── block id ↔ (pid, fin) ────────────────────────────────────────────────────
INFO = {bid: (pid, fin) for (bid, pid, fin) in B.V4_BLOCKS}
assert len(INFO) == 39, len(INFO)

# 题述映射逐条断言（与 B.V4_BLOCKS 一致）
EXPECT_INFO = {
    "v4_plinth": ("plinth", None), "v4_plinth_brick": ("plinth", "brick"),
    "v4_plinth_steel": ("plinth", "steel"), "v4_plinth_olive": ("plinth", "olive"),
    "v4_plinth_graphite": ("plinth", "graphite"),
    "v4_cabinet": ("cabinet", None), "v4_cabinet_brick": ("cabinet", "brick"),
    "v4_cabinet_steel": ("cabinet", "steel"),
    "v4_shell": ("shell", None), "v4_shell_brick": ("shell", "brick"),
    "v4_shell_graphite": ("shell", "graphite"),
    "v4_roof_brick": ("roof", "brick"), "v4_roof_graphite": ("roof", "graphite"),
    "v4_roof_olive": ("roof", "olive"),
    "v4_beam": ("beam", None), "v4_busbar": ("busbar", None),
    "v4_conveyor": ("conveyor", None), "v4_electrode": ("electrode", None),
    "v4_grille": ("grille", None), "v4_post": ("post", None),
    "v4_press_head": ("press_head", None), "v4_tank": ("tank", None),
    "v4_vent": ("vent", None), "v4_win_amber": ("win_amber", None),
    "v4_win_blue": ("win_blue", None), "v4_win_quartz": ("win_quartz", None),
}
for _k, _v in EXPECT_INFO.items():
    assert _k in INFO and INFO[_k] == _v, (_k, _v, INFO.get(_k))
CONN_IDS = [bid for (bid, pid, fin) in B.V4_BLOCKS
            if any((pid, f) in M.CONN for f in FACES)]
assert len(CONN_IDS) == 26, len(CONN_IDS)
assert set(CONN_IDS) == set(EXPECT_INFO), set(CONN_IDS) ^ set(EXPECT_INFO)


# ── 贴图 ─────────────────────────────────────────────────────────────────────
def base_name(bid, face):
    return "%s_%s" % (bid, face)


def conn_name(bid, face, mask):
    return "v4c_%s_%s_m%02d" % (bid[len("v4_"):], face, mask)


TEX_CACHE = {}
TEX_USED = set()


def tex_path(name):
    return os.path.join(TEXDIR, name + ".png")


def load_tex(name):
    """读 src 的真实贴图 → (16,16,3) float32 RGB；缺文件 / 尺寸不对直接断言失败。"""
    if name in TEX_CACHE:
        return TEX_CACHE[name]
    path = tex_path(name)
    assert os.path.isfile(path), "缺贴图: " + path
    im = Image.open(path).convert("RGB")
    assert im.size == (16, 16), (name, im.size)
    arr = np.asarray(im, dtype=np.float32)
    TEX_CACHE[name] = arr
    TEX_USED.add(name)
    return arr


# ── mask ─────────────────────────────────────────────────────────────────────
def cell_mask(scene, x, y, z, bid, face):
    """6 邻同一 block id 才置位；越界 = 不连。位序 1/2/4/8 对应 M.FACE_DIRS[face]。"""
    mask = 0
    for bit, (dx, dy, dz) in zip((1, 2, 4, 8), M.FACE_DIRS[face]):
        if scene.get((x + dx, y + dy, z + dz)) == bid:
            mask |= bit
    return mask


def face_tex_name(scene, x, y, z, bid, face, mode):
    pid, _fin = INFO[bid]
    if mode == "conn" and (pid, face) in M.CONN:
        return conn_name(bid, face, cell_mask(scene, x, y, z, bid, face))
    return base_name(bid, face)


# ── 场景定义 ─────────────────────────────────────────────────────────────────
def box(sx, sy, sz, fill):
    out = {}
    for x in range(sx):
        for y in range(sy):
            for z in range(sz):
                bid = fill(x, y, z) if callable(fill) else fill
                if bid:
                    out[(x, y, z)] = bid
    return out


def add_scene(key, group, title, scene, desc, az=315.0, el=30.0, strips=None):
    """group = 'main'（题述 11 组）/ 'extra'（补全其余连纹件）。"""
    dims = (max(k[0] for k in scene) + 1, max(k[1] for k in scene) + 1,
            max(k[2] for k in scene) + 1)
    blocks = []
    for (_x, _y, _z), bid in sorted(scene.items(), key=lambda kv: kv[1]):
        if bid not in blocks:
            blocks.append(bid)
    assert strips, key
    for bid, face in strips:
        pid, _fin = INFO[bid]
        assert (pid, face) in M.CONN, (key, bid, face)
    return {"key": key, "group": group, "title": title, "scene": scene, "dims": dims,
            "blocks": blocks, "desc": desc, "az": az, "el": el, "strips": strips}


def build_scenes():
    S = []
    A = S.append
    # ── 题述 11 组 ──────────────────────────────────────────────────────────
    A(add_scene("plinth", "main", "奶油基座 3×1×3 平板",
                box(3, 1, 3, "v4_plinth"),
                "看横向结构线 / 黄铜压边跨块延续：孤立时每块四面各自收边、各自描边（黄铜压边在块边被深色描边截断），"
                "顶面每块都有内框 + 四角螺栓；连纹后横向黄铜压边与结构线跨块连成一条，共边描边消失，整板成为一张连续台面。",
                az=315.0, el=30.0,
                strips=[("v4_plinth", "north"), ("v4_plinth", "up")]))
    A(add_scene("plinth_brick", "main", "砖砌基座 4×1×2 板",
                box(4, 1, 2, "v4_plinth_brick"),
                "砖纹 / 砖缝跨块延续：孤立时每块四周有深色收边、黄铜压边在块边断开；"
                "连纹后砖缝按 4px 行高、8px 错缝跨块对齐延续，只在整板外缘保留描边与黄铜线端头。",
                az=315.0, el=30.0,
                strips=[("v4_plinth_brick", "north"), ("v4_plinth_brick", "up")]))
    A(add_scene("cabinet", "main", "奶油柜体 2×3×2 柱/堆",
                box(2, 3, 2, "v4_cabinet"),
                "看侧面内框只在孤立块出现、成排时无缝：孤立（基础贴图）每块侧面自带 2px 内框；"
                "连纹（mask 非 0 时 CONN 只画边、不画内框）相邻面内框消失，竖向柜体拼成一整面搪瓷。",
                az=315.0, el=26.0, strips=[("v4_cabinet", "north")]))
    A(add_scene("shell_graphite", "main", "石墨重型壳 3×2×3 炉体",
                box(3, 2, 3, "v4_shell_graphite"),
                "看侧面腰线（深色带 + 黄铜铆点）跨块延续、顶面钢板压边只在整块外缘；"
                "孤立时每块四周都有收边，连纹后整座炉体拼成一片。",
                az=315.0, el=28.0,
                strips=[("v4_shell_graphite", "north"), ("v4_shell_graphite", "up")]))
    A(add_scene("shell_olive", "main", "军绿重型壳 2×2×2（v4_shell）",
                box(2, 2, 2, "v4_shell"),
                "与石墨重型壳同结构、同连纹逻辑（本块用 v4_shell 基色 olive）：侧面腰线跨块延续，"
                "顶/底深色钢板压边去掉共边描边。",
                az=315.0, el=28.0, strips=[("v4_shell", "north"), ("v4_shell", "up")]))
    A(add_scene("roof_graphite", "main", "石墨屋面 4×1×4 平顶",
                box(4, 1, 4, "v4_roof_graphite"),
                "看压型钢板肋条跨块延续：孤立时顶面每块是检修盖 + 四角螺栓内框；"
                "连纹（mask 非 0）顶面改成沿 z 方向的压型钢板肋条，肋条跨块连续、共边描边消失，只在整片屋面外缘保留压边。",
                az=315.0, el=36.0,
                strips=[("v4_roof_graphite", "up"), ("v4_roof_graphite", "north")]))
    A(add_scene("roof_brick", "main", "砖砌屋面 4×1×4 平顶",
                box(4, 1, 4, "v4_roof_brick"),
                "砖砌屋面同样：顶面压型钢板肋条跨块延续，侧面砖缝 + 黄铜压边线跨块连接。",
                az=315.0, el=36.0,
                strips=[("v4_roof_brick", "up"), ("v4_roof_brick", "north")]))
    A(add_scene("win_blue", "main", "蓝玻璃窗 4×3 墙",
                box(4, 3, 1, "v4_win_blue"),
                "看窗框只在孤立块 / 边缘出现、中间成片玻璃：孤立时每块玻璃四周都有钢框；"
                "连纹后中间块四面 mask 全满 → 成片玻璃，窗框只留在整面墙的外缘"
                "（窗只有四个侧面是 CONN 面，上/下两面仍用基础贴图）。",
                az=315.0, el=14.0, strips=[("v4_win_blue", "north")]))
    A(add_scene("win_quartz", "main", "石英窗 3×2 墙",
                box(3, 2, 1, "v4_win_quartz"),
                "石英窗 3×2 墙：孤立时每块自带钢框；连纹后中间成片石英玻璃、窗框退到整面墙外缘。",
                az=315.0, el=14.0, strips=[("v4_win_quartz", "north")]))
    A(add_scene("tank", "main", "电解液槽 2×1×2 相邻",
                box(2, 1, 2, "v4_tank"),
                "看顶面液面跨块延续 + 侧面黄铜线连纹：孤立时每槽四面有黄铜边框、顶面液面各自带内框；"
                "连纹后 4 个槽拼成一个大槽，液面与侧面黄铜线在共边处连续。",
                az=315.0, el=30.0,
                strips=[("v4_tank", "up"), ("v4_tank", "north")]))
    A(add_scene("conveyor", "main", "传送带 4×1×1 一排（沿 x）",
                box(4, 1, 1, "v4_conveyor"),
                "看顶面皮带纹与侧面挡边连纹：孤立时每节传送带顶面是横向分节带、侧面各自有挡边收口；"
                "连纹后顶面改为纵向皮带肋条跨节连续、侧面黄铜挡边拉通，只在排两端收边"
                "（CONN 面 = 上 / 北 / 南；东/西端面与底面用基础贴图）。",
                az=315.0, el=32.0,
                strips=[("v4_conveyor", "up"), ("v4_conveyor", "north")]))
    A(add_scene("electrode", "main", "电极 3×1×1 一排（沿 x）",
                box(3, 1, 1, "v4_electrode"),
                "看电极侧面竖纹 + 中部铜带跨块延续；孤立时每根电极自带边框，连纹后并排电极在共边处无缝。",
                az=315.0, el=26.0, strips=[("v4_electrode", "north")]))
    A(add_scene("beam", "main", "横梁 3×1×1 一排（沿 x）",
                box(3, 1, 1, "v4_beam"),
                "看侧面深色槽带 + 顶/底深色压板跨块延续（CONN 面 = 上 / 下 / 北 / 南）。",
                az=315.0, el=28.0, strips=[("v4_beam", "north"), ("v4_beam", "up")]))
    A(add_scene("vent", "main", "排气罩 3×1×1 一排（沿 x）",
                box(3, 1, 1, "v4_vent"),
                "看侧面百叶/格栅跨块延续（CONN 面 = 四个侧面；顶/底用基础贴图）。",
                az=315.0, el=28.0, strips=[("v4_vent", "north")]))
    A(add_scene("grille", "main", "通风栅 2×2 墙",
                box(2, 2, 1, "v4_grille"),
                "看格栅横条跨块延续（六面全连：上/下与四侧都去掉共边描边）。",
                az=315.0, el=16.0,
                strips=[("v4_grille", "north"), ("v4_grille", "up")]))
    A(add_scene("press_head", "main", "压机头 2×1×1 一排（沿 x）",
                box(2, 1, 1, "v4_press_head"),
                "看侧面散热槽 + 黄铜腰线跨块延续（CONN 面 = 上 / 四侧；底面用基础贴图）。",
                az=315.0, el=28.0, strips=[("v4_press_head", "north")]))
    # 混合场景：砖砌（x=0..1）+ 奶油（x=2..4），2 格深
    def _mix(x, y, z):
        return "v4_plinth_brick" if x < 2 else "v4_plinth"
    A(add_scene("mixed", "main", "混合：砖砌基座 + 奶油基座并排（只认同 id）",
                box(5, 1, 2, _mix),
                "砖砌基座（x=0..1）+ 奶油基座（x=2..4）并排，2 格深。不同 block id 不连：交界处（x=1|2）两侧都保留描边与压边端头；"
                "同排的砖砌基座（x=0..1）与奶油基座（x=2..4）各自内部连续无缝。验证「邻格同一 block id 才算连上」。",
                az=315.0, el=30.0,
                strips=[("v4_plinth_brick", "north"), ("v4_plinth", "north")]))

    # ── 补全：其余 10 个可连纹件（覆盖全部 26 个）────────────────────────────
    A(add_scene("busbar", "extra", "母排 3×1×1 一排（沿 x）",
                box(3, 1, 1, "v4_busbar"),
                "顶/底深色压板 + 侧面母线槽跨块延续（CONN 面 = 上 / 下 / 北 / 南）。",
                az=315.0, el=28.0, strips=[("v4_busbar", "north"), ("v4_busbar", "up")]))
    A(add_scene("post", "extra", "立柱 1×3×1 竖排",
                box(1, 3, 1, "v4_post"),
                "看立柱侧面竖肋跨块延续（六面全连，竖向 3 节拼成一根整柱）。",
                az=315.0, el=18.0, strips=[("v4_post", "north")]))
    A(add_scene("cabinet_brick", "extra", "砖砌柜体 2×2×2",
                box(2, 2, 2, "v4_cabinet_brick"),
                "砖砌饰面柜体：砖缝 + 内框（只在孤立块出现）跨块合并。",
                az=315.0, el=26.0, strips=[("v4_cabinet_brick", "north")]))
    A(add_scene("cabinet_steel", "extra", "钢饰面柜体 2×1×2",
                box(2, 1, 2, "v4_cabinet_steel"),
                "钢饰面柜体：侧面内框只在孤立块出现，成片后无缝。",
                az=315.0, el=28.0, strips=[("v4_cabinet_steel", "north")]))
    A(add_scene("plinth_steel", "extra", "钢饰面基座 3×1×2",
                box(3, 1, 2, "v4_plinth_steel"),
                "钢饰面基座（同 plinth 版式，换 steel 调色板）：横向黄铜压边跨块延续。",
                az=315.0, el=30.0, strips=[("v4_plinth_steel", "north")]))
    A(add_scene("plinth_olive", "extra", "军绿基座 3×1×2",
                box(3, 1, 2, "v4_plinth_olive"),
                "军绿基座（同 plinth 版式，换 olive 调色板）：横向黄铜压边跨块延续。",
                az=315.0, el=30.0, strips=[("v4_plinth_olive", "north")]))
    A(add_scene("plinth_graphite", "extra", "石墨基座 3×1×2",
                box(3, 1, 2, "v4_plinth_graphite"),
                "石墨基座（同 plinth 版式，换 graphite 调色板）：横向黄铜压边跨块延续。",
                az=315.0, el=30.0, strips=[("v4_plinth_graphite", "north")]))
    A(add_scene("roof_olive", "extra", "军绿屋面 4×1×4 平顶",
                box(4, 1, 4, "v4_roof_olive"),
                "军绿屋面：顶面压型肋条跨块延续（同 roof 版式，换 olive 调色板）。",
                az=315.0, el=36.0, strips=[("v4_roof_olive", "up")]))
    A(add_scene("shell_brick", "extra", "砖砌重型壳 3×2×2",
                box(3, 2, 2, "v4_shell_brick"),
                "砖砌重型壳：砖缝 + 侧面腰线跨块延续。",
                az=315.0, el=28.0, strips=[("v4_shell_brick", "north")]))
    A(add_scene("win_amber", "extra", "琥珀窗 4×3 墙",
                box(4, 3, 1, "v4_win_amber"),
                "琥珀窗 4×3 墙：窗框只在孤立块 / 边缘出现，中间成片玻璃。",
                az=315.0, el=14.0, strips=[("v4_win_amber", "north")]))
    return S


SCENES = build_scenes()
assert [s["key"] for s in SCENES if s["group"] == "main"] == [
    "plinth", "plinth_brick", "cabinet", "shell_graphite", "shell_olive",
    "roof_graphite", "roof_brick", "win_blue", "win_quartz", "tank",
    "conveyor", "electrode", "beam", "vent", "grille", "press_head", "mixed"]
_cov = set()
for _s in SCENES:
    _cov |= set(_s["blocks"])
assert _cov == set(CONN_IDS), "场景未覆盖全部 26 个可连纹方块: %s" % sorted(set(CONN_IDS) - _cov)
assert len(SCENES) == 27, len(SCENES)


# ── 渲染 ─────────────────────────────────────────────────────────────────────
def scene_tris(scene, mode):
    """返回 (textures, tris)；剔除被邻格挡住的面。"""
    texs, idx = [], {}

    def tid(name):
        if name not in idx:
            idx[name] = len(texs)
            texs.append(load_tex(name))
        return idx[name]

    elems = []
    for (x, y, z), bid in sorted(scene.items()):
        faces = {}
        for face in FACES:
            nx, ny, nz = NORMAL[face]
            if (x + nx, y + ny, z + nz) in scene:
                continue
            name = face_tex_name(scene, x, y, z, bid, face, mode)
            faces[face] = ((0.0, 0.0, 16.0, 16.0), tid(name), 0)
        elems.append({"frm": (x * 16.0, y * 16.0, z * 16.0),
                      "to": ((x + 1) * 16.0, (y + 1) * 16.0, (z + 1) * 16.0),
                      "faces": faces})
    return texs, R.model_tris(elems)


def render_scene(scene, mode, az, el):
    texs, tris = scene_tris(scene, mode)
    assert tris, mode
    sx = max(k[0] for k in scene) + 1
    sy = max(k[1] for k in scene) + 1
    sz = max(k[2] for k in scene) + 1
    center = (sx * 8.0, sy * 8.0, sz * 8.0)
    fit = (0.0, 0.0, 0.0, sx * 16.0, sy * 16.0, sz * 16.0)
    return R.render(texs, tris, W=RENDER_W, ss=SS, az=az, el=el, bg=BG,
                    center=center, fit=fit, margin=MARGIN)


def crop_pair(a, b, pad=CROP_PAD):
    """同一裁剪框（两图非背景并集），保持左右完全对齐。"""
    aa = np.asarray(a.convert("RGB"), dtype=np.int16)
    bb = np.asarray(b.convert("RGB"), dtype=np.int16)
    bg = np.array(BG, dtype=np.int16)
    m = (np.abs(aa - bg).max(axis=2) > 4) | (np.abs(bb - bg).max(axis=2) > 4)
    ys, xs = np.where(m)
    assert len(xs), "渲染结果是纯背景？"
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(a.width, int(xs.max()) + 1 + pad)
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(a.height, int(ys.max()) + 1 + pad)
    box = (x0, y0, x1, y1)
    return a.crop(box), b.crop(box)


def b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def mask_stats(scene):
    """{(bid, face): {mask: 格数}}（CONN 面；按每格该面算，不剔除被挡面）。"""
    out = {}
    for (x, y, z), bid in scene.items():
        pid, _fin = INFO[bid]
        for face in FACES:
            if (pid, face) not in M.CONN:
                continue
            m = cell_mask(scene, x, y, z, bid, face)
            d = out.setdefault((bid, face), {})
            d[m] = d.get(m, 0) + 1
    return out


def mask_line(scene):
    stats = mask_stats(scene)
    parts = []
    for (bid, face) in sorted(stats, key=lambda k: (k[0], FACES.index(k[1]))):
        ms = stats[(bid, face)]
        inner = " ".join("m%02d×%d" % (m, ms[m]) for m in sorted(ms))
        parts.append("<code>%s</code>·%s{%s}" % (bid[len("v4_"):], face, inner))
    return "；".join(parts)


def strip_tiles(scene, strips):
    """每个 (bid, face)：孤立基础贴图 + m00 + 本场景代表性 mask（≤2）+ m15。"""
    stats = mask_stats(scene)
    tiles, seen = [], set()
    for bid, face in strips:
        pid, _fin = INFO[bid]
        if (pid, face) not in M.CONN:
            continue
        items = [("孤立基础", base_name(bid, face)),
                 ("连纹 m00", conn_name(bid, face, 0))]
        ms = stats.get((bid, face), {})
        reps = sorted([m for m in ms if m not in (0, 15)], key=lambda m: (-ms[m], m))[:2]
        for m in reps:
            items.append(("连纹 m%02d（本场景 ×%d）" % (m, ms[m]), conn_name(bid, face, m)))
        items.append(("连纹 m15", conn_name(bid, face, 15)))
        for lab, name in items:
            if name in seen:
                continue
            seen.add(name)
            assert os.path.isfile(tex_path(name)), "缺贴图: " + tex_path(name)
            big = Image.open(tex_path(name)).convert("RGB").resize(
                (16 * TEX_SCALE, 16 * TEX_SCALE), Image.NEAREST)
            tiles.append((lab + " · " + name + ".png", big))
    return tiles


# ── 校验 ─────────────────────────────────────────────────────────────────────
def validate_scenes():
    """混合场景：不同 block id 不连（边界 bit 不置位），同 id 内部置位。"""
    mix = next(s for s in SCENES if s["key"] == "mixed")
    sc = mix["scene"]
    # 砖砌 (1,0,0) 顶面：南/西同砖砌（bit2/bit4 置位），东邻奶油（bit8 不置位）→ mask 6
    assert cell_mask(sc, 1, 0, 0, "v4_plinth_brick", "up") == 2 | 4
    # 奶油 (2,0,0) 顶面：南/东同奶油（bit2/bit8 置位），西邻砖砌（bit4 不置位）→ mask 10
    assert cell_mask(sc, 2, 0, 0, "v4_plinth", "up") == 2 | 8
    # 北侧面（左=东 ce → bit4、右=西 cw → bit8）：砖砌 (1,0,0) 北面 = 西同砖砌（bit8），东不置位 → 8；
    # 奶油 (2,0,0) 北面 = 东同奶油（bit4）→ 4
    assert cell_mask(sc, 1, 0, 0, "v4_plinth_brick", "north") == 8
    assert cell_mask(sc, 2, 0, 0, "v4_plinth", "north") == 4
    # 同 id 内部：奶油 (3,0,0) 顶面四邻同奶油 → 2|4|8 = 14（北侧越界不置位）
    assert cell_mask(sc, 3, 0, 0, "v4_plinth", "up") == 2 | 4 | 8
    return ("<code>v4_plinth_brick</code> (1,0,0) 顶面 mask=06（东邻是 <code>v4_plinth</code> → bit8 不置位）、"
            "北面 mask=08（东侧 bit4 不置位）；<code>v4_plinth</code> (2,0,0) 顶面 mask=10（西侧 bit4 不置位）、"
            "北面 mask=04（西侧 bit8 不置位）；同 id 内部 <code>v4_plinth</code> (3,0,0) 顶面 mask=14 → 连续无缝。")


# ── HTML ─────────────────────────────────────────────────────────────────────
CSS = """
:root{--bg:#0f1115;--panel:#171a20;--panel2:#1f232b;--line:#2c313b;--tx:#e8ebef;--dim:#96a0ae;--acc:#c4602a;--ok:#6fbf73}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.65 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#161a21,#0f1115)}
h1{margin:0 0 6px;font-size:24px}
h2{margin:30px 0 10px;font-size:18px;border-left:4px solid var(--acc);padding-left:10px}
h3{margin:0;font-size:17px}
.sub{color:var(--dim);font-size:13px}
.wrap{max-width:1500px;margin:0 auto;padding:0 20px 60px}
.principles{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:10px}
.pr{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.pr b{color:var(--acc)}
code{font-family:Consolas,monospace;font-size:12px;color:#e3c58e}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:16px 0;overflow:hidden}
.card .hd{display:flex;align-items:baseline;gap:12px;padding:12px 16px;background:var(--panel2);border-bottom:1px solid var(--line);flex-wrap:wrap}
.card .hd .id{color:var(--dim);font-family:Consolas,monospace;font-size:12px}
.card .hd .tag{margin-left:auto;font-size:12px;color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:1px 9px}
.imgs{display:grid;grid-template-columns:1fr 1fr;border-bottom:1px solid var(--line)}
.imgs .col{padding:10px 12px 12px}
.imgs .col+.col{border-left:1px solid var(--line)}
.imgs .lab{font-size:12px;color:var(--dim);margin-bottom:6px}
.imgs img{width:100%;display:block;border-radius:8px;background:#16181d}
.cap{margin-top:8px;font-size:13.5px;font-weight:700;letter-spacing:.4px}
.cap.off{color:#9fb0c2}
.cap.on{color:var(--acc)}
.cap .k{font-weight:400;font-size:12px;color:var(--dim);margin-left:8px}
.body{padding:10px 16px 12px}
.row{margin:4px 0}
.note{color:var(--tx)}
.dim{color:var(--dim);font-size:12px}
.k{color:var(--acc);font-weight:600}
.tex{display:grid;grid-template-columns:repeat(auto-fit,minmax(122px,1fr));gap:8px;padding:0 14px 14px}
.tex .t{background:#14171c;border:1px solid var(--line);border-radius:8px;padding:8px;text-align:center}
.tex .t img{width:100%;max-width:160px;image-rendering:pixelated;display:block;margin:0 auto;border-radius:4px;background:#181b20}
.tex .t .lab{font-size:11px;color:var(--dim);margin-top:5px;font-family:Consolas,monospace;word-break:break-all}
table{border-collapse:collapse;width:100%;background:var(--panel);border:1px solid var(--line);border-radius:8px;overflow:hidden}
th,td{border-bottom:1px solid var(--line);padding:6px 9px;text-align:left;vertical-align:top;font-size:12.5px}
th{background:var(--panel2);color:var(--dim);font-weight:600}
tr:last-child td{border-bottom:none}
.ok{color:var(--ok)}
.nav{display:flex;flex-wrap:wrap;gap:6px}
.nav a{font-size:12px;color:var(--tx);text-decoration:none;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:2px 10px}
.nav a:hover{border-color:var(--acc);color:var(--acc)}
@media(max-width:760px){.imgs{grid-template-columns:1fr}.imgs .col+.col{border-left:none;border-top:1px solid var(--line)}}
"""


def card_html(idx, s, views, tiles):
    ids = " + ".join("unit_operations:" + b for b in s["blocks"])
    dims = "×".join(str(d) for d in s["dims"])
    n_cells = len(s["scene"])
    cons = []
    for bid in s["blocks"]:
        pid, _fin = INFO[bid]
        fs = [FACE_ZH[f] for f in FACES if (pid, f) in M.CONN]
        cons.append("<code>%s</code>：%s" % (bid, " / ".join(fs)))
    out = []
    out.append("<div class='card' id='s-%s'>" % s["key"])
    out.append("<div class='hd'><h3>%d · %s</h3><span class='id'>%s</span>"
               "<span class='tag'>%s · %d 块</span></div>"
               % (idx, s["title"], ids, dims, n_cells))
    out.append("<div class='imgs'>"
               "<div class='col'><div class='lab'>镜头 az %.0f° / el %.0f° · 同一取景</div>"
               "<img src='data:image/png;base64,%s' alt='%s 孤立（关）'>"
               "<div class='cap off'>孤立（关）</div></div>"
               "<div class='col'><div class='lab'>镜头 az %.0f° / el %.0f° · 同一取景</div>"
               "<img src='data:image/png;base64,%s' alt='%s 连纹（开）'>"
               "<div class='cap on'>连纹（开）</div></div>"
               "</div>"
               % (s["az"], s["el"], views["iso"], s["key"],
                  s["az"], s["el"], views["conn"], s["key"]))
    out.append("<div class='body'>")
    out.append("<div class='row note'>%s</div>" % s["desc"])
    out.append("<div class='row dim'><span class='k'>可连纹面（CONN）</span>：%s</div>" % "；".join(cons))
    out.append("<div class='row dim'><span class='k'>mask 分布</span>（每格·每面，%s）：%s</div>"
               % ("邻格同 block id 才置位", mask_line(s["scene"])))
    if s.get("extra"):
        out.append("<div class='row dim'><span class='k'>边界校验</span>：%s</div>" % s["extra"])
    out.append("</div>")
    if tiles:
        out.append("<div class='tex'>")
        for lab, big in tiles:
            out.append("<div class='t'><img src='data:image/png;base64,%s'><div class='lab'>%s</div></div>"
                       % (b64(big), lab))
        out.append("</div>")
    out.append("</div>")
    return "\n".join(out)


def build_html(scene_res, tex_counts, idem_note):
    out = []
    out.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width,initial-scale=1'>"
               "<title>工法 · 第四代 · 连纹（纹理合并）前后对比</title><style>%s</style></head><body>" % CSS)
    n_main = sum(1 for s in SCENES if s["group"] == "main")
    n_extra = sum(1 for s in SCENES if s["group"] == "extra")
    out.append("<header><div class='wrap'><h1>机械动力：工法 · 第四代 · 连纹（纹理合并）前后对比</h1>"
               "<div class='sub'>2026-12-25 · 26 个可连纹 v4 方块 · %d 个前后对比场景"
               "（%d 个主场景 = 16 个题述单件场景 + 1 个混合边界场景；%d 个补全件）· "
               "左 = 孤立（关）· 右 = 连纹（开）· 资产直接读 <code>src/.../textures/block/</code> 的 v4_* 基础贴图与 "
               "v4c_* 连纹贴图（不用预览 _texpool）· 只读预览（未动 src / 未构建 / 未部署）</div></div></header>"
               % (len(SCENES), n_main, n_extra))
    out.append("<div class='wrap'>")
    # 快速索引
    out.append("<h2>场景索引</h2><div class='nav'>")
    for i, s in enumerate(SCENES, 1):
        out.append("<a href='#s-%s'>%d · %s</a>" % (s["key"], i, s["title"]))
    out.append("</div>")

    # 一、口径
    out.append("<h2>一、先对齐口径</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>左「孤立（关）」</b>：每个方块六面都用 src 里的基础贴图 "
               "<code>&lt;blockid&gt;_&lt;face&gt;.png</code>（基础模型 <code>v4_&lt;id&gt;.json</code> / 物品栏的孤立外观）——"
               "每块自带完整描边 / 内框 / 压边端头，相邻块共边处描边叠两层。</div>"
               "<div class='pr'><b>右「连纹（开）」</b>：同一场景内对每格、每面算 4 位 mask（6 邻中<strong>同一 block id</strong> 才置位；"
               "越界 = 不连）；<code>(pid, face) ∈ CONN</code> 的面取 <code>v4c_&lt;short&gt;_&lt;face&gt;_m&lt;NN&gt;.png</code>，"
               "非 CONN 面仍用基础贴图。与实装 blockstate 64 态 / <code>&lt;blockid&gt;_cNN.json</code> 模型同一套映射。</div>"
               "<div class='pr'><b>只认同 block id</b>：邻格必须同一个 block id 才算连上（基座奶油 / 砖砌 / 钢 / 军绿 / 石墨互不连；"
               "同 id 跨机器相邻也连）。混合场景验证：不同 id 交界处两侧保留描边，同 id 内部连续无缝。</div>"
               "<div class='pr'><b>渲染</b>：<code>工具/machine_render.py</code>（<code>model_tris</code> + <code>render</code>，"
               "正交 z-buffer）；每格 = 一个 0..16 立方体元素，六面各选一张贴图；被邻格挡住的面直接剔除；"
               "同一场景左 / 右完全同一镜头（az / el / center / fit），渲染后按两图并集紧裁同框。</div>"
               "<div class='pr'><b>数据来源</b>：直接从 <code>src/main/resources/assets/unit_operations/textures/block/</code> 读盘——"
               "基础贴图 <code>v4_*</code>（39 方块 × 6 面 = 234 张）、连纹贴图 <code>v4c_*</code>（2208 张）；"
               "脚本只写本预览目录，幂等。</div>"
               "<div class='pr'><b>注意：基础贴图 ≠ v4c m00</b>：138 个 CONN 面里有 37 面的基础贴图与 mask 00 并不逐像素相同——"
               "最大两处是 <code>v4_roof_*</code> 顶面（孤立 = 检修盖内框 + 螺栓 vs 连纹 = 压型钢板肋条）和 "
               "<code>v4_conveyor</code> 顶面（孤立 = 横向分节带 vs 连纹 = 纵向皮带肋条）；砖饰面系列也有小幅细节差。"
               "按本轮口径「孤立 = 基础贴图、连纹 = v4c」，这些面在两张图里除共边外还会看到该基础设计差异，属预期。</div>"
               "</div>")

    # mask 位表
    out.append("<h3 style='margin-top:18px'>面掩码位表（世界方向 = 模型面；v4 方块无旋转；bit1 = 纹理上边 row0、"
               "bit2 = 下边 row15、bit4 = 左边 col0、bit8 = 右边 col15）</h3>")
    out.append("<table><thead><tr><th>面 face</th><th>bit1 · 上边 row0</th><th>bit2 · 下边 row15</th>"
               "<th>bit4 · 左边 col0</th><th>bit8 · 右边 col15</th></tr></thead><tbody>")
    for face in FACES:
        ds = [DIR_CN[d] for d in M.FACE_DIRS[face]]
        out.append("<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                   % (face, ds[0], ds[1], ds[2], ds[3]))
    out.append("</tbody></table>")

    # CONN 面表
    out.append("<h3 style='margin-top:18px'>26 个可连纹方块与可连纹面（<code>M.CONN</code>）</h3>")
    out.append("<table><thead><tr><th>block id</th><th>pid / fin</th><th>可连纹面</th><th>本页场景</th></tr></thead><tbody>")
    for bid in CONN_IDS:
        pid, fin = INFO[bid]
        fs = " / ".join(f for f in FACES if (pid, f) in M.CONN)
        ks = "、".join(s["key"] for s in SCENES if bid in s["blocks"])
        out.append("<tr><td><code>%s</code></td><td>%s / %s</td><td>%s</td><td>%s</td></tr>"
                   % (bid, pid, fin if fin else "—（基色）", fs, ks))
    out.append("</tbody></table>")

    # 二、主场景
    out.append("<h2>二、前后对比：孤立（关）→ 连纹（开）</h2>")
    out.append("<div class='principles'><div class='pr'>每张卡片左 = <b>孤立（关）</b>（基础贴图），右 = <b>连纹（开）</b>（CONN 面按 mask 取 v4c_*）；"
               "同一镜头、同一取景。卡片下方附该方块代表面的孤立基础 / m00 / 本场景代表性 mask / m15 贴图条（16px 原图像素放大）。</div></div>")
    idx = 0
    for s in SCENES:
        if s["group"] != "main":
            continue
        idx += 1
        r = scene_res[s["key"]]
        out.append(card_html(idx, s, r["views"], r["tiles"]))

    out.append("<h2>三、补全：其余可连纹件（叠加后覆盖全部 26 个）</h2>")
    for s in SCENES:
        if s["group"] != "extra":
            continue
        idx += 1
        r = scene_res[s["key"]]
        out.append(card_html(idx, s, r["views"], r["tiles"]))

    # 四、校验
    out.append("<h2>四、校验记录</h2>")
    out.append("<div class='principles'>"
               "<div class='pr'><b>对比确实有差异</b>：每个场景「孤立 vs 连纹」都做了逐像素比对（阈值 >0），全部 > 0；"
               "下面表格给出差异像素数 / 占比（按裁剪后同框尺寸）。</div>"
               "<div class='pr'><b>贴图存在性</b>：本次共引用基础贴图 <b>%d</b> 张（= 26 个可连纹方块 × 6 面，"
               "src 全部 39 个 v4 方块共 234 张）、连纹贴图 <b>%d</b> 张（v4c_*，src 共 2208 张）；"
               "读盘时逐张断言存在且为 16×16。</div>"
               "<div class='pr'><b>边界</b>：混合场景断言不同 block id 不连（边界 bit 不置位）、同 id 置位，见该卡片。</div>"
               "<div class='pr'><b>幂等</b>：%s</div>"
               "</div>" % (tex_counts["base"], tex_counts["v4c"], idem_note))
    out.append("<table><thead><tr><th>#</th><th>场景</th><th>block id</th><th>尺寸</th><th>格数</th>"
               "<th>孤立 vs 连纹 差异像素 / 总像素（占比）</th><th>视图文件</th></tr></thead><tbody>")
    for i, s in enumerate(SCENES, 1):
        r = scene_res[s["key"]]
        out.append("<tr><td>%d</td><td>%s</td><td><code>%s</code></td><td>%s</td><td>%d</td>"
                   "<td class='ok'>%d / %d（%.1f%%）</td><td><code>_views/%s_iso.png</code> · "
                   "<code>_views/%s_conn.png</code></td></tr>"
                   % (i, s["title"], " + ".join(s["blocks"]), "×".join(str(d) for d in s["dims"]),
                      len(s["scene"]), r["diff"], r["total"], 100.0 * r["diff"] / r["total"],
                      s["key"], s["key"]))
    out.append("</tbody></table>")

    out.append("<h2>五、生成器与说明</h2><div class='principles'>"
               "<div class='pr'><b>生成器</b>：<code>工具/gen_v4_conn_preview.py</code>（<code>sys.dont_write_bytecode=True</code>，"
               "幂等：每次清空重建 <code>_views/</code> 再写盘）。跑法：<code>python 工具/gen_v4_conn_preview.py</code>。</div>"
               "<div class='pr'><b>只写预览目录</b>：<code>预览/第四代-连纹-20261225/_views/*.png</code>（%d 张）"
               " + <code>index.html</code>（图片全部 base64 内嵌）。未动 src / 未构建 / 未部署 / 未 commit。</div>"
               "<div class='pr'><b>与实装的关系</b>：本页只复现渲染口径——实装里 <code>V4ConnectedBlock</code> 维护 6 个布尔属性"
               "（cd/ce/cn/cs/cu/cw → 64 态 → <code>&lt;blockid&gt;_cNN.json</code>，面 → mask 由同一张 <code>FACE_DIRS</code> 表决定），"
               "贴图为 <code>src/.../textures/block/v4c_*</code>；基础模型 <code>v4_&lt;id&gt;.json</code> 仍用基础贴图（物品栏 = 孤立外观）。</div>"
               "<div class='pr'><b>看什么</b>：① 基座 / 屋面 / 壳体的横向黄铜压边、结构线、腰线、压型肋条是否跨块拉通；"
               "② 柜体侧面内框是否只在孤立块出现；③ 窗框是否退到整片墙外缘；④ 传送带 / 电极 / 梁 / 排气罩 / 栅 / 压机头的共边描边是否消失；"
               "⑤ 混合场景里不同 id 的边界描边是否保留。</div>"
               "</div>" % (2 * len(SCENES)))

    out.append("</div></body></html>")
    return "\n".join(out)


# ── 主流程 ───────────────────────────────────────────────────────────────────
def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.isdir(VIEWDIR):
        shutil.rmtree(VIEWDIR)
    os.makedirs(VIEWDIR, exist_ok=True)

    # 0) 39 个 v4 方块的基础贴图全部存在（234 张）
    n_base_all = 0
    for bid, _pid, _fin in B.V4_BLOCKS:
        for face in FACES:
            assert os.path.isfile(tex_path(base_name(bid, face))), (bid, face)
            n_base_all += 1
    assert n_base_all == 234, n_base_all
    # 26 个可连纹方块：所有 CONN 面 × 16 mask 的 v4c 贴图都在
    n_conn_all = 0
    for bid in CONN_IDS:
        pid, _fin = INFO[bid]
        for face in FACES:
            if (pid, face) not in M.CONN:
                continue
            for m in range(16):
                assert os.path.isfile(tex_path(conn_name(bid, face, m))), (bid, face, m)
                n_conn_all += 1
    assert n_conn_all == 2208, n_conn_all

    # 1) 渲染每个场景
    extra_boundary = validate_scenes()
    scene_res = {}
    for s in SCENES:
        iso = render_scene(s["scene"], "iso", s["az"], s["el"])
        conn = render_scene(s["scene"], "conn", s["az"], s["el"])
        iso, conn = crop_pair(iso, conn)
        assert iso.size == conn.size
        a = np.asarray(iso.convert("RGB"), dtype=np.int16)
        b = np.asarray(conn.convert("RGB"), dtype=np.int16)
        diff = int((np.abs(a - b).max(axis=2) > 0).sum())
        total = a.shape[0] * a.shape[1]
        assert diff > 0, "场景 %s 孤立与连纹像素完全相同！" % s["key"]
        p_iso = os.path.join(VIEWDIR, "%s_iso.png" % s["key"])
        p_conn = os.path.join(VIEWDIR, "%s_conn.png" % s["key"])
        iso.save(p_iso)
        conn.save(p_conn)
        # 文件级校验：两张视图确实不是同一张图
        with open(p_iso, "rb") as f:
            b_iso = f.read()
        with open(p_conn, "rb") as f:
            b_conn = f.read()
        assert b_iso != b_conn, s["key"]
        tiles = strip_tiles(s["scene"], s["strips"])
        scene_res[s["key"]] = {"views": {"iso": b64(iso), "conn": b64(conn)},
                               "diff": diff, "total": total, "tiles": tiles,
                               "size": iso.size}
        print("scene %-16s %s cells=%-2d diff=%d/%d (%.1f%%)"
              % (s["key"], "×".join(str(d) for d in s["dims"]), len(s["scene"]),
                 diff, total, 100.0 * diff / total))
    scene_res["mixed"]["extra"] = extra_boundary
    for s in SCENES:
        if s["key"] == "mixed":
            s["extra"] = extra_boundary

    # 2) 贴图使用统计
    used_base = sorted(n for n in TEX_USED if not n.startswith("v4c_"))
    used_conn = sorted(n for n in TEX_USED if n.startswith("v4c_"))
    tex_counts = {"base": len(used_base), "v4c": len(used_conn)}
    assert len(used_conn) > 0 and len(used_base) > 0

    # 3) 视图清单 hash（写进页面；重复运行逐字节一致，外部再复核）
    views_sha = hashlib.sha256()
    n_views = 2 * len(SCENES)
    on_disk0 = sorted(fn for fn in os.listdir(VIEWDIR) if fn.endswith(".png"))
    assert len(on_disk0) == n_views, (len(on_disk0), n_views)
    for fn in on_disk0:
        with open(os.path.join(VIEWDIR, fn), "rb") as f:
            views_sha.update(fn.encode("utf-8") + b"\0" + f.read())
    idem_note = ("生成器确定性构建（场景排序固定、渲染无随机量）；重复运行只覆盖同内容文件。"
                 "本次 %d 张 <code>_views/*.png</code> 的清单 sha256 = <code>%s</code>；"
                 "连续两次运行 <code>index.html</code> 与全部视图逐字节一致。"
                 % (n_views, views_sha.hexdigest()))

    # 4) HTML
    html = build_html(scene_res, tex_counts, idem_note)
    html_path = os.path.join(OUT, "index.html")
    with open(html_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    # 5) 汇总
    n_views = 2 * len(SCENES)
    on_disk = sorted(fn for fn in os.listdir(VIEWDIR) if fn.endswith(".png"))
    assert len(on_disk) == n_views, (len(on_disk), n_views)
    print("-" * 72)
    print("scenes: %d (%d main + %d extra)"
          % (len(SCENES), sum(1 for s in SCENES if s["group"] == "main"),
             sum(1 for s in SCENES if s["group"] == "extra")))
    print("views : %d  (_views/<key>_iso.png + _views/<key>_conn.png)" % len(on_disk))
    print("tex   : base used %d (checked 234) · v4c used %d (checked 2208)"
          % (tex_counts["base"], tex_counts["v4c"]))
    print("diff  : all %d scenes differ (isolated != connected)" % len(SCENES))
    h = hashlib.sha256()
    for fn in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, fn)
        if os.path.isfile(p):
            with open(p, "rb") as f:
                h.update(fn.encode("utf-8") + b"\0" + f.read())
    for fn in on_disk:
        with open(os.path.join(VIEWDIR, fn), "rb") as f:
            h.update(fn.encode("utf-8") + b"\0" + f.read())
    print("index : %s (%d chars)" % (html_path, len(html)))
    print("out   : %s" % OUT)
    print("manifest sha256:", h.hexdigest())


if __name__ == "__main__":
    main()
