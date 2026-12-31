/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.List;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.PageButton;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.CommonComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;

/**
 * <b>「工法手册」的书界面 —— 原版书（{@code BookViewScreen}）版式 + 黑金封面皮肤</b>
 * （2026-12-31 task-145 重制：旧的大面板 + 滚动条版式整体退役，改为原版书观感的对开双页；
 * task-158：书本底图从原版红色皮革 {@code minecraft:textures/gui/book.png} 换成黑金版
 * {@code unit_operations:textures/gui/manual_book_blackgold.png} —— UV 布局与原版逐像素对齐，
 * 只重映射皮革封面/书脊/缝线与外轮廓，书页、文字区、页码区不变）。
 *
 * <h2>🔴 原版书观感（全部来自原版素材与坐标，逐项对 1.21.1 {@code BookViewScreen} 源码）</h2>
 * <ul>
 *   <li><b>底图</b>：黑金版书页 {@code unit_operations:textures/gui/manual_book_blackgold.png}
 *       （256×256 图集，UV 布局同原版 {@code minecraft:textures/gui/book.png}，取 0,0,192×192 书页；
 *       2026-12-31 task-158 由原版 book.png 逐像素重映射：红色皮革 → R4-A 黑褐/炭黑 6 阶 + 金/黄铜边线/角钉/书脊金箍，
 *       亮红缝线/书签带 → 古金 4 阶；暖米白书页/纸边阴影/文字区逐像素不动；原版 book.png 保留作对照/回退）；
 *       本屏把同一张书页 <b>画两次</b>：右页原样、左页在 pose 里水平镜像（{@code translate + scale(-1,1)}），
 *       两页在书脊处叠合成一本摊开的书（可见 274×192，屏幕居中，顶端 y=2）。</li>
 *   <li><b>文字区</b>：完全沿用原版坐标 —— 每页 114 宽 × 128 高、9px 行距 ⇒ 14 行/页；
 *       右页文字 x = 右页 blit 左沿 + 36；左页镜像后 x = 左页 blit 左沿 + 42（逐像素对得上原版）；
 *       行顶 y = 书顶 + 30 + 行号 × 9。</li>
 *   <li><b>字色</b>：羊皮纸上的棕墨字 {@link #COL_INK}（{@code #3B2A18}）；running head / 页码用浅一档的
 *       {@link #COL_INK_SOFT}；悬停链接加深为 {@link #COL_INK_HOVER} + 下划线 + 淡黄铜底晕。</li>
 *   <li><b>翻页按钮</b>：直接实例化原版 {@link PageButton}（{@code widget/page_forward[_highlighted]} /
 *       {@code widget/page_backward[_highlighted]} 精灵、23×13、悬停高亮、{@code BOOK_PAGE_TURN} 音效全自带）：
 *       左页左下角（上一跨页）+ 右页右下角（下一跨页）；到头的方向自动隐藏。</li>
 *   <li><b>页码</b>：原版 {@code book.pageIndicator}（“第 x 页，共 y 页”），画在右页右上角原版位置
 *       （右页 blit 左沿 + 148 右对齐、y = 书顶 + 16）。</li>
 *   <li><b>完成按钮</b>：原版书底部的 {@code Done}（原版 {@code gui.done} 键，居中 200×20、y=196）→ 关书。</li>
 * </ul>
 *
 * <h2>🔴 层级导航（入口 / 目录 / 返回 / Esc 语义全部保留）</h2>
 * <pre>
 *   主页（左页 4 个章节入口 + 右页题页）
 *     ├─ 矿物       → 内容跨页（ManualLayout.mineralContentKeys）
 *     ├─ 机制       → 内容跨页（ManualLayout.mechanicsContentKeys）
 *     ├─ 模组简介   → 占位页（原 placeholder 键）
 *     └─ 机器搭建   → 机器目录跨页（26 行可点，左 14 + 右 12）→ 某台机器内容跨页（ManualLayout.contentKeys）
 *   任意叶子页：左下角「返回主页 / 返回列表」可点链接 → 唯一 goUpOneLevel() → ManualLayout.upOneLevel；
 *   Esc（任何一层）→ 直接关书（shouldCloseOnEsc → ManualLayout.escClosesBook，本类不覆写 keyPressed）。
 * </pre>
 * 内容页：左页左上 running head（{@link #titleKey()} 的原章节名，截断到 114px）、右页右上页码；
 * 正文按 {@code ManualLayout} 的三套内容数组顺序自动折行分页（见 {@link ManualBookPager}：14 行/页、
 * 段间 1 空行、行首/行尾禁则、ASCII 词不拆、段落跨页两侧 ≥2 行不孤行）；5 张 {@code #img:} 光刻机层图
 * 各占一页、按 {@link ManualLayout#fitRect} 等比居中（114×114）；模块文字一条不丢。
 *
 * <p>🔴 <b>客户端专属纪律</b>：本类 import {@code net.minecraft.client.*} ⇒ 只许住在 {@code client/} 下、
 * 只许被客户端分支引用；由 {@code ClientSetup} 装进 {@code ModItems.OPEN_MANUAL} 这个 hook
 * （打开方式与物品用法不变）。离线自测只读本类源码做锚点（MC 类离线加载不了）。
 */
public class ManualScreen extends Screen {

    // ── 原版书几何（1.21.1 BookViewScreen：书页 192×192；文字区 114×128；行高 9；页码 y=16；按钮 y=157）──
    /**
     * 书页底图：黑金版手册书本（256×256 图集，UV 布局同原版 {@code minecraft:textures/gui/book.png}，
     * 取 0,0,192×192；task-158：仅封面/边框/书脊重染为黑褐/炭黑 + 金/黄铜，书页与文字区逐像素不变）。
     */
    private static final ResourceLocation BOOK_LOCATION = ResourceLocation.fromNamespaceAndPath(
            com.rog.unit_operations.UnitOperations.MODID, "textures/gui/manual_book_blackgold.png");
    /** 书页尺寸（原版 IMAGE_WIDTH / IMAGE_HEIGHT = 192）。 */
    private static final int PAGE_W = 192;
    private static final int PAGE_H = 192;
    /** 书顶（原版 {@code blit(BOOK_LOCATION, (width-192)/2, 2, ...)} 的 2）。 */
    private static final int BOOK_TOP = 2;
    /** 摊开后可见书宽（左页外沿 → 右页外沿 = 274；由镜像 + 书脊重叠算出）。 */
    private static final int SPREAD_W = 274;
    /** 左页（镜像）blit 左沿相对书左沿的偏移：-27。 */
    private static final int LEFT_PAGE_DX = -27;
    /** 右页 blit 左沿相对书左沿的偏移：109。 */
    private static final int RIGHT_PAGE_DX = 109;
    /** 文字区（书内局部坐标）：左页镜像后 x=15、右页 x=145（各 114 宽）；行顶 y = 30 + 行号×9（14 行）。 */
    private static final int LEFT_TEXT_X = 15;
    private static final int RIGHT_TEXT_X = 145;
    private static final int TEXT_Y = 30;
    /** 页眉 / 页码 / 翻页按钮（书内局部坐标）：running head y=16；页码右对齐 x=257；按钮 y=157。 */
    private static final int HEAD_Y = 16;
    private static final int BUTTON_Y = 157;
    private static final int INDICATOR_RIGHT_X = 257;
    private static final int BACK_BUTTON_X = 26;
    private static final int FORWARD_BUTTON_X = 225;
    /** 左下角「返回」链接热区（书内局部坐标；紧挨返回按钮右侧）。 */
    private static final int PARENT_LINK_X = 50;
    private static final int PARENT_LINK_W = 78;
    private static final int PARENT_LINK_H = 13;
    /** 主页 4 个入口行（左页内：x=18..130，行高 18，起点 y=48，步距 26）。 */
    private static final int HOME_ROW_X = 18;
    private static final int HOME_ROW_W = 112;
    private static final int HOME_ROW_H = 18;
    private static final int HOME_ROW_Y0 = 48;
    private static final int HOME_ROW_STEP = 26;

    // ── 原版羊皮纸上的「棕墨」配色（ARGB）──────────────────────────────────
    /** 正文棕墨。 */
    private static final int COL_INK = 0xFF3B2A18;
    /** 页眉 / 页码浅棕墨。 */
    private static final int COL_INK_SOFT = 0xFF6B5438;
    /** 悬停链接加深墨色。 */
    private static final int COL_INK_HOVER = 0xFF1D1208;
    /** 悬停链接底晕（淡黄铜）。 */
    private static final int COL_HOVER_WASH = 0x26B08A4A;
    /** 小装饰（书签方块 / 返回三角 / 题目装饰线）黄铜墨。 */
    private static final int COL_RULE = 0xFF8A6E45;

    /**
     * <b>四个入口</b>，顺序 = 用户口述顺序（矿物 / 机制 / 模组简介 / 机器搭建）—— 只放翻译键。
     */
    private static final String[] SECTION_KEYS = {
            "gui.unit_operations.manual.entry.ores",
            "gui.unit_operations.manual.entry.mechanics",
            "gui.unit_operations.manual.entry.mods",
            "gui.unit_operations.manual.entry.machines",
    };

    /** 「机器搭建」入口的下标 —— 它是两级的那一支（列表 → 某台机器）。 */
    private static final int MACHINES_ENTRY = 3;

    /** 「矿物」入口的下标 —— 内容页（键表在 {@link ManualLayout#mineralContentKeys()}）。 */
    private static final int MINERALS_ENTRY = 0;

    /** 「机制」入口的下标 —— 内容页（键表在 {@link ManualLayout#mechanicsContentKeys()}）。 */
    private static final int MECHANICS_ENTRY = 1;

    /**
     * <b>机器内容页标题</b>（26 页），顺序必须与 {@code ManualLayout.MACHINE_CONTENT_KEYS} 逐字对应
     * （自测第 41 组用「列表行数 = 机器页数」钉住两者等长）。
     */
    private static final String[] MACHINE_KEYS = {
            "gui.unit_operations.manual.machine.lithography",
            "gui.unit_operations.manual.machine.machine_tool",
            "gui.unit_operations.manual.machine.lathe",
            "gui.unit_operations.manual.machine.electrolysis_pool",
            "gui.unit_operations.manual.machine.chemistry_pool",
            "gui.unit_operations.manual.machine.bottling_station",
            "gui.unit_operations.manual.machine.develop_station",
            "gui.unit_operations.manual.machine.etch_station",
            "gui.unit_operations.manual.machine.package_station",
            "gui.unit_operations.manual.machine.mask_writer",
            "gui.unit_operations.manual.machine.chip_line",
            "gui.unit_operations.manual.machine.chip_line_upstream",
            "gui.unit_operations.manual.machine.chip_line_frontend",
            "gui.unit_operations.manual.machine.chip_line_mask",
            "gui.unit_operations.manual.machine.chip_line_backend",
            "gui.unit_operations.manual.machine.zone_refiner",
            "gui.unit_operations.manual.machine.crystal_puller",
            "gui.unit_operations.manual.machine.transistor_computer",
            "gui.unit_operations.manual.machine.research_system",
            "gui.unit_operations.manual.machine.minicomputer",
            "gui.unit_operations.manual.machine.computer_architecture",
            "gui.unit_operations.manual.machine.research_desk",
            "gui.unit_operations.manual.machine.endgame_materials",
            "gui.unit_operations.manual.machine.thermal_power",
            "gui.unit_operations.manual.machine.fuel_cell_plant",
            "gui.unit_operations.manual.machine.solar_pv_plant",
    };

    /** 当前入口：{@code -1} = 主页；{@code 0..3} = 第 i 个入口。 */
    private int section = -1;
    /** 当前机器（只在 {@link #MACHINES_ENTRY} 这一支下有意义）：{@code -1} = 列表页。 */
    private int machine = -1;
    /** 当前跨页下标（0 = 第一跨页；旧版的滚动位置改为翻页位置）。 */
    private int scroll;

    /** 书左沿（屏幕 x；书宽 {@link #SPREAD_W} 居中）。 */
    private int bookX;

    /** 原版翻页按钮（init 里按书位置创建；到头自动隐藏）。 */
    private PageButton backButton;
    private PageButton forwardButton;

    /** 分页缓存：(section, machine) → 跨页表；状态变化即失效（字体不变时宽度固定）。 */
    private int cachedSection = Integer.MIN_VALUE;
    private int cachedMachine = Integer.MIN_VALUE;
    private List<ManualBookPager.Spread> cachedSpreads = List.of();

    /** 标题 —— 界面上的字由书页自绘，这里给旁白 / 完成按钮用。 */
    public ManualScreen() {
        super(Component.translatable("gui.unit_operations.manual.title"));
    }

    @Override
    protected void init() {
        super.init();
        this.bookX = (this.width - SPREAD_W) / 2;
        this.backButton = this.addRenderableWidget(new PageButton(
                this.bookX + BACK_BUTTON_X, BOOK_TOP + BUTTON_Y, false, b -> turnPage(-1), true));
        this.forwardButton = this.addRenderableWidget(new PageButton(
                this.bookX + FORWARD_BUTTON_X, BOOK_TOP + BUTTON_Y, true, b -> turnPage(1), true));
        this.addRenderableWidget(Button.builder(CommonComponents.GUI_DONE, b -> this.onClose())
                .bounds(this.width / 2 - 100, 196, 200, 20).build());
        this.updatePageButtons();
    }

    // ══════════════════════════════════════════════════════════════════════
    //  当前是哪一页
    // ══════════════════════════════════════════════════════════════════════

    private boolean atHome() {
        return this.section < 0;
    }

    private boolean atMachineList() {
        return this.section == MACHINES_ENTRY && this.machine < 0;
    }

    /** 是不是「某台机器的内容页」（带正文与翻页）。 */
    private boolean atMachineContent() {
        return this.section == MACHINES_ENTRY && this.machine >= 0;
    }

    /** 是不是「矿物」内容页（与机器 / 机制内容页共用同一套书页与分页）。 */
    private boolean atMineralContent() {
        return this.section == MINERALS_ENTRY && this.machine < 0;
    }

    /** 是不是「机制」内容页（与机器 / 矿物内容页共用同一套书页与分页）。 */
    private boolean atMechanicsContent() {
        return this.section == MECHANICS_ENTRY && this.machine < 0;
    }

    /** 三支内容页任意一支（翻页 / 分页都按它分支）。 */
    private boolean atAnyContent() {
        return atMachineContent() || atMechanicsContent() || atMineralContent();
    }

    /**
     * 当前内容页的正文键表（<b>一个键 = 一个模块</b>）：
     * 矿物页读 {@link ManualLayout#mineralContentKeys()}、机制页读 {@link ManualLayout#mechanicsContentKeys()}、
     * 机器页读 {@link ManualLayout#contentKeys(int)}。
     */
    private String[] contentKeys() {
        if (atMineralContent()) {
            return ManualLayout.mineralContentKeys();
        }
        return atMechanicsContent()
                ? ManualLayout.mechanicsContentKeys()
                : ManualLayout.contentKeys(this.machine);
    }

    /** 当前页的标题翻译键（书页左上 running head；主页走书名键）。 */
    private String titleKey() {
        if (atHome()) {
            return "gui.unit_operations.manual.title";
        }
        if (this.section == MACHINES_ENTRY && this.machine >= 0) {
            return MACHINE_KEYS[this.machine];
        }
        return SECTION_KEYS[this.section];
    }

    /** 「返回」链接的文案键：机器内容页回列表；其余叶子页（含机器目录）回主页。 */
    private String backKey() {
        return atMachineContent() ? "gui.unit_operations.manual.back_list"
                : "gui.unit_operations.manual.back_home";
    }

    /** 手册文案的取用口径：<b>lang 优先，中文兜底第二</b>（{@link ManualLayout#fallbackText}）。 */
    private static Component manualComponent(String key) {
        String fallback = ManualLayout.fallbackText(key);
        return fallback == null
                ? Component.translatable(key)
                : Component.translatableWithFallback(key, fallback);
    }

    // ══════════════════════════════════════════════════════════════════════
    //  分页 / 翻页状态
    // ══════════════════════════════════════════════════════════════════════

    /**
     * 当前页的分页结果：内容页把 {@link #contentKeys()}（图片键原样、文字键取 lang 文本）交给
     * {@link ManualBookPager}（114px 宽、14 行/页、CJK 禁则、不孤行）再两页一组配成跨页；
     * 主页 / 机器目录 / 占位页固定 1 个跨页（书页另行自绘目录）。缓存按 (section, machine)。
     */
    private List<ManualBookPager.Spread> currentSpreads() {
        if (this.cachedSection == this.section && this.cachedMachine == this.machine
                && !this.cachedSpreads.isEmpty()) {
            return this.cachedSpreads;
        }
        List<ManualBookPager.Spread> spreads;
        if (atAnyContent()) {
            String[] keys = contentKeys();
            String[] modules = new String[keys.length];
            for (int i = 0; i < keys.length; i++) {
                modules[i] = ManualLayout.isImageKey(keys[i])
                        ? keys[i]
                        : manualComponent(keys[i]).getString();
            }
            spreads = ManualBookPager.toSpreads(
                    ManualBookPager.paginate(modules, s -> this.font.width(s)));
        } else {
            spreads = List.of(new ManualBookPager.Spread(
                    ManualBookPager.Page.blank(), ManualBookPager.Page.blank()));
        }
        this.cachedSection = this.section;
        this.cachedMachine = this.machine;
        this.cachedSpreads = spreads;
        return spreads;
    }

    /** 当前页总跨页数（非内容页恒 1）。 */
    private int totalSpreads() {
        return atAnyContent() ? Math.max(1, currentSpreads().size()) : 1;
    }

    /** 把跨页下标夹回 [0, totalSpreads-1]。 */
    private void clampScroll() {
        int max = Math.max(0, totalSpreads() - 1);
        if (this.scroll > max) {
            this.scroll = max;
        }
        if (this.scroll < 0) {
            this.scroll = 0;
        }
    }

    /** 翻页按钮可见性随跨页同步（到头隐藏，与原版 BookViewScreen 同口径）。 */
    private void updatePageButtons() {
        if (this.backButton == null || this.forwardButton == null) {
            return;
        }
        clampScroll();
        int total = totalSpreads();
        this.backButton.visible = this.scroll > 0;
        this.forwardButton.visible = this.scroll < total - 1;
    }

    /** 前后翻一跨页（原版 PageButton 自行播放翻页音效）。 */
    private void turnPage(int delta) {
        this.scroll += delta;
        clampScroll();
    }

    /** 章节 / 目录跳转的翻页音效（原版 BOOK_PAGE_TURN）。 */
    private void playPageTurn() {
        Minecraft mc = this.minecraft;
        if (mc != null) {
            mc.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.BOOK_PAGE_TURN, 1.0F));
        }
    }

    // ══════════════════════════════════════════════════════════════════════
    //  坐标换算：书内局部坐标（0,0 = 书左沿 / 书顶）
    // ══════════════════════════════════════════════════════════════════════

    private int bookLocalX(double screenX) {
        return (int) Math.floor(screenX - this.bookX);
    }

    private int bookLocalY(double screenY) {
        return (int) Math.floor(screenY - BOOK_TOP);
    }

    private boolean inRect(int x, int y, int rx, int ry, int rw, int rh) {
        return x >= rx && x < rx + rw && y >= ry && y < ry + rh;
    }

    // ══════════════════════════════════════════════════════════════════════
    //  绘制
    // ══════════════════════════════════════════════════════════════════════

    /**
     * <b>黑金书本底图</b>（对开双页，UV/坐标与原版书完全一致）：左页 = 书页水平镜像
     * （pose translate + scale(-1,1)），右页 = 书页原样（盖住书脊接缝）；两页都按原版
     * {@code blit(BOOK_LOCATION, x, y, 0, 0, 192, 192)}（贴图为 {@code unit_operations:textures/gui/manual_book_blackgold.png}）。
     */
    @Override
    public void renderBackground(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        this.renderTransparentBackground(g);
        int leftPageX = this.bookX + LEFT_PAGE_DX;
        int rightPageX = this.bookX + RIGHT_PAGE_DX;
        // 左页：水平镜像（原版书页的镜像副本）
        g.pose().pushPose();
        g.pose().translate(leftPageX + PAGE_W, BOOK_TOP, 0.0F);
        g.pose().scale(-1.0F, 1.0F, 1.0F);
        g.blit(BOOK_LOCATION, 0, 0, 0, 0, PAGE_W, PAGE_H);
        g.pose().popPose();
        // 右页：原样（在左页之后画：原版书脊压在左页镜像边的上面）
        g.blit(BOOK_LOCATION, rightPageX, BOOK_TOP, 0, 0, PAGE_W, PAGE_H);
    }

    /** 画完整一屏：书页（super）→ 页眉 / 页码 → 当前页内容（目录或正文跨页或占位）。 */
    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        clampScroll();
        updatePageButtons();
        super.render(g, mouseX, mouseY, partialTick);
        int tx = bookLocalX(mouseX);
        int ty = bookLocalY(mouseY);
        drawHeader(g);
        if (atHome()) {
            drawHome(g, tx, ty);
        } else if (atMachineList()) {
            drawMachineList(g, tx, ty);
        } else if (atAnyContent()) {
            drawMachineContent(g, tx, ty);
        } else {
            drawPlaceholder(g, tx, ty);
        }
    }

    /** 左页左上 running head（原章节名，截到 114px）+ 右页右上原版页码。 */
    private void drawHeader(GuiGraphics g) {
        if (!atHome()) {
            String title = ManualBookPager.truncate(
                    manualComponent(titleKey()).getString(), ManualBookPager.TEXT_WIDTH,
                    s -> this.font.width(s));
            g.drawString(this.font, title, this.bookX + LEFT_TEXT_X, BOOK_TOP + HEAD_Y,
                    COL_INK_SOFT, false);
        }
        Component indicator = Component.translatable("book.pageIndicator",
                this.scroll + 1, totalSpreads());
        g.drawString(this.font, indicator,
                this.bookX + INDICATOR_RIGHT_X - this.font.width(indicator),
                BOOK_TOP + HEAD_Y, COL_INK_SOFT, false);
    }

    /** 主页：左页 4 个可点章节入口（悬停底晕 + 下划线），右页题页（书名 + 黄铜装饰线）。 */
    private void drawHome(GuiGraphics g, int tx, int ty) {
        for (int i = 0; i < SECTION_KEYS.length; i++) {
            int rowY = HOME_ROW_Y0 + i * HOME_ROW_STEP;
            boolean hover = inRect(tx, ty, HOME_ROW_X, rowY, HOME_ROW_W, HOME_ROW_H);
            int labelY = ManualLayout.labelY(rowY, HOME_ROW_H);
            Component label = manualComponent(SECTION_KEYS[i]);
            if (hover) {
                hoverWash(g, HOME_ROW_X, rowY, HOME_ROW_W, HOME_ROW_H);
            }
            int color = hover ? COL_INK_HOVER : COL_INK;
            // 书签小方块（黄铜墨）
            g.fill(this.bookX + HOME_ROW_X + 6, BOOK_TOP + labelY + 3,
                    this.bookX + HOME_ROW_X + 9, BOOK_TOP + labelY + 6, COL_RULE);
            g.drawString(this.font, label, this.bookX + HOME_ROW_X + 14, BOOK_TOP + labelY,
                    color, false);
            if (hover) {
                underline(g, HOME_ROW_X + 14, labelY, this.font.width(label), color);
            }
        }
        // 右页题页：居中书名 + 双装饰线（右页纸心 local x=202）。
        Component title = manualComponent("gui.unit_operations.manual.title");
        int w = this.font.width(title);
        int titleY = 66;
        g.drawString(this.font, title, this.bookX + 202 - w / 2, BOOK_TOP + titleY, COL_INK, false);
        g.fill(this.bookX + 202 - 34, BOOK_TOP + titleY + 14,
                this.bookX + 202 + 34, BOOK_TOP + titleY + 15, COL_RULE);
        g.fill(this.bookX + 202 - 22, BOOK_TOP + titleY + 18,
                this.bookX + 202 + 22, BOOK_TOP + titleY + 19, COL_RULE);
    }

    /**
     * 机器目录：一跨页 26 行可点链接（左页 0..13、右页 14..25；每页 14 行槽 × 9px，与原版文字区同行距）；
     * 过长标题按像素宽度截断加省略号；左下角「返回主页」可点链接。
     */
    private void drawMachineList(GuiGraphics g, int tx, int ty) {
        for (int idx = 0; idx < MACHINE_KEYS.length && idx < ManualBookPager.LINES_PER_PAGE * 2; idx++) {
            int x = machineRowX(idx);
            int y = machineRowY(idx);
            boolean hover = inRect(tx, ty, x - 4, y - 1, ManualBookPager.TEXT_WIDTH + 8,
                    ManualBookPager.LINE_HEIGHT + 2);
            Component label = manualComponent(MACHINE_KEYS[idx]);
            String text = ManualBookPager.truncate(label.getString(),
                    ManualBookPager.TEXT_WIDTH, s -> this.font.width(s));
            if (hover) {
                hoverWash(g, x - 4, y - 1, ManualBookPager.TEXT_WIDTH + 8,
                        ManualBookPager.LINE_HEIGHT + 2);
            }
            int color = hover ? COL_INK_HOVER : COL_INK;
            g.drawString(this.font, text, this.bookX + x, BOOK_TOP + y, color, false);
            if (hover) {
                underline(g, x, y, this.font.width(text), color);
            }
        }
        drawParentLink(g, tx, ty);
    }

    /** 机器目录第 idx 行的书内 x（左 14 条在左页、右 12 条在右页）。 */
    private int machineRowX(int idx) {
        return idx < ManualBookPager.LINES_PER_PAGE ? LEFT_TEXT_X : RIGHT_TEXT_X;
    }

    /** 机器目录第 idx 行的书内文字顶 y。 */
    private int machineRowY(int idx) {
        int slot = idx % ManualBookPager.LINES_PER_PAGE;
        return TEXT_Y + slot * ManualBookPager.LINE_HEIGHT;
    }

    /**
     * 内容页：画当前跨页的左右两页（文字行 / 图片页），再画左下「返回」可点链接。
     * 坐标 {@code (tx, ty)} = 书内局部鼠标坐标（hover 用）。
     */
    private void drawMachineContent(GuiGraphics g, int tx, int ty) {
        List<ManualBookPager.Spread> spreads = currentSpreads();
        int idx = Math.max(0, Math.min(spreads.size() - 1, this.scroll));
        ManualBookPager.Spread spread = spreads.get(idx);
        drawPage(g, spread.left(), true);
        drawPage(g, spread.right(), false);
        drawParentLink(g, tx, ty);
    }

    /** 画一页：文字页逐行 drawString（棕墨）；图片页用 {@link ManualLayout#fitRect} 等比居中 114×114。 */
    private void drawPage(GuiGraphics g, ManualBookPager.Page page, boolean left) {
        int x = left ? LEFT_TEXT_X : RIGHT_TEXT_X;
        if (page.isImage()) {
            String key = page.imageKey();
            ResourceLocation tex = ResourceLocation.fromNamespaceAndPath(
                    com.rog.unit_operations.UnitOperations.MODID, ManualLayout.imageResourcePath(key));
            int srcW = ManualLayout.imageSourceWidth(key);
            int srcH = ManualLayout.imageSourceHeight(key);
            int[] fit = ManualLayout.fitRect(
                    new int[] {x, TEXT_Y, ManualBookPager.TEXT_WIDTH,
                            ManualBookPager.LINES_PER_PAGE * ManualBookPager.LINE_HEIGHT},
                    srcW, srcH);
            g.blit(tex, this.bookX + fit[0], BOOK_TOP + fit[1], fit[2], fit[3],
                    0.0F, 0.0F, srcW, srcH, srcW, srcH);
            return;
        }
        List<String> lines = page.lines();
        for (int i = 0; i < lines.size() && i < ManualBookPager.LINES_PER_PAGE; i++) {
            String line = lines.get(i);
            if (line.isEmpty()) {
                continue;
            }
            g.drawString(this.font, line, this.bookX + x,
                    BOOK_TOP + TEXT_Y + i * ManualBookPager.LINE_HEIGHT, COL_INK, false);
        }
    }

    /** 模组简介占位页：书页上居中显示原 placeholder 文案 + 左下「返回主页」链接。 */
    private void drawPlaceholder(GuiGraphics g, int tx, int ty) {
        Component text = manualComponent("gui.unit_operations.manual.placeholder");
        int w = this.font.width(text);
        g.drawString(this.font, text,
                this.bookX + LEFT_TEXT_X + (ManualBookPager.TEXT_WIDTH - w) / 2,
                BOOK_TOP + TEXT_Y + 40, COL_INK_SOFT, false);
        drawParentLink(g, tx, ty);
    }

    /** 左下角「返回」可点链接：黄铜小三角 + 文案（原 back_home / back_list 键），悬停底晕 + 下划线。 */
    private void drawParentLink(GuiGraphics g, int tx, int ty) {
        Component label = Component.translatable(backKey());
        boolean hover = inRect(tx, ty, PARENT_LINK_X, BUTTON_Y, PARENT_LINK_W, PARENT_LINK_H);
        int textY = ManualLayout.labelY(BUTTON_Y, PARENT_LINK_H);
        int color = hover ? COL_INK_HOVER : COL_INK;
        if (hover) {
            hoverWash(g, PARENT_LINK_X, BUTTON_Y, PARENT_LINK_W, PARENT_LINK_H);
        }
        int ax = this.bookX + PARENT_LINK_X;
        int ay = BOOK_TOP + BUTTON_Y + 5;
        g.fill(ax, ay + 2, ax + 5, ay + 3, COL_RULE);
        g.fill(ax + 1, ay + 1, ax + 5, ay + 4, COL_RULE);
        g.fill(ax + 2, ay, ax + 5, ay + 5, COL_RULE);
        g.drawString(this.font, label, this.bookX + PARENT_LINK_X + 8, BOOK_TOP + textY,
                color, false);
        if (hover) {
            underline(g, PARENT_LINK_X + 8, textY, this.font.width(label), color);
        }
    }

    /** 悬停底晕（淡黄铜半透明铺底，书内局部坐标）。 */
    private void hoverWash(GuiGraphics g, int x, int y, int w, int h) {
        g.fill(this.bookX + x, BOOK_TOP + y, this.bookX + x + w, BOOK_TOP + y + h, COL_HOVER_WASH);
    }

    /** 链接下划线（字形 8px 高，画在文字顶 +9 的 1px 墨线；书内局部坐标）。 */
    private void underline(GuiGraphics g, int x, int y, int w, int color) {
        g.fill(this.bookX + x, BOOK_TOP + y + 9, this.bookX + x + w, BOOK_TOP + y + 10, color);
    }

    // ══════════════════════════════════════════════════════════════════════
    //  交互
    // ══════════════════════════════════════════════════════════════════════

    /**
     * 左键：主页点入口 → 进章节；机器目录点行 → 进某台机器页；任意叶子页点左下「返回」链接 → 上一层。
     * 原版翻页按钮 / Done 按钮是 widgets，交给 {@code super.mouseClicked}。
     */
    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button == 0) {
            int tx = bookLocalX(mouseX);
            int ty = bookLocalY(mouseY);
            if (atHome()) {
                for (int i = 0; i < SECTION_KEYS.length; i++) {
                    int rowY = HOME_ROW_Y0 + i * HOME_ROW_STEP;
                    if (inRect(tx, ty, HOME_ROW_X, rowY, HOME_ROW_W, HOME_ROW_H)) {
                        this.section = i;
                        this.machine = -1;
                        this.scroll = 0;
                        playPageTurn();
                        return true;
                    }
                }
            } else if (atMachineList()) {
                for (int idx = 0; idx < MACHINE_KEYS.length
                        && idx < ManualBookPager.LINES_PER_PAGE * 2; idx++) {
                    int x = machineRowX(idx);
                    int y = machineRowY(idx);
                    if (inRect(tx, ty, x - 4, y - 1, ManualBookPager.TEXT_WIDTH + 8,
                            ManualBookPager.LINE_HEIGHT + 2)) {
                        this.machine = idx;
                        this.scroll = 0;
                        playPageTurn();
                        return true;
                    }
                }
                if (inRect(tx, ty, PARENT_LINK_X, BUTTON_Y, PARENT_LINK_W, PARENT_LINK_H)) {
                    goUpOneLevel();
                    return true;
                }
            } else if (inRect(tx, ty, PARENT_LINK_X, BUTTON_Y, PARENT_LINK_W, PARENT_LINK_H)) {
                // 内容页（矿物 / 机制 / 某台机器）与占位页：左下「返回」链接 → 上一层。
                goUpOneLevel();
                return true;
            }
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    /** 滚轮：翻一跨页（上滚减、下滚加），夹在合法区间里；单跨页不消费。 */
    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        if (scrollY != 0.0D && totalSpreads() > 1) {
            int before = this.scroll;
            this.scroll += scrollY > 0.0D ? -1 : 1;
            clampScroll();
            if (this.scroll != before) {
                playPageTurn();
            }
            return true;
        }
        return super.mouseScrolled(mouseX, mouseY, scrollX, scrollY);
    }

    /*
     * ESC 口径（2026-10-06 用户原话：「工法手册的 esc 是直接关书，而不是返回上级」，task-145 保持）：
     * 本类不覆写 keyPressed ⇒ ESC 落回原版 Screen#keyPressed 的
     * keyCode == 256 && shouldCloseOnEsc() → onClose()；逐层返回只走画出来的「返回」链接（goUpOneLevel）。
     */

    /** 往回走一层：机器内容页 → 机器目录 → 主页（唯一实现；状态转移在纯类 {@link ManualLayout#upOneLevel}）。 */
    private void goUpOneLevel() {
        int[] next = ManualLayout.upOneLevel(this.section, this.machine);
        this.section = next[0];
        this.machine = next[1];
        this.scroll = 0;
        playPageTurn();
    }

    /** ESC 允许直接关书（恒走纯函数 {@link ManualLayout#escClosesBook}；任何一层都关书）。 */
    @Override
    public boolean shouldCloseOnEsc() {
        return ManualLayout.escClosesBook(this.section);
    }
}
