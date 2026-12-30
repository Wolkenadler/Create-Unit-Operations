/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import com.rog.unit_operations.block.CryoFractionation;
import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.block.GasMachineBalance.GasTankState;
import com.rog.unit_operations.block.SeparationTargets;
import com.rog.unit_operations.client.gui.MachinePanelScreen;
import com.rog.unit_operations.client.widget.CryoSepLayout;
import com.rog.unit_operations.menu.GasMachineMenu;
import com.rog.unit_operations.menu.MachinePanelFluid;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;

/**
 * <b>气体机器面板（8 台共用）</b> —— 对应 {@link GasMachineMenu}。
 *
 * <p>显示：4 入 / 4 出物品槽、2 进气罐 / 2 出气罐（空分塔 20000，其余 4000）/ 进液罐、
 * 进度、电量（/20000 FE）、状态（8 态枚举 + 结构核对 / 缺格）。
 *
 * <p>🔴 深冷空分塔（{@link GasMachineMenu#isSeparator()}）主面板加高到 196×218：
 * 4 只气体罐行下各带 9px 成分副行，底部一行入口按钮「分离控制：分出 X ｜ 放掉 …」；
 * 点入口打开 176×312 模态「分离控制」：进气段（成分条）→ 单列 18 行列表（视口 8 行 +
 * 滚轮 + 3px 滚动条）→ 本批结果（行数自适应）→ 提示 / 关闭。写回链沿用
 * {@code handleInventoryButtonClick}：0..7 = 分出目标，8..25 = 翻转放掉位。
 */
public class GasMachineScreen extends MachinePanelScreen<GasMachineMenu> {

    private static final int TANK_X = 8;
    private static final int TANK_W = 180;
    private static final int TANK_H = 11;
    private static final int TANK_Y0 = 48;
    private static final int TANK_STEP = 12;
    private static final int RESULT_AVAIL = CryoSepLayout.RES_W - 14;

    private static final CryoSepLayout.Localizer LOC =
            (key, args) -> Component.translatable(key, args).getString();

    /** 分离控制模态开启 / 滚动（纯客户端状态，不存档不发包）。 */
    private boolean sepOpen;
    private int sepScroll;
    private boolean sepDragging;

    /** 模态几何：nslots / 面板高 / 局部原点（整屏 196×324 居中，floor 除）。 */
    private record ModalGeom(int nslots, int height, int ox, int oy) {
    }

    public GasMachineScreen(GasMachineMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, GasMachineMenu.PANEL_W, menu.panelHeight());
    }

    @Override
    protected void renderBg(GuiGraphics g, float partialTick, int mouseX, int mouseY) {
        super.renderBg(g, partialTick, mouseX, mouseY);
        if (this.sepOpen && this.menu.isSeparator()) {
            drawSepModal(g, mouseX, mouseY);
        }
    }

    @Override
    protected void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        // 槽井 + 标签
        drawText(g, tr("gui.unit_operations.machine_panel.input"),
                ox + GasMachineMenu.INPUT_X, oy + 14, COL_SUB, 1.0F, 0);
        drawText(g, tr("gui.unit_operations.machine_panel.output"),
                ox + GasMachineMenu.OUTPUT_X, oy + 14, COL_SUB, 1.0F, 0);
        for (int i = 0; i < GasMachineMenu.INPUT_COUNT; i++) {
            drawSlotWell(g, ox + GasMachineMenu.INPUT_X + i * 18, oy + GasMachineMenu.INPUT_Y);
        }
        for (int i = 0; i < GasMachineMenu.OUTPUT_COUNT; i++) {
            drawSlotWell(g, ox + GasMachineMenu.OUTPUT_X + i * 18, oy + GasMachineMenu.OUTPUT_Y);
        }
        drawText(g, "->", ox + 86, oy + GasMachineMenu.INPUT_Y + 4, COL_SUB, 1.0F, 0);

        boolean sep = this.menu.isSeparator();
        int gasStep = sep ? CryoSepLayout.TANK_STEP_GAS : TANK_STEP;

        // 罐读数：进气 2 / 出气 2 / 进液 1~2 / 出液 0~2
        int y = TANK_Y0;
        for (int i = 0; i < GasMachineBalance.INPUT_GAS_TANKS; i++) {
            int amount = this.menu.getInGasAmount(i);
            drawTankRow(g, ox, oy, y,
                    tr("gui.unit_operations.machine_panel.gas_in_fmt", i + 1),
                    this.menu.getInGasFluid(i), amount,
                    GasMachineBalance.GAS_TANK_CAPACITY, COL_AMBER, COL_AMBER_HI);
            if (sep) {
                drawCompLine(g, ox, oy, y, i, amount);
            }
            y += gasStep;
        }
        for (int i = 0; i < GasMachineBalance.OUTPUT_GAS_TANKS; i++) {
            int amount = this.menu.getOutGasAmount(i);
            drawTankRow(g, ox, oy, y,
                    tr("gui.unit_operations.machine_panel.gas_out_fmt", i + 1),
                    this.menu.getOutGasFluid(i), amount,
                    this.menu.getOutGasCapacity(), COL_GREEN, COL_GREEN_HI);
            if (sep) {
                drawCompLine(g, ox, oy, y, 2 + i, amount);
            }
            y += gasStep;
        }
        int inFluidRows = Math.max(1, this.menu.getInFluidTankRows());
        for (int i = 0; i < inFluidRows; i++) {
            drawTankRow(g, ox, oy, y,
                    tr("gui.unit_operations.machine_panel.fluid_in_fmt", i + 1),
                    this.menu.getInputFluidId(i), this.menu.getInputFluidAmount(i),
                    GasMachineBalance.FLUID_TANK_CAPACITY, COL_BLUE, COL_BLUE_HI);
            y += TANK_STEP;
        }
        int outFluidRows = Math.max(0, this.menu.getOutFluidTankRows());
        for (int i = 0; i < outFluidRows; i++) {
            drawTankRow(g, ox, oy, y,
                    tr("gui.unit_operations.machine_panel.fluid_out_fmt", i + 1),
                    this.menu.getOutputFluidId(i), this.menu.getOutputFluidAmount(i),
                    GasMachineBalance.FLUID_OUT_TANK_CAPACITY, COL_GREEN, COL_GREEN_HI);
            y += TANK_STEP;
        }

        // 进度 / 电量 / 状态：旧界面 5 行 ⇒ 110/123/137；分离塔 4×21+12 ⇒ 146/159/173
        int progressY = y + 2;
        int progress = this.menu.getProgress();
        int time = Math.max(1, this.menu.getProcessingTime());
        drawBar(g, ox + TANK_X, oy + progressY, TANK_W, TANK_H,
                ratio(progress, time), COL_GREEN, COL_GREEN_HI,
                tr("gui.unit_operations.machine_panel.progress"),
                progress + " / " + time + " (" + pct(progress, time) + ")");
        int energy = this.menu.getEnergy();
        int energyCap = GasMachineBalance.ENERGY_CAPACITY;
        drawBar(g, ox + TANK_X, oy + progressY + 13, TANK_W, TANK_H,
                ratio(energy, energyCap), COL_BLUE, COL_BLUE_HI,
                tr("gui.unit_operations.machine_panel.energy"),
                energy + " / " + energyCap + " FE");

        Component status = statusComponent();
        int color = statusColor();
        String line = Component.translatable("tooltip.unit_operations.gas_machine.status", status)
                .getString();
        drawTextClipped(g, line, ox + TANK_X, oy + progressY + 27, color, 1.0F, 0, TANK_W);

        // 分离塔入口按钮（其它机器不画）
        if (sep) {
            drawSepEntry(g, ox, oy);
        }
    }

    /** 气体罐行下的 9px 混合气成分副行（仅分离塔；纯气 / 空槽留空）。 */
    private void drawCompLine(GuiGraphics g, int ox, int oy, int y, int tank, int amount) {
        if (amount <= 0) {
            return;
        }
        Map<String, Integer> comp = tankComp(tank);
        if (comp.isEmpty()) {
            return;
        }
        String line = CryoSepLayout.compLine(comp, amount, CryoSepLayout.TOWER_COMP_AVAIL,
                CryoSepLayout.FONT_COMP);
        if (line.isEmpty()) {
            return;
        }
        drawTextClipped(g, line, ox + TANK_X + CryoSepLayout.TOWER_COMP_DX, oy + y + 12,
                COL_COMP, (float) (CryoSepLayout.FONT_COMP / 9.0), 0,
                CryoSepLayout.TOWER_COMP_AVAIL);
    }

    /** 入口按钮 (8,187,180×16)：「分离控制：分出 X ｜ 放掉 …」。 */
    private void drawSepEntry(GuiGraphics g, int ox, int oy) {
        CryoSepLayout.Rect r = CryoSepLayout.entryRect();
        box(g, ox + r.x(), oy + r.y(), r.w(), r.h(),
                CryoSepLayout.COL_TITLE_BG, COL_BORDER_HI);
        fill(g, ox + r.x() + 2, oy + r.y() + 2, r.w() - 4, 1, COL_BORDER_HI);
        String text = CryoSepLayout.entryText(this.menu.getSepTarget(),
                this.menu.getSepDiscard(), LOC);
        float scale = (float) (CryoSepLayout.FONT_TILE / 9.0);
        float top = oy + r.y() + (r.h() - (float) CryoSepLayout.FONT_TILE) / 2.0F;
        drawTextClipped(g, text, ox + r.x() + r.w() / 2.0F, top, COL_CREAM, scale, 1,
                r.w() - 10);
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 分离控制模态（176×312；结果多行时 +11/行）
    // ═══════════════════════════════════════════════════════════════════════

    private Map<String, Integer> tankComp(int tank) {
        return CryoSepLayout.orderedComp(this.menu.getTankComp(tank));
    }

    /** 用与服务器同一纯类在客户端现算本批 Plan（进气 = 选中罐；出气 = 2 只出气罐快照）。 */
    private CryoFractionation.Plan clientPlan() {
        String target = SeparationTargets.targetGasId(SeparationTargets.clamp(this.menu.getSepTarget()));
        int sepTank = this.menu.getSepTank();
        GasTankState[] in = {GasTankState.EMPTY, GasTankState.EMPTY};
        if (sepTank == 0 || sepTank == 1) {
            int amount = sepTank == 0 ? this.menu.getInGasAmount(0) : this.menu.getInGasAmount(1);
            Map<String, Integer> comp = tankComp(sepTank);
            if (amount > 0 && !comp.isEmpty()) {
                in[sepTank] = new GasTankState(GasMachineBalance.MIXED_GAS_ID, amount, comp);
            }
        }
        GasTankState[] out = new GasTankState[GasMachineBalance.OUTPUT_GAS_TANKS];
        for (int i = 0; i < out.length; i++) {
            int amount = this.menu.getOutGasAmount(i);
            String id = MachinePanelFluid.idOf(this.menu.getOutGasFluid(i));
            Map<String, Integer> comp = tankComp(2 + i);
            out[i] = amount > 0 && !id.isEmpty()
                    ? new GasTankState(id, amount, comp) : GasTankState.EMPTY;
        }
        return CryoFractionation.plan(in, target, this.menu.getSepDiscard(), out,
                this.menu.getOutGasCapacity());
    }

    private List<CryoSepLayout.ResultLine> resultLines(CryoFractionation.Plan plan) {
        return CryoSepLayout.resultLines(plan, LOC, RESULT_AVAIL);
    }

    private ModalGeom modalGeom() {
        int slots = CryoSepLayout.resultSlots(resultLines(clientPlan()).size());
        int ph = CryoSepLayout.panelHFor(slots);
        int ox = Math.floorDiv(GasMachineMenu.PANEL_W - CryoSepLayout.PANEL_W, 2);
        int oy = Math.floorDiv(this.imageHeight - ph, 2);
        return new ModalGeom(slots, ph, ox, oy);
    }

    private void drawSepModal(GuiGraphics g, int mouseX, int mouseY) {
        CryoFractionation.Plan plan = clientPlan();
        List<CryoSepLayout.ResultLine> lines = resultLines(plan);
        int nslots = CryoSepLayout.resultSlots(lines.size());
        int ph = CryoSepLayout.panelHFor(nslots);
        int resH = CryoSepLayout.resHFor(nslots);
        int bottomY = CryoSepLayout.bottomYFor(nslots);
        int mx = Math.floorDiv(GasMachineMenu.PANEL_W - CryoSepLayout.PANEL_W, 2);
        int my = Math.floorDiv(this.imageHeight - ph, 2);

        // 压暗整屏 + 面板底 / 高光 / 标题带
        g.fill(0, 0, this.imageWidth, this.imageHeight, 0x99000000);
        fill(g, mx, my, CryoSepLayout.PANEL_W, ph, CryoSepLayout.COL_PANEL_EDGE);
        fill(g, mx + CryoSepLayout.EDGE, my + CryoSepLayout.EDGE,
                CryoSepLayout.PANEL_W - 2 * CryoSepLayout.EDGE,
                ph - 2 * CryoSepLayout.EDGE, CryoSepLayout.COL_PANEL_FACE);
        fill(g, mx + CryoSepLayout.EDGE, my + CryoSepLayout.EDGE,
                CryoSepLayout.PANEL_W - 2 * CryoSepLayout.EDGE, 1, CryoSepLayout.COL_PANEL_HI);
        fill(g, mx + CryoSepLayout.EDGE, my + CryoSepLayout.EDGE, 1,
                ph - 2 * CryoSepLayout.EDGE, CryoSepLayout.COL_PANEL_HI);
        fill(g, mx + CryoSepLayout.EDGE, my + CryoSepLayout.EDGE,
                CryoSepLayout.PANEL_W - 2 * CryoSepLayout.EDGE, CryoSepLayout.TITLE_H,
                CryoSepLayout.COL_TITLE_BG);
        txt(g, loc(CryoSepLayout.K_TITLE, "title"), mx + CryoSepLayout.TITLE_X,
                my + CryoSepLayout.TITLE_Y, CryoSepLayout.COL_TITLE_TEXT,
                CryoSepLayout.FONT_TITLE, 0);

        // ① 进气段
        int sepTank = this.menu.getSepTank();
        int amount = sepTank == 0 ? this.menu.getInGasAmount(0)
                : sepTank == 1 ? this.menu.getInGasAmount(1) : 0;
        Map<String, Integer> comp = (sepTank == 0 || sepTank == 1)
                ? tankComp(sepTank) : Map.of();
        if (sepTank != 0 && sepTank != 1) {
            amount = 0;
            comp = Map.of();
        }
        txtMid(g, loc(CryoSepLayout.K_IN_LABEL, "input"), mx + CryoSepLayout.IN_HDR_X,
                my + (float) CryoSepLayout.IN_HDR_Y, CryoSepLayout.COL_HINT, CryoSepLayout.FONT_HDR, 0, 0);
        if (amount > 0) {
            String right = loc(CryoSepLayout.K_TANK_FMT, "tank", sepTank + 1) + " · "
                    + loc(CryoSepLayout.K_MIXED_FMT, "mixed", amount);
            txtMid(g, right, mx + CryoSepLayout.IN_HDR_X + CryoSepLayout.BAR_W,
                    my + (float) CryoSepLayout.IN_HDR_Y, CryoSepLayout.COL_LABEL,
                    CryoSepLayout.FONT_HDR, 2, CryoSepLayout.BAR_W - 26);
        } else {
            txtMid(g, loc(CryoSepLayout.K_IN_EMPTY, "empty"),
                    mx + CryoSepLayout.IN_HDR_X + CryoSepLayout.BAR_W,
                    my + (float) CryoSepLayout.IN_HDR_Y, CryoSepLayout.COL_HINT,
                    CryoSepLayout.FONT_HDR, 2, CryoSepLayout.BAR_W - 26);
        }
        drawCompBar(g, mx, my, comp);

        // ② 单列 18 行列表
        txtMid(g, loc(CryoSepLayout.K_COL_AMOUNT, "batch mB"), mx + CryoSepLayout.AMT_RX,
                my + (float) CryoSepLayout.COLHDR_Y, CryoSepLayout.COL_HINT,
                CryoSepLayout.FONT_SMALL, 2, 0);
        fill(g, mx + CryoSepLayout.GROOVE_X, my + CryoSepLayout.GROOVE_Y,
                CryoSepLayout.GROOVE_W, CryoSepLayout.GROOVE_H, CryoSepLayout.COL_GROOVE);
        fill(g, mx + CryoSepLayout.GROOVE_X, my + CryoSepLayout.GROOVE_Y,
                CryoSepLayout.GROOVE_W, 2, CryoSepLayout.COL_GROOVE_SHADOW);
        fill(g, mx + CryoSepLayout.GROOVE_X, my + CryoSepLayout.GROOVE_Y,
                2, CryoSepLayout.GROOVE_H, CryoSepLayout.COL_GROOVE_SHADOW);

        int target = this.menu.getSepTarget();
        int discard = this.menu.getSepDiscard();
        int hoverVis = CryoSepLayout.rowVisAt(mouseX - mx, mouseY - my);
        for (int vis = 0; vis < CryoSepLayout.VISIBLE_ROWS; vis++) {
            int k = CryoSepLayout.rowIndexOf(vis, this.sepScroll);
            if (k < 0) {
                break;
            }
            String gas = SeparationTargets.gasId(k);
            int permille = comp.getOrDefault(gas, 0);
            int mb = CryoSepLayout.batchMb(amount, permille);
            boolean isSep = k < SeparationTargets.SEPARABLE_COUNT;
            boolean isT = k == target;
            boolean isD = !isT && (discard & (1 << k)) != 0;
            boolean present = permille > 0;
            int y = my + CryoSepLayout.ROW_Y0 + vis * CryoSepLayout.ROW_PITCH;
            float cy = y + CryoSepLayout.ROW_H / 2.0F;

            int plateFill;
            int plateEdge;
            int plateText;
            if (isT) {
                plateFill = CryoSepLayout.COL_SELECT;
                plateEdge = CryoSepLayout.COL_SELECT_EDGE;
                plateText = CryoSepLayout.COL_SELECT_TEXT;
            } else if (isD) {
                plateFill = CryoSepLayout.COL_DISCARD;
                plateEdge = CryoSepLayout.COL_DISCARD_EDGE;
                plateText = CryoSepLayout.COL_DISCARD_TEXT;
            } else {
                plateFill = CryoSepLayout.COL_SLOT;
                plateEdge = CryoSepLayout.COL_SLOT_EDGE;
                plateText = !present ? CryoSepLayout.COL_DIM
                        : (isSep ? CryoSepLayout.COL_LABEL : CryoSepLayout.COL_HINT);
            }
            box(g, mx + CryoSepLayout.PLATE_X, y, CryoSepLayout.PLATE_W,
                    CryoSepLayout.ROW_H, plateFill, plateEdge);
            int tint = SeparationTargets.chipColor(k);
            if (tint == 0) {
                tint = 0xFF9A9A9A;
            }
            if (!present && !isT && !isD) {
                tint = CryoSepLayout.mixColor(tint, CryoSepLayout.COL_SLOT, 0.55F);
            }
            fill(g, mx + CryoSepLayout.BAR_TINT_X, y + 4, 3, CryoSepLayout.ROW_H - 8, tint);
            txtMid(g, SeparationTargets.shortName(k), mx + CryoSepLayout.FORMULA_X, cy,
                    plateText, CryoSepLayout.FONT_ROW_FORMULA, 0, 0);
            txtMid(g, Integer.toString(mb), mx + CryoSepLayout.AMT_RX, cy,
                    plateText, CryoSepLayout.FONT_ROW_AMT, 2, 0);

            // [分出]
            CryoSepLayout.Rect sepRect = CryoSepLayout.sepTileRect(vis);
            boolean hovSep = hoverVis == vis
                    && sepRect.contains(mouseX - mx, mouseY - my) && !isT && isSep;
            if (isT) {
                box(g, mx + sepRect.x(), y, sepRect.w(), sepRect.h(),
                        CryoSepLayout.COL_SELECT, CryoSepLayout.COL_SELECT_EDGE);
                txtMid(g, loc(CryoSepLayout.K_TILE_SEP, "split"),
                        mx + sepRect.x() + sepRect.w() / 2.0F, cy,
                        CryoSepLayout.COL_SELECT_TEXT, CryoSepLayout.FONT_TILE, 1, 0);
            } else if (!isSep) {
                box(g, mx + sepRect.x(), y, sepRect.w(), sepRect.h(),
                        CryoSepLayout.COL_LOCKED, CryoSepLayout.COL_SLOT_EDGE);
                txtMid(g, loc(CryoSepLayout.K_TILE_SEP, "split"),
                        mx + sepRect.x() + sepRect.w() / 2.0F, cy,
                        CryoSepLayout.COL_HINT, CryoSepLayout.FONT_TILE, 1, 0);
            } else {
                box(g, mx + sepRect.x(), y, sepRect.w(), sepRect.h(),
                        CryoSepLayout.COL_BTN,
                        hovSep ? CryoSepLayout.COL_SELECT_EDGE : CryoSepLayout.COL_BTN_EDGE);
                txtMid(g, loc(CryoSepLayout.K_TILE_SEP, "split"),
                        mx + sepRect.x() + sepRect.w() / 2.0F, cy,
                        CryoSepLayout.COL_HINT, CryoSepLayout.FONT_TILE, 1, 0);
            }

            // [放掉]
            CryoSepLayout.Rect ventRect = CryoSepLayout.ventTileRect(vis);
            boolean hovVent = hoverVis == vis
                    && ventRect.contains(mouseX - mx, mouseY - my) && !isT && !isD;
            if (isT) {
                box(g, mx + ventRect.x(), y, ventRect.w(), ventRect.h(),
                        CryoSepLayout.COL_LOCKED, CryoSepLayout.COL_SLOT_EDGE);
                txtMid(g, loc(CryoSepLayout.K_TILE_VENT, "vent"),
                        mx + ventRect.x() + ventRect.w() / 2.0F, cy,
                        CryoSepLayout.COL_HINT, CryoSepLayout.FONT_TILE, 1, 0);
            } else if (isD) {
                box(g, mx + ventRect.x(), y, ventRect.w(), ventRect.h(),
                        CryoSepLayout.COL_DISCARD, CryoSepLayout.COL_DISCARD_EDGE);
                txtMid(g, loc(CryoSepLayout.K_TILE_VENT, "vent"),
                        mx + ventRect.x() + ventRect.w() / 2.0F, cy,
                        CryoSepLayout.COL_DISCARD_TEXT, CryoSepLayout.FONT_TILE, 1, 0);
            } else {
                box(g, mx + ventRect.x(), y, ventRect.w(), ventRect.h(),
                        CryoSepLayout.COL_BTN,
                        hovVent ? CryoSepLayout.COL_SELECT_EDGE : CryoSepLayout.COL_BTN_EDGE);
                txtMid(g, loc(CryoSepLayout.K_TILE_VENT, "vent"),
                        mx + ventRect.x() + ventRect.w() / 2.0F, cy,
                        CryoSepLayout.COL_HINT, CryoSepLayout.FONT_TILE, 1, 0);
            }
        }

        // 细滚动条
        fill(g, mx + CryoSepLayout.SB_X, my + CryoSepLayout.SB_Y0,
                CryoSepLayout.SB_W, CryoSepLayout.SB_H, CryoSepLayout.COL_GROOVE_SHADOW);
        fill(g, mx + CryoSepLayout.SB_X,
                my + CryoSepLayout.scrollThumbY(this.sepScroll),
                CryoSepLayout.SB_W, CryoSepLayout.SB_THUMB_H, CryoSepLayout.COL_HINT);

        // ③ 本批结果框
        box(g, mx + CryoSepLayout.RES_X, my + CryoSepLayout.RES_Y,
                CryoSepLayout.RES_W, resH,
                CryoSepLayout.COL_CURRENT_BG, CryoSepLayout.COL_CURRENT_EDGE);
        txtMid(g, loc(CryoSepLayout.K_RES_LABEL, "this batch"),
                mx + CryoSepLayout.RES_X + 4, my + CryoSepLayout.RES_Y + (float) CryoSepLayout.RES_LABEL_DY,
                CryoSepLayout.COL_HINT, CryoSepLayout.FONT_RES_LABEL, 0, 0);
        for (int i = 0; i < lines.size() && i < CryoSepLayout.RES_MAX_LINES; i++) {
            CryoSepLayout.ResultLine rl = lines.get(i);
            if (rl.text() == null || rl.text().isEmpty()) {
                continue;
            }
            int col = switch (rl.kind()) {
                case WARN -> CryoSepLayout.COL_SELECT_EDGE;
                case HINT -> CryoSepLayout.COL_HINT;
                default -> CryoSepLayout.COL_LABEL;
            };
            float x = mx + CryoSepLayout.RES_X + 4;
            float yy = my + CryoSepLayout.RES_Y + (float) CryoSepLayout.RES_LINE_DY0
                    + (float) CryoSepLayout.RES_LINE_PITCH * i;
            if (rl.kind() == CryoSepLayout.ResultKind.PURE) {
                int tint = SeparationTargets.chipColor(
                        SeparationTargets.targetIndex(plan.target()));
                if (tint == 0) {
                    tint = 0xFF9A9A9A;
                }
                fill(g, (int) x, Math.round(yy - 4.5F), 2, 9, tint);
                x += 4;
            }
            float avail = mx + CryoSepLayout.RES_X + CryoSepLayout.RES_W - 4 - x;
            double fit = CryoSepLayout.fitFor(rl.text(), avail, CryoSepLayout.FONT_RES);
            float sc = (float) (CryoSepLayout.FONT_RES * fit / 9.0);
            float top = yy - (float) (CryoSepLayout.FONT_RES * fit / 2.0);
            drawTextClipped(g, rl.text(), x, top, col, sc, 0, avail);
        }

        // ④ 提示 / 关闭
        txtMid(g, loc(CryoSepLayout.K_HINT, "hint"), mx + CryoSepLayout.HINT_X,
                my + bottomY + CryoSepLayout.HINT_H / 2.0F, CryoSepLayout.COL_HINT,
                CryoSepLayout.FONT_HINT, 0, CryoSepLayout.HINT_W);
        CryoSepLayout.Rect close = CryoSepLayout.closeRect(nslots);
        box(g, mx + close.x(), my + close.y(), close.w(), close.h(),
                CryoSepLayout.COL_BTN, CryoSepLayout.COL_BTN_EDGE);
        txtMid(g, loc(CryoSepLayout.K_CLOSE, "close"),
                mx + close.x() + close.w() / 2.0F,
                my + close.y() + close.h() / 2.0F,
                CryoSepLayout.COL_BTN_TEXT, CryoSepLayout.FONT_CLOSE, 1, 0);
    }

    private void drawCompBar(GuiGraphics g, int mx, int my, Map<String, Integer> comp) {
        List<Map.Entry<String, Integer>> segs = new ArrayList<>();
        for (Map.Entry<String, Integer> e : comp.entrySet()) {
            if (e.getValue() != null && e.getValue() > 0) {
                segs.add(e);
            }
        }
        if (segs.isEmpty()) {
            box(g, mx + CryoSepLayout.BAR_X, my + CryoSepLayout.BAR_Y,
                    CryoSepLayout.BAR_W, CryoSepLayout.BAR_H,
                    CryoSepLayout.COL_GROOVE, CryoSepLayout.COL_SLOT_EDGE);
            return;
        }
        int n = segs.size();
        double inner = CryoSepLayout.BAR_W - (double) CryoSepLayout.BAR_SEG_GAP * (n - 1);
        int tot = 0;
        for (Map.Entry<String, Integer> e : segs) {
            tot += e.getValue();
        }
        double[] raw = new double[n];
        double rawSum = 0;
        for (int i = 0; i < n; i++) {
            raw[i] = Math.max(CryoSepLayout.BAR_MIN_SEG,
                    inner * segs.get(i).getValue() / Math.max(1, tot));
            rawSum += raw[i];
        }
        double sc = inner / rawSum;
        int[] iw = new int[n];
        int sum = 0;
        int maxI = 0;
        for (int i = 0; i < n; i++) {
            iw[i] = Math.max(CryoSepLayout.BAR_MIN_SEG, (int) Math.round(raw[i] * sc));
            sum += iw[i];
            if (iw[i] > iw[maxI]) {
                maxI = i;
            }
        }
        iw[maxI] += (int) Math.round(inner) - sum;
        int x = mx + CryoSepLayout.BAR_X;
        int y = my + CryoSepLayout.BAR_Y;
        for (int i = 0; i < n; i++) {
            int tint = SeparationTargets.chipColorOf(segs.get(i).getKey());
            if (tint == 0) {
                tint = 0xFF9A9A9A;
            }
            fill(g, x, y, iw[i], CryoSepLayout.BAR_H, tint);
            x += iw[i] + CryoSepLayout.BAR_SEG_GAP;
        }
        // 外描边 1px
        fill(g, mx + CryoSepLayout.BAR_X, y, CryoSepLayout.BAR_W, 1, CryoSepLayout.COL_SLOT_EDGE);
        fill(g, mx + CryoSepLayout.BAR_X, y + CryoSepLayout.BAR_H - 1, CryoSepLayout.BAR_W, 1,
                CryoSepLayout.COL_SLOT_EDGE);
        fill(g, mx + CryoSepLayout.BAR_X, y, 1, CryoSepLayout.BAR_H, CryoSepLayout.COL_SLOT_EDGE);
        fill(g, mx + CryoSepLayout.BAR_X + CryoSepLayout.BAR_W - 1, y, 1,
                CryoSepLayout.BAR_H, CryoSepLayout.COL_SLOT_EDGE);
    }

    // ── 绘制小工具 ─────────────────────────────────────────────────────────

    /** 1px 描边 + 填充。 */
    private void box(GuiGraphics g, int x, int y, int w, int h, int fillColor, int edge) {
        fill(g, x, y, w, h, edge);
        if (w > 2 && h > 2) {
            fill(g, x + 1, y + 1, w - 2, h - 2, fillColor);
        }
    }

    private void txt(GuiGraphics g, String s, float x, float yTop, int color, double px, int align) {
        drawText(g, s, x, yTop, color, (float) (px / 9.0), align);
    }

    private void txtMid(GuiGraphics g, String s, float x, float yCenter, int color,
                        double px, int align, float maxWidth) {
        float scale = (float) (px / 9.0);
        float top = yCenter - (float) (px / 2.0);
        if (maxWidth > 0) {
            drawTextClipped(g, s, x, top, color, scale, align, maxWidth);
        } else {
            drawText(g, s, x, top, color, scale, align);
        }
    }

    private static String loc(String key, String fallback, Object... args) {
        String v = Component.translatable(key, args).getString();
        return v == null || v.isEmpty() || key.equals(v) ? fallback : v;
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 输入事件（模态 / 入口 / 滚轮 / Esc / 滚动条拖动）
    // ═══════════════════════════════════════════════════════════════════════

    private void sendButton(int id) {
        if (this.minecraft != null && this.minecraft.gameMode != null) {
            this.minecraft.gameMode.handleInventoryButtonClick(this.menu.containerId, id);
        }
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        double lx = toLogicalX(mouseX);
        double ly = toLogicalY(mouseY);
        if (this.menu.isSeparator()) {
            if (this.sepOpen) {
                ModalGeom mg = modalGeom();
                double sx = lx - mg.ox();
                double sy = ly - mg.oy();
                if (CryoSepLayout.closeRect(mg.nslots()).contains(sx, sy)) {
                    this.sepOpen = false;
                    this.sepDragging = false;
                    return true;
                }
                if (CryoSepLayout.inModal(sx, sy, mg.nslots())) {
                    if (button == 0) {
                        if (sx >= CryoSepLayout.SB_X - 2
                                && sx < CryoSepLayout.SB_X + CryoSepLayout.SB_W + 2
                                && sy >= CryoSepLayout.SB_Y0
                                && sy < CryoSepLayout.SB_Y0 + CryoSepLayout.SB_H) {
                            this.sepDragging = true;
                            this.sepScroll = CryoSepLayout.scrollFromThumbY(
                                    sy - CryoSepLayout.SB_THUMB_H / 2.0);
                            return true;
                        }
                        int vis = CryoSepLayout.rowVisAt(sx, sy);
                        int k = vis < 0 ? -1 : CryoSepLayout.rowIndexOf(vis, this.sepScroll);
                        if (k >= 0) {
                            if (CryoSepLayout.sepTileRect(vis).contains(sx, sy)) {
                                if (k < SeparationTargets.SEPARABLE_COUNT
                                        && k != this.menu.getSepTarget()) {
                                    sendButton(k);
                                }
                            } else if (CryoSepLayout.ventTileRect(vis).contains(sx, sy)) {
                                if (k != this.menu.getSepTarget()) {
                                    sendButton(SeparationTargets.BTN_DISCARD_BASE + k);
                                }
                            }
                        }
                    }
                    return true;
                }
                return true;   // 点模态外不关闭，也不透传
            }
            if (button == 0 && CryoSepLayout.hitEntry(lx, ly)) {
                this.sepOpen = true;
                this.sepScroll = CryoSepLayout.clampScroll(this.menu.getSepTarget() - 2);
                return true;
            }
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    @Override
    public boolean mouseDragged(double mouseX, double mouseY, int button, double dragX,
                                double dragY) {
        if (this.sepOpen && this.sepDragging && button == 0) {
            ModalGeom mg = modalGeom();
            double sy = toLogicalY(mouseY) - mg.oy();
            this.sepScroll = CryoSepLayout.scrollFromThumbY(
                    sy - CryoSepLayout.SB_THUMB_H / 2.0);
            return true;
        }
        return super.mouseDragged(mouseX, mouseY, button, dragX, dragY);
    }

    @Override
    public boolean mouseReleased(double mouseX, double mouseY, int button) {
        if (this.sepDragging) {
            this.sepDragging = false;
            return true;
        }
        return super.mouseReleased(mouseX, mouseY, button);
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        if (this.sepOpen && this.menu.isSeparator()) {
            ModalGeom mg = modalGeom();
            double sx = toLogicalX(mouseX) - mg.ox();
            double sy = toLogicalY(mouseY) - mg.oy();
            if (CryoSepLayout.inModal(sx, sy, mg.nslots())) {
                int dir = scrollY > 0 ? -1 : (scrollY < 0 ? 1 : 0);
                if (dir != 0) {
                    this.sepScroll = CryoSepLayout.clampScroll(this.sepScroll + dir);
                }
                return true;
            }
        }
        return super.mouseScrolled(mouseX, mouseY, scrollX, scrollY);
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (this.sepOpen && keyCode == 256) {   // GLFW_KEY_ESCAPE
            this.sepOpen = false;
            this.sepDragging = false;
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    private int drawTankRow(GuiGraphics g, int ox, int oy, int y, String label, int fluidCode,
                            int amount, int capacity, int color, int hi) {
        String name = MachinePanelFluid.displayName(fluidCode);
        String text = label + " · " + name;
        drawBar(g, ox + TANK_X, oy + y, TANK_W, TANK_H, ratio(amount, capacity),
                color, hi, text, amount + " / " + capacity + " mB");
        return y + TANK_STEP;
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
        if (ordinal >= 0 && ordinal < values.length
                && values[ordinal] == GasMachineBalance.Status.RUNNING) {
            return COL_GREEN_HI;
        }
        return ordinal == 0 ? COL_TEXT : COL_AMBER;
    }

    private static String tr(String key, Object... args) {
        return Component.translatable(key, args).getString();
    }
}
