# -*- coding: utf-8 -*-
"""B1 组 5 台「工艺后道」中控台终端贴图 · R2（2026-12-30，clean-only 预览阶段）。

R2 目标：强化五面区分度。正面沿用 R1 的唯一主功能视窗 + 仪表；其余四面按「面的语言」全部重画：
  front  唯一操作面：黄铜/亮钢主功能窗 + 仪表/条/灯，功能色最多、对比最强。
  back   检修散热面：大百叶栅 / 大检修门（占画面 55%+），无表盘无窗无发光，4–5 色低对比。
  side   服务通道面：纵向贯穿上下的管线/母排/钢瓶/膜带/拖链，无表盘无窗，至多 1 个小接头。
  top    屋顶机构面：一个大型俯视机构（悬臂/高压箱/转塔/膜卷/龙门），无窗无表，4–5 色。
  bottom 承重底座面：整体暗色钢底（dark 底 + frameLo 承重梁/脚），3 色剪影。

机器：
  inspect_station   检测站中控台      显微镜检查晶圆缺陷 + 良品率统计
  mask_writer       电子束直写站中控台 电子束直写光刻掩模
  sputter_station   溅射镀膜站中控台   氩离子溅射沉积薄膜
  pellicle_station  贴膜站中控台       防尘膜张紧贴合掩模
  die_attacher      贴片机中控台       真空吸嘴拾取并贴装晶粒

口径：
  · 只交付 / 校验 / 预览 clean（5 台 × 5 面 = 25 张 16×16）。
  · 色块成组、无孤立像素；每面 3–7 色、max channel ≤238（LIB.audit_rgb_grid 可过）。
  · 机壳底色不写死：由 LIB.set_machine_body(mid, BODY.BODY_COLORS[mid][0]) 派生，
    用 palette token（body/edge/dark/bodyLo/frameLo/brass）作画。
接口：DESIGNS[mid] = {"desc", "front", "side", "top", "back", "bottom"}，
      可直接并入 工具/console_designs/，由 LIB.render_face(design, face, "clean", mid=mid) 复用。
"""
import math

from console_term_lib import *

# 本组功能字面色（全部 ≤238，避免 clamp 后撞色）
FILM = "#9fe3ec"        # 透明防尘膜带的浅青高光
DIE = "#3f6f9c"         # 蓝灰硅晶粒


# ── 本模块小工具 ──────────────────────────────────────────────────────────────
def _shell(c):
    """平涂搪瓷机壳：body 底 + 1px edge 描边（无做旧、无拉丝噪点）。"""
    c.fill("body")
    c.frame(0, 0, 15, 15, "edge")


def _win(c, x0, y0, x1, y1, rim="brass", cavity="dark"):
    """1px 外框 + 整块内腔的观察窗；返回内区可绘制范围 (x0+1, y0+1, x1-1, y1-1)。"""
    c.frame(x0, y0, x1, y1, rim)
    c.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, cavity)
    return (x0 + 1, y0 + 1, x1 - 1, y1 - 1)


def _disc(c, cx, cy, r, color):
    """实心圆盘（像素中心距 ≤ r 着色）。"""
    for y in range(16):
        for x in range(16):
            if math.hypot(x - cx, y - cy) <= r:
                c.px(x, y, color)


def _gauge5(c, x, y, needle, pos="ur"):
    """5×5 方表：黄铜框 1px + 暗面 3×3 + 2×2 指针块（ur=右上偏转 / ll=左下偏转）。"""
    c.rect(x, y, x + 4, y + 4, "brass")
    c.rect(x + 1, y + 1, x + 3, y + 3, "dark")
    if pos == "ur":
        c.rect(x + 2, y + 1, x + 3, y + 2, needle)
    else:
        c.rect(x + 1, y + 2, x + 2, y + 3, needle)


def _rigid_base(c):
    """底面通用起手：整面最暗的钢底（dark 填充 + edge 描边），随后只叠 frameLo 承重件。"""
    c.fill("dark")
    c.frame(0, 0, 15, 15, "edge")


# ═══════════════════════════════════════════════════════════════════════════
# 1. inspect_station 检测站
#    front 显微镜视野窗+良品率屏 / side 纵向数据电缆 / top 悬臂镜筒+载物台
#    back 整格水平大百叶 / bottom 工字钢滑轨底座
# ═══════════════════════════════════════════════════════════════════════════
def _inspect_front(c):
    _shell(c)
    # 左：显微镜视野窗 (1,1)-(10,9)，内区 x2..9 / y2..8（8×7）
    _win(c, 1, 1, 10, 9)
    # 晶圆管芯矩阵：3 列 × 2 行 2×2 管芯（暗绿）
    for bx in (2, 5, 8):
        c.rect(bx, 2, bx + 1, 3, GREEN_D)
        c.rect(bx, 5, bx + 1, 6, GREEN_D)
    # 右下缺陷管芯：亮红 2×2
    c.rect(8, 5, 9, 6, RED)
    # 亮绿十字准星（列间 x=7 / 行间 y=4）+ 底部扫描线
    c.hline(2, 9, 4, GREEN)
    c.vline(7, 2, 8, GREEN)
    c.hline(2, 9, 8, GREEN)
    # 右上：良品率统计屏 (11,1)-(14,7)，两柱上升条
    _win(c, 11, 1, 14, 7)
    c.rect(12, 4, 12, 6, GREEN)
    c.rect(13, 2, 13, 6, GREEN)
    # 右下：pass / fail 竖排灯（暗座 + 绿 / 红 2×2）
    c.rect(11, 8, 14, 14, "dark")
    c.rect(12, 9, 13, 10, GREEN)
    c.rect(12, 12, 13, 13, RED)
    # 底部黄铜铭牌（刻线用暗色短划）
    c.rect(2, 11, 9, 13, "brass")
    c.rect(3, 12, 4, 12, "dark")
    c.rect(6, 12, 7, 12, "dark")


def _inspect_side(c):
    _shell(c)
    # 两条 2px 暗色数据/相机电缆纵向贯穿 y1..14，铜接头与 frameLo 卡箍做节点
    c.rect(4, 3, 5, 14, "dark")
    c.rect(4, 1, 5, 2, "brass")          # 左上唯一小接头 2×2
    c.rect(3, 6, 6, 7, "frameLo")        # 卡箍
    c.rect(3, 11, 6, 12, "frameLo")
    c.rect(10, 1, 11, 14, "dark")
    c.rect(9, 6, 12, 7, "frameLo")
    c.rect(9, 11, 12, 12, "frameLo")


def _inspect_top(c):
    _shell(c)
    # 俯视显微镜大悬臂：Γ 形铜臂（顶横梁 10×3 + 左立柱 3×9）+ 右端 3×3 暗色物镜块
    c.rect(3, 2, 5, 10, "brass")
    c.rect(3, 1, 12, 3, "brass")
    c.rect(10, 4, 12, 6, "dark")
    # 下方大载物台（frameLo 12×3）+ 晶圆夹槽（暗 4×1）
    c.rect(2, 11, 13, 13, "frameLo")
    c.rect(6, 12, 9, 12, "dark")


def _inspect_back(c):
    _shell(c)
    # 整格水平大百叶：暗底 14×12 + 四条内缩 2px bodyLo 叶板（无表无窗无发光）
    c.rect(1, 2, 14, 13, "dark")
    for sy in (3, 6, 9, 12):
        c.rect(2, sy, 13, sy + 1, "bodyLo")


def _inspect_bottom(c):
    _rigid_base(c)
    # 工字钢滑轨底座：两条纵向 3px 主梁 + 中央 4px 横梁（frameLo）
    c.rect(2, 1, 4, 14, "frameLo")
    c.rect(11, 1, 13, 14, "frameLo")
    c.rect(4, 6, 11, 9, "frameLo")


# ═══════════════════════════════════════════════════════════════════════════
# 2. mask_writer 电子束直写站
#    front 电子束柱窗+束流表 / side 纵向高低压母排 / top 高压变压器箱+三套管
#    back 双开检修门 / bottom 两道横向承重梁+锚栓孔
# ═══════════════════════════════════════════════════════════════════════════
def _mw_front(c):
    _shell(c)
    # 左：电子束柱窗 (1,1)-(10,11)，内区 x2..9 / y2..10
    _win(c, 1, 1, 10, 11)
    # 电子枪发射头（铜 4×2）
    c.rect(4, 2, 7, 3, "brass")
    # 掩模方格：3 块 2×2 金版
    for bx in (2, 5, 8):
        c.rect(bx, 9, bx + 1, 10, GOLD)
    # 两道铜聚焦光阑（横贯窗内）
    c.hline(2, 9, 5, "brass")
    c.hline(2, 9, 7, "brass")
    # 2px 粗竖直束流（青白）从枪尖打到中格金版
    c.rect(5, 4, 6, 8, ARC)
    # 右：束流表（铜圈 / 暗面 / 琥珀指针）
    c.big_dial(12, 4, 2.5, 35, rim="brass", face="dark", needle=AMBER)
    # 右：高压警示牌（琥珀 / 暗 2px 粗条）
    c.rect(11, 8, 14, 13, "dark")
    c.rect(11, 8, 14, 9, AMBER)
    c.rect(11, 12, 14, 13, AMBER)
    # 下：束流强度粗条（暗槽 + 青白填充）
    c.simple_bar(1, 12, 10, 14, 0.62, ARC, back_c="dark", border_c="edge")


def _mw_side(c):
    _shell(c)
    # 两条 3px 纵向母排贯穿上下：左黄铜高压排 / 右暗色接地排
    c.rect(3, 1, 5, 14, "brass")
    c.rect(10, 1, 12, 14, "dark")
    # 每根母排两道 frameLo 绝缘卡箍（4 块 5×2；body/edge/brass/dark/frameLo = 5 色）
    for (cx0, cy0) in ((2, 4), (9, 4), (2, 10), (9, 10)):
        c.rect(cx0, cy0, cx0 + 4, cy0 + 1, "frameLo")


def _mw_top(c):
    _shell(c)
    # 俯视高压变压器箱：frameLo 底托 10×6 + 黄铜箱体 8×4 + 中央 6×2 暗色散热槽
    c.rect(3, 8, 12, 13, "frameLo")
    c.rect(4, 9, 11, 12, "brass")
    c.rect(5, 10, 10, 11, "dark")
    # 三根 2px 宽黄铜高压套管（y5..7，坐在底托上）+ 2×2 暗色均压帽（y3..4）
    for bx in (4, 7, 10):
        c.rect(bx, 5, bx + 1, 7, "brass")
        c.rect(bx, 3, bx + 1, 4, "dark")


def _mw_back(c):
    _shell(c)
    # 双开检修门：暗门框 12×13（占 61%）+ 两扇 4×11 bodyLo 门板 + 2px 暗门缝
    c.rect(2, 1, 13, 13, "dark")
    c.rect(3, 2, 6, 12, "bodyLo")
    c.rect(9, 2, 12, 12, "bodyLo")
    # frameLo 铰链 2×2（每扇上下各一）+ 门板近门缝处 1×4 暗色拉手槽
    for (hx, hy) in ((2, 4), (2, 9), (12, 4), (12, 9)):
        c.rect(hx, hy, hx + 1, hy + 1, "frameLo")
    c.rect(6, 6, 6, 9, "dark")
    c.rect(9, 6, 9, 9, "dark")


def _mw_bottom(c):
    _rigid_base(c)
    # 两根横向 3px 承重梁（frameLo，贯穿 x1..14）+ 四个 2×2 暗色锚栓孔
    c.rect(1, 3, 14, 5, "frameLo")
    c.rect(1, 10, 14, 12, "frameLo")
    for (bx, by) in ((3, 4), (11, 4), (3, 11), (11, 11)):
        c.rect(bx, by, bx + 1, by + 1, "dark")


# ═══════════════════════════════════════════════════════════════════════════
# 3. sputter_station 溅射镀膜站
#    front 圆形靶窗+双真空表 / side 直立氩气钢瓶+纵向真空立管 / top 三靶转塔
#    back 整片竖向散热鳍 / bottom 四角机脚+中央泵底板
# ═══════════════════════════════════════════════════════════════════════════
def _sp_front(c):
    _shell(c)
    # 左：圆形靶材观察窗（铜外环 / 紫色辉光环 / 中央铜靶盘 3×3）
    _disc(c, 5, 6, 4.6, "brass")
    _disc(c, 5, 6, 3.0, VIOLET)
    _disc(c, 5, 6, 1.5, "brass")
    # 右上 / 右下：两只 5×5 方真空表（铜框 + 暗面 + 琥珀 / 青 2×2 指针）
    _gauge5(c, 10, 1, AMBER, "ur")
    _gauge5(c, 10, 7, CYAN, "ll")
    # 左下：氩气流量粗条（暗槽 + 青填充）
    c.simple_bar(1, 12, 9, 14, 0.7, CYAN, back_c="dark", border_c="edge")
    # 右下：黄铜铭牌（暗刻线）
    c.rect(10, 12, 14, 14, "brass")
    c.rect(11, 13, 12, 13, "dark")


def _sp_side(c):
    _shell(c)
    # 左：直立氩气钢瓶（暗瓶体 4×10 + 铜阀帽/瓶颈/箍带）
    c.rect(3, 1, 6, 2, "brass")       # 阀帽 4×2
    c.rect(4, 3, 5, 3, "brass")       # 瓶颈 2×1
    c.rect(3, 4, 6, 13, "dark")       # 瓶体 4×10
    c.rect(3, 8, 6, 9, "brass")       # 瓶箍带 4×2
    # 右：2px 纵向暗色真空立管（y1..14）+ 两道 frameLo 管卡（4×2）
    c.rect(10, 1, 11, 14, "dark")
    c.rect(9, 5, 12, 6, "frameLo")
    c.rect(9, 10, 12, 11, "frameLo")


def _sp_top(c):
    _shell(c)
    # 大俯视三靶转塔：暗色方形钢盘 10×10（暗底盘大块，无外铜环/无表盘）
    c.rect(3, 3, 12, 12, "dark")
    # 三只大靶盘（r=2.2，5×5 圆盘）：上黄铜靶 / 左下介质紫靶 / 右下黄铜靶
    _disc(c, 7, 5, 2.2, "brass")
    _disc(c, 5, 10, 2.2, VIOLET)
    _disc(c, 10, 10, 2.2, "brass")
    # 右侧 2×2 铜分度拨块（非对称转塔指示）
    c.rect(12, 5, 13, 6, "brass")


def _sp_back(c):
    _shell(c)
    # 整片竖向散热鳍：暗底 14×12 + 四条内缩 2px bodyLo 竖鳍（无表无窗无发光）
    c.rect(1, 2, 14, 13, "dark")
    for fx in (2, 5, 8, 11):
        c.rect(fx, 3, fx + 1, 12, "bodyLo")


def _sp_bottom(c):
    _rigid_base(c)
    # 四角 3×3 机脚 + 中央 6×6 泵底板 + 2×2 暗放油孔（frameLo）
    for (fx, fy) in ((1, 1), (12, 1), (1, 12), (12, 12)):
        c.rect(fx, fy, fx + 2, fy + 2, "frameLo")
    c.rect(5, 5, 10, 10, "frameLo")
    c.rect(7, 7, 8, 8, "dark")


# ═══════════════════════════════════════════════════════════════════════════
# 4. pellicle_station 贴膜站
#    front 双滚轮贴膜窗+张力表 / side 纵向膜带+导膜立轨 / top 双膜卷+张紧臂
#    back 大单扇检修门 / bottom 托盘外框+三条纵板
# ═══════════════════════════════════════════════════════════════════════════
def _pe_front(c):
    _shell(c)
    # 贴膜窗 (1,1)-(14,9)：亮钢主框 + 暗腔，内区 x2..13 / y2..8（黄铜滚轮不与钢框粘连）
    _win(c, 1, 1, 14, 9, rim=STEEL_M)
    # 内区自上而下：暗缝 y2 / 上滚轮 y3-4 / 透明膜带 y5-6 / 下滚轮 y7-8
    c.rect(2, 3, 13, 4, "brass")
    c.rect(2, 5, 13, 6, FILM)
    c.rect(2, 7, 13, 8, "brass")
    # 左下：5×5 方张力表（铜框 + 暗面 + 琥珀 2×2 指针）
    _gauge5(c, 2, 10, AMBER, "ur")
    # 右下：膜带张力粗条（边色框 + 暗槽 + 浅青填充 4×2）
    c.simple_bar(8, 11, 14, 14, 0.7, FILM, back_c="dark", border_c="edge")


def _pe_side(c):
    _shell(c)
    # 中央 2px 纵向膜带（浅青，y1..14）+ 右侧 1px 深青阴影条
    c.rect(7, 1, 8, 14, FILM)
    c.rect(9, 1, 9, 14, CYAN_D)
    # 两侧 2px 纵向暗色导膜立轨
    c.rect(3, 1, 4, 14, "dark")
    c.rect(11, 1, 12, 14, "dark")


def _pe_top(c):
    _shell(c)
    # 左：大供膜卷（6×6 浅青实心圆 + 2×2 暗轴，圆心 4.5,5.5）
    _disc(c, 4.5, 5.5, 3.5, FILM)
    c.rect(4, 5, 5, 6, "dark")
    # 右：小卷取卷（4×4 浅青 + 2×2 铜轴，圆心 11.5,6.5）
    _disc(c, 11.5, 6.5, 2.5, FILM)
    c.rect(11, 6, 12, 7, "brass")
    # 膜带：两卷间 4×2 + 向下 2×4 引至张紧臂
    c.rect(7, 5, 10, 6, FILM)
    c.rect(7, 7, 8, 10, FILM)
    # 黄铜张紧臂 7×2（带 2×2 暗色支点）横在底部
    c.rect(8, 11, 14, 12, "brass")
    c.rect(12, 11, 13, 12, "dark")


def _pe_back(c):
    _shell(c)
    # 大单扇检修门：暗门框 12×13（占 61%）+ 10×11 bodyLo 门板
    c.rect(2, 1, 13, 13, "dark")
    c.rect(3, 2, 12, 12, "bodyLo")
    # 左侧上下两块 2×2 frameLo 铰链 + 右侧 2×4 暗拉手槽 + 下缘 6×1 暗通风缝
    c.rect(2, 3, 3, 4, "frameLo")
    c.rect(2, 9, 3, 10, "frameLo")
    c.rect(10, 6, 11, 9, "dark")
    c.rect(4, 11, 9, 11, "dark")


def _pe_bottom(c):
    _rigid_base(c)
    # 托盘底架：2px frameLo 外框 + 三条 2px 纵板（tray / pallet 剪影）
    c.rect(1, 1, 14, 2, "frameLo")
    c.rect(1, 13, 14, 14, "frameLo")
    c.rect(1, 1, 2, 14, "frameLo")
    c.rect(13, 1, 14, 14, "frameLo")
    for bx in (4, 7, 10):
        c.rect(bx, 3, bx + 1, 12, "frameLo")


# ═══════════════════════════════════════════════════════════════════════════
# 5. die_attacher 贴片机
#    front 吸嘴取放臂+对准屏 / side 纵向拖链柱+真空管 / top XY 龙门
#    back 大百叶+抽拉检修抽屉 / bottom 承重十字底梁
# ═══════════════════════════════════════════════════════════════════════════
def _da_front(c):
    _shell(c)
    # 左：取放臂窗 (1,1)-(9,11)，内区 x2..8 / y2..10
    _win(c, 1, 1, 9, 11)
    # 龙门滑座（铜 5×2）→ 取放臂 2×1 → 吸嘴头 3×2 → 晶粒 2×2 → 引线框架 2px 金条
    c.rect(3, 2, 7, 3, "brass")
    c.rect(5, 4, 6, 4, "brass")
    c.rect(4, 5, 6, 6, "brass")
    c.rect(5, 7, 6, 8, DIE)
    c.rect(2, 9, 8, 10, GOLD)
    # 右上：对准十字屏 (10,1)-(14,7)，内区 x11..13 / y2..6
    _win(c, 10, 1, 14, 7)
    c.hline(11, 13, 4, GREEN)
    c.vline(12, 2, 6, GREEN)
    # 右下：真空就绪灯（暗座 4×4 + 绿 2×2）
    c.rect(11, 9, 14, 12, "dark")
    c.rect(12, 10, 13, 11, GREEN)
    # 左下：料盘条（边色框 + 暗槽 + 金填充 4×1）
    c.simple_bar(1, 12, 9, 14, 0.6, GOLD, back_c="dark", border_c="edge")


def _da_side(c):
    _shell(c)
    # 中：4px 纵向暗色拖链柱（x5..8，y1..14）+ 四节 2×2 铜链节销
    c.rect(5, 1, 8, 14, "dark")
    for py in (2, 5, 8, 11):
        c.rect(6, py, 7, py + 1, "brass")
    # 右：2px 纵向铜真空管（y1..14）+ 一道 4×2 frameLo 管卡
    c.rect(11, 1, 12, 14, "brass")
    c.rect(10, 7, 13, 8, "frameLo")


def _da_top(c):
    _shell(c)
    # 大 XY 龙门：左右两条 3px 暗色 Y 导轨 + 四角 2×2 铜端座
    c.rect(2, 2, 4, 13, "dark")
    c.rect(11, 2, 13, 13, "dark")
    for (bx, by) in ((2, 2), (2, 12), (11, 2), (11, 12)):
        c.rect(bx, by, bx + 1, by + 1, "brass")
    # 3px 机架色 X 横梁（x3..12）+ 铜贴装头滑车 4×5 + 暗吸嘴口 2×2 + 下伸 2×2 铜吸嘴
    c.rect(3, 6, 12, 8, "frameLo")
    c.rect(6, 5, 9, 9, "brass")
    c.rect(7, 7, 8, 8, "dark")
    c.rect(7, 10, 8, 11, "brass")


def _da_back(c):
    _shell(c)
    # 上：大百叶散热窗（暗底 12×8 + 两条内缩 2px bodyLo 叶板）
    c.rect(2, 1, 13, 8, "dark")
    c.rect(3, 2, 12, 3, "bodyLo")
    c.rect(3, 5, 12, 6, "bodyLo")
    # 下：抽拉式检修抽屉（暗框 12×5 + bodyLo 面板 10×3 + 中央 4×1 暗拉手槽）
    c.rect(2, 10, 13, 14, "dark")
    c.rect(3, 11, 12, 13, "bodyLo")
    c.rect(6, 12, 9, 12, "dark")


def _da_bottom(c):
    _rigid_base(c)
    # 承重十字底梁（frameLo 4px 宽）+ 中央 2×2 暗孔
    c.rect(6, 1, 9, 14, "frameLo")
    c.rect(1, 6, 14, 9, "frameLo")
    c.rect(7, 7, 8, 8, "dark")


# ═══════════════════════════════════════════════════════════════════════════
# 导出：DESIGNS[mid] = desc + 5 个绘制函数
# ═══════════════════════════════════════════════════════════════════════════
DESIGNS = {
    "inspect_station": {
        "desc": "显微镜逐片检查晶圆图形缺陷并统计良品率。",
        "front": _inspect_front,
        "side": _inspect_side,
        "top": _inspect_top,
        "back": _inspect_back,
        "bottom": _inspect_bottom,
    },
    "mask_writer": {
        "desc": "聚焦电子束直写光刻掩模版。",
        "front": _mw_front,
        "side": _mw_side,
        "top": _mw_top,
        "back": _mw_back,
        "bottom": _mw_bottom,
    },
    "sputter_station": {
        "desc": "氩离子轰击靶材，把金属/介质薄膜溅射沉积到晶圆。",
        "front": _sp_front,
        "side": _sp_side,
        "top": _sp_top,
        "back": _sp_back,
        "bottom": _sp_bottom,
    },
    "pellicle_station": {
        "desc": "把透明防尘膜张紧贴到掩模版表面。",
        "front": _pe_front,
        "side": _pe_side,
        "top": _pe_top,
        "back": _pe_back,
        "bottom": _pe_bottom,
    },
    "die_attacher": {
        "desc": "真空吸嘴从晶圆拾取晶粒并贴装到引线框架。",
        "front": _da_front,
        "side": _da_side,
        "top": _da_top,
        "back": _da_back,
        "bottom": _da_bottom,
    },
}
