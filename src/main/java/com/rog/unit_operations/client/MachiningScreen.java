/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.Locale;

import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.block.MachiningBalance;
import com.rog.unit_operations.client.gui.ClientResearchHint;
import com.rog.unit_operations.client.gui.MachinePanelScreen;
import com.rog.unit_operations.menu.MachiningMenu;
import com.rog.unit_operations.menu.MachinePanelFluid;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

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

    // ── 刀头槽文案键（2026-12-30）：标签带本机刀头物品名 / 缺刀头写明要放哪件 / 空槽悬停提示 ──
    /** 旧标签（解析不到本机刀头物品时的回退键：「刀头」/「Tool」）。 */
    private static final String TOOL_LABEL_KEY = "gui.unit_operations.machining.tool_label";
    /** 「刀头：%s」/「Tool: %s」（%s = 本机刀头物品的 hover name：车床=车刀 / 铣床=铣刀）。 */
    private static final String TOOL_LABEL_NAMED_KEY = "gui.unit_operations.machining.tool_label_named";
    /** PAUSED_TOOL 状态行：「缺刀头（需放入 %s）」/「No tool (insert %s)」。 */
    private static final String TOOL_MISSING_NAMED_KEY = "gui.unit_operations.machining.tool_missing_named";
    /** 悬停空刀头槽 tooltip：「刀头槽只接受：%s（其他刀具放不进去）」。 */
    private static final String TOOL_SLOT_HINT_KEY = "gui.unit_operations.machining.tool_slot_hint";

    /** 当前帧的科研门禁提示（仅当成型 + 手动开启 + IDLE 且本机存在锁定配方时非空）。 */
    private ClientResearchHint.Hint researchHint;
    /** 状态行本帧是否正在显示「需研究」提示（statusColor / render hover 共用）。 */
    private boolean researchHintShown;

    public MachiningScreen(MachiningMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, MachiningMenu.PANEL_W, MachiningMenu.PANEL_H);
    }

    @Override
    protected void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        this.researchHint = null;
        this.researchHintShown = false;
        // 右上角徽标：车床 / 卧式铣床
        drawText(g, tr(this.menu.isLathe()
                        ? "gui.unit_operations.machining.title.lathe"
                        : "gui.unit_operations.machining.title.machine_tool"),
                ox + this.panelW - 6, oy + 4, COL_AMBER, 0.75F, 2);

        // 槽井 + 标签
        drawText(g, tr("gui.unit_operations.machine_panel.input"),
                ox + MachiningMenu.INPUT_X, oy + 14, COL_SUB, 1.0F, 0);
        // 刀头标签带本机刀头物品名（车床=车刀 / 铣床=铣刀）；居中限宽 44px，不压 x=110 的输出标签。
        drawTextClipped(g, toolLabel().getString(),
                ox + MachiningMenu.TOOL_X, oy + 14, COL_SUB, 0.75F, 1, 44.0F);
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
        if (!this.menu.isManualRunEnabled()) {
            // 手动停止 / 默认待机（2026-12-30）：盖过 IDLE / RUNNING 等旧状态文案，避免与「开始」矛盾。
            return Component.translatable("gui.unit_operations.manual_run.status.stopped");
        }
        GasMachineBalance.Status[] values = GasMachineBalance.Status.values();
        int ordinal = Math.max(0, Math.min(values.length - 1, this.menu.getStatusOrdinal()));
        GasMachineBalance.Status st = values[ordinal];
        if (st == GasMachineBalance.Status.PAUSED_TOOL) {
            // 缺刀头写明要放哪件刀头（车刀 / 铣刀）；解析不到物品时回退旧状态键。
            Component toolName = toolItemName();
            if (toolName != null) {
                return Component.translatable(TOOL_MISSING_NAMED_KEY, toolName);
            }
        }
        if (st == GasMachineBalance.Status.IDLE) {
            // 已手动开启、无其它阻塞却仍待机：本机存在被科研门禁锁住的配方 ⇒ 「需研究：<节点>」。
            ClientResearchHint.Hint hint = ClientResearchHint.forMachine(
                    this.minecraft, this.menu.getMachineId());
            if (hint != null) {
                this.researchHint = hint;
                this.researchHintShown = true;
                return hint.shortLine();
            }
        }
        return Component.translatable("tooltip.unit_operations.gas_machine.status."
                + st.name().toLowerCase(Locale.ROOT));
    }

    private int statusColor() {
        int structure = this.menu.getStructureState();
        if (structure == 2) {
            return COL_RED_HI;
        }
        if (structure == 0) {
            return COL_AMBER;
        }
        if (!this.menu.isManualRunEnabled()) {
            return COL_AMBER;
        }
        if (this.researchHintShown) {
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

    /**
     * 本机刀头物品的显示名（hover name）—— 车床 {@code unit_operations:turning_tool}（车刀）/
     * 卧式铣床 {@code unit_operations:milling_cutter}（铣刀）；由 {@code menu.getMachineId()} 推出。
     *
     * @return 显示名；机器 id 为空（客户端 BE 缺失）/ 未知机器 / 注册表查不到 ⇒ {@code null}（调用方回退旧文案）
     */
    private Component toolItemName() {
        String id = MachiningBalance.toolItemIdFor(this.menu.getMachineId());
        if (id == null || id.isEmpty()) {
            return null;
        }
        ResourceLocation key = ResourceLocation.tryParse(id);
        if (key == null) {
            return null;
        }
        Item item = BuiltInRegistries.ITEM.get(key);
        if (item == null || item == Items.AIR) {
            return null;
        }
        return new ItemStack(item).getHoverName();
    }

    /** 刀头标签：「刀头：车刀 / 铣刀」；解析不到本机刀头时回退旧的「刀头」。 */
    private Component toolLabel() {
        Component name = toolItemName();
        return name != null
                ? Component.translatable(TOOL_LABEL_NAMED_KEY, name)
                : Component.translatable(TOOL_LABEL_KEY);
    }

    /**
     * 父类 render 之后补两条纯客户端提示（不动父类的缩放 / tooltip / 手动开关）：
     * <ol>
     *   <li>悬停<b>空刀头槽</b>：写明该槽只收哪件刀头（放错刀头静默拒绝，玩家看不出原因）；</li>
     *   <li>状态行正在显示「需研究」时悬停它：给出完整前置（{@link ClientResearchHint.Hint#fullLine()}）。</li>
     * </ol>
     */
    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.render(graphics, mouseX, mouseY, partialTick);
        Slot hovered = this.getSlotUnderMouse();
        if (hovered != null && hovered.index == MachiningMenu.TOOL_SLOT
                && hovered.getItem().isEmpty()) {
            Component toolName = toolItemName();
            if (toolName != null) {
                graphics.renderTooltip(this.font,
                        Component.translatable(TOOL_SLOT_HINT_KEY, toolName), mouseX, mouseY);
                return;
            }
        }
        if (this.researchHintShown && this.researchHint != null) {
            double lx = toLogicalX(mouseX);
            double ly = toLogicalY(mouseY);
            if (lx >= BAR_X && lx < BAR_X + BAR_W && ly >= STATUS_Y && ly < STATUS_Y + 9) {
                graphics.renderTooltip(this.font, this.researchHint.fullLine(), mouseX, mouseY);
            }
        }
    }

    private static String tr(String key, Object... args) {
        return Component.translatable(key, args).getString();
    }
}
