/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.Locale;

import com.rog.unit_operations.block.ChemistryPoolBalance;
import com.rog.unit_operations.client.gui.MachinePanelScreen;
import com.rog.unit_operations.menu.ChemistryPoolMenu;
import com.rog.unit_operations.menu.MachinePanelFluid;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;

/**
 * <b>化学反应池终端面板</b> —— 对应 {@link ChemistryPoolMenu}。
 *
 * <p>18 输入（6×3）+ 9 输出（3×3）；4 组罐（输入液 / 输入气 / 输出液 / 输出气，
 * 各 2×4000 mB）、进度、电量、状态。
 */
public class ChemistryPoolScreen extends MachinePanelScreen<ChemistryPoolMenu> {

    private static final int LABEL_Y = 14;
    private static final int TANK_Y0 = 82;
    private static final int TANK_ROW = 11;
    private static final int TANK_W = 148;
    private static final int TANK_H = 10;
    private static final int TANK_COL0 = 8;
    private static final int TANK_COL1 = 164;
    private static final int RIGHT_X = 196;
    private static final int RIGHT_W = 116;
    private static final float TANK_TEXT_SCALE = 0.75F;

    public ChemistryPoolScreen(ChemistryPoolMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, ChemistryPoolMenu.PANEL_W, ChemistryPoolMenu.PANEL_H);
    }

    @Override
    protected void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        drawText(g, Component.translatable("tooltip.unit_operations.chemistry_pool.input").getString(),
                ox + ChemistryPoolMenu.INPUT_X, oy + LABEL_Y, COL_SUB, 1.0F, 0);
        drawText(g, Component.translatable("tooltip.unit_operations.chemistry_pool.output").getString(),
                ox + ChemistryPoolMenu.OUTPUT_X, oy + LABEL_Y, COL_SUB, 1.0F, 0);
        for (int row = 0; row < ChemistryPoolMenu.INPUT_ROWS; row++) {
            for (int col = 0; col < ChemistryPoolMenu.INPUT_COLS; col++) {
                drawSlotWell(g, ox + ChemistryPoolMenu.INPUT_X + col * 18,
                        oy + ChemistryPoolMenu.INPUT_Y + row * 18);
            }
        }
        for (int row = 0; row < ChemistryPoolMenu.OUTPUT_ROWS; row++) {
            for (int col = 0; col < ChemistryPoolMenu.OUTPUT_COLS; col++) {
                drawSlotWell(g, ox + ChemistryPoolMenu.OUTPUT_X + col * 18,
                        oy + ChemistryPoolMenu.OUTPUT_Y + row * 18);
            }
        }

        // 4 组罐 × 2 列（tank0 左 / tank1 右）
        for (int group = 0; group < 4; group++) {
            int cap = group < 2 ? ChemistryPoolBalance.INPUT_TANK_CAPACITY
                    : ChemistryPoolBalance.OUTPUT_TANK_CAPACITY;
            int color = switch (group) {
                case ChemistryPoolMenu.GROUP_INPUT_LIQUID -> COL_BLUE;
                case ChemistryPoolMenu.GROUP_INPUT_GAS -> COL_AMBER;
                case ChemistryPoolMenu.GROUP_OUTPUT_LIQUID -> COL_GREEN;
                default -> COL_GREEN_HI;
            };
            int hi = switch (group) {
                case ChemistryPoolMenu.GROUP_INPUT_LIQUID -> COL_BLUE_HI;
                case ChemistryPoolMenu.GROUP_INPUT_GAS -> COL_AMBER_HI;
                case ChemistryPoolMenu.GROUP_OUTPUT_LIQUID -> COL_GREEN_HI;
                default -> COL_GREEN_HI;
            };
            String key = switch (group) {
                case ChemistryPoolMenu.GROUP_INPUT_LIQUID ->
                        "gui.unit_operations.machine_panel.chem_fluid_in_fmt";
                case ChemistryPoolMenu.GROUP_INPUT_GAS ->
                        "gui.unit_operations.machine_panel.chem_gas_in_fmt";
                case ChemistryPoolMenu.GROUP_OUTPUT_LIQUID ->
                        "gui.unit_operations.machine_panel.chem_fluid_out_fmt";
                default -> "gui.unit_operations.machine_panel.chem_gas_out_fmt";
            };
            for (int tank = 0; tank < 2; tank++) {
                int x = tank == 0 ? TANK_COL0 : TANK_COL1;
                int y = TANK_Y0 + group * TANK_ROW;
                int amount = this.menu.getTankAmount(group, tank);
                String label = Component.translatable(key, tank + 1).getString() + " · "
                        + MachinePanelFluid.displayName(this.menu.getTankFluid(group, tank));
                drawBar(g, ox + x, oy + y, TANK_W, TANK_H, ratio(amount, cap), color, hi,
                        label, amount + " / " + cap + " mB", TANK_TEXT_SCALE);
            }
        }

        // 右列：进度 / 电量 / 状态
        int progress = this.menu.getProgress();
        int time = Math.max(1, this.menu.getProcessingTime());
        drawBar(g, ox + RIGHT_X, oy + 24, RIGHT_W, 11,
                ratio(progress, time), COL_GREEN, COL_GREEN_HI,
                Component.translatable("gui.unit_operations.machine_panel.progress").getString(),
                progress + "/" + time + " " + pct(progress, time));
        int energy = this.menu.getEnergy();
        int cap = ChemistryPoolBalance.ENERGY_CAPACITY;
        drawBar(g, ox + RIGHT_X, oy + 38, RIGHT_W, 11,
                ratio(energy, cap), COL_BLUE, COL_BLUE_HI,
                Component.translatable("gui.unit_operations.machine_panel.energy").getString(),
                energy + " / " + cap + " FE");

        String line = Component.translatable("tooltip.unit_operations.chemistry_pool.status",
                statusComponent()).getString();
        drawWrappedText(g, line, ox + RIGHT_X, oy + 54, RIGHT_W, statusColor(), 10);
    }

    private Component statusComponent() {
        int structure = this.menu.getStructureState();
        if (structure == 0) {
            return Component.translatable("tooltip.unit_operations.chemistry_pool.status.pending");
        }
        if (structure == 2) {
            return Component.translatable("tooltip.unit_operations.chemistry_pool.status.missing",
                    this.menu.getMismatchCount());
        }
        ChemistryPoolBalance.Status[] values = ChemistryPoolBalance.Status.values();
        int ordinal = Math.max(0, Math.min(values.length - 1, this.menu.getStatusOrdinal()));
        return Component.translatable("tooltip.unit_operations.chemistry_pool.status."
                + values[ordinal].name().toLowerCase(Locale.ROOT));
    }

    private int statusColor() {
        int structure = this.menu.getStructureState();
        if (structure == 2) {
            return COL_RED_HI;
        }
        if (structure == 0) {
            return COL_AMBER;
        }
        ChemistryPoolBalance.Status[] values = ChemistryPoolBalance.Status.values();
        int ordinal = this.menu.getStatusOrdinal();
        if (ordinal >= 0 && ordinal < values.length) {
            if (values[ordinal] == ChemistryPoolBalance.Status.RUNNING) {
                return COL_GREEN_HI;
            }
            if (values[ordinal] == ChemistryPoolBalance.Status.IDLE) {
                return COL_TEXT;
            }
        }
        return COL_AMBER;
    }
}
