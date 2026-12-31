/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.block.ElectrolysisGasBalance;
import com.rog.unit_operations.blockentity.ChemicalReactionPoolBlockEntity;
import com.rog.unit_operations.blockentity.ElectrolysisCellBlockEntity;
import com.rog.unit_operations.client.gui.ClientResearchHint;
import com.rog.unit_operations.client.gui.MachinePanelScreen;
import com.rog.unit_operations.menu.ElectrolysisPoolMenu;
import com.rog.unit_operations.menu.MachinePanelFluid;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;

/**
 * <b>电解池终端面板</b> —— 对应 {@link ElectrolysisPoolMenu}。
 *
 * <p>18 输入（6×3）+ 9 输出（3×3）+ 阳极 / 阴极槽；电解液（2）/ 副产 / 积气罐读数、
 * 进度、电量（/20000 FE）、状态。
 */
public class ElectrolysisPoolScreen extends MachinePanelScreen<ElectrolysisPoolMenu> {

    private static final int TANK_ROW0 = 98;
    private static final int TANK_ROW1 = 110;
    private static final int TANK_W = 110;
    private static final int TANK_H = 10;
    private static final int TANK_COL0 = 8;
    private static final int TANK_COL1 = 122;
    private static final float TANK_TEXT_SCALE = 0.75F;
    private static final int PROGRESS_Y = 124;
    private static final int ENERGY_Y = 137;
    private static final int STATUS_Y = 152;

    /** 当前帧的科研门禁提示（仅成型 + 手动开启 + 待机且电解精炼配方被锁时非空）。 */
    private ClientResearchHint.Hint researchHint;
    /** 状态行本帧是否正在显示「需研究」提示（statusColor / render hover 共用）。 */
    private boolean researchHintShown;

    public ElectrolysisPoolScreen(ElectrolysisPoolMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, ElectrolysisPoolMenu.PANEL_W,
                ElectrolysisPoolMenu.PANEL_H);
    }

    @Override
    protected void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        this.researchHint = null;
        this.researchHintShown = false;
        for (int row = 0; row < ElectrolysisPoolMenu.INPUT_ROWS; row++) {
            for (int col = 0; col < ElectrolysisPoolMenu.INPUT_COLS; col++) {
                drawSlotWell(g, ox + ElectrolysisPoolMenu.INPUT_X + col * 18,
                        oy + ElectrolysisPoolMenu.INPUT_Y + row * 18);
            }
        }
        for (int row = 0; row < ElectrolysisPoolMenu.OUTPUT_ROWS; row++) {
            for (int col = 0; col < ElectrolysisPoolMenu.OUTPUT_COLS; col++) {
                drawSlotWell(g, ox + ElectrolysisPoolMenu.OUTPUT_X + col * 18,
                        oy + ElectrolysisPoolMenu.OUTPUT_Y + row * 18);
            }
        }
        // 电极槽 + 标签
        drawSlotWell(g, ox + ElectrolysisPoolMenu.ANODE_X, oy + ElectrolysisPoolMenu.ANODE_Y);
        drawSlotWell(g, ox + ElectrolysisPoolMenu.CATHODE_X, oy + ElectrolysisPoolMenu.CATHODE_Y);
        drawText(g, Component.translatable("gui.unit_operations.machine_panel.anode").getString(),
                ox + ElectrolysisPoolMenu.ANODE_X + 22, oy + ElectrolysisPoolMenu.ANODE_Y + 4,
                COL_AMBER_HI, 1.0F, 0);
        drawText(g, Component.translatable("gui.unit_operations.machine_panel.cathode").getString(),
                ox + ElectrolysisPoolMenu.CATHODE_X + 22, oy + ElectrolysisPoolMenu.CATHODE_Y + 4,
                COL_BLUE_HI, 1.0F, 0);

        // 电解液 2 罐（上排）
        int inCap = ChemicalReactionPoolBlockEntity.INPUT_CAPACITY;
        for (int i = 0; i < 2; i++) {
            int amount = this.menu.getElectrolyteAmount(i);
            String label = Component.translatable(
                    "gui.unit_operations.machine_panel.electrolyte_fmt", i + 1).getString()
                    + " · " + MachinePanelFluid.displayName(this.menu.getElectrolyteId(i));
            drawBar(g, ox + (i == 0 ? TANK_COL0 : TANK_COL1), oy + TANK_ROW0, TANK_W, TANK_H,
                    ratio(amount, inCap), COL_BLUE, COL_BLUE_HI,
                    label, amount + " / " + inCap + " mB", TANK_TEXT_SCALE);
        }
        // 副产 / 积气（下排）
        int byCap = ElectrolysisGasBalance.BYPRODUCT_TANK_CAPACITY;
        int byAmount = this.menu.getByproductAmount();
        drawBar(g, ox + TANK_COL0, oy + TANK_ROW1, TANK_W, TANK_H,
                ratio(byAmount, byCap), COL_GREEN, COL_GREEN_HI,
                Component.translatable("gui.unit_operations.machine_panel.byproduct").getString()
                        + " · " + MachinePanelFluid.displayName(this.menu.getByproductId()),
                byAmount + " / " + byCap + " mB", TANK_TEXT_SCALE);
        int gasCap = ElectrolysisGasBalance.GAS_TANK_CAPACITY;
        int gasAmount = this.menu.getGasAmount();
        drawBar(g, ox + TANK_COL1, oy + TANK_ROW1, TANK_W, TANK_H,
                ratio(gasAmount, gasCap), COL_AMBER, COL_AMBER_HI,
                Component.translatable("gui.unit_operations.machine_panel.gas_accum").getString()
                        + " · " + MachinePanelFluid.displayName(this.menu.getGasId()),
                gasAmount + " / " + gasCap + " mB", TANK_TEXT_SCALE);

        // 进度 / 电量
        int progress = this.menu.getProgress();
        int time = this.menu.getProcessingTime();
        drawBar(g, ox + 8, oy + PROGRESS_Y, this.panelW - 16, 11,
                ratio(progress, time), COL_GREEN, COL_GREEN_HI,
                Component.translatable("gui.unit_operations.machine_panel.progress").getString(),
                time <= 0 ? "—" : progress + " / " + time + " (" + pct(progress, time) + ")");
        int energy = this.menu.getEnergy();
        int eCap = ElectrolysisCellBlockEntity.ENERGY_CAPACITY;
        drawBar(g, ox + 8, oy + ENERGY_Y, this.panelW - 16, 11,
                ratio(energy, eCap), COL_BLUE, COL_BLUE_HI,
                Component.translatable("gui.unit_operations.machine_panel.energy").getString(),
                energy + " / " + eCap + " FE");

        // 状态
        String line = Component.translatable("gui.unit_operations.machine_panel.status",
                statusComponent()).getString();
        drawTextClipped(g, line, ox + 8, oy + STATUS_Y, statusColor(), 1.0F, 0,
                this.panelW - 16);
    }

    private Component statusComponent() {
        int code = this.menu.getStatusCode();
        if (code != 0 && code != 1 && !this.menu.isManualRunEnabled()) {
            // 手动停止 / 默认待机（2026-12-30）：结构结论仍优先；成型后即使 progress>0（旧状态码 2 电解中）
            // 也显示手动停止，避免与「开始」按钮矛盾。
            return Component.translatable("gui.unit_operations.manual_run.status.stopped");
        }
        if (code == 5) {
            // 已手动开启、成型、有电解液 / 电极、电量够、未运行（待机）：
            // 若电解精炼配方被科研门禁锁住 ⇒ 「需研究：<节点>」（产气配方 2 条不受门禁，不在此列）。
            ClientResearchHint.Hint hint = ClientResearchHint.forElectrolysisRefining(this.minecraft);
            if (hint != null) {
                this.researchHint = hint;
                this.researchHintShown = true;
                return hint.shortLine();
            }
        }
        String key = switch (code) {
            case 0 -> "gui.unit_operations.machine_panel.electrolysis.pending";
            case 1 -> "gui.unit_operations.machine_panel.electrolysis.missing";
            case 2 -> "gui.unit_operations.machine_panel.electrolysis.running";
            case 3 -> "gui.unit_operations.machine_panel.electrolysis.paused_fe";
            case 4 -> "gui.unit_operations.machine_panel.electrolysis.waiting";
            default -> "gui.unit_operations.machine_panel.electrolysis.idle";
        };
        if (code == 1) {
            return Component.translatable(key, this.menu.getMismatchCount());
        }
        return Component.translatable(key);
    }

    private int statusColor() {
        int code = this.menu.getStatusCode();
        if (code != 0 && code != 1 && !this.menu.isManualRunEnabled()) {
            return COL_AMBER;
        }
        if (this.researchHintShown) {
            return COL_AMBER;
        }
        return switch (code) {
            case 0 -> COL_AMBER;
            case 1 -> COL_RED_HI;
            case 2 -> COL_GREEN_HI;
            case 3, 4 -> COL_AMBER;
            default -> COL_TEXT;
        };
    }

    /** 父类 render 之后补 hover：状态行（x=8 起、y=152、整行宽）正在显示「需研究」时给出完整前置。 */
    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.render(graphics, mouseX, mouseY, partialTick);
        if (!this.researchHintShown || this.researchHint == null) {
            return;
        }
        double lx = toLogicalX(mouseX);
        double ly = toLogicalY(mouseY);
        if (lx >= 8 && lx < 8 + this.panelW - 16 && ly >= STATUS_Y && ly < STATUS_Y + 9) {
            graphics.renderTooltip(this.font, this.researchHint.fullLine(), mouseX, mouseY);
        }
    }
}
