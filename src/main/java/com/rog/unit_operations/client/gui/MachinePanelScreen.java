/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.gui;

import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.menu.MachinePanelLayout;
import com.rog.unit_operations.menu.ManualRunMenu;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;

/**
 * <b>5 类机器面板的共享外壳</b> —— 深色工业面板 + 原版物品栏框 + 1.0× 整屏（不再自动放大）。
 *
 * <h2>布局（与 19 工位同一套视觉语言）</h2>
 * <pre>
 *   机器面板   panelW × panelH（深色底板 + 边框 + 标题栏 + 分区）
 *   缝         10 px
 *   玩家物品栏 176 × 96（原版外观 #C6C6C6 + 原版槽位，独立框）
 * </pre>
 *
 * <h2>整屏缩放（照 {@code ProcessStationScreen} 的实现；2026-12-30 起不再放大）</h2>
 * 渲染期把 pose 平移 (leftPos, topPos) 并 scale(uiScale)，leftPos/topPos 临时归零，
 * 所有绘制 / 命中都在面板逻辑坐标里；鼠标事件先逆变换再交给父类。
 * 常规窗口 uiScale 恒为 1.0（物品栏与原版同尺寸）；窗口过小时按可用空间缩小，下限 0.8。
 *
 * <h2>子类只画机器区</h2>
 * 重写 {@link #drawMachine(GuiGraphics, int, int, int, int)}，用面板相对坐标
 * （0,0 = 面板左上角）画槽井 / 读条 / 罐 / 文本。
 */
public abstract class MachinePanelScreen<M extends AbstractContainerMenu>
        extends AbstractContainerScreen<M> {

    /** 整屏缩放上限：固定 1.0×（2026-12-30 用户要求物品栏普通大小，不再自动放大）。 */
    private static final float MAX_UI_SCALE = 1.0F;
    /** 窗口过小时的缩小下限（仅缩小适配，不放大；常规窗口恒为 1.0×）。 */
    private static final float MIN_UI_SCALE = 0.8F;
    /** 缩放后四周保留的屏幕像素边距。 */
    private static final int UI_MARGIN = 8;

    // ── 面板配色（与 19 工位色板同族）──────────────────────────────────────
    protected static final int COL_BORDER = 0xFF4C5C6C;
    protected static final int COL_BORDER_HI = 0xFF8997A6;
    protected static final int COL_PANEL_BG = 0xFF18202A;
    protected static final int COL_PANEL_BG2 = 0xFF222D3A;
    /** 主面板混合气成分副行字色（对 COL_PANEL_BG 9.28:1）。 */
    protected static final int COL_COMP = 0xFFC9C3AA;
    protected static final int COL_TITLE_BG = 0xFF2A3A4A;
    protected static final int COL_INK = 0xFF0D1013;
    protected static final int COL_WELL = 0xFF1C2630;
    protected static final int COL_BAR_BACK = 0xFF0D1013;
    protected static final int COL_CREAM = 0xFFEEE7C9;
    protected static final int COL_TEXT = 0xFFD6DEE6;
    protected static final int COL_SUB = 0xFF8A97A3;
    protected static final int COL_GREEN = 0xFF4E9A5A;
    protected static final int COL_GREEN_HI = 0xFF63C06C;
    protected static final int COL_BLUE = 0xFF4A86C8;
    protected static final int COL_BLUE_HI = 0xFF8FD0D4;
    protected static final int COL_AMBER = 0xFFD9A441;
    protected static final int COL_AMBER_HI = 0xFFEEA055;
    protected static final int COL_RED = 0xFFB24A26;
    protected static final int COL_RED_HI = 0xFFCF6230;

    // ── 原版物品栏取色（与 ProcessStationScreen 一致）──────────────────────
    private static final int VAN_PANEL = 0xFFC6C6C6;
    private static final int VAN_HI = 0xFFFFFFFF;
    private static final int VAN_LO = 0xFF555555;
    private static final int VAN_OUT = 0xFF000000;
    private static final int VAN_SLOT = 0xFF8B8B8B;
    private static final int VAN_SLOT_D = 0xFF373737;
    private static final int VAN_SLOT_L = 0xFFFFFFFF;

    protected final int panelW;
    protected final int panelH;
    protected final int invX;
    protected final int invY;

    /** 当前整屏缩放系数（init 按窗口逻辑尺寸重算；上限 1.0×，仅小窗口缩到 0.8×）。 */
    private float uiScale = 1.0F;
    /** 「开始 / 停止」toggle 是否 hover（renderBg 按逻辑鼠标坐标算出，render 里据此画 tooltip）。 */
    private boolean manualRunHover;

    protected MachinePanelScreen(M menu, Inventory inventory, Component title,
                                 int panelW, int panelH) {
        super(menu, inventory, title);
        this.panelW = panelW;
        this.panelH = panelH;
        this.invX = MachinePanelLayout.invX(panelW);
        this.invY = MachinePanelLayout.invY(panelH);
        this.imageWidth = panelW;
        this.imageHeight = MachinePanelLayout.screenHeight(panelH);
        // 标题由自绘标题栏显示，原版标题标签移出屏幕。
        this.titleLabelX = -1000;
        this.titleLabelY = -1000;
        this.inventoryLabelX = this.invX + MachinePanelLayout.INV_LABEL_X;
        this.inventoryLabelY = this.invY + MachinePanelLayout.INV_LABEL_Y;
    }

    @Override
    protected void init() {
        super.init();
        this.uiScale = computeUiScale();
        int scaledW = Math.round(this.imageWidth * this.uiScale);
        int scaledH = Math.round(this.imageHeight * this.uiScale);
        this.leftPos = (this.width - scaledW) / 2;
        this.topPos = (this.height - scaledH) / 2;
    }

    /** 窗口（逻辑 GUI 像素）容得下的缩放：上限 1.0×（不放大）、下限 0.8×（小窗口缩小适配）。 */
    private float computeUiScale() {
        if (this.imageWidth <= 0 || this.imageHeight <= 0) {
            return 1.0F;
        }
        float fitW = (this.width - UI_MARGIN) / (float) this.imageWidth;
        float fitH = (this.height - UI_MARGIN) / (float) this.imageHeight;
        return Math.max(MIN_UI_SCALE, Math.min(MAX_UI_SCALE, Math.min(fitW, fitH)));
    }

    /** 屏幕坐标 → 面板逻辑坐标（子类自绘控件命中用；缩放 / 居中逆变换）。 */
    protected double toLogicalX(double screenX) {
        return (screenX - this.leftPos) / (double) this.uiScale;
    }

    /** 屏幕坐标 → 面板逻辑坐标（纵轴）。 */
    protected double toLogicalY(double screenY) {
        return (screenY - this.topPos) / (double) this.uiScale;
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        int saveLeft = this.leftPos;
        int saveTop = this.topPos;
        float s = this.uiScale;
        int lmx = (int) Math.floor((mouseX - saveLeft) / (double) s);
        int lmy = (int) Math.floor((mouseY - saveTop) / (double) s);
        this.renderTransparentBackground(graphics);
        graphics.pose().pushPose();
        graphics.pose().translate((float) saveLeft, (float) saveTop, 0.0F);
        graphics.pose().scale(s, s, 1.0F);
        this.leftPos = 0;
        this.topPos = 0;
        try {
            super.render(graphics, lmx, lmy, partialTick);
        } finally {
            this.leftPos = saveLeft;
            this.topPos = saveTop;
            graphics.pose().popPose();
        }
        this.renderTooltip(graphics, mouseX, mouseY);
        if (this.manualRunHover && this.menu instanceof ManualRunMenu runMenu) {
            graphics.renderTooltip(this.font,
                    Component.translatable(ManualRunButton.tooltipKey(runMenu.isManualRunEnabled())),
                    mouseX, mouseY);
        }
    }

    /** 压暗已在 {@link #render} 的屏幕空间里做过；这里只画缩放 pose 内的背景。 */
    @Override
    public void renderBackground(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        this.renderBg(graphics, partialTick, mouseX, mouseY);
    }

    /**
     * 子类自绘控件的统一点击钩子（面板逻辑坐标）。
     *
     * <p>由 {@link #mouseClicked} 在缩放逆变换之后、原版槽位分发之前调用：
     * 返回 {@code true} 表示这次点击已被自绘控件消费（不再穿透到槽位 / 掉落物品）。
     * 默认不消费；需要按钮的子类重写本方法，并用 {@link #sendMenuButton(int)} 下发按钮号。
     */
    protected boolean handlePanelClick(double logicalX, double logicalY, int button) {
        return false;
    }

    /** 把面板按钮号发给服务端菜单（{@code clickMenuButton}）。 */
    protected void sendMenuButton(int buttonId) {
        if (this.minecraft != null && this.minecraft.gameMode != null) {
            this.minecraft.gameMode.handleInventoryButtonClick(this.menu.containerId, buttonId);
        }
    }

    // ── 手动运行 toggle（2026-12-30；物品栏标题行右侧，所有机器面板共用）──────────

    /**
     * 手动运行按钮左上角（面板逻辑坐标）：物品栏面板标题行右侧。
     * <p>跟随 {@code invX/invY} —— 气体/冶金机的动态面板高（熔铸炉 90 … 空分塔 218）与
     * 1.0× 缩放都自动适配，不写死任何面板高度。
     */
    protected int manualRunButtonX() {
        return this.invX + ManualRunButton.OFF_X;
    }

    /** 手动运行按钮左上角 y（面板逻辑坐标）。 */
    protected int manualRunButtonY() {
        return this.invY + ManualRunButton.OFF_Y;
    }

    /**
     * 画「开始 / 停止」toggle。由 {@link #renderBg} 在 {@code drawInventory} 之后调用；
     * <b>重写 renderBg 而不调 super 的子类（EndgameMachineScreen）必须在末尾显式调用本方法</b>。
     * 鼠标坐标是面板逻辑坐标（render 已做缩放 / 居中逆变换）。
     */
    protected void drawManualRunToggle(GuiGraphics g, int mouseX, int mouseY) {
        if (!(this.menu instanceof ManualRunMenu runMenu)) {
            this.manualRunHover = false;
            return;
        }
        int x = manualRunButtonX();
        int y = manualRunButtonY();
        boolean hover = !isManualRunOverlayObscured()
                && ManualRunButton.hit(x, y, mouseX, mouseY);
        this.manualRunHover = hover;
        ManualRunButton.draw(g, this.font, x, y, runMenu.isManualRunEnabled(), hover);
    }

    /**
     * 点「开始 / 停止」（面板逻辑坐标）：命中即向服务端菜单发
     * {@link ManualRunControl#BTN_TOGGLE} —— 服务端 {@code clickMenuButton} 再复核
     * {@code stillValid} 并改 BE 开关（客户端不直接改 BE）。
     */
    protected boolean handleManualRunClick(double lx, double ly, int button) {
        if (button != 0 || !(this.menu instanceof ManualRunMenu)
                || isManualRunOverlayObscured()) {
            return false;
        }
        if (!ManualRunButton.hit(manualRunButtonX(), manualRunButtonY(), lx, ly)) {
            return false;
        }
        sendMenuButton(ManualRunControl.BTN_TOGGLE);
        return true;
    }

    /** 模态 / 覆盖层盖住 toggle 时返回 true（子类按需重写；气体机分离模态即一例）。 */
    protected boolean isManualRunOverlayObscured() {
        return false;
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        double lx = toLogicalX(mouseX);
        double ly = toLogicalY(mouseY);
        int saveLeft = this.leftPos;
        int saveTop = this.topPos;
        this.leftPos = 0;
        this.topPos = 0;
        try {
            if (handleManualRunClick(lx, ly, button)) {
                return true;
            }
            if (handlePanelClick(lx, ly, button)) {
                return true;
            }
            return super.mouseClicked(lx, ly, button);
        } finally {
            this.leftPos = saveLeft;
            this.topPos = saveTop;
        }
    }

    @Override
    public boolean mouseReleased(double mouseX, double mouseY, int button) {
        double lx = toLogicalX(mouseX);
        double ly = toLogicalY(mouseY);
        int saveLeft = this.leftPos;
        int saveTop = this.topPos;
        this.leftPos = 0;
        this.topPos = 0;
        try {
            return super.mouseReleased(lx, ly, button);
        } finally {
            this.leftPos = saveLeft;
            this.topPos = saveTop;
        }
    }

    @Override
    public boolean mouseDragged(double mouseX, double mouseY, int button, double dragX,
                                double dragY) {
        double lx = toLogicalX(mouseX);
        double ly = toLogicalY(mouseY);
        float s = this.uiScale;
        int saveLeft = this.leftPos;
        int saveTop = this.topPos;
        this.leftPos = 0;
        this.topPos = 0;
        try {
            return super.mouseDragged(lx, ly, button, dragX / s, dragY / s);
        } finally {
            this.leftPos = saveLeft;
            this.topPos = saveTop;
        }
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        double lx = toLogicalX(mouseX);
        double ly = toLogicalY(mouseY);
        int saveLeft = this.leftPos;
        int saveTop = this.topPos;
        this.leftPos = 0;
        this.topPos = 0;
        try {
            return super.mouseScrolled(lx, ly, scrollX, scrollY);
        } finally {
            this.leftPos = saveLeft;
            this.topPos = saveTop;
        }
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 背景层
    // ═══════════════════════════════════════════════════════════════════════

    @Override
    protected void renderBg(GuiGraphics g, float partialTick, int mouseX, int mouseY) {
        int ox = this.leftPos;
        int oy = this.topPos;
        drawPanel(g, ox, oy);
        drawMachine(g, ox, oy, mouseX, mouseY);
        drawInventory(g, ox + this.invX, oy + this.invY);
        drawManualRunToggle(g, mouseX, mouseY);
    }

    /** 子类画机器区（槽井 / 读条 / 文本；坐标为面板相对坐标）。 */
    protected abstract void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY);

    // ── 面板皮肤 hooks（2026-12-31；默认值 = 原常量 / 原行为，其它屏幕逐像素不变）──────

    /** 面板外框色（默认 {@link #COL_BORDER}）。 */
    protected int panelBorderColor() {
        return COL_BORDER;
    }

    /** 面板内底色（默认 {@link #COL_PANEL_BG}）。 */
    protected int panelBackgroundColor() {
        return COL_PANEL_BG;
    }

    /** 标题栏底色（默认 {@link #COL_TITLE_BG}）。 */
    protected int panelTitleBarColor() {
        return COL_TITLE_BG;
    }

    /** 标题栏下分隔线色（默认 {@link #COL_BORDER_HI}）。 */
    protected int panelTitleRuleColor() {
        return COL_BORDER_HI;
    }

    /** 标题文字色（默认 {@link #COL_CREAM}）。 */
    protected int panelTitleTextColor() {
        return COL_CREAM;
    }

    /** 标题文字左边距（面板相对坐标；默认 8；留出左侧图标位时可覆写为 20）。 */
    protected int panelTitleX() {
        return 8;
    }

    /**
     * 面板装饰（默认空）：在标题栏 / 分隔线之后、标题文字之前调用；
     * 坐标 {@code (ox, oy)} = 面板左上角（屏幕坐标）。子类可在此用 {@link #fill} 画小图标。
     */
    protected void drawPanelDecoration(GuiGraphics g, int ox, int oy) {
    }

    /** 槽井外框色（默认 {@link #COL_BORDER}）。 */
    protected int slotBorderColor() {
        return COL_BORDER;
    }

    /** 槽内墨色（默认 {@link #COL_INK}）。 */
    protected int slotInkColor() {
        return COL_INK;
    }

    /** 槽井底色（默认 {@link #COL_WELL}）。 */
    protected int slotWellColor() {
        return COL_WELL;
    }

    private void drawPanel(GuiGraphics g, int ox, int oy) {
        fill(g, ox, oy, this.panelW, this.panelH, panelBorderColor());
        fill(g, ox + 1, oy + 1, this.panelW - 2, this.panelH - 2, panelBackgroundColor());
        // 标题栏（y 2..13）
        fill(g, ox + 2, oy + 2, this.panelW - 4, 12, panelTitleBarColor());
        fill(g, ox + 2, oy + 13, this.panelW - 4, 1, panelTitleRuleColor());
        drawPanelDecoration(g, ox, oy);
        drawText(g, this.title.getString(), ox + panelTitleX(), oy + 3, panelTitleTextColor(),
                1.0F, 0);
    }

    // ── 玩家物品栏（原版外观，与 ProcessStationScreen 逐像素同款）──────────

    private void drawInventory(GuiGraphics g, int x, int y) {
        int w = MachinePanelLayout.INV_W;
        int h = MachinePanelLayout.INV_H;
        fillSpans(g, x, y, w, h, 2, VAN_OUT);
        fillSpans(g, x + 1, y + 1, w - 2, h - 2, 1, VAN_LO);
        fillSpans(g, x + 1, y + 1, w - 2, h - 3, 1, VAN_HI);
        fillSpans(g, x + 2, y + 2, w - 4, h - 4, 2, VAN_PANEL);
        for (int r = 0; r < 3; r++) {
            for (int c = 0; c < 9; c++) {
                vanillaSlot(g, x + MachinePanelLayout.INV_COL_X - 1 + c * 18,
                        y + MachinePanelLayout.INV_ROW_Y - 1 + r * 18);
            }
        }
        for (int c = 0; c < 9; c++) {
            vanillaSlot(g, x + MachinePanelLayout.INV_COL_X - 1 + c * 18,
                    y + MachinePanelLayout.INV_HOTBAR_Y - 1);
        }
    }

    private void vanillaSlot(GuiGraphics g, int x, int y) {
        fill(g, x, y, 18, 18, VAN_SLOT);
        fill(g, x, y, 18, 1, VAN_SLOT_D);
        fill(g, x, y, 1, 18, VAN_SLOT_D);
        fill(g, x + 1, y + 17, 17, 1, VAN_SLOT_L);
        fill(g, x + 17, y + 1, 1, 17, VAN_SLOT_L);
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 绘制原语（子类共用）
    // ═══════════════════════════════════════════════════════════════════════

    /** 纯色矩形（面板相对坐标）。 */
    protected void fill(GuiGraphics g, int x, int y, int w, int h, int argb) {
        if (w <= 0 || h <= 0) {
            return;
        }
        g.fill(x, y, x + w, y + h, argb);
    }

    private void fillSpans(GuiGraphics g, int x, int y, int w, int h, int cut, int color) {
        for (int i = 0; i < h; i++) {
            int c = Math.min(cut, Math.min(i, Math.min(h - 1 - i, (w - 1) / 2)));
            int xa = x + c;
            int xb = x + w - c;
            if (xb > xa) {
                fill(g, xa, y + i, xb - xa, 1, color);
            }
        }
    }

    /** 槽井：画在菜单 Slot 坐标 (slotX, slotY) 的槽位底下（slotX-1..slotX+16）。 */
    protected void drawSlotWell(GuiGraphics g, int slotX, int slotY) {
        int x = slotX - 1;
        int y = slotY - 1;
        fill(g, x, y, 18, 18, slotBorderColor());
        fill(g, x + 1, y + 1, 16, 16, slotInkColor());
        fill(g, x + 2, y + 2, 14, 14, slotWellColor());
    }

    /** 进度 / 能量 / 罐读数条（默认 1.0 字号，条高建议 ≥ 11）。 */
    protected void drawBar(GuiGraphics g, int x, int y, int w, int h, float frac, int color,
                           int hi, String label, String right) {
        drawBar(g, x, y, w, h, frac, color, hi, label, right, 1.0F);
    }

    /** 紧凑读数条（textScale &lt; 1 时用于 10px 高的罐行）。 */
    protected void drawBar(GuiGraphics g, int x, int y, int w, int h, float frac, int color,
                           int hi, String label, String right, float textScale) {
        fill(g, x, y, w, h, COL_INK);
        fill(g, x + 1, y + 1, w - 2, h - 2, COL_BAR_BACK);
        float f = clamp01(frac);
        int fw = Math.round((w - 2) * f);
        if (fw > 0) {
            fill(g, x + 1, y + 1, fw, h - 2, color);
            fill(g, x + 1, y + 1, fw, 1, hi);
        }
        int ty = Math.round(y + (h - 9.0F * textScale) / 2.0F);
        if (label != null && !label.isEmpty()) {
            drawTextClipped(g, label, x + 3, ty, COL_CREAM, textScale, 0,
                    Math.max(4.0F, (w - 6) * (right == null || right.isEmpty() ? 1.0F : 0.6F)));
        }
        if (right != null && !right.isEmpty()) {
            drawText(g, right, x + w - 3, ty, COL_CREAM, textScale, 2);
        }
    }

    /** 标准文本（可缩放 / 对齐 0 左 1 中 2 右）。 */
    protected void drawText(GuiGraphics g, String s, float x, float y, int color, float scale,
                            int align) {
        if (s == null || s.isEmpty()) {
            return;
        }
        if (scale == 1.0F) {
            int w = this.font.width(s);
            float dx = align == 1 ? -w / 2.0F : (align == 2 ? -w : 0.0F);
            g.drawString(this.font, s, Math.round(x + dx), Math.round(y), color & 0xFFFFFF, false);
            return;
        }
        g.pose().pushPose();
        g.pose().translate(x, y, 0.0F);
        g.pose().scale(scale, scale, 1.0F);
        int w = this.font.width(s);
        float dx = align == 1 ? -w / 2.0F : (align == 2 ? -w : 0.0F);
        g.drawString(this.font, s, Math.round(dx), 0, color & 0xFFFFFF, false);
        g.pose().popPose();
    }

    /** 左对齐 / 右对齐的裁剪文本（超宽用省略截断）。 */
    protected void drawTextClipped(GuiGraphics g, String s, float x, float y, int color,
                                   float scale, int align, float maxWidth) {
        if (s == null || s.isEmpty()) {
            return;
        }
        float sc = scale <= 0.0F ? 1.0F : scale;
        int unscaledMax = Math.max(1, (int) (maxWidth / sc));
        String clipped = this.font.plainSubstrByWidth(s, unscaledMax);
        drawText(g, clipped, x, y, color, sc, align);
    }

    /** 自动换行文本（按字符宽度断行）；返回下一行 y。 */
    protected int drawWrappedText(GuiGraphics g, String s, int x, int y, int maxWidth, int color,
                                  int lineHeight) {
        if (s == null || s.isEmpty()) {
            return y;
        }
        String rest = s;
        while (!rest.isEmpty()) {
            String line = this.font.plainSubstrByWidth(rest, maxWidth);
            if (line.isEmpty()) {
                line = rest.substring(0, 1);
            }
            g.drawString(this.font, line, x, y, color & 0xFFFFFF, false);
            rest = rest.substring(line.length());
            y += lineHeight;
        }
        return y;
    }

    /** 0..1 进度比例（max ≤ 0 视为 0）。 */
    protected static float ratio(int value, int max) {
        return max <= 0 ? 0.0F : clamp01(value / (float) max);
    }

    protected static float clamp01(float v) {
        return v < 0.0F ? 0.0F : (v > 1.0F ? 1.0F : v);
    }

    protected static String pct(int value, int max) {
        return max <= 0 ? "—" : Math.round(100.0F * clamp01(value / (float) max)) + "%";
    }
}
