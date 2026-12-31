# -*- coding: utf-8 -*-
"""中控台贴图：真空烧结炉 / 选矿浸出槽 / 车床（每台 5 面逐像素）。"""
from console_term_lib import *


# ── 共用小工具（仅本模块）─────────────────────────────────────────────────
def _ring(c, cx, cy, r_out, r_in, rim, hi=None, lo=None, inner=None, hi_tok=None):
    """通用圆环：r_in<d<=r_out 画 rim（左上 hi、右下 lo），d<=r_in 画 inner。"""
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= r_out:
                if d > r_in:
                    if hi is not None and (x - cx) + (y - cy) <= -1:
                        c.px(x, y, hi)
                    elif lo is not None and (x - cx) + (y - cy) >= 1:
                        c.px(x, y, lo)
                    else:
                        c.px(x, y, rim)
                elif inner is not None:
                    c.px(x, y, inner)


def _sintering_furnace_front(c):
    c.chassis("sintering_furnace_front")
    # 烧结腔观察窗：内区 (3,4)-(7,9)
    c.win(1, 2, 9, 11)
    c.rect(3, 4, 7, 9, "#1a100c")
    # 两侧发热体棒（炽热辉光）
    rod_l = (ORANGE, GOLD, ORANGE_D, GOLD, ORANGE, RED)
    rod_r = (GOLD, ORANGE, GOLD, ORANGE, RED, ORANGE)
    for i, y in enumerate(range(4, 10)):
        c.px(3, y, rod_l[i])
        c.px(7, y, rod_r[i])
    # 中间叠放的粉末坯件（三层压坯 + 炽热缝隙）
    c.hline(4, 6, 4, AMBER)       # 上层坯件顶面
    c.hline(4, 6, 5, COPPER_HI)
    c.hline(4, 6, 6, RED)         # 赤热缝隙
    c.hline(4, 6, 7, AMBER)       # 中层坯件
    c.hline(4, 6, 8, COPPER_HI)
    c.hline(4, 6,9, ORANGE)       # 底部辉光
    # 右上：真空表
    c.dial(12, 4, 2, 300, needle=CYAN)
    # 右下：温控曲线屏（绿色升温曲线 + 红峰值点）
    c.crt(10, 7, 14, 13)
    c.line(11, 12, 12, 10, GREEN)
    c.line(12, 10, 13, 8, GREEN)
    c.px(13, 8, RED)
    # 窗下蓝底铭牌
    c.tag(2, 12, 8, 13, "#3a6ea8")


def _sintering_furnace_side(c):
    c.chassis("sintering_furnace_side")
    # 铜冷却管：横管 + 向下支管 + 法兰 + 阀轮
    c.pipe_h(2, 4, 15, "copper")
    c.vline(5, 1, 5, STEEL_HI)
    c.vline(6, 1, 5, STEEL_M)
    c.pipe_v(10, 2, 15, "copper")
    c.hline(9, 13, 7, STEEL_M)
    c.knob(10, 11, 0, "brass", pointer_c=RED)
    # 左侧电源电缆 + 接线盒
    c.vline(2, 0, 7, "#3a332c")
    c.vline(3, 0, 7, "#221d18")
    c.hline(1, 4, 4, STEEL_M)
    c.hline(1, 4, 5, STEEL_LO)
    c.box(1, 7, 6, 12, "frame", "edge")
    c.rect(2, 8, 5, 9, "dark")
    c.px(3, 8, GREEN)
    c.px(4, 8, RED)
    c.hazard(2, 10, 5, 11)


def _sintering_furnace_top(c):
    c.chassis("sintering_furnace_top")
    # 抽真空口：黄铜大法兰 + 钢喉口 + 十字挡板
    _ring(c, 7, 7, 4.35, 3.35, "brass", "brassHi", "brassLo")
    _ring(c, 7, 7, 3.35, 2.45, STEEL_LO, STEEL_M, STEEL_LO, "#0e1216")
    c.px(7, 7, STEEL_M)
    c.px(5, 7, STEEL_LO)
    c.px(9, 7, STEEL_LO)
    c.px(7, 5, STEEL_LO)
    c.px(7, 9, STEEL_LO)
    # 四角法兰螺栓
    for (bx, by) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.px(bx, by, STEEL_M)
        c.px(bx, by - 1 if by > 2 else by + 1, STEEL_LO)
    # 真空警示条
    c.hazard(5, 13, 10, 13)


def _sintering_furnace_back(c):
    c.chassis("sintering_furnace_back")
    # 左上：横百叶通风栅
    c.box(1, 2, 9, 9, "dark", "frameLo")
    c.vent(2, 3, 8, 8, horizontal=True, dark_c="dark", hi_c="seam")
    # 右上：压力表
    c.dial(12, 4, 2, 120, needle=AMBER)
    # 运行指示灯
    c.leds(11, 8, [GREEN, AMBER], block=1)
    # 底部钢排气/回气管 + 法兰
    c.pipe_h(11, 0, 15, "steel")
    c.box(6, 10, 8, 14, "frame", "edge")


def _sg_graphite_foot(c, x, y):
    """石墨隔热脚 4×3。"""
    c.rect(x, y, x + 3, y + 2, "#2e2e36")
    c.hline(x, x + 3, y, "#565662")
    c.px(x, y, "#6e6e7a")
    c.hline(x, x + 3, y + 2, "#1c1c22")


def _sintering_furnace_bottom(c):
    c.chassis("sintering_furnace_bottom")
    # 四角石墨隔热脚
    _sg_graphite_foot(c, 1, 1)
    _sg_graphite_foot(c, 11, 1)
    _sg_graphite_foot(c, 1, 12)
    _sg_graphite_foot(c, 11, 12)
    # 中央陶瓷纤维隔热垫（斜向缝线）
    c.box(5, 4, 10, 11, "#c8c0aa", "edge")
    for y in range(5, 11):
        for x in range(6, 10):
            if (x + y) % 4 == 0:
                c.px(x, y, "#a0987e")


# ── 选矿浸出槽 ─────────────────────────────────────────────────────────────
def _leaching_vat_front(c):
    c.chassis("leaching_vat_front")
    # 浸出槽观察窗：内区 (3,4)-(7,9)
    c.win(1, 2, 9, 11)
    c.rect(3, 4, 7, 9, "#101614")
    # 矿浆液面 + 液体
    c.hline(3, 7, 7, "#b8a044")
    c.hline(3, 7, 8, "#8a7434")
    c.hline(3, 7, 9, "#5c4a1e")
    c.px(4, 7, "#e8dc90")          # 液面泡沫
    c.px(6, 7, "#c8b050")
    # 搅拌轴
    c.px(5, 4, STEEL_HI)
    c.px(5, 5, STEEL_M)
    c.px(5, 6, STEEL_M)
    c.px(5, 7, STEEL_HI)
    # 搅拌桨叶（横桨 + 端部斜叶）
    c.px(3, 8, STEEL_HI)
    c.px(4, 8, STEEL_M)
    c.px(5, 8, STEEL_HI)
    c.px(6, 8, STEEL_M)
    c.px(7, 8, STEEL_HI)
    c.px(3, 9, STEEL_LO)
    c.px(7, 9, STEEL_LO)
    c.px(5, 9, STEEL_LO)
    # 矿浆气泡（上升）
    c.px(4, 9, "#d8c870")
    c.px(6, 9, "#d8c870")
    # 右侧：液位竖管（矿浆液柱）
    c.vlevel(10, 2, 12, 10, 0.70, "#8a7434", hi="#c8b050")
    # 右侧：pH 色带（上酸下碱）+ 白色游标行（酸性）
    band = (RED, ORANGE, AMBER, "#b8c840", GREEN, CYAN, BLUE, VIOLET)
    for i, col in enumerate(band):
        c.rect(13, 3 + i, 14, 3 + i, col)
    c.hline(13, 14, 4, WHITE)
    # 底部加酸管（红管）+ 黄铜阀轮
    c.pipe_h(12, 0, 15, "red")
    c.knob(6, 12, 0, "brass", pointer_c=RED)


def _leaching_vat_side(c):
    c.chassis("leaching_vat_side")
    # 酸罐罐体
    c.rect(2, 2, 7, 12, STEEL_M)
    c.frame(2, 2, 7, 12, STEEL_LO)
    c.vline(3, 3, 11, STEEL_HI)
    c.vline(6, 3, 11, STEEL_LO)
    c.hline(3, 6, 1, STEEL_LO)
    # 上下箍带 + 铆钉
    c.hline(1, 8, 4, STEEL_LO)
    c.hline(1, 8, 11, STEEL_LO)
    c.px(2, 4, STEEL_HI)
    c.px(7, 4, STEEL_HI)
    c.px(2, 11, STEEL_HI)
    c.px(7, 11, STEEL_HI)
    # 罐壁视液镜（黄绿色酸液）
    c.vlevel(3, 6, 6, 10, 0.65, CHLORINE, hi=WHITE)
    # 顶盖与黄铜加料口
    c.rect(4, 0, 5, 1, "brass")
    c.px(4, 0, "brassHi")
    c.px(5, 1, "brassLo")
    # 支腿
    c.rect(2, 13, 3, 14, "frameLo")
    c.rect(6, 13, 7, 14, "frameLo")
    # 出酸管 + 阀轮
    c.pipe_h(9, 8, 15, "steel")
    c.knob(11, 9, 0, "brass", pointer_c=RED)


def _leaching_vat_top(c):
    c.chassis("leaching_vat_top")
    # 搅拌电机（带散热肋的壳体）
    c.box(2, 2, 12, 7, "frame", "edge")
    c.hline(3, 11, 3, "frameHi")
    for x in (4, 6, 8, 10):
        c.vline(x, 4, 6, "frameLo")
    # 左侧进线
    c.hline(0, 1, 5, "#c04a32")
    c.hline(0, 1, 6, "#7a2a1c")
    # 输出轴
    c.vline(7, 8, 10, STEEL_HI)
    c.vline(8, 8, 10, STEEL_LO)
    # 黄铜联轴器
    c.rect(6, 10, 9, 11, "brass")
    c.hline(6, 9, 10, "brassHi")
    c.hline(6, 9, 11, "brassLo")
    c.px(7, 10, "dark")
    c.px(8, 10, "dark")
    # 槽盖法兰（底部）
    c.box(4, 12, 11, 14, "frameLo", "edge")
    c.px(5, 13, "rivet")
    c.px(10, 13, "rivet")
    c.px(7, 13, "frameHi")
    c.px(8, 13, "frameHi")


def _leaching_vat_back(c):
    c.chassis("leaching_vat_back")
    # 左上：竖百叶通风栅
    c.box(2, 2, 8, 8, "dark", "frameLo")
    c.vent(3, 3, 7, 7, horizontal=False, dark_c="dark", hi_c="seam")
    # 右上：槽压表
    c.dial(12, 4, 2, 200, needle=CYAN)
    # 状态灯
    c.leds(11, 8, [AMBER, RED], block=1)
    # 底部排液管：横管 + 向下三通 + 阀轮
    c.pipe_h(11, 0, 15, "steel")
    c.pipe_v(2, 11, 15, "steel")
    c.knob(9, 11, 135, "brass", pointer_c=RED)


def _leaching_vat_bottom(c):
    c.chassis("leaching_vat_bottom")
    # 防渗围堰底盆
    c.rect(1, 1, 14, 14, "#0c1014")
    # 格栅栅条
    for k in (1, 4, 7, 10, 13):
        c.vline(k, 1, 14, "frame")
        c.hline(1, 14, k, "frame")
    # 栅格交点高光
    for ky in (4, 7, 10):
        for kx in (4, 7, 10):
            c.px(kx, ky, "frameHi")
    # 渗漏被围堰截住的残酸（格栅下积水）
    c.rect(8, 5, 9, 6, "#4e5e22")
    c.px(8, 5, "#7a8a3a")
    c.rect(2, 11, 3, 12, "#4e5e22")
    c.px(2, 11, "#7a8a3a")


# ── 车床 ───────────────────────────────────────────────────────────────────
def _lt_handwheel(c, cx, cy):
    """进给手轮：钢轮缘 + 十字轮辐 + 黄铜轮毂。"""
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 2.05:
                if d > 1.15:
                    if (x - cx) + (y - cy) <= -1:
                        col = STEEL_HI
                    elif (x - cx) + (y - cy) >= 1:
                        col = STEEL_LO
                    else:
                        col = STEEL_M
                else:
                    col = "dark"
                c.px(x, y, col)
    c.hline(cx - 1, cx + 1, cy, STEEL_M)
    c.vline(cx, cy - 1, cy + 1, STEEL_M)
    c.px(cx, cy, "brassHi")
    c.px(cx + 1, cy - 1, "brass")


def _lt_foot(c, cx, cy):
    """调平脚：黄铜垫脚圈 + 中央螺纹顶丝。"""
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= 2.05:
                if d > 1.15:
                    if (x - cx) + (y - cy) <= -1:
                        col = "brassHi"
                    elif (x - cx) + (y - cy) >= 1:
                        col = "brassLo"
                    else:
                        col = "brass"
                else:
                    col = "dark"
                c.px(x, y, col)
    c.px(cx, cy, "rivet")
    c.px(cx - 1, cy, STEEL_LO)
    c.px(cx + 1, cy, STEEL_LO)


def _lathe_front(c):
    c.chassis("lathe_front")
    # 车削观察窗：内区 (3,3)-(7,7)
    c.win(1, 1, 9, 9)
    # 卡盘夹爪列（左）
    c.px(3, 4, STEEL_LO)
    c.px(3, 5, STEEL_M)
    c.px(3, 6, STEEL_M)
    c.px(3, 7, STEEL_LO)
    # 旋转工件（钢棒）
    c.px(4, 5, STEEL_HI)
    c.px(5, 5, WHITE)
    c.px(4, 6, STEEL_M)
    c.px(5, 6, STEEL_M)
    # 车刀（右伸入）+ 刀尖火花
    c.px(7, 6, COPPER)
    c.px(7, 7, COPPER_LO)
    c.px(6, 6, GOLD)
    c.px(6, 5, ORANGE)
    # 飞溅切屑
    c.px(5, 3, GOLD)
    c.px(7, 3, AMBER)
    c.px(6, 4, GOLD)
    # 右上：主轴转速表
    c.dial(12, 4, 2, 60, needle=RED)
    # 指示灯
    c.leds(11, 8, [GREEN, AMBER], block=1)
    # 左下：进给手轮
    _lt_handwheel(c, 3, 12)
    # 右下：冷却液蓝管 + 黄铜喷嘴 + 液滴
    c.pipe_h(10, 11, 15, "blue")
    c.rect(9, 10, 10, 12, "brass")
    c.hline(9, 10, 10, "brassHi")
    c.hline(9, 10, 12, "brassLo")
    c.px(9, 13, "brassLo")
    c.px(9, 14, CYAN)
    c.px(10, 13, CYAN_D)


def _lathe_side(c):
    c.chassis("lathe_side")
    # 顶部冷却液管（蓝）+ 竖直落管 + 黄铜阀轮
    c.pipe_h(1, 5, 15, "blue")
    c.pipe_v(5, 1, 7, "blue")
    c.knob(10, 1, 90, "brass", pointer_c=RED)
    # 左下：冷却液箱（带液面视窗）
    c.rect(1, 8, 7, 14, "frame")
    c.frame(1, 8, 7, 14, "edge")
    c.rect(2, 9, 6, 13, "dark")
    c.rect(2, 11, 6, 13, "#1f6a80")
    c.hline(2, 6, 11, "#6ac8e0")
    c.px(4, 12, "#7fe0ff")
    c.px(5, 13, "#7fe0ff")
    # 黄铜加液盖
    c.rect(3, 7, 5, 7, "brass")
    c.px(3, 7, "brassHi")
    c.px(4, 7, "brassHi")
    c.px(5, 7, "brassLo")
    # 右侧小铭牌
    c.rect(9, 5, 13, 7, "brass")
    c.hline(9, 13, 5, "brassHi")
    c.hline(9, 13, 7, "brassLo")
    c.hline(10, 12, 6, "brassLo")
    # 右下：接屑盘 + 金属切屑
    c.box(8, 9, 14, 14, "#22282e", "edge")
    c.hline(9, 13, 10, "#3a4048")
    c.px(9, 12, COPPER_HI)
    c.px(10, 13, GOLD)
    c.px(11, 11, STEEL_HI)
    c.px(12, 13, COPPER)
    c.px(13, 12, GOLD)
    c.px(12, 11, STEEL_M)


def _lathe_top(c):
    c.chassis("lathe_top")
    # 齿轮箱壳体
    c.rect(2, 3, 13, 10, "frame")
    c.frame(2, 3, 13, 10, "edge")
    c.rect(3, 4, 12, 9, "bodyLo")
    c.frame(3, 4, 12, 9, "seam")
    c.px(3, 4, "rivet")
    c.px(12, 4, "rivet")
    c.px(3, 9, "rivet")
    c.px(12, 9, "rivet")
    # 两道拨杆滑槽 + 黄铜拨杆球头
    c.hline(4, 11, 5, "dark")
    c.hline(4, 11, 8, "dark")
    c.knob(4, 4, 0, "brass")
    c.knob(8, 7, 180, "brass")
    # 壳体边角螺栓
    c.px(2, 3, STEEL_M)
    c.px(13, 3, STEEL_M)
    c.px(2, 10, STEEL_M)
    c.px(13, 10, STEEL_M)


def _lathe_back(c):
    c.chassis("lathe_back")
    # 左上：电机散热栅（横百叶）
    c.box(1, 2, 8, 8, "dark", "frameLo")
    c.vent(2, 3, 7, 7, horizontal=True, dark_c="dark", hi_c="frameLo")
    # 右上：皮带轮（钢轮缘 + 深槽 + 黄铜轮毂）
    _ring(c, 12, 4, 2.3, 1.45, STEEL_M, STEEL_HI, STEEL_LO, "#1b1f23")
    c.px(12, 4, "brassHi")
    c.px(11, 4, "brass")
    c.px(13, 4, "brass")
    c.px(12, 3, "brass")
    c.px(12, 5, "brassLo")
    # 底部铭牌 + 型号读数
    c.rect(1, 9, 14, 14, "bodyLo")
    c.hline(1, 14, 9, "frameHi")
    c.hline(1, 14, 14, "edge")
    c.readout(3, 10, "L-1", AMBER)


def _lathe_bottom(c):
    c.chassis("lathe_bottom")
    # 中央接屑盘
    c.box(5, 5, 10, 10, "#22282e", "edge")
    c.px(6, 7, GOLD)
    c.px(7, 9, COPPER)
    c.px(8, 6, STEEL_HI)
    c.px(9, 8, GOLD)
    c.px(7, 6, COPPER_HI)
    c.px(9, 9, STEEL_M)
    c.px(6, 9, STEEL_LO)
    # 四角调平脚
    _lt_foot(c, 3, 3)
    _lt_foot(c, 12, 3)
    _lt_foot(c, 3, 12)
    _lt_foot(c, 12, 12)


DESIGNS = {
    "sintering_furnace": {
        "desc": "真空/气氛高温烧结炉：烧结腔发热体+叠坯、真空表、温控曲线屏",
        "front": _sintering_furnace_front,
        "side": _sintering_furnace_side,
        "top": _sintering_furnace_top,
        "back": _sintering_furnace_back,
        "bottom": _sintering_furnace_bottom,
    },
    "leaching_vat": {
        "desc": "选矿浸出槽：搅拌桨叶+矿浆液面、pH 色带、液位竖管、加酸管",
        "front": _leaching_vat_front,
        "side": _leaching_vat_side,
        "top": _leaching_vat_top,
        "back": _leaching_vat_back,
        "bottom": _leaching_vat_bottom,
    },
    "lathe": {
        "desc": "车床：卡盘+旋转工件+车刀切屑、主轴转速表、进给手轮、冷却液喷嘴",
        "front": _lathe_front,
        "side": _lathe_side,
        "top": _lathe_top,
        "back": _lathe_back,
        "bottom": _lathe_bottom,
    },
}
