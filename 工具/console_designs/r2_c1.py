# -*- coding: utf-8 -*-
"""R2 · C1 组中控台终端贴图（clean-only，2026-12-30）—— 5 台气体处理设备。

机器（machine_id，不含 machine_console_ 前缀）：
    cryo_air_tower            压缩空气深冷精馏分 O2 / N2 / Ar
    ammonia_synthesis_tower   高温高压催化床合成氨
    steam_reformer            甲烷水蒸气重整制合成气
    ozone_generator           高压电晕放电制臭氧
    cvd_furnace               前驱体气体在加热晶圆表面沉积薄膜

R2 目标（见 预览/终端贴图重置-R2-20261230/设计简报-R2.md）：强化五面区分度，只交付 clean。
每台五面固定语法、互不复用：
    front  唯一操作面：R1 主功能观察窗 + 表盘/流量计 + 1~2 个指示灯/按钮；
           五面中功能色最多、对比最强。
    back   检修散热面：占画面约 60% 以上的大百叶 / 大检修门 / 双圆排烟口；
           只用机壳暗色、框架、钢色，4–5 色以内，无表无窗无发光、低对比偏暗。
    side   服务通道面：只做贯穿上下的纵向管路 / 立式管束 / 垂直散热鳍；
           大面积机壳底色，无表盘、无屏幕、无观察窗，最多一个小阀门/接头。
    top    屋顶机构面：一个大尺度俯视机构（塔帽 / 封头 / 烟道 / 瓷套管 / 排气罩）；
           无窗无表，4–5 色，功能色只作少量点缀，大面积机壳底色。
    bottom 承重底座面：暗色钢底梁 / 滑轨 / 裙座 / 托盘 / 地脚构成近似剪影；
           2–4 个实色，整体最暗最简单，无表无窗无发光。

机壳底色仍由 LIB.set_machine_body(mid, BODY.BODY_COLORS[mid][0]) 派生；
函数签名与 R1 / 工具/console_designs 一致：fn(canvas) 在 16×16 Canvas 上作画，
可直接用于 LIB.render_face(design, face, "clean", mid=mid)（其它 palette 本轮不交付/不预览）。
"""
import math

from console_term_lib import *  # noqa: F401,F403  (Canvas/色板 token/字面色)

# ── 本组字面色（逐通道 ≤238；均为成块使用的功能色）──────────────────────────
FROST = "#cfe6ea"       # 冷霜 / 冷雾白
LO2 = "#3a82cc"         # 液氧 / 深冷蓝
FLAME = "#de7a2e"       # 炉火 / 燃料橙（烧橙，非荧光）
CAT = "#e2b64c"         # 合成触媒 / 加热件金黄
NH3 = "#44c070"         # 液氨 / 产品绿 / 前驱体绿
BRICK = "#a4502f"       # 正面/炉体耐火砖（未在本轮背面用）
BRICK_DARK = "#6e4c40"  # R2 背面检修门用的暗调耐火砖（低彩度、低对比，max 110）
WAFER = "#6fb4dc"       # 晶圆 / 薄膜蓝
CREAM = "#e4dcc8"       # 高压瓷套管搪瓷白
STEAM_WHITE = "#e0e4e8" # 蒸汽 / 浮子白（即 lib.WHITE）

_FACES = ("front", "side", "top", "back", "bottom")


# ── 共用构件（全部 2px 以上成块，无孤立像素）────────────────────────────────
def _gauge6(c, x, y, needle="UL", needle_c=WHITE, rim="brass", face="dark"):
    """正面专用 6×6 方表：1px 黄铜外圈 + 4×4 深色表底 + 2px 粗指针。"""
    c.frame(x, y, x + 5, y + 5, rim)
    c.rect(x + 1, y + 1, x + 4, y + 4, face)
    if needle == "UL":
        c.rect(x + 1, y + 1, x + 2, y + 3, needle_c)
    elif needle == "UR":
        c.rect(x + 3, y + 1, x + 4, y + 3, needle_c)
    elif needle == "L":
        c.rect(x + 1, y + 2, x + 3, y + 3, needle_c)
    elif needle == "R":
        c.rect(x + 2, y + 2, x + 4, y + 3, needle_c)
    elif needle == "U":
        c.rect(x + 2, y + 1, x + 3, y + 3, needle_c)
    else:  # "D"
        c.rect(x + 2, y + 2, x + 3, y + 4, needle_c)


def _circle(c, cx, cy, r_out, r_in, color, guard=True):
    """圆盘/圆环：r_in < 距离 <= r_out 涂 color；guard 时不覆盖最外 1px 描边。"""
    for y in range(16):
        for x in range(16):
            if guard and (x == 0 or y == 0 or x == 15 or y == 15):
                continue
            d = math.hypot(x - cx, y - cy)
            if r_in < d <= r_out:
                c.px(x, y, color)


def _disc(c, r_out, r_in, color):
    """以画面中心 (7.5, 7.5) 为圆心的圆盘/圆环（顶/底面的俯视机构用）。"""
    _circle(c, 7.5, 7.5, r_out, r_in, color)


# ══════════════════════════════════════════════════════════════════════════
# 1) cryo_air_tower —— 深冷空分塔（压缩空气深冷液化后精馏分离 O2 / N2 / Ar）
# ══════════════════════════════════════════════════════════════════════════
def _cryo_front(c):
    """FRONT（唯一操作面）：深冷塔剖面窗（霜顶/双层塔板/液氧）+ 低温表 + 灯/按钮。"""
    c.flat()
    c.box(1, 2, 7, 13, "dark", "brass")          # 主功能观察窗 7×12（黄铜主框）
    c.rect(2, 3, 6, 4, FROST)                    # 顶部冷霜层
    c.rect(2, 5, 5, 6, "brass")                  # 第 1 层塔板（右侧降液口）
    c.rect(2, 7, 6, 8, LO2)                      # 板上液氧层
    c.rect(3, 9, 6, 10, "brass")                 # 第 2 层塔板（左侧降液口）
    c.rect(2, 11, 6, 12, LO2)                    # 液氧受槽
    _gauge6(c, 9, 1, "UL", needle_c=FROST)       # 低温表（冷白指针）
    c.rect(10, 9, 11, 10, AMBER)                 # 琥珀指示灯 2×2
    c.rect(12, 9, 13, 10, "brass")               # 黄铜按钮 2×2


def _cryo_side(c):
    """SIDE：液氧上行立管（蓝 4px 全高，两道冷霜套环）+ 黄铜回流立管（2px 全高，深色卡箍）。"""
    c.flat()
    c.rect(2, 1, 5, 14, LO2)                     # 粗液氧立管 4×14
    c.rect(11, 1, 12, 14, "brass")               # 细黄铜回流立管 2×14
    c.rect(1, 4, 6, 5, FROST)                    # 冷霜套环 6×2（上）
    c.rect(1, 11, 6, 12, FROST)                  # 冷霜套环 6×2（下）
    c.rect(10, 7, 13, 8, "dark")                 # 黄铜管深色法兰卡箍 4×2


def _cryo_top(c):
    """TOP：塔顶冷凝帽俯视（黄铜实心大圆盖 + 中心深色放空孔 + 2×2 冷霜雾团）。"""
    c.flat()
    _disc(c, 5.4, -1.0, "brass")                 # 黄铜实心冷凝帽
    _disc(c, 2.0, -1.0, "dark")                  # 中心放空孔（深色，无辉光）
    c.rect(3, 1, 4, 2, FROST)                    # 放空冷霜雾团 2×2（唯一功能色点缀）


def _cryo_back(c):
    """BACK：14×12 全幅横向钢百叶（frameLo 三片 2px 叶片 / edge 三道 2px 暗槽），低对比偏暗。"""
    c.flat()
    c.rect(1, 2, 14, 13, "edge")                 # 百叶暗槽底 14×12（占 65.6%）
    for y in (2, 6, 10):                         # 三片 14×2 钢叶片
        c.rect(1, y, 14, y + 1, "frameLo")


def _cryo_bottom(c):
    """BOTTOM：暗底 + 上下两道横向槽钢滑轨（frameLo）+ 4 个 body 地脚垫 + 中央排液口。"""
    c.fill("dark")
    c.rect(1, 2, 14, 3, "frameLo")               # 上滑轨 14×2
    c.rect(1, 12, 14, 13, "frameLo")             # 下滑轨 14×2
    for (x, y) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(x, y, x + 1, y + 1, "body")       # 2×2 地脚垫 ×4
    c.frame(5, 5, 10, 8, "frameLo")              # 中央排液口框 6×4
    c.rect(7, 6, 8, 7, "body")                   # 2×2 排液塞


# ══════════════════════════════════════════════════════════════════════════
# 2) ammonia_synthesis_tower —— 合成氨塔（N2 + H2 高温高压催化床合成 NH3）
# ══════════════════════════════════════════════════════════════════════════
def _ammonia_front(c):
    """FRONT（唯一操作面）：合成塔剖面（三段触媒床 + 上升管 + 液氨槽）+ 高压表 + 高压灯。"""
    c.flat()
    c.box(1, 2, 7, 13, "dark", "brass")          # 主功能观察窗 7×12
    for y in (3, 6, 9):                          # 三段金黄触媒床（中留 1px 上升管）
        c.rect(2, y, 3, y + 1, CAT)
        c.rect(5, y, 6, y + 1, CAT)
    c.rect(2, 11, 6, 12, NH3)                    # 液氨受槽 5×2
    _gauge6(c, 9, 1, "UL", needle_c=RED)         # 高压表（红指针）
    c.rect(11, 9, 12, 10, RED)                   # 红色高压指示灯 2×2


def _ammonia_side(c):
    """SIDE：三根竖向换热管束（黄铜 2px × 14 全高）+ 交错深色卡箍 + 绿色氨出口小接头。"""
    c.flat()
    for x in (2, 7, 12):                         # 3 根立式换热管 2×14
        c.rect(x, 1, x + 1, 14, "brass")
    c.rect(1, 3, 4, 4, "dark")                   # 管 1 深色卡箍 4×2
    c.rect(6, 6, 9, 7, "dark")                   # 管 2 深色卡箍 4×2
    c.rect(11, 9, 14, 10, "dark")                # 管 3 深色卡箍 4×2
    c.rect(12, 12, 13, 13, NH3)                  # 唯一小接头：绿色氨出口 2×2


def _ammonia_top(c):
    """TOP：钢制塔顶封头俯视（frameLo 实心大圆顶 + 4 枚深色螺栓 + 中心 4×4 红色放空阀）。"""
    c.flat()
    _disc(c, 5.4, -1.0, "frameLo")               # 大钢制封头
    c.rect(6, 6, 9, 9, RED)                      # 红色放空阀帽 4×4
    c.rect(7, 7, 8, 8, "dark")                   # 阀孔 2×2
    for (x, y) in ((4, 4), (10, 4), (4, 10), (10, 10)):
        c.rect(x, y, x + 1, y + 1, "dark")       # 4 枚 2×2 深色螺栓


def _ammonia_back(c):
    """BACK：大暗色钢制检修门（edge 暗门板 + frameLo 门框/铰链/锁扣）+ 暗色警示条，4 色低对比。"""
    c.flat()
    c.frame(1, 1, 14, 12, "frameLo")             # 门框 14×12（中灰）
    c.rect(2, 2, 13, 11, "edge")                 # 暗色门板 12×10
    c.rect(2, 3, 3, 4, "frameLo")                # 左上铰链 2×2
    c.rect(2, 8, 3, 9, "frameLo")                # 左下铰链 2×2
    c.rect(11, 5, 12, 8, "frameLo")              # 门锁扣板 2×4
    c.rect(11, 6, 12, 7, "dark")                 # 锁芯 2×2
    for i, x in enumerate(range(2, 14, 2)):      # 底部低彩度警示/铭牌条 12×2（2px 块交替）
        c.rect(x, 13, x + 1, 14, "frameLo" if i % 2 == 0 else "dark")


def _ammonia_bottom(c):
    """BOTTOM：暗底 + 圆形裙座法兰盘（frameLo 实心圆盘 / 中心深色孔 / 4 枚 body 地脚螺栓）。"""
    c.fill("dark")
    _circle(c, 7.5, 7.5, 5.2, -1.0, "frameLo", guard=False)   # 圆形裙座盘
    _disc(c, 2.2, -1.0, "dark")                               # 中心深色裙座孔
    for (x, y) in ((4, 4), (10, 4), (4, 10), (10, 10)):
        c.rect(x, y, x + 1, y + 1, "body")                    # 4 枚 2×2 地脚螺栓


# ══════════════════════════════════════════════════════════════════════════
# 3) steam_reformer —— 蒸汽重整炉（CH4 + H2O 经镍催化炉管重整制 H2/CO 合成气）
# ══════════════════════════════════════════════════════════════════════════
def _reformer_front(c):
    """FRONT（唯一操作面）：重整炉膛窗（炉管 + 火焰柱/火床）+ 炉温表 + 蒸汽浮子流量计。"""
    c.flat()
    c.box(1, 2, 8, 13, "dark", "brass")          # 主功能观察窗 8×12
    c.rect(2, 3, 3, 9, "brass")                  # 左炉管 2×7
    c.rect(6, 3, 7, 9, "brass")                  # 右炉管 2×7
    c.rect(4, 6, 5, 9, FLAME)                    # 中央火焰柱 2×4
    c.rect(2, 10, 7, 12, FLAME)                  # 底部上火床 6×3
    c.rect(4, 11, 5, 12, AMBER)                  # 火焰炽热核心 2×2
    _gauge6(c, 9, 1, "UL", needle_c=FLAME)       # 炉温表（橙指针）
    c.rect(10, 8, 13, 9, "brass")                # 流量计上帽 4×2
    c.rect(11, 10, 12, 13, "dark")               # 流量计管体 2×4
    c.rect(11, 11, 12, 12, STEAM_WHITE)          # 白色浮子 2×2
    c.rect(10, 14, 13, 14, "brass")              # 流量计下帽 4×1


def _reformer_side(c):
    """SIDE：三根全高立管——蒸汽白管 / 黄铜管 / 燃料橙管（各 2px × 14）+ 中部深色卡箍横带。"""
    c.flat()
    c.rect(3, 1, 4, 14, STEAM_WHITE)             # 蒸汽白立管 2×14
    c.rect(7, 1, 8, 14, "brass")                 # 黄铜立管 2×14
    c.rect(11, 1, 12, 14, FLAME)                 # 燃料橙立管 2×14
    c.rect(2, 7, 13, 8, "dark")                  # 深色卡箍横带 12×2（贯穿三管）


def _reformer_top(c):
    """TOP：大烟道台俯视（黄铜烟道台 12×6 + 并排两个 4×4 深色烟囱口）+ 两团 2×2 蒸汽逸出。"""
    c.flat()
    c.rect(2, 5, 13, 10, "brass")                # 黄铜烟道台 12×6
    c.rect(3, 6, 6, 9, "dark")                   # 左烟囱口 4×4
    c.rect(9, 6, 12, 9, "dark")                  # 右烟囱口 4×4
    c.rect(4, 1, 5, 2, STEAM_WHITE)              # 蒸汽逸出 2×2（左）
    c.rect(10, 1, 11, 2, STEAM_WHITE)            # 蒸汽逸出 2×2（右）


def _reformer_back(c):
    """BACK：14×14 暗调耐火砖检修门（低彩度暗砖 + 深色灰缝 + 两颗 frameLo 铰链 + 拉手）。"""
    c.flat()
    c.rect(1, 1, 14, 14, BRICK_DARK)             # 满幅砖门 14×14（占 76.6%）
    for yy in (5, 10):                           # 水平灰缝
        c.hline(1, 14, yy, "dark")
    c.vline(5, 1, 4, "dark")                     # 第一皮竖缝
    c.vline(10, 1, 4, "dark")
    c.vline(3, 6, 9, "dark")                     # 第二皮竖缝（错缝）
    c.vline(8, 6, 9, "dark")
    c.vline(5, 11, 14, "dark")                   # 第三皮竖缝
    c.vline(10, 11, 14, "dark")
    c.rect(1, 2, 2, 3, "frameLo")                # 左铰链（上）2×2
    c.rect(1, 7, 2, 8, "frameLo")                # 左铰链（下）2×2
    c.rect(12, 7, 13, 8, "frameLo")              # 右侧拉手 2×2


def _reformer_bottom(c):
    """BOTTOM：暗底 + H 形钢托架（左右两根纵向底梁 + 中横梁）+ 2 个 body 地脚垫。"""
    c.fill("dark")
    c.rect(2, 1, 3, 14, "frameLo")               # 左纵梁 2×14
    c.rect(12, 1, 13, 14, "frameLo")             # 右纵梁 2×14
    c.rect(4, 6, 11, 7, "frameLo")               # 中横梁 8×2
    c.rect(2, 12, 3, 13, "body")                 # 左地脚垫 2×2
    c.rect(12, 12, 13, 13, "body")               # 右地脚垫 2×2


# ══════════════════════════════════════════════════════════════════════════
# 4) ozone_generator —— 臭氧发生器（高压电晕放电把 O2 转化为 O3）
# ══════════════════════════════════════════════════════════════════════════
def _ozone_front(c):
    """FRONT（唯一操作面）：放电室辉光窗（电极 + 亮紫辉光层 + 紫放电柱）+ 高压表 + O2 浮子。"""
    c.flat()
    c.box(1, 2, 7, 13, "dark", "brass")          # 主功能观察窗 7×12
    c.rect(2, 3, 6, 4, "brass")                  # 上电极板 5×2
    c.rect(2, 11, 6, 12, "brass")                # 下电极板 5×2
    c.rect(2, 5, 6, 6, PLASMA)                   # 上亮紫辉光层 5×2
    c.rect(2, 9, 6, 10, PLASMA)                  # 下亮紫辉光层 5×2
    c.rect(2, 7, 3, 8, VIOLET)                   # 左放电柱 2×2
    c.rect(5, 7, 6, 8, VIOLET)                   # 右放电柱 2×2
    _gauge6(c, 9, 1, "UL", needle_c=PLASMA)      # 高压表（亮紫指针）
    c.rect(11, 8, 12, 9, "brass")                # O2 浮子计上帽 2×2
    c.rect(11, 10, 12, 12, "dark")               # 管体 2×3
    c.rect(11, 11, 12, 12, BLUE)                 # 蓝色浮子 2×2
    c.rect(11, 13, 12, 14, "brass")              # 下帽 2×2


def _ozone_side(c):
    """SIDE：三片全高黄铜冷却鳍（2px × 12）+ 右侧纵向蓝色 O2 进气管（2px × 12）+ 黄铜法兰。"""
    c.flat()
    for fx in (2, 5, 8):                         # 三片立式冷却鳍 2×12
        c.rect(fx, 2, fx + 1, 13, "brass")
    c.rect(13, 2, 14, 13, BLUE)                  # 纵向氧气进气管 2×12
    c.rect(11, 7, 14, 8, "brass")                # 唯一小接头：黄铜管法兰 4×2


def _ozone_top(c):
    """TOP：高压瓷套管俯视（CREAM 实心奶白瓷穹顶 + 4 枚黄铜安装耳 + 4×4 黄铜端子 + 2×2 紫电晕芯）。"""
    c.flat()
    _disc(c, 5.4, -1.0, CREAM)                   # 奶白瓷穹顶（大实心圆）
    for (x, y) in ((4, 4), (10, 4), (4, 10), (10, 10)):
        c.rect(x, y, x + 1, y + 1, "brass")      # 4 枚 2×2 黄铜安装耳
    c.rect(6, 6, 9, 9, "brass")                  # 黄铜端子座 4×4
    c.rect(7, 7, 8, 8, VIOLET)                   # 中心紫色电晕芯 2×2（少量点缀）


def _ozone_back(c):
    """BACK：整片钢制竖槽散热格栅（frameLo 14×14 面板 + 4 道 2px 深色竖槽）+ 底部 bodyLo 铭牌条。"""
    c.flat()
    c.rect(1, 1, 14, 14, "frameLo")              # 大钢格栅面板 14×14（占 76.6%）
    for x in (2, 5, 8, 11):                      # 4 道 2×10 深色竖槽
        c.rect(x, 2, x + 1, 11, "dark")
    c.rect(1, 13, 14, 14, "bodyLo")              # 底部铭牌压条 14×2


def _ozone_bottom(c):
    """BOTTOM：暗底 + 四角 3×3 钢地脚（frameLo）+ 中央接地铜排（frameLo 6×2 + body 2×2 芯）。"""
    c.fill("dark")
    for (x, y) in ((2, 2), (11, 2), (2, 11), (11, 11)):
        c.rect(x, y, x + 2, y + 2, "frameLo")    # 四角 3×3 地脚块
    c.rect(5, 7, 10, 8, "frameLo")               # 中央接地铜排 6×2
    c.rect(7, 7, 8, 8, "body")                   # 2×2 铜排芯块


# ══════════════════════════════════════════════════════════════════════════
# 5) cvd_furnace —— 气相沉积炉（前驱体气体在加热晶圆表面反应沉积薄膜）
# ══════════════════════════════════════════════════════════════════════════
def _cvd_front(c):
    """FRONT（唯一操作面）：反应腔窗（喷淋头 + 前驱体气流 + 晶圆 + 加热盘）+ 浮子 + 调节阀。"""
    c.flat()
    c.box(1, 2, 7, 13, "dark", "brass")          # 主功能观察窗 7×12
    c.rect(2, 3, 6, 4, "brass")                  # 顶部喷淋头 5×2
    c.rect(2, 5, 3, 7, NH3)                      # 左前驱体气流 2×3
    c.rect(5, 5, 6, 7, NH3)                      # 右前驱体气流 2×3
    c.rect(2, 8, 6, 9, WAFER)                    # 蓝晶圆 5×2
    c.rect(2, 10, 6, 11, AMBER)                  # 琥珀加热盘 5×2
    c.rect(10, 2, 13, 3, "brass")                # 浮子流量计上帽 4×2
    c.rect(11, 4, 12, 7, "dark")                 # 管体 2×4
    c.rect(11, 5, 12, 6, NH3)                    # 绿色浮子 2×2
    c.rect(10, 8, 13, 9, "brass")                # 下帽 4×2
    c.rect(10, 11, 13, 14, "brass")              # 4×4 调节阀手轮（黄铜环）
    c.rect(11, 12, 12, 13, "dark")               # 深色轮毂 2×2


def _cvd_side(c):
    """SIDE：三路全高前驱体立管（绿 / 琥珀 / 蓝，各 2px × 14）+ 唯一 2×2 黄铜小阀门。"""
    c.flat()
    c.rect(2, 1, 3, 14, NH3)                     # 绿色前驱体立管 2×14
    c.rect(7, 1, 8, 14, AMBER)                   # 琥珀载气立管 2×14
    c.rect(12, 1, 13, 14, WAFER)                 # 蓝色前驱体立管 2×14
    c.rect(7, 7, 8, 8, "brass")                  # 唯一小阀门：2×2 黄铜阀块（中管）


def _cvd_top(c):
    """TOP：大钢制排气罩俯视（duct 颈 6×3 + 罩体 12×7，frameLo）+ 中央深色排风口 6×3 + 2×2 琥珀标识。"""
    c.flat()
    c.rect(5, 2, 10, 4, "frameLo")               # 排风管颈 6×3
    c.rect(2, 5, 13, 11, "frameLo")              # 大罩体 12×7
    c.rect(5, 7, 10, 9, "dark")                  # 深色排风口 6×3
    c.rect(11, 10, 12, 11, AMBER)                # 2×2 琥珀标识灯（少量点缀）


def _cvd_back(c):
    """BACK：大面积钢制尾气背板（bodyLo 14×14）+ 双圆排烟口（frameLo 法兰环 / dark 管口）+ 铭牌条。"""
    c.flat()
    c.rect(1, 1, 14, 14, "bodyLo")               # 尾气背板 14×14（占 76.6%）
    for cx in (4.5, 10.5):                       # 左右两个圆排烟口
        _circle(c, cx, 6.5, 2.85, 1.35, "frameLo")   # 法兰环
        _circle(c, cx, 6.5, 1.35, -1.0, "dark")      # 深色管口
    c.rect(3, 10, 12, 11, "frameLo")             # 底部铭牌条 10×2
    c.rect(5, 10, 6, 11, "dark")                 # 铭牌刻槽 2×2
    c.rect(9, 10, 10, 11, "dark")                # 铭牌刻槽 2×2


def _cvd_bottom(c):
    """BOTTOM：暗底 + 2px 厚矩形泵座框（frameLo 10×8）+ 四角 2×2 地脚 + 中央 2×2 body 泵芯。"""
    c.fill("dark")
    c.rect(3, 3, 12, 4, "frameLo")               # 泵座框上边 10×2
    c.rect(3, 9, 12, 10, "frameLo")              # 下边 10×2
    c.rect(3, 3, 4, 10, "frameLo")               # 左边 2×8
    c.rect(11, 3, 12, 10, "frameLo")             # 右边 2×8
    for (x, y) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(x, y, x + 1, y + 1, "frameLo")    # 四角 2×2 地脚
    c.rect(7, 6, 8, 7, "body")                   # 中央泵芯 2×2


# ══════════════════════════════════════════════════════════════════════════
# 导出（R2：只交付 clean；结构仍完整实现五面，便于日后恢复其它 palette）
# ══════════════════════════════════════════════════════════════════════════
DESIGNS = {
    "cryo_air_tower": {
        "desc": "压缩空气深冷液化后精馏分离 O₂ / N₂ / Ar。",
        "front": _cryo_front, "side": _cryo_side, "top": _cryo_top,
        "back": _cryo_back, "bottom": _cryo_bottom,
    },
    "ammonia_synthesis_tower": {
        "desc": "N₂ 与 H₂ 在高温高压催化剂床上合成氨。",
        "front": _ammonia_front, "side": _ammonia_side, "top": _ammonia_top,
        "back": _ammonia_back, "bottom": _ammonia_bottom,
    },
    "steam_reformer": {
        "desc": "甲烷与水蒸气在镍催化剂炉管中重整制 H₂/CO 合成气。",
        "front": _reformer_front, "side": _reformer_side, "top": _reformer_top,
        "back": _reformer_back, "bottom": _reformer_bottom,
    },
    "ozone_generator": {
        "desc": "高压电晕放电把氧气转化为臭氧。",
        "front": _ozone_front, "side": _ozone_side, "top": _ozone_top,
        "back": _ozone_back, "bottom": _ozone_bottom,
    },
    "cvd_furnace": {
        "desc": "前驱体气体在加热晶圆表面反应沉积薄膜。",
        "front": _cvd_front, "side": _cvd_side, "top": _cvd_top,
        "back": _cvd_back, "bottom": _cvd_bottom,
    },
}
