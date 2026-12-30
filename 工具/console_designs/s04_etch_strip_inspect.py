# -*- coding: utf-8 -*-
"""s04：刻蚀站 / 去胶站 / 检测站 三台中控台 16×16 五面贴图（减法重绘）。

只使用简化元件：flat(border=True, bevel=False) / simple_win / simple_bar /
simple_vent / simple_stripes / 以及底层 rect/frame/px。
每面 token 只用 body / edge / brass / dark + 至多 2 个字面色。
"""
import math

from console_term_lib import *


def _disc(c, cx, cy, r, col):
    """实心圆盘（px 底层）：d <= r 的像素涂 col。"""
    for y in range(16):
        for x in range(16):
            if math.hypot(x - cx, y - cy) <= r:
                c.px(x, y, col)


# ══════════════════════════════════════════════════════════════════════════════
# 1) 刻蚀站 etch_station —— 氯气等离子刻蚀
# ══════════════════════════════════════════════════════════════════════════════
def _etch_front(c):
    """左：紫色等离子腔窗（body 粗电极 + PLASMA 辉光 + brass 晶圆）；
    右下：等离子进度条；右：氯气流量计（3px 竖管 + CHLORINE 液柱）。"""
    c.flat(border=True)
    # 等离子腔窗
    c.simple_win(1, 1, 9, 9, rim="brass", cavity="dark")
    c.rect(2, 2, 8, 3, "body")          # 上电极粗块
    c.rect(2, 7, 8, 8, "body")          # 下电极粗块
    c.rect(2, 4, 8, 6, PLASMA)          # 紫色辉光大块
    c.rect(4, 5, 6, 6, "brass")         # 晶圆块
    # 腔体功率条
    c.simple_bar(2, 10, 8, 13, 0.8, PLASMA, back_c="dark", border_c="brass")
    # 氯气流量计
    c.rect(10, 1, 14, 14, "dark")
    c.rect(11, 1, 13, 2, "brass")
    c.rect(11, 13, 13, 14, "brass")
    c.rect(11, 5, 13, 12, CHLORINE)     # 黄绿液柱大块（3px 宽）


def _etch_side(c):
    """2 只大氯气瓶：暗色轮廓 + body 粗瓶身 + CHLORINE 色带 + brass 瓶帽。"""
    c.flat(border=True)
    for x0 in (1, 9):
        c.rect(x0, 4, x0 + 5, 13, "dark")
        c.rect(x0 + 1, 5, x0 + 4, 12, "body")
        c.rect(x0, 7, x0 + 5, 9, CHLORINE)
        c.rect(x0 + 1, 1, x0 + 4, 3, "brass")


def _etch_top(c):
    """粗歧管（brass 管壁 + CHLORINE 气流芯）+ 大阀块（dark 块 + brass 阀轮）。"""
    c.flat(border=True)
    c.rect(1, 2, 14, 5, "brass")
    c.rect(2, 3, 13, 4, CHLORINE)
    c.rect(4, 6, 11, 13, "dark")
    c.rect(6, 8, 9, 11, "brass")


def _etch_back(c):
    """左侧 3px 粗 RF 电缆（COPPER + brass 接头）+ 右侧粗百叶。"""
    c.flat(border=True)
    c.frame(6, 1, 14, 14, "brass")
    c.simple_vent(7, 2, 13, 13, c="dark", gap=1)
    c.rect(3, 3, 5, 12, COPPER)
    c.rect(2, 1, 6, 2, "brass")
    c.rect(2, 13, 6, 14, "brass")


def _etch_bottom(c):
    """粗警示条（AMBER/dark）+ 大接地块（brass 板 + dark 接地螺栓块）。"""
    c.flat(border=True)
    c.simple_stripes(1, 1, 14, 6, c1=AMBER, c2="dark", band=2)
    c.rect(3, 8, 12, 13, "brass")
    c.rect(6, 9, 9, 11, "dark")


# ══════════════════════════════════════════════════════════════════════════════
# 2) 去胶站 strip_station —— 氧等离子去胶灰化
# ══════════════════════════════════════════════════════════════════════════════
def _strip_front(c):
    """左：橙红氧等离子窗（body 粗电极 + ORANGE 辉光 + brass 晶圆）；
    右下：等离子进度条；右：O2 流量计（3px 竖管 + BLUE 液柱）。"""
    c.flat(border=True)
    c.simple_win(1, 1, 9, 9, rim="brass", cavity="dark")
    c.rect(2, 2, 8, 3, "body")
    c.rect(2, 7, 8, 8, "body")
    c.rect(2, 4, 8, 6, ORANGE)
    c.rect(4, 5, 6, 6, "brass")
    c.simple_bar(2, 10, 8, 13, 0.6, ORANGE, back_c="dark", border_c="brass")
    c.rect(10, 1, 14, 14, "dark")
    c.rect(11, 1, 13, 2, "brass")
    c.rect(11, 13, 13, 14, "brass")
    c.rect(11, 4, 13, 12, BLUE)


def _strip_side(c):
    """大蓝色氧气瓶：dark 轮廓 + BLUE 粗瓶身 + brass 色带 + brass 瓶帽。"""
    c.flat(border=True)
    c.rect(3, 4, 12, 14, "dark")
    c.rect(4, 5, 11, 13, BLUE)
    c.rect(3, 8, 12, 9, "brass")
    c.rect(5, 1, 10, 3, "brass")


def _strip_top(c):
    """大排气罩：brass 领口/侧翻边 + dark 罩体 + body 粗百叶。"""
    c.flat(border=True)
    c.rect(1, 4, 2, 13, "brass")
    c.rect(13, 4, 14, 13, "brass")
    c.rect(4, 1, 11, 3, "brass")
    c.rect(3, 4, 12, 13, "dark")
    c.simple_vent(4, 5, 11, 12, c="body", gap=1)


def _strip_back(c):
    """大圆形排气口：brass 外环 + dark 风道 + brass 轮毂。"""
    c.flat(border=True)
    _disc(c, 7.5, 7.5, 6.85, "brass")
    _disc(c, 7.5, 7.5, 4.95, "dark")
    _disc(c, 7.5, 7.5, 2.15, "brass")


def _strip_bottom(c):
    """粗警示条（AMBER/dark）+ 大灰烬托盘（brass 沿 + dark 盘 + STEEL_M 灰烬块）。"""
    c.flat(border=True)
    c.simple_stripes(1, 1, 14, 6, c1=AMBER, c2="dark", band=2)
    c.rect(2, 8, 13, 13, "dark")
    c.rect(2, 8, 13, 9, "brass")
    c.rect(4, 10, 11, 12, STEEL_M)


# ══════════════════════════════════════════════════════════════════════════════
# 3) 检测站 inspect_station —— 光学检测与良品率判定
# ══════════════════════════════════════════════════════════════════════════════
def _inspect_front(c):
    """左：显微镜视野窗（brass 粗十字准星 + GREEN 粗扫描线 + RED 缺陷块）；
    右下：良品条；右：良品率图块（brass 框 + dark 底 + GREEN 大块）。"""
    c.flat(border=True)
    c.simple_win(1, 1, 9, 9, rim="brass", cavity="dark")
    c.rect(2, 7, 8, 8, GREEN)           # 粗绿扫描线
    c.rect(4, 2, 5, 6, "brass")         # 竖准星 2px
    c.rect(2, 4, 8, 5, "brass")         # 横准星 2px
    c.rect(6, 2, 8, 3, RED)             # 大缺陷块
    c.simple_bar(2, 10, 8, 13, 0.8, GREEN, back_c="dark", border_c="brass")
    # 良品率图块（与视野窗之间留 1 列机壳隔断）
    c.rect(11, 1, 14, 13, "brass")
    c.rect(12, 2, 13, 12, "dark")
    c.rect(12, 5, 13, 12, GREEN)


def _inspect_side(c):
    """大相机插座圆（brass 外圈 + dark 镜座 + CYAN 镜片）+ 粗 COPPER 电缆。"""
    c.flat(border=True)
    _disc(c, 6, 5, 4.95, "brass")
    _disc(c, 6, 5, 3.45, "dark")
    _disc(c, 6, 5, 1.75, CYAN)
    c.rect(10, 4, 15, 6, COPPER)


def _inspect_top(c):
    """大镜筒圆盘：brass 外筒 + dark 镜腔 + CYAN 镜片。"""
    c.flat(border=True)
    _disc(c, 7.5, 7.5, 6.45, "brass")
    _disc(c, 7.5, 7.5, 4.6, "dark")
    _disc(c, 7.5, 7.5, 2.1, CYAN)


def _inspect_back(c):
    """左侧大百叶（brass 框 + dark 粗百叶）+ 右侧铭牌块（brass 板 + dark 刻字条）。"""
    c.flat(border=True)
    c.frame(1, 1, 9, 14, "brass")
    c.simple_vent(2, 2, 8, 13, c="dark", gap=1)
    c.rect(10, 4, 14, 11, "brass")
    c.rect(11, 5, 13, 6, "dark")
    c.rect(11, 8, 13, 9, "dark")


def _inspect_bottom(c):
    """粗对焦齿条（brass 条 + dark 齿槽 + brass 粗齿）+ 大减震脚块。"""
    c.flat(border=True)
    c.rect(1, 1, 14, 4, "brass")
    c.rect(1, 5, 14, 6, "dark")
    for tx in (2, 5, 8, 11):
        c.rect(tx, 5, tx + 1, 6, "brass")
    c.rect(2, 8, 13, 9, "brass")
    c.rect(4, 10, 11, 13, "dark")


DESIGNS = {
    "etch_station": {
        "desc": "氯气等离子刻蚀",
        "front": _etch_front,
        "side": _etch_side,
        "top": _etch_top,
        "back": _etch_back,
        "bottom": _etch_bottom,
    },
    "strip_station": {
        "desc": "氧等离子去胶灰化",
        "front": _strip_front,
        "side": _strip_side,
        "top": _strip_top,
        "back": _strip_back,
        "bottom": _strip_bottom,
    },
    "inspect_station": {
        "desc": "光学检测与良品率判定",
        "front": _inspect_front,
        "side": _inspect_side,
        "top": _inspect_top,
        "back": _inspect_back,
        "bottom": _inspect_bottom,
    },
}
