/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import com.rog.unit_operations.block.StationKind;

/**
 * <b>ProcessStation 面板几何（独立双框 · 2026-12-26 已拍板）</b> —— 菜单与屏幕共用同一组常量。
 *
 * <h2>布局（总高 240 逻辑像素）</h2>
 * <pre>
 *   机器 UI 面板  宽 176/200/208（按工位，见 {@link #panelWidth}）× 高 134，位于 (0,0)
 *   缝           10 px
 *   玩家物品栏   176 × 96（原版外观，独立框），位于 (invX, 144)
 *   总高         134 + 10 + 96 = 240
 * </pre>
 *
 * <h2>槽位约定</h2>
 * <ul>
 *   <li><b>机器槽</b>（面板相对）：6 输入 3×2 槽井在 (7,30) 起 / 2 输出 1×2 槽井在 (67,30) 起 /
 *       EBEAM 芯片槽井在 (128,30)；菜单里的 {@code Slot} 坐标是「槽井左上角 + 1」（原版物品画在
 *       x,y，悬停高亮在 x-1,y-1）。</li>
 *   <li><b>玩家槽</b>（面板相对）：物品栏面板内：3×9 背包槽井 (7,17) 起 / 1×9 快捷栏槽井 (7,75)，
 *       加物品栏原点 (invX, 144)。</li>
 * </ul>
 *
 * <p>纯常量 / 纯函数（零 {@code net.minecraft} import），离线自测可直接断言。
 */
public final class StationGuiLayout {

    private StationGuiLayout() {
    }

    /** 机器 UI 面板高。 */
    public static final int PANEL_H = 134;
    /** 机器 UI 与物品栏之间的缝。 */
    public static final int INV_GAP = 10;
    /** 玩家物品栏面板宽 / 高（原版外观）。 */
    public static final int INV_W = 176;
    public static final int INV_H = 96;
    /** 整屏逻辑高度：面板 + 缝 + 物品栏 = 240。 */
    public static final int STACK_H = PANEL_H + INV_GAP + INV_H;
    /** 物品栏面板在整屏里的 y 原点。 */
    public static final int INV_Y = PANEL_H + INV_GAP;

    // ── 机器槽井（面板相对，18×18 槽井左上角）────────────────────────────────
    public static final int WELL_INPUT_X = 7;
    public static final int WELL_INPUT_Y = 30;
    public static final int WELL_OUTPUT_X = 67;
    public static final int WELL_OUTPUT_Y = 30;
    public static final int WELL_CHIP_X = 128;
    public static final int WELL_CHIP_Y = 30;
    public static final int WELL_PITCH = 18;
    public static final int INPUT_COLS = 3;
    public static final int INPUT_ROWS = 2;

    // ── 菜单 Slot 坐标（面板相对；= 槽井 + 1）─────────────────────────────────
    public static final int INPUT_X = WELL_INPUT_X + 1;
    public static final int INPUT_Y = WELL_INPUT_Y + 1;
    public static final int OUTPUT_X = WELL_OUTPUT_X + 1;
    public static final int OUTPUT_Y = WELL_OUTPUT_Y + 1;
    public static final int CHIP_X = WELL_CHIP_X + 1;
    public static final int CHIP_Y = WELL_CHIP_Y + 1;

    // ── 物品栏槽井（物品栏面板相对）─────────────────────────────────────────
    public static final int INV_WELL_X = 7;
    public static final int INV_WELL_Y = 17;
    /** 背包第一行菜单 Slot 的 y（= 物品栏原点 + 槽井 y + 1）。 */
    public static final int INV_ROW_Y = INV_Y + INV_WELL_Y + 1;
    /** 快捷栏菜单 Slot 的 y。 */
    public static final int HOTBAR_Y = INV_Y + 75 + 1;
    /** 背包 / 快捷栏第一列菜单 Slot 的 x（物品栏面板相对；还要加 {@link #inventoryX}）。 */
    public static final int INV_COL_X = INV_WELL_X + 1;

    /** 物品栏标签（原版「物品栏」字）在面板相对坐标里的位置。 */
    public static final int INV_LABEL_X = 8;
    public static final int INV_LABEL_Y = 4;

    /**
     * @param kind 工位种类（客户端 BE 尚未同步时可传 {@code null}）
     * @return 机器 UI 面板宽：电弧炉 / 显影站 / 溅射台 = 200，其余 = 208
     */
    public static int panelWidth(StationKind kind) {
        if (kind == StationKind.ARC_FURNACE
                || kind == StationKind.DEVELOP
                || kind == StationKind.SPUTTER) {
            return 200;
        }
        return 208;
    }

    /** @return 物品栏面板的 x 原点（在机器面板宽度内水平居中）。 */
    public static int inventoryX(StationKind kind) {
        return (panelWidth(kind) - INV_W) / 2;
    }

    /** @return 整屏宽度（= 机器面板宽，>= 物品栏宽）。 */
    public static int screenWidth(StationKind kind) {
        return Math.max(panelWidth(kind), INV_W);
    }

    /** @return 玩家背包第 {@code col} 列槽位的 x（面板相对）。 */
    public static int inventorySlotX(StationKind kind, int col) {
        return inventoryX(kind) + INV_COL_X + col * WELL_PITCH;
    }

    /** @return 玩家背包第 {@code row} 行（0..2）槽位的 y（面板相对）。 */
    public static int inventorySlotY(int row) {
        return INV_ROW_Y + row * WELL_PITCH;
    }

    /** @return 快捷栏槽位的 y（面板相对）。 */
    public static int hotbarSlotY() {
        return HOTBAR_Y;
    }
}
