/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.bootstrap.ModComputerBlocks;
import com.rog.unit_operations.bootstrap.ComputerMaintenanceActions;
import com.rog.unit_operations.menu.ComputerMaintenanceMenu;
import com.rog.unit_operations.research.ComputerMaintenance;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.MenuAccess;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

import java.util.HashMap;
import java.util.Map;

/**
 * <b>计算柜维护 / 更换界面</b>（研究界面同风格现代面板：TTF 非像素字体 + 三机主题色 + 圆角磨砂面板）。
 *
 * <p>功能与协议不变：8 行一页逐柜列出 编号 / 位置 / 寿命条与百分比 / 指示灯（绿·黄·红）/
 * 所需维护物品与持有数（缺件红字）/「更换」；「上一页 / 下一页 / 全部更换 / 关闭」；
 * 按钮号沿用 {@link ComputerMaintenanceMenu}：{@code 0..63} 单柜更换、{@code 64} 全部更换。
 * <p>主题按 {@link ComputerMaintenanceMenu#tierKind()}（T1 冷青 / T2 深海军蓝+琥珀金）派生。
 */
public class ComputerMaintenanceScreen extends Screen implements MenuAccess<ComputerMaintenanceMenu> {

    private static final int PAGE_SIZE = 8;
    private static final ResourceLocation FONT_ID =
            ResourceLocation.fromNamespaceAndPath("unit_operations", "research_ui");
    private static final float FONT_BASE = 16.0f;
    private static final float DESIGN_W = 720f;
    private static final float DESIGN_H = 540f;
    private static final float ROW_H = 38f;
    private static final float ROW_GAP = 4f;
    private static final float BTN_REPLACE_W = 66f;
    private static final float BTN_REPLACE_H = 24f;

    private final ComputerMaintenanceMenu menu;
    private final ResearchModernTheme.Theme theme;
    private int page;

    private float scale = 1f;
    private float panelX;
    private float panelY;
    private float[][] replaceRects = new float[PAGE_SIZE][];
    private float[] replaceAllRect;
    private float[] prevRect;
    private float[] nextRect;
    private float[] closeRect;
    private int hoverUnit = -1;
    /** 「全部更换」当前是否可用（无磨损柜时为禁用态，不得响应点击）。 */
    private boolean replaceAllEnabled;

    private final Map<String, Integer> widthCache = new HashMap<>();
    private final Map<Integer, Integer> cpWidthCache = new HashMap<>();
    public ComputerMaintenanceScreen(ComputerMaintenanceMenu menu, Inventory inventory, Component title) {
        super(title);
        this.menu = menu;
        this.theme = ResearchModernTheme.forTier(menu != null && menu.tierKind() == 1
                ? ResearchModernTheme.TIER_T2 : ResearchModernTheme.TIER_T1);
    }

    @Override
    public ComputerMaintenanceMenu getMenu() {
        return this.menu;
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    public void onClose() {
        if (this.minecraft != null && this.minecraft.player != null) {
            this.minecraft.player.closeContainer();
        }
        super.onClose();
    }

    private int pages() {
        return Math.max(1, (this.menu.unitCount() + PAGE_SIZE - 1) / PAGE_SIZE);
    }

    private Component itemName(int kind) {
        return kind == ComputerMaintenance.ITEM_TRANSISTOR
                ? ComputerMaintenanceActions.transistorItem().getDescription()
                : Component.translatable("item.unit_operations.maintenance_kit");
    }

    private Item itemFor(int kind) {
        return kind == ComputerMaintenance.ITEM_TRANSISTOR
                ? ComputerMaintenanceActions.transistorItem() : ModComputerBlocks.MAINTENANCE_KIT.get();
    }

    private int countInInventory(Item item) {
        if (this.minecraft == null || this.minecraft.player == null) {
            return 0;
        }
        return ComputerMaintenanceActions.countInInventory(this.minecraft.player, item);
    }

    private static boolean hit(float[] r, double mx, double my) {
        return r != null && mx >= r[0] && mx < r[0] + r[2] && my >= r[1] && my < r[1] + r[3];
    }

    // ── 文字 / 图形工具（与 ResearchTerminalScreen 同一随包 TTF 字体）────────────

    private Component styled(String s) {
        return Component.literal(s).withStyle(Style.EMPTY.withFont(FONT_ID));
    }

    private int rawWidth(String s) {
        if (s == null || s.isEmpty()) {
            return 0;
        }
        Integer w = this.widthCache.get(s);
        if (w == null) {
            w = this.font.width(styled(s));
            this.widthCache.put(s, w);
        }
        return w;
    }

    private float tw(String s, float size) {
        return rawWidth(s) * (size / FONT_BASE);
    }

    private float textMidY(float y, float h, float size) {
        return y + h / 2f - size * 0.42f;
    }

    private void txt(GuiGraphics g, String s, float x, float y, int color, float size) {
        if (s == null || s.isEmpty()) {
            return;
        }
        g.pose().pushPose();
        g.pose().translate(x, y + size * 0.36f, 0f);
        g.pose().scale(size / FONT_BASE, size / FONT_BASE, 1f);
        g.drawString(this.font, styled(s), 0, 0, color, false);
        g.pose().popPose();
    }

    private void txtCenter(GuiGraphics g, String s, float cx, float y, int color, float size) {
        txt(g, s, cx - tw(s, size) / 2f, y, color, size);
    }

    private void txtRight(GuiGraphics g, String s, float rightX, float y, int color, float size) {
        txt(g, s, rightX - tw(s, size), y, color, size);
    }

    private String clip(String s, float maxW, float size) {
        if (s == null || s.isEmpty() || maxW <= 0) {
            return "";
        }
        if (tw(s, size) <= maxW) {
            return s;
        }
        String ell = "…";
        float ew = tw(ell, size);
        StringBuilder b = new StringBuilder();
        float w = 0;
        for (int i = 0; i < s.length(); ) {
            int cp = s.codePointAt(i);
            String ch = new String(Character.toChars(cp));
            float cw = this.cpWidthCache.computeIfAbsent(cp, k -> rawWidth(ch)) * (size / FONT_BASE);
            if (w + cw > maxW - ew) {
                break;
            }
            b.append(ch);
            w += cw;
            i += Character.charCount(cp);
        }
        return b + ell;
    }

    private static void fillR(GuiGraphics g, float x0, float y0, float x1, float y1, int color) {
        int ix0 = Math.round(Math.min(x0, x1));
        int iy0 = Math.round(Math.min(y0, y1));
        int ix1 = Math.round(Math.max(x0, x1));
        int iy1 = Math.round(Math.max(y0, y1));
        if (ix1 > ix0 && iy1 > iy0) {
            g.fill(ix0, iy0, ix1, iy1, color);
        }
    }

    private static void fillGrad(GuiGraphics g, int x0, int y0, int x1, int y1, int top, int bottom) {
        if (x1 <= x0 || y1 <= y0) {
            return;
        }
        if (top == bottom) {
            g.fill(x0, y0, x1, y1, top);
        } else {
            g.fillGradient(x0, y0, x1, y1, top, bottom);
        }
    }

    private static void box(GuiGraphics g, float x0, float y0, float x1, float y1, int radius,
                            int top, int bottom) {
        int ix0 = Math.round(x0);
        int iy0 = Math.round(y0);
        int ix1 = Math.round(x1);
        int iy1 = Math.round(y1);
        if (ix1 <= ix0 || iy1 <= iy0) {
            return;
        }
        int w = ix1 - ix0;
        int h = iy1 - iy0;
        int r = Math.max(0, Math.min(radius, Math.min(w, h) / 2));
        if (r <= 0) {
            fillGrad(g, ix0, iy0, ix1, iy1, top, bottom);
            return;
        }
        // 逐行画圆角矩形（设计像素小半径，足够平滑）
        for (int y = iy0; y < iy1; y++) {
            int dy = Math.min(y - iy0, iy1 - 1 - y);
            int inset = 0;
            if (dy < r) {
                float t = (r - dy) / (float) r;
                inset = Math.round(r - (float) Math.sqrt(Math.max(0f, 1f - t * t)) * r);
            }
            int col = ResearchModernTheme.lerp(top, bottom, (y - iy0) / (float) Math.max(1, h - 1));
            g.fill(ix0 + inset, y, ix1 - inset, y + 1, col);
        }
    }

    private static void ring(GuiGraphics g, float x0, float y0, float x1, float y1, int radius, int color) {
        int ix0 = Math.round(x0);
        int iy0 = Math.round(y0);
        int ix1 = Math.round(x1);
        int iy1 = Math.round(y1);
        if (ix1 <= ix0 || iy1 <= iy0) {
            return;
        }
        int w = ix1 - ix0;
        int h = iy1 - iy0;
        int r = Math.max(0, Math.min(radius, Math.min(w, h) / 2));
        if (r <= 0) {
            g.renderOutline(ix0, iy0, w, h, color);
            return;
        }
        for (int y = iy0; y < iy1; y++) {
            int dy = Math.min(y - iy0, iy1 - 1 - y);
            int inset = 0;
            if (dy < r) {
                float t = (r - dy) / (float) r;
                inset = Math.round(r - (float) Math.sqrt(Math.max(0f, 1f - t * t)) * r);
            }
            if (y == iy0 || y == iy1 - 1) {
                g.fill(ix0 + inset + (y == iy0 ? 1 : 1), y, ix1 - inset - 1, y + 1, color);
            } else {
                g.fill(ix0 + inset, y, ix0 + inset + 1, y + 1, color);
                g.fill(ix1 - inset - 1, y, ix1 - inset, y + 1, color);
            }
        }
    }

    private static void disc(GuiGraphics g, float cx, float cy, float r, int color) {
        int rows = Math.max(2, (int) Math.ceil(r * 2f));
        for (int i = 0; i < rows; i++) {
            float dy = (i + 0.5f) / rows * 2f * r - r;
            float half = (float) Math.sqrt(Math.max(0f, r * r - dy * dy));
            if (half > 0.1f) {
                fillR(g, cx - half, cy - r + i * (2f * r / rows), cx + half,
                        cy - r + (i + 1) * (2f * r / rows), color);
            }
        }
    }

    private static void line(GuiGraphics g, float x1, float y1, float x2, float y2, float thick, int color) {
        float dx = x2 - x1;
        float dy = y2 - y1;
        int steps = Math.max(1, (int) Math.ceil((float) Math.sqrt(dx * dx + dy * dy)));
        for (int i = 0; i <= steps; i++) {
            float t = i / (float) steps;
            float x = x1 + dx * t;
            float y = y1 + dy * t;
            fillR(g, x - thick / 2f, y - thick / 2f, x + thick / 2f, y + thick / 2f, color);
        }
    }

    private static void cutButton(GuiGraphics g, float x0, float y0, float x1, float y1, float cut,
                                  int top, int bottom, int border) {
        int iy0 = Math.round(y0);
        int iy1 = Math.round(y1);
        int ix0 = Math.round(x0);
        int ix1 = Math.round(x1);
        int ic = Math.round(cut);
        float h = Math.max(1f, iy1 - iy0);
        for (int pass = 0; pass < 2; pass++) {
            int grow = pass == 0 ? 1 : 0;
            for (int y = iy0 - grow; y < iy1 + grow; y++) {
                float t = (y - iy0) / h;
                int col = pass == 0 ? border : ResearchModernTheme.lerp(top, bottom, Math.max(0f, Math.min(1f, t)));
                int left = ix0 - grow;
                int right = ix1 + grow;
                int dyTop = y - (iy0 - grow);
                int dyBot = (iy1 - 1 + grow) - y;
                if (dyTop < ic + grow) {
                    left += (ic + grow) - dyTop;
                }
                if (dyBot < ic + grow) {
                    right -= (ic + grow) - dyBot;
                }
                if (right > left) {
                    g.fill(left, y, right, y + 1, col);
                }
            }
        }
    }

    @Override
    public void renderBackground(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        int w = Math.max(0, this.width);
        int h = Math.max(0, this.height);
        g.fill(0, 0, w, h, this.theme.bg0);
        if (w > 0 && h > 0) {
            g.fillGradient(0, 0, w, h, 0xE0060D18, 0xE0040A12);
        }
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        super.render(g, mouseX, mouseY, partialTick);
        int count = this.menu.unitCount();
        if (this.page >= pages()) {
            this.page = pages() - 1;
        }
        int w = Math.max(1, this.width);
        int h = Math.max(1, this.height);
        this.scale = Math.max(0.4f, Math.min(2.5f, Math.min(w / 760f, h / 580f)));
        float dw = w / this.scale;
        float dh = h / this.scale;
        float panelW = Math.min(DESIGN_W, dw - 20f);
        float panelH = Math.min(DESIGN_H, dh - 20f);
        this.panelX = (dw - panelW) / 2f;
        this.panelY = (dh - panelH) / 2f;
        float mx = (float) (mouseX / this.scale);
        float my = (float) (mouseY / this.scale);
        g.pose().pushPose();
        g.pose().scale(this.scale, this.scale, 1f);
        // 背板遮罩
        fillR(g, 0, 0, dw, dh, 0x9903070C);
        // 面板
        float x0 = this.panelX;
        float y0 = this.panelY;
        float x1 = x0 + panelW;
        float y1 = y0 + panelH;
        fillR(g, x0 + 4, y0 + 8, x1 + 4, y1 + 8, 0x55000000);
        box(g, x0, y0, x1, y1, 10, this.theme.panelHi, this.theme.panel);
        ring(g, x0, y0, x1, y1, 10, this.theme.stroke);
        fillR(g, x0 + 10, y0 + 1, x1 - 10, y0 + 2, 0x0CFFFFFF);

        // ── 头部 ──
        float hx = x0 + 16;
        float hy = y0 + 12;
        box(g, hx, hy, hx + 32, hy + 32, 7, 0x14FFFFFF, 0x06FFFFFF);
        ring(g, hx, hy, hx + 32, hy + 32, 7, this.theme.strokeHi);
        // 扳手小图标
        line(g, hx + 10, hy + 22, hx + 21, hy + 11, 2.2f, this.theme.accent);
        line(g, hx + 19, hy + 9, hx + 23, hy + 13, 2.6f, this.theme.accent);
        txt(g, Component.translatable("gui.unit_operations.computer_maintenance.title").getString(),
                hx + 42, y0 + 13, this.theme.text, 15f);
        txt(g, Component.translatable("gui.unit_operations.computer_maintenance.hint",
                this.page + 1, pages(), count).getString(), hx + 42, y0 + 31, this.theme.dim, 11f);

        // 持有物品胶囊（右侧）
        this.closeRect = new float[] {x1 - 16 - 28, y0 + 12, 28, 28};
        boolean closeHov = hit(this.closeRect, mx, my);
        box(g, this.closeRect[0], this.closeRect[1], this.closeRect[0] + 28, this.closeRect[1] + 28, 7,
                closeHov ? 0x18FFFFFF : 0x0CFFFFFF, 0x05000000);
        ring(g, this.closeRect[0], this.closeRect[1], this.closeRect[0] + 28, this.closeRect[1] + 28, 7,
                closeHov ? this.theme.strokeHi : this.theme.stroke);
        line(g, this.closeRect[0] + 9, this.closeRect[1] + 9, this.closeRect[0] + 19, this.closeRect[1] + 19,
                1.8f, closeHov ? this.theme.accent : this.theme.text2);
        line(g, this.closeRect[0] + 19, this.closeRect[1] + 9, this.closeRect[0] + 9, this.closeRect[1] + 19,
                1.8f, closeHov ? this.theme.accent : this.theme.text2);
        int invKind = count > 0 ? this.menu.unit(0).itemKind() : ComputerMaintenance.ITEM_TRANSISTOR;
        Item invItem = itemFor(invKind);
        int invHave = countInInventory(invItem);
        String invText = Component.translatable("gui.unit_operations.computer_maintenance.have", invHave)
                .getString() + " · " + itemName(invKind).getString();
        float invW = tw(invText, 11f) + 18f;
        float invX = this.closeRect[0] - 8 - invW;
        box(g, invX, y0 + 14, invX + invW, y0 + 38, 6, 0x0CFFFFFF, 0x06000000);
        ring(g, invX, y0 + 14, invX + invW, y0 + 38, 6, this.theme.stroke);
        txtCenter(g, clip(invText, invW - 10, 11f), invX + invW / 2f, textMidY(y0 + 14, 24, 11f),
                this.theme.text2, 11f);
        fillR(g, x0 + 14, y0 + 56, x1 - 14, y0 + 57, this.theme.stroke);

        // ── 列表列头 ──
        float listX = x0 + 14;
        float listW = panelW - 28;
        float colsY = y0 + 64;
        txt(g, "#", listX + 8, colsY, this.theme.dim, 10f);
        txt(g, Component.translatable("gui.unit_operations.computer_maintenance.col_unit").getString(),
                listX + 34, colsY, this.theme.dim, 10f);
        txt(g, Component.translatable("gui.unit_operations.computer_maintenance.col_life").getString(),
                listX + 236, colsY, this.theme.dim, 10f);
        txt(g, Component.translatable("gui.unit_operations.computer_maintenance.col_light").getString(),
                listX + 398, colsY, this.theme.dim, 10f);
        txt(g, Component.translatable("gui.unit_operations.computer_maintenance.col_need").getString(),
                listX + 480, colsY, this.theme.dim, 10f);

        // ── 行 ──
        this.hoverUnit = -1;
        float rowStartY = y0 + 82;
        boolean anyMissing = false;
        for (int row = 0; row < PAGE_SIZE; row++) {
            int idx = this.page * PAGE_SIZE + row;
            float rx0 = listX;
            float rx1 = listX + listW;
            float ry = rowStartY + row * (ROW_H + ROW_GAP);
            this.replaceRects[row] = null;
            if (idx >= count) {
                continue;
            }
            ComputerMaintenanceMenu.UnitRow u = this.menu.unit(idx);
            boolean hovered = mx >= rx0 && mx < rx1 && my >= ry && my < ry + ROW_H;
            int rowTop = hovered ? ResearchModernTheme.argb(this.theme.strokeHi, 0.10) : 0x0AFFFFFF;
            box(g, rx0, ry, rx1, ry + ROW_H, 6, rowTop, 0x04000000);
            ring(g, rx0, ry, rx1, ry + ROW_H, 6,
                    hovered ? this.theme.strokeHi : this.theme.stroke);
            // 编号
            txt(g, String.format(java.util.Locale.ROOT, "%02d", idx + 1), rx0 + 8, textMidY(ry, ROW_H, 11f),
                    this.theme.dim, 11f);
            // 柜机名 / 位置
            String machineName = Component.translatable("block.unit_operations.computer_cabinet_cpu").getString();
            String posText = u.x() >= 0
                    ? Component.translatable("gui.unit_operations.computer_maintenance.unit_pos",
                    idx + 1, u.x(), u.y(), u.z()).getString()
                    : Component.translatable("gui.unit_operations.computer_maintenance.unit_legacy",
                    idx + 1).getString();
            txt(g, clip(machineName, 190, 12.5f), rx0 + 34, ry + 5, this.theme.text, 12.5f);
            txt(g, clip(posText, 190, 10f), rx0 + 34, ry + 21, this.theme.dim, 10f);
            // 寿命条
            int pct = Math.max(0, Math.min(100, u.durabilityPct()));
            int light = u.light();
            int lifeCol = light == ComputerMaintenance.LIGHT_RED ? this.theme.bad
                    : light == ComputerMaintenance.LIGHT_YELLOW ? this.theme.warn : this.theme.good;
            float barX = rx0 + 236;
            float barW = 112;
            float barY = ry + 16;
            box(g, barX, barY, barX + barW, barY + 5, 2, 0x14FFFFFF, 0x14FFFFFF);
            if (pct > 0) {
                box(g, barX, barY, barX + barW * pct / 100f, barY + 5, 2, lifeCol, lifeCol);
            }
            txtRight(g, pct + "%", rx0 + 390, textMidY(ry, ROW_H, 11f), lifeCol, 11f);
            // 灯
            float lx = rx0 + 398 + 6;
            float ly = ry + ROW_H / 2f;
            disc(g, lx, ly, 4f, lifeCol);
            disc(g, lx, ly, 6.5f, ResearchModernTheme.argb(lifeCol, 0.16));
            disc(g, lx, ly, 4f, lifeCol);
            String lightKey = light == ComputerMaintenance.LIGHT_RED ? "red"
                    : light == ComputerMaintenance.LIGHT_YELLOW ? "yellow" : "green";
            txt(g, clip(Component.translatable("gui.unit_operations.computer_maintenance.light." + lightKey)
                    .getString(), 66, 10.5f), lx + 10, textMidY(ry, ROW_H, 10.5f), this.theme.text2, 10.5f);
            // 所需物品 + 持有
            float needX = rx0 + 480;
            Item item = itemFor(u.itemKind());
            g.pose().pushPose();
            g.pose().translate(needX, ry + 3f, 0f);
            g.renderItem(new ItemStack(item), 0, 0);
            g.pose().popPose();
            int have = countInInventory(item);
            boolean enough = have >= u.itemCount();
            txt(g, clip(itemName(u.itemKind()).getString() + " ×" + u.itemCount(), 108, 11.5f),
                    needX + 22, ry + 5, enough ? this.theme.text : this.theme.bad, 11.5f);
            txt(g, Component.translatable("gui.unit_operations.computer_maintenance.have", have).getString(),
                    needX + 22, ry + 21, enough ? this.theme.dim : this.theme.bad, 10f);
            if (pct < 100 && !enough) {
                anyMissing = true;
            }
            // 更换按钮
            float bx1 = rx1 - 8;
            float bx0 = bx1 - BTN_REPLACE_W;
            float by0 = ry + (ROW_H - BTN_REPLACE_H) / 2f;
            this.replaceRects[row] = new float[] {bx0, by0, BTN_REPLACE_W, BTN_REPLACE_H};
            boolean worn = pct < 100;
            boolean rhov = worn && hit(this.replaceRects[row], mx, my);
            if (rhov) {
                this.hoverUnit = idx;
            }
            boolean can = worn && enough;
            if (can) {
                box(g, bx0, by0, bx1, by0 + BTN_REPLACE_H, 5,
                        0x30FFB454, 0x18FFB454);
                ring(g, bx0, by0, bx1, by0 + BTN_REPLACE_H, 5, this.theme.accent);
            } else {
                box(g, bx0, by0, bx1, by0 + BTN_REPLACE_H, 5, 0x0CFFFFFF, 0x06000000);
                ring(g, bx0, by0, bx1, by0 + BTN_REPLACE_H, 5, this.theme.stroke);
            }
            String bTxt = Component.translatable(worn
                    ? "gui.unit_operations.computer_maintenance.btn_replace"
                    : "gui.unit_operations.computer_maintenance.btn_full").getString();
            txtCenter(g, bTxt, (bx0 + bx1) / 2f, textMidY(by0, BTN_REPLACE_H, 12.5f),
                    can ? this.theme.accent : this.theme.dim, 12.5f);
        }

        // 缺件提示
        if (anyMissing) {
            txt(g, Component.translatable("gui.unit_operations.computer_maintenance.missing_items").getString(),
                    x0 + 16, y1 - 62, this.theme.bad, 11f);
        }

        // ── 底栏 ──
        fillR(g, x0 + 14, y1 - 52, x1 - 14, y1 - 51, this.theme.stroke);
        float fy = y1 - 42;
        float bh = 28;
        float bw = 62;
        this.prevRect = new float[] {x0 + 16, fy, bw, bh};
        this.nextRect = new float[] {x0 + 16 + bw + 6, fy, bw, bh};
        drawFootButton(g, this.prevRect,
                Component.translatable("gui.unit_operations.computer_maintenance.prev").getString(),
                this.page > 0, mx, my);
        drawFootButton(g, this.nextRect,
                Component.translatable("gui.unit_operations.computer_maintenance.next").getString(),
                this.page + 1 < pages(), mx, my);
        txt(g, (this.page + 1) + " / " + pages(),
                x0 + 16 + 2 * bw + 18, textMidY(fy, bh, 11f), this.theme.dim, 11f);
        boolean anyWorn = false;
        for (int i = 0; i < count; i++) {
            if (this.menu.unit(i).durabilityPct() < 100) {
                anyWorn = true;
                break;
            }
        }
        this.replaceAllEnabled = anyWorn;
        float raW = 104;
        this.replaceAllRect = new float[] {x1 - 16 - raW, fy, raW, bh};
        boolean raHov = anyWorn && hit(this.replaceAllRect, mx, my);
        String raLabel = Component.translatable("gui.unit_operations.computer_maintenance.replace_all").getString();
        if (anyWorn) {
            cutButton(g, this.replaceAllRect[0], fy, this.replaceAllRect[0] + raW, fy + bh, 8,
                    raHov ? ResearchModernTheme.lerp(this.theme.accent, 0xFFFFFFFF, 0.18f) : this.theme.accent,
                    this.theme.accentLight, ResearchModernTheme.argb(this.theme.accentLight, 0.9f));
            txtCenter(g, raLabel, this.replaceAllRect[0] + raW / 2f, textMidY(fy, bh, 12f), 0xFF0A1017, 12f);
        } else {
            cutButton(g, this.replaceAllRect[0], fy, this.replaceAllRect[0] + raW, fy + bh, 8,
                    0x0CFFFFFF, 0x06000000, this.theme.stroke);
            txtCenter(g, raLabel, this.replaceAllRect[0] + raW / 2f, textMidY(fy, bh, 12f), this.theme.dim, 12f);
        }
        g.pose().popPose();
    }

    private void drawFootButton(GuiGraphics g, float[] r, String label, boolean enabled, float mx, float my) {
        boolean hov = enabled && hit(r, mx, my);
        box(g, r[0], r[1], r[0] + r[2], r[1] + r[3], 6,
                hov ? 0x18FFFFFF : 0x0CFFFFFF, 0x06000000);
        ring(g, r[0], r[1], r[0] + r[2], r[1] + r[3], 6,
                hov ? this.theme.strokeHi : this.theme.stroke);
        txtCenter(g, label, r[0] + r[2] / 2f, textMidY(r[1], r[3], 12f),
                enabled ? (hov ? this.theme.accent : this.theme.text2) : ResearchModernTheme.withAlpha(this.theme.dim, 0.5),
                12f);
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        float mx = (float) (mouseX / this.scale);
        float my = (float) (mouseY / this.scale);
        if (button == 0) {
            if (hit(this.closeRect, mx, my)) {
                this.onClose();
                return true;
            }
            if (hit(this.prevRect, mx, my)) {
                if (this.page > 0) {
                    this.page--;
                }
                return true;
            }
            if (hit(this.nextRect, mx, my)) {
                if (this.page + 1 < pages()) {
                    this.page++;
                }
                return true;
            }
            if (hit(this.replaceAllRect, mx, my)) {
                if (this.replaceAllEnabled) {
                    send(ComputerMaintenanceMenu.BTN_REPLACE_ALL);
                }
                return true;
            }
            for (int row = 0; row < PAGE_SIZE; row++) {
                if (hit(this.replaceRects[row], mx, my)) {
                    int idx = this.page * PAGE_SIZE + row;
                    if (idx < this.menu.unitCount()
                            && this.menu.unit(idx).durabilityPct() < 100) {
                        send(idx);
                    }
                    return true;
                }
            }
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    private void send(int buttonId) {
        if (this.minecraft != null && this.minecraft.gameMode != null) {
            this.minecraft.gameMode.handleInventoryButtonClick(this.menu.containerId, buttonId);
        }
    }
}
