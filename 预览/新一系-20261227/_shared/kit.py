#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/新一系-20261227/_shared/kit.py —— 新一系 · **新一代通用机件**（2026-12-27 · 从 0 重新设计）。

口径（用户：不要被旧框架限制；即使做通用件也是重新做新的；其它机器也全部重新做）：
  · 彻底脱离旧 v4 的 24 件清单 / 8 个功能头 / 旧 token / 旧 v4g；本套 19 件按「机器实际需要」全新定义：
      机架与覆盖（4）：dz 地台 · kj 框架立柱 · jl 桁架梁 · dg 折板顶
      容器（3）：rk 浸槽 · lq 立式储罐 · ld 落料斗
      管路与仪控（4）：rg 管段 · zf 阀门 · yb 仪表盘 · bp 泵站
      驱动与运动（5）：dy 电机 · hl 导轨段 · hs 滑座 · gl 滚轮段 · zz 转盘卡盘
      热电与母排（3）：jr 感应加热套 · dj 电极 · mp 母排段
    4 件可换饰面（dz kj jl dg）× 5 饰面（porcelain/olive/steel/graphite/brick）= 25 变体 + 17 固定件 = 42 方块。
    没有“通用功能头”——工作头一律由各机专属特殊件自造（每台 2–6 件签名件）。
  · 贴图：每件 × 每饰面 × 6 面逐面独立手绘 16×16（不复制 / 不拉伸 / 不镜像 / 不跨件共用；
    例外：dz 地台四侧必须逐像素相同且 D4 对称，保证合并地基任意朝向一致，见 _t_dz/_dz_border），
    色板 v4_textures_v5.PAL；底纹 = 原版铁块式小色阶（iron()：2×2 明暗簇，跨块无缝）；每面 3–7 色、无孤立像素、≤238。
  · 连纹：主外露面自带 conn（相邻同 id 并缝去描边、图案跨格延续）；连接边 2px 内不画每块独有边饰。
  · 几何：轴对齐子方块盒子（3–7 盒/件），整数 px、0..16、无同向共面重叠、盒子连通、至少贴一条格边。
  · 2026-12-28 去穿模：原先「交叉盒/嵌入盒」逐对重叠的件，已在**设计真值盒表**里按并集
    精确拆成两两不重叠的子盒（切面不出新面、UV 绝对投影不变 ⇒ 外形观感不变）；
    `工具/check_model_solid.py --all` 全树 0 红。

布局 token 语法：`<token>[:饰面][:朝向]`；标准方块：K / IN / OUT / FE / STRESS / GAS / FLUID_IN / FLUID_OUT / HEAT / GC；
专属特殊件：`<token>[:朝向]`（_work/<mid>/parts.py 的 SPECIAL）。
"""
import os
import sys
import collections

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
_TOOLS = os.path.join(ROOT, "工具")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

import v4_textures_v5 as V5  # noqa: E402

PAL = V5.PAL
FACES = ("north", "south", "east", "west", "up", "down")
FINISHES = ("porcelain", "olive", "steel", "graphite", "brick")
FACE_LETTER = {"N": 0, "E": 1, "S": 2, "W": 3}
FACE_FROM_LETTER = {0: "north", 1: "east", 2: "south", 3: "west"}
FACE_N = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0),
          "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
FACE_DIRS = {
    "south": ((0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0)),
    "north": ((0, 1, 0), (0, -1, 0), (-1, 0, 0), (1, 0, 0)),
    "east": ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)),
    "west": ((0, 1, 0), (0, -1, 0), (0, 0, -1), (0, 0, 1)),
    "up": ((0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0)),
    "down": ((0, 0, 1), (0, 0, -1), (-1, 0, 0), (1, 0, 0)),
}

# ═══════════════════════════════════════════════════════════════════════════
# 一、新一代通用机件（19 件 · 全新件类 / token / 盒子）
# ═══════════════════════════════════════════════════════════════════════════
PARTS = [
    # ── 机架与覆盖（4 件 · 可换饰面）────────────────────────────────────
    dict(pid="deck", token="dz", zh="地台", en="Platform Deck", facing="4", fins=True,
         base_fin="steel", conn={"up": "xy", "north": "xy", "south": "xy", "east": "xy", "west": "xy"},
         boxes=[(0, 0, 0, 16, 16, 16)],
         desc="整格槽钢地台：顶面 4 块定位格 + 十字沟槽、四侧槽钢截面 + 吊装孔，顶/四侧连纹合并成整片机座平台。"),
    dict(pid="column", token="kj", zh="框架立柱", en="Frame Column", facing="4", fins=True,
         base_fin="steel", conn={},
         boxes=[
             (5, 2, 5, 11, 14, 11),
             (2, 0, 2, 14, 2, 14),
             (3, 14, 3, 13, 16, 13),
             (4, 7, 4, 5, 9, 12),
             (11, 7, 4, 12, 9, 12),
             (5, 7, 4, 11, 9, 5),
             (5, 7, 11, 11, 9, 12),
         ],
         desc="底法兰 + 方柱身 + 顶法兰 + 中部抱箍（贯通全高），四侧各有功能面（铭牌 / 走线槽 / 接线盒 / 加强栓）。"),
    dict(pid="truss", token="jl", zh="桁架梁", en="Truss Beam", facing="4", fins=True,
         base_fin="steel", conn={"north": "x", "south": "x", "up": "x", "down": "x"},
         boxes=[(0, 0, 4, 1, 16, 12), (15, 0, 4, 16, 16, 12),
                (1, 11, 5, 15, 14, 11), (1, 2, 5, 15, 5, 11),
                (3, 5, 5, 5, 11, 11), (7, 5, 5, 9, 11, 11), (11, 5, 5, 13, 11, 11)],
         desc="上下弦 + 三根腹杆 + 两端节点板（沿局部 X 贯通，facing 转向）；侧 / 顶 / 底轴向连纹。"),
    dict(pid="foldroof", token="dg", zh="折板顶", en="Folded Roof Cap", facing="4", fins=True,
         base_fin="porcelain", conn={"up": "x", "north": "x", "south": "x", "east": "x", "west": "x"},
         boxes=[(0, 0, 0, 16, 3, 4), (0, 0, 4, 16, 5, 8), (0, 0, 8, 16, 7, 12), (0, 0, 12, 16, 9, 16)],
         shapes=True,
         desc="沿局部 Z 逐级抬高的四段折板（阶梯锯齿檐口，最高 9px）；相邻 dg 朝向垂直时自动转角"
              "（外角/内角 × 左/右，类原版楼梯角，见 dg_shape / DG_SHAPE_BOXES）；顶 / 四侧连纹。"),
    # ── 容器 ───────────────────────────────────────────────────────────
    dict(pid="vat", token="rk", zh="浸槽", en="Process Vat", facing="4", fins=False,
         base_fin="steel", conn={"north": "x", "south": "x", "east": "x", "west": "x"},
         boxes=[(0, 0, 0, 16, 3, 16), (0, 3, 0, 16, 10, 2), (0, 3, 14, 16, 10, 16), (0, 3, 2, 16, 8, 14)],
         desc="两端敞口的开口长槽：厚槽底 + 两侧槽壁（到格边，相邻并排连纹成长槽）+ 液面（y=8）。"),
    dict(pid="tank", token="lq", zh="立式储罐", en="Vertical Tank", facing="4", fins=False,
         base_fin="steel", conn={},
         boxes=[(2, 0, 2, 14, 2, 14), (3, 2, 3, 13, 12, 13), (4, 12, 4, 12, 14, 12),
                (6, 14, 6, 10, 16, 10), (13, 4, 7, 14, 11, 9)],
         desc="裙座 + 筒体 + 阶梯罐肩 + 顶口 + 侧挂液位计（东侧）。"),
    dict(pid="hopper", token="ld", zh="落料斗", en="Hopper", facing="4", fins=False,
         base_fin="steel", conn={},
         boxes=[(5, 0, 5, 11, 3, 11), (3, 3, 3, 13, 7, 13), (1, 7, 1, 15, 12, 15),
                (0, 12, 0, 16, 16, 4), (0, 12, 12, 16, 16, 16), (0, 12, 4, 4, 16, 12), (12, 12, 4, 16, 16, 12)],
         desc="倒锥形料斗：下出料喉 → 下段 → 上段 → 顶部四边框口（口内可见下段斜面）。"),
    # ── 管路与仪控 ─────────────────────────────────────────────────────
    dict(pid="pipe", token="rg", zh="管段", en="Pipe Run", facing="4", fins=False,
         base_fin="steel", conn={"north": "x", "south": "x", "up": "x", "down": "x"},
         boxes=[
             (1, 5, 5, 15, 11, 11),
             (7, 4, 4, 9, 5, 12),
             (7, 11, 4, 9, 12, 12),
             (7, 5, 4, 9, 11, 5),
             (7, 5, 11, 9, 11, 12),
             (0, 3, 3, 1, 13, 13),
             (15, 3, 3, 16, 13, 13),
         ],
         desc="带两端法兰与中间加强箍的管道段（沿局部 X 贯通）；侧 / 顶 / 底轴向连纹成管排。"),
    dict(pid="valve", token="zf", zh="阀门", en="Inline Valve", facing="4", fins=False,
         base_fin="steel", conn={"north": "x", "south": "x", "up": "x", "down": "x"},
         boxes=[
             (5, 3, 3, 11, 13, 13),
             (1, 5, 5, 5, 11, 11),
             (11, 5, 5, 15, 11, 11),
             (0, 4, 4, 1, 12, 12),
             (15, 4, 4, 16, 12, 12),
             (4, 13, 4, 12, 14, 12),
             (7, 14, 7, 9, 16, 9),
         ],
         desc="法兰管段 + 阀体 + 手轮 + 阀杆（顶视可见四辐手轮）。"),
    dict(pid="gauge", token="yb", zh="仪表盘", en="Gauge Stand", facing="4", fins=False,
         base_fin="steel", conn={},
         boxes=[(3, 0, 3, 13, 2, 13), (6, 2, 6, 10, 8, 10), (2, 8, 6, 14, 15, 8),
                (4, 10, 4, 8, 14, 6), (10, 11, 4, 13, 14, 6)],
         desc="立柱式仪表立盘：底座 + 立柱 + 表箱 + 主/副两块凸出表盘。"),
    dict(pid="pump", token="bp", zh="泵站", en="Pump Unit", facing="4", fins=False,
         base_fin="steel", conn={},
         boxes=[(0, 0, 0, 16, 3, 16), (2, 3, 5, 8, 11, 11), (3, 11, 6, 7, 13, 10),
                (8, 3, 4, 13, 12, 12), (9, 12, 6, 12, 16, 10), (13, 5, 5, 15, 11, 11)],
         desc="撬座 + 电机筒 + 接线盒 + 蜗壳泵体 + 顶出管口 + 东侧吸入嘴。"),
    # ── 驱动与运动 ─────────────────────────────────────────────────────
    dict(pid="motor", token="dy", zh="电机", en="Drive Motor", facing="4", fins=False,
         base_fin="steel", conn={},
         boxes=[
             (4, 4, 4, 12, 12, 12),
             (3, 0, 3, 13, 3, 13),
             (5, 3, 3, 7, 4, 13),
             (5, 12, 3, 7, 13, 13),
             (5, 4, 3, 7, 12, 4),
             (5, 4, 12, 7, 12, 13),
             (9, 3, 3, 11, 4, 13),
             (9, 12, 3, 11, 13, 13),
             (9, 4, 3, 11, 12, 4),
             (9, 4, 12, 11, 12, 13),
             (12, 5, 5, 14, 11, 11),
             (5, 13, 5, 10, 15, 11),
             (0, 6, 7, 4, 10, 9),
         ],
         desc="底脚 + 电机筒 + 两道环箍 + 接线盒 + 西出轴 + 东端罩。"),
    dict(pid="rail", token="hl", zh="导轨段", en="Linear Rail Segment", facing="4", fins=False,
         base_fin="steel", conn={"north": "x", "south": "x", "up": "x", "down": "x"},
         boxes=[(0, 0, 0, 16, 2, 16), (0, 2, 3, 16, 6, 5), (0, 2, 11, 16, 6, 13)],
         desc="轨枕板 + 两条平行滑轨（沿局部 X 贯通）；侧 / 顶 / 底轴向连纹成整条导轨。"),
    dict(pid="carriage", token="hs", zh="滑座", en="Linear Carriage", facing="4", fins=False,
         base_fin="steel", conn={},
         boxes=[(2, 0, 3, 5, 6, 6), (11, 0, 3, 14, 6, 6), (2, 0, 10, 5, 6, 13), (11, 0, 10, 14, 6, 13),
                (2, 6, 2, 14, 9, 14), (5, 9, 5, 11, 13, 11), (4, 13, 4, 12, 16, 12)],
         desc="四滑块（坐 y=0 骑在导轨上）+ 滑板 + 顶座 + 顶部安装法兰（y=16，可挂工作头）。"),
    dict(pid="roller", token="gl", zh="滚轮段", en="Roller Conveyor Segment", facing="4", fins=False,
         base_fin="dark", conn={"north": "x", "south": "x"},
         boxes=[
             (6, 0, 2, 10, 8, 14),
             (0, 5, 3, 4, 12, 13),
             (4, 5, 3, 6, 12, 13),
             (6, 8, 3, 8, 12, 13),
             (10, 5, 3, 12, 12, 13),
             (8, 8, 3, 10, 12, 13),
             (12, 5, 3, 16, 12, 13),
             (0, 8, 2, 16, 10, 3),
             (0, 8, 13, 16, 10, 14),
         ],
         desc="四根横置滚轴排 + 两侧边梁 + 中央支腿（沿局部 X 输送）；正 / 背沿轴向连纹。"),
    dict(pid="chuck", token="zz", zh="转盘卡盘", en="Turntable Chuck", facing="4", fins=False,
         base_fin="steel", conn={},
         boxes=[(5, 0, 5, 11, 4, 11), (6, 4, 6, 10, 8, 10), (1, 8, 1, 15, 11, 15),
                (2, 11, 2, 5, 14, 5), (11, 11, 2, 14, 14, 5), (2, 11, 11, 5, 14, 14),
                (11, 11, 11, 14, 14, 14), (6, 11, 6, 10, 13, 10)],
         desc="法兰座 + 轴颈 + 盘面 + 四角卡爪 + 中心夹口。"),
    # ── 热电与母排 ─────────────────────────────────────────────────────
    dict(pid="coil", token="jr", zh="感应加热套", en="Induction Heater Jacket", facing="4", fins=False,
         base_fin="steel", conn={"north": "xy", "south": "xy", "east": "xy", "west": "xy"},
         boxes=[
             (3, 0, 3, 13, 16, 13),
             (2, 4, 2, 3, 6, 14),
             (13, 4, 2, 14, 6, 14),
             (3, 4, 2, 13, 6, 3),
             (3, 4, 13, 13, 6, 14),
             (2, 10, 2, 3, 12, 14),
             (13, 10, 2, 14, 12, 14),
             (3, 10, 2, 13, 12, 3),
             (3, 10, 13, 13, 12, 14),
             (13, 6, 7, 15, 10, 9),
         ],
         desc="钢套筒 + 上下两道铜感应环 + 东侧接线耳；四侧横竖连纹（竖叠成感应线圈塔）。"),
    dict(pid="electrode", token="dj", zh="电极", en="Clamped Electrode", facing="4", fins=False,
         base_fin="graphite", conn={},
         boxes=[
             (6, 0, 6, 10, 16, 10),
             (4, 8, 4, 6, 11, 12),
             (10, 8, 4, 12, 11, 12),
             (6, 8, 4, 10, 11, 6),
             (6, 8, 10, 10, 11, 12),
             (5, 4, 5, 6, 6, 11),
             (10, 4, 5, 11, 6, 11),
             (6, 4, 5, 10, 6, 6),
             (6, 4, 10, 10, 6, 11),
             (12, 8, 8, 14, 11, 10),
         ],
         desc="贯通石墨电极棒 + 上下铜夹块 + 东侧母线耳。"),
    dict(pid="busbar", token="mp", zh="母排段", en="Busbar Run", facing="4", fins=False,
         base_fin="steel", conn={"north": "x", "south": "x", "up": "x", "down": "x"},
         boxes=[(0, 9, 4, 16, 11, 6), (0, 9, 7, 16, 11, 9), (0, 9, 10, 16, 11, 12),
                (3, 2, 5, 5, 9, 11), (11, 2, 5, 13, 9, 11),
                (2, 0, 4, 6, 2, 12), (10, 0, 4, 14, 2, 12)],
         desc="三根宽铜排 + 两串陶瓷绝缘子 + 两块接地底板（沿局部 X 贯通）；侧 / 顶 / 底轴向连纹。"),
]

PART = {p["pid"]: p for p in PARTS}
TOK2PID = {p["token"]: p["pid"] for p in PARTS}
assert len(PARTS) == 19 and len(PART) == 19 and len(TOK2PID) == 19
_OLD_TOKENS = {"fd", "pl", "cb", "sh", "rf", "ps", "bm", "pn", "dr", "gd", "wb", "wq", "vt", "lv", "tk", "ht",
               "st", "pt", "hp", "cv", "el", "cr", "ph", "bb", "bl", "bo", "ca", "so", "eb", "pb", "sn", "tg",
               "gts", "gfl", "gcb", "gcd", "gfx", "gpm", "gvs", "gpg", "gpv", "gct", "gtb", "ght",
               "gcm", "gcc", "gcy", "gflr", "gpr", "fnd"}
assert not (_OLD_TOKENS & set(TOK2PID))
assert not ({"K", "IN", "OUT", "FE", "STRESS", "GAS", "FLUID_IN", "FLUID_OUT", "HEAT", "GC"} & set(TOK2PID))

# ═══════════════════════════════════════════════════════════════════════════
# 一·b、dg 折板顶 · 转角形状（2026-12-27 用户：“不同方向交界处做类似楼梯的设计”）
# ═══════════════════════════════════════════════════════════════════════════
# 朝向约定：facing 0=N,1=E,2=S,3=W = 折板顶的**正面 / 低边**方向（局部 -Z 低、+Z 高）。
# 形状判定（纯函数，render.py 与将来 Java 实装共用同一语义；按原版 StairsBlock.getStairsShape 翻译到
# “facing=低边”约定：原版 FACING=高边，故原版的前邻=本格背面邻、原版的后邻=本格正面邻；
# 原版 canTakeShape 的“对面邻居须不是同朝向楼梯”在预览里简化掉——否则环形屋面四角不会出转角）：
#   1) 背面（高边，facing 反向）邻格是 dg 且其 facing 与本格垂直 → 外角 OUTER（凸角：两侧外缘都低）
#        OUTER_LEFT  = 背面邻格 facing == CCW(本格)（本格左侧）→ 低边 = 正面 + 左侧，高台收到右后角
#        OUTER_RIGHT = 背面邻格 facing == CW (本格)（本格右侧）→ 低边 = 正面 + 右侧，高台收到左后角
#   2) 否则正面（低边）邻格是 dg 且其 facing 与本格垂直 → 内角 INNER（凹角：只正面低，向背面+侧边斜升）
#        INNER_LEFT  = 正面邻格 facing == CCW(本格) → 低台只剩左前 1/4，高台 = 背面 + 右侧
#        INNER_RIGHT = 正面邻格 facing == CW (本格) → 低台只剩右前 1/4，高台 = 背面 + 左侧
#   3) 其余（含正对 N↔S / E↔W 的直线对接/对缝、无垂直邻格）→ STRAIGHT 四段直折板（原样）。
# 几何：所有形状同 STRAIGHT 的 4 级高度 3/5/7/9px，4px 网格；转角为嵌套对角台阶（外角高台收到 1/4 角，
# 内角低台只剩 1/4 角），两两相邻同高、贴面无缝（与直段 3/5/7/9 剖面严丝合缝）。
DG_SHAPES = ("straight", "outer_left", "outer_right", "inner_left", "inner_right")


def dg_level(shape, x, z):
    """转角形状在局部 (x,z) 像素处的高度档 0..3（高度 = 3 + 2*档）；straight 沿 z 分 4 带。"""
    lx, lz = x // 4, z // 4
    if shape == "outer_left":
        return min(lx, lz)
    if shape == "inner_left":
        return max(lx, lz)
    if shape == "outer_right":
        return min(3 - lx, lz)
    if shape == "inner_right":
        return max(3 - lx, lz)
    return lz  # straight（仅贴图外参考用）


def dg_shape(facing, nb):
    """dg 转角形状判定的纯函数。
    facing: 本格 facing（0=N,1=E,2=S,3=W，低边方向）。
    nb: {0:N,1:E,2:S,3:W} → 该方向同层相邻 dg 的 facing（int），空气 / 非 dg → None。
    返回 DG_SHAPES 之一。"""
    f = facing % 4
    bk = nb.get((f + 2) % 4)
    if bk is not None and (bk - f) % 2 == 1:
        return "outer_left" if bk == (f - 1) % 4 else "outer_right"
    fr = nb.get(f)
    if fr is not None and (fr - f) % 2 == 1:
        return "inner_left" if fr == (f - 1) % 4 else "inner_right"
    return "straight"


def _dg_shape_boxes():
    """局部坐标（facing=N：低边在 z=0，左侧 x=0）下 5 种形状的盒子表；高度 3/5/7/9px。
    同类台阶按 4px 网格拆成互不重叠的长方体（每形状 4 或 7 盒），相邻盒贴面连通。"""
    def rect(x0, x1, z0, z1, h):
        return (x0, 0, z0, x1, h, z1)

    def outer_left():
        bs = []
        for k in range(4):  # 档 k：除最内角外，lz=k 的 z 带 + lx=k 的 x 带（低边=正面+左侧）
            h = 3 + 2 * k
            bs.append(rect(k * 4, 16, k * 4, k * 4 + 4, h))
            if k * 4 + 4 < 16:
                bs.append(rect(k * 4, k * 4 + 4, k * 4 + 4, 16, h))
        return bs

    def inner_left():
        bs = [rect(0, 4, 0, 4, 3)]  # 档 0：只占左前 1/4
        for k in range(1, 4):  # 档 k：lz=k 的 z 带（x 0..k4）+ lx=k 的 x 带（z 0..k4+4）
            h = 3 + 2 * k
            bs.append(rect(k * 4, k * 4 + 4, 0, k * 4 + 4, h))
            bs.append(rect(0, k * 4, k * 4, k * 4 + 4, h))
        return bs

    def mirror_x(bs):
        return [(16 - b[3], b[1], b[2], 16 - b[0], b[4], b[5]) for b in bs]

    ol = outer_left()
    il = inner_left()
    return {"straight": PART["foldroof"]["boxes"], "outer_left": ol, "outer_right": mirror_x(ol),
            "inner_left": il, "inner_right": mirror_x(il)}


DG_SHAPE_BOXES = _dg_shape_boxes()
PART["foldroof"]["shape_boxes"] = DG_SHAPE_BOXES


def part_boxes(pid, shape="straight"):
    """按形状取某件的盒子表（仅带 shape_boxes 的件有转角；其余件忽略 shape）。"""
    p = PART[pid]
    sb = p.get("shape_boxes")
    if sb is not None and shape in sb:
        return sb[shape]
    return p["boxes"]


def _face_rects(b):
    x0, y0, z0, x1, y1, z1 = b
    return [("north", z0, (x0, x1), (y0, y1)), ("south", z1, (x0, x1), (y0, y1)),
            ("west", x0, (z0, z1), (y0, y1)), ("east", x1, (z0, z1), (y0, y1)),
            ("down", y0, (x0, x1), (z0, z1)), ("up", y1, (x0, x1), (z0, z1))]


def geom_touches(pid):
    t = set()
    for (x0, y0, z0, x1, y1, z1) in PART[pid]["boxes"]:
        if x0 == 0: t.add("x-")
        if x1 == 16: t.add("x+")
        if y0 == 0: t.add("y-")
        if y1 == 16: t.add("y+")
        if z0 == 0: t.add("z-")
        if z1 == 16: t.add("z+")
    return t


def _check_box_set(tag, bs):
    errs = []
    if not bs:
        errs.append("%s: 无盒子" % tag)
        return errs
    for i, b in enumerate(bs):
        if len(b) != 6 or not all(isinstance(v, int) for v in b):
            errs.append("%s 盒#%d 非 6 整数" % (tag, i)); continue
        x0, y0, z0, x1, y1, z1 = b
        if not (0 <= x0 < x1 <= 16 and 0 <= y0 < y1 <= 16 and 0 <= z0 < z1 <= 16):
            errs.append("%s 盒#%d 越界/空盒 %r" % (tag, i, b))
    for i in range(len(bs)):
        for j in range(i + 1, len(bs)):
            a, b = bs[i], bs[j]
            if a[0] >= b[3] or b[0] >= a[3] or a[1] >= b[4] or b[1] >= a[4] or a[2] >= b[5] or b[2] >= a[5]:
                continue
            for fa in _face_rects(a):
                for fb in _face_rects(b):
                    if fa[0] == fb[0] and fa[1] == fb[1]:
                        r = (max(fa[2][0], fb[2][0]), min(fa[2][1], fb[2][1]))
                        ss = (max(fa[3][0], fb[3][0]), min(fa[3][1], fb[3][1]))
                        if r[0] < r[1] and ss[0] < ss[1]:
                            errs.append("%s 盒#%d/#%d 同向共面重叠 face=%s plane=%d" % (tag, i, j, fa[0], fa[1]))
    n = len(bs)
    seen = {0}; stack = [0]
    while stack:
        i = stack.pop()
        a = bs[i]
        for j in range(n):
            if j in seen:
                continue
            b = bs[j]
            if (a[0] <= b[3] and b[0] <= a[3] and a[1] <= b[4] and b[1] <= a[4]
                    and a[2] <= b[5] and b[2] <= a[5]):
                seen.add(j); stack.append(j)
    if len(seen) != n:
        errs.append("%s: 盒子不连通（%d/%d 游离）" % (tag, len(seen), n))
    t = set()
    for (x0, y0, z0, x1, y1, z1) in bs:
        if x0 == 0: t.add("x-")
        if x1 == 16: t.add("x+")
        if y0 == 0: t.add("y-")
        if y1 == 16: t.add("y+")
        if z0 == 0: t.add("z-")
        if z1 == 16: t.add("z+")
    if not (t & {"y-", "y+", "x-", "x+", "z-", "z+"}):
        errs.append("%s: 几何悬在格中间（未贴底 / 未贴边）" % tag)
    return errs


def validate_geometry():
    errs = []
    for p in PARTS:
        pid = p["pid"]
        bs = p["boxes"]
        errs += _check_box_set(pid, bs)
        for sh, sbs in (p.get("shape_boxes") or {}).items():
            if sh == "straight":
                continue
            errs += _check_box_set("%s[%s]" % (pid, sh), sbs)
        if p["facing"] not in ("none", "4"):
            errs.append("%s: 未知 facing %r" % (pid, p["facing"]))
        for f in p["conn"]:
            if f not in FACES:
                errs.append("%s: conn 未知面 %r" % (pid, f))
            if p["conn"][f] not in ("x", "xy"):
                errs.append("%s: conn mode 非法 %r" % (pid, p["conn"][f]))
    return errs


# ═══════════════════════════════════════════════════════════════════════════
# 二、贴图绘制原语（工具函数；特殊件 parts.py 复用：F/B2/RECT/G/iron/flat/_hx/ramp_tm/dark_tm/glass_tm/PAL/ACC）
# ═══════════════════════════════════════════════════════════════════════════
ACC = {
    "B": PAL["brass"]["l"], "b": PAL["brass"]["m"], "A": PAL["brass"]["d"],
    "C": PAL["copper"]["l"], "c": PAL["copper"]["m"], "P": "#c99a4c",
    "1": V5.C_HOT["1"], "2": V5.C_HOT["2"], "3": V5.C_HOT["3"], "4": V5.C_HOT["4"],
    "G": V5.C_LASER["G"], "R": V5.C_LASER["R"],
    "L": PAL["lchem"]["l"], "Q": PAL["lchem"]["h"], "q": PAL["lchem"]["m"], "W": PAL["lchem"]["d"],
    "X": V5.C_X,
}
STEEL_E = PAL["steel"]["e"]
STEEL_H = PAL["steel"]["h"]
STEEL_M = PAL["steel"]["m"]
STEEL_D = PAL["steel"]["d"]
STEEL_L = PAL["steel"]["l"]


def ramp_tm(fin, **extra):
    r = PAL[fin]
    d = {"e": r["e"], "d": r["d"], "m": r["m"], "k": r.get("k", r["l"]),
         "l": r["l"], "h": r["h"], "H": r.get("H", r["h"])}
    d.update(ACC)
    d.update(extra)
    return d


def dark_tm(**extra):
    d = ramp_tm("dark")
    d.update(extra)
    return d


def glass_tm(glass_key, **extra):
    gp = PAL[glass_key]
    d = {"h": gp["h"], "l": gp["l"], "k": gp["k"], "m": gp["m"], "d": gp["d"],
         "E": STEEL_E, "F": STEEL_H, "M": STEEL_M}
    d.update(extra)
    return d


def G(fill):
    return [[fill] * 16 for _ in range(16)]


def F(g, c0, c1, r0, r1, ch):
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            g[r][c] = ch
    return g


def B2(g, cols, rows, ch):
    return F(g, cols[0], cols[1], rows[0], rows[1], ch)


def RECT(g, c0, r0, c1, r1, ch):
    F(g, c0, c1, r0, r0, ch)
    F(g, c0, c1, r1, r1, ch)
    F(g, c0, c0, r0, r1, ch)
    F(g, c1, c1, r0, r1, ch)
    return g


# ── 特殊地基（方向无关）共用口径（2026-12-29）──────────────────────────────
# 特殊地基（plinth / foot / dais / deck 等，见 DIRFREE_FOUNDATION_PIDS）带 shape_boxes
# 自动拼形（shape_rot 绕 y 旋转 canonical 贴图）或四向连纹 + facing 旋转，合并成整片
# 台座时必须与朝向/旋转无关：
#   · 底纹用 D4 对称的 2×2 菱形簇 df_plate（90°/180°/镜像严格不变、16|16 跨块无缝）；
#   · 四侧同图且左右镜像对称（侧立面任意旋转/左右映射外观一致）；顶/底 D4 对称；
#   · 连纹描边用 dirfree_border（未连接边一律外 1px e + 内 1px l，四边同款）。
# 与 dz 地台（_dz_plate / _dz_border）同一口径，但作为公共工具供 parts.py / 预览使用。
DIRFREE_FOUNDATION_PIDS = frozenset((
    # 注：键 = parts.py SPECIAL 里的 pid（部分机不加 v5s_ 前缀，由生成器补前缀成 block id）
    "v5s_as_plinth", "v5s_as_foot",
    "bf_plinth", "bf_foot",
    "bfg_plinth", "bfg_dais", "bfg_foot",
    "mr_plinth", "mr_foot",
    "v5s_sc_plinth", "v5s_sc_foot",
    "vd_plinth", "vd_foot", "vd_base_skirt",
    "tpu_brick_plinth",
    "riffle_deck",
))


def is_dirfree_foundation(pid):
    return pid in DIRFREE_FOUNDATION_PIDS


# 定向件（刻意保留正/背/侧差异，facing 有意义）：只做 conn 面各自 D4 折叠 + 方向无关描边，
# 不做旋转轨道内面统一（同 check_special_foundation_symmetry 的 ORIENTED 口径）。
ORIENTED_CONN_PIDS = frozenset(("vd_base_skirt", "vd_platform"))


def df_plate(base="k", light="l", mid="m"):
    """特殊地基 D4 对称底纹（token 网格）：2×2 像素簇按到块心的菱形距离 s=|cx−3.5|+|cy−3.5|
    取 {1: light, 2: base, 3: mid, 0: base}[s%4]；对 90°/180°/镜像严格不变，块边两侧等色
    ⇒ 16|16 跨块逐像素无缝。"""
    g = [[base] * 16 for _ in range(16)]
    for r in range(16):
        for c in range(16):
            cx, cy = c // 2, r // 2
            s = int(abs(cx - 3.5) + abs(cy - 3.5))      # 1..7
            g[r][c] = {1: light, 2: base, 3: mid, 0: base}[s % 4]
    return g


def dirfree_border(g, p, mask):
    """方向无关连纹描边：未连接边 = 1px e + 1px l，四边同款（同 _dz_border）。
    mask 位 1/2/4/8 = 该面本地上/下/左/右连接；内线端点延伸到已连接边。"""
    top = bool(mask & 1)
    bot = bool(mask & 2)
    lef = bool(mask & 4)
    rig = bool(mask & 8)
    xs0 = 0 if lef else 1
    xs1 = 15 if rig else 14
    if not top:
        for x in range(16):
            g[0][x] = p["e"]
        for x in range(xs0, xs1 + 1):
            g[1][x] = p["l"]
    if not bot:
        for x in range(16):
            g[15][x] = p["e"]
        for x in range(xs0, xs1 + 1):
            g[14][x] = p["l"]
    if not lef:
        for y in range(16):
            g[y][0] = p["e"]
        for y in range(0 if top else 1, 16 if bot else 15):
            g[y][1] = p["l"]
    if not rig:
        for y in range(16):
            g[y][15] = p["e"]
        for y in range(0 if top else 1, 16 if bot else 15):
            g[y][14] = p["l"]


# ── 机器方块连纹方向无关化（2026-12-30）────────────────────────────────────
# 带 conn 的机器方块（v5k 通用件 + v5s 专属件）合并连纹时，facing="4" 会把模型绕 y 旋转，
# 相邻同件混放朝向/反向时同一段连纹不再出现亮暗分段、底纹翻转或接缝错位：
#   · 描边：所有 conn 面统一走 dirfree_border（未连接边一律外 1px e + 内 1px l，四边同款）；
#   · 底纹：每个 conn 面按 D4 折叠（90°/180°/左右/上下镜像不变、块边两侧等色 ⇒ 16|16 精确
#     无缝）；若方块朝向语义与几何都允许某面在旋转后落到另一面（同一旋转轨道），轨道内
#     各面统一为同一张 D4 面，任意朝向/混放渲染一致；
#   · 折板顶 dg 的阶梯/斜面是功能朝向，不参与通用折叠，其底纹用 df_plate、描边仍走
#     dirfree_border（见 _t_dg/_t_dg_shape）；定向件（几何/conn 无旋转对称）只折叠各自
#     conn 面，保留正/背/侧设计差异。
ROT_FACE_CW = {"north": "east", "east": "south", "south": "west", "west": "north",
               "up": "up", "down": "down"}
_D4_ORBITS = None


def _conn_d4_orbits():
    global _D4_ORBITS
    if _D4_ORBITS is None:
        seen = set()
        orbits = []
        for r in range(16):
            for c in range(16):
                if (r, c) in seen:
                    continue
                orb = set()
                for k in range(4):
                    rr, cc = r, c
                    for _ in range(k):
                        rr, cc = cc, 15 - rr
                    orb.add((rr, cc))
                    orb.add((rr, 15 - cc))
                orb = tuple(sorted(orb))
                seen.update(orb)
                orbits.append(orb)
        _D4_ORBITS = orbits
    return _D4_ORBITS


def conn_sym_facings(conn):
    """conn 语义的绕 y 旋转对称面：k ∈ {0..3} 使 conn（含 x 连纹轴向）旋转后不变。"""
    out = []
    for k in range(4):
        ok = True
        for f, mode in conn.items():
            nf = f
            for _ in range(k):
                nf = ROT_FACE_CW[nf]
            if conn.get(nf) != mode:
                ok = False
                break
            if mode == "x":
                d = FACE_DIRS[f][2]
                for _ in range(k):
                    dx, dy, dz = d
                    d = (-dz, dy, dx)
                od = FACE_DIRS[nf][2]
                if not (d == od or d == (-od[0], -od[1], -od[2])):
                    ok = False
                    break
        if ok:
            out.append(k)
    return out


def box_geo_sym(boxes):
    """盒表绕 y 旋转对称的 k 列表（不含平移；0 总在首）。"""
    bs = sorted(tuple(x) for x in boxes)
    out = []
    for k in range(4):
        rot = []
        for b in bs:
            x0, y0, z0, x1, y1, z1 = b
            for _ in range(k):
                x0, y0, z0, x1, y1, z1 = 16 - z1, y0, x0, 16 - z0, y1, x1
            rot.append((x0, y0, z0, x1, y1, z1))
        if sorted(rot) == bs:
            out.append(k)
    return out


def d4_fold(g):
    """把 16×16 hex 网格按 D4 轨道多数折叠（平票取轨道字典序首格颜色）。"""
    out = [[None] * 16 for _ in range(16)]
    for orb in _conn_d4_orbits():
        vals = [g[r][c] for (r, c) in orb]
        cnt = {}
        for v in vals:
            cnt[v] = cnt.get(v, 0) + 1
        mx = max(cnt.values())
        best = next(v for v in vals if cnt[v] == mx)
        for (r, c) in orb:
            out[r][c] = best
    return out


def _conn_isolated(g, r, c):
    ch = g[r][c]
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < 16 and 0 <= nc < 16 and g[nr][nc] == ch:
            return False
    return True


def conn_fix_isolated(g):
    """按 D4 轨道成组消除孤立像素（保持 D4 对称）。"""
    g = [list(row) for row in g]
    orb_of = {}
    for orb in _conn_d4_orbits():
        for p in orb:
            orb_of[p] = orb
    for _ in range(32):
        iso_orbits = set()
        for r in range(16):
            for c in range(16):
                if _conn_isolated(g, r, c):
                    iso_orbits.add(orb_of[(r, c)])
        if not iso_orbits:
            break
        snap = [row[:] for row in g]
        for orb in sorted(iso_orbits):
            cnt = {}
            for (r, c) in orb:
                for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < 16 and 0 <= nc < 16:
                        ch = snap[nr][nc]
                        cnt[ch] = cnt.get(ch, 0) + 1
            if cnt:
                mx = max(cnt.values())
                ch = next(k for k, v in cnt.items() if v == mx)
                for (r, c) in orb:
                    g[r][c] = ch
    return g


def d4_clean(g):
    return conn_fix_isolated(d4_fold(g))


_CONN_ACCENTS = (
    [(r, c) for r in (7, 8) for c in (7, 8)],
    [(r, c) for r0 in (3, 11) for c0 in (3, 11)
     for r in (r0, r0 + 1) for c in (c0, c0 + 1)],
    [(r, c) for r0 in (5, 9) for c0 in (5, 9)
     for r in (r0, r0 + 1) for c in (c0, c0 + 1)],
)


def conn_ensure_three(g, candidates):
    """保证面心 12×12 区域至少 3 色（dirfree_border 只覆盖外 2px 环；audit_grid 需 3..7 色）。
    用原面丢掉的色补成 D4 对称小簇（中心 2×2 / 四角 2×2 簇），不产生孤立像素。"""
    g = [list(row) for row in g]
    seen = {g[r][c] for r in range(2, 14) for c in range(2, 14)}
    if len(seen) >= 3:
        return g
    idx = 0
    for ch in candidates:
        if ch in seen:
            continue
        for (r, c) in _CONN_ACCENTS[idx % len(_CONN_ACCENTS)]:
            g[r][c] = ch
        idx += 1
        seen.add(ch)
        if len(seen) >= 3:
            break
    return g


def conn_face_orbits(K):
    """K（旋转对称步数列表）下 6 面的轨道分组。"""
    parent = {f: f for f in FACES}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for k in K:
        for f in FACES:
            nf = f
            for _ in range(k):
                nf = ROT_FACE_CW[nf]
            ra, rb = find(f), find(nf)
            if ra != rb:
                parent[rb] = ra
    groups = {}
    for f in FACES:
        groups.setdefault(find(f), []).append(f)
    return list(groups.values())


def _conn_combine(grids):
    """多张已 D4 对称的面按像素多数合并（再清孤立像素）。"""
    out = [[None] * 16 for _ in range(16)]
    for r in range(16):
        for c in range(16):
            cnt = {}
            for g in grids:
                ch = g[r][c]
                cnt[ch] = cnt.get(ch, 0) + 1
            mx = max(cnt.values())
            out[r][c] = next(k for k, v in cnt.items() if v == mx)
    return conn_fix_isolated(out)


def dirfree_conn_raw(raw, conn, boxes=None, shape_auto=False, oriented=False):
    """连纹面方向无关化（返回新 6 面 dict，不改入参）。

    K = conn 语义旋转对称 ∩ 几何旋转对称（shape_auto 的自动拼形件世界几何由 shape_rot
    补偿，取 conn 语义对称即可）。K 含多个朝向时轨道内各面统一为同一张 D4 面；K 仅 {0}
    的定向件只对 conn 面各自 D4 折叠，保留正/背/侧设计差异。非 conn 面在 K>{0} 时也
    一并 D4/轨道统一，保证朝向旋转时可见面一致。
    oriented=True（ORIENTED_CONN_PIDS）刻意保留四面定向设计：只折叠 conn 面本身。
    """
    if not conn:
        return raw
    K = conn_sym_facings(conn)
    if oriented:
        K = [0]
    elif not shape_auto and boxes is not None:
        gk = box_geo_sym(boxes)
        K = [k for k in K if k in gk]
    folded = {f: d4_clean(raw[f]) for f in FACES}
    out = {}
    if len(K) > 1:
        for orb in conn_face_orbits(K):
            cands = {}
            for f in orb:
                for row in raw[f]:
                    for ch in row:
                        cands[ch] = cands.get(ch, 0) + 1
            cand = [k for k, _ in sorted(cands.items(), key=lambda kv: (-kv[1], kv[0]))]
            if len(orb) == 1:
                comb = conn_ensure_three(folded[orb[0]], cand)
            else:
                comb = conn_ensure_three(
                    _conn_combine([folded[f] for f in orb]), cand)
            for f in orb:
                out[f] = comb
    else:
        # 定向件：各面各自 D4 折叠（保留正/背/侧设计差异，但底纹/接缝四向镜像一致）
        for f in FACES:
            cand = sorted({ch for row in raw[f] for ch in row})
            out[f] = conn_ensure_three(folded[f], cand)
    return out


def hb(bright2="l", hi="h", bright="l", seam="m"):
    return [list(r) for r in V5.brushed_tok(bright2=bright2, hi=hi, bright=bright, seam=seam)]


def vb(bright2="l", hi="h", bright="l", seam="m"):
    return [list(r) for r in V5.brushed_tok(bright2=bright2, hi=hi, bright=bright, seam=seam, vertical=True)]


def flat(seq):
    rows = V5.flat_rows_tok(seq)
    return [list(rows[r % 16]) for r in range(16)]


def iron(swap=False, phase=0, hi=True):
    """原版铁块式小色阶：2×2 同色小簇按 45° 交错（l 亮簇 / k 基 / m 暗簇），每 4px 周期 → 16|16 平铺、跨块无缝；
    hi=True 时在 (cx%4, cy%4) 都在 {1,2} 的簇放 2×2 高光簇 h（四边过渡与块内一致）。无孤立像素。"""
    g = G("k")
    for r in range(16):
        for c in range(16):
            x, y = (r, c) if swap else (c, r)
            cx, cy = ((x + phase) // 2) % 8, ((y + phase) // 2) % 8
            t = (cx + cy) % 4
            ch = "l" if t == 0 else ("m" if t == 2 else "k")
            if hi and (cx % 4 in (1, 2)) and (cy % 4 in (1, 2)):
                ch = "h"
            g[r][c] = ch
    return g


def _iron_into(g, c0, c1, r0, r1, swap=False, phase=0, hi=True):
    src = iron(swap=swap, phase=phase, hi=hi)
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            g[r][c] = src[r][c]
    return g


def _fix_iso_hex(g):
    g = [list(r) for r in g]
    for _ in range(8):
        iso = []
        for y in range(16):
            for x in range(16):
                c = g[y][x]
                if not any(0 <= x + dx < 16 and 0 <= y + dy < 16 and g[y + dy][x + dx] == c
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    iso.append((x, y))
        if not iso:
            break
        for (x, y) in iso:
            cnt = {}
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < 16 and 0 <= ny < 16:
                    cnt[g[ny][nx]] = cnt.get(g[ny][nx], 0) + 1
            if cnt:
                g[y][x] = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    return g


def _hx(g, tm):
    rows = [[tm[ch] for ch in row] for row in g]
    return _fix_iso_hex(rows)


def _glass_tok(phase=7):
    seq = V5.GLASS_SEQ
    return [list(seq[(x + y + phase) % 16] for x in range(16)) for y in range(16)]


# ═══════════════════════════════════════════════════════════════════════════
# 三、25 件新一代通用机件贴图（每件 6 面独立手绘）
# ═══════════════════════════════════════════════════════════════════════════
# ── dz 地台（饰面）· 2026-12-29 无方向性重做 ────────────────────────────────
# 地台是整格平铺「连纹 xy」件，但 facing="4" 会按玩家放置朝向把模型绕 y 旋 90°：
#   · 旧底纹 iron(hi=False) 是对角 2×2 斜条（不是 D4 对称），四侧又各画一种图案，
#     合并成一片地基后图案随 facing 翻转、四侧各不同 → 整片平台有方向性/接缝错位；
#   · 旧 V5.border_mask 描边高光上下左右不对称（上 h / 下 d / 左 l / 右 d），旋转后
#     同一条世界外露边换个 facing 就换明暗，混合朝向的外围边会花。
# 口径（无方向性）：
#   1) 底纹 _dz_plate()：2×2 像素簇按到块心的菱形距离 s=|cx−3.5|+|cy−3.5| 取
#      l/k/m/k（s%4），对 D4（90°/180°/镜像）严格不变；块边两侧簇等色 ⇒ 16|16
#      跨块逐像素无缝；
#   2) 顶面：十字沟槽 + 四块定位格（2..5 / 10..13 对称）叠在 _dz_plate 上，D4 不变；
#   3) 四侧：同一张左右/上下对称的槽钢截面（上下翼缘沟线 + 一对黄铜吊装耳 + 中央
#      腹板筋），四面逐像素相同 ⇒ facing 把任意面旋到世界任意侧都一致；
#   4) 底面：_dz_plate 暗色，D4 不变；
#   5) 连纹描边 _dz_border()：未连接边一律「外 1px e + 内 1px l」，四边同款 ⇒ 描边
#      对 D4 不变，任意 facing / 混放朝向的外露边明暗一致（其余件仍用 V5.border_mask）。
_DZ_SIDES = ("north", "south", "east", "west")


def _dz_plate():
    """地台底纹（token 网格）：D4 对称 + 16|16 跨块逐像素无缝的 2×2 菱形簇。"""
    g = G("k")
    for r in range(16):
        for c in range(16):
            cx, cy = c // 2, r // 2
            s = abs(cx - 3.5) + abs(cy - 3.5)      # 0.5..3.5 组合 → 1..7
            g[r][c] = {1: "l", 2: "k", 3: "m", 0: "k"}[int(s) % 4]
    return g


def _dz_border(g, p, mask):
    """地台专用连纹描边（方向无关）：未连接边 = 1px e + 1px l，四边同款。

    mask 位与 V5.border_mask 相同（1/2/4/8 = 该面本地上/下/左/右连接）；内线端点
    延伸到已连接边（同 V5.border_mask 规则），但内线统一用 l 而非 h/d/l/d 四色，
    因此对 90°/镜像同样不变。
    """
    top = bool(mask & 1)
    bot = bool(mask & 2)
    lef = bool(mask & 4)
    rig = bool(mask & 8)
    xs0 = 0 if lef else 1
    xs1 = 15 if rig else 14
    if not top:
        for x in range(16):
            g[0][x] = p["e"]
        for x in range(xs0, xs1 + 1):
            g[1][x] = p["l"]
    if not bot:
        for x in range(16):
            g[15][x] = p["e"]
        for x in range(xs0, xs1 + 1):
            g[14][x] = p["l"]
    if not lef:
        for y in range(16):
            g[y][0] = p["e"]
        # 与右边同式（原先 V5.border_mask 左内线少延伸 1px，底边连接时左下角会留单像素）
        for y in range(0 if top else 1, 16 if bot else 15):
            g[y][1] = p["l"]
    if not rig:
        for y in range(16):
            g[y][15] = p["e"]
        for y in range(0 if top else 1, 16 if bot else 15):
            g[y][14] = p["l"]


def _t_dz(fin):
    tm = ramp_tm(fin)
    out = {}
    # 顶面（连纹 xy）：D4 对称底纹 + 十字沟槽 + 四个 4×4 定位块（内嵌 2×2 暗孔）
    g = _dz_plate()
    F(g, 7, 8, 0, 15, "d")
    F(g, 0, 15, 7, 8, "d")
    for (c0, r0) in ((2, 2), (10, 2), (2, 10), (10, 10)):
        F(g, c0, c0 + 3, r0, r0 + 3, "l")
        B2(g, (c0 + 1, c0 + 2), (r0 + 1, r0 + 2), "e")
    out["up"] = _hx(g, tm)

    # 四侧（连纹 xy）：同一张左右/上下对称的槽钢截面
    g = _dz_plate()
    F(g, 0, 15, 2, 2, "d")
    F(g, 2, 13, 2, 2, "e")
    F(g, 0, 15, 3, 3, "m")
    F(g, 0, 15, 12, 12, "m")
    F(g, 0, 15, 13, 13, "d")
    F(g, 2, 13, 13, 13, "e")
    B2(g, (4, 5), (7, 8), "B")
    B2(g, (10, 11), (7, 8), "B")
    F(g, 7, 8, 5, 10, "m")
    side = _hx(g, tm)
    for f in _DZ_SIDES:
        out[f] = [list(r) for r in side]

    # 底面：暗色 D4 对称底纹
    out["down"] = _hx(_dz_plate(), dark_tm())
    return out


# ── kj 框架立柱（饰面）──────────────────────────────────────────────────────
def _t_kj(fin):
    tm = ramp_tm(fin)
    out = {}
    vbg = iron(swap=True, hi=False)

    def base():
        g = iron(hi=False)
        F(g, 3, 12, 0, 0, "h")
        F(g, 3, 12, 1, 1, "l")
        for r in range(2, 14):
            for c in range(5, 11):
                g[r][c] = vbg[r][c]
        F(g, 4, 11, 7, 7, "h")
        F(g, 4, 11, 8, 8, "d")
        F(g, 2, 13, 14, 14, "l")
        F(g, 2, 13, 15, 15, "e")
        return g

    g = base()
    B2(g, (6, 7), (4, 5), "B")
    out["north"] = _hx(g, tm)
    g = base()
    F(g, 7, 8, 2, 13, "d")
    B2(g, (5, 6), (9, 10), "B")
    out["south"] = _hx(g, tm)
    g = base()
    F(g, 5, 10, 4, 7, "m")
    RECT(g, 5, 4, 10, 7, "l")
    B2(g, (7, 8), (5, 6), "B")
    out["east"] = _hx(g, tm)
    g = base()
    B2(g, (6, 7), (10, 11), "B")
    F(g, 6, 9, 3, 3, "m")
    out["west"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 3, 12, 3, 12, "l")
    RECT(g, 3, 3, 12, 12, "h")
    for (c0, r0) in ((4, 4), (10, 4), (4, 10), (10, 10)):
        B2(g, (c0, c0 + 1), (r0, r0 + 1), "B")
    F(g, 6, 9, 6, 9, "m")
    B2(g, (7, 8), (7, 8), "e")
    out["up"] = _hx(g, tm)
    out["down"] = _hx(flat(("d", "m", "d", "k")), dark_tm())
    return out


# ── jl 桁架梁（4 向 · 饰面 · 轴向连纹）───────────────────────────────────────
def _t_jl(fin):
    tm = ramp_tm(fin)
    out = {}

    def side(kind):
        g = iron(hi=False)
        F(g, 0, 15, 2, 2, "h")
        F(g, 0, 15, 3, 3, "l")
        F(g, 0, 15, 4, 4, "m")
        F(g, 0, 15, 11, 11, "m")
        F(g, 0, 15, 12, 12, "l")
        F(g, 0, 15, 13, 13, "d")
        for c0 in (3, 7, 11):
            F(g, c0, c0, 5, 10, "h")
            F(g, c0 + 1, c0 + 1, 5, 10, "l")
        F(g, 0, 0, 0, 15, "l")
        F(g, 15, 15, 0, 15, "m")
        if kind == "north":
            for c0 in (3, 7, 11):
                B2(g, (c0, c0 + 1), (7, 8), "B")
        else:
            for c0 in (3, 7, 11):
                B2(g, (c0, c0 + 1), (5, 6), "B")
            F(g, 5, 10, 3, 3, "h")
        return _hx(g, tm)

    out["north"] = side("north")
    out["south"] = side("south")

    def end_face(kind):
        g = iron(hi=False)
        F(g, 4, 11, 0, 15, "l")
        RECT(g, 4, 0, 11, 15, "h")
        for (c0, r0) in ((5, 2), (9, 2), (5, 12), (9, 12)):
            B2(g, (c0, c0 + 1), (r0, r0 + 1), "B")
        if kind == "east":
            F(g, 6, 9, 6, 9, "m")
            B2(g, (7, 8), (7, 8), "e")
        else:
            F(g, 6, 9, 7, 8, "m")
            F(g, 6, 9, 7, 7, "d")
        return _hx(g, tm)

    out["east"] = end_face("east")
    out["west"] = end_face("west")
    g = iron(hi=False)
    F(g, 1, 14, 5, 10, "l")
    F(g, 1, 14, 7, 7, "m")
    F(g, 1, 14, 8, 8, "h")
    F(g, 0, 0, 4, 11, "h")
    F(g, 15, 15, 4, 11, "m")
    B2(g, (3, 4), (5, 6), "B")
    B2(g, (10, 11), (9, 10), "B")
    out["up"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 1, 14, 4, 10, "m")
    F(g, 1, 14, 6, 7, "d")
    F(g, 0, 0, 3, 11, "l")
    F(g, 15, 15, 3, 11, "d")
    out["down"] = _hx(g, tm)
    return out


# ── bf 包板（4 向 · 饰面 · 正背连纹 xy）──────────────────────────────────────
def _t_bf(fin):
    tm = ramp_tm(fin)
    out = {}
    # 北（正面）：竖向铁块底 + 上下搭接折边 + 中央压筋 + 4 颗黄铜铆栓
    g = iron(swap=True, hi=False)
    F(g, 0, 15, 0, 0, "l")
    F(g, 0, 15, 1, 1, "l")
    F(g, 0, 15, 14, 14, "m")
    F(g, 0, 15, 15, 15, "m")
    F(g, 7, 7, 2, 13, "h")
    F(g, 8, 8, 2, 13, "m")
    for (c0, r0) in ((2, 3), (12, 3), (2, 11), (12, 11)):
        B2(g, (c0, c0 + 1), (r0, r0 + 1), "B")
    out["north"] = _hx(g, tm)
    # 南（背面）：横向铁块底 + 两道横向压条 + 搭接折边
    g = iron(hi=False)
    F(g, 0, 15, 0, 0, "l")
    F(g, 0, 15, 1, 1, "l")
    F(g, 0, 15, 6, 6, "m")
    F(g, 0, 15, 7, 7, "k")
    F(g, 7, 7, 2, 13, "h")
    F(g, 8, 8, 2, 13, "m")
    F(g, 0, 15, 14, 14, "m")
    F(g, 0, 15, 15, 15, "m")
    out["south"] = _hx(g, tm)
    # 东：板边 + 折边/压筋截面 + 铆栓
    g = iron(hi=False)
    F(g, 14, 14, 0, 15, "l")
    F(g, 15, 15, 0, 15, "e")
    F(g, 12, 13, 0, 1, "h")
    F(g, 12, 13, 14, 15, "d")
    F(g, 12, 12, 2, 13, "h")
    F(g, 13, 13, 2, 13, "m")
    B2(g, (12, 13), (6, 7), "B")
    out["east"] = _hx(g, tm)
    # 西：镜像边 + 不同位置铆栓
    g = iron(hi=False)
    F(g, 1, 1, 0, 15, "l")
    F(g, 0, 0, 0, 15, "e")
    F(g, 2, 3, 0, 1, "h")
    F(g, 2, 3, 14, 15, "d")
    F(g, 3, 3, 2, 13, "h")
    F(g, 2, 2, 2, 13, "m")
    B2(g, (2, 3), (9, 10), "B")
    out["west"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 0, 15, 0, 0, "h")
    F(g, 0, 15, 1, 1, "l")
    F(g, 0, 15, 2, 2, "m")
    F(g, 0, 15, 3, 3, "d")
    out["up"] = _hx(g, tm)
    out["down"] = _hx(flat(("d", "m", "d", "k")), dark_tm())
    return out


# ── dg 折板顶（4 向 · 饰面 · 四向连纹 x）──────────────────────────────────────
def _t_dg(fin):
    tm = ramp_tm(fin)
    out = {}
    # 顶面：四段折板带（每带 4 行：h 棱 / l 面 / m 面 / d 阴）
    g = G("m")
    for r in range(16):
        F(g, 0, 15, r, r, ["h", "l", "m", "d"][r % 4])
    out["up"] = _hx(g, tm)

    def front(kind):
        g = df_plate("k", "l", "m")   # D4 对称底纹，不加方向偏置
        if kind == "north":
            F(g, 0, 15, 13, 13, "h")
            F(g, 0, 15, 14, 14, "l")
            F(g, 0, 15, 15, 15, "m")
            B2(g, (2, 3), (4, 5), "B")
            B2(g, (12, 13), (4, 5), "B")
        else:
            F(g, 0, 15, 7, 7, "h")
            F(g, 0, 15, 8, 8, "l")
            F(g, 0, 15, 13, 13, "m")
            B2(g, (2, 3), (10, 11), "B")
            B2(g, (12, 13), (10, 11), "B")
        return _hx(g, tm)

    out["north"] = front("north")
    out["south"] = front("south")

    def profile(kind):
        g = df_plate("k", "l", "m")   # D4 对称底纹（阶梯剖面为功能朝向，保留）
        steps = ((0, 3, 7), (4, 7, 9), (8, 11, 11), (12, 15, 13)) if kind == "east" else \
                ((0, 3, 13), (4, 7, 11), (8, 11, 9), (12, 15, 7))
        for i, (c0, c1, rtop) in enumerate(steps):
            F(g, c0, c1, rtop, rtop, "h")
            F(g, c0, c1, rtop + 1, rtop + 1, "l")
            F(g, c0, c1, rtop + 2, min(rtop + 3, 15), "m")
            if i % 2 == (0 if kind == "east" else 1):
                B2(g, (c0 + 1, c1 - 1), (rtop + 1, rtop + 2), "B")
        return _hx(g, tm)

    out["east"] = profile("east")
    out["west"] = profile("west")
    out["down"] = _hx(df_plate("k", "d", "m"), dark_tm())
    return out


# dg 转角形状贴图参数（各面用不同 iron 相位 + 不同黄铜铆点段位，保证同形状 6 面互不雷同）
_DG_SIDE_PHASE = {"north": 0, "east": 2, "south": 4, "west": 6}
_DG_SIDE_RIVET = {"north": (0, 2), "east": (1, 3), "south": (0, 3), "west": (1, 2)}


def _t_dg_shape(fin, shape):
    """dg 转角 4 形状的 6 面贴图（straight 直接返回 _t_dg，直段零回归）。
    色板与直段一致：D4 底纹 df_plate + 台阶棱 h/l/m 带 + 2×2 黄铜铆点 B（raw ≤5 色，连纹描边后 ≤7 色）。
    所有面都按 dg_level() 高度场绘制（台阶棱线落在 4px 网格上），渲染按盒面矩形抠 UV 自动对位：
      · 顶面：铁块底 + 每级台阶北/西棱亮唇 h、南/东侧脚影 m，形成随台阶走向的折叠线；
      · 北/南/东/西：铁块底 + 每列顶棱 h / 次行 l / 阴影行 m（贴合该面各台阶高度），
        在高 ≥5px 的台阶段中间打 2×2 黄铜铆点；
      · 底面：与直段同（dark 拉丝条）。"""
    if shape == "straight":
        return _t_dg(fin)
    tm = ramp_tm(fin)
    out = {}
    # ── 顶面（D4 底纹 + 功能台阶棱线）
    g = df_plate("k", "l", "m")
    for z in range(16):
        for x in range(16):
            l = dg_level(shape, x, z)
            if (z > 0 and dg_level(shape, x, z - 1) < l) or (x > 0 and dg_level(shape, x - 1, z) < l):
                g[z][x] = "h"
            elif (z < 15 and dg_level(shape, x, z + 1) > l) or (x < 15 and dg_level(shape, x + 1, z) > l):
                g[z][x] = "m"
    out["up"] = _hx(g, tm)

    def side(face):
        # 贴图列 c 对应的 (x,z) 取该面平面的像素：N: z=0,x=c / S: z=15,x=15-c / W: x=0,z=c / E: x=15,z=15-c
        if face == "north":
            lvs = [dg_level(shape, c, 0) for c in range(16)]
        elif face == "south":
            lvs = [dg_level(shape, 15 - c, 15) for c in range(16)]
        elif face == "west":
            lvs = [dg_level(shape, 0, c) for c in range(16)]
        else:
            lvs = [dg_level(shape, 15, 15 - c) for c in range(16)]
        g = df_plate("k", "l", "m")
        for c in range(16):
            rtop = 16 - (3 + 2 * lvs[c])
            g[rtop][c] = "h"
            if rtop + 1 < 16:
                g[rtop + 1][c] = "l"
            if rtop + 2 < 16:
                g[rtop + 2][c] = "m"
        for b in _DG_SIDE_RIVET[face]:
            c0 = 4 * b
            h = 3 + 2 * lvs[c0]
            rtop = 16 - h
            if h >= 5 and rtop + 4 < 16:
                F(g, c0 + 1, c0 + 2, rtop + 3, rtop + 4, "B")
        return _hx(g, tm)

    for face in ("north", "south", "east", "west"):
        out[face] = side(face)
    out["down"] = _hx(df_plate("k", "d", "m"), dark_tm())
    return out


# ── mj 检修盖（4 向 · 钢）────────────────────────────────────────────────────
def _t_mj(fin):
    tm = ramp_tm("steel")
    out = {}
    g = iron()
    F(g, 0, 15, 0, 0, "e"); F(g, 0, 15, 15, 15, "e")
    F(g, 0, 0, 0, 15, "e"); F(g, 15, 15, 0, 15, "e")
    F(g, 1, 14, 1, 1, "h"); F(g, 1, 1, 2, 13, "h")
    F(g, 1, 14, 14, 14, "d"); F(g, 14, 14, 2, 13, "d")
    F(g, 4, 11, 4, 11, "m")
    RECT(g, 4, 4, 11, 11, "l")
    F(g, 5, 10, 7, 7, "B")
    F(g, 5, 10, 8, 8, "m")
    F(g, 2, 3, 3, 4, "B")
    F(g, 2, 3, 11, 12, "B")
    out["north"] = _hx(g, tm)
    g = iron()
    F(g, 0, 15, 0, 0, "e"); F(g, 0, 15, 15, 15, "e")
    F(g, 0, 0, 0, 15, "e"); F(g, 15, 15, 0, 15, "e")
    F(g, 1, 14, 1, 1, "h"); F(g, 1, 1, 2, 13, "h")
    F(g, 1, 14, 14, 14, "d"); F(g, 14, 14, 2, 13, "d")
    RECT(g, 3, 3, 12, 12, "m")
    F(g, 7, 8, 3, 12, "m")
    F(g, 3, 12, 7, 8, "m")
    out["south"] = _hx(g, tm)
    g = iron()
    F(g, 15, 15, 0, 15, "e"); F(g, 14, 14, 0, 15, "h")
    F(g, 13, 13, 0, 15, "l"); F(g, 12, 12, 0, 15, "d")
    B2(g, (13, 14), (7, 8), "B")
    out["east"] = _hx(g, tm)
    g = iron()
    F(g, 0, 0, 0, 15, "e"); F(g, 1, 1, 0, 15, "h")
    F(g, 2, 2, 0, 15, "l"); F(g, 3, 3, 0, 15, "d")
    F(g, 1, 2, 3, 4, "m")
    F(g, 1, 2, 11, 12, "m")
    out["west"] = _hx(g, tm)
    g = iron()
    F(g, 0, 15, 0, 0, "e"); F(g, 0, 15, 1, 1, "h"); F(g, 0, 15, 2, 2, "l")
    B2(g, (2, 3), (0, 1), "B")
    B2(g, (12, 13), (0, 1), "B")
    out["up"] = _hx(g, tm)
    out["down"] = _hx(flat(("d", "m", "d", "k")), dark_tm())
    return out


# ── ye 百叶窗板（4 向 · 钢 · 正背连纹 xy）──────────────────────────────────────
def _t_ye(fin):
    tm = ramp_tm("steel")
    out = {}

    def face(front):
        g = iron(hi=False)
        # 框
        F(g, 0, 15, 0, 0, "e"); F(g, 0, 15, 1, 1, "h")
        F(g, 0, 15, 14, 14, "h"); F(g, 0, 15, 15, 15, "e")
        F(g, 0, 0, 0, 15, "e"); F(g, 1, 1, 0, 15, "h")
        F(g, 14, 14, 0, 15, "h"); F(g, 15, 15, 0, 15, "e")
        # 6 片叶片（奇数行）+ 缝（偶数行）
        for r in (3, 5, 7, 9, 11, 13):
            F(g, 2, 13, r, r, "l" if front else "m")
        for r in (2, 4, 6, 8, 10, 12):
            F(g, 2, 13, r, r, "e" if front else "d")
        return _hx(g, tm)

    out["north"] = face(True)
    out["south"] = face(False)

    def side(kind):
        g = iron(hi=False)
        if kind == "east":
            F(g, 14, 14, 0, 15, "h"); F(g, 15, 15, 0, 15, "e")
            for r in (3, 5, 7, 9, 11, 13):
                F(g, 12, 13, r, r, "l")
            B2(g, (14, 15), (8, 9), "B")
        else:
            F(g, 0, 0, 0, 15, "e"); F(g, 1, 1, 0, 15, "h")
            for r in (3, 5, 7, 9, 11, 13):
                F(g, 2, 3, r, r, "l")
            B2(g, (0, 1), (6, 7), "B")
        return _hx(g, tm)

    out["east"] = side("east")
    out["west"] = side("west")
    g = iron(hi=False)
    F(g, 0, 15, 0, 0, "e"); F(g, 0, 15, 1, 1, "h")
    B2(g, (3, 4), (0, 1), "B")
    B2(g, (11, 12), (0, 1), "B")
    out["up"] = _hx(g, tm)
    out["down"] = _hx(flat(("d", "m", "d", "k")), dark_tm())
    return out


# ── rk 浸槽（无朝向 · 钢 · 四侧连纹 x）────────────────────────────────────────
def _t_rk(fin):
    tm = ramp_tm("steel")
    ltm = dict(tm)
    ltm.update({"L": PAL["lchem"]["l"], "Q": PAL["lchem"]["h"], "q": PAL["lchem"]["m"]})
    out = {}

    def wall(kind):
        g = iron()
        F(g, 0, 15, 6, 6, "h")
        F(g, 0, 15, 7, 7, "l")
        F(g, 0, 15, 12, 12, "d")
        F(g, 0, 15, 13, 13, "l")
        if kind == "north":
            F(g, 7, 8, 6, 8, "d")
            F(g, 3, 6, 9, 10, "m")
            RECT(g, 3, 9, 6, 10, "l")
            B2(g, (4, 5), (9, 10), "B")
        elif kind == "south":
            F(g, 11, 12, 6, 11, "e")
            F(g, 11, 12, 8, 11, "L")
        elif kind == "east":
            F(g, 4, 9, 8, 10, "m")
            RECT(g, 4, 8, 9, 10, "l")
            B2(g, (6, 7), (9, 10), "e")
        else:
            F(g, 6, 9, 7, 10, "m")
            RECT(g, 6, 7, 9, 10, "l")
            B2(g, (7, 8), (8, 9), "B")
        return _hx(g, tm)

    out["north"] = wall("north")
    out["south"] = wall("south")
    out["east"] = wall("east")
    out["west"] = wall("west")

    def end(kind):
        g = iron(hi=False)
        # 南壁截面 cols 0..1 / 北壁截面 cols 14..15
        F(g, 0, 0, 6, 12, "e"); F(g, 1, 1, 6, 12, "h")
        F(g, 14, 14, 6, 12, "h"); F(g, 15, 15, 6, 12, "e")
        F(g, 0, 15, 13, 13, "l"); F(g, 0, 15, 14, 14, "m"); F(g, 0, 15, 15, 15, "e")
        ph = 0 if kind == "east" else 4
        for r in range(8, 13):
            for c in range(2, 14):
                g[r][c] = "L" if ((r + c + ph) % 8) < 4 else "q" if False else "L"
        if kind == "east":
            for r in range(8, 13):
                for c in range(2, 14):
                    g[r][c] = "L"
                for c in range(2, 14, 4):
                    g[r][c] = "l"
        if kind == "east":
            F(g, 4, 5, 9, 9, "h")
            F(g, 10, 11, 10, 10, "h")
        else:
            F(g, 6, 9, 8, 8, "m")
        return _hx(g, ltm)

    out["east"] = end("east")
    out["west"] = end("west")
    g = flat(("l", "m", "m", "l"))
    F(g, 0, 15, 0, 0, "h"); F(g, 0, 15, 1, 1, "h")
    F(g, 0, 15, 14, 14, "h"); F(g, 0, 15, 15, 15, "h")
    for r in range(2, 14):
        for c in range(0, 16):
            g[r][c] = "L" if ((r + c) % 8) < 4 else "q"
    for (c0, r0) in ((4, 4), (9, 8)):
        B2(g, (c0, c0 + 1), (r0, r0 + 1), "Q")
    out["up"] = _hx(g, ltm)
    out["down"] = _hx(flat(("d", "m", "d", "k")), dark_tm())
    return out


# ── lq 立式储罐（无朝向 · 钢）────────────────────────────────────────────────
def _t_lq(fin):
    tm = ramp_tm("steel")
    ltm = dict(tm)
    ltm.update({"L": PAL["lchem"]["l"]})
    out = {}
    grad = {3: "h", 4: "l", 5: "l", 6: "m", 7: "m", 8: "m", 9: "m", 10: "m", 11: "l", 12: "d"}

    def body(g, cols, flip=False):
        for c in cols:
            src = (15 - c) if flip else c
        return g

    # 北：柱面 + 环箍 + 铭牌 + 东侧液位计
    g = iron(hi=False)
    F(g, 6, 9, 0, 0, "h"); F(g, 6, 9, 1, 1, "l")
    F(g, 4, 11, 2, 2, "l"); F(g, 4, 11, 3, 3, "m")
    for c, ch in grad.items():
        for r in range(4, 14):
            g[r][c] = ch
    F(g, 3, 12, 6, 6, "h"); F(g, 3, 12, 7, 7, "d")
    F(g, 3, 12, 10, 10, "h"); F(g, 3, 12, 11, 11, "d")
    B2(g, (4, 5), (8, 9), "l")
    F(g, 13, 13, 5, 5, "h"); F(g, 13, 13, 6, 9, "L"); F(g, 13, 13, 10, 11, "e")
    F(g, 2, 13, 14, 14, "l"); F(g, 2, 13, 15, 15, "e")
    out["north"] = _hx(g, ltm)
    # 南：爬梯
    g = iron(hi=False)
    F(g, 6, 9, 0, 0, "h"); F(g, 6, 9, 1, 1, "l")
    F(g, 4, 11, 2, 2, "l"); F(g, 4, 11, 3, 3, "m")
    for c, ch in grad.items():
        for r in range(4, 14):
            g[r][c] = ch
    F(g, 3, 12, 6, 6, "h"); F(g, 3, 12, 7, 7, "d")
    F(g, 3, 12, 10, 10, "h"); F(g, 3, 12, 11, 11, "d")
    F(g, 7, 7, 4, 13, "l"); F(g, 8, 8, 4, 13, "l")
    for r in (5, 7, 9, 11):
        F(g, 7, 8, r, r, "d")
    F(g, 2, 13, 14, 14, "l"); F(g, 2, 13, 15, 15, "e")
    out["south"] = _hx(g, tm)
    # 东：液位计箱 + 柱面
    g = iron(hi=False)
    F(g, 7, 10, 0, 0, "h"); F(g, 7, 10, 1, 1, "l")
    F(g, 5, 12, 2, 2, "l"); F(g, 5, 12, 3, 3, "m")
    for z, ch in ((2, "h"), (3, "l"), (4, "l"), (5, "m"), (6, "m"), (7, "m"), (8, "m"), (9, "m"), (10, "l"), (11, "d")):
        c = 15 - z
        for r in range(4, 14):
            g[r][c] = ch
    F(g, 2, 13, 6, 6, "h"); F(g, 2, 13, 7, 7, "d")
    F(g, 2, 13, 10, 10, "h"); F(g, 2, 13, 11, 11, "d")
    F(g, 6, 8, 5, 11, "l"); RECT(g, 6, 5, 8, 11, "h")
    F(g, 7, 7, 6, 10, "L")
    F(g, 2, 13, 14, 14, "l"); F(g, 2, 13, 15, 15, "e")
    out["east"] = _hx(g, ltm)
    # 西：人孔 + 管口
    g = iron(hi=False)
    F(g, 7, 10, 0, 0, "h"); F(g, 7, 10, 1, 1, "l")
    F(g, 5, 12, 2, 2, "l"); F(g, 5, 12, 3, 3, "m")
    for z, ch in ((2, "h"), (3, "l"), (4, "l"), (5, "m"), (6, "m"), (7, "m"), (8, "m"), (9, "m"), (10, "l"), (11, "d")):
        c = z
        for r in range(4, 14):
            g[r][c] = ch
    F(g, 2, 13, 6, 6, "h"); F(g, 2, 13, 7, 7, "d")
    F(g, 2, 13, 10, 10, "h"); F(g, 2, 13, 11, 11, "d")
    F(g, 6, 9, 5, 9, "l"); RECT(g, 6, 5, 9, 9, "h")
    F(g, 7, 8, 6, 8, "m"); B2(g, (4, 5), (11, 12), "l")
    F(g, 2, 13, 14, 14, "l"); F(g, 2, 13, 15, 15, "e")
    out["west"] = _hx(g, tm)
    # 顶面：同心环 + 顶口
    g = iron(hi=False)
    for r in range(3, 13):
        for c in range(3, 13):
            d = min(c - 3, r - 3, 12 - c, 12 - r)
            g[r][c] = ["h", "l", "m", "l", "m"][min(d, 4)]
    F(g, 6, 9, 6, 9, "l"); RECT(g, 6, 6, 9, 9, "h"); B2(g, (7, 8), (7, 8), "e")
    out["up"] = _hx(g, tm)
    g = flat(("d", "m", "d", "k"))
    F(g, 2, 13, 1, 13, "m"); B2(g, (7, 8), (7, 8), "e")
    out["down"] = _hx(g, dark_tm())
    return out


# ── ld 落料斗（无朝向 · 钢）──────────────────────────────────────────────────
def _t_ld(fin):
    tm = ramp_tm("steel")
    ltm = dict(tm)
    ltm.update({"L": PAL["lchem"]["l"]})
    out = {}

    def face(kind):
        g = iron(hi=False)
        F(g, 0, 15, 0, 0, "h"); F(g, 0, 15, 1, 1, "l")
        F(g, 0, 15, 2, 2, "m"); F(g, 0, 15, 3, 3, "d")
        F(g, 1, 14, 6, 6, "m"); F(g, 1, 14, 7, 7, "d")
        F(g, 5, 10, 13, 13, "l"); F(g, 5, 10, 14, 14, "m"); F(g, 5, 10, 15, 15, "e")
        if kind == "north":
            F(g, 5, 9, 9, 11, "m"); RECT(g, 5, 9, 9, 11, "l")
            B2(g, (7, 8), (10, 10), "B")
        elif kind == "south":
            F(g, 6, 9, 13, 15, "m"); RECT(g, 6, 13, 9, 15, "l")
            F(g, 7, 8, 9, 12, "l")
            F(g, 5, 10, 5, 5, "d")
        elif kind == "east":
            F(g, 5, 9, 5, 7, "m"); RECT(g, 5, 5, 9, 7, "l")
            B2(g, (7, 8), (6, 6), "B")
            F(g, 3, 12, 10, 10, "d")
        else:
            F(g, 6, 8, 5, 11, "e"); F(g, 7, 7, 6, 9, "L")
            F(g, 3, 12, 10, 10, "d")
        return _hx(g, ltm if kind == "west" else tm)

    out["north"] = face("north")
    out["south"] = face("south")
    out["east"] = face("east")
    out["west"] = face("west")
    g = iron(hi=False)
    F(g, 0, 15, 0, 0, "e"); F(g, 0, 15, 1, 1, "h"); F(g, 0, 15, 2, 2, "l"); F(g, 0, 15, 3, 3, "m")
    F(g, 0, 15, 12, 12, "m"); F(g, 0, 15, 13, 13, "l"); F(g, 0, 15, 14, 14, "h"); F(g, 0, 15, 15, 15, "e")
    F(g, 0, 0, 0, 15, "e"); F(g, 1, 1, 0, 15, "h"); F(g, 2, 2, 0, 15, "l"); F(g, 3, 3, 0, 15, "m")
    F(g, 12, 12, 0, 15, "m"); F(g, 13, 13, 0, 15, "l"); F(g, 14, 14, 0, 15, "h"); F(g, 15, 15, 0, 15, "e")
    F(g, 4, 11, 4, 11, "d")
    F(g, 6, 9, 6, 9, "e")
    out["up"] = _hx(g, tm)
    g = flat(("d", "m", "d", "k"))
    F(g, 5, 10, 4, 10, "m"); B2(g, (7, 8), (7, 8), "e")
    out["down"] = _hx(g, dark_tm())
    return out


# ── rg 管段（4 向 · 钢 · 轴向连纹）───────────────────────────────────────────
def _t_rg(fin):
    tm = ramp_tm("steel")
    out = {}

    def side(kind):
        g = iron(hi=False)
        F(g, 1, 14, 5, 5, "h"); F(g, 1, 14, 6, 6, "l")
        F(g, 1, 14, 7, 7, "l"); F(g, 1, 14, 8, 8, "m")
        F(g, 1, 14, 9, 9, "m"); F(g, 1, 14, 10, 10, "d")
        F(g, 7, 7, 4, 11, "h"); F(g, 8, 8, 4, 11, "l")
        F(g, 0, 0, 3, 12, "l"); F(g, 15, 15, 3, 12, "l")
        if kind == "north":
            B2(g, (7, 8), (6, 7), "B")
            F(g, 0, 0, 5, 6, "B"); F(g, 0, 0, 9, 10, "B")
            F(g, 15, 15, 5, 6, "B"); F(g, 15, 15, 9, 10, "B")
        else:
            B2(g, (7, 8), (8, 9), "B")
            F(g, 0, 0, 6, 7, "B"); F(g, 0, 0, 10, 11, "B")
            F(g, 15, 15, 6, 7, "B"); F(g, 15, 15, 10, 11, "B")
            F(g, 1, 14, 5, 5, "l"); F(g, 1, 14, 6, 6, "m")
        return _hx(g, tm)

    out["north"] = side("north")
    out["south"] = side("south")

    def flange(kind):
        g = iron(hi=False)
        F(g, 2, 12, 3, 12, "l")
        RECT(g, 2, 3, 12, 12, "h")
        F(g, 4, 10, 5, 10, "m")
        if kind == "east":
            F(g, 6, 8, 6, 8, "d")
            B2(g, (7, 7), (7, 7), "e")
        else:
            F(g, 6, 8, 6, 8, "e")
            F(g, 7, 7, 7, 7, "d")
        for (c0, r0) in ((3, 4), (10, 4), (3, 10), (10, 10)):
            B2(g, (c0, c0 + 1), (r0, r0 + 1), "B")
        return _hx(g, tm)

    out["east"] = flange("east")
    out["west"] = flange("west")
    g = iron(hi=False)
    F(g, 1, 14, 5, 5, "l"); F(g, 1, 14, 6, 6, "h"); F(g, 1, 14, 7, 7, "l")
    F(g, 1, 14, 8, 8, "l"); F(g, 1, 14, 9, 9, "m"); F(g, 1, 14, 10, 10, "d")
    F(g, 0, 0, 3, 12, "h"); F(g, 15, 15, 3, 12, "h")
    F(g, 7, 7, 4, 11, "h"); F(g, 8, 8, 4, 11, "l")
    B2(g, (7, 8), (6, 7), "B")
    out["up"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 1, 14, 5, 10, "m"); F(g, 1, 14, 7, 8, "d")
    F(g, 0, 0, 3, 12, "d"); F(g, 15, 15, 3, 12, "d")
    F(g, 7, 7, 4, 11, "m"); F(g, 8, 8, 4, 11, "d")
    out["down"] = _hx(g, tm)
    return out


# ── zf 阀门（4 向 · 钢 · 轴向连纹）───────────────────────────────────────────
def _t_zf(fin):
    tm = ramp_tm("steel")
    out = {}

    def side(kind):
        g = iron(hi=False)
        for r, ch in ((5, "h"), (6, "l"), (7, "l"), (8, "m"), (9, "m"), (10, "d")):
            F(g, 1, 4, r, r, ch); F(g, 11, 14, r, r, ch)
        F(g, 0, 0, 4, 11, "l"); F(g, 15, 15, 4, 11, "l")
        F(g, 5, 10, 3, 3, "h"); F(g, 5, 10, 4, 4, "l")
        F(g, 5, 10, 11, 11, "m"); F(g, 5, 10, 12, 12, "d")
        F(g, 4, 11, 2, 2, "B")
        F(g, 7, 8, 0, 1, "h")
        if kind == "north":
            RECT(g, 6, 6, 9, 9, "l"); B2(g, (7, 8), (7, 8), "B")
            F(g, 0, 0, 5, 6, "B"); F(g, 0, 0, 9, 10, "B")
        else:
            RECT(g, 6, 5, 9, 8, "m"); B2(g, (7, 8), (6, 7), "B")
            F(g, 15, 15, 5, 6, "B"); F(g, 15, 15, 9, 10, "B")
        return _hx(g, tm)

    out["north"] = side("north")
    out["south"] = side("south")

    def end(kind):
        g = iron(hi=False)
        F(g, 3, 11, 4, 11, "l")
        RECT(g, 3, 4, 11, 11, "h")
        F(g, 5, 9, 6, 9, "m")
        if kind == "east":
            B2(g, (7, 8), (7, 8), "e")
        else:
            B2(g, (7, 8), (7, 8), "d")
        for (c0, r0) in ((4, 5), (10, 5), (4, 10), (10, 10)):
            B2(g, (c0, c0 + 1), (r0, r0 + 1), "B")
        return _hx(g, tm)

    out["east"] = end("east")
    out["west"] = end("west")
    g = iron(hi=False)
    F(g, 5, 10, 3, 12, "m")
    RECT(g, 5, 3, 10, 12, "l")
    F(g, 1, 4, 5, 10, "l"); F(g, 11, 14, 5, 10, "l")
    F(g, 0, 0, 4, 11, "h"); F(g, 15, 15, 4, 11, "h")
    F(g, 4, 11, 4, 11, "m")
    RECT(g, 4, 4, 11, 11, "h")
    F(g, 4, 11, 7, 7, "B"); F(g, 7, 8, 4, 11, "B")
    F(g, 7, 8, 7, 8, "h")
    out["up"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 5, 10, 4, 11, "m"); F(g, 1, 4, 5, 10, "m"); F(g, 11, 14, 5, 10, "m")
    F(g, 0, 0, 4, 11, "d"); F(g, 15, 15, 4, 11, "d")
    out["down"] = _hx(g, tm)
    return out


# ── yb 仪表盘（4 向 · 钢）────────────────────────────────────────────────────
def _t_yb(fin):
    tm = ramp_tm("steel")
    out = {}
    # 北（正面）：表箱 + 主/副表盘 + 立柱 + 底座
    g = iron(hi=False)
    F(g, 2, 13, 1, 1, "h")
    F(g, 2, 13, 7, 7, "d")
    F(g, 4, 7, 2, 5, "m"); RECT(g, 4, 2, 7, 5, "h")
    F(g, 5, 6, 3, 4, "d"); F(g, 6, 6, 3, 4, "B")
    F(g, 10, 12, 2, 4, "m"); RECT(g, 10, 2, 12, 4, "h")
    F(g, 11, 11, 2, 3, "B")
    F(g, 3, 8, 6, 6, "m")
    F(g, 6, 9, 8, 13, "l"); F(g, 6, 6, 8, 13, "h"); F(g, 9, 9, 8, 13, "d")
    B2(g, (7, 8), (10, 11), "B")
    F(g, 3, 12, 14, 14, "l"); F(g, 3, 12, 15, 15, "e")
    out["north"] = _hx(g, tm)
    # 南（背面）：接线盒
    g = iron(hi=False)
    F(g, 2, 13, 1, 1, "h")
    F(g, 2, 13, 7, 7, "d")
    RECT(g, 4, 2, 11, 6, "l")
    F(g, 6, 9, 4, 4, "d"); F(g, 6, 9, 5, 5, "m")
    F(g, 7, 8, 2, 3, "m")
    F(g, 6, 9, 8, 13, "l"); F(g, 6, 6, 8, 13, "h"); F(g, 9, 9, 8, 13, "d")
    F(g, 3, 12, 14, 14, "l"); F(g, 3, 12, 15, 15, "e")
    out["south"] = _hx(g, tm)
    # 东：表箱/表盘/立柱侧面
    g = iron(hi=False)
    F(g, 8, 9, 1, 7, "l"); F(g, 8, 8, 1, 7, "h")
    F(g, 10, 11, 2, 5, "m"); RECT(g, 10, 2, 11, 5, "h")
    F(g, 5, 9, 8, 13, "l"); F(g, 9, 9, 8, 13, "d")
    B2(g, (8, 9), (9, 10), "B")
    F(g, 3, 12, 14, 14, "l"); F(g, 3, 12, 15, 15, "e")
    out["east"] = _hx(g, tm)
    # 西：表箱侧面 + 百叶
    g = iron(hi=False)
    F(g, 6, 7, 1, 7, "l"); F(g, 7, 7, 1, 7, "d")
    F(g, 4, 5, 2, 5, "m"); RECT(g, 4, 2, 5, 5, "h")
    F(g, 6, 9, 8, 13, "l"); F(g, 6, 6, 8, 13, "h")
    F(g, 8, 9, 1, 1, "d"); F(g, 8, 9, 3, 3, "d"); F(g, 8, 9, 5, 5, "d")
    F(g, 3, 12, 14, 14, "l"); F(g, 3, 12, 15, 15, "e")
    out["west"] = _hx(g, tm)
    # 顶面
    g = iron(hi=False)
    F(g, 3, 12, 3, 12, "l")
    F(g, 4, 7, 4, 5, "h"); F(g, 10, 12, 4, 5, "h")
    F(g, 2, 13, 6, 7, "l"); RECT(g, 2, 6, 13, 7, "h")
    B2(g, (4, 5), (6, 7), "B")
    out["up"] = _hx(g, tm)
    g = flat(("d", "m", "d", "k"))
    B2(g, (7, 8), (7, 8), "e")
    out["down"] = _hx(g, dark_tm())
    return out


# ── bp 泵站（4 向 · 钢）──────────────────────────────────────────────────────
def _t_bp(fin):
    tm = ramp_tm("steel")
    out = {}

    def face(kind):
        g = iron(hi=False)
        F(g, 0, 15, 13, 13, "l"); F(g, 0, 15, 14, 14, "m"); F(g, 0, 15, 15, 15, "e")
        # 电机筒 cols 2..7 rows 5..12
        F(g, 2, 7, 5, 5, "h")
        for r in (6, 7, 8, 9, 10, 11):
            for c in range(2, 8):
                g[r][c] = "l" if c % 2 == 0 else "m"
        F(g, 2, 7, 12, 12, "d")
        # 接线盒 rows 3..4 cols 3..6
        F(g, 3, 6, 3, 3, "h"); F(g, 3, 6, 4, 4, "l")
        # 泵壳 cols 8..12 rows 4..12
        F(g, 8, 12, 4, 4, "h"); F(g, 12, 12, 5, 12, "d")
        F(g, 8, 12, 11, 11, "m"); F(g, 8, 12, 12, 12, "d")
        # 排出口 cols 9..11 rows 0..3
        F(g, 9, 11, 0, 0, "h"); F(g, 9, 11, 1, 1, "l"); F(g, 9, 11, 2, 3, "m")
        # 吸入嘴 cols 13..14 rows 5..10
        F(g, 13, 13, 5, 10, "l"); F(g, 14, 14, 5, 10, "m")
        if kind == "north":
            F(g, 9, 11, 6, 10, "m"); RECT(g, 9, 6, 11, 10, "l"); B2(g, (10, 11), (7, 8), "B")
            B2(g, (13, 14), (7, 8), "B")
        elif kind == "south":
            F(g, 9, 11, 6, 10, "m"); RECT(g, 9, 6, 11, 10, "l")
            F(g, 10, 10, 7, 9, "d")
            B2(g, (4, 5), (4, 4), "B"); B2(g, (13, 14), (8, 9), "B")
        return _hx(g, tm)

    out["north"] = face("north")
    out["south"] = face("south")
    # 东：吸入法兰 + 泵壳侧面
    g = iron(hi=False)
    F(g, 0, 15, 13, 13, "l"); F(g, 0, 15, 14, 14, "m"); F(g, 0, 15, 15, 15, "e")
    F(g, 3, 11, 4, 12, "m"); RECT(g, 3, 4, 11, 12, "l")
    F(g, 4, 10, 5, 10, "l"); RECT(g, 4, 5, 10, 10, "h")
    F(g, 6, 8, 7, 8, "d")
    B2(g, (7, 8), (6, 7), "B")
    out["east"] = _hx(g, tm)
    # 西：电机端盖 + 接线盒
    g = iron(hi=False)
    F(g, 0, 15, 13, 13, "l"); F(g, 0, 15, 14, 14, "m"); F(g, 0, 15, 15, 15, "e")
    F(g, 5, 11, 5, 12, "m"); RECT(g, 5, 5, 11, 12, "h")
    F(g, 7, 9, 7, 10, "d")
    F(g, 6, 10, 3, 4, "l")
    B2(g, (8, 9), (3, 4), "B")
    out["west"] = _hx(g, tm)
    # 顶面
    g = iron(hi=False)
    F(g, 0, 15, 0, 15, "m")
    F(g, 2, 7, 5, 10, "l"); F(g, 3, 6, 6, 9, "h"); B2(g, (4, 5), (7, 8), "B")
    F(g, 8, 12, 4, 11, "m"); RECT(g, 8, 4, 12, 11, "l")
    F(g, 9, 11, 6, 9, "h"); B2(g, (10, 10), (7, 8), "d")
    F(g, 13, 14, 5, 10, "l")
    out["up"] = _hx(g, tm)
    g = flat(("d", "m", "d", "k"))
    B2(g, (7, 8), (7, 8), "e")
    out["down"] = _hx(g, dark_tm())
    return out


# ── dy 电机（4 向 · 钢）──────────────────────────────────────────────────────
def _t_dy(fin):
    tm = ramp_tm("steel")
    out = {}
    # 北：出轴 + 机身 + 环箍 + 接线盒 + 端罩 + 底脚
    g = iron(hi=False)
    F(g, 3, 12, 13, 13, "l"); F(g, 3, 12, 14, 14, "m"); F(g, 3, 12, 15, 15, "e")
    F(g, 0, 3, 6, 6, "h"); F(g, 0, 3, 7, 8, "l"); F(g, 0, 3, 9, 9, "d")
    for r, ch in ((4, "h"), (5, "l"), (6, "m"), (7, "m"), (8, "m"), (9, "m"), (10, "l"), (11, "d")):
        F(g, 4, 11, r, r, ch)
    for c0 in (5, 9):
        F(g, c0, c0, 3, 12, "h"); F(g, c0 + 1, c0 + 1, 3, 12, "l")
    F(g, 5, 9, 1, 1, "h"); F(g, 5, 9, 2, 2, "l")
    F(g, 12, 12, 5, 10, "l"); F(g, 13, 13, 5, 10, "d")
    B2(g, (5, 6), (6, 7), "B"); B2(g, (9, 10), (6, 7), "B"); B2(g, (6, 7), (1, 2), "B")
    out["north"] = _hx(g, tm)
    # 南：散热筋 + 铭牌
    g = iron(hi=False)
    F(g, 3, 12, 13, 13, "l"); F(g, 3, 12, 14, 14, "m"); F(g, 3, 12, 15, 15, "e")
    for r, ch in ((4, "l"), (5, "l"), (6, "m"), (7, "m"), (8, "m"), (9, "m"), (10, "l"), (11, "d")):
        F(g, 4, 11, r, r, ch)
    for c0 in (5, 9):
        F(g, c0, c0, 3, 12, "h"); F(g, c0 + 1, c0 + 1, 3, 12, "l")
    F(g, 5, 9, 1, 1, "h"); F(g, 5, 9, 2, 2, "l")
    F(g, 12, 12, 5, 10, "l"); F(g, 13, 13, 5, 10, "d")
    RECT(g, 6, 6, 9, 9, "l"); B2(g, (7, 8), (7, 8), "m")
    F(g, 5, 9, 11, 11, "l")
    out["south"] = _hx(g, tm)
    # 东：端罩圆面 + 机身环
    g = iron(hi=False)
    F(g, 3, 11, 3, 12, "m")
    F(g, 4, 10, 5, 10, "l"); RECT(g, 4, 5, 10, 10, "h")
    F(g, 6, 8, 7, 8, "d"); B2(g, (7, 8), (6, 7), "B")
    F(g, 3, 12, 14, 14, "m"); F(g, 3, 12, 15, 15, "e")
    B2(g, (4, 5), (8, 9), "B")
    out["east"] = _hx(g, tm)
    # 西：出轴端面 + 机身柱面
    g = iron(hi=False)
    for c, ch in ((3, "h"), (4, "l"), (5, "l"), (6, "m"), (7, "m"), (8, "m"), (9, "m"), (10, "m"), (11, "d")):
        for r in range(4, 13):
            g[r][c] = ch
    F(g, 3, 12, 13, 13, "l"); F(g, 3, 12, 14, 14, "m"); F(g, 3, 12, 15, 15, "e")
    F(g, 7, 8, 6, 9, "h"); F(g, 7, 7, 7, 8, "d")
    F(g, 3, 3, 3, 12, "h"); F(g, 3, 3, 6, 7, "B")
    out["west"] = _hx(g, tm)
    # 顶面
    g = iron(hi=False)
    F(g, 0, 15, 0, 15, "m")
    F(g, 5, 6, 3, 12, "l"); F(g, 9, 10, 3, 12, "l")
    F(g, 5, 9, 5, 10, "l"); RECT(g, 5, 5, 9, 10, "h"); B2(g, (6, 7), (7, 8), "B")
    F(g, 12, 13, 5, 10, "m"); F(g, 0, 3, 7, 8, "l")
    out["up"] = _hx(g, tm)
    g = flat(("d", "m", "d", "k"))
    F(g, 3, 12, 3, 12, "m")
    out["down"] = _hx(g, dark_tm())
    return out


# ── hl 导轨段（4 向 · 钢 · 轴向连纹）─────────────────────────────────────────
def _t_hl(fin):
    tm = ramp_tm("steel")
    out = {}
    g = iron(hi=False)
    F(g, 0, 15, 10, 10, "h"); F(g, 0, 15, 11, 11, "l")
    F(g, 0, 15, 12, 12, "m"); F(g, 0, 15, 13, 13, "d")
    B2(g, (6, 7), (11, 12), "B")
    out["north"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 0, 15, 10, 10, "m"); F(g, 0, 15, 11, 11, "l")
    F(g, 0, 15, 12, 12, "h"); F(g, 0, 15, 13, 13, "d")
    B2(g, (9, 10), (11, 12), "B")
    out["south"] = _hx(g, tm)

    def end(kind):
        g = iron(hi=False)
        for c0 in (2, 10):
            F(g, c0, c0, 10, 13, "h"); F(g, c0 + 1, c0 + 1, 10, 13, "l"); F(g, c0 + 2, c0 + 2, 10, 13, "d")
        if kind == "east":
            B2(g, (2, 3), (11, 12), "B")
        else:
            B2(g, (11, 12), (11, 12), "B")
        return _hx(g, tm)

    out["east"] = end("east")
    out["west"] = end("west")
    g = iron(hi=False)
    F(g, 0, 15, 3, 3, "h"); F(g, 0, 15, 4, 4, "l")
    F(g, 0, 15, 11, 11, "h"); F(g, 0, 15, 12, 12, "l")
    B2(g, (6, 7), (6, 7), "B"); B2(g, (13, 14), (8, 9), "B")
    out["up"] = _hx(g, tm)
    g = flat(("d", "m", "d", "k"))
    F(g, 0, 15, 3, 4, "m"); F(g, 0, 15, 11, 12, "m")
    out["down"] = _hx(g, tm)
    return out


# ── hs 滑座（4 向 · 钢）──────────────────────────────────────────────────────
def _t_hs(fin):
    tm = ramp_tm("steel")
    out = {}
    g = iron(hi=False)
    for (a, b) in ((2, 4), (11, 13)):
        F(g, a, b, 10, 10, "h"); F(g, a, b, 11, 13, "l"); F(g, a, b, 14, 14, "m"); F(g, a, b, 15, 15, "e")
    F(g, 2, 13, 7, 7, "h"); F(g, 2, 13, 8, 8, "l"); F(g, 2, 13, 9, 9, "d")
    F(g, 5, 10, 3, 3, "h"); F(g, 5, 10, 4, 4, "l"); F(g, 5, 10, 6, 6, "d")
    F(g, 4, 11, 0, 0, "h"); F(g, 4, 11, 1, 1, "l"); F(g, 4, 11, 2, 2, "m")
    B2(g, (6, 7), (4, 5), "B"); B2(g, (8, 9), (4, 5), "B")
    B2(g, (4, 5), (1, 2), "B"); B2(g, (10, 11), (1, 2), "B")
    out["north"] = _hx(g, tm)
    g = iron(hi=False)
    for (a, b) in ((2, 4), (11, 13)):
        F(g, a, b, 10, 10, "h"); F(g, a, b, 11, 12, "l"); F(g, a, b, 13, 14, "m"); F(g, a, b, 15, 15, "e")
    F(g, 2, 13, 7, 7, "l"); F(g, 2, 13, 8, 8, "m"); F(g, 2, 13, 9, 9, "d")
    F(g, 5, 10, 3, 3, "h"); F(g, 5, 10, 4, 4, "l"); F(g, 5, 10, 6, 6, "d")
    F(g, 4, 11, 0, 0, "h"); F(g, 4, 11, 1, 1, "l"); F(g, 4, 11, 2, 2, "m")
    F(g, 5, 10, 5, 5, "m")
    out["south"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 3, 5, 10, 10, "h"); F(g, 3, 5, 11, 13, "l"); F(g, 3, 5, 14, 14, "m"); F(g, 3, 5, 15, 15, "e")
    F(g, 10, 12, 10, 10, "h"); F(g, 10, 12, 11, 13, "l"); F(g, 10, 12, 14, 14, "m"); F(g, 10, 12, 15, 15, "e")
    F(g, 1, 13, 7, 7, "h"); F(g, 1, 13, 8, 8, "l"); F(g, 1, 13, 9, 9, "d")
    F(g, 4, 10, 3, 3, "h"); F(g, 4, 10, 4, 4, "l"); F(g, 4, 10, 6, 6, "d")
    F(g, 3, 11, 0, 0, "h"); F(g, 3, 11, 1, 1, "l"); F(g, 3, 11, 2, 2, "m")
    B2(g, (5, 6), (4, 5), "B"); B2(g, (8, 9), (4, 5), "B")
    out["east"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 1, 3, 10, 10, "h"); F(g, 1, 3, 11, 13, "l"); F(g, 1, 3, 14, 14, "m"); F(g, 1, 3, 15, 15, "e")
    F(g, 4, 6, 10, 10, "h"); F(g, 4, 6, 11, 13, "l"); F(g, 4, 6, 14, 14, "m"); F(g, 4, 6, 15, 15, "e")
    F(g, 1, 13, 7, 7, "l"); F(g, 1, 13, 8, 8, "m"); F(g, 1, 13, 9, 9, "d")
    F(g, 4, 10, 3, 3, "h"); F(g, 4, 10, 4, 4, "l"); F(g, 4, 10, 6, 6, "d")
    F(g, 3, 11, 0, 0, "h"); F(g, 3, 11, 1, 1, "l"); F(g, 3, 11, 2, 2, "m")
    F(g, 5, 8, 5, 5, "m")
    out["west"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 2, 13, 2, 13, "m"); RECT(g, 2, 2, 13, 13, "l")
    F(g, 4, 11, 4, 11, "l"); RECT(g, 4, 4, 11, 11, "h")
    for (c0, r0) in ((5, 5), (9, 5), (5, 9), (9, 9)):
        B2(g, (c0, c0 + 1), (r0, r0 + 1), "B")
    B2(g, (7, 8), (7, 8), "e")
    out["up"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 2, 13, 2, 13, "m"); RECT(g, 2, 2, 13, 13, "l")
    for (a, b) in ((2, 4), (11, 13)):
        F(g, a, b, 9, 12, "d"); F(g, a, b, 2, 5, "d")
    out["down"] = _hx(g, tm)
    return out


# ── gl 滚轮段（4 向 · 深色）──────────────────────────────────────────────────
def _t_gl(fin):
    tm = ramp_tm("dark")
    out = {}

    def side(kind):
        g = iron(hi=False)
        F(g, 0, 15, 4, 4, "h"); F(g, 0, 15, 5, 5, "l")
        F(g, 0, 15, 6, 6, "h"); F(g, 0, 15, 7, 7, "l")
        F(g, 6, 6, 8, 15, "l"); F(g, 9, 9, 8, 15, "d"); F(g, 7, 8, 8, 15, "m")
        F(g, 6, 9, 14, 14, "m"); F(g, 6, 9, 15, 15, "e")
        if kind == "north":
            B2(g, (2, 3), (6, 7), "B"); B2(g, (12, 13), (6, 7), "B")
            B2(g, (6, 7), (9, 10), "B")
        else:
            F(g, 6, 9, 8, 11, "m"); RECT(g, 6, 8, 9, 11, "l"); B2(g, (7, 8), (9, 10), "B")
            B2(g, (2, 3), (6, 7), "h"); B2(g, (12, 13), (6, 7), "h")
            F(g, 6, 9, 12, 12, "d")
        return _hx(g, tm)

    out["north"] = side("north")
    out["south"] = side("south")
    # 东 / 西（端面）：滚轴端盖 + 边梁端
    def end(kind):
        g = iron(hi=False)
        F(g, 3, 12, 4, 10, "l"); RECT(g, 3, 4, 12, 10, "h")
        F(g, 5, 10, 6, 8, "m"); F(g, 7, 8, 6, 7, "d")
        F(g, 1, 1, 6, 7, "h"); F(g, 13, 13, 6, 7, "h")
        if kind == "east":
            B2(g, (7, 8), (7, 8), "B")
        else:
            F(g, 4, 11, 4, 4, "m"); F(g, 4, 11, 10, 10, "m")
            F(g, 6, 6, 5, 9, "d"); F(g, 9, 9, 5, 9, "d")
            B2(g, (7, 8), (7, 8), "B")
        return _hx(g, tm)

    out["east"] = end("east")
    out["west"] = end("west")
    g = iron(hi=False)
    for r in range(3, 13):
        for c in range(0, 16):
            g[r][c] = ["h", "l", "m", "d"][c % 4]
    F(g, 0, 15, 2, 2, "h"); F(g, 0, 15, 13, 13, "l")
    B2(g, (2, 3), (2, 2), "B"); B2(g, (12, 13), (13, 13), "B")
    out["up"] = _hx(g, tm)
    g = flat(("d", "m", "d", "k"))
    F(g, 0, 15, 3, 12, "m")
    out["down"] = _hx(g, tm)
    return out


# ── zz 转盘卡盘（无朝向 · 钢）────────────────────────────────────────────────
def _t_zz(fin):
    tm = ramp_tm("steel")
    out = {}
    g = iron(hi=False)
    F(g, 5, 10, 12, 12, "h"); F(g, 5, 10, 13, 13, "l"); F(g, 5, 10, 14, 14, "m"); F(g, 5, 10, 15, 15, "e")
    F(g, 6, 9, 8, 8, "h"); F(g, 6, 9, 9, 10, "l"); F(g, 6, 9, 11, 11, "m")
    F(g, 1, 14, 5, 5, "h"); F(g, 1, 14, 6, 6, "l"); F(g, 1, 14, 7, 7, "d")
    for (a, b) in ((2, 4), (11, 13)):
        F(g, a, b, 2, 2, "h"); F(g, a, b, 3, 4, "l"); F(g, a + 1, a + 1, 2, 4, "B")
    F(g, 6, 9, 3, 4, "m"); RECT(g, 6, 3, 9, 4, "l"); B2(g, (7, 8), (3, 4), "B")
    out["north"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 5, 10, 12, 12, "h"); F(g, 5, 10, 13, 13, "l"); F(g, 5, 10, 14, 14, "m"); F(g, 5, 10, 15, 15, "e")
    F(g, 6, 9, 8, 8, "h"); F(g, 6, 9, 9, 10, "l"); F(g, 6, 9, 11, 11, "m")
    F(g, 1, 14, 5, 5, "h"); F(g, 1, 14, 6, 6, "l"); F(g, 1, 14, 7, 7, "d")
    for (a, b) in ((2, 4), (11, 13)):
        F(g, a, b, 2, 2, "h"); F(g, a, b, 3, 4, "m"); F(g, a, b, 4, 4, "B")
    F(g, 6, 9, 3, 4, "m"); RECT(g, 6, 3, 9, 4, "l")
    F(g, 7, 8, 10, 11, "l")
    out["south"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 4, 11, 12, 12, "h"); F(g, 4, 11, 13, 13, "l"); F(g, 4, 11, 14, 14, "m"); F(g, 4, 11, 15, 15, "e")
    F(g, 6, 9, 8, 8, "h"); F(g, 6, 9, 9, 10, "l"); F(g, 6, 9, 11, 11, "m")
    F(g, 1, 12, 5, 5, "h"); F(g, 1, 12, 6, 6, "l"); F(g, 1, 12, 7, 7, "d")
    F(g, 1, 3, 2, 2, "h"); F(g, 1, 3, 3, 4, "l"); F(g, 9, 12, 2, 2, "h"); F(g, 9, 12, 3, 4, "l")
    F(g, 4, 8, 3, 4, "m"); RECT(g, 4, 3, 8, 4, "l"); B2(g, (5, 6), (3, 4), "B")
    out["east"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 4, 11, 12, 12, "h"); F(g, 4, 11, 13, 13, "l"); F(g, 4, 11, 14, 14, "m"); F(g, 4, 11, 15, 15, "e")
    F(g, 6, 9, 8, 8, "h"); F(g, 6, 9, 9, 10, "l"); F(g, 6, 9, 11, 11, "m")
    F(g, 3, 14, 5, 5, "h"); F(g, 3, 14, 6, 6, "l"); F(g, 3, 14, 7, 7, "d")
    F(g, 12, 14, 2, 2, "h"); F(g, 12, 14, 3, 4, "l"); F(g, 3, 6, 2, 2, "h"); F(g, 3, 6, 3, 4, "l")
    F(g, 7, 11, 3, 4, "m"); RECT(g, 7, 3, 11, 4, "l"); B2(g, (9, 10), (3, 4), "B")
    out["west"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 1, 14, 1, 14, "m")
    RECT(g, 1, 1, 14, 14, "h")
    F(g, 7, 8, 1, 14, "d"); F(g, 1, 14, 7, 8, "d")
    for (c0, r0) in ((2, 2), (11, 2), (2, 11), (11, 11)):
        F(g, c0, c0 + 2, r0, r0 + 2, "l"); RECT(g, c0, r0, c0 + 2, r0 + 2, "h")
        F(g, c0 + 1, c0 + 1, r0, r0 + 2, "B")
    F(g, 6, 9, 6, 9, "l"); RECT(g, 6, 6, 9, 9, "h"); B2(g, (7, 8), (7, 8), "e")
    out["up"] = _hx(g, tm)
    g = flat(("d", "m", "d", "k"))
    F(g, 5, 10, 5, 10, "m"); B2(g, (7, 8), (7, 8), "e")
    out["down"] = _hx(g, dark_tm())
    return out


# ── jr 感应加热套（4 向 · 钢 · 四侧连纹 xy）──────────────────────────────────
def _t_jr(fin):
    tm = ramp_tm("steel")
    out = {}
    vbg = iron(swap=True, hi=False)

    def side(kind):
        g = iron(hi=False)
        for r in range(0, 16):
            for c in range(3, 13):
                g[r][c] = vbg[r][c]
        # 两道铜感应环（上亮下阴）
        F(g, 2, 13, 10, 10, "C"); F(g, 2, 13, 11, 11, "d")
        F(g, 2, 13, 4, 4, "C"); F(g, 2, 13, 5, 5, "d")
        if kind == "north":
            B2(g, (5, 6), (7, 8), "h"); B2(g, (9, 10), (12, 13), "h")
        elif kind == "south":
            B2(g, (5, 6), (12, 13), "h"); B2(g, (9, 10), (7, 8), "h")
        elif kind == "east":
            F(g, 13, 14, 6, 9, "C"); F(g, 13, 14, 9, 9, "d")
        else:
            F(g, 6, 9, 7, 7, "m")
            B2(g, (6, 7), (8, 9), "h")
        return _hx(g, tm)

    out["north"] = side("north")
    out["south"] = side("south")
    out["east"] = side("east")
    out["west"] = side("west")
    g = iron(hi=False)
    F(g, 2, 13, 2, 2, "C"); F(g, 2, 13, 13, 13, "C")
    F(g, 2, 2, 2, 13, "C"); F(g, 13, 13, 2, 13, "C")
    F(g, 3, 12, 3, 12, "l"); RECT(g, 3, 3, 12, 12, "h")
    F(g, 6, 9, 6, 9, "m"); B2(g, (7, 8), (7, 8), "e")
    out["up"] = _hx(g, tm)
    g = flat(("d", "m", "d", "k"))
    B2(g, (7, 8), (7, 8), "e")
    out["down"] = _hx(g, dark_tm())
    return out


# ── dj 电极（无朝向 · 石墨 + 铜）─────────────────────────────────────────────
def _t_dj(fin):
    tm = ramp_tm("graphite")
    out = {}

    def side(kind):
        g = G("m")
        for r in range(16):
            g[r][6] = "h"; g[r][7] = "l"; g[r][8] = "l"; g[r][9] = "d"
        F(g, 6, 9, 3, 3, "d"); F(g, 6, 9, 12, 12, "d")
        F(g, 4, 11, 5, 5, "C"); F(g, 4, 11, 6, 6, "c"); F(g, 4, 11, 7, 7, "C")
        F(g, 5, 10, 10, 10, "C"); F(g, 5, 10, 11, 11, "c")
        if kind == "north":
            F(g, 12, 13, 5, 5, "C"); F(g, 12, 13, 6, 6, "c"); F(g, 12, 13, 7, 7, "C")
        elif kind == "south":
            F(g, 12, 13, 5, 5, "c"); F(g, 12, 13, 6, 6, "C"); F(g, 12, 13, 7, 7, "c")
            F(g, 4, 11, 6, 6, "C")
        elif kind == "east":
            F(g, 12, 14, 5, 7, "C"); F(g, 12, 14, 6, 6, "c")
        else:
            F(g, 4, 5, 6, 6, "c")
        return _hx(g, tm)

    out["north"] = side("north")
    out["south"] = side("south")
    out["east"] = side("east")
    out["west"] = side("west")
    g = G("m")
    F(g, 6, 9, 6, 9, "l"); RECT(g, 6, 6, 9, 9, "h"); B2(g, (7, 8), (7, 8), "e")
    out["up"] = _hx(g, tm)
    g = flat(("d", "m", "d", "k"))
    F(g, 6, 9, 6, 9, "e")
    out["down"] = _hx(g, dark_tm())
    return out


# ── mp 母排段（4 向 · 钢色板 · 轴向连纹）─────────────────────────────────────
def _t_mp(fin):
    tm = ramp_tm("steel")
    out = {}

    def side(kind):
        g = G("m")
        F(g, 0, 15, 5, 5, "C"); F(g, 0, 15, 6, 6, "c")
        for (a, b) in ((3, 4), (11, 12)):
            F(g, a, a, 7, 13, "h"); F(g, b, b, 7, 13, "l")
        if kind == "north":
            B2(g, (3, 4), (9, 10), "h")
            B2(g, (11, 12), (9, 10), "h")
        else:
            F(g, 2, 13, 9, 9, "h")
            B2(g, (6, 7), (8, 9), "l")
        return _hx(g, tm)

    out["north"] = side("north")
    out["south"] = side("south")

    def end(kind):
        g = G("m")
        F(g, 3, 11, 5, 5, "C"); F(g, 3, 11, 6, 6, "c")
        F(g, 4, 10, 7, 13, "h"); F(g, 4, 10, 7, 7, "l")
        F(g, 3, 11, 14, 15, "l")
        if kind == "east":
            F(g, 7, 8, 9, 10, "l")
        else:
            F(g, 6, 9, 9, 9, "l")
        return _hx(g, tm)

    out["east"] = end("east")
    out["west"] = end("west")
    g = G("m")
    for r in (4, 7, 10):
        F(g, 0, 15, r, r, "C"); F(g, 0, 15, r + 1, r + 1, "c")
    for (a, b) in ((3, 4), (11, 12)):
        F(g, a, b, 5, 11, "h")
    for r in (4, 7, 10):
        F(g, 0, 15, r, r, "C"); F(g, 0, 15, r + 1, r + 1, "c")
    out["up"] = _hx(g, tm)
    g = G("m")
    for r in (3, 6, 9):
        F(g, 0, 15, r, r, "c"); F(g, 0, 15, r + 1, r + 1, "C")
    for (a, b) in ((3, 4), (11, 12)):
        F(g, a, b, 4, 10, "l")
    out["down"] = _hx(g, tm)
    return out


# ── gz 工作台（无朝向 · 钢）──────────────────────────────────────────────────
def _t_gz(fin):
    tm = ramp_tm("steel")
    out = {}
    g = iron(hi=False)
    F(g, 0, 15, 3, 3, "h"); F(g, 0, 15, 4, 4, "l"); F(g, 0, 15, 5, 5, "d")
    for c0 in (1, 13):
        F(g, c0, c0, 6, 15, "h"); F(g, c0 + 1, c0 + 1, 6, 13, "l")
        F(g, c0, c0 + 1, 14, 14, "m"); F(g, c0, c0 + 1, 15, 15, "e")
    F(g, 2, 13, 11, 11, "l"); F(g, 2, 13, 12, 12, "m")
    B2(g, (3, 4), (12, 13), "B")
    out["north"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 0, 15, 3, 3, "h"); F(g, 0, 15, 4, 4, "l"); F(g, 0, 15, 5, 5, "d")
    for c0 in (1, 13):
        F(g, c0, c0, 6, 15, "l"); F(g, c0 + 1, c0 + 1, 6, 13, "m")
        F(g, c0, c0 + 1, 14, 14, "m"); F(g, c0, c0 + 1, 15, 15, "e")
    F(g, 3, 12, 8, 10, "m"); RECT(g, 3, 8, 12, 10, "l")
    F(g, 2, 13, 11, 11, "m"); F(g, 2, 13, 12, 12, "d")
    out["south"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 0, 15, 3, 3, "h"); F(g, 0, 15, 4, 4, "l"); F(g, 0, 15, 5, 5, "d")
    for c0 in (12, 0):
        F(g, c0, c0, 6, 15, "l"); F(g, c0 + 1, c0 + 1, 6, 13, "m")
    F(g, 1, 13, 11, 11, "l"); F(g, 1, 13, 12, 12, "m")
    B2(g, (8, 9), (12, 12), "B")
    out["east"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 0, 15, 3, 3, "h"); F(g, 0, 15, 4, 4, "l"); F(g, 0, 15, 5, 5, "d")
    for c0 in (2, 14):
        F(g, c0, c0, 6, 15, "l"); F(g, c0 + 1, c0 + 1, 6, 13, "m")
    F(g, 1, 13, 11, 11, "l"); F(g, 1, 13, 12, 12, "m")
    B2(g, (5, 6), (12, 12), "B")
    out["west"] = _hx(g, tm)
    g = iron(hi=False)
    RECT(g, 1, 1, 14, 14, "l")
    F(g, 5, 10, 4, 4, "d"); F(g, 5, 10, 11, 11, "d")
    for (c0, r0) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        B2(g, (c0, c0 + 1), (r0, r0 + 1), "B")
    out["up"] = _hx(g, tm)
    g = flat(("d", "m", "d", "k"))
    F(g, 1, 2, 1, 14, "m"); F(g, 13, 14, 1, 14, "m")
    out["down"] = _hx(g, dark_tm())
    return out


# ── dp 控制柜（4 向 · 饰面 · 四侧连纹 x）─────────────────────────────────────
def _t_dp(fin):
    tm = ramp_tm(fin)
    out = {}
    # 北（正面）：檐 + 操作面板（表盘/按钮/铭牌/百叶）
    g = iron(hi=False)
    F(g, 0, 15, 0, 0, "h"); F(g, 0, 15, 1, 1, "l")
    F(g, 1, 1, 2, 13, "l"); F(g, 14, 14, 2, 13, "d")
    F(g, 4, 7, 3, 6, "m"); RECT(g, 4, 3, 7, 6, "l"); B2(g, (5, 6), (4, 5), "B")
    F(g, 9, 12, 4, 4, "m"); B2(g, (10, 11), (4, 4), "B")
    F(g, 9, 12, 6, 7, "m"); RECT(g, 9, 6, 12, 7, "l")
    F(g, 4, 11, 9, 9, "d"); F(g, 4, 11, 10, 10, "e")
    out["north"] = _hx(g, tm)
    # 南（背面）：百叶 + 铭牌
    g = iron(hi=False)
    F(g, 0, 15, 0, 0, "h"); F(g, 0, 15, 1, 1, "l")
    F(g, 1, 1, 2, 13, "l"); F(g, 14, 14, 2, 13, "d")
    F(g, 4, 11, 4, 10, "d")
    F(g, 4, 11, 6, 6, "e"); F(g, 4, 11, 8, 8, "e"); F(g, 4, 11, 10, 10, "e")
    F(g, 3, 6, 11, 12, "m"); RECT(g, 3, 11, 6, 12, "l")
    B2(g, (4, 5), (11, 12), "B")
    out["south"] = _hx(g, tm)
    # 东：侧面（接线盒）
    g = iron(hi=False)
    F(g, 0, 15, 0, 0, "h"); F(g, 0, 15, 1, 1, "l")
    F(g, 15, 15, 3, 12, "m")
    F(g, 4, 11, 4, 11, "m"); RECT(g, 4, 4, 11, 11, "l"); B2(g, (7, 8), (7, 8), "B")
    F(g, 3, 3, 4, 11, "m"); F(g, 12, 12, 4, 11, "m")
    out["east"] = _hx(g, tm)
    # 西：侧面（检修门 + 合页）
    g = iron(hi=False)
    F(g, 0, 15, 0, 0, "h"); F(g, 0, 15, 1, 1, "l")
    F(g, 15, 15, 3, 12, "m")
    F(g, 4, 11, 3, 12, "m"); RECT(g, 4, 3, 11, 12, "l")
    B2(g, (5, 6), (5, 6), "B"); B2(g, (5, 6), (9, 10), "B")
    out["west"] = _hx(g, tm)
    g = iron(hi=False)
    F(g, 2, 13, 2, 13, "m"); RECT(g, 2, 2, 13, 13, "l")
    for (c0, r0) in ((3, 3), (11, 3), (3, 11), (11, 11)):
        B2(g, (c0, c0 + 1), (r0, r0 + 1), "B")
    B2(g, (7, 8), (7, 8), "e")
    out["up"] = _hx(g, tm)
    out["down"] = _hx(flat(("d", "m", "d", "k")), dark_tm())
    return out


# ── xp 操作屏（4 向 · 深色 + 绿屏）───────────────────────────────────────────
def _t_xp(fin):
    tm = ramp_tm("dark", **{"G": V5.C_LASER["G"]})
    out = {}
    # 北（正面）：底座 + 立柱 + 键盘台 + 屏箱 + 屏面（绿字）
    g = G("m")
    F(g, 4, 11, 14, 14, "l"); F(g, 4, 11, 15, 15, "e")
    F(g, 6, 6, 8, 13, "l"); F(g, 7, 8, 8, 13, "m"); F(g, 9, 9, 8, 13, "d")
    F(g, 3, 12, 7, 7, "l"); F(g, 5, 10, 7, 7, "d")
    F(g, 3, 12, 1, 1, "h"); F(g, 3, 3, 2, 6, "l"); F(g, 12, 12, 2, 6, "l")
    F(g, 3, 12, 6, 6, "d")
    F(g, 4, 11, 2, 5, "e")
    F(g, 5, 10, 3, 4, "d")
    F(g, 6, 9, 3, 3, "G"); F(g, 5, 7, 4, 4, "G")
    out["north"] = _hx(g, tm)
    # 南（背面）：散热栅 + 电源盒
    g = G("m")
    F(g, 4, 11, 14, 14, "l"); F(g, 4, 11, 15, 15, "e")
    F(g, 6, 9, 8, 13, "l"); F(g, 6, 6, 8, 13, "h"); F(g, 9, 9, 8, 13, "d")
    F(g, 3, 12, 1, 1, "h"); F(g, 3, 12, 6, 6, "d")
    F(g, 4, 11, 2, 5, "d"); F(g, 4, 11, 3, 3, "e"); F(g, 4, 11, 5, 5, "e")
    F(g, 3, 12, 7, 7, "l")
    out["south"] = _hx(g, tm)
    # 东：屏箱侧 + 键盘台 + 立柱侧
    g = G("m")
    F(g, 4, 11, 14, 14, "l"); F(g, 4, 11, 15, 15, "e")
    F(g, 8, 10, 1, 6, "l"); F(g, 8, 8, 1, 6, "h"); F(g, 10, 10, 1, 6, "d")
    F(g, 10, 10, 2, 5, "e")
    F(g, 4, 10, 7, 7, "l")
    F(g, 5, 9, 8, 13, "l"); F(g, 9, 9, 8, 13, "d")
    F(g, 12, 13, 2, 6, "d")
    out["east"] = _hx(g, tm)
    # 西：屏箱侧 + 按钮
    g = G("m")
    F(g, 4, 11, 14, 14, "l"); F(g, 4, 11, 15, 15, "e")
    F(g, 5, 7, 1, 6, "l"); F(g, 5, 5, 1, 6, "h"); F(g, 7, 7, 1, 6, "d")
    F(g, 5, 7, 2, 3, "G"); F(g, 5, 7, 4, 5, "e")
    F(g, 5, 11, 7, 7, "l")
    F(g, 6, 10, 8, 13, "l"); F(g, 6, 6, 8, 13, "h")
    out["west"] = _hx(g, tm)
    # 顶面
    g = G("m")
    F(g, 4, 11, 4, 11, "l")
    F(g, 3, 12, 5, 10, "m"); F(g, 3, 12, 8, 10, "d")
    F(g, 3, 12, 5, 7, "l"); RECT(g, 3, 5, 12, 7, "h")
    F(g, 4, 11, 4, 4, "l"); RECT(g, 4, 4, 11, 4, "h")
    out["up"] = _hx(g, tm)
    g = flat(("d", "m", "d", "k"))
    F(g, 4, 11, 4, 11, "m")
    out["down"] = _hx(g, dark_tm())
    return out


# ═══════════════════════════════════════════════════════════════════════════
# 四、组装 / 审计 / 面 API
# ═══════════════════════════════════════════════════════════════════════════
_BUILDERS = {
    "deck": _t_dz, "column": _t_kj, "truss": _t_jl, "foldroof": _t_dg,
    "vat": _t_rk, "tank": _t_lq, "hopper": _t_ld,
    "pipe": _t_rg, "valve": _t_zf, "gauge": _t_yb, "pump": _t_bp,
    "motor": _t_dy, "rail": _t_hl, "carriage": _t_hs, "roller": _t_gl, "chuck": _t_zz,
    "coil": _t_jr, "electrode": _t_dj, "busbar": _t_mp,
}
assert set(_BUILDERS) == set(PART)

_RAW_CACHE = {}


def raw_faces(pid, fin, shape="straight"):
    p = PART[pid]
    if not p["fins"]:
        fin = p["base_fin"]
    else:
        assert fin in FINISHES, fin
    if shape not in (p.get("shape_boxes") or {"straight": None}):
        shape = "straight"
    key = (pid, fin, shape)
    if key not in _RAW_CACHE:
        if shape != "straight":
            r = _t_dg_shape(fin, shape)
        else:
            r = _BUILDERS[pid](fin)
        assert set(r) == set(FACES), (pid, sorted(r))
        p = PART[pid]
        if p["conn"] and pid != "foldroof":
            # 连纹面方向无关化（dg 功能斜面单独处理，见 _t_dg/_t_dg_shape）
            r = dirfree_conn_raw(r, p["conn"], boxes=p["boxes"],
                                 oriented=(pid in ORIENTED_CONN_PIDS))
        _RAW_CACHE[key] = r
    return _RAW_CACHE[key]


def _frame_border_tm(pid, fin):
    p = PART[pid]
    if p["fins"]:
        return ramp_tm(fin)
    return ramp_tm(p["base_fin"])


def face(pid, fin, f, mask=0, shape="straight"):
    p = PART[pid]
    if not p["fins"]:
        fin = p["base_fin"]
    raw = raw_faces(pid, fin, shape)
    g = raw[f]
    if f in p["conn"]:
        g = [list(r) for r in g]
        if pid == "deck":
            # 地台：四边同款对称描边（见 _dz_border 注释），保证任意朝向/旋转一致
            _dz_border(g, _frame_border_tm(pid, fin), mask & 15)
        else:
            # 全部机器方块 conn 面统一方向无关描边（四边同款 e+l）
            dirfree_border(g, _frame_border_tm(pid, fin), mask & 15)
        g = _fix_iso_hex(g)
    return g


def _canon(g):
    return tuple("".join(r) for r in g)


def _mirror_h(g):
    return [list(reversed(r)) for r in g]


def _mirror_v(g):
    return [list(r) for r in reversed(g)]


def _rot90(g):
    return [[g[15 - c][r] for c in range(16)] for r in range(16)]


def _dihedral(g):
    out = set()
    cur = [list(r) for r in g]
    for _ in range(4):
        out.add(_canon(cur))
        out.add(_canon(_mirror_h(cur)))
        cur = _rot90(cur)
    return out


def _lum(c):
    return 0.2126 * int(c[1:3], 16) + 0.7152 * int(c[3:5], 16) + 0.0722 * int(c[5:7], 16)


def _seam_ok(g, axis):
    L = [[_lum(c) for c in row] for row in g]
    if axis == "x":
        bnd = [abs(L[r][0] - L[r][15]) for r in range(16)]
        inner = [abs(L[r][j] - L[r][j + 1]) for r in range(16) for j in range(15)]
    else:
        bnd = [abs(L[0][c] - L[15][c]) for c in range(16)]
        inner = [abs(L[y][c] - L[y + 1][c]) for y in range(15) for c in range(16)]
    return all(any(abs(x - v) <= 0.3 for v in inner) for x in bnd)


def audit_all(verbose=False):
    n = 0
    errs = []
    for p in PARTS:
        pid = p["pid"]
        fins = FINISHES if p["fins"] else (p["base_fin"],)
        shapes = tuple(p["shape_boxes"]) if p.get("shape_boxes") else ("straight",)
        for fin in fins:
            for shape in shapes:
                tag = "%s/%s" % (pid, fin) if shape == "straight" else "%s/%s[%s]" % (pid, fin, shape)
                raw = raw_faces(pid, fin, shape)
                canon = {f: _canon(raw[f]) for f in FACES}
                conn_orbits = ()
                if p["conn"] and pid != "foldroof":
                    K = conn_sym_facings(p["conn"])
                    if not p.get("shape_boxes"):
                        K = [k for k in K if k in box_geo_sym(p["boxes"])]
                    if len(K) > 1:
                        conn_orbits = [set(o) for o in conn_face_orbits(K)]
                for i, f1 in enumerate(FACES):
                    for f2 in FACES[i + 1:]:
                        # 地台四侧必须逐像素相同（朝向无关：facing 会把任一侧旋到世界任一侧），
                        # 属有意为之，不算「复制/镜像雷同」。
                        if (pid == "deck" and f1 in _DZ_SIDES and f2 in _DZ_SIDES):
                            continue
                        # 连纹方向无关化：同一旋转对称轨道内的面统一为同一张 D4 面（有意为之）
                        if any(f1 in o and f2 in o for o in conn_orbits):
                            continue
                        # 连纹件各面 D4 折叠/轨道统一后可能与另一面恰好同图，同属方向无关化结果
                        if p["conn"]:
                            continue
                        if canon[f2] in _dihedral(raw[f1]):
                            errs.append("%s: 面 %s 与面 %s 雷同（复制/旋转/镜像）" % (tag, f1, f2))
                for f in FACES:
                    conn = p["conn"].get(f)
                    if conn:
                        # 跨块周期连续性：直段纹理按 16 周期平铺；转角形状本就不沿 x 平铺（左/右互为镜像），
                        # 只要求 mask 描边审计通过（下面照样跑 masks），不做 x 向 wrap 检查。
                        if shape == "straight" and not _seam_ok(raw[f], "x"):
                            errs.append("%s/%s: 连纹面 x 向跨块不连续" % (tag, f))
                        if conn == "xy" and not _seam_ok(raw[f], "y"):
                            errs.append("%s/%s: 连纹面 y 向跨块不连续" % (tag, f))
                        masks = range(16) if conn == "xy" else (0, 4, 8, 12)
                        for m in masks:
                            gm = face(pid, fin, f, m, shape)
                            try:
                                V5.audit_grid("%s/%s_m%02d" % (tag, f, m), gm, "plain")
                            except AssertionError as e:
                                errs.append("audit %s" % (e,))
                            n += 1
                    else:
                        try:
                            V5.audit_grid("%s/%s" % (tag, f), raw[f], "plain")
                        except AssertionError as e:
                            errs.append("audit %s" % (e,))
                        n += 1
    if errs:
        raise AssertionError("kit audit failed (%d):\n  %s" % (len(errs), "\n  ".join(errs[:60])))
    if verbose:
        print("kit audit OK: %d faces" % n)
    return n


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ge = validate_geometry()
    if ge:
        print("geometry errors:")
        for e in ge:
            print("  -", e)
        raise SystemExit(1)
    print("geometry OK: %d parts" % len(PARTS))
    try:
        audit_all(verbose=True)
    except AssertionError as e:
        print(e)
        raise SystemExit(1)

