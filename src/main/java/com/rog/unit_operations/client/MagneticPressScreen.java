/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.Locale;

import com.rog.unit_operations.block.MagneticPressBalance;
import com.rog.unit_operations.client.gui.MachinePanelScreen;
import com.rog.unit_operations.menu.MagneticPressMenu;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;

/**
 * <b>磁场取向压机面板</b> —— 对应 {@link MagneticPressMenu}。
 *
 * <p>1 入 / 1 出槽；电量（/8000 FE）、进度、转速读数、状态（核对中 / 未成型 / 待机无配方 /
 * 应力不足或过载 / 缺电 / 原料不足或不匹配 / 输出满 / 压制中）。
 */
public class MagneticPressScreen extends MachinePanelScreen<MagneticPressMenu> {

    private static final int ENERGY_Y = 54;
    private static final int PROGRESS_Y = 67;
    private static final int SPEED_Y = 82;
    private static final int STATUS_Y = 94;

    public MagneticPressScreen(MagneticPressMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, MagneticPressMenu.PANEL_W, MagneticPressMenu.PANEL_H);
    }

    @Override
    protected void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        drawText(g, Component.translatable("gui.unit_operations.machine_panel.input").getString(),
                ox + MagneticPressMenu.INPUT_X, oy + 16, COL_SUB, 1.0F, 0);
        drawText(g, Component.translatable("gui.unit_operations.machine_panel.output").getString(),
                ox + MagneticPressMenu.OUTPUT_X, oy + 16, COL_SUB, 1.0F, 0);
        drawSlotWell(g, ox + MagneticPressMenu.INPUT_X, oy + MagneticPressMenu.INPUT_Y);
        drawSlotWell(g, ox + MagneticPressMenu.OUTPUT_X, oy + MagneticPressMenu.OUTPUT_Y);
        drawText(g, "->", ox + 96, oy + MagneticPressMenu.INPUT_Y + 4, COL_SUB, 1.0F, 0);

        int energy = this.menu.getEnergy();
        int eCap = MagneticPressBalance.ENERGY_CAPACITY;
        drawBar(g, ox + 10, oy + ENERGY_Y, 180, 11, ratio(energy, eCap),
                COL_BLUE, COL_BLUE_HI,
                Component.translatable("gui.unit_operations.machine_panel.energy").getString(),
                energy + " / " + eCap + " FE");

        int progress = this.menu.getProgress();
        int time = Math.max(1, this.menu.getProcessingTime());
        drawBar(g, ox + 10, oy + PROGRESS_Y, 180, 11, ratio(progress, time),
                COL_GREEN, COL_GREEN_HI,
                Component.translatable("gui.unit_operations.machine_panel.progress").getString(),
                progress + " / " + time + " (" + pct(progress, time) + ")");

        String speed = Component.translatable("tooltip.unit_operations.magnetic_press.speed",
                String.format(Locale.ROOT, "%.1f", this.menu.getSpeedTenths() / 10.0F)).getString();
        drawText(g, speed, ox + 10, oy + SPEED_Y, COL_TEXT, 1.0F, 0);

        String line = Component.translatable("gui.unit_operations.machine_panel.status",
                statusComponent()).getString();
        drawTextClipped(g, line, ox + 10, oy + STATUS_Y, statusColor(), 1.0F, 0, 180);
    }

    private Component statusComponent() {
        int code = this.menu.getStatusCode();
        if (code != 0 && code != 1 && !this.menu.isManualRunEnabled()) {
            // 手动停止 / 默认待机（2026-12-30）：结构结论仍优先；成型后统一显示手动停止。
            return Component.translatable("gui.unit_operations.manual_run.status.stopped");
        }
        return switch (code) {
            case 0 -> Component.translatable("tooltip.unit_operations.magnetic_press.pending");
            case 1 -> Component.translatable("tooltip.unit_operations.magnetic_press.missing",
                    this.menu.getMismatchCount());
            case 2 -> Component.translatable("gui.unit_operations.machine_panel.press.idle");
            case 3 -> Component.translatable("gui.unit_operations.machine_panel.press.stress");
            case 4 -> Component.translatable("gui.unit_operations.machine_panel.press.fe");
            case 5 -> Component.translatable("gui.unit_operations.machine_panel.press.input");
            case 6 -> Component.translatable("gui.unit_operations.machine_panel.press.output_full");
            default -> Component.translatable("gui.unit_operations.machine_panel.press.working");
        };
    }

    private int statusColor() {
        int code = this.menu.getStatusCode();
        if (code != 0 && code != 1 && !this.menu.isManualRunEnabled()) {
            return COL_AMBER;
        }
        return switch (code) {
            case 0 -> COL_AMBER;
            case 1 -> COL_RED_HI;
            case 2 -> COL_TEXT;
            case 7 -> COL_GREEN_HI;
            default -> COL_AMBER;
        };
    }
}
