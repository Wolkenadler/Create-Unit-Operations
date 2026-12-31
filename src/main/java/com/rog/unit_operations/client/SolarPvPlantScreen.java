/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.Locale;

import com.rog.unit_operations.block.SolarPvPlantBalance;
import com.rog.unit_operations.block.SolarPvPlantBalance.Status;
import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.client.gui.ManualRunButton;
import com.rog.unit_operations.menu.SolarPvPlantMenu;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.MenuAccess;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;

/**
 * <b>太阳能光伏电站中控台专用面板（简化版 180×108 单面板）</b> —— 对应
 * {@link SolarPvPlantMenu}（{@code unit_operations:solar_pv_plant}）。
 *
 * <h2>🔴 只读 · 无物品栏 / 无槽位 / 无罐 / 无应力条 / 无燃料</h2>
 * 三个读数：24h 制时间 · 当前发电量 P(t) FE/t · 内置电池蓄电量（FE 缓冲 / 262,144 + 琥珀电量条）；
 * 另加极简标题条 + 一行极简状态字（5 态 LED；正午标「正午峰值」）。
 * 照 {@code ResearchTerminalScreen}：全屏 {@link Screen} + {@link MenuAccess}，
 * 不画原版物品栏；Esc 走 {@link #onClose()} → {@code player.closeContainer()}。
 *
 * <h2>版面（面板逻辑坐标，与 预览/太阳能光伏电站GUI-20261229/gen_preview.py 逐像素一致）</h2>
 * <pre>
 *   (2,2) 176×14  深蓝标题条「太阳能光伏电站  中控台」+ 上缘高光 + 下沿亮线
 *   (8,21) 1.8×   24h 制时间（无标签）
 *   (8,41) 0.8×   「当前发电量」标签
 *   (8,48) 2.2×   当前发电量读数 + 「FE/t」1.0×（P=0 灰）
 *   (8,72) 0.8×   「内置电池」标签 · 右对齐「N / 262,144 FE」
 *   (8,82) 164×7  细琥珀电量条
 *   (8,93) 164×11 状态凹槽：LED 5×5 + 状态字 0.85×
 * </pre>
 */
public class SolarPvPlantScreen extends Screen implements MenuAccess<SolarPvPlantMenu> {

    // ── 暗色面板 + 蓝青 / 琥珀色板（与 gen_preview.py 同值）───────────────────
    private static final int C_FRAME = 0xFF0D1218;
    private static final int C_PANEL = 0xFF16202A;
    private static final int C_PANEL_HI = 0xFF263646;
    private static final int C_HEADER = 0xFF12304A;
    private static final int C_HEADER_HI = 0xFF1D4A6B;
    private static final int C_ACCENT = 0xFF3F86B8;
    private static final int C_RECESS = 0xFF0A0F14;
    private static final int C_RECESS_D = 0xFF05080B;
    private static final int C_PAPER = 0xFFE7F1F5;
    private static final int C_CYAN = 0xFF6FB3C9;
    private static final int C_CYAN_HI = 0xFFA8D2E2;
    private static final int C_AMBER = 0xFFD9A441;
    private static final int C_AMBER_HI = 0xFFFFD29A;
    private static final int C_GREEN = 0xFF7FC98A;
    private static final int C_RED = 0xFFE08B5A;
    private static final int C_DIM = 0xFF93A0AD;

    // ── 版面常量（面板逻辑坐标：0,0 = 面板左上角）────────────────────────────
    private static final int PANEL_W = SolarPvPlantMenu.PANEL_W;
    private static final int PANEL_H = SolarPvPlantMenu.PANEL_H;
    private static final int FRAME_B = 2;
    private static final int INNER_X = 8;
    private static final int INNER_W = 164;
    private static final int HEADER_H = 14;
    private static final int TIME_Y = 21;
    private static final int POWER_LABEL_Y = 41;
    private static final int POWER_BIG_Y = 48;
    private static final int BATT_LABEL_Y = 72;
    private static final int BATT_BAR_Y = 82;
    private static final int BATT_BAR_H = 7;
    private static final int STATUS_Y = 93;
    private static final int STATUS_H = 11;
    /** 手动运行 toggle：右上时钟行右侧空闲区（不压大号功率读数 / 状态条）。 */
    private static final int RUN_BTN_X = 110;
    private static final int RUN_BTN_Y = 22;
    private static final int RUN_BTN_H = 14;

    private static final float MAX_UI_SCALE = 1.5F;
    private static final float MIN_UI_SCALE = 0.8F;
    private static final int UI_MARGIN = 8;

    private static final String PREFIX = "gui.unit_operations.solar_pv_plant.";

    private final SolarPvPlantMenu menu;
    private float uiScale = 1.0F;
    private int panelLeft;
    private int panelTop;

    public SolarPvPlantScreen(SolarPvPlantMenu menu, Inventory inventory, Component title) {
        super(title);
        this.menu = menu;
    }

    @Override
    public SolarPvPlantMenu getMenu() {
        return this.menu;
    }

    @Override
    protected void init() {
        super.init();
        float fitW = (this.width - UI_MARGIN) / (float) PANEL_W;
        float fitH = (this.height - UI_MARGIN) / (float) PANEL_H;
        this.uiScale = Math.max(MIN_UI_SCALE,
                Math.min(MAX_UI_SCALE, Math.min(fitW, fitH)));
        int scaledW = Math.round(PANEL_W * this.uiScale);
        int scaledH = Math.round(PANEL_H * this.uiScale);
        this.panelLeft = (this.width - scaledW) / 2;
        this.panelTop = (this.height - scaledH) / 2;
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

    @Override
    public void renderBackground(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        g.fill(0, 0, this.width, this.height, 0xB00A0E12);
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        super.render(g, mouseX, mouseY, partialTick);
        g.pose().pushPose();
        g.pose().translate((float) this.panelLeft, (float) this.panelTop, 0.0F);
        g.pose().scale(this.uiScale, this.uiScale, 1.0F);
        double lx = (mouseX - this.panelLeft) / (double) this.uiScale;
        double ly = (mouseY - this.panelTop) / (double) this.uiScale;
        boolean runHover = ManualRunButton.hit(RUN_BTN_X, RUN_BTN_Y,
                ManualRunButton.W, RUN_BTN_H, lx, ly);
        drawPanel(g);
        // 手动运行 toggle（2026-12-30）：无物品栏，单独放 (110,22,62×14)；点击服务端校验。
        ManualRunButton.draw(g, this.font, RUN_BTN_X, RUN_BTN_Y,
                ManualRunButton.W, RUN_BTN_H, this.menu.isManualRunEnabled(), runHover);
        g.pose().popPose();
        if (runHover) {
            g.renderTooltip(this.font, Component.translatable(
                    ManualRunButton.tooltipKey(this.menu.isManualRunEnabled())), mouseX, mouseY);
        }
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        double lx = (mouseX - this.panelLeft) / (double) this.uiScale;
        double ly = (mouseY - this.panelTop) / (double) this.uiScale;
        if (button == 0 && ManualRunButton.hit(RUN_BTN_X, RUN_BTN_Y,
                ManualRunButton.W, RUN_BTN_H, lx, ly)) {
            // 统一「开始 / 停止」toggle（2026-12-30）：发按钮号给服务端菜单（服务端复核 + 改 BE）。
            if (this.minecraft != null && this.minecraft.gameMode != null) {
                this.minecraft.gameMode.handleInventoryButtonClick(this.menu.containerId,
                        ManualRunControl.BTN_TOGGLE);
            }
            return true;
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 面板绘制（逻辑坐标 0,0 = 面板左上角）
    // ═══════════════════════════════════════════════════════════════════════

    private void drawPanel(GuiGraphics g) {
        // ── 外框 + 面板 + 标题条 ────────────────────────────────────────────
        fill(g, 0, 0, PANEL_W, PANEL_H, C_FRAME);
        fill(g, FRAME_B, FRAME_B, PANEL_W - 4, PANEL_H - 4, C_PANEL);
        fill(g, FRAME_B, FRAME_B, PANEL_W - 4, 1, C_PANEL_HI);
        fill(g, FRAME_B, FRAME_B, PANEL_W - 4, HEADER_H, C_HEADER);
        fill(g, FRAME_B, FRAME_B, PANEL_W - 4, 1, C_HEADER_HI);
        fill(g, FRAME_B, FRAME_B + HEADER_H, PANEL_W - 4, 1, C_ACCENT);
        text(g, Component.translatable(PREFIX + "title").getString(),
                PANEL_W / 2.0F, FRAME_B + 2.4F, C_PAPER, 1.0F, 1);

        // ── 读数 1：24h 制时间（无标签）────────────────────────────────────
        int dayTime = Math.max(0, this.menu.getDayTime());
        String clock = SolarPvPlantBalance.clockText(dayTime);
        text(g, clock, INNER_X, TIME_Y, C_CYAN_HI, 1.8F, 0);

        // ── 读数 2：当前发电量（大号）──────────────────────────────────────
        int power = Math.max(0, Math.min(SolarPvPlantBalance.PEAK,
                this.menu.getPowerFePerTick()));
        int powerColor = power > 0 ? C_CYAN_HI : C_DIM;
        String powerText = fmt(power);
        text(g, Component.translatable(PREFIX + "power_label").getString(),
                INNER_X, POWER_LABEL_Y, C_DIM, 0.8F, 0);
        text(g, powerText, INNER_X, POWER_BIG_Y, powerColor, 2.2F, 0);
        float powerW = this.font.width(powerText) * 2.2F;
        text(g, Component.translatable(PREFIX + "power_unit").getString(),
                INNER_X + powerW + 4.0F, POWER_BIG_Y + 11.0F,
                power > 0 ? C_CYAN : C_DIM, 1.0F, 0);

        // ── 读数 3：内置电池蓄电量 + 细琥珀电量条 ───────────────────────────
        int cap = this.menu.getEnergyCapacity();
        if (cap <= 0) {
            cap = SolarPvPlantBalance.ENERGY_CAPACITY;
        }
        int fe = Math.max(0, Math.min(cap, this.menu.getEnergy()));
        boolean full = fe >= cap;
        text(g, Component.translatable(PREFIX + "battery_label").getString(),
                INNER_X, BATT_LABEL_Y, C_DIM, 0.8F, 0);
        text(g, fmt(fe) + " / " + fmt(cap) + " FE",
                INNER_X + INNER_W, BATT_LABEL_Y,
                full ? C_AMBER_HI : C_PAPER, 0.8F, 2);
        fill(g, INNER_X, BATT_BAR_Y, INNER_W, BATT_BAR_H, C_RECESS);
        fill(g, INNER_X, BATT_BAR_Y, INNER_W, 1, C_RECESS_D);
        int fw = Math.round((INNER_W - 2) * Math.max(0.0F, Math.min(1.0F, fe / (float) cap)));
        if (fw > 0) {
            fill(g, INNER_X + 1, BATT_BAR_Y + 1, fw, BATT_BAR_H - 2,
                    full ? C_AMBER_HI : C_AMBER);
            fill(g, INNER_X + 1, BATT_BAR_Y + 1, fw, 1, full ? C_PAPER : C_AMBER_HI);
        }

        // ── 极简状态字（5 态 LED + 状态名；正午标「正午峰值」）───────────────
        Status status = statusOf(this.menu.getStatusOrdinal());
        String statusText;
        int statusColor;
        if (this.menu.getStructureState() == 1 && !this.menu.isManualRunEnabled()) {
            // 手动停止 / 默认待机（2026-12-30）：成型后优盖过 运行中 / 夜间 / 缓冲满 等旧状态。
            statusText = Component.translatable(ManualRunButton.STATUS_STOPPED).getString();
            statusColor = C_AMBER;
        } else switch (status) {
            case UNFORMED -> {
                statusText = Component.translatable(PREFIX + "state.unformed").getString();
                statusColor = C_RED;
            }
            case OCCLUDED -> {
                statusText = Component.translatable(PREFIX + "state.occluded").getString();
                statusColor = C_AMBER;
            }
            case NIGHT -> {
                statusText = Component.translatable(PREFIX + "state.night").getString();
                statusColor = C_CYAN;
            }
            case FE_FULL -> {
                statusText = Component.translatable(PREFIX + "state.fe_full").getString();
                statusColor = C_AMBER;
            }
            default -> {
                if (this.menu.getPeakFlag() == 1) {
                    statusText = Component.translatable(PREFIX + "state.noon").getString();
                    statusColor = C_AMBER_HI;
                } else {
                    statusText = Component.translatable(PREFIX + "state.running").getString();
                    statusColor = C_GREEN;
                }
            }
        }
        fill(g, INNER_X, STATUS_Y, INNER_W, STATUS_H, C_RECESS);
        fill(g, INNER_X, STATUS_Y, INNER_W, 1, C_RECESS_D);
        fill(g, INNER_X + 3, STATUS_Y + 3, 5, 5, C_FRAME);
        fill(g, INNER_X + 4, STATUS_Y + 4, 3, 3, statusColor);
        textClipped(g, statusText, INNER_X + 11, STATUS_Y + 1.4F, statusColor, 0.85F,
                INNER_W - 14);
    }

    private static Status statusOf(int ordinal) {
        Status[] values = Status.values();
        return (ordinal >= 0 && ordinal < values.length) ? values[ordinal] : Status.UNFORMED;
    }

    // ── 绘制原语 ──────────────────────────────────────────────────────────────

    private static void fill(GuiGraphics g, float x, float y, float w, float h, int argb) {
        if (w <= 0 || h <= 0) {
            return;
        }
        g.fill(Math.round(x), Math.round(y), Math.round(x + w), Math.round(y + h), argb);
    }

    /** 标准文本（可缩放 / 对齐 0 左 1 中 2 右；y 为缩放后左上角）。 */
    private void text(GuiGraphics g, String s, float x, float y, int color, float scale,
                      int align) {
        if (s == null || s.isEmpty()) {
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

    /** 左对齐裁剪文本（超宽截断）。 */
    private void textClipped(GuiGraphics g, String s, float x, float y, int color, float scale,
                             float maxWidth) {
        if (s == null || s.isEmpty()) {
            return;
        }
        int unscaledMax = Math.max(1, (int) (maxWidth / Math.max(0.01F, scale)));
        String clipped = this.font.plainSubstrByWidth(s, unscaledMax);
        text(g, clipped, x, y, color, scale, 0);
    }

    /** 千分位格式化（与 gen_preview.py 的 "{:,}".format 同口径）。 */
    private static String fmt(int n) {
        return String.format(Locale.ROOT, "%,d", n);
    }
}
