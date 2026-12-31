/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.Locale;

import com.rog.unit_operations.block.SortingBalance;
import com.rog.unit_operations.client.gui.ClientResearchHint;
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

    /** 当前帧的科研门禁提示（仅成型 + 手动开启 + 无动力阻塞 + 有锁定配方时非空）。 */
    private ClientResearchHint.Hint researchHint;
    /** 状态行本帧是否正在显示「需研究」提示（statusColor / render hover 共用）。 */
    private boolean researchHintShown;

    public SortingTableScreen(SortingTableMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, SortingTableMenu.PANEL_W, SortingTableMenu.PANEL_H);
    }

    @Override
    protected void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        this.researchHint = null;
        this.researchHintShown = false;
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

        // 2026-12-31：统一为应力口径 —— 两个参数都是需求 / 占用应力（SU），不再传 RPM 门槛。
        String power = Component.translatable("tooltip.unit_operations.sorting.power",
                (int) SortingBalance.STRESS_SU, (int) SortingBalance.STRESS_SU).getString();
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
        if (!this.menu.isManualRunEnabled()) {
            // 手动停止 / 默认待机（2026-12-30）：盖过分选 / 缺动力等旧状态文案，避免与「开始」矛盾。
            return Component.translatable("gui.unit_operations.manual_run.status.stopped");
        }
        if (this.menu.isSorting()) {
            return Component.translatable("gui.unit_operations.machine_panel.sorting.running");
        }
        if ((this.menu.getRequired() > 0 || this.menu.getProgress() > 0)
                && !this.menu.isPowered()) {
            return Component.translatable("gui.unit_operations.machine_panel.sorting.paused_power");
        }
        if (!this.menu.isPowered()) {
            return Component.translatable("gui.unit_operations.machine_panel.sorting.paused_power");
        }
        // 已手动开启、成型、有动力却未在分选：分选配方被科研门禁锁住 ⇒ 「需研究：<节点>」。
        ClientResearchHint.Hint hint = ClientResearchHint.forSorting(this.minecraft);
        if (hint != null) {
            this.researchHint = hint;
            this.researchHintShown = true;
            return hint.shortLine();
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
        if (!this.menu.isManualRunEnabled()) {
            return COL_AMBER;
        }
        if (this.researchHintShown) {
            return COL_AMBER;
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

    /** 父类 render 之后补 hover：状态行（x=10 起、y=18、宽 180）正在显示「需研究」时给出完整前置。 */
    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.render(graphics, mouseX, mouseY, partialTick);
        if (!this.researchHintShown || this.researchHint == null) {
            return;
        }
        double lx = toLogicalX(mouseX);
        double ly = toLogicalY(mouseY);
        if (lx >= 10 && lx < 190 && ly >= STATUS_Y && ly < STATUS_Y + 9) {
            graphics.renderTooltip(this.font, this.researchHint.fullLine(), mouseX, mouseY);
        }
    }
}
