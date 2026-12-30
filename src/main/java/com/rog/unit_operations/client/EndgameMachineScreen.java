/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.block.EndgameMachineControl;
import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.bootstrap.ModItems;
import com.rog.unit_operations.client.gui.EndgameGuiArt;
import com.rog.unit_operations.client.gui.MachinePanelScreen;
import com.rog.unit_operations.client.gui.PanelIcons;
import com.rog.unit_operations.menu.EndgameMachineLayout;
import com.rog.unit_operations.menu.EndgameMachineMenu;
import com.rog.unit_operations.menu.MachinePanelFluid;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * <b>6 台终局奇观定制面板</b> —— 对应 {@link EndgameMachineMenu}。
 *
 * <p>整屏逻辑尺寸 208×240（机器面板 208×134 + 10px 缝 + 原版物品栏 176×96），
 * 静态美术 + 8fps 动画帧来自 {@link EndgameGuiArt}（由 工具/gen_endgame_gui_art.py
 * 从预览 panel.json 导出）；动态区（槽位井 / 罐 / 读数条 / 状态行 / 停机 chips / 按钮 LED）
 * 按 {@link EndgameMachineLayout} 的坐标用真实 BE 数据重绘：
 * <ul>
 *   <li>FE = {@code DATA_ENERGY} / {@link GasMachineBalance#ENERGY_CAPACITY}；</li>
 *   <li>应力读数 = {@code DATA_RPM}（应力端口转速，BE 只同步 RPM；占位条按 |RPM|/64 填充）；</li>
 *   <li>进度 = {@code DATA_PROGRESS / DATA_PROCESSING_TIME}；</li>
 *   <li>罐 = 进液 0/1、出液 0、进气 0/1（真实流体名 + 存量 mB）；</li>
 *   <li>状态 / chips = 结构状态 + {@link GasMachineBalance.Status} 停机原因映射；</li>
 *   <li>动画 = {@code frames_ops} 8fps 循环，仅运行中播放；停机冻结第 0 帧。</li>
 * </ul>
 */
public class EndgameMachineScreen extends MachinePanelScreen<EndgameMachineMenu> {

    private static final float MIN_TEXT_SCALE = 0.5F;
    private static final float MAX_TEXT_SCALE = 1.0F;

    private static final int COL_INK = 0xFF333B46;
    private static final int COL_INK_SUB = 0xFF545F6C;
    private static final int COL_CREAM_HI = 0xFFEEE7C9;
    private static final int COL_SCR_S = 0xFF0D1013;
    private static final int COL_SCR_T = 0xFF1C2630;
    private static final int COL_SCR_G = 0xFF4E9A5A;
    private static final int COL_SCR_A = 0xFFD9A441;
    private static final int COL_LASER_G = 0xFF63C06C;
    private static final int COL_HOT2 = 0xFFCF6230;
    private static final int COL_HOT3 = 0xFFE8853F;
    private static final int COL_HOT4 = 0xFFEEA055;
    private static final int COL_ALARM = 0xFFB24A26;
    private static final int COL_GRAPHITE_D = 0xFF545F6C;
    private static final int COL_GRAPHITE_E = 0xFF333B46;
    private static final int COL_GRAPHITE_L = 0xFF798695;
    private static final int COL_FE = 0xFF4A86C8;
    private static final int COL_FE_HI = 0xFFA8D2E2;
    private static final int COL_COPPER_L = 0xFFCF8353;
    private static final int COL_COPPER_H = 0xFFE6A87A;
    private static final int COL_BRASS_L = 0xFFD6A75C;
    private static final int COL_BRASS_H = 0xFFECC883;
    private static final int COL_COPPER_D = 0xFF733D1E;

    private final EndgameGuiArt.Art art;
    private final EndgameMachineLayout.Spec spec;
    private final boolean lightFin;
    private final int textColor;
    private final int subColor;

    public EndgameMachineScreen(EndgameMachineMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title,
                EndgameMachineLayout.PANEL_W, EndgameMachineLayout.PANEL_H);
        this.art = EndgameGuiArt.of(menu.getMachineId());
        this.spec = EndgameMachineLayout.of(menu.getMachineId());
        this.lightFin = this.art == null || this.art.lightFin;
        this.textColor = this.lightFin ? COL_INK : COL_CREAM_HI;
        this.subColor = this.lightFin ? COL_INK_SUB : COL_GRAPHITE_L;
        // 静态美术已含物品栏标题（「物品栏」）；隐藏原版标签避免重影。
        this.inventoryLabelX = -1000;
        this.inventoryLabelY = -1000;
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 背景层：静态美术 + 动态真实数据 + 动画帧
    // ═══════════════════════════════════════════════════════════════════════

    @Override
    protected void renderBg(GuiGraphics g, float partialTick, int mouseX, int mouseY) {
        int ox = this.leftPos;
        int oy = this.topPos;
        if (this.art == null) {
            return;
        }
        drawArt(g, ox, oy);
        drawDynamic(g, ox, oy, mouseX, mouseY);
        drawFrames(g, ox, oy);
    }

    @Override
    protected void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        // 全部在 renderBg 里画（静态美术 + 动态覆写）。
    }

    /**
     * 画完整一屏后补按钮悬停 tooltip（屏幕坐标，不缩放、不随 pose 偏移）。
     * 按钮面只用图标；汉字语义只在悬停时以 lang 文案提示。
     */
    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        super.render(g, mouseX, mouseY, partialTick);
        if (this.spec == null) {
            return;
        }
        String tipKey = tipAt(toLogicalX(mouseX), toLogicalY(mouseY));
        if (tipKey != null) {
            g.renderTooltip(this.font, Component.translatable(tipKey), mouseX, mouseY);
        }
    }

    // ── 静态美术 ───────────────────────────────────────────────────────────

    private void drawArt(GuiGraphics g, int ox, int oy) {
        int[] ops = this.art.ops;
        int i = 0;
        while (i < ops.length) {
            int type = ops[i];
            if (type == 0) {
                fill(g, ox + ops[i + 1], oy + ops[i + 2], ops[i + 3], ops[i + 4], ops[i + 5]);
                i += 6;
            } else {
                int x10 = ops[i + 1];
                int y = ops[i + 2];
                int color = ops[i + 3];
                float size = ops[i + 4] / 10.0F;
                int flags = ops[i + 5];
                int ti = ops[i + 6];
                i += 7;
                if (ti >= 0 && ti < this.art.texts.length) {
                    drawScaled(g, this.art.texts[ti], ox + x10 / 10.0F, oy + y, color, size,
                            (flags >> 2) & 3);
                }
            }
        }
    }

    // ── 动态区 ────────────────────────────────────────────────────────────

    private void drawDynamic(GuiGraphics g, int ox, int oy, int mx, int my) {
        if (this.spec == null) {
            return;
        }
        // 1. 动态区 mask 先铺面板底色（抹掉静态示例）
        int[] m = this.art.masks;
        int bg = 0xFF000000 | (this.art.finK & 0xFFFFFF);
        for (int i = 0; i + 3 < m.length; i += 4) {
            fill(g, ox + m[i], oy + m[i + 1], m[i + 2], m[i + 3], bg);
        }
        // 1b. 被 mask 掉、但需要重写的分组标签（槽位井数量变化）
        drawGroupLabels(g, ox, oy);
        // 2. 槽位井
        EndgameMachineLayout.Wells w = this.spec.wells;
        for (int i = 0; i < w.inX.length; i++) {
            drawWell(g, ox + w.inX[i], oy + w.inY[i]);
        }
        for (int i = 0; i < w.outX.length; i++) {
            drawWell(g, ox + w.outX[i], oy + w.outY[i]);
        }
        for (int i = 0; i + 1 < this.spec.decoWells.length; i += 2) {
            drawWell(g, ox + this.spec.decoWells[i], oy + this.spec.decoWells[i + 1]);
        }
        // 3. 罐
        for (EndgameMachineLayout.Tank t : this.spec.tanks) {
            drawTank(g, ox, oy, t);
        }
        // 4. 读数条
        for (EndgameMachineLayout.Bar b : this.spec.bars) {
            drawBarSpec(g, ox, oy, b);
        }
        // 5. 状态行
        MachineState st = machineState();
        drawStatus(g, ox, oy, st);
        // 6. chips
        drawChips(g, ox, oy, st);
        // 7. 配方格（仅基岩合金锻造台：3×3 图标，可点击选配方）
        drawRecipeGrid(g, ox, oy, mx, my);
        // 8. 按钮行（图标按钮）
        drawButtons(g, ox, oy, st, mx, my);
    }

    /**
     * 槽位井分组标签（被 mask 掉的静态标签按真实槽位重写）。
     * <p>🔴 不再写「只读」：这 6 台机器的物品槽都是真实菜单槽（可放入 / 取出）。
     */
    private void drawGroupLabels(GuiGraphics g, int ox, int oy) {
        String id = this.menu.getMachineId();
        if ("aggregation_field".equals(id)) {
            drawScaled(g, "输入 4 槽", ox + 7, oy + 23, this.textColor, 6.0F, 0);
            drawScaled(g, "输出 4 槽", ox + 47, oy + 23, this.textColor, 6.0F, 0);
        } else if ("molecular_reassembler".equals(id)) {
            drawScaled(g, "输入 4 槽", ox + 7, oy + 23, this.textColor, 6.0F, 0);
            drawScaled(g, "输出 4 槽", ox + 53, oy + 23, this.textColor, 6.0F, 0);
        } else if ("void_distillation_tower".equals(id)) {
            drawScaled(g, "输入 4 槽", ox + 7, oy + 23, this.textColor, 6.0F, 0);
            drawScaled(g, "输出 4 槽", ox + 49, oy + 23, this.textColor, 6.0F, 0);
        } else if ("bedrock_foundry".equals(id)) {
            drawScaled(g, "输入 3 槽", ox + 7, oy + 23, this.textColor, 6.0F, 0);
            drawScaled(g, "输出 2 槽", ox + 67, oy + 23, this.textColor, 6.0F, 0);
        } else if ("spatial_compressor".equals(id)) {
            drawScaled(g, "输入 4 槽", ox + 7, oy + 23, this.textColor, 6.0F, 0);
            drawScaled(g, "输出 1 槽", ox + 67, oy + 23, this.textColor, 6.0F, 0);
            drawScaled(g, "4 入槽 · 可交互", ox + 7, oy + 86, this.subColor, 5.0F, 0);
            int sel = this.menu.getSelectedGroup();
            int mode = sel >= 0 ? sel / 2 : 0;
            boolean decompress = sel >= 0 && sel % 2 == 1;
            String[] names = {"基岩合金块", "金块", "铁块"};
            drawScaled(g, names[Math.max(0, Math.min(2, mode))], ox + 67, oy + 50,
                    this.textColor, 4.5F, 0);
            drawScaled(g, decompress ? "1 块 → 9 锭" : "9 锭 → 1 块", ox + 67, oy + 56,
                    this.subColor, 4.5F, 0);
        } else if ("bedrock_forge".equals(id)) {
            drawScaled(g, "输入 4 槽", ox + 65, oy + 23, this.textColor, 6.0F, 0);
            drawScaled(g, "输出", ox + 103, oy + 23, this.textColor, 6.0F, 0);
            drawScaled(g, "装备×1", ox + 112, oy + 50, this.textColor, 4.5F, 1);
            boolean outFull = machineState().status == GasMachineBalance.Status.WAITING_OUTPUT;
            fill(g, ox + 104, oy + 55, 5, 5, COL_INK);
            fill(g, ox + 105, oy + 56, 3, 3, outFull ? COL_ALARM : COL_SCR_G);
            fill(g, ox + 105, oy + 56, 3, 1, outFull ? COL_HOT2 : COL_LASER_G);
            drawScaled(g, outFull ? "已满" : "可放", ox + 111, oy + 55, this.textColor, 4.5F, 0);
        }
    }

    /** 槽位井（与预览 G.draw_slot 非交互样式同款）：18×18 井，左上角 = 设计槽井坐标。 */
    private void drawWell(GuiGraphics g, int x, int y) {
        fill(g, x, y, 18, 18, this.art.finH);
        fill(g, x, y, 17, 17, COL_INK);
        fill(g, x + 1, y + 1, 16, 16, COL_SCR_S);
        fill(g, x + 2, y + 2, 14, 14, COL_SCR_T);
    }

    // ── 罐 ──────────────────────────────────────────────────────────────────

    private void drawTank(GuiGraphics g, int ox, int oy, EndgameMachineLayout.Tank t) {
        int amount;
        int fluidId;
        switch (t.src) {
            case 0 -> {
                amount = this.menu.getInputFluidAmount(0);
                fluidId = this.menu.getInputFluidId(0);
            }
            case 1 -> {
                amount = this.menu.getInputFluidAmount(1);
                fluidId = this.menu.getInputFluidId(1);
            }
            case 2 -> {
                amount = this.menu.getOutputFluidAmount(0);
                fluidId = this.menu.getOutputFluidId(0);
            }
            case 3 -> {
                amount = this.menu.getInGasAmount(0);
                fluidId = this.menu.getInGasFluid(0);
            }
            case 4 -> {
                amount = this.menu.getInGasAmount(1);
                fluidId = this.menu.getInGasFluid(1);
            }
            default -> {
                amount = 0;
                fluidId = 0;
            }
        }
        int cap = Math.max(1, t.cap);
        float frac = clamp01(amount / (float) cap);
        drawTankV(g, ox + t.x, oy + t.y, t.w, t.h, frac, t.color, t.hi, t.frame);
        String name = fluidId > 0 ? MachinePanelFluid.displayName(fluidId) : "空";
        drawScaledClipped(g, name, ox + t.labelX, oy + t.labelY, this.textColor, 4.5F, 1,
                t.labelMaxW, true);
        if (t.twoLineVal) {
            drawScaledClipped(g, String.valueOf(amount), ox + t.valX, oy + t.valY,
                    this.textColor, 4.5F, 1, t.valMaxW, true);
            drawScaledClipped(g, "mB", ox + t.valX, oy + t.valY + 7, this.subColor, 4.0F, 1,
                    t.valMaxW, false);
        } else {
            String val = amount + "mB";
            drawScaledClipped(g, val, ox + t.valX, oy + t.valY, this.textColor, 4.2F, 1,
                    t.valMaxW, false);
        }
    }

    /** 竖向液罐（与预览 G.tank_v 同款）。 */
    private void drawTankV(GuiGraphics g, int x, int y, int w, int h, float frac, int color,
                           int hi, int frame) {
        fill(g, x - 1, y - 1, w + 2, h + 2, frame);
        fill(g, x, y, w, h, COL_SCR_S);
        for (int p : new int[] {25, 50, 75}) {
            int ty = y + h - 1 - (h - 2) * p / 100;
            fill(g, x, ty, w, 1, COL_SCR_T);
        }
        int fh = Math.round((h - 2) * frac);
        if (fh > 0) {
            fill(g, x + 1, y + h - 1 - fh, w - 2, Math.min(fh, h - 2), color);
            fill(g, x + 1, y + h - 1 - fh, w - 2, 1, hi);
        }
    }

    // ── 读数条 ──────────────────────────────────────────────────────────────

    private void drawBarSpec(GuiGraphics g, int ox, int oy, EndgameMachineLayout.Bar b) {
        int x = ox + b.x;
        int y = oy + b.y;
        switch (b.kind) {
            case 0 -> {
                int val = this.menu.getEnergy();
                int max = GasMachineBalance.ENERGY_CAPACITY;
                drawSlimBar(g, x, y, b.w, b.h, ratio(val, max), COL_FE, COL_FE_HI,
                        "FE", val + "/" + max);
            }
            case 1 -> {
                int rpm = this.menu.getRpm();
                float frac = rpm == 0 ? 0.0F : Math.min(1.0F, Math.abs(rpm) / 64.0F);
                drawSlimBar(g, x, y, b.w, b.h, frac, COL_COPPER_L, COL_COPPER_H,
                        "应力", Math.abs(rpm) + " RPM");
            }
            case 2 -> {
                int val = this.menu.getProgress();
                int max = this.menu.getProcessingTime();
                drawSlimBar(g, x, y, b.w, b.h, ratio(val, max), COL_SCR_G, COL_LASER_G,
                        "进度", val + "/" + max + " " + pct(val, max));
            }
            default -> {
                MachineState st = machineState();
                boolean heatOk = st.formed && st.status != GasMachineBalance.Status.PAUSED_HEAT
                        && this.menu.getEnergy() > 0;
                drawSlimBar(g, x, y, b.w, b.h, heatOk ? 1.0F : 0.0F, COL_HOT3, COL_HOT4,
                        "高温", heatOk ? "满足" : "缺热");
            }
        }
    }

    /** 嵌入式读数条（与预览 G.slim_bar 同款，文字按 MC 字体缩放）。 */
    private void drawSlimBar(GuiGraphics g, int x, int y, int w, int h, float frac, int color,
                             int hi, String label, String right) {
        fill(g, x, y, w, h, COL_INK);
        fill(g, x + 1, y + 1, w - 2, h - 2, COL_SCR_S);
        int fw = Math.round((w - 2) * clamp01(frac));
        if (fw > 0) {
            fill(g, x + 1, y + 1, fw, h - 2, color);
            fill(g, x + 1, y + 1, fw, 1, hi);
        }
        int ty = y + (h - 5) / 2;
        float labelMax = (right == null || right.isEmpty()) ? w - 6 : (w - 6) * 0.55F;
        drawScaledClipped(g, label, x + 3, ty, COL_CREAM_HI, 5.0F, 0, labelMax, true);
        if (right != null && !right.isEmpty()) {
            drawScaledClipped(g, right, x + w - 3, ty, COL_CREAM_HI, 5.0F, 2, (w - 6) * 0.45F,
                    false);
        }
    }

    // ── 状态 / 停机原因 ────────────────────────────────────────────────────

    private static final class MachineState {
        boolean formed;
        boolean running;
        GasMachineBalance.Status status;
        String reason;
        String statusText;
        int ledColor;
        int ledHi;
    }

    private MachineState machineState() {
        MachineState st = new MachineState();
        int structure = this.menu.getStructureState();
        GasMachineBalance.Status[] values = GasMachineBalance.Status.values();
        int ord = Math.max(0, Math.min(values.length - 1, this.menu.getStatusOrdinal()));
        st.status = values[ord];
        st.formed = structure == 1;
        st.running = st.formed && st.status == GasMachineBalance.Status.RUNNING
                && !this.menu.isPaused();
        if (structure == 0) {
            st.reason = null;
            st.statusText = "结构核对中";
            st.ledColor = COL_SCR_A;
            st.ledHi = COL_HOT4;
            return st;
        }
        if (structure == 2) {
            st.reason = "结构未成型";
            st.statusText = "结构未成型 · 缺 " + this.menu.getMismatchCount() + " 格";
            st.ledColor = COL_ALARM;
            st.ledHi = COL_HOT2;
            return st;
        }
        if (this.menu.isPaused()) {
            st.reason = null;
            st.statusText = "已暂停 · 手动暂停";
            st.ledColor = COL_SCR_A;
            st.ledHi = COL_HOT4;
            return st;
        }
        if (st.status == GasMachineBalance.Status.RUNNING) {
            st.reason = null;
            st.statusText = "运行中";
            st.ledColor = COL_SCR_G;
            st.ledHi = COL_LASER_G;
            return st;
        }
        st.reason = switch (st.status) {
            case PAUSED_FE -> "缺电";
            case PAUSED_STRESS -> "缺应力";
            case PAUSED_HEAT -> "缺热";
            case WAITING_OUTPUT -> "输出满";
            case UNFORMED -> "结构未成型";
            case MISSING_RECIPE -> "缺配方";
            case PAUSED_COOLANT -> "缺液";
            case PAUSED_TOOL -> "缺料";
            case IDLE -> idleReason();
            default -> "缺料";
        };
        st.statusText = st.status == GasMachineBalance.Status.IDLE
                ? "待机 · " + st.reason
                : "已停机 · " + st.reason;
        st.ledColor = COL_SCR_A;
        st.ledHi = COL_HOT4;
        return st;
    }

    /** IDLE（没在跑配方）按空罐粗略归类原因：缺液 / 缺气 / 缺料。 */
    private String idleReason() {
        boolean hasFluid = false;
        boolean fluidEmpty = true;
        boolean hasGas = false;
        boolean gasEmpty = true;
        for (EndgameMachineLayout.Tank t : this.spec.tanks) {
            if (t.src == 0 || t.src == 1) {
                hasFluid = true;
                if (tankAmount(t.src) > 0) {
                    fluidEmpty = false;
                }
            } else if (t.src == 3 || t.src == 4) {
                hasGas = true;
                if (tankAmount(t.src) > 0) {
                    gasEmpty = false;
                }
            }
        }
        if (hasFluid && fluidEmpty) {
            return "缺液";
        }
        if (hasGas && gasEmpty) {
            return "缺气";
        }
        return "缺料";
    }

    private int tankAmount(int src) {
        return switch (src) {
            case 0 -> this.menu.getInputFluidAmount(0);
            case 1 -> this.menu.getInputFluidAmount(1);
            case 2 -> this.menu.getOutputFluidAmount(0);
            case 3 -> this.menu.getInGasAmount(0);
            case 4 -> this.menu.getInGasAmount(1);
            default -> 0;
        };
    }

    private void drawStatus(GuiGraphics g, int ox, int oy, MachineState st) {
        EndgameMachineLayout.Spec s = this.spec;
        fill(g, ox + s.ledX, oy + s.ledY, 5, 5, COL_INK);
        fill(g, ox + s.ledX + 1, oy + s.ledY + 1, 3, 3, st.ledColor);
        fill(g, ox + s.ledX + 1, oy + s.ledY + 1, 3, 1, st.ledHi);
        drawScaledClipped(g, st.statusText, ox + s.statusX, oy + s.statusY, this.textColor,
                6.0F, 0, s.statusMaxW, true);
        if (s.hintRightX >= 0) {
            int prog = this.menu.getProgress();
            int time = this.menu.getProcessingTime();
            String hint = st.running
                    ? "运行中 · 进度 " + pct(prog, time)
                    : "进度 " + prog + "/" + time + " · 冻结";
            int maxW = Math.max(40, s.hintRightX - (s.statusX + s.statusMaxW + 4));
            drawScaledClipped(g, hint, ox + s.hintRightX, oy + s.hintY, this.subColor,
                    5.0F, 2, maxW, false);
        }
    }

    private void drawChips(GuiGraphics g, int ox, int oy, MachineState st) {
        String[] chips = this.spec.chips;
        if (chips == null || chips.length == 0) {
            return;
        }
        float sc = 5.0F / 9.0F;
        int gap = 2;
        int[] ws = new int[chips.length];
        int total = 0;
        for (int i = 0; i < chips.length; i++) {
            ws[i] = Math.round(this.font.width(chips[i]) * sc) + 4;
            total += ws[i];
        }
        total += gap * (chips.length - 1);
        if (total > 194) {
            gap = 1;
            total = 0;
            for (int wv : ws) {
                total += wv;
            }
            total += gap * (chips.length - 1);
        }
        int cx = ox + this.spec.chipsX;
        int cy = oy + this.spec.chipsY;
        for (int i = 0; i < chips.length; i++) {
            int cw = ws[i];
            boolean on = st.reason != null && st.reason.equals(chips[i]);
            if (on) {
                fill(g, cx, cy, cw, 7, COL_INK);
                fill(g, cx + 1, cy + 1, cw - 2, 5, COL_ALARM);
                fill(g, cx + 1, cy + 1, cw - 2, 1, COL_HOT2);
                drawScaled(g, chips[i], cx + cw / 2.0F, cy + 1, COL_CREAM_HI, 5.0F, 1);
            } else {
                if (this.lightFin) {
                    fill(g, cx, cy, cw, 7, this.art.finE);
                    fill(g, cx + 1, cy + 1, cw - 2, 5, this.art.finM);
                    drawScaled(g, chips[i], cx + cw / 2.0F, cy + 1, COL_INK, 5.0F, 1);
                } else {
                    fill(g, cx, cy, cw, 7, COL_GRAPHITE_D);
                    fill(g, cx + 1, cy + 1, cw - 2, 5, COL_GRAPHITE_E);
                    drawScaled(g, chips[i], cx + cw / 2.0F, cy + 1, COL_CREAM_HI, 5.0F, 1);
                }
            }
            cx += cw + gap;
        }
    }

    // ── 配方格（基岩合金锻造台 3×3 图标格）──────────────────────────────────

    private void drawRecipeGrid(GuiGraphics g, int ox, int oy, int mx, int my) {
        EndgameMachineLayout.Button[] cells = this.spec.recipeCells;
        if (cells == null) {
            return;
        }
        int sel = this.menu.getSelectedGroup();
        for (EndgameMachineLayout.Button c : cells) {
            int x = ox + c.x;
            int y = oy + c.y;
            boolean on = sel == c.arg;
            boolean hov = c.contains(mx, my);
            int fillCol = on ? COL_BRASS_L : (hov ? this.art.finH : this.art.finL);
            int edgeCol = on ? COL_COPPER_D : (hov ? COL_AMBER_HI : this.art.finE);
            int hiCol = on ? COL_BRASS_H : this.art.finH;
            drawPlate(g, x, y, c.w, c.h, fillCol, edgeCol, hiCol);
            // 3×3 配方格直接用游戏内实际装备物品图（16×16 物品渲染，不再用抽象图标）
            g.renderItem(new ItemStack(forgeCellItem(c.arg)), x + 1, y + 1);
            if (on) {
                border(g, x - 1, y - 1, c.w + 2, c.h + 2, COL_AMBER_HI);
            }
        }
        // 选中摘要行（原静态汉字已 mask；这里按真实选中档重写）
        String summary = sel >= 0 && sel < cells.length
                ? Component.translatable(cells[sel].tipKey).getString()
                : Component.translatable("gui.unit_operations.endgame.btn.auto").getString();
        drawScaledClipped(g, summary, ox + 7, oy + 85, this.textColor, 5.0F, 0, 54, true);
    }

    /** 基岩合金锻造台 3×3 配方格 → 实际物品（顺序与 EndgameMachineControl 的 9 个配方组一致）。 */
    private static Item forgeCellItem(int arg) {
        return switch (arg) {
            case 0 -> ModItems.BEDROCK_ALLOY_HELMET.get();
            case 1 -> ModItems.BEDROCK_ALLOY_CHESTPLATE.get();
            case 2 -> ModItems.BEDROCK_ALLOY_LEGGINGS.get();
            case 3 -> ModItems.BEDROCK_ALLOY_BOOTS.get();
            case 4 -> ModItems.BEDROCK_ALLOY_SWORD.get();
            case 5 -> ModItems.BEDROCK_ALLOY_PICKAXE.get();
            case 6 -> ModItems.BEDROCK_ALLOY_AXE.get();
            case 7 -> ModItems.BEDROCK_ALLOY_SHOVEL.get();
            default -> ModItems.BEDROCK_ALLOY_HOE.get();
        };
    }

    // ── 按钮行（只画图标，不画汉字）────────────────────────────────────────

    private void drawButtons(GuiGraphics g, int ox, int oy, MachineState st, int mx, int my) {
        EndgameMachineLayout.Button[] btns = this.spec.buttons;
        if (btns == null || btns.length == 0) {
            return;
        }
        for (EndgameMachineLayout.Button b : btns) {
            boolean enabled = isButtonEnabled(b, st);
            boolean active = enabled && isButtonActive(b, st);
            boolean hover = enabled && b.contains(mx, my);
            int fillCol;
            int edgeCol;
            int hiCol;
            int iconCol;
            if (!enabled) {
                fillCol = this.art.finE;
                edgeCol = this.art.finD;
                hiCol = this.art.finE;
                iconCol = this.art.finL;
            } else if (active) {
                fillCol = COL_BRASS_L;
                edgeCol = COL_COPPER_D;
                hiCol = COL_BRASS_H;
                iconCol = COL_INK;
            } else {
                fillCol = hover ? this.art.finH : this.art.finL;
                edgeCol = hover ? COL_AMBER_HI : this.art.finE;
                hiCol = this.art.finH;
                iconCol = COL_INK;
            }
            int x = ox + b.x;
            int y = oy + b.y;
            drawPlate(g, x, y, b.w, b.h, fillCol, edgeCol, hiCol);
            PanelIcons.draw(g, b.icon, x + (b.w - PanelIcons.SIZE) / 2,
                    y + (b.h - PanelIcons.SIZE) / 2, iconCol);
            if (hover) {
                border(g, x - 1, y - 1, b.w + 2, b.h + 2, COL_AMBER_HI);
            }
        }
    }

    /** 按钮是否可用（禁用态不绘制 hover、不响应点击、不发包）。 */
    private boolean isButtonEnabled(EndgameMachineLayout.Button b, MachineState st) {
        int groups = this.menu.getGroupCount();
        return switch (b.action) {
            case EXTRACT -> this.menu.hasAnyOutput();
            case PREV, NEXT -> groups > 1;
            case SELECT -> b.arg >= 0 && b.arg < groups;
            case SELECT_MODE -> groups >= 6 && b.arg >= 0 && b.arg < 3;
            case SELECT_DIR -> groups >= 6 && b.arg >= 0 && b.arg < 2;
            default -> true;
        };
    }

    /** 按钮当前是否处于「激活 / 选中」外观（黄铜键帽）。 */
    private boolean isButtonActive(EndgameMachineLayout.Button b, MachineState st) {
        int sel = this.menu.getSelectedGroup();
        return switch (b.action) {
            case RUN -> st.running;
            case PAUSE -> !st.running;
            case AUTO -> sel < 0;
            case SELECT -> sel == b.arg;
            case SELECT_MODE -> sel >= 0 && sel / 2 == b.arg;
            case SELECT_DIR -> sel >= 0 && sel % 2 == b.arg;
            case EXTRACT -> this.menu.hasAnyOutput();
            default -> false;
        };
    }

    /** 按钮动作 → 协议 id（{@code EndgameMachineControl}）。 */
    private int buttonIdFor(EndgameMachineLayout.Button b) {
        int sel = this.menu.getSelectedGroup();
        return switch (b.action) {
            case RUN -> EndgameMachineControl.BTN_RUN;
            case PAUSE -> EndgameMachineControl.BTN_PAUSE;
            case RESET -> EndgameMachineControl.BTN_RESET;
            case AUTO -> EndgameMachineControl.BTN_AUTO;
            case PREV -> EndgameMachineControl.BTN_PREV;
            case NEXT -> EndgameMachineControl.BTN_NEXT;
            case EXTRACT -> EndgameMachineControl.BTN_EXTRACT;
            case SELECT -> EndgameMachineControl.BTN_SELECT_BASE + b.arg;
            case SELECT_MODE -> {
                int dir = sel >= 0 ? sel % 2 : 0;
                yield EndgameMachineControl.BTN_SELECT_BASE + b.arg * 2 + dir;
            }
            case SELECT_DIR -> {
                int mode = sel >= 0 ? sel / 2 : 0;
                yield EndgameMachineControl.BTN_SELECT_BASE + mode * 2 + b.arg;
            }
        };
    }

    /**
     * 自绘按钮点击（逻辑坐标）：命中矩形与绘制共用 {@link EndgameMachineLayout.Button}。
     * 禁用按钮吃掉点击但不发包；命中按钮区后不再穿透到槽位。
     */
    @Override
    protected boolean handlePanelClick(double lx, double ly, int button) {
        if (button != 0 || this.spec == null) {
            return false;
        }
        MachineState st = machineState();
        if (this.spec.recipeCells != null) {
            for (EndgameMachineLayout.Button c : this.spec.recipeCells) {
                if (c.contains(lx, ly)) {
                    if (isButtonEnabled(c, st)) {
                        sendMenuButton(EndgameMachineControl.BTN_SELECT_BASE + c.arg);
                    }
                    return true;
                }
            }
        }
        if (this.spec.buttons != null) {
            for (EndgameMachineLayout.Button b : this.spec.buttons) {
                if (b.contains(lx, ly)) {
                    if (isButtonEnabled(b, st)) {
                        int id = buttonIdFor(b);
                        if (id >= 0) {
                            sendMenuButton(id);
                        }
                    }
                    return true;
                }
            }
        }
        return false;
    }

    /** 悬停提示的 lang 键（按钮面本身只用图标）。 */
    private String tipAt(double lx, double ly) {
        if (this.spec == null) {
            return null;
        }
        if (this.spec.recipeCells != null) {
            for (EndgameMachineLayout.Button c : this.spec.recipeCells) {
                if (c.contains(lx, ly)) {
                    return c.tipKey;
                }
            }
        }
        if (this.spec.buttons != null) {
            for (EndgameMachineLayout.Button b : this.spec.buttons) {
                if (b.contains(lx, ly)) {
                    return b.tipKey;
                }
            }
        }
        return null;
    }

    /** 1px 空心描边（用于选中环 / hover 高亮）。 */
    private void border(GuiGraphics g, int x, int y, int w, int h, int col) {
        fill(g, x, y, w, 1, col);
        fill(g, x, y + h - 1, w, 1, col);
        fill(g, x, y, 1, h, col);
        fill(g, x + w - 1, y, 1, h, col);
    }

    /** 键帽底板：1px 暗边 + 面填充 + 顶高光。 */
    private void drawPlate(GuiGraphics g, int x, int y, int w, int h, int fill, int out, int hi) {
        fill(g, x, y, w, h, out);
        fill(g, x + 1, y + 1, w - 2, h - 2, fill);
        fill(g, x + 1, y + 1, w - 2, 1, hi);
    }

    // ── 动画帧 ──────────────────────────────────────────────────────────────

    private void drawFrames(GuiGraphics g, int ox, int oy) {
        int[][] frames = this.art.frames;
        if (frames == null || frames.length == 0) {
            return;
        }
        int idx = 0;
        if (machineState().running) {
            int per = Math.max(20, 1000 / Math.max(1, this.art.fps));
            long t = System.currentTimeMillis() / per;
            idx = (int) (t % frames.length);
        }
        int[] f = frames[idx];
        for (int i = 0; i + 4 < f.length; i += 5) {
            fill(g, ox + f[i], oy + f[i + 1], f[i + 2], f[i + 3], f[i + 4]);
        }
    }

    // ── 文本原语 ────────────────────────────────────────────────────────────

    private static float textScale(float size) {
        return Math.max(MIN_TEXT_SCALE, Math.min(MAX_TEXT_SCALE, size / 9.0F));
    }

    private void drawScaled(GuiGraphics g, String s, float ax, float ay, int color, float size,
                            int align) {
        if (s == null || s.isEmpty()) {
            return;
        }
        float sc = textScale(size);
        g.pose().pushPose();
        g.pose().translate(ax, ay, 0.0F);
        g.pose().scale(sc, sc, 1.0F);
        int w = this.font.width(s);
        float dx = align == 1 ? -w / 2.0F : (align == 2 ? -w : 0.0F);
        g.drawString(this.font, s, Math.round(dx), 0, color & 0xFFFFFF, false);
        g.pose().popPose();
    }

    private void drawScaledClipped(GuiGraphics g, String s, float ax, float ay, int color,
                                   float size, int align, float maxWidth, boolean bold) {
        if (s == null || s.isEmpty() || maxWidth <= 1.0F) {
            return;
        }
        float sc = textScale(size);
        int unscaledMax = Math.max(1, (int) (maxWidth / sc));
        String clipped = this.font.plainSubstrByWidth(s, unscaledMax);
        drawScaled(g, clipped, ax, ay, color, size, align);
    }
}
