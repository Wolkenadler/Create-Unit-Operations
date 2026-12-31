# -*- coding: utf-8 -*-
"""
gas_bottle_lib.py -- the ITEM half of the gas storage round: a hand-held
"gas bottle" (气瓶), the gas analogue of a bucket.

ASCII-only. Chinese text lives in tank2_texts.json.

Per-gas look comes from NeoForge's neoforge:fluid_container loader, exactly
like this project's coolant_bucket / copper_sulfate_bucket:
  base  = the bottle sprite (the metal)          <- drawn here
  fluid = a WINDOW MASK sprite (white = fluid)   <- drawn here
The fluid's own still texture (chlorine muted yellow-green / hydrogen pale)
shows through the mask at runtime, so one item reads as any gas.

Three bottle shapes, same cream / steel / brass / gas-window language as the
block tanks, so both forms read as one thing.
"""

import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gas_pipe_lib as GPL
# 🔴 2026-10-06 用户拍板：气体网络贴图走**候选 C「我们的干净语法」**。
#    C 的唯一实现在 工具/gas_clean_c.py。
#    ⚠️ 本文件就是气瓶 sprite 的**真值源**（见下方 land() 的沿革）：src 里那几张
#       gas_bottle_*.png **此前没有任何生成器在写**，是手工从 预览/储气罐选型/mc/
#       折进 src 的。本轮补上写口，把它钉成单一真相源。
import gas_clean_c as GC

CREAM = GPL.CREAM
CREAM_HI = GPL.CREAM_HI
CREAM_MID = GPL.CREAM_MID
CREAM_LO = GPL.CREAM_LO
CREAM_DEEP = GPL.CREAM_DEEP
STEEL = GPL.STEEL
STEEL_HI = GPL.STEEL_HI
STEEL_LO = GPL.STEEL_LO
STEEL_DEEP = GPL.STEEL_DEEP
BRASS = GPL.BRASS
BRASS_HI = GPL.BRASS_HI
BRASS_LO = GPL.BRASS_LO
BRASS_DK = GPL.BRASS_DK
ORANGE = GPL.ORANGE
ORANGE_LO = GPL.ORANGE_LO
CHAR = GPL.CHAR
CHAR_DEEP = GPL.CHAR_DEEP
CLEAR = (0, 0, 0, 0)
WHITE = (255, 255, 255, 255)
S = 16


def _new():
    return Image.new("RGBA", (S, S), CLEAR)


def _rect(im, x0, y0, x1, y1, c):
    px = im.load()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[x, y] = c


def _row(im, y, x0, x1, c):
    _rect(im, x0, y, x1, y, c)


def _col(im, x, y0, y1, c):
    _rect(im, x, y0, x, y1, c)


def _px(im, x, y, c):
    im.load()[x, y] = c


def _shade_cols(im, x0, x1, y0, y1):
    """A left-lit cream cylinder: bright left edge, deep right edge."""
    _col(im, x0, y0, y1, CREAM_HI)
    _col(im, x0 + 1, y0, y1, CREAM_MID)
    _col(im, x1 - 1, y0, y1, CREAM_LO)
    _col(im, x1, y0, y1, CREAM_DEEP)
    _rect(im, x0 + 2, y0, x1 - 2, y1, CREAM)


# --------------------------------------------------------------- bottle bodies
def bottle_b1():
    """Domed-top cylinder: the classic welding-gas bottle."""
    base, mask = _new(), _new()
    _rect(base, 6, 0, 9, 1, BRASS)                  # valve wheel
    _rect(base, 7, 1, 8, 2, BRASS_LO)
    _rect(base, 7, 2, 8, 3, STEEL)                 # neck
    _rect(base, 7, 3, 8, 4, STEEL_LO)
    _rect(base, 5, 4, 10, 4, CREAM_HI)             # shoulder
    _rect(base, 4, 5, 11, 13, CREAM)               # body
    _shade_cols(base, 4, 11, 5, 13)
    _rect(base, 4, 14, 11, 15, STEEL)              # base ring
    _row(base, 14, 4, 11, STEEL_HI)
    _row(base, 15, 4, 11, STEEL_LO)
    _rect(base, 6, 5, 9, 13, CHAR_DEEP)            # window recess
    _rect(mask, 6, 6, 9, 12, WHITE)                # window mask
    _rect(base, 6, 6, 9, 12, CHAR)                 # recess floor
    _rect(base, 6, 8, 9, 8, ORANGE_LO)             # a tick on the glass
    return base, mask


def bottle_b2():
    """Caged valve: shoulder + a steel carry cage over the valve."""
    base, mask = _new(), _new()
    _rect(base, 5, 1, 10, 2, STEEL)                # cage top bar
    _col(base, 5, 1, 5, STEEL_LO)
    _col(base, 10, 1, 5, STEEL_LO)
    _rect(base, 5, 3, 10, 3, STEEL)                # cage ring
    _rect(base, 7, 3, 8, 5, BRASS)                 # valve stem (through cage)
    _rect(base, 6, 2, 9, 2, BRASS_LO)
    _rect(base, 5, 5, 10, 5, CREAM_HI)             # shoulder
    _rect(base, 4, 6, 11, 13, CREAM)               # body
    _shade_cols(base, 4, 11, 6, 13)
    _rect(base, 4, 14, 11, 15, STEEL)              # base ring
    _row(base, 14, 4, 11, STEEL_HI)
    _row(base, 15, 4, 11, STEEL_LO)
    _rect(base, 6, 7, 9, 12, CHAR_DEEP)            # window recess
    _rect(mask, 6, 7, 9, 12, WHITE)
    _rect(base, 6, 7, 9, 12, CHAR)
    _col(base, 6, 7, 12, STEEL_LO)                 # window bezel
    _col(base, 9, 7, 12, STEEL_LO)
    return base, mask


def bottle_b3():
    """Squat cylinder: a short, wide bottle with a horizontal window."""
    base, mask = _new(), _new()
    _rect(base, 6, 1, 9, 3, BRASS)                 # valve
    _rect(base, 7, 3, 8, 4, BRASS_LO)
    _rect(base, 5, 4, 10, 5, STEEL)                # collar
    _rect(base, 3, 5, 12, 13, CREAM)               # wide body
    _shade_cols(base, 3, 12, 5, 13)
    _rect(base, 3, 14, 12, 15, STEEL)              # base ring
    _row(base, 14, 3, 12, STEEL_HI)
    _row(base, 15, 3, 12, STEEL_LO)
    _rect(base, 4, 7, 11, 11, CHAR_DEEP)           # window recess
    _rect(mask, 5, 8, 10, 10, WHITE)               # window mask
    _rect(base, 5, 8, 10, 10, CHAR)
    _row(base, 6, 5, 10, ORANGE_LO)                # tick
    return base, mask


BOTTLES = {
    "b1": (bottle_b1, "圆顶气瓶"),
    "b2": (bottle_b2, "护笼气瓶"),
    "b3": (bottle_b3, "矮胖气瓶"),
}


def make(kind):
    """出货口径的 sprite：**base 过一遍候选 C 的干净化**，mask 原样。

    🔴 为什么 mask **不洗** —— 它不是美术，是一张**功能遮罩**：白色处 =
       `neoforge:fluid_container` 把流体 still 贴图染上去的地方（运行时上色）。
       跑 C 会命中第③条「珐琅缝」：mask 最下一行会被压暗到 ~(230,230,230)，
       于是 `check_bottle_window.py` 的 W8 前提「窗片朝外面是**实心纯白**」就被
       悄悄破掉了（那条判据只看 alpha bbox，看不出来 ⇒ 又一个假绿形态）。
       ⇒ 机制上就把它排除在射程外，并在 工具/gas_clean_c.py 的 selftest B 段
         如实登记「哪些格子是本轮不碰的」。

    🔴 make() 里洗干净化而不是在 land() 里洗 —— 这样**所有**下游（预览树
       `gen_gas_tank_v2.py` 出的 mc 镜像、land() 落 src）拿到的都是同一张干净图，
       不存在「预览干净、出货脏」的双口径。
    """
    fn, _cn = BOTTLES[kind]
    base, mask = fn()
    return GC.clean_image(base, GC.GAS_BOTTLE_DARK), mask


# ------------------------------------------------------------------- preview
GAS_RAMP = {
    "empty": None,
    "chlorine": ((135, 145, 93), (157, 167, 115), (114, 124, 74), (88, 96, 56)),
    "hydrogen": ((186, 195, 196), (208, 217, 218), (163, 173, 175), (126, 136, 138)),
}


def preview(base, mask, gas, scale=14):
    """Render one bottle at `scale`: the base sprite, with the window region
    filled by the gas colour (what the fluid_container layer does at runtime)."""
    im = base.copy()
    if gas != "empty":
        base_c, hi_c, lo_c, dk_c = GAS_RAMP[gas]
        mp = mask.load()
        px = im.load()
        ys = [y for y in range(S) for x in range(S) if mp[x, y][3] >= 128]
        if ys:
            y0, y1 = min(ys), max(ys)
            span = max(y1 - y0, 1)
            for y in range(S):
                for x in range(S):
                    if mp[x, y][3] < 128:
                        continue
                    t = (y - y0) / float(span)          # 0 top .. 1 bottom
                    c = hi_c if t < 0.18 else (base_c if t < 0.72 else (lo_c if t < 0.92 else dk_c))
                    px[x, y] = (c[0], c[1], c[2], 255)
    return im.resize((S * scale, S * scale), Image.NEAREST)


def model_json(kind, tex_ns="unit_operations"):
    """The neoforge:fluid_container item model. Default fluid is minecraft:empty
    so an EMPTY bottle shows no gas (the filled gas comes from the stack)."""
    return {
        "loader": "neoforge:fluid_container",
        "parent": "neoforge:item/default",
        "fluid": "minecraft:empty",
        "textures": {
            "base": "%s:item/gas_bottle_%s" % (tex_ns, kind),
            "fluid": "%s:item/gas_bottle_%s_win" % (tex_ns, kind),
        },
    }


# --------------------------------------------------------------- src 写入口
# 🔴 2026-10-06 补的写口 —— 逐字留沿革（这是本轮「落盘方式异常」的一处实证）
#    `git` 与全仓 grep 实测：**没有任何生成器**往
#      src/.../textures/{block,item}/gas_bottle_*.png 写过一个字节。
#    唯一会产 sprite 的是本文件；会把它写到盘上的只有 工具/gen_gas_tank_v2.py，
#    而它的落点是 `预览/储气罐选型/mc/...`（资源包镜像），**不是 src**。
#    ⇒ src 里那几张是**手工从预览镜像折进去的**（这正是主 agent 预警的那件事）。
#    下面的 land() 就是把这条手工路径换成一个**可重跑的写口**，让本文件成为
#    这几张图的**唯一真相源**。
SHIPPED_KIND = "b2"


def land(root=None, kind=SHIPPED_KIND, check_only=False):
    """把气瓶 sprite 按**出货口径**（make()，即已过 C 干净化）写进 src。

    🔴 只写**盘上已存在**的那三条路径（不新建文件 —— 本工程「宁可不写也不凭空
       造资源」）：
         textures/block/gas_bottle_b2.png      方块模型 "0" 槽在用（base）
         textures/item/gas_bottle_b2.png       孤儿（物品已改 3D），但 Java 自测
                                               ⑧ 有一条「必须在」的回归锁 ⇒ 同步写，
                                               与 block 那张**逐字相同**（历史如此）
         textures/item/gas_bottle_b2_win.png   方块模型 "1" 槽在用（**功能遮罩，
                                               不过 C**，原样写）
    ⚠️ b1/b3 那几张（item/gas_bottle*.png）**不在本写口射程内**：它们是更早一轮
       的物品精灵、现无任何引用方，本轮不碰（改了等于顺手改别人轮次的产物）。
    """
    here = os.path.dirname(os.path.abspath(__file__))
    root = root or os.path.dirname(here)
    base = os.path.join(root, "src", "main", "resources", "assets",
                        "unit_operations", "textures")
    base_img, mask_img = make(kind)
    jobs = [(os.path.join(base, "block", "gas_bottle_%s.png" % kind), base_img),
            (os.path.join(base, "item", "gas_bottle_%s.png" % kind), base_img),
            (os.path.join(base, "item", "gas_bottle_%s_win.png" % kind), mask_img)]
    for path, img in jobs:
        rel = os.path.relpath(path, root).replace("\\", "/")
        if not os.path.exists(path):
            print("[跳过] %s 不在盘上（本写口只更新已存在的路径）" % rel)
            continue
        if check_only:
            print("=== %s ===" % rel)
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        img.save(path, "PNG")
        print("wrote %s" % rel)
    return 0


if __name__ == "__main__":
    sys.exit(land(check_only="--check" in sys.argv))
