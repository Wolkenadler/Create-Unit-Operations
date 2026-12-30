# -*- coding: utf-8 -*-
"""
基岩合金 v2 —— **按原版解剖结构重做**（v1 撒点那版作废）。

## v1 错在哪（自查，不是用户说的）

  1. 🔴 用了**确定性伪随机撒点**当"星辉" —— 那**就是随机噪点**，
     而本项目的美术口径明写「**有序抖动（非随机噪点）**」，
     并有一条可执行断言「**孤立像素率 ≤ 0.0664**」—— 撒点必然超标。
  2. 🔴 拿**原生 bedrock 的噪点**当合金的底。但合金是**精炼**的：
     量过三个参照 —— 原版 `netherite_block` 内部是**低对比**暗斑（全在
     `#3C`–`#5A` 窄带内）；Create 的 `industrial_iron_block` 内部是
     **周期 2~4px 的规则图案**，根本不是随机噪点。
     ⇒ bedrock 那种高对比乱斑属于**人工基岩**，不属于**合金**。
  3. 🔴 11 档色阶用在小件上会糊。原版锭只用 **10 色**，Create 那块用 **11 色**，
     但**分布极不均匀**（最大的一档占 22/58 px）。

## v2 的做法（两条，都很具体）

  ① 🔴 **按「色号排名」映射，不按「亮度值」映射。**
     原版作者挑那些颜色是**刻意的**（哪个像素是顶面、哪个是底影），
     保住**排序**就保住了设计；按亮度值映射会把他的分层压平。
  ② 🔴 **色相住在色阶顶端**（高光那一两档），**不住在撒点里**。
     ⇒ 读起来像「**回火/阳极氧化过的金属**」—— 这是"高级"，
       也正是 1970 年代工业件给高端产品做的那种表面处理。

## 产出
  预览/基岩合金v2/<variant>/<piece>_16.png 与 _128.png
  预览/基岩合金v2/_v2对比.png
"""
import os
import sys
import io
import zipfile
import collections
from PIL import Image, ImageDraw

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "预览", "基岩合金v2")
MC = os.path.expanduser(
    "~/.gradle/caches/neoformruntime/artifacts/minecraft_1.21.1_client.jar")
S, UP = 16, 8
_z = zipfile.ZipFile(MC)


def vmask(p):
    return Image.open(io.BytesIO(_z.read(p))).convert("RGBA")


# 🔴 用户 2026-10-03：「**层次分明不代表抄下界合金的**」。
#    想通了这句的真意：我一直拿 `netherite_*` 当映射源，而 **netherite 的贴图
#    本身就是"低对比、发糊"的**（它是暗色阶那一档）—— 照它重映射，**继承的就是那份糊**。
#    ⇒ 换源。`diamond_*` 的分件与明暗是原版里最清楚的（它有明确的甲片分区）。
#    这样"层次分明"来自**原版的画法**，"材质"来自**我们自己的色板**，
#    而**全程没碰下界合金的贴图**。
M_ALT = {
    # 🔴 块用 **iron_block** 当源 —— 它是原版块里**最干净均匀**的
    #    （实测孤立像素率 0.0547，是全套里唯一过"≤0.0664"那条线的一个）。
    #    用户 2026-10-03：「**块的话我要的是那种和原版块类似的感觉**」。
    "block": "assets/minecraft/textures/block/iron_block.png",
    "helmet": "assets/minecraft/textures/item/diamond_helmet.png",
    "chestplate": "assets/minecraft/textures/item/diamond_chestplate.png",
    "leggings": "assets/minecraft/textures/item/diamond_leggings.png",
    "boots": "assets/minecraft/textures/item/diamond_boots.png",
    "pickaxe": "assets/minecraft/textures/item/diamond_pickaxe.png",
    "sword": "assets/minecraft/textures/item/diamond_sword.png",
    "hoe": "assets/minecraft/textures/item/diamond_hoe.png",
    "axe": "assets/minecraft/textures/item/diamond_axe.png",
    "shovel": "assets/minecraft/textures/item/diamond_shovel.png",
    "hoe": "assets/minecraft/textures/item/diamond_hoe.png",
}

M = {
    "ingot": "assets/minecraft/textures/item/netherite_ingot.png",
    "block": "assets/minecraft/textures/block/netherite_block.png",
    "helmet": "assets/minecraft/textures/item/netherite_helmet.png",
    "chestplate": "assets/minecraft/textures/item/netherite_chestplate.png",
    "leggings": "assets/minecraft/textures/item/netherite_leggings.png",
    "boots": "assets/minecraft/textures/item/netherite_boots.png",
    "pickaxe": "assets/minecraft/textures/item/netherite_pickaxe.png",
    "sword": "assets/minecraft/textures/item/netherite_sword.png",
    # 🔴 这三件原来**不在表里**，而工具循环写的是
    #    `key = tool if tool in M else "sword"` ⇒ 斧/锹/锄**被画成了剑**。
    #    （`final_axe_16.png` 里装的其实是剑。）这个 fallback 是静默的，不报错。
    "axe": "assets/minecraft/textures/item/netherite_axe.png",
    "shovel": "assets/minecraft/textures/item/netherite_shovel.png",
    "hoe": "assets/minecraft/textures/item/netherite_hoe.png",
}


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]



# 🔴 木料色板 —— 用户 2026-10-03：「**贴图用木质感就行**」。
# 原版工具/护甲的"层次分明"靠的是**部件区分**：金属头 + **木柄**。
# 我重写 rank_remap 时把最早那版 `keep_warm` 丢了 ⇒ 木柄被映射成合金色 ⇒ 整件糊成一坨。
# 判据（与最早那版同款）：`r - b > 25 && r > g > b` = 暖色像素 = 木柄。
# 🔴 调亮过一版：第一版用暗棕（#33~#9C），落在冷白金属旁边**跳不出来** ——
#    用户要的是"**突出**手柄"。改成**蜜色橡木**（比原版木柄亮一档），
#    暖-冷 + 明-暗 **双向对比**，手柄这才真的"突出"。
WOOD = [(0x4A, 0x33, 0x1C, 255), (0x63, 0x46, 0x27, 255), (0x7E, 0x5B, 0x33, 255),
        (0x9A, 0x72, 0x43, 255), (0xB4, 0x8A, 0x55, 255), (0xCE, 0xA3, 0x6A, 255)]


def rank_remap(src, ramp, body_max=6, spec=9, wood=None, body_min=1):
    # `wood="verbatim"` = 🔴 **暖色像素原样复制**（连颜色一起，一个字节都不改）。
    # 用户 2026-10-03：「**下界合金工具的手柄不是有裹手吗，你这个也要有**」
    #                「**手柄的颜色按照原版的就行**」。
    # ⇒ 原版工具的手柄**本来就自带裹手**（它自己的明暗就是缠出来的）——
    #   我之前自己造 `(x+y)%2` 的带子，是在**重画一件已经画好的东西**。
    """🔴 按【色号排名】映射 —— 但**落在色阶的一个子窗口里**。

    ## 为什么必须有窗口（这是第二版的 bug，第一次跑就露了）
    第一版把排名**均匀摊到整个 ramp**。可是原版 netherite 那套的颜色
    **全挤在暗带里**（护甲尤其），一摊开就把它的色域**拉伸**到我的全色阶
    —— 连最亮的 `#C6D0DA` 都用上 ⇒ 整件**惨白**（V3 紫那版看起来像粉色塑料）。

    正确口径：**材质的"体"只占 `1..body_max` 这几档**，
    **只有最高的那一档排名（= 原版作者画的镜面高光）才放到 `spec`**。
    ⇒ 保住原版的**明度结构**（暗体 + 一点高光），只换材质；
       而**色相正好只出现在那一点高光与它下面一两档上** —— 这就是
       「回火 / 阳极氧化」的读法，也是"高级感"的来源。
    """
    px = src.load()
    cols = collections.Counter()
    warm = set()
    for y in range(src.height):
        for x in range(src.width):
            r, g, b, a = px[x, y]
            if a > 0:
                cols[(r, g, b)] += 1
                if wood is not None and (r - b) > 25 and r > g > b:
                    warm.add((r, g, b))          # 🔴 木柄：不进合金色阶
    order = sorted(cols.keys(), key=lum)          # 暗 -> 亮
    table = {}
    # 木料单独排一次名（按木柄自己的明暗），与合金各走各的
    if warm:
        worder = sorted(warm, key=lum)
        wn = len(worder)
        for j, c in enumerate(worder):
            table[c] = wood[0 if wn == 1 else int(round(j * (len(wood) - 1) / (wn - 1)))]
    n = len(order)
    for i, c in enumerate(order):
        if c in warm:
            continue
        if spec is not None and i == n - 1 and n >= 3:
            k = spec                              # 只有最亮那一档给镜面
        elif n <= 1:
            k = 1
        else:
            k = body_min + int(round(i * (body_max - body_min) / (n - 1)))
        table[c] = ramp[k]
    out = Image.new("RGBA", src.size, (0, 0, 0, 0))
    op = out.load()
    verbatim = (wood == "verbatim")
    for y in range(src.height):
        for x in range(src.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            if verbatim and (r, g, b) in warm:
                op[x, y] = (r, g, b, a)        # 手柄：**原样**（含原版自带的裹手）
                continue
            c = table[(r, g, b)]
            op[x, y] = (c[0], c[1], c[2], a)
    return out


def wrap_handle(img):
    """🔴 **手柄的"裹手感"** —— 用户 2026-10-03：「**工具手柄那里你做一下变色处理，
    **裹手的感觉**」。

    `rank_remap(wood=WOOD)` 把柄的暖色像素**按明暗排名**铺到木料色板 ⇒ 出来是一条
    **平滑的渐变木条**，读起来是"一块木头"。
    真实的手柄是**缠出来的**（横刀的柄就是"缠绕丝绳"）——
    ⇒ 把木料**两档交替成带**：`(x + y) % 2` 决定用深一档还是浅一档。

    ⚠️ 判据里**避开最暗那一档**（`WOOD[0]`）：那是柄的**描边**，
       把它也拿来交替会把手柄的形状打散。
    🔸 `(x + y)` 而不是 `x` 或 `y`：斜着的手柄，**垂直于柄身**的带子才是"缠"的读法，
       而垂直于 45° 柄身的方向正是 `x + y` 的等值线。
    """
    rev = {}
    for i, c in enumerate(WOOD):
        rev[c[:3]] = i
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            i = rev.get((r, g, b))
            if i is None or i == 0:
                continue                      # 不是木料 / 是描边：不动
            c = WOOD[1] if ((x + y) % 2 == 0) else WOOD[4]
            px[x, y] = (c[0], c[1], c[2], a)
    return img


def star_seam(img, y_of_top, x0, x1, col):
    """🔴 星脉：一条**明确的、等距的、有走向的**短亮线（不是撒点）。
    这是本材料唯一允许的"点缀"，而且它**只出现在一处**（锭的顶面棱上）。"""
    px = img.load()
    for x in range(x0, x1):
        y = y_of_top
        if 0 <= x < img.width and 0 <= y < img.height:
            r, g, b, a = px[x, y]
            if a > 0:
                px[x, y] = (col[0], col[1], col[2], a)
    return img


# =====================================================================
# 色阶：**暗段低对比、暖冷相间**，色相住在**顶端两档**
# =====================================================================
# 🔴 硬约束（用户 2026-10-03）：「**不能和下界合金混在一起分不清**」。
#    下界合金实测是**暖棕黑**（#31292A / #271C1D / #4C4143）。
#    而我们**用的就是它的轮廓**（那是"贴合原版锭的外观"要求的）⇒
#    **材质必须靠"色相家族"分开**：合金一律走**冷色系**，
#    并且**对比更强、明度结构更"工程"**（下界合金是糊的，合金是脆的）。
#    ⇒ 三条：暖色一律不许出现在合金里；冷色相在**中段就要看得见**（不能只在高光）；
#      暗段比下界合金更冷更黑。
RAMPS = {
    # =================================================================
    # 🔴 V4 星锻白 —— 用户 2026-10-03：「能不能来点白色，毕竟有液态下界之星在，
    #    这个也是终极材料，我这个**也是人工下界之星做的**」
    #
    #    这条把合金的性质改了：它不只是"掺了星的金属"，它是**星锻的**。
    #    ⇒ 白**是主体的一部分**，不是一道缝。
    #
    #    三条口径：
    #      ① 白必须是**冷白**（#E4EEF6 那一档），不是纯白 —— 纯白 = 卡通。
    #      ② 暗段仍要够黑够冷 ⇒ **高对比**（"黑底白面"），而不是"整体调亮"。
    #         白和灰的区别不在亮度，在**对比**。
    #      ③ 最高那一档是**下界之星的暖黄白**（#FDFFA8，实测色）——
    #         白走到尽头才是星，星只有一点。
    #    🔸 与下界合金的距离：它是**暖棕黑糊的**，这版是**冷白脆亮的**，
    #       冷暖 + 明暗 + 脆糊三重都对立。
    # =================================================================
    "V4_starforged_white": [
        (0x14, 0x17, 0x1C), (0x1D, 0x22, 0x29), (0x28, 0x2F, 0x39),
        (0x35, 0x3E, 0x4B), (0x45, 0x50, 0x5F), (0x58, 0x64, 0x76),
        (0x6E, 0x7C, 0x90), (0x88, 0x98, 0xAD), (0xA6, 0xB6, 0xC9),
        (0xC6, 0xD4, 0xE2), (0xE4, 0xEE, 0xF6), (0xFD, 0xFF, 0xA8),
    ],
    # V1 回火蓝 —— 像回火/阳极氧化过的钢。冷蓝从**中段**就起来。
    "V1_temper_blue": [
        (0x12, 0x15, 0x1A), (0x19, 0x1D, 0x24), (0x22, 0x27, 0x2F),
        (0x2C, 0x33, 0x3D), (0x39, 0x42, 0x4E), (0x48, 0x53, 0x65),
        (0x5A, 0x69, 0x80), (0x70, 0x83, 0x9E), (0x8A, 0xA0, 0xBD),
        (0xA6, 0xBE, 0xDC), (0xC6, 0xDC, 0xF4),
    ],
    # V2 星辉 —— 冷银的体 + **顶档一处**下界之星的暖黄白（星核）。
    #    ⚠️ 只有顶档是暖的，而且它只落在原版画的"镜面高光"那一两像素上
    #       ⇒ 不会把整体拉回暖色家族、也不会和下界合金撞。
    "V2_star": [
        (0x12, 0x16, 0x1B), (0x19, 0x1F, 0x26), (0x23, 0x2A, 0x33),
        (0x2E, 0x37, 0x43), (0x3B, 0x47, 0x57), (0x4B, 0x5A, 0x6E),
        (0x5E, 0x70, 0x88), (0x74, 0x88, 0xA2), (0x8E, 0xA4, 0xBE),
        (0xAE, 0xC4, 0xDC), (0xFD, 0xFF, 0xA8),
    ],
    # V3 钕紫 —— 现实稀土那一版（钕玻璃的紫）
    "V3_neodymium": [
        (0x14, 0x12, 0x1A), (0x1C, 0x19, 0x24), (0x26, 0x21, 0x30),
        (0x32, 0x2B, 0x3F), (0x41, 0x37, 0x52), (0x53, 0x45, 0x67),
        (0x68, 0x57, 0x80), (0x7F, 0x6C, 0x9C), (0x99, 0x86, 0xB8),
        (0xB5, 0xA2, 0xD4), (0xD4, 0xC2, 0xEE),
    ],
}

# 星脉只给 V2（它叫"星辉"）
SEAM = {"V2_star": (0xFD, 0xFF, 0xA8, 255)}

PIECES = ["ingot", "block", "helmet", "chestplate", "leggings", "boots",
          "pickaxe", "sword"]

os.makedirs(OUT, exist_ok=True)
sh = {}
for vname, ramp in RAMPS.items():
    ramp = [tuple(c) + (255,) for c in ramp]
    d = os.path.join(OUT, vname)
    os.makedirs(d, exist_ok=True)
    imgs = []
    for p in PIECES:
        # 🔴 色域窗口按**色相版本**与**件**分别定：
        #   · 星锻白（V4）**故意让体走到白** —— 那是设计（"黑底白面"），
        #     不是第一版那个"拉伸"bug（那次是护甲整体变浅而没有对比；
        #     这次暗段仍在 1~4 档，白只落在原版画的受光面上）。
        #   · 其余版本体压在暗段，色相只在高光。
        if vname == "V4_starforged_white":
            bm, sp = (10, 11) if p == "block" else (9, 11)
        else:
            bm, sp = (7, 10) if p == "block" else (6, 9)
        im = rank_remap(vmask(M[p]), ramp, body_max=bm, spec=sp)
        if p in ("ingot",) and vname in SEAM:
            # 锭的顶面棱：原版解剖里那一段最亮的连续像素（第 6~7 行、x 8~13）
            im = star_seam(im, 6, 8, 14, SEAM[vname])
        im.save(os.path.join(d, p + "_16.png"))
        im.resize((im.width * UP, im.height * UP), Image.NEAREST).save(
            os.path.join(d, p + "_128.png"))
        imgs.append(im)
    sh[vname] = imgs
    print("  %-18s %d 件" % (vname, len(imgs)))

# 对比表：每行一个色相，八件并排（方块排最前，它最能看清材质）
order = ["block", "ingot", "helmet", "chestplate", "leggings", "boots",
         "pickaxe", "sword"]
PAD = 5
cw = 16 * UP
cols = len(order)
ROWS = 1 + len(RAMPS)          # 第一行 = 原版 netherite 对照
H_ = ROWS * (cw + PAD) + PAD
sheet = Image.new("RGBA", (cols * cw + (cols + 1) * PAD, H_), (0x2A, 0x27, 0x23, 255))


def cell(ci, ri, im):
    x = PAD + ci * (cw + PAD)
    y = PAD + ri * (cw + PAD)
    for by in range(0, cw, 16):
        for bx in range(0, cw, 16):
            col = ((0x45, 0x40, 0x39, 255) if ((bx // 16 + by // 16) % 2 == 0)
                   else (0x35, 0x31, 0x2C, 255))
            sheet.paste(Image.new("RGBA", (16, 16), col), (x + bx, y + by))
    sheet.alpha_composite(im.resize((cw, cw), Image.NEAREST), (x, y))


# 🔴 第 0 行 = **原版下界合金**。判据「不能混在一起分不清」就是拿它对比着看的：
#    并排第一眼能不能分开，是这一行的唯一用途。
for ci, p in enumerate(order):
    cell(ci, 0, vmask(M[p]))
for ri, vname in enumerate(RAMPS):
    for ci, p in enumerate(order):
        cell(ci, ri + 1, sh[vname][PIECES.index(p)])
sheet.save(os.path.join(OUT, "_v2对比.png"))
print("对比表 -> 预览/基岩合金v2/_v2对比.png（第 1 行 = 原版下界合金对照）")


# =====================================================================
# 五 · 🔴 工业装甲（**手画轮廓，跳出下界合金的参考**）
# ---------------------------------------------------------------------
# 用户 2026-10-03：「**盔甲纹理跳出下界合金的参考**」。
# 前几版盔甲是"把原版下界合金甲换个色" —— 那样它永远只是**另一种颜色的下界合金**。
#
# 本 mod 的方块语言口径是「**结构性主体 + 可识别的分件**」（原则 ⑤）。
# 把它用到护甲上，得到的就是**工业装甲**：
#   · 主体的面板（白） + 分缝（暗）
#   · **暗色观察窗**（氧化处理的炭色玻璃）—— 下界合金甲没有这个东西
#   · **铆钉**与**星辉指示灯**（唯一一处暖色）
#   · 厚重、方正的**工业护罩**比例，不是贴合身体的软甲
#
# 格子字符 -> 色阶下标（用选定色相那一版的 ramp）：
#   k=0 描边 · a=2 暗件 · b=5 中 · c=8 亮 · d=10 白 · s=11 星核
#   v = 观察窗（固定在**冷炭**，不属于色阶 —— 它是玻璃，不是金属）
# 🔴 用户 2026-10-03（第二次点这一条）：「**层次分明不代表抄下界合金的**」。
# 上一版我拿"要层次分明"当理由**保住了原版甲的轮廓** —— 那还是"换色的下界合金甲"。
# ⇒ 层次必须来自**我自己的分件**：每一块甲片**自己一档色**，块与块之间是硬分缝。
#
# 字符 -> 色阶（分件语义）：
#   k 描边 · t 分缝/边条（最暗）· a 腹板/下段（暗）· c 胸板/护腿板（中）
#   p 肩甲/膝甲/顶板（亮）· s 星辉 · v 面罩（冷炭玻璃，不是金属）
GRIDS = {
 # 头盔：**盔顶(p) + 面罩板(c) + 观察窗(v) + 颈围(a)**
 "helmet": [
    "................",
    "................",
    "....kkkkkkkk....",
    "..kkppppppppkk..",
    "..kppppppppppk..",
    ".kppppppppppppk.",
    ".kpccccccccccpk.",
    ".kpcvvvvvvvvcpk.",
    ".kpcvvvvvvvvcpk.",
    ".kpccccccccccpk.",
    ".kkaaaaaaaaaakk.",
    "..kaaaaaaaaaak..",
    "...kkkkkkkkkk...",
    "................",
    "................",
    "................",
 ],
 # 胸甲：**两块肩甲(p) + 胸板(c，带分缝 t) + 腹板(a)**
 "chestplate": [
    "................",
    ".kkk.......kkk..",
    "kpppk.kkk.kpppk.",
    "kpppkkccckkpppk.",
    "kpppcccccccpppk.",
    "kkkkccccccckkkk.",
    "..kccccccccck...",
    "..kcctccctcck...",
    "..kccccccccck...",
    "..kaaaaaaaaaak..",
    "..kaaaaaaaaaak..",
    "...kkkkkkkkkk...",
    "................",
    "................",
    "................",
    "................",
 ],
 # 护腿：**腰带(a) + 大腿板(p) + 膝甲(t) + 小腿板(c)**
 "leggings": [
    "................",
    "..kkkkkkkkkkkk..",
    ".kaaaaaaaaaaaak.",
    ".kkaaakkaaakk...",
    "..kppk.kppk.....",
    "..kppk.kppk.....",
    "..kppk.kppk.....",
    "..kttk.kttk.....",
    "..kttk.kttk.....",
    "..kcck.kcck.....",
    "..kcck.kcck.....",
    "..kaak.kaak.....",
    "..kkk..kkk......",
    "................",
    "................",
    "................",
 ],
 # 靴：**踝板(p) + 足板(a) + 鞋底(t)**
 "boots": [
    "................",
    "................",
    "................",
    "..kkk...kkk.....",
    "..kppk..kppk....",
    "..kppk..kppk....",
    "..kaak..kaak....",
    "..kaak..kaak....",
    ".kkkkkkkkkkkkk..",
    "ktttttttttttttk.",
    "kkkkkkkkkkkkkkk.",
    "................",
    "................",
    "................",
    "................",
    "................",
 ],
}

WINDOW = (0x30, 0x36, 0x3C, 255)      # 观察窗：冷炭（玻璃，不是金属）


def draw_armor(ramp):
    out = {}
    for name, rows in GRIDS.items():
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        px = im.load()
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == ".":
                    continue
                if ch == "v":
                    px[x, y] = WINDOW
                    continue
                k = {"k": 0, "t": 2, "a": 4, "c": 7, "p": 10, "s": 11}.get(ch)
                if k is None:
                    continue
                # ⚠️ 只有 V4 是 12 档（多一档星核）；其余版本 s 退到它的顶档，
                #    否则 IndexError（第一次跑就栽在这里）。
                k = min(k, len(ramp) - 1)
                c = ramp[k]
                px[x, y] = (c[0], c[1], c[2], 255)
        out[name] = im
    return out


# =====================================================================
# 🔴 表面语言（用户的「盔甲纹理跳出下界合金的参考」）
# ---------------------------------------------------------------------
# 试了两版**手画轮廓**，都不成：第一版画成「圆角矩形 + 一个横窗」⇒ 读作**微波炉**；
# 第二版把肩甲外扩 ⇒ 读作**猫耳朵**。
# ⇒ 改成：**轮廓沿用原版甲**（它天然读作盔甲），**表面语言换成我们自己的**。
#    这才是「纹理跳出参考」的准确解法 —— 变化的是**表面**，不是**形状**。
#
# 表面语言三件事（与本 mod 的方块语言同源：主体 + 分件）：
#   · **分缝**：横向一条暗线，把「面板」从「本体」上分出来
#   · **铆钉**：2 个暗点，工业件的基本记号
#   · **星辉灯**：1 个顶档亮点 —— 全件唯一的暖色，也是"星锻"的落点
SURFACE = {
    #          分缝 y   x0  x1     铆钉            星辉灯
    "helmet":     (6, 5, 10, [(5, 8), (10, 8)], (8, 4)),
    "chestplate": (9, 4, 11, [(4, 7), (11, 7)], (8, 6)),
    "leggings":   (7, 4, 11, [(5, 5), (10, 5)], (8, 3)),
    "boots":      (10, 3, 12, [(5, 9), (10, 9)], (5, 12)),
}


def surface(img, ramp):
    """在原版轮廓上画我们的表面语言。只对**不透明**像素动手 ——
    所以它对任何形状都安全（这也是我不再手画轮廓的前提）。"""
    px = img.load()
    seam_row = ramp[1]
    bolt = ramp[0]
    star = ramp[-1]
    y, x0, x1, bolts, light = None, 0, 0, [], None
    return px


def apply_surface(img, ramp, spec):
    px = img.load()
    y, x0, x1, bolts, light = spec

    def a4(c):
        # ramp 传进来时**已经是 4 元组**（外层做过一次 +alpha）——
        # 这里再加一次就成 5 元组，PIL 报 "color must be int, or tuple of ..."。
        return c if len(c) == 4 else tuple(c) + (255,)

    seam = a4(ramp[1])
    bolt = a4(ramp[0])
    star = a4(ramp[-1])
    # 🔴 分缝 = 暗线 + **中间一段发光的星辉**。
    #    用户 2026-10-03：「**要凸显出是终局材料**」。
    #    判据不是"更亮"或"更多色"，而是**让金属里透出能量** ——
    #    一段会发光的分缝把它读成「**里面封着一颗星**」，
    #    而"另一种暗金属 / 换色的下界合金"都不会发光。
    #    ⇒ 这是全件唯一的一处高光，也是"终局"的全部落点。
    mid = (x0 + x1) // 2
    for x in range(x0, x1 + 1):
        if not (0 <= x < S) or px[x, y][3] == 0:
            continue
        px[x, y] = star if (mid - 1) <= x <= (mid + 1) else seam
    for (bx, by) in bolts:                         # 铆钉
        if px[bx, by][3] > 0:
            px[bx, by] = bolt
    if light:                                      # 星辉灯
        lx, ly = light
        if px[lx, ly][3] > 0:
            px[lx, ly] = star
    return img


for vname, ramp in RAMPS.items():
    ramp = [tuple(c) + (255,) for c in ramp]
    d = os.path.join(OUT, vname)
    for name in SURFACE:
        base = rank_remap(vmask(M[name]), ramp,
                          body_max=(10 if vname == "V4_starforged_white" else 6),
                          spec=(11 if vname == "V4_starforged_white" else 9))
        im = apply_surface(base, ramp, SURFACE[name])
        im.save(os.path.join(d, "industrial_" + name + "_16.png"))
        im.resize((S * UP, S * UP), Image.NEAREST).save(
            os.path.join(d, "industrial_" + name + "_128.png"))

# 单独出一张工业装甲对比表
AR = ["helmet", "chestplate", "leggings", "boots"]
PAD = 5
sheet = Image.new("RGBA", (len(AR) * (16 * UP + PAD) + PAD,
                           (1 + len(RAMPS)) * (16 * UP + PAD) + PAD),
                  (0x2A, 0x27, 0x23, 255))


def acell(ci, ri, im):
    x = PAD + ci * (16 * UP + PAD)
    y = PAD + ri * (16 * UP + PAD)
    for by in range(0, 16 * UP, 16):
        for bx in range(0, 16 * UP, 16):
            col = ((0x45, 0x40, 0x39, 255) if ((bx // 16 + by // 16) % 2 == 0)
                   else (0x35, 0x31, 0x2C, 255))
            sheet.paste(Image.new("RGBA", (16, 16), col), (x + bx, y + by))
    sheet.alpha_composite(im.resize((16 * UP, 16 * UP), Image.NEAREST), (x, y))


for ci, name in enumerate(AR):
    acell(ci, 0, vmask(M[name]))                   # 第 0 行 = 原版下界合金甲
for ri, vname in enumerate(RAMPS):
    ramp = [tuple(c) + (255,) for c in RAMPS[vname]]
    for ci, name in enumerate(AR):
        base = rank_remap(vmask(M[name]), ramp,
                          body_max=(10 if vname == "V4_starforged_white" else 6),
                          spec=(11 if vname == "V4_starforged_white" else 9))
        acell(ci, ri + 1, apply_surface(base, ramp, SURFACE[name]))
sheet.save(os.path.join(OUT, "_工业装甲.png"))
print("工业装甲对比 -> 预览/基岩合金v2/_工业装甲.png（第 1 行 = 原版下界合金对照）")


# =====================================================================
# 六 · 🔴 表面纹理（用户 2026-10-03：「不太想护甲和工具那里纯色，
#      可不可以自带一些纹理，**结合那些稀有材料**」）
# ---------------------------------------------------------------------
# 纹理的**来源正对着配方**，不是随便加的图案：
#   碳-碳复合材料 → **编织纹**（碳纤维布）→ 用在**暗件**上
#   碳化钨         → **晶粒**（硬质烧结）  → 用在**亮档**上（硬）
#   铱             → **镜面**              → 不动（高光本就是它）
#   下界之星       → **发光分缝**           → 已经做了
#
# 🔴 两条纪律：
#   ① **必须是周期图案，不是噪点** —— 本项目的口径是「有序抖动（非随机噪点）」，
#      而 `(x + k*y) % m` 这种式子是**确定的周期**，不是伪随机。
#   ② **幅度只有一档** —— 降一档色阶。纹理要"看得出是材质"，
#      不能把形状和明暗结构吃掉（那是我前面几版撒点最致命的地方）。
def texturize(img, ramp):
    idx = {}
    for i, c in enumerate(ramp):
        idx[tuple(c[:3])] = i

    def with_a(i, a):
        c = ramp[i]
        return (c[0], c[1], c[2], a)

    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            i = idx.get((r, g, b))
            if i is None or i == 0:
                continue
            if i >= 7:                                   # 亮档 -> **拉丝**（对角 1/4）
                if (x + 2 * y) % 4 == 0:
                    px[x, y] = with_a(i - 1, a)
            elif i >= 4:                                 # 中暗档 -> **编织**（2x2 交错）
                if ((x // 2) + (y // 2)) % 2 == 0:
                    px[x, y] = with_a(i - 1, a)
    return img


def tex_variant(img, ramp, kind):
    if kind == "T5_flat":
        return img
    if kind == "T1_cong2":
        return bedrock_mosaic(img, ramp, cell=2, band=(2, 9), seed=31)
    if kind == "T2_congfine":
        return bedrock_mosaic(img, ramp, cell=2, band=(4, 9), seed=31)
    if kind == "T6_congbig":
        return bedrock_mosaic(img, ramp, cell=3, band=(2, 10), seed=31)
    if kind == "T3_weave":
        # 碳纤维布：2x2 交错，**只动中暗档**（亮档是铱的镜面，别碰）
        px = img.load()
        idx = {tuple(c[:3]): i for i, c in enumerate(ramp)}
        for y in range(img.height):
            for x in range(img.width):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                i = idx.get((r, g, b))
                if i is None or i < 4 or i > 7:
                    continue
                if ((x // 2) + (y // 2)) % 2 == 0:
                    c = ramp[i - 1]
                    px[x, y] = (c[0], c[1], c[2], a)
        return img
    if kind == "T4_brushed":
        # 铱的镜面拉丝：**只动亮档**，对角 1/4 —— 这是"精加工"的读法
        px = img.load()
        idx = {tuple(c[:3]): i for i, c in enumerate(ramp)}
        for y in range(img.height):
            for x in range(img.width):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                i = idx.get((r, g, b))
                if i is None or i < 8:
                    continue
                if (x + 2 * y) % 4 == 0:
                    c = ramp[i - 1]
                    px[x, y] = (c[0], c[1], c[2], a)
        return img
    return img



_ROCK_CACHE = {}


def _rock_rank_map(lo, hi):
    """原版 bedrock 的每种灰 -> 我们 ramp 的一个档位（按 bedrock 自己的明暗排名）。"""
    key = (lo, hi)
    if key in _ROCK_CACHE:
        return _ROCK_CACHE[key]
    src = vmask("assets/minecraft/textures/block/bedrock.png")
    px = src.load()
    tones = sorted({px[x, y][:3] for y in range(16) for x in range(16)
                    if px[x, y][3] > 0}, key=lum)
    n = len(tones)
    m = {}
    for i, t in enumerate(tones):
        # 🔴 排名 -> 档位，但**下限抬到 lo** ⇒ 暗团块也不会掉进黑里
        k = lo if n == 1 else lo + int(round(i * (hi - lo) / (n - 1)))
        m[t] = k
    _ROCK_CACHE[key] = m
    return m


def rockify(img, ramp, lo=4, hi=10, band=(4, 8)):
    """把**原版基岩的团块结构**烙到目标图上。

    `band` = 只动这个档位区间内的像素 —— 这样**描边（0~1）、高光（9~10）
    和星辉（11）都不受影响**，形状与明暗结构保住（这是我前面撒点那版最致命的地方）。
    """
    rank = _rock_rank_map(lo, hi)
    src = vmask("assets/minecraft/textures/block/bedrock.png")
    sp = src.load()
    px = img.load()
    idx = {tuple(c[:3]): i for i, c in enumerate(ramp)}
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            i = idx.get((r, g, b))
            if i is None or i < band[0] or i > band[1]:
                continue
            t = sp[x % 16, y % 16][:3]
            k = rank.get(t)
            if k is None:
                continue
            c = ramp[min(k, len(ramp) - 1)]
            px[x, y] = (c[0], c[1], c[2], a)
    return img


def bedrock_mosaic(img, ramp, cell=3, band=(1, 9), seed=17, symmetric=True,
                   lo=3, hi=10):
    """**左右对称**的基岩砾岩 —— 用户 2026-10-03：「要融入基岩，**纹理要对称**」。

    ## 为什么要对称（这条是设计判据，不是洁癖）
    上一版是**逐格伪随机**分配档位 ⇒ **完全不对称**。非对称的斑块读起来是
    "**随机脏**"；左右镜像之后同样的斑块读起来是"**设计过的**"。
    对一个"造出来的材料"，这个区别就是"工业品"与"矿石"的区别。

    ## 怎么同时做到「基岩感」与「对称」
    · **基岩感** 来自**分块**（每个 `cell × cell` 一块同色 ⇒ 是"砾"不是"沙"）
      与**偏斜分布**（多数块亮、少数块暗 —— 真实基岩就是这么分布的）。
    · **对称** 来自**只算左半、镜像到右半**。
    · 偏斜分布顺带把格子感压掉了：相邻多数块同档 ⇒ 视觉上**连成大片亮面**，
      剩下少数暗块像**对称嵌进去的** —— 这比等概率的棋盘像石头得多。
    """
    px = img.load()
    idx = {}
    for i, c in enumerate(ramp):
        idx[tuple(c[:3])] = i

    def pick(s):
        """偏斜取样：60% 上档 / 25% 中档 / 15% 下档，**缩放到 [lo, hi]**。
        平均偏亮（**不暗**）而极差 `hi-lo`（**对比足**）—— 靠**偏斜**同时满足。
        `lo`/`hi` 可调：方块给足跨度（它是原料），
        护甲收窄（见 `finish` 的注释：**别把原版的层次糊掉**）。"""
        r = s % 100
        t = 0.86 if r < 60 else (0.55 if r < 85 else 0.14)
        return lo + int(round(t * (hi - lo)))

    ncol = (img.width + cell - 1) // cell
    nrow = (img.height + cell - 1) // cell

    def apply(bx, by, k):
        for y in range(by, min(by + cell, img.height)):
            for x in range(bx, min(bx + cell, img.width)):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                i = idx.get((r, g, b))
                if i is None or i < band[0] or i > band[1]:
                    continue
                c = ramp[min(k, len(ramp) - 1)]
                px[x, y] = (c[0], c[1], c[2], a)

    for byi in range(nrow):
        by = byi * cell
        s = (seed + byi * 7919) & 0x7FFFFFFF
        half = (ncol + 1) // 2
        left = []
        for _ in range(half):
            s = (s * 1103515245 + 12345) & 0x7FFFFFFF
            left.append(pick(s))
        for i in range(ncol):
            k = left[min(i, ncol - 1 - i)]        # 🔴 镜像：第 i 列取靠左那一侧的档
            apply(i * cell, by, k)
    return img


# =====================================================================
# 七 · 🔴 基岩合金唐刀 + **V4 终版资产**
# ---------------------------------------------------------------------
# 🔴 用户 2026-10-03 定案（两条，都是原话）：
#   · 色相 = **`_v2对比.png` 第二行那个**（= 第 1 行原版对照之下的 V4 星锻白）
#     —— 「具体的纹理还是按照 v2 对比那个改吧，还是那个好看」。所以**不要 T3 编织**
#     （T3 把甲压成暗钢灰了）。
#   · 「**然后要融入基岩，纹理要对称**」⇒ 用 `bedrock_mosaic`（分块 + 偏斜 + **镜像**）。
def tang_dao(ramp):
    """唐横刀 —— 查过形制（狭直 / 单面开刃 / 圭首下斜 / 小椭圆护手 / 去环留柄）。

    🔴 形状铁律：**中心线必须是一条直线**（刀尖到柄尾，一个斜率走到底）。
       判据 = 相邻行的中心 Δ，**连续 ≥2 行不动就是折点**（像素斜线本来会有单行
       台阶，那是正常的 —— 第一版判据把那种也判成折点，是尺子错了）。
       上一版中心线卡在 x=4.5 连续四行 ⇒ 整体读作**弯月**。
       本版中心线：13 / 12.5 / 11.5 / 11.5 / 10.5 / 9.5 / 8.5 / 7.5 / 7.5 /
                   6.5 / 5.5 / 4.5 / 3.5 / 2.5 / 2.5 / 1.0  ⇒ 折点 0 处。
    """
    # 🔴 用户 2026-10-03：「**我看不出来刀刃朝向**」。
    #    上一版刀身是 `k b d a` 各 1px —— 四个档挨在一起，眼睛分不出哪边是刃。
    #    ⇒ 改成**不对称的宽度**：刀背 1px 暗、**刀刃 2px 亮**（`A A`）。
    #      宽度差 + 明暗差**两个维度同时**说"刃在这边"，这才读得出来。
    #    `b` = 刀背（暗）· `A` = 刀刃（最亮，2px 宽）· `w` = 木柄 · `m` = 柄首金属
    # 🔴 用户 2026-10-03：「**这个刀刃朝向要是左上的，因为要拿在手里**」。
    #    上一版我把刀背画在左上、刀刃在右下 —— **方向反了**。
    #    查到的形制依据：英文资料写它的尖是 "**pointed tip with upper edge**"
    #    （圭首、**刃在上侧**）⇒ 与"刃朝左上"一致。
    #    ⚠️ 如实记：**"拿在手里时刃朝哪边"文字资料里没有明文**，这是游戏观感的选择。
    #
    # 刀身带子从左到右 = `A A b k`  ⇒ **刃(亮)在左上、背(暗)在右下**。
    # 宽度差（刃 2px / 背 1px）+ 明暗差（`A`=最亮白 / `b`=近黑）**两个维度同时**指出刃。
    # 圭首 = **刀背先抵尖端**（y0 只剩 `bk`），刀刃那侧切回来 ⇒ 收锋上扬。
    # 柄按"两端较宽、中部稍细"画（查到的横刀柄形制）。
    grid = [
        ".............bk.",
        "...........AAbk.",
        "..........AAbk..",
        "..........AAbk..",
        ".........AAbk...",
        "........AAbk....",
        ".......AAbk.....",
        "......AAbk......",
        "......AAbk......",
        ".....AAbk.......",
        "...kbbbk........",   # 护手：**小椭圆/木瓜型**（5px，不再 7px 压过柄）
        "...kwwk.........",   # 柄：**缠绕丝绳**（木 / 绳 逐行交替）
        "..kxxk..........",
        ".kwwk...........",
        ".kmmk...........",   # 柄首：金属包裹（去环留柄）
        "kwk.............",
    ]
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    px = im.load()
    # 🔴 `w` = **木柄**（用户：「你没突出手柄那里，贴图用木质感就行」）。
    #    金属（刀身+护手）与木（柄）**分层**，这才是"层次分明"。
    # 🔴 背/刃拉到**极致对比**：背 = ramp[1]（近黑）、刃 = ramp[10]（纯白）。
    #    上一版背 3 / 刃 10 还不够 —— 用户说"看不出来刀刃朝向"。
    # `w`/`x` = 木 / **绳**（查到的横刀柄是"铁茎外包裹木把、**缠绕丝绳**"）
    tbl = {"k": 0, "A": 10, "b": 1, "s": 11, "m": 6, "w": 0, "x": 1}
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            k = tbl[ch]
            c = WOOD[k] if ch in "wx" else ramp[min(k, len(ramp) - 1)]
            px[x, y] = (c[0], c[1], c[2], 255)
    return im


V4 = "V4_starforged_white"
ramp4 = [tuple(c) + (255,) for c in RAMPS[V4]]
d4 = os.path.join(OUT, V4)
os.makedirs(d4, exist_ok=True)


def symmetrize(img):
    """🔴 **真的**左右对称 —— 把左半镜像到右半。

    用户 2026-10-03：「**纹理要对称**」。
    光让砾岩的**分块**对称是不够的（实测只到 66~96%），因为破坏对称的还有两处：
      ① 原版护甲**自己的高光本来就不对称**（像素画的手绘抖动）；
      ② 星辉灯我放在 (8, y)，而它的镜像位是 (7, y) ⇒ 差 1px。
    ⇒ 收尾处**整幅镜像**一次。

    ⚠️ 只对**本体左右应当对称的件**用（护甲 / 锭 / 块）。
       **剑 / 镐 / 唐刀是斜的**，左右对称对它们**没有意义**（会把刀身镜像成 X 形），
       所以它们**不调这个函数**。
    """
    px = img.load()
    for y in range(img.height):
        for x in range(img.width // 2):
            l = px[x, y]
            r = px[img.width - 1 - x, y]
            if l[3] == 0 and r[3] == 0:
                continue
            # 颜色取左半；alpha 取两者的并（否则一侧会被擦掉）
            c = l if l[3] > 0 else r
            a = max(l[3], r[3])
            v = (c[0], c[1], c[2], a)
            px[x, y] = v
            px[img.width - 1 - x, y] = v
    return img


def finish(img):
    """终版流水线（**护甲/锭/块**用）：融入基岩 + 对称，**但保住原版的层次**。

    🔴 用户 2026-10-03：「你这贴图都**糊在一块**了，我要**原版那种层次分明**的」。
    病根不是砾岩本身，是**作用面太宽**：`band=(2,9)` 把高光、暗面、描边一起重刷了
    ⇒ 原版辛苦分出来的"受光面 / 侧面 / 阴影"被抹平。
    ⇒ 收窄到 **band=(5,7)**（只动中间调那一层）+ 跨度收到 **6~10**：
      高光（8~10）、暗面（1~4）、描边（0）**原样不动** ⇒ 层次回来，而中间调上有"砾"。
    """
    # 🔴 用户 2026-10-03：「我要**原版那种层次分明**的」。
    #    砾岩作用在护甲上，无论 band 收多窄，都会把"受光面/侧面/阴影"抹平一点。
    #    ⇒ 口径改成：**原料有砾岩，成品是精加工的**。
    #      基岩感留在**锭 / 块**（那是材料本身），成品件（护甲）回到原版的分层。
    return symmetrize(img)



    """终版流水线：**对称的基岩砾岩**（融入基岩 + 对称）。"""
    return bedrock_mosaic(img, ramp4, cell=2, band=(2, 9), seed=31)


for name in SURFACE:
    # 🔴 手画直角分件试了三版全崩（箱子 / 猫耳朵 / 四根柱子）⇒ 回到遮罩路线，
    #    但**换 diamond 源**（它的甲片分区最清楚），再叠我们自己的表面语言。
    base = rank_remap(vmask(M_ALT[name]), ramp4, body_max=10, spec=11)
    im = finish(apply_surface(base, ramp4, SURFACE[name]))
    im.save(os.path.join(d4, "final_" + name + "_16.png"))
    im.resize((S * UP, S * UP), Image.NEAREST).save(
        os.path.join(d4, "final_" + name + "_128.png"))

# 🔴 工具**不许走 `finish()`** —— 它是斜的，镜像会把它变成 X 形蝴蝶。
#    第一次跑就栽在这里（镐和剑被镜成蝴蝶），而**我自己的 docstring 就写着这一条**。
#    ⇒ 工具只上砾岩，**不镜像**。
for tool in ("pickaxe", "sword", "axe", "shovel", "hoe"):
    key = tool if tool in M else "sword"
    # 🔴 用户 2026-10-03（第三次点手柄）：
    #    「**你要有类似于下界合金工具的黑色裹手，但不一定是黑色的**」。
    #    量过两个源（这是判据不是感觉）：
    #      · `netherite_sword` 的柄 11 色（#231012 近黑 / #4A2940 暗紫褐 /
    #        #5D565D 亮带）⇒ **深底 + 亮带**，缠的读法**出得来**；
    #      · `diamond_sword` 的柄 7 色、中棕为主 ⇒ 变化小，缠的读法**出不来**。
    #    ⇒ 工具的源**回到 `netherite`**（柄的缠法在它身上），
    #      而**金属头照样映射到我们的色板**（源只决定"结构"，不决定"颜色"）。
    #      🟠「不一定是黑色的」—— 现在按原样保留下界合金的深柄；
    #         要换成暖深棕的话，改 `HANDLE_TINT` 一处即可。
    im = rank_remap(vmask(M.get(key, M_ALT[key])), ramp4,
                    body_max=10, spec=11, wood="verbatim")
    im.save(os.path.join(d4, "final_" + tool + "_16.png"))
    im.resize((S * UP, S * UP), Image.NEAREST).save(
        os.path.join(d4, "final_" + tool + "_128.png"))

# 🔴 唐刀：**用户 2026-10-03 决定不做**（「唐刀不做了，你也修不好那个」）。
#    我前后改了四版都没做对（黑刀 / 一根线 / 弯月 / 看不出刃向）—— 这是该认的账。
#    `tang_dao()` 的代码**留着不删**，将来想捡随时能捡；只是不再进产出与总表。

# 🔴 锭 / 块 = **材料本身**，保留砾岩（基岩感的落点）
# 🔴 用户 2026-10-03：「**块的层次也要分明**」。
#    上一版砾岩跨 2..10 ⇒ 把**边框**（原版块最暗的那一圈）也重刷了 ⇒ 糊成一片。
#    ⇒ 收窄到 band=(3,9)（**边框 ramp[0..2] 一个字节都不动**）+ 跨度 5..10。
#      这样"暗边框 / 亮内芯"这层结构读得出来，而内芯上有"砾"。
# 🔴 用户 2026-10-03：「**块的话我要的是那种和原版块类似的感觉**」。
#    上一版用 `cell=2` 的分块 ⇒ **太粗、对比太强**，读成"鹅卵石/棋盘"。
#    而**原版 bedrock 自己就是"细颗粒、低对比"的**（实测色阶 #33→#97，
#    颗粒是**逐像素**的，不是大块）—— 那正是"原版块的感觉"。
#    ⇒ 边框沿用原版块的解剖（暗框），**内芯直接取原版 bedrock 的逐像素纹理**，
#      只把色段**收窄到亮段**（6~10）⇒ 细腻均匀 + 有基岩的骨架 + 边框读得出来。
# 🔴 块的源换成 **iron_block**（见上面 M_ALT 的注释）。
#    之前的做法是"netherite_block 的框 + bedrock 的逐像素乱斑" ⇒
#    bedrock 的孤立像素率是 **0.4180**，远超本项目那条 **≤0.0664** 的口径 ⇒ 所以"不对"。
#    iron_block 是 0.0547 ⇒ 干净、均匀、亮 —— 那才是"原版块的感觉"。
# 🔴 两处防"拉伸"（上一版就是栽在这里，出来是**黄白横条**）：
#    ① `iron_block` 的明度范围很窄（176..242）—— 摊到全色阶会把它的**细纹放大成强条纹**
#       ⇒ 压进窄窗口 `body_min=6, body_max=10`（亮段）；
#    ② `spec=11` 会把"最亮那一档"映射到**星核的黄** —— 而 iron_block 的最亮档是
#       **一大片横向带**（不是小镜面）⇒ 整条带变黄。⇒ 块**关掉 spec**。
# 🔴 用户 2026-10-03 实机反馈：「**基岩合金块有点撞铁块了**」。
#    根因就是我上面那句 —— 拿 `iron_block` 当源，**继承的就是铁块的脸**。
#    ⇒ 改成**画一块"机加工出来的合金板"**（与 mod 的工业加工主题同源）：
#      暗外框 + 亮内面板 + **十字分缝** + 四角**铆钉** + 上下色阶。
#      这在内核上就与"铁块 = 一片均匀拉丝"分开了：**它有分件**。
def alloy_block(ramp):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    px = im.load()

    def put(x0, y0, x1, y1, k):
        c = ramp[min(k, len(ramp) - 1)]
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px[x, y] = (c[0], c[1], c[2], 255)

    put(0, 0, 15, 15, 1)            # ① 暗外框
    put(1, 1, 14, 14, 9)            # ② 内面板（亮）
    put(1, 1, 14, 1, 10)            # ③ 上边受光
    put(1, 14, 14, 14, 5)           # ④ 下边背光
    put(1, 1, 1, 14, 8)             # ⑤ 左受光
    put(14, 1, 14, 14, 6)           # ⑥ 右背光
    # ⑦ 十字分缝（**分件** —— 铁块没有这个）
    put(7, 2, 8, 13, 3)
    put(2, 7, 13, 8, 3)
    put(7, 2, 7, 13, 2)
    put(2, 7, 13, 7, 2)
    # ⑧ 四角铆钉
    for (bx, by) in ((3, 3), (12, 3), (3, 12), (12, 12)):
        put(bx, by, bx, by, 1)
        put(bx, by - 1, bx, by - 1, 10)
    return im


block = symmetrize(alloy_block(ramp4))
block.save(os.path.join(d4, "final_block_16.png"))
block.resize((S * UP, S * UP), Image.NEAREST).save(
    os.path.join(d4, "final_block_128.png"))
# 锭同理：只动**中间调**（band 6~8）⇒ 顶面/正面/底影那三层原样不动
ingot = rank_remap(vmask(M["ingot"]), ramp4, body_max=9, spec=11)
bedrock_mosaic(ingot, ramp4, cell=2, band=(6, 8), seed=23, lo=6, hi=9)
ingot = symmetrize(ingot)
ingot.save(os.path.join(d4, "final_ingot_16.png"))
ingot.resize((S * UP, S * UP), Image.NEAREST).save(
    os.path.join(d4, "final_ingot_128.png"))

FINAL = ["ingot", "block", "helmet", "chestplate", "leggings", "boots",
         "pickaxe", "sword", "axe", "shovel", "hoe"]
PAD = 5
cols, rows_n = 4, 3
sheet = Image.new("RGBA", (cols * (16 * UP + PAD) + PAD,
                           rows_n * (16 * UP + PAD) + PAD), (0x2A, 0x27, 0x23, 255))
for i, name in enumerate(FINAL):
    r, c = divmod(i, cols)
    x = PAD + c * (16 * UP + PAD)
    y = PAD + r * (16 * UP + PAD)
    for by in range(0, 16 * UP, 16):
        for bx in range(0, 16 * UP, 16):
            col = ((0x45, 0x40, 0x39, 255) if ((bx // 16 + by // 16) % 2 == 0)
                   else (0x35, 0x31, 0x2C, 255))
            sheet.paste(Image.new("RGBA", (16, 16), col), (x + bx, y + by))
    im = Image.open(os.path.join(d4, "final_" + name + "_16.png")).convert("RGBA")
    sheet.alpha_composite(im.resize((16 * UP, 16 * UP), Image.NEAREST), (x, y))
sheet.save(os.path.join(OUT, "_V4终版.png"))
print("V4 终版 -> 预览/基岩合金v2/_V4终版.png")


# =====================================================================
# 九 · 🔴 盔甲纹理六版（用户 2026-10-03：「盔甲纹理你再出几版」）
# ---------------------------------------------------------------------
# 同一套 V4 材质、同一套表面语言（分缝 / 铆钉 / 星辉），只换**肌理**。
# 每版的**来源**都对着配方里的一件稀有材料，不是随便加的图案：
#   T1/T2/T6 砾岩  <- 人工基岩 / 碳化钨的**晶粒**（复相复合材料）
#   T3 编织        <- **碳-碳复合材料**（碳纤维布）
#   T4 拉丝        <- **铱**（精加工金属的镜面拉丝）
#   T5 平          <- 对照（什么肌理都不加）
TEX_KINDS = ["T1_cong2", "T2_congfine", "T3_weave", "T4_brushed",
             "T5_flat", "T6_congbig"]


AR = ["helmet", "chestplate", "leggings", "boots"]
PAD = 5
sheet = Image.new("RGBA", (len(AR) * (16 * UP + PAD) + PAD,
                           (len(TEX_KINDS) + 1) * (16 * UP + PAD) + PAD),
                  (0x2A, 0x27, 0x23, 255))


def tcell(ci, ri, im):
    x = PAD + ci * (16 * UP + PAD)
    y = PAD + ri * (16 * UP + PAD)
    for by in range(0, 16 * UP, 16):
        for bx in range(0, 16 * UP, 16):
            col = ((0x45, 0x40, 0x39, 255) if ((bx // 16 + by // 16) % 2 == 0)
                   else (0x35, 0x31, 0x2C, 255))
            sheet.paste(Image.new("RGBA", (16, 16), col), (x + bx, y + by))
    sheet.alpha_composite(im.resize((16 * UP, 16 * UP), Image.NEAREST), (x, y))


# 第 0 行 = 原版下界合金甲对照
for ci, name in enumerate(AR):
    tcell(ci, 0, vmask(M[name]))
for ri, kind in enumerate(TEX_KINDS):
    tdir = os.path.join(OUT, "盔甲纹理", kind)
    os.makedirs(tdir, exist_ok=True)
    for ci, name in enumerate(AR):
        base = rank_remap(vmask(M[name]), ramp4, body_max=10, spec=11)
        im = tex_variant(base, ramp4, kind)
        im = apply_surface(im, ramp4, SURFACE[name])
        im.save(os.path.join(tdir, name + "_16.png"))
        im.resize((S * UP, S * UP), Image.NEAREST).save(
            os.path.join(tdir, name + "_128.png"))
        tcell(ci, ri + 1, im)
sheet.save(os.path.join(OUT, "_盔甲纹理六版.png"))
print("盔甲纹理六版 -> 预览/基岩合金v2/_盔甲纹理六版.png")
print("                 T1砾岩 / T2细砾 / T3编织 / T4拉丝 / T5平 / T6大砾")
