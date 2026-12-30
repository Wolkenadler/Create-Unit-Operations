/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.Locale;

import com.rog.unit_operations.block.SortingBalance;
import com.rog.unit_operations.client.gui.MachinePanelScreen;
import com.rog.unit_operations.menu.SortingTableMenu;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;

/**
 * <b>分选摇床中控台面板</b> —— 对应 {@link SortingTableMenu}。
 *
 * <p>无物品槽；显示状态（核对中 / 未成型 / 分选中 / 待料 / 缺动力）、分选进度、
 * 转速、应力门槛与总出矿概率。
 */
public class SortingTableScreen extends MachinePanelScreen<SortingTableMenu> {

    private static final int STATUS_Y = 18;
    private static final int PROGRESS_Y = 31;
    private static final int SPEED_Y = 44;
    private static final int POWER_Y = 59;
    private static final int YIELD_Y = 71;
    /** 转速条量程（RPM，只作显示比例尺）。 */
    private static final int RPM_SCALE = 256;

    public SortingTableScreen(SortingTableMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, SortingTableMenu.PANEL_W, SortingTableMenu.PANEL_H);
    }

    @Override
    protected void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        String line = Component.translatable("gui.unit_operations.machine_panel.status",
                statusComponent()).getString();
        drawTextClipped(g, line, ox + 10, oy + STATUS_Y, statusColor(), 1.0F, 0, 180);

        int progress = this.menu.getProgress();
        int required = this.menu.getRequired();
        drawBar(g, ox + 10, oy + PROGRESS_Y, 180, 11, ratio(progress, required),
                COL_GREEN, COL_GREEN_HI,
                Component.translatable("gui.unit_operations.machine_panel.progress").getString(),
                required <= 0 ? "—" : progress + " / " + required + " (" + pct(progress, required) + ")");

        float rpm = this.menu.getSpeedTenths() / 10.0F;
        drawBar(g, ox + 10, oy + SPEED_Y, 180, 11, clamp01(rpm / RPM_SCALE),
                COL_AMBER, COL_AMBER_HI,
                Component.translatable("gui.unit_operations.machine_panel.speed").getString(),
                String.format(Locale.ROOT, "%.1f RPM", rpm));

        String power = Component.translatable("tooltip.unit_operations.sorting.power",
                (int) SortingBalance.MIN_RPM, (int) SortingBalance.STRESS_SU).getString();
        drawText(g, power, ox + 10, oy + POWER_Y, COL_TEXT, 1.0F, 0);
        String yield = Component.translatable("tooltip.unit_operations.sorting.yield",
                String.format(Locale.ROOT, "%.2f", SortingBalance.TOTAL_ORE_CHANCE * 100.0D))
                .getString();
        drawText(g, yield, ox + 10, oy + YIELD_Y, COL_SUB, 1.0F, 0);
    }

    private Component statusComponent() {
        int structure = this.menu.getStructureState();
        if (structure == 0) {
            return Component.translatable("gui.unit_operations.machine_panel.sorting.pending");
        }
        if (structure == 2) {
            return Component.translatable("gui.unit_operations.machine_panel.sorting.missing",
                    this.menu.getMismatchCount());
        }
        if (this.menu.isSorting()) {
            return Component.translatable("gui.unit_operations.machine_panel.sorting.running");
        }
        if ((this.menu.getRequired() > 0 || this.menu.getProgress() > 0)
                && !this.menu.isPowered()) {
            return Component.translatable("gui.unit_operations.machine_panel.sorting.paused_power");
        }
        return Component.translatable("gui.unit_operations.machine_panel.sorting.waiting");
    }

    private int statusColor() {
        int structure = this.menu.getStructureState();
        if (structure == 0) {
            return COL_AMBER;
        }
        if (structure == 2) {
            return COL_RED_HI;
        }
        if (this.menu.isSorting()) {
            return COL_GREEN_HI;
        }
        if ((this.menu.getRequired() > 0 || this.menu.getProgress() > 0)
                && !this.menu.isPowered()) {
            return COL_AMBER;
        }
        return COL_TEXT;
    }
}
