/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.Locale;

import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.client.gui.MachinePanelScreen;
import com.rog.unit_operations.menu.MachiningMenu;
import com.rog.unit_operations.menu.MachinePanelFluid;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;

/**
 * <b>车床 / 卧式铣床专用面板</b> —— 对应 {@link MachiningMenu}。
 *
 * <p>内容：4 入 / 4 出物品槽 + 刀头槽（中）、冷却液 / 水条（种类 + 余量 + 倍率提示）、
 * 进度条、电量条、转速 / 应力状态行、刀头耐久条（剩余次数 / 1000）、状态行
 * （含缺冷却液 / 缺刀头）；右上角标题徽标区分车床 / 卧式铣床。
 */
public class MachiningScreen extends MachinePanelScreen<MachiningMenu> {

    private static final int BAR_X = 8;
    private static final int BAR_W = 180;
    private static final int BAR_H = 11;
    private static final int COOLANT_Y = 48;
    private static final int PROGRESS_Y = 63;
    private static final int ENERGY_Y = 77;
    private static final int RPM_Y = 91;
    private static final int TOOL_Y = 105;
    private static final int STATUS_Y = 120;

    /** 冷却液条主色（与 coolant 流体同族青绿）。 */
    private static final int COL_COOLANT = 0xFF2F9E8A;
    private static final int COL_COOLANT_HI = 0xFF67D8C4;

    public MachiningScreen(MachiningMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, MachiningMenu.PANEL_W, MachiningMenu.PANEL_H);
    }

    @Override
    protected void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        // 右上角徽标：车床 / 卧式铣床
        drawText(g, tr(this.menu.isLathe()
                        ? "gui.unit_operations.machining.title.lathe"
                        : "gui.unit_operations.machining.title.machine_tool"),
                ox + this.panelW - 6, oy + 4, COL_AMBER, 0.75F, 2);

        // 槽井 + 标签
        drawText(g, tr("gui.unit_operations.machine_panel.input"),
                ox + MachiningMenu.INPUT_X, oy + 14, COL_SUB, 1.0F, 0);
        drawText(g, tr("gui.unit_operations.machining.tool_label"),
                ox + MachiningMenu.TOOL_X, oy + 14, COL_SUB, 0.75F, 1);
        drawText(g, tr("gui.unit_operations.machine_panel.output"),
                ox + MachiningMenu.OUTPUT_X, oy + 14, COL_SUB, 1.0F, 0);
        for (int i = 0; i < MachiningMenu.INPUT_COUNT; i++) {
            drawSlotWell(g, ox + MachiningMenu.INPUT_X + i * 18, oy + MachiningMenu.INPUT_Y);
        }
        for (int i = 0; i < MachiningMenu.OUTPUT_COUNT; i++) {
            drawSlotWell(g, ox + MachiningMenu.OUTPUT_X + i * 18, oy + MachiningMenu.OUTPUT_Y);
        }
        drawSlotWell(g, ox + MachiningMenu.TOOL_X, oy + MachiningMenu.TOOL_Y);

        // 冷却液 / 水条
        int fluidCode = this.menu.getCoolantFluidCode();
        int coolantAmt = this.menu.getCoolantAmount();
        int coolantCap = this.menu.getCoolantCapacity();
        String fluidName = fluidCode == 0
                ? tr("gui.unit_operations.machining.coolant_none")
                : MachinePanelFluid.displayName(fluidCode);
        String coolantLabel = fluidName;
        int coolantColor = COL_COOLANT;
        int coolantHi = COL_COOLANT_HI;
        if (this.menu.isWaterCoolant()) {
            coolantLabel = tr("gui.unit_operations.machining.coolant_water_fmt", fluidName);
            coolantColor = COL_BLUE;
            coolantHi = COL_BLUE_HI;
        }
        drawBar(g, ox + BAR_X, oy + COOLANT_Y, BAR_W, BAR_H,
                ratio(coolantAmt, coolantCap), coolantColor, coolantHi,
                coolantLabel, coolantAmt + " / " + coolantCap + " mB");

        // 进度 / 电量
        int progress = this.menu.getProgress();
        int time = Math.max(1, this.menu.getProcessingTime());
        drawBar(g, ox + BAR_X, oy + PROGRESS_Y, BAR_W, BAR_H,
                ratio(progress, time), COL_GREEN, COL_GREEN_HI,
                tr("gui.unit_operations.machine_panel.progress"),
                progress + " / " + time + " (" + pct(progress, time) + ")");
        int energy = this.menu.getEnergy();
        int energyCap = GasMachineBalance.ENERGY_CAPACITY;
        drawBar(g, ox + BAR_X, oy + ENERGY_Y, BAR_W, BAR_H,
                ratio(energy, energyCap), COL_BLUE, COL_BLUE_HI,
                tr("gui.unit_operations.machine_panel.energy"),
                energy + " / " + energyCap + " FE");

        // 转速 / 应力行
        int rpm = this.menu.getRpm();
        int absRpm = Math.abs(rpm);
        boolean running = this.menu.getStatusOrdinal() == GasMachineBalance.Status.RUNNING.ordinal();
        String rpmState;
        int rpmColor;
        if (absRpm < 1) {
            rpmState = tr("gui.unit_operations.machining.rpm_none");
            rpmColor = COL_RED_HI;
        } else if (this.menu.getStatusOrdinal()
                == GasMachineBalance.Status.PAUSED_STRESS.ordinal()) {
            rpmState = tr("gui.unit_operations.machining.rpm_low");
            rpmColor = COL_AMBER_HI;
        } else {
            rpmState = tr("gui.unit_operations.machining.rpm_ok");
            rpmColor = running ? COL_GREEN_HI : COL_TEXT;
        }
        drawTextClipped(g, tr("gui.unit_operations.machining.rpm") + ": "
                        + tr("gui.unit_operations.machining.rpm_fmt", absRpm) + " · " + rpmState,
                ox + BAR_X + 2, oy + RPM_Y, rpmColor, 1.0F, 0, BAR_W - 4);

        // 刀头耐久条
        int toolLeft = this.menu.getToolUsesRemaining();
        int toolMax = Math.max(1, this.menu.getToolMaxUses());
        if (toolLeft <= 0) {
            drawBar(g, ox + BAR_X, oy + TOOL_Y, BAR_W, BAR_H, 0.0F, COL_RED, COL_RED_HI,
                    tr("gui.unit_operations.machining.tool_none"),
                    tr("gui.unit_operations.machining.tool_uses_fmt", 0, toolMax));
        } else {
            int toolColor = toolLeft * 5 < toolMax ? COL_RED_HI : COL_AMBER;
            int toolHi = toolLeft * 5 < toolMax ? 0xFFFF8A5A : COL_AMBER_HI;
            drawBar(g, ox + BAR_X, oy + TOOL_Y, BAR_W, BAR_H,
                    ratio(toolLeft, toolMax), toolColor, toolHi,
                    tr("gui.unit_operations.machining.tool_uses"),
                    tr("gui.unit_operations.machining.tool_uses_fmt", toolLeft, toolMax));
        }

        // 状态
        Component status = statusComponent();
        int color = statusColor();
        String line = Component.translatable("tooltip.unit_operations.gas_machine.status", status)
                .getString();
        drawTextClipped(g, line, ox + BAR_X, oy + STATUS_Y, color, 1.0F, 0, BAR_W);
    }

    private Component statusComponent() {
        int structure = this.menu.getStructureState();
        if (structure == 0) {
            return Component.translatable("tooltip.unit_operations.gas_machine.status.pending");
        }
        if (structure == 2) {
            return Component.translatable("tooltip.unit_operations.gas_machine.status.missing",
                    this.menu.getMismatchCount());
        }
        GasMachineBalance.Status[] values = GasMachineBalance.Status.values();
        int ordinal = Math.max(0, Math.min(values.length - 1, this.menu.getStatusOrdinal()));
        return Component.translatable("tooltip.unit_operations.gas_machine.status."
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
        int ordinal = this.menu.getStatusOrdinal();
        GasMachineBalance.Status[] values = GasMachineBalance.Status.values();
        if (ordinal >= 0 && ordinal < values.length) {
            GasMachineBalance.Status st = values[ordinal];
            if (st == GasMachineBalance.Status.RUNNING) {
                return COL_GREEN_HI;
            }
            if (st == GasMachineBalance.Status.IDLE) {
                return COL_TEXT;
            }
        }
        return COL_AMBER;
    }

    private static String tr(String key, Object... args) {
        return Component.translatable(key, args).getString();
    }
}
