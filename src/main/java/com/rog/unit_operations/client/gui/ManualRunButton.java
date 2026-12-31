/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.gui;

import com.rog.unit_operations.menu.EndgameMachineLayout.Icon;

import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;

/**
 * <b>「开始 / 停止」手动运行 toggle 按钮（共享绘制，2026-12-30）</b>。
 *
 * <p>所有机器 GUI（MachinePanelScreen 共享壳的 11 个子类、ProcessStationScreen 的 19 工位、
 * 无物品栏的 SolarPvPlantScreen）共用同一套尺寸 / 配色 / 图标 / 悬停 tooltip：
 * <ul>
 *   <li><b>未开始（enabled=false）</b>：绿键帽 + {@link Icon#PLAY} + 「开始」——点击 = 开始；</li>
 *   <li><b>已开始（enabled=true）</b>：红琥珀键帽 + {@link Icon#PAUSE} + 「停止」——点击 = 停止
 *       （冻结进度、保留已扣输入与批次；再次点击 = 继续）。</li>
 * </ul>
 * 按钮只负责绘制与命中矩形；点击由屏幕发 {@code ManualRunControl.BTN_TOGGLE}（服务端校验）。
 *
 * <h2>位置</h2>
 * 带物品栏的机器面板：放在原版物品栏面板（灰框）标题行右侧 —— 相对物品栏框左上
 * {@code (OFF_X=106, OFF_Y=2)}，尺寸 {@code 62×13}；跟随 {@code invX/invY}，因此自适应
 * 气体/冶金机面板的动态高度（90..218）与 1.0× 缩放。Solar 无物品栏，由屏幕另放 (110,22,62×14)。
 *
 * <p>纯客户端绘制工具（{@code net.minecraft.client.*} 只许住在本包）。
 */
public final class ManualRunButton {

    private ManualRunButton() {
    }

    /** 按钮宽（px）。 */
    public static final int W = 62;
    /** 按钮高（px）。 */
    public static final int H = 13;
    /** 相对物品栏面板左上角的 x 偏移（标题行右侧；左侧留给原版「物品栏」标签）。 */
    public static final int OFF_X = 106;
    /** 相对物品栏面板左上角的 y 偏移（标题行内）。 */
    public static final int OFF_Y = 2;

    /** 共享 lang 键：开始 / 停止按钮面文字。 */
    public static final String LABEL_START = "gui.unit_operations.manual_run.start";
    public static final String LABEL_STOP = "gui.unit_operations.manual_run.stop";
    /** 共享 lang 键：悬停提示（说明点击后会发生什么）。 */
    public static final String TIP_START = "gui.unit_operations.manual_run.tip.start";
    public static final String TIP_STOP = "gui.unit_operations.manual_run.tip.stop";
    /** 共享 lang 键：机器面板状态行的「已停止 · 等待手动开始」。 */
    public static final String STATUS_STOPPED = "gui.unit_operations.manual_run.status.stopped";

    // ── 配色（与 MachinePanelScreen / 终局键帽同族）────────────────────────────
    private static final int COL_EDGE = 0xFF333B46;
    private static final int COL_EDGE_HOVER = 0xFFEEA055;
    private static final int COL_START = 0xFF4E9A5A;
    private static final int COL_START_HI = 0xFF63C06C;
    private static final int COL_START_HOVER = 0xFF5FB86C;
    private static final int COL_STOP = 0xFFB24A26;
    private static final int COL_STOP_HI = 0xFFCF6230;
    private static final int COL_STOP_HOVER = 0xFFD4733C;
    private static final int COL_TEXT = 0xFFEEE7C9;

    /** @return 按钮面文字 lang 键（enabled=true 时可点「停止」）。 */
    public static String labelKey(boolean enabled) {
        return enabled ? LABEL_STOP : LABEL_START;
    }

    /** @return 悬停 tooltip lang 键（描述点击后的动作与语义）。 */
    public static String tooltipKey(boolean enabled) {
        return enabled ? TIP_STOP : TIP_START;
    }

    /** 命中测试（面板逻辑坐标）。 */
    public static boolean hit(int x, int y, int w, int h, double lx, double ly) {
        return lx >= x && lx < x + w && ly >= y && ly < y + h;
    }

    /** 默认尺寸（62×13）命中测试。 */
    public static boolean hit(int x, int y, double lx, double ly) {
        return hit(x, y, W, H, lx, ly);
    }

    /** 画默认尺寸（62×13）的「开始 / 停止」按钮。 */
    public static void draw(GuiGraphics g, Font font, int x, int y, boolean enabled, boolean hover) {
        draw(g, font, x, y, W, H, enabled, hover);
    }

    /**
     * 画「开始 / 停止」按钮（面板逻辑坐标；{@code g} 的 pose 已处于面板坐标系）。
     *
     * @param g       GUI 上下文
     * @param font    字体
     * @param x,y     左上角（逻辑坐标）
     * @param w,h     尺寸
     * @param enabled 手动运行开关是否已打开（true 显示「停止」+ PAUSE；false 显示「开始」+ PLAY）
     * @param hover   是否悬停（提亮面 + 金色外圈）
     */
    public static void draw(GuiGraphics g, Font font, int x, int y, int w, int h,
                            boolean enabled, boolean hover) {
        if (w <= 0 || h <= 0) {
            return;
        }
        int face;
        int hi;
        if (enabled) {
            face = hover ? COL_STOP_HOVER : COL_STOP;
            hi = hover ? 0xFFFF9A68 : COL_STOP_HI;
        } else {
            face = hover ? COL_START_HOVER : COL_START;
            hi = hover ? 0xFFA8F0B0 : COL_START_HI;
        }
        // 1px 外框（hover 金框）+ 键帽面 + 顶高光
        g.fill(x, y, x + w, y + h, hover ? COL_EDGE_HOVER : COL_EDGE);
        g.fill(x + 1, y + 1, x + w - 1, y + h - 1, face);
        if (h >= 4) {
            g.fill(x + 1, y + 1, x + w - 1, y + 2, hi);
        }
        if (w < 24 || h < 11) {
            return;
        }
        // 11×11 图标（PLAY = 可点开始；PAUSE = 可点停止）+ 文字，整体水平居中
        String label = Component.translatable(labelKey(enabled)).getString();
        int tw = font.width(label);
        int iconW = PanelIcons.SIZE;
        int gap = 3;
        int contentW = iconW + gap + tw;
        int ix = x + Math.max(2, (w - contentW) / 2);
        int ty = y + Math.max(1, (h - 8) / 2);
        PanelIcons.draw(g, enabled ? Icon.PAUSE : Icon.PLAY, ix, y + (h - iconW) / 2, COL_TEXT);
        g.drawString(font, label, ix + iconW + gap, ty, COL_TEXT & 0xFFFFFF, false);
    }
}
