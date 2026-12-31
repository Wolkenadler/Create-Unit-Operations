# -*- coding: utf-8 -*-
"""power_connectors —— 高压电力连接器 hv_connector / 特高压电力连接器 uhv_connector
设计预览（2026-12-29 · 第 4 版：表面贴装小接线柱 · 仿创想附加小连接器尺寸）专属特殊件。

  ★ 第 4 版（用户实机反馈：「接线柱太大了，就要创想附加的小接线柱」）★
  - 两件都改成**表面贴装的小接线柱**：底座 4×2 / 6×2、柱身 2×2 / 4×4、顶帽 4×1 / 6×1、
    接线耳 2×2 / 4×2（px），总高 7 / 9 px —— 与 Create Addition 小连接器
    （Outer (6,0,6)-(10,2,10) + Core (7,1,7)-(9,5,9) + OuterCap (6,3,6)-(10,4,10)，高 5 px）同一量级。
  - 方块带 6 向 FACING（= 被贴宿主方块的那一面，= 点击面反向，照 CA SmallConnectorBlock）：
    下面 parts.py 的盒表是**本地基形（柱身朝上 +Y = facing=down，贴在方块顶面）**；
    blockstate 用 x / y 旋转适配 6 向（与 gen_v5 朝向不同 —— 这里是 6 向旋转）。
  - 贴图按本地基形手绘：四个侧面同图且左右镜像对称；顶 / 底绕本地中心 90° 旋转不变
    ⇒ 模型本地绕柱轴（Y）四重对称；旋转到 6 向之后外观一致。
  - 审计口径：顶 / 侧 / 底 三类两两互不雷同（含 dihedral）；四侧允许四向同图等价。

  hv_connector  高压电力连接器 High-Voltage Power Connector（额定 16,384 FE/t · 4 盒 · 高 7 px）
    造型：暖瓷绝缘子小柱（4×2 底座法兰 + 2×2 瓷柱）+ 紫铜顶帽（4×1）+ 紫铜接线耳（2×2，顶面 y=7 引线）。
    盒表：
      (6,0,6)-(10,2,10)   暖瓷底座法兰（4×2×4）
      (7,2,7)-(9,4,9)     暖瓷柱身（2×2×2）
      (6,4,6)-(10,5,10)   紫铜顶帽（4×1×4）
      (7,5,7)-(9,7,9)     紫铜接线耳（2×2×2；顶面 y=7 = 导线锚点）
  uhv_connector 特高压电力连接器 Ultra-High-Voltage Power Connector（额定 65,536 FE/t · 5 盒 · 高 9 px）
    造型：稍粗 / 更高的金铜色小柱 —— 银灰钢底座法兰（6×2）+ 4×4 暖瓷柱身 + 琥珀识别环（6×1）+
    紫铜 / 金顶帽（6×1）+ 紫铜 / 金接线耳（4×2，顶面 y=9 引线）。
    盒表：
      (5,0,5)-(11,2,11)   银灰钢底座法兰（6×2×6）
      (6,2,6)-(10,6,10)   暖瓷柱身（4×4×4）
      (5,3,5)-(11,4,11)   琥珀识别环（6×1×6，y3..4）
      (5,6,5)-(11,7,11)   紫铜 / 金顶帽（6×1×6）
      (6,7,6)-(10,9,10)   紫铜 / 金接线耳（4×2×4；顶面 y=9 = 导线锚点）

贴图约定（与 fuel_cell_plant 的 parts.py 相同）：每面 16×16 手绘字符画，按绝对坐标投影
（render.py `_face_uv_rect`：侧面上行 = y 大，列按朝向镜像；顶面 (x,z)；底面 (x,16-z)）。
每面 3–7 色、无孤立像素（4 邻）、maxch ≤ 238。
色板（模组 v5）：钢 steel（s/S/x）/ 暖瓷 porcelain（Q/P/p）/ 紫铜 copper（V/C/c）/ 琥珀 A。
背景格统一填钢色 s（盒子投影之外的字符不会被采样到）。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_shared"))
import kit  # noqa: E402,F401  (与 render.py 同一目录导入约定)

# ── 字符 → 颜色（v5 色板）────────────────────────────────────────────────────
HEX = {
    # 镀锌钢 (v5 steel)
    "k": "#4f544b", "x": "#5c6158", "s": "#8f9488", "S": "#a3a89b", "H": "#b2b6a8",
    # 暖瓷 (v5 porcelain)
    "p": "#9f947b", "P": "#d3c8aa", "Q": "#e7dcbd",
    # 紫铜 (v5 copper)
    "b": "#3e1f0d", "c": "#733d1e", "C": "#cf8353", "V": "#e6a87a",
    # 琥珀（警示 / 识别环）
    "A": "#d9a441", "a": "#8a6420",
}


def mk(rows):
    """字符画 → 16×16 hex 网格（行数 / 行长当场 assert）。"""
    assert len(rows) == 16, ("rows", len(rows))
    out = []
    for i, row in enumerate(rows):
        assert len(row) == 16, ("row %d len %d != 16: %r" % (i, len(row), row))
        assert all(ch in HEX for ch in row), ("bad char row %d: %r" % (i, row))
        out.append([HEX[ch] for ch in row])
    return out


def _rows(*spec):
    """(行号, 整行) 列表 → 16 行背景 s + 指定行。"""
    g = ["s" * 16] * 16
    for r, text in spec:
        assert len(text) == 16, (r, len(text), text)
        g[r] = text
    return g


# ═══════════════════════════════════════════════════════════════════════════
# 高压电力连接器 hv_connector —— 本地基形（柱身朝上 = facing=down，贴方块顶面）
# ═══════════════════════════════════════════════════════════════════════════
# 侧面（四向同图 · 左右镜像对称；行 = 16 - y，cols = 16 - x / 16 - z 等）：
#   r9  (y6..7) 接线耳顶 VV (cols 7..8)      r10 (y5..6) 接线耳下 CC
#   r11 (y4..5) 紫铜顶帽 CCCC (cols 6..9)     r12 (y3..4) 瓷柱 QQ (cols 7..8)
#   r13 (y2..3) 瓷柱 PP                      r14 (y1..2) 底座法兰 PQQP (cols 6..9)
#   r15 (y0..1) 底座下缘 PppP
_HV_SIDE = _rows(
    (9, "sssssssVVsssssss"),
    (10, "sssssssCCsssssss"),
    (11, "ssssssCCCCssssss"),
    (12, "sssssssQQsssssss"),
    (13, "sssssssPPsssssss"),
    (14, "ssssssPQQPssssss"),
    (15, "ssssssPppPssssss"),
)

# 顶面（cols = x, rows = z；绕中心 90° 旋转不变）：
#   外圈瓷环 Q（cols5..10 rows5..10 边框）+ 铜帽环 C（cols6..9 rows6..9 边框）+ 接线耳顶 V 2×2（cols7..8 rows7..8）
_HV_UP = _rows(
    (5, "sssssQQQQQQsssss"),
    (6, "sssssQCCCCQsssss"),
    (7, "sssssQCVVCQsssss"),
    (8, "sssssQCVVCQsssss"),
    (9, "sssssQCCCCQsssss"),
    (10, "sssssQQQQQQsssss"),
)

# 底面（cols = x, rows = 16 - z；绕中心 90° 旋转不变）：
#   钢底环 S（cols5..10 rows5..10 边框）+ 铜接触环 C（cols6..9 rows6..9 边框）+ 中心暗铜 c 2×2
_HV_DOWN = _rows(
    (5, "sssssSSSSSSsssss"),
    (6, "sssssSCCCCSsssss"),
    (7, "sssssSCccCSsssss"),
    (8, "sssssSCccCSsssss"),
    (9, "sssssSCCCCSsssss"),
    (10, "sssssSSSSSSsssss"),
)


def _tex_hv(_fin=None):
    return {
        "north": mk(_HV_SIDE),
        "east": mk(_HV_SIDE),
        "south": mk(_HV_SIDE),
        "west": mk(_HV_SIDE),
        "up": mk(_HV_UP),
        "down": mk(_HV_DOWN),
    }


# ═══════════════════════════════════════════════════════════════════════════
# 特高压电力连接器 uhv_connector —— 本地基形（柱身朝上 = facing=down）
# ═══════════════════════════════════════════════════════════════════════════
# 侧面（四向同图 · 左右镜像对称；行 = 16 - y）：
#   r7  (y8..9) 接线耳顶 CVVC (cols 6..9)    r8  (y7..8) 接线耳下 CCCC
#   r9  (y6..7) 金 / 铜顶帽 VVCCVV (cols 5..10)
#   r10 (y5..6) 瓷柱 QPPQ (cols 6..9)        r11 (y4..5) 瓷柱 QPPQ
#   r12 (y3..4) 琥珀识别环 AAAAAA (cols 5..10)
#   r13 (y2..3) 瓷柱 QPPQ                    r14 (y1..2) 银灰钢底座 PQQQQP (cols 5..10)
#   r15 (y0..1) 底座下缘 PppppP
_UHV_SIDE = _rows(
    (7, "ssssssCVVCssssss"),
    (8, "ssssssCCCCssssss"),
    (9, "sssssVVCCVVsssss"),
    (10, "ssssssQPPQssssss"),
    (11, "ssssssQPPQssssss"),
    (12, "sssssAAAAAAsssss"),
    (13, "ssssssQPPQssssss"),
    (14, "sssssPQQQQPsssss"),
    (15, "sssssPppppPsssss"),
)

# 顶面（cols = x, rows = z；绕中心 90° 旋转不变）：
#   琥珀环 A（cols5..10 rows5..10 边框）+ 铜帽环 C（cols6..9 rows6..9 边框）+ 接线耳顶 V 2×2（cols7..8 rows7..8）
_UHV_UP = _rows(
    (5, "sssssAAAAAAsssss"),
    (6, "sssssACCCCAsssss"),
    (7, "sssssACVVCAsssss"),
    (8, "sssssACVVCAsssss"),
    (9, "sssssACCCCAsssss"),
    (10, "sssssAAAAAAsssss"),
)

# 底面（cols = x, rows = 16 - z；绕中心 90° 旋转不变）：
#   钢底环 S（cols5..10 rows5..10 边框）+ 铜接触环 C（cols6..9 rows6..9 边框）+ 中心亮铜 V 2×2
_UHV_DOWN = _rows(
    (5, "sssssSSSSSSsssss"),
    (6, "sssssSCCCCSsssss"),
    (7, "sssssSCVVCSsssss"),
    (8, "sssssSCVVCSsssss"),
    (9, "sssssSCCCCSsssss"),
    (10, "sssssSSSSSSsssss"),
)


def _tex_uhv(_fin=None):
    return {
        "north": mk(_UHV_SIDE),
        "east": mk(_UHV_SIDE),
        "south": mk(_UHV_SIDE),
        "west": mk(_UHV_SIDE),
        "up": mk(_UHV_UP),
        "down": mk(_UHV_DOWN),
    }


# ═══════════════════════════════════════════════════════════════════════════
# SPECIAL 表（render.py load_special 读取）
#   facing 字段保留 "none"（本套件渲染按本地基形：柱身朝上 = facing=down）；
#   6 向朝向由实装 blockstate 的 x / y 旋转提供（见 gen_power_connector_assets.py）。
# ═══════════════════════════════════════════════════════════════════════════
SPECIAL = [
    dict(pid="hv_connector", token="hv", zh="高压电力连接器", en="High-Voltage Power Connector",
         facing="none", conn={}, border_pal="steel",
         boxes=[(6, 0, 6, 10, 2, 10), (7, 2, 7, 9, 4, 9), (6, 4, 6, 10, 5, 10), (7, 5, 7, 9, 7, 9)],
         desc="高压小接线柱（仿 CA 小连接器尺寸）：暖瓷底座法兰 4×2 + 暖瓷柱身 2×2 + 紫铜顶帽 4×1 + 紫铜接线耳 2×2（顶面 y=7）。",
         tex=_tex_hv),
    dict(pid="uhv_connector", token="uhv", zh="特高压电力连接器", en="Ultra-High-Voltage Power Connector",
         facing="none", conn={}, border_pal="steel",
         boxes=[(5, 0, 5, 11, 2, 11), (6, 2, 6, 10, 6, 10), (5, 3, 5, 11, 4, 11),
                (5, 6, 5, 11, 7, 11), (6, 7, 6, 10, 9, 10)],
         desc="特高压小接线柱（稍粗 / 高）：银灰钢底座法兰 6×2 + 暖瓷柱身 4×4 + 琥珀识别环 6×1 + 紫铜/金顶帽 6×1 + 紫铜/金接线耳 4×2（顶面 y=9）。",
         tex=_tex_uhv),
]

if __name__ == "__main__":
    for p in SPECIAL:
        r = p["tex"](None)
        for f, gg in r.items():
            cols = {c for row in gg for c in row}
            print("%s/%s: colors=%d" % (p["pid"], f, len(cols)))
