# -*- coding: utf-8 -*-
"""B2 组 · 5 台中控台终端贴图重置 R2（2026-12-30，只做 clean 版）。

R2 目标（用户反馈 R1「五面看起来都差不多，难区分正反」）：保留 R1 的功能主题与干净像素画，
只重做「面的语言」，让五面一眼可分：
  · front  唯一操作面：主功能观察窗/主机构 + 表盘/条/灯（沿用 R1 正面，对比最强、功能色最多）；
  · back   检修散热面：整面大百叶或大检修门（带铰链/拉手/锁扣），暗色低对比，无表盘/窗/发光；
  · side   服务通道面：贯穿上下的纵向管路/电缆/母排/料筒（最多 1 个小接头），无表盘/屏/发光窗；
  · top    屋顶机构面：一个大尺度俯视机构（龙门/液压缸/转塔/配重轮/线圈），无窗无表；
  · bottom 承重底座面：深色底梁/滑轨/地脚/托盘，大块平涂近似剪影，最暗最简单。
机器：wire_bonder / package_station / tester / sorting_table / magnetic_press。

本轮只产出/校验/预览 clean（clean × 五面 = 25 张）。设计仍用 console_term_lib 的 Canvas /
palette token 写法（机壳色由 LIB.set_machine_body(mid, BODY.BODY_COLORS[mid][0]) 派生），
之后若恢复其它 palette 仍可用；但 R2 不交付、不验证、不展示 neutral / steel。
本模块可直接并入 工具/console_designs/：只依赖 console_term_lib。
"""
import math

from console_term_lib import *


# ═══════════════════════════════════════════════════════════════════════════
# 公共小工具（纯函数，不改 lib；正面沿用 R1 的窗/表盘/灯语汇）
# ═══════════════════════════════════════════════════════════════════════════
def _shell(c):
    """干净机壳：body 平涂 + 1px edge 描边。"""
    c.fill("body")
    c.frame(0, 0, 15, 15, "edge")


def _bevel(c):
    """给仍是 body 的顶行/左列打 bodyHi 斜角高光（只保留成段像素，避免孤立亮点）。"""
    cand = []
    for x in range(1, 15):
        if c.get(x, 1) == "body":
            cand.append((x, 1))
    for y in range(1, 15):
        if c.get(1, y) == "body":
            cand.append((1, y))
    cs = set(cand)
    for (x, y) in cand:
        if any((x + dx, y + dy) in cs for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            c.px(x, y, "bodyHi")


def _panel(c, x0, y0, x1, y1, rim="brass", face="dark"):
    """1px 单色压边观察窗（正面专用），返回内区。"""
    c.frame(x0, y0, x1, y1, rim)
    c.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, face)
    return (x0 + 1, y0 + 1, x1 - 1, y1 - 1)


def _disc(c, cx, cy, r, col):
    """实心圆盘（像素中心距）。"""
    for y in range(16):
        for x in range(16):
            if math.hypot(x - cx, y - cy) <= r + 0.35:
                c.px(x, y, col)


def _gauge(c, cx, cy, r, angle, rim="brass", face="dark", needle=AMBER, delta=0.8):
    """圆形表盘（正面专用，3 色）：单色外圈 + 单色表盘 + 2px 粗指针；不切外圈、不留孤立暗点。"""
    face_px = set()
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= r + 0.35:
                if d > r - delta:
                    c.px(x, y, rim)
                else:
                    c.px(x, y, face)
                    face_px.add((x, y))
    hx, hy = int(math.floor(cx)), int(math.floor(cy))

    def put(x, y):
        if (x, y) in face_px:
            c.px(x, y, needle)

    for dy in (0, 1):
        for dx in (0, 1):
            put(hx + dx, hy + dy)
    rad = math.radians(angle)
    ln = r - 0.9
    steps = max(2, int(ln * 4))
    for i in range(steps + 1):
        t = ln * i / steps
        px = int(round(hx + math.sin(rad) * t))
        py = int(round(hy - math.cos(rad) * t))
        for dy in (0, 1):
            for dx in (0, 1):
                put(px + dx, py + dy)
    remain = {p for p in face_px if c.get(p[0], p[1]) == face}
    for (x, y) in list(remain):
        if not any((x + dx, y + dy) in remain for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            c.px(x, y, needle)


def _led(c, x, y, col, s=2, dark="dark"):
    """带深色灯座的指示灯（正面专用）。"""
    c.rect(x - 1, y - 1, x + s, y + s, dark)
    c.rect(x, y, x + s - 1, y + s - 1, col)


# ═══════════════════════════════════════════════════════════════════════════
# 1. wire_bonder · 劈刀引线键合（主体 #798695 蓝灰）
#    front  键合观察窗（劈刀压金球 + 金线弧 + 芯片/引线框架指）+ 超声功率表 + 余量条 + OK 灯
#    back   整面大百叶散热栅（暗色低对比，4 色）
#    side   三根纵向送丝管/金线导管（黄铜 + 金 + 黄铜）+ 亮钢卡箍（5 色）
#    top    大尺度键合头龙门：双导轨 + 横梁 + 中央键合头 + 一点金线（5 色）
#    bottom 两条深色滑轨底座 + 四颗亮钢地脚栓 + 中央排液塞（3 色）
# ═══════════════════════════════════════════════════════════════════════════
def _wb_front(c):
    _shell(c)
    # 键合观察窗 x1..14 / y1..8，内区 x2..13 / y2..7 (12×6)
    _panel(c, 1, 1, 14, 8, rim="brass", face="dark")
    # 劈刀（bodyHi）：宽头 + 收窄刀颈，刀尖压住金球
    c.rect(5, 2, 7, 2, "bodyHi")
    c.rect(6, 3, 7, 3, "bodyHi")
    # 金球（2×2）压在芯片上；芯片 6×2
    c.rect(5, 4, 6, 5, GOLD)
    c.rect(2, 6, 7, 7, "bodyHi")
    # 金线弧：自金球右侧起，上拱到窗口上沿再落到右侧引线框架指
    for (x, y) in ((7, 4), (7, 3), (8, 3), (8, 2), (9, 2), (10, 2),
                   (11, 2), (11, 3), (11, 4)):
        c.px(x, y, GOLD)
    # 引线框架指 4×3
    c.rect(10, 5, 13, 7, "bodyHi")
    # 超声功率表（左下 7×6）
    _gauge(c, 4, 11.5, 2.9, 50, rim="brass", face="dark", needle=GOLD)
    # 金线轴余量条（右下）+ 键合 OK 灯
    c.frame(8, 9, 14, 12, "edge")
    c.rect(9, 10, 13, 11, "dark")
    c.rect(9, 10, 12, 11, GOLD)
    _led(c, 13, 13, GREEN)
    _bevel(c)


def _wb_back(c):
    # 背面：整面大百叶散热栅（约 77% 画面；暗色低对比；无表盘/窗/发光）
    c.fill("dark")
    c.rect(1, 1, 14, 14, "edge")             # 外围暗壳
    c.frame(2, 2, 13, 13, "frameLo")         # 百叶外框
    c.rect(3, 3, 12, 12, "dark")             # 深色腔
    for y in (4, 7, 10):
        c.rect(3, y, 12, y + 1, "bodyLo")    # 三道横叶


def _wb_side(c):
    # 侧面：三根贯穿上下的送丝管/金线导管 + 亮钢卡箍（无表盘/窗/发光）
    _shell(c)
    c.rect(3, 1, 4, 14, "brass")             # 左送丝管
    c.rect(7, 1, 8, 14, GOLD)                # 中金线导管
    c.rect(11, 1, 12, 14, "brass")           # 右送丝管
    for y in (3, 10):
        c.rect(3, y, 4, y + 1, "frameLo")
        c.rect(7, y, 8, y + 1, "frameLo")
        c.rect(11, y, 12, y + 1, "frameLo")


def _wb_top(c):
    # 顶面：一个大尺度键合头龙门（双导轨 + 横梁 + 中央键合头 + 少量金线点缀）
    _shell(c)
    c.rect(3, 1, 4, 14, "dark")              # 左导轨
    c.rect(11, 1, 12, 14, "dark")            # 右导轨
    c.rect(1, 5, 14, 8, "frameLo")           # 龙门横梁
    c.rect(5, 4, 10, 9, "dark")              # 键合头
    c.rect(7, 6, 8, 7, GOLD)                 # 金线/劈刀点缀


def _wb_bottom(c):
    # 底面：两条深色滑轨底座 + 四颗亮钢地脚栓 + 中央排液塞（最暗最简单）
    c.fill("edge")
    c.frame(0, 0, 15, 15, "dark")
    c.rect(1, 2, 14, 5, "dark")
    c.rect(1, 10, 14, 13, "dark")
    for (x, y) in ((2, 3), (12, 3), (2, 11), (12, 11)):
        c.rect(x, y, x + 1, y + 1, "frameLo")
    c.rect(7, 7, 8, 8, "frameLo")


# ═══════════════════════════════════════════════════════════════════════════
# 2. package_station · 环氧塑封压注包封（主体 #687380 钢蓝灰）
#    front  模具剖面窗（上下模 + 金引线框架 + 芯片 + 橙色环氧压注）+ 合模压力表 + 温度条
#    back   整扇大检修门（占约 80%）+ 亮钢铰链/锁扣 + 两道百叶槽 + 铭牌（4 色）
#    side   中央纵向料筒（两道黄铜加热圈 + 熔胶视点）+ 两侧细竖管（5 色）
#    top    大尺度俯视液压缸（黄铜套环 + 深色环 + 亮钢柱塞）+ 四角拉杆螺栓（5 色）
#    bottom 整块深色承重底板 + 四角锚栓 + 中央排气槽（3 色）
# ═══════════════════════════════════════════════════════════════════════════
def _pk_front(c):
    _shell(c)
    # 模具剖面窗 x1..14 / y1..7，内区 x2..13 / y2..6
    _panel(c, 1, 1, 14, 7, rim="brass", face="dark")
    # 上模（bodyHi）+ 压注浇道（ORANGE）
    c.rect(2, 2, 13, 2, "bodyHi")
    c.rect(5, 2, 6, 2, ORANGE)
    # 模腔带 y3..4：金引线框架 - 环氧 - 芯片 - 环氧 - 金框架
    c.rect(2, 3, 3, 4, GOLD)
    c.rect(4, 3, 6, 4, ORANGE)
    c.rect(7, 3, 8, 4, "dark")
    c.rect(9, 3, 11, 4, ORANGE)
    c.rect(12, 3, 13, 4, GOLD)
    # 下模 + 底板
    c.rect(2, 5, 13, 5, "bodyHi")
    c.rect(2, 6, 13, 6, "dark")
    # 合模压力大表（左下 7×6）
    _gauge(c, 4, 10.5, 2.9, 55, rim="brass", face="dark", needle=ORANGE)
    # 料筒温度条（右下 7×4）+ 散热槽
    c.frame(8, 8, 14, 11, "edge")
    c.rect(9, 9, 13, 10, "dark")
    c.rect(9, 9, 12, 10, ORANGE)
    c.rect(9, 12, 14, 13, "dark")
    _bevel(c)


def _pk_back(c):
    # 背面：整扇大检修门（占约 71%；低对比暗色，无表盘/窗/发光）
    c.fill("edge")
    c.frame(0, 0, 15, 15, "dark")
    c.rect(1, 1, 13, 14, "frameLo")          # 大门 13×14
    c.rect(3, 3, 11, 4, "dark")              # 百叶槽 1
    c.rect(3, 6, 11, 7, "dark")              # 百叶槽 2
    c.rect(1, 2, 2, 4, "bodyLo")             # 左上门铰
    c.rect(1, 10, 2, 12, "bodyLo")           # 左下门铰
    c.rect(12, 5, 13, 8, "bodyLo")           # 右侧锁扣/拉手
    c.rect(4, 10, 9, 11, "bodyLo")           # 铭牌


def _pk_side(c):
    # 侧面：中央纵向料筒（两道黄铜加热圈 + 熔胶视点）+ 两侧细竖管
    _shell(c)
    c.rect(2, 2, 3, 13, "brass")             # 左竖管
    c.rect(12, 2, 13, 13, "brass")           # 右竖管
    c.rect(6, 1, 9, 14, "frameLo")           # 料筒 4×14
    c.rect(5, 4, 10, 5, "brass")             # 加热圈 1
    c.rect(5, 9, 10, 10, "brass")            # 加热圈 2
    c.rect(7, 6, 8, 7, "brass")              # 料筒小阀塞 2×2（小接头）


def _pk_top(c):
    # 顶面：一个大尺度俯视液压缸 + 四角拉杆螺栓（无窗无表）
    _shell(c)
    _disc(c, 7.5, 7.5, 4.3, "brass")         # 黄铜套环
    _disc(c, 7.5, 7.5, 2.9, "dark")          # 深色缸口
    c.rect(6, 6, 9, 9, "frameLo")            # 亮钢柱塞 4×4
    for (x, y) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(x, y, x + 1, y + 1, "frameLo")  # 四角拉杆螺栓


def _pk_bottom(c):
    # 底面：整块深色承重底板 + 四角亮钢锚栓 + 中央排气槽（3 色，最暗最简单）
    c.fill("edge")
    c.frame(0, 0, 15, 15, "dark")
    c.rect(3, 3, 12, 12, "dark")
    for (x, y) in ((4, 4), (10, 4), (4, 10), (10, 10)):
        c.rect(x, y, x + 1, y + 1, "frameLo")
    c.rect(6, 7, 9, 8, "frameLo")


# ═══════════════════════════════════════════════════════════════════════════
# 3. tester · 探针卡电性测试分选（主体 #928b77 暖灰）
#    front  探针卡针阵窗 + 良品率绿柱屏 + 电压表 + pass/fail 灯板
#    back   整面双仓大百叶散热栅（中竖框 + 四道横叶；4 色）
#    side   两条纵向粗电缆（亮钢卡箍）+ 中央细绿信号线（5 色）
#    top    大尺度圆形测试转塔（亮钢外环 + 深色盘 + 绿色探针要点；5 色）
#    bottom 四角大脚垫 + 中央深色承重块 + 亮钢锚栓（3 色）
# ═══════════════════════════════════════════════════════════════════════════
def _ts_front(c):
    _shell(c)
    # 探针卡针阵窗 x1..8 / y1..8，内区 x2..7 / y2..7
    _panel(c, 1, 1, 8, 8, rim="brass", face="dark")
    c.rect(2, 2, 7, 3, "bodyHi")      # 探针卡基板 6×2
    c.rect(3, 4, 3, 5, "bodyHi")      # 探针 1
    c.rect(6, 4, 6, 5, "bodyHi")      # 探针 2
    c.rect(2, 6, 3, 7, GREEN)         # 焊盘（良品绿）
    c.rect(5, 6, 6, 7, GREEN)
    # 良品率柱状屏（右上）
    c.frame(10, 1, 14, 8, "edge")
    c.rect(11, 2, 13, 7, "dark")
    c.rect(11, 4, 11, 7, GREEN)       # 柱 1
    c.rect(13, 2, 13, 7, GREEN)       # 柱 2
    # 电压表（左下 7×6）
    _gauge(c, 4, 11.5, 2.9, 40, rim="brass", face="dark", needle=RED)
    # pass/fail 灯板（右下）
    c.rect(8, 10, 14, 13, "dark")
    c.rect(9, 11, 10, 12, GREEN)
    c.rect(12, 11, 13, 12, RED)


def _ts_back(c):
    # 背面：整面双仓大百叶散热栅（约 77% 画面；中竖框 + 四道横叶；低对比暗色）
    c.fill("dark")
    c.rect(1, 1, 14, 14, "edge")             # 百叶深腔
    for y in (2, 5, 8, 11):
        c.rect(1, y, 14, y + 1, "bodyLo")    # 四道横叶
    c.rect(7, 1, 8, 14, "frameLo")           # 中竖框（双仓）


def _ts_side(c):
    # 侧面：两条纵向粗电缆（亮钢卡箍）+ 中央细信号线（绿色小插头；无表盘/屏/发光窗）
    _shell(c)
    c.rect(3, 1, 5, 14, "dark")              # 左粗电缆 3×14
    c.rect(10, 1, 12, 14, "dark")            # 右粗电缆 3×14
    c.rect(2, 3, 6, 4, "frameLo")            # 左电缆卡箍 1
    c.rect(2, 10, 6, 11, "frameLo")          # 左电缆卡箍 2
    c.rect(9, 3, 13, 4, "frameLo")           # 右电缆卡箍 1
    c.rect(9, 10, 13, 11, "frameLo")         # 右电缆卡箍 2
    c.rect(7, 4, 8, 14, "frameLo")           # 中央细信号线 2×11
    c.rect(7, 1, 8, 3, GREEN)                # 绿色小插头 2×3


def _ts_top(c):
    # 顶面：一个大尺度圆形测试转塔（亮钢外环 + 深色盘 + 绿色探针要点；无窗无表）
    _shell(c)
    _disc(c, 7.5, 7.5, 4.4, "frameLo")       # 亮钢外环
    _disc(c, 7.5, 7.5, 2.9, "dark")          # 深色转盘
    c.rect(7, 7, 8, 8, GREEN)                # 探针阵要点 2×2


def _ts_bottom(c):
    # 底面：四角大脚垫 + 中央深色承重块 + 亮钢锚栓（3 色，最暗最简单）
    c.fill("edge")
    c.frame(0, 0, 15, 15, "dark")
    for (x, y) in ((1, 1), (11, 1), (1, 11), (11, 11)):
        c.rect(x, y, x + 3, y + 3, "dark")
        c.rect(x + 1, y + 1, x + 2, y + 2, "frameLo")
    c.rect(5, 5, 10, 10, "dark")
    c.rect(7, 7, 8, 8, "frameLo")


# ═══════════════════════════════════════════════════════════════════════════
# 4. sorting_table · 倾斜振动筛床分选矿石（主体 #7a7f74 灰绿）
#    front  倾斜筛网窗（台阶筛面 + 铜箭头 + 粗/细金粒）+ 品位条 + 给料条
#    back   大检修门（占约 75%）+ 亮钢铰链/拉手 + 两道百叶槽 + 铭牌 + 低对比危险条（5 色）
#    side   两根贯穿上下的纵向矿料管 + 黄铜法兰圈（4 色）
#    top    一个大尺度偏心配重轮（黄铜外缘 + 深色轮盘 + 偏心铜配重 + 黄铜轴心；5 色）
#    bottom 四角亮钢弹簧座（方环）+ 中央深色排矿/承重盘（3 色）
# ═══════════════════════════════════════════════════════════════════════════
def _st_front(c):
    _shell(c)
    # 筛床观察窗 x1..10 / y1..10，内区 x2..9 / y2..9 (8×8)
    _panel(c, 1, 1, 10, 10, rim="brass", face="dark")
    # 倾斜筛面：亮钢 2px 台阶（左下 → 右上），共 4 级
    c.rect(2, 7, 3, 8, "bodyHi")
    c.rect(4, 6, 5, 7, "bodyHi")
    c.rect(6, 5, 7, 6, "bodyHi")
    c.rect(8, 4, 9, 5, "bodyHi")
    # 振动/给料方向箭头（铜色，指向坡上）
    c.rect(2, 4, 4, 4, COPPER)
    c.rect(2, 4, 3, 5, COPPER)
    c.rect(3, 3, 5, 3, COPPER)
    c.rect(3, 2, 5, 2, COPPER)
    # 筛上粗矿：金矿粗粒 3×2（比筛下细粒更大）
    c.rect(6, 2, 8, 3, GOLD)
    # 筛下细金粒（已透过筛网的细粒）
    c.rect(5, 8, 6, 9, GOLD)
    c.rect(8, 6, 9, 7, GOLD)
    # 右侧品位条：黄铜框 + 深色管 + 金砂柱
    c.frame(11, 2, 14, 11, "brass")
    c.rect(12, 3, 13, 10, "dark")
    c.rect(12, 6, 13, 10, GOLD)
    # 底栏给料条：铜矿进料
    c.frame(2, 11, 10, 13, "edge")
    c.rect(3, 12, 9, 12, "dark")
    c.rect(3, 12, 7, 12, COPPER)


def _st_back(c):
    # 背面：大检修门（占约 75%）+ 铰链/拉手 + 百叶槽 + 铭牌 + 低对比危险条（无表盘/窗/发光）
    c.fill("edge")
    c.frame(0, 0, 15, 15, "dark")
    c.rect(1, 1, 12, 14, "frameLo")          # 大门 12×14
    c.rect(3, 3, 10, 4, "dark")              # 百叶槽 1
    c.rect(3, 6, 10, 7, "dark")              # 百叶槽 2
    c.rect(3, 9, 10, 10, "bodyLo")           # 铭牌
    for i, x in enumerate((3, 5, 7, 9)):
        c.rect(x, 12, x + 1, 13, "brassLo" if i % 2 == 0 else "dark")  # 危险条（暗黄铜/深色）
    c.rect(1, 2, 2, 4, "bodyLo")             # 左上门铰
    c.rect(1, 10, 2, 12, "bodyLo")           # 左下门铰
    c.rect(11, 6, 12, 8, "bodyLo")           # 右侧拉手/锁扣


def _st_side(c):
    # 侧面：两根贯穿上下的纵向矿料管 + 黄铜法兰圈（无表盘/屏/发光窗）
    _shell(c)
    c.rect(3, 1, 5, 14, "frameLo")           # 左管 3×14
    c.rect(10, 1, 12, 14, "frameLo")         # 右管 3×14
    c.rect(2, 4, 6, 5, "brass")              # 左管法兰 1
    c.rect(2, 10, 6, 11, "brass")            # 左管法兰 2
    c.rect(9, 4, 13, 5, "brass")             # 右管法兰 1
    c.rect(9, 10, 13, 11, "brass")           # 右管法兰 2


def _st_top(c):
    # 顶面：一个大尺度偏心配重轮（黄铜外缘 + 深色轮盘 + 偏心铜配重 + 黄铜轴心；无窗无表）
    _shell(c)
    _disc(c, 7.5, 7.5, 4.4, "brass")
    _disc(c, 7.5, 7.5, 3.2, "dark")
    c.rect(8, 9, 10, 10, COPPER)             # 偏心配重 3×2（偏右下）
    c.rect(7, 7, 8, 8, "brass")              # 中心轴 2×2


def _st_bottom(c):
    # 底面：四角亮钢弹簧座（方环）+ 中央深色排矿/承重盘（3 色，最暗最简单）
    c.fill("edge")
    c.frame(0, 0, 15, 15, "dark")
    for (x, y) in ((1, 1), (11, 1), (1, 11), (11, 11)):
        c.rect(x, y, x + 3, y + 3, "frameLo")
        c.rect(x + 1, y + 1, x + 2, y + 2, "dark")
    _disc(c, 7.5, 7.5, 3.3, "dark")
    c.rect(7, 7, 8, 8, "frameLo")


# ═══════════════════════════════════════════════════════════════════════════
# 5. magnetic_press · 强磁场压制成型取向（主体 #4f5862 深枪钢）
#    front  磁感线取向窗（铜线圈 + 青蓝场线箭头 + 压头/橙坯件/下模）+ 电流表 + 压力条
#    back   大百叶散热栅 + 右侧整条铰链/锁扣梁（低对比暗色；4 色）
#    side   两条纵向铜母排（亮钢卡箍）+ 中央青蓝冷却立管（5 色）
#    top    大尺度圆形铜线圈俯视（铜环 + 深色内孔 + 亮钢铁芯 + 两个铜端子；5 色）
#    bottom H 形深色承重底梁（两纵梁 + 中央横梁 + 四颗亮钢地脚栓；3 色）
# ═══════════════════════════════════════════════════════════════════════════
def _mp_front(c):
    _shell(c)
    # 磁感线取向窗 x1..14 / y1..8，内区 x2..13 / y2..7 (12×6)
    # 亮钢搪瓷压边内包铜线圈，铜只留给线圈/仪表/母排
    _panel(c, 1, 1, 14, 8, rim="bodyHi", face="dark")
    # 两侧励磁线圈（铜）
    c.rect(2, 2, 3, 7, COPPER)
    c.rect(12, 2, 13, 7, COPPER)
    # 磁场线（青蓝 2 支向上箭头：尖端 y3 / 箭头 y4 / 线身 y5..7）
    for ax in (5, 10):
        c.px(ax, 3, CYAN)
        c.rect(ax - 1, 4, ax + 1, 4, CYAN)
        c.rect(ax, 5, ax, 7, CYAN)
    # 中央：上压头（亮钢）- 坯件（橙）- 下模（亮钢），各 2×2
    c.rect(7, 2, 8, 3, "bodyHi")
    c.rect(7, 4, 8, 5, ORANGE)
    c.rect(7, 6, 8, 7, "bodyHi")
    # 线圈电流表（左下 7×6）
    _gauge(c, 4, 11.5, 2.9, 35, rim=COPPER, face="dark", needle=CYAN)
    # 合模压力条（右下 7×4）+ 散热槽
    c.frame(8, 9, 14, 12, "edge")
    c.rect(9, 10, 13, 11, "dark")
    c.rect(9, 10, 12, 11, ORANGE)
    c.rect(9, 13, 14, 14, "dark")


def _mp_back(c):
    # 背面：大百叶散热栅 + 右侧整条铰链/锁扣梁（约 77% 画面；低对比暗色，无表盘/窗/发光）
    c.fill("dark")
    c.rect(1, 1, 12, 14, "edge")             # 百叶深腔
    for y in (3, 7, 11):
        c.rect(1, y, 12, y + 1, "frameLo")   # 三道横叶
    c.rect(13, 1, 14, 14, "bodyLo")          # 铰链/锁扣纵梁


def _mp_side(c):
    # 侧面：两条纵向铜母排（亮钢卡箍）+ 中央青蓝冷却立管（无表盘/屏/发光窗）
    _shell(c)
    c.rect(3, 1, 5, 14, COPPER)              # 左铜母排 3×14
    c.rect(10, 1, 12, 14, COPPER)            # 右铜母排 3×14
    c.rect(7, 1, 8, 14, CYAN)                # 中央冷却立管 2×14
    c.rect(2, 3, 6, 4, "bodyLo")             # 左母排卡箍 1
    c.rect(2, 10, 6, 11, "bodyLo")           # 左母排卡箍 2
    c.rect(9, 3, 13, 4, "bodyLo")            # 右母排卡箍 1
    c.rect(9, 10, 13, 11, "bodyLo")          # 右母排卡箍 2
    c.rect(6, 5, 9, 7, "bodyLo")             # 冷却管中部卡箍 4×3


def _mp_top(c):
    # 顶面：一个大尺度圆形铜线圈俯视（铜环 + 深色内孔 + 亮钢铁芯 + 两个铜端子；无窗无表）
    _shell(c)
    _disc(c, 7.5, 7.5, 4.5, COPPER)          # 铜线圈外环
    _disc(c, 7.5, 7.5, 2.9, "dark")          # 深色内孔/绝缘
    c.rect(7, 7, 8, 8, "bodyHi")             # 中心亮钢铁芯/压杆 2×2
    c.rect(6, 13, 7, 14, COPPER)             # 铜引出端 1
    c.rect(8, 13, 9, 14, COPPER)             # 铜引出端 2


def _mp_bottom(c):
    # 底面：H 形深色承重底梁（两纵梁 + 中央横梁 + 四颗亮钢地脚栓；3 色，最暗最简单）
    c.fill("edge")
    c.frame(0, 0, 15, 15, "dark")
    c.rect(2, 2, 5, 13, "dark")              # 左纵梁 4×12
    c.rect(10, 2, 13, 13, "dark")            # 右纵梁 4×12
    c.rect(6, 6, 9, 9, "dark")               # 中央横梁 4×4
    for (x, y) in ((3, 3), (11, 3), (3, 11), (11, 11)):
        c.rect(x, y, x + 1, y + 1, "frameLo")  # 地脚栓


# ═══════════════════════════════════════════════════════════════════════════
# 汇总导出
# ═══════════════════════════════════════════════════════════════════════════
DESIGNS = {
    "wire_bonder": {
        "desc": "劈刀引金线/铜线把芯片焊盘键合到引脚框架。",
        "front": _wb_front, "side": _wb_side, "top": _wb_top,
        "back": _wb_back, "bottom": _wb_bottom,
    },
    "package_station": {
        "desc": "环氧塑封料在模具内压注包封芯片。",
        "front": _pk_front, "side": _pk_side, "top": _pk_top,
        "back": _pk_back, "bottom": _pk_bottom,
    },
    "tester": {
        "desc": "探针卡压接焊盘做电性测试，分选良品与不良品。",
        "front": _ts_front, "side": _ts_side, "top": _ts_top,
        "back": _ts_back, "bottom": _ts_bottom,
    },
    "sorting_table": {
        "desc": "倾斜振动筛床按粒度/品位分选破碎矿石。",
        "front": _st_front, "side": _st_side, "top": _st_top,
        "back": _st_back, "bottom": _st_bottom,
    },
    "magnetic_press": {
        "desc": "在强磁场中压制成型磁性坯件，使磁畴取向。",
        "front": _mp_front, "side": _mp_side, "top": _mp_top,
        "back": _mp_back, "bottom": _mp_bottom,
    },
}
