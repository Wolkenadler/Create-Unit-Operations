/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

/**
 * <b>机器面板（5 类新 GUI）共用的几何口径</b> —— 零 MC import。
 *
 * <p>布局与 {@code ProcessStationScreen} 同一套：上方深色机器面板 + 10 px 缝 +
 * 独立原版物品栏框（176×96）。菜单建槽与屏幕画槽井必须用同一组常量，否则
 * 悬停 / 点击 / tooltip 会错位。
 */
public final class MachinePanelLayout {

    private MachinePanelLayout() {
    }

    /** 原版物品栏框宽。 */
    public static final int INV_W = 176;
    /** 原版物品栏框高（3 行背包 + 快捷栏）。 */
    public static final int INV_H = 96;
    /** 背包格槽位（物品格左上角）在物品栏框内的起点 x（= 槽井 x 7 + 1，与 19 工位同一口径）。 */
    public static final int INV_COL_X = 8;
    /** 背包第一行槽位在物品栏框内的 y（= 槽井 y 17 + 1）。 */
    public static final int INV_ROW_Y = 18;
    /** 快捷栏行槽位在物品栏框内的 y（= 槽井 y 75 + 1）。 */
    public static final int INV_HOTBAR_Y = 76;
    /** 物品栏标题在框内的 x / y（与 19 工位同一口径）。 */
    public static final int INV_LABEL_X = 8;
    public static final int INV_LABEL_Y = 4;
    /** 机器面板与物品栏框之间的缝。 */
    public static final int GAP = 10;

    /**
     * @param panelW 机器面板宽
     * @return 物品栏框相对面板左缘的 x（水平居中；面板窄于 176 时取 0）
     */
    public static int invX(int panelW) {
        return Math.max(0, (panelW - INV_W) / 2);
    }

    /**
     * @param panelH 机器面板高
     * @return 物品栏框相对面板上缘的 y
     */
    public static int invY(int panelH) {
        return panelH + GAP;
    }

    /**
     * @param panelH 机器面板高
     * @return 整屏逻辑高度（机器面板 + 缝 + 物品栏框）
     */
    public static int screenHeight(int panelH) {
        return invY(panelH) + INV_H;
    }
}
