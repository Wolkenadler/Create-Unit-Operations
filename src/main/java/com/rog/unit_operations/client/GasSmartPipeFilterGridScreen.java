/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.ArrayList;
import java.util.List;

import com.rog.unit_operations.client.widget.FluidChoiceTrack;
import com.rog.unit_operations.client.widget.GasChoiceGrid;
import com.rog.unit_operations.gas.network.GasSmartPipeFilter;
import com.rog.unit_operations.menu.GasSmartPipeFilterMenu;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.resources.language.I18n;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;
import org.lwjgl.glfw.GLFW;

/**
 * <b>智能气体管「气体过滤」选气网格屏（方案 C v2.1）</b> ——
 * 4 列 × 5 行格（每页 {@link GasChoiceGrid#CAPACITY} 格）+ 顶部搜索框 + 读数框 + 翻页行。
 *
 * <h2>几何 / 分页 / 搜索只有一个真值源</h2>
 * 所有坐标、分页公式与搜索匹配都读纯类 {@link GasChoiceGrid}（零 MC import，离线自测直接
 * 跑它）；配色读共用调色板 {@link FluidChoiceTrack#PALETTE_GAS}（本类不写颜色字面量）。
 * 档位总数读 {@link GasSmartPipeFilter#count()}（v2.1 = 19：0 全部 + 18 纯气；**不写死 20**）。
 *
 * <h2>选择走「按钮号」，读走「真值源」</h2>
 * 点格 / Enter 唯一命中都调 {@link #commit(int)} ⇒
 * {@code handleInventoryButtonClick(containerId, 全局下标)} ⇒ 菜单 {@code clickMenuButton}
 * ⇒ {@link GasSmartPipeFilterMenu#select(int)} ⇒ BE {@code setFilterGas}。
 * 高亮与读数只读 {@link GasSmartPipeFilterMenu#selectedIndex()}（服务端 DataSlot），
 * 本类<b>不存</b>选中项（不做乐观置位）。
 *
 * <h2>没有物品槽 / 没有 tooltip</h2>
 * 本屏不挂 {@code Slot}、不加 tooltip（1.21.1 {@code AbstractContainerScreen#render}
 * 不会替调用方画 tooltip；没有 tooltip 就没有那一句）。
 */
public class GasSmartPipeFilterGridScreen extends AbstractContainerScreen<GasSmartPipeFilterMenu> {

    /** 面板标题。 */
    public static final String TITLE_KEY = "gui.unit_operations.gas_smart_pipe_filter.title";

    /** 「要过滤的气体」（旧滑块屏的标签行键，网格屏不再画这一行，键保留）。 */
    public static final String LABEL_KEY = "gui.unit_operations.gas_smart_pipe_filter.label";

    /** 「当前选中」读数标签。 */
    public static final String CURRENT_KEY = "gui.unit_operations.gas_smart_pipe_filter.current";

    /** 读数标签与全名之间的冒号。 */
    public static final String COLON_KEY = "gui.unit_operations.gas_smart_pipe_filter.colon";

    /** 底部提示（单页）。 */
    public static final String HINT_KEY = "gui.unit_operations.gas_smart_pipe_filter.hint";

    /** 底部提示（多页，有翻页行时）。 */
    public static final String HINT_PAGED_KEY = "gui.unit_operations.gas_smart_pipe_filter.hint_paged";

    /** 「关闭」按钮。 */
    public static final String CLOSE_KEY = "gui.unit_operations.gas_smart_pipe_filter.close";

    /** 搜索框占位文字。 */
    public static final String SEARCH_KEY = "gui.unit_operations.gas_smart_pipe_filter.search";

    /** 搜索无匹配时凹槽中央的空态文字。 */
    public static final String EMPTY_KEY = "gui.unit_operations.gas_smart_pipe_filter.empty";

    /** 短名键前缀（{@code gui.unit_operations.fluid_short.<ns>.<path>}；缺键回落 fluid_type 全名）。 */
    public static final String SHORT_KEY_PREFIX = "gui.unit_operations.fluid_short.";

    /** 面板基数高（单页 194；多页 +14 由 {@link GasChoiceGrid#panelH(int, int)} 算）。 */
    public static final int BASE_H = GasChoiceGrid.PANEL_H;

    /** 搜索查询串（客户端过滤，不提交）。 */
    private String query = "";

    /** 搜索框是否聚焦（聚焦时吞 keyInventory、接收字符 / 退格 / Enter）。 */
    private boolean searchFocused;

    /** 当前页（0 起；查询变化归 0；每次打开按选中项所在页初始化）。 */
    private int page;

    /** 指针悬停的本页格位（{@code -1} = 不在任何格上）。 */
    private int hoverPos = -1;

    public GasSmartPipeFilterGridScreen(GasSmartPipeFilterMenu menu, Inventory inventory,
                                        Component title) {
        super(menu, inventory, title);
        this.imageWidth = GasChoiceGrid.PANEL_W;
        this.imageHeight = GasChoiceGrid.panelH(GasChoiceGrid.PANEL_H, menu.count());
        this.titleLabelX = 0;
        this.titleLabelY = 0;
        this.inventoryLabelY = -1000;
        int selected = menu.selectedIndex();
        this.page = selected >= 0 ? GasChoiceGrid.pageOf(selected) : 0;
    }

    // ══════════════════════════════════════════════════════════════════
    //  档位数据（全部动态；不写死 19 / 20）
    // ══════════════════════════════════════════════════════════════════

    /** 档位总数（{@link GasSmartPipeFilter#count()} = 全部 + 纯气；v2.1 = 19）。 */
    public int total() {
        return GasSmartPipeFilter.count();
    }

    /** 当前查询下的命中下标（按原序；空查询 = 全部）。 */
    private List<Integer> visible() {
        return GasChoiceGrid.filter(this.query, total(), this::haystack);
    }

    /**
     * 第 {@code index} 档的命中字段：全名、短名（化学式）、id 路径（下划线→空格）、id 路径；
     * 0 号「全部」固定为 {@code [全部/All, 全部/All, "none", "gas smart pipe none"]}。
     */
    public List<String> haystack(int index) {
        List<String> out = new ArrayList<>(4);
        if (index == GasSmartPipeFilter.NONE_INDEX) {
            String none = Component.translatable(GasSmartPipeFilter.NONE_NAME_KEY).getString();
            out.add(none);
            out.add(none);
            out.add("none");
            out.add("gas smart pipe none");
            return out;
        }
        ResourceLocation id = this.menu.optionAt(index);
        if (id == null) {
            return out;
        }
        out.add(Component.translatable("fluid_type." + id.getNamespace() + "." + id.getPath())
                .getString());
        out.add(optionShortName(index).getString());
        String path = id.getPath();
        out.add(path.replace('_', ' '));
        out.add(path);
        return out;
    }

    /** 格内短名：0 号「全部」；其它 {@code fluid_short.*}（缺键回落 {@code fluid_type.*} 全名）。 */
    public Component optionShortName(int index) {
        if (index == GasSmartPipeFilter.NONE_INDEX) {
            return Component.translatable(GasSmartPipeFilter.NONE_NAME_KEY);
        }
        ResourceLocation id = this.menu.optionAt(index);
        if (id == null) {
            return Component.empty();
        }
        String shortKey = SHORT_KEY_PREFIX + id.getNamespace() + "." + id.getPath();
        return Component.translatable(I18n.exists(shortKey) ? shortKey
                : "fluid_type." + id.getNamespace() + "." + id.getPath());
    }

    /** 读数框全名：0 号「全部」；其它 {@code fluid_type.*} 全名。 */
    public Component optionFullName(int index) {
        if (index == GasSmartPipeFilter.NONE_INDEX) {
            return Component.translatable(GasSmartPipeFilter.NONE_NAME_KEY);
        }
        ResourceLocation id = this.menu.optionAt(index);
        if (id == null) {
            return Component.empty();
        }
        return Component.translatable("fluid_type." + id.getNamespace() + "." + id.getPath());
    }

    // ══════════════════════════════════════════════════════════════════
    //  坐标换算
    // ══════════════════════════════════════════════════════════════════

    private int panelX(double mouseX) {
        return (int) Math.floor(mouseX - this.leftPos);
    }

    private int panelY(double mouseY) {
        return (int) Math.floor(mouseY - this.topPos);
    }

    private boolean inPanel(double mouseX, double mouseY) {
        int px = panelX(mouseX);
        int py = panelY(mouseY);
        return px >= 0 && px < GasChoiceGrid.PANEL_W && py >= 0 && py < this.imageHeight;
    }

    // ══════════════════════════════════════════════════════════════════
    //  提交（唯一写入口）
    // ══════════════════════════════════════════════════════════════════

    /**
     * 把档位全局下标发给服务端（按钮号 = 下标）。与当前选中相同就不发；
     * 不在这里改任何「界面选中项」——高亮读 {@code menu.selectedIndex()}。
     */
    private void commit(int index) {
        if (index < 0 || index >= total()) {
            return;
        }
        if (index == this.menu.selectedIndex()) {
            return;
        }
        if (this.minecraft == null || this.minecraft.gameMode == null) {
            return;
        }
        this.minecraft.gameMode.handleInventoryButtonClick(this.menu.containerId, index);
    }

    // ══════════════════════════════════════════════════════════════════
    //  交互：点 / 滚轮 / 键盘 / 字符
    // ══════════════════════════════════════════════════════════════════

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button == 0 && inPanel(mouseX, mouseY)) {
            int px = panelX(mouseX);
            int py = panelY(mouseY);
            int total = total();
            if (GasChoiceGrid.contains(GasChoiceGrid.closeRect(BASE_H), px, py)) {
                this.onClose();
                return true;
            }
            if (GasChoiceGrid.contains(GasChoiceGrid.searchRect(), px, py)) {
                this.searchFocused = true;
                return true;
            }
            List<Integer> visible = visible();
            int pages = GasChoiceGrid.pageCount(visible.size());
            int clamped = GasChoiceGrid.clampPage(this.page, visible.size());
            this.page = clamped;
            if (GasChoiceGrid.pagerVisible(total)) {
                int hit = GasChoiceGrid.pagerArrowAt(px, py, BASE_H);
                if (hit == 0) {
                    if (clamped > 0) {
                        this.page = clamped - 1;
                    }
                    return true;
                }
                if (hit == 1) {
                    if (clamped < pages - 1) {
                        this.page = clamped + 1;
                    }
                    return true;
                }
            }
            int pos = GasChoiceGrid.tileAt(px, py);
            if (pos >= 0 && pos < GasChoiceGrid.pageOnPage(visible.size(), clamped)) {
                commit(visible.get(GasChoiceGrid.globalIndex(clamped, pos)));
                this.searchFocused = false;
                return true;
            }
            this.searchFocused = false;
            return true;
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        int total = total();
        if (GasChoiceGrid.pagerVisible(total) && scrollY != 0 && inPanel(mouseX, mouseY)) {
            List<Integer> visible = visible();
            int pages = GasChoiceGrid.pageCount(visible.size());
            int clamped = GasChoiceGrid.clampPage(this.page, visible.size());
            if (scrollY > 0 && clamped > 0) {
                this.page = clamped - 1;
            } else if (scrollY < 0 && clamped < pages - 1) {
                this.page = clamped + 1;
            } else {
                this.page = clamped;
            }
            return true;
        }
        return super.mouseScrolled(mouseX, mouseY, scrollX, scrollY);
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (keyCode == GLFW.GLFW_KEY_PAGE_UP || keyCode == GLFW.GLFW_KEY_PAGE_DOWN) {
            int total = total();
            if (GasChoiceGrid.pagerVisible(total)) {
                List<Integer> visible = visible();
                int pages = GasChoiceGrid.pageCount(visible.size());
                int clamped = GasChoiceGrid.clampPage(this.page, visible.size());
                if (keyCode == GLFW.GLFW_KEY_PAGE_UP && clamped > 0) {
                    this.page = clamped - 1;
                } else if (keyCode == GLFW.GLFW_KEY_PAGE_DOWN && clamped < pages - 1) {
                    this.page = clamped + 1;
                } else {
                    this.page = clamped;
                }
                return true;
            }
        }
        if (this.searchFocused && this.minecraft != null
                && this.minecraft.options.keyInventory.matches(keyCode, scanCode)) {
            return true;                     // 聚焦时吞 E，防止关屏
        }
        if (keyCode == GLFW.GLFW_KEY_ESCAPE) {
            if (!this.query.isEmpty() || this.searchFocused) {
                this.query = "";
                this.searchFocused = false;
                this.page = 0;
                return true;
            }
            this.onClose();
            return true;
        }
        if (this.searchFocused) {
            if (keyCode == GLFW.GLFW_KEY_BACKSPACE) {
                if (!this.query.isEmpty()) {
                    this.query = this.query.substring(0, this.query.length() - 1);
                    this.page = 0;
                }
                return true;
            }
            if (keyCode == GLFW.GLFW_KEY_ENTER || keyCode == GLFW.GLFW_KEY_KP_ENTER) {
                List<Integer> visible = visible();
                if (visible.size() == 1) {   // 唯一命中（数全部过滤结果，不是当前页）
                    commit(visible.get(0));
                    this.searchFocused = false;
                }
                return true;
            }
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    @Override
    public boolean charTyped(char codePoint, int modifiers) {
        if (!this.searchFocused) {
            return super.charTyped(codePoint, modifiers);
        }
        if (codePoint < 32 || codePoint == 127
                || this.query.length() >= GasChoiceGrid.SEARCH_MAX_LEN) {
            return true;
        }
        this.query = this.query + codePoint;
        this.page = 0;
        return true;
    }

    // ══════════════════════════════════════════════════════════════════
    //  画（背景层：面板 / 搜索框 / 凹槽 / 格 / 读数框 / 关闭 / 翻页箭头）
    // ══════════════════════════════════════════════════════════════════

    @Override
    protected void renderBg(GuiGraphics g, float partialTick, int mouseX, int mouseY) {
        FluidChoiceTrack.Palette p = FluidChoiceTrack.PALETTE_GAS;
        int total = total();
        int panelH = GasChoiceGrid.panelH(BASE_H, total);
        int edgeW = GasChoiceGrid.EDGE;
        int px = panelX(mouseX);
        int py = panelY(mouseY);
        boolean inside = px >= 0 && py >= 0 && px < GasChoiceGrid.PANEL_W && py < panelH;

        List<Integer> visible = visible();
        int pages = GasChoiceGrid.pageCount(visible.size());
        int clamped = GasChoiceGrid.clampPage(this.page, visible.size());
        int onPage = GasChoiceGrid.pageOnPage(visible.size(), clamped);
        this.hoverPos = -1;
        if (inside) {
            int pos = GasChoiceGrid.tileAt(px, py);
            if (pos >= 0 && pos < onPage) {
                this.hoverPos = pos;
            }
        }

        // 外描边 / 面板面 / 左上高光 / 标题带
        box(g, 0, 0, GasChoiceGrid.PANEL_W, panelH, p.edgeColor());
        box(g, edgeW, edgeW, GasChoiceGrid.PANEL_W - 2 * edgeW, panelH - 2 * edgeW,
                p.panelFace());
        box(g, edgeW, edgeW, GasChoiceGrid.PANEL_W - 2 * edgeW, 1, p.panelHi());
        box(g, edgeW, edgeW, 1, panelH - 2 * edgeW, p.panelHi());
        box(g, edgeW, edgeW, GasChoiceGrid.PANEL_W - 2 * edgeW, GasChoiceGrid.TITLE_H,
                p.titleBg());

        // 搜索框（聚焦 / 悬停换高亮边）
        int[] search = GasChoiceGrid.searchRect();
        box(g, search[0], search[1], search[2], search[3], p.currentBg());
        outline(g, search, p.currentEdge());
        if (this.searchFocused || (inside && GasChoiceGrid.contains(search, px, py))) {
            outline(g, search, p.selectEdge());
        }

        // 网格凹槽 + 上/左内阴影
        int[] groove = GasChoiceGrid.gridGrooveRect();
        box(g, groove[0], groove[1], groove[2], groove[3], p.groove());
        box(g, groove[0], groove[1], groove[2], 1, p.grooveShadow());
        box(g, groove[0], groove[1], 1, groove[3], p.grooveShadow());

        // 格（本页的 onPage 个）
        int selected = this.menu.selectedIndex();
        int start = clamped * GasChoiceGrid.CAPACITY;
        for (int pos = 0; pos < onPage; pos++) {
            int idx = visible.get(start + pos);
            int[] t = GasChoiceGrid.tileRect(pos);
            boolean on = idx == selected;
            boolean hov = pos == this.hoverPos;
            box(g, t[0], t[1], t[2], t[3], on ? p.select() : p.slot());
            outline(g, t, (on || hov) ? p.selectEdge() : p.slotEdge());
        }

        // 读数框 + 色片
        int[] current = GasChoiceGrid.currentRect();
        box(g, current[0], current[1], current[2], current[3], p.currentBg());
        outline(g, current, p.currentEdge());
        int[] swatch = GasChoiceGrid.swatchRect();
        int chip = selected >= 0 ? GasSmartPipeFilter.chipColor(selected) : 0;
        if (chip != 0) {
            box(g, swatch[0], swatch[1], swatch[2], swatch[3], chip);
        }
        outline(g, swatch, p.edgeColor());

        // 「关闭」按钮
        int[] close = GasChoiceGrid.closeRect(BASE_H);
        box(g, close[0], close[1], close[2], close[3], p.btn());
        outline(g, close, p.btnEdge());

        // 翻页行（仅多页；箭头可点 = COL_PAGER，到头 = COL_PAGER_ON）
        if (GasChoiceGrid.pagerVisible(total)) {
            drawArrow(g, GasChoiceGrid.pagerPrevRect(BASE_H), true,
                    clamped > 0 ? p.pager() : p.pagerOn());
            drawArrow(g, GasChoiceGrid.pagerNextRect(BASE_H), false,
                    clamped < pages - 1 ? p.pager() : p.pagerOn());
        }
    }

    // ══════════════════════════════════════════════════════════════════
    //  画（文字层）
    // ══════════════════════════════════════════════════════════════════

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        FluidChoiceTrack.Palette p = FluidChoiceTrack.PALETTE_GAS;
        int total = total();
        List<Integer> visible = visible();
        int pages = GasChoiceGrid.pageCount(visible.size());
        int clamped = GasChoiceGrid.clampPage(this.page, visible.size());
        int selected = this.menu.selectedIndex();

        // 标题
        g.drawString(this.font, Component.translatable(TITLE_KEY),
                GasChoiceGrid.TITLE_X, GasChoiceGrid.TITLE_Y, p.titleText(), false);

        // 搜索框：查询 / 占位 / 光标 + 命中/总数（仅查询非空）
        int sx = GasChoiceGrid.SEARCH_X + GasChoiceGrid.SEARCH_TEXT_INSET;
        int sy = GasChoiceGrid.SEARCH_Y + (GasChoiceGrid.SEARCH_H - 8) / 2;
        if (!this.query.isEmpty()) {
            g.drawString(this.font, this.query, sx, sy, p.label(), false);
            if (this.searchFocused) {
                int cursorX = sx + this.font.width(this.query) + 1;
                g.fill(cursorX, GasChoiceGrid.SEARCH_Y + 3, cursorX + 1,
                        GasChoiceGrid.SEARCH_Y + GasChoiceGrid.SEARCH_H - 3, p.label());
            }
            String count = visible.size() + "/" + total;
            int cw = this.font.width(count);
            g.drawString(this.font, count,
                    GasChoiceGrid.SEARCH_X + GasChoiceGrid.SEARCH_W - 4 - cw, sy,
                    p.hint(), false);
        } else {
            g.drawString(this.font, Component.translatable(SEARCH_KEY), sx, sy,
                    p.hint(), false);
            if (this.searchFocused) {
                g.fill(sx, GasChoiceGrid.SEARCH_Y + 3, sx + 1,
                        GasChoiceGrid.SEARCH_Y + GasChoiceGrid.SEARCH_H - 3, p.label());
            }
        }

        // 空结果：凹槽中央
        if (visible.isEmpty()) {
            Component empty = Component.translatable(EMPTY_KEY);
            int ew = this.font.width(empty);
            int cx = GasChoiceGrid.GRID_GROOVE_X + GasChoiceGrid.GRID_GROOVE_W / 2;
            int cy = GasChoiceGrid.GRID_GROOVE_Y + GasChoiceGrid.GRID_GROOVE_H / 2;
            g.drawString(this.font, empty, cx - ew / 2, cy - 4, p.hint(), false);
        }

        // 格内短名（放不下按 FluidChoiceTrack.fitScale 缩，不换行）
        int start = clamped * GasChoiceGrid.CAPACITY;
        int onPage = GasChoiceGrid.pageOnPage(visible.size(), clamped);
        int maxW = GasChoiceGrid.TILE_W - 2 * GasChoiceGrid.TILE_TEXT_INSET;
        for (int pos = 0; pos < onPage; pos++) {
            int idx = visible.get(start + pos);
            int[] t = GasChoiceGrid.tileRect(pos);
            Component name = optionShortName(idx);
            int color = idx == selected ? p.selectText() : p.label();
            drawFitted(g, name, t[0] + t[2] / 2, t[1] + (t[3] - 8) / 2, maxW, color);
        }

        // 读数框：当前选中：全名
        if (selected >= 0) {
            Component readout = Component.translatable(CURRENT_KEY)
                    .append(Component.translatable(COLON_KEY))
                    .append(optionFullName(selected));
            int maxReadout = GasChoiceGrid.CURRENT_W - GasChoiceGrid.SWATCH_W - 10;
            drawFittedLeft(g, readout,
                    GasChoiceGrid.CURRENT_X + GasChoiceGrid.SWATCH_W + 6,
                    GasChoiceGrid.CURRENT_Y + (GasChoiceGrid.CURRENT_H - 8) / 2,
                    maxReadout, p.label());
        }

        // 底部提示（多页用 hint_paged）
        int[] hint = GasChoiceGrid.hintRect(BASE_H);
        String hintKey = GasChoiceGrid.pagerVisible(total) ? HINT_PAGED_KEY : HINT_KEY;
        g.drawString(this.font, Component.translatable(hintKey),
                hint[0], hint[1] + (hint[3] - 8) / 2, p.hint(), false);

        // 「关闭」
        Component close = Component.translatable(CLOSE_KEY);
        int[] closeRect = GasChoiceGrid.closeRect(BASE_H);
        g.drawString(this.font, close,
                closeRect[0] + (closeRect[2] - this.font.width(close)) / 2,
                closeRect[1] + (closeRect[3] - 8) / 2, p.btnText(), false);

        // 翻页文字「p/P」（按过滤后的页数）
        if (GasChoiceGrid.pagerVisible(total)) {
            String pagerText = (clamped + 1) + "/" + pages;
            int pw = this.font.width(pagerText);
            int y = GasChoiceGrid.pagerY(BASE_H) + (GasChoiceGrid.PAGER_H - 8) / 2;
            g.drawString(this.font, pagerText,
                    GasChoiceGrid.PANEL_W / 2 - pw / 2, y, p.label(), false);
        }
    }

    // ── 画图小工具（全部按面板局部坐标；颜色全部来自调色板参数）──────────

    /** 一块实心矩形（屏幕坐标 = leftPos/topPos + 面板局部坐标）。 */
    private void box(GuiGraphics g, int x, int y, int w, int h, int argb) {
        if (w <= 0 || h <= 0) {
            return;
        }
        g.fill(this.leftPos + x, this.topPos + y,
                this.leftPos + x + w, this.topPos + y + h, argb);
    }

    /** 一个 1px 实心描边。 */
    private void outline(GuiGraphics g, int[] r, int argb) {
        box(g, r[0], r[1], r[2], 1, argb);
        box(g, r[0], r[1] + r[3] - 1, r[2], 1, argb);
        box(g, r[0], r[1], 1, r[3], argb);
        box(g, r[0] + r[2] - 1, r[1], 1, r[3], argb);
    }

    /**
     * 实心三角箭头（按像素画，画在 {@code r} 的 12×12 矩形里）：
     * 高 9px（居中）、底宽 7px，指向左 / 右；与预览图 {@code _arrow} 同形状。
     */
    private void drawArrow(GuiGraphics g, int[] r, boolean left, int argb) {
        int cx = r[0] + r[2] / 2;
        int cy = r[1] + r[3] / 2;
        for (int dy = -4; dy <= 4; dy++) {
            int inset = (int) Math.round(6.0D * Math.abs(dy) / 4.0D);
            int x0;
            int x1;
            if (left) {
                x0 = cx - 3 + inset;
                x1 = cx + 3;
            } else {
                x0 = cx - 3;
                x1 = cx + 3 - inset;
            }
            if (x1 >= x0) {
                box(g, x0, cy + dy, x1 - x0 + 1, 1, argb);
            }
        }
    }

    /**
     * 居中画一个可能放不下的名字：放得下原样，放不下按
     * {@link FluidChoiceTrack#fitScale(int, int)} 缩放（围绕中心点缩）。
     */
    private void drawFitted(GuiGraphics g, Component text, int cx, int y, int maxW, int argb) {
        int w = this.font.width(text);
        if (w <= 0 || w <= maxW) {
            g.drawString(this.font, text, cx - w / 2, y, argb, false);
            return;
        }
        float s = (float) FluidChoiceTrack.fitScale(w, maxW);
        g.pose().pushPose();
        g.pose().translate((float) cx, (float) y, 0.0F);
        g.pose().scale(s, s, 1.0F);
        g.drawString(this.font, text, -w / 2, 0, argb, false);
        g.pose().popPose();
    }

    /** 左对齐画一个可能放不下的名字（读数框；放不下时从左边起缩）。 */
    private void drawFittedLeft(GuiGraphics g, Component text, int x, int y, int maxW,
                                int argb) {
        int w = this.font.width(text);
        if (w <= 0 || w <= maxW) {
            g.drawString(this.font, text, x, y, argb, false);
            return;
        }
        float s = (float) FluidChoiceTrack.fitScale(w, maxW);
        g.pose().pushPose();
        g.pose().translate((float) x, (float) y, 0.0F);
        g.pose().scale(s, s, 1.0F);
        g.drawString(this.font, text, 0, 0, argb, false);
        g.pose().popPose();
    }
}
