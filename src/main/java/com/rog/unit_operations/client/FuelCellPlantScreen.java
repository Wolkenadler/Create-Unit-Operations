/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.Locale;

import com.rog.unit_operations.block.FuelCellPlantBalance;
import com.rog.unit_operations.block.FuelCellPlantBalance.Status;
import com.rog.unit_operations.client.gui.MachinePanelScreen;
import com.rog.unit_operations.menu.FuelCellPlantMenu;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;

/**
 * <b>氢氧燃料电池发电机组专用面板</b> —— 对应 {@link FuelCellPlantMenu}
 * （{@code unit_operations:fuel_cell_plant}）。
 *
 * <h2>🔴 几何口径（与菜单建槽共用同一组常量，不许另抄一份数字）</h2>
 * <pre>
 *   整屏逻辑尺寸  196 × 296 = 面板 196×190 + 10 px 缝 + 原版物品栏框 176×96
 *   物品栏框      相对面板 (invX=10, invY=200)，由 {@link MachinePanelScreen} 统一绘制
 *   只读面板      无机器槽位、无按钮、无开关
 * </pre>
 * 缩放（1.0× 上限、不自动放大 / 0.8× 下限）、居中、槽位命中与 tooltip 全部继承
 * {@link MachinePanelScreen}；本类只重写 {@code drawMachine}（面板相对坐标，0,0 = 面板左上角）。
 *
 * <h2>版面（面板逻辑坐标，与 预览/氢氧燃料电池GUI-20261229/gen_preview.py 逐像素一致）</h2>
 * <pre>
 *   y   2..16   深蓝青标题条「氢氧燃料电池发电机组  FUEL CELL PLANT」+ 蓝青下沿
 *   y  19..31   状态凹槽：LED 6×6 + 「状态：」+ 8 态文案（LED 与文字同色）
 *   y  36..48   FE 缓冲条（琥珀；N / 128,000 FE）
 *   y  51       功率行：当前功率 P FE/t（左 1.0×）· 满功率 16,384 FE/t（右 0.9×）
 *   y  62..74   电堆单元条（紫铜；电堆 P% / u = U / 1,024）
 *   y  80..92   H2 罐条（氢青；N / 32,000 mB）
 *   y  96..108  O2 罐条（氧蓝；N / 16,000 mB）
 *   y 112..124  副产水罐条（水蓝；N / 32,000 mB）
 *   y 128..140  应力条（钢蓝；R RPM · SU / 128 SU）
 *   y 144 / 153 配平提示两行（0.9× 居中次级色）
 *   y 170       页脚分隔线 · y 173 铭牌 0.75× · 铆钉 (4,183)/(190,183)
 * </pre>
 */
public class FuelCellPlantScreen extends MachinePanelScreen<FuelCellPlantMenu> {

    // ── 暗色面板 + 蓝青 / 琥珀 / 紫铜色板（与 gen_preview.py 同值）───────────
    private static final int C_FRAME = 0xFF14181B;
    private static final int C_PANEL = 0xFF232B31;
    private static final int C_PANEL_HI = 0xFF313B43;
    private static final int C_PANEL_EDGE = 0xFF3B464E;
    private static final int C_TITLE_BG = 0xFF16383A;
    private static final int C_TITLE_LINE = 0xFF3FA7A3;
    private static final int C_RECESS = 0xFF12161A;
    private static final int C_RECESS_D = 0xFF0A0D10;
    private static final int C_TEXT = 0xFFECE6D6;
    private static final int C_INK = 0xFFE8EDF0;
    private static final int C_SUB_INK = 0xFF94A2AC;
    private static final int C_FE = 0xFFD9A441;
    private static final int C_FE_HI = 0xFFF2CD72;
    private static final int C_COPPER = 0xFFCF8353;
    private static final int C_COPPER_HI = 0xFFEDB48F;
    private static final int C_HYDRO = 0xFF3FA7A3;
    private static final int C_HYDRO_HI = 0xFFA9E6E8;
    private static final int C_OXY = 0xFF4F8FD0;
    private static final int C_OXY_HI = 0xFF8FC2EE;
    private static final int C_WATER = 0xFF4FA3B8;
    private static final int C_WATER_HI = 0xFFA8D2E2;
    private static final int C_STRESS = 0xFF6D93AE;
    private static final int C_STRESS_HI = 0xFFA9C6DA;
    private static final int C_GREEN_HI = 0xFF63C06C;
    private static final int C_TEAL_HI = 0xFF6FE0DA;
    private static final int C_AMBER_HI = 0xFFE0A84A;
    private static final int C_RED_HI = 0xFFCF6230;

    // ── 版面常量（面板逻辑坐标：0,0 = 面板左上角）──────────────────────────
    private static final int FRAME_B = 2;
    private static final int INNER_X = 8;
    private static final int INNER_W = FuelCellPlantMenu.PANEL_W - 16;
    private static final int HEADER_H = 14;
    private static final int STATUS_Y = 19;
    private static final int STATUS_H = 12;
    private static final int FE_Y = 36;
    private static final int POWER_Y = 51;
    private static final int UNIT_Y = 62;
    private static final int H2_Y = 80;
    private static final int O2_Y = 96;
    private static final int WATER_Y = 112;
    private static final int STRESS_Y = 128;
    private static final int HINT1_Y = 144;
    private static final int HINT2_Y = 153;
    private static final int FOOTER_LINE_Y = 170;
    private static final int FOOTER_TEXT_Y = 173;
    private static final int BAR_H = 12;

    public FuelCellPlantScreen(FuelCellPlantMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, FuelCellPlantMenu.PANEL_W, FuelCellPlantMenu.PANEL_H);
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 机器区绘制（父类画完深蓝底板后调用；ox/oy = 面板左上角的屏幕坐标）
    // ═══════════════════════════════════════════════════════════════════════

    @Override
    protected void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        drawChassis(g, ox, oy);
        drawStatusChip(g, ox, oy);
        drawEnergyZone(g, ox, oy);
        drawTankZone(g, ox, oy);
        drawStressZone(g, ox, oy);
        drawHints(g, ox, oy);
        drawFooter(g, ox, oy);
    }

    /** 底盘：炭黑外框 → 暗色内板 → 上缘高光 → 深蓝青标题条 → 蓝青分隔线 → 标题 → 铆钉。 */
    private void drawChassis(GuiGraphics g, int ox, int oy) {
        int w = FuelCellPlantMenu.PANEL_W;
        int h = FuelCellPlantMenu.PANEL_H;
        fill(g, ox, oy, w, h, C_FRAME);
        fill(g, ox + FRAME_B, oy + FRAME_B, w - FRAME_B * 2, h - FRAME_B * 2, C_PANEL);
        fill(g, ox + FRAME_B, oy + FRAME_B, w - FRAME_B * 2, 1, C_PANEL_HI);
        fill(g, ox + FRAME_B, oy + FRAME_B, w - FRAME_B * 2, HEADER_H, C_TITLE_BG);
        fill(g, ox + FRAME_B, oy + FRAME_B + HEADER_H, w - FRAME_B * 2, 1, C_TITLE_LINE);
        drawText(g, Component.translatable("gui.unit_operations.fuel_cell_plant.title").getString(),
                ox + w / 2.0F, oy + 4, C_TEXT, 1.0F, 1);
        fill(g, ox + 4, oy + 183, 2, 2, C_FRAME);
        fill(g, ox + w - 6, oy + 183, 2, 2, C_FRAME);
    }

    /**
     * 状态凹槽：LED 色块 + 状态文案（LED 与文字同色）。
     * <ul>
     *   <li>结构 0（待校验）⇒ 琥珀；</li>
     *   <li>结构 2（未成型）⇒ 亮红 +「未成型（对不上 N 格）」；</li>
     *   <li>结构 1（成型）⇒ 按 {@link Status} 映射颜色与文案。</li>
     * </ul>
     */
    private void drawStatusChip(GuiGraphics g, int ox, int oy) {
        int structure = this.menu.getStructureState();
        String text;
        int color;
        if (structure == 0) {
            text = Component.translatable(
                    "gui.unit_operations.fuel_cell_plant.structure.pending").getString();
            color = C_AMBER_HI;
        } else if (structure == 2) {
            text = Component.translatable(
                    "gui.unit_operations.fuel_cell_plant.status.unformed",
                    Math.max(0, this.menu.getMismatchCount())).getString();
            color = C_RED_HI;
        } else if (!this.menu.isManualRunEnabled()) {
            // 手动停止 / 默认待机（2026-12-30）：盖过「运行中 / 满功率」等旧状态文案。
            text = Component.translatable("gui.unit_operations.manual_run.status.stopped").getString();
            color = C_AMBER_HI;
        } else {
            Status[] values = Status.values();
            int ordinal = this.menu.getStatusOrdinal();
            Status status = (ordinal >= 0 && ordinal < values.length)
                    ? values[ordinal] : Status.UNFORMED;
            int u = Math.max(0, Math.min(FuelCellPlantBalance.MAX_UNITS,
                    this.menu.getUnitsPerTick()));
            text = switch (status) {
                case UNFORMED -> Component.translatable(
                        "gui.unit_operations.fuel_cell_plant.status.unformed",
                        Math.max(0, this.menu.getMismatchCount())).getString();
                case NO_H2 -> Component.translatable(
                        "gui.unit_operations.fuel_cell_plant.status.no_h2",
                        fmt(Math.max(0, this.menu.getH2Amount()))).getString();
                case NO_O2 -> Component.translatable(
                        "gui.unit_operations.fuel_cell_plant.status.no_o2",
                        fmt(Math.max(0, this.menu.getO2Amount()))).getString();
                case WATER_FULL -> Component.translatable(
                        "gui.unit_operations.fuel_cell_plant.status.water_full",
                        fmt(Math.max(0, this.menu.getWaterAmount()))).getString();
                case FE_FULL -> Component.translatable(
                        "gui.unit_operations.fuel_cell_plant.status.fe_full",
                        fmt(Math.max(0, this.menu.getFeBuffer()))).getString();
                case NO_STRESS -> Component.translatable(
                        // 2026-12-31 收尾：需求口径统一为应力（SU）——这里传“需求应力”FuelCellPlantBalance.STRESS_SU（128），
                        // 不再把当前 RPM 当需求/不足文案；实际 RPM→SU 换能读数仍保留在下方应力条（R RPM · SU / 128 SU）。
                        "gui.unit_operations.fuel_cell_plant.status.no_stress",
                        FuelCellPlantBalance.STRESS_SU).getString();
                case FULL -> Component.translatable(
                        "gui.unit_operations.fuel_cell_plant.status.full",
                        fmt(u), fmt(FuelCellPlantBalance.MAX_UNITS)).getString();
                default -> Component.translatable(
                        "gui.unit_operations.fuel_cell_plant.status.running",
                        fmt(u), fmt(FuelCellPlantBalance.MAX_UNITS)).getString();
            };
            color = switch (status) {
                case UNFORMED -> C_RED_HI;
                case RUNNING -> C_GREEN_HI;
                case FULL -> C_TEAL_HI;
                default -> C_AMBER_HI;
            };
        }
        fill(g, ox + INNER_X, oy + STATUS_Y, INNER_W, STATUS_H, C_RECESS);
        fill(g, ox + INNER_X, oy + STATUS_Y, INNER_W, 1, C_RECESS_D);
        fill(g, ox + INNER_X + 3, oy + STATUS_Y + 3, 6, 6, C_FRAME);
        fill(g, ox + INNER_X + 4, oy + STATUS_Y + 4, 4, 4, color);
        drawTextClipped(g,
                Component.translatable("gui.unit_operations.fuel_cell_plant.status.prefix", text)
                        .getString(),
                ox + INNER_X + 12, oy + STATUS_Y + 2, color, 1.0F, 0, INNER_W - 16);
    }

    /** FE 缓冲条 + 功率行 + 电堆单元负载条。 */
    private void drawEnergyZone(GuiGraphics g, int ox, int oy) {
        int fe = Math.max(0, this.menu.getFeBuffer());
        drawBar(g, ox + INNER_X, oy + FE_Y, INNER_W, BAR_H,
                ratio(fe, FuelCellPlantBalance.FE_CAPACITY), C_FE, C_FE_HI,
                Component.translatable("gui.unit_operations.fuel_cell_plant.energy_buffer")
                        .getString(),
                fmt(fe) + " / " + fmt(FuelCellPlantBalance.FE_CAPACITY) + " FE");

        int power = Math.max(0, Math.min(FuelCellPlantBalance.MAX_POWER,
                this.menu.getPowerFePerTick()));
        drawText(g, Component.translatable("gui.unit_operations.fuel_cell_plant.power_now",
                        fmt(power)).getString(),
                ox + INNER_X, oy + POWER_Y, C_INK, 1.0F, 0);
        drawText(g, Component.translatable("gui.unit_operations.fuel_cell_plant.power_rated",
                        fmt(FuelCellPlantBalance.MAX_POWER)).getString(),
                ox + INNER_X + INNER_W, oy + POWER_Y, C_SUB_INK, 0.9F, 2);

        int u = Math.max(0, Math.min(FuelCellPlantBalance.MAX_UNITS,
                this.menu.getUnitsPerTick()));
        int pct = Math.round(100.0F * u / FuelCellPlantBalance.MAX_UNITS);
        drawBar(g, ox + INNER_X, oy + UNIT_Y, INNER_W, BAR_H,
                ratio(u, FuelCellPlantBalance.MAX_UNITS), C_COPPER, C_COPPER_HI,
                Component.translatable("gui.unit_operations.fuel_cell_plant.stack_bar", pct)
                        .getString(),
                Component.translatable("gui.unit_operations.fuel_cell_plant.units_right",
                        fmt(u), fmt(FuelCellPlantBalance.MAX_UNITS)).getString());
    }

    /** H2 / O2 / 副产水三罐条。 */
    private void drawTankZone(GuiGraphics g, int ox, int oy) {
        int h2 = Math.max(0, this.menu.getH2Amount());
        drawBar(g, ox + INNER_X, oy + H2_Y, INNER_W, BAR_H,
                ratio(h2, FuelCellPlantBalance.H2_CAPACITY), C_HYDRO, C_HYDRO_HI,
                Component.translatable("gui.unit_operations.fuel_cell_plant.h2_tank").getString(),
                fmt(h2) + " / " + fmt(FuelCellPlantBalance.H2_CAPACITY) + " mB");

        int o2 = Math.max(0, this.menu.getO2Amount());
        drawBar(g, ox + INNER_X, oy + O2_Y, INNER_W, BAR_H,
                ratio(o2, FuelCellPlantBalance.O2_CAPACITY), C_OXY, C_OXY_HI,
                Component.translatable("gui.unit_operations.fuel_cell_plant.o2_tank").getString(),
                fmt(o2) + " / " + fmt(FuelCellPlantBalance.O2_CAPACITY) + " mB");

        int water = Math.max(0, this.menu.getWaterAmount());
        drawBar(g, ox + INNER_X, oy + WATER_Y, INNER_W, BAR_H,
                ratio(water, FuelCellPlantBalance.WATER_CAPACITY), C_WATER, C_WATER_HI,
                Component.translatable("gui.unit_operations.fuel_cell_plant.water_tank")
                        .getString(),
                fmt(water) + " / " + fmt(FuelCellPlantBalance.WATER_CAPACITY) + " mB");
    }

    /** 应力条：R RPM · SU / 128 SU（按 SU 填充）。 */
    private void drawStressZone(GuiGraphics g, int ox, int oy) {
        int rpm = Math.max(0, this.menu.getStressRpm());
        int su = Math.max(0, Math.min(FuelCellPlantBalance.STRESS_SU, this.menu.getStressSu()));
        drawBar(g, ox + INNER_X, oy + STRESS_Y, INNER_W, BAR_H,
                ratio(su, FuelCellPlantBalance.STRESS_SU), C_STRESS, C_STRESS_HI,
                Component.translatable("gui.unit_operations.fuel_cell_plant.stress").getString(),
                Component.translatable("gui.unit_operations.fuel_cell_plant.stress_right",
                        rpm, su, FuelCellPlantBalance.STRESS_SU).getString());
    }

    /** 配平提示两行（0.9× 居中次级色，裁剪宽 180）。 */
    private void drawHints(GuiGraphics g, int ox, int oy) {
        float cx = ox + FuelCellPlantMenu.PANEL_W / 2.0F;
        drawTextClipped(g,
                Component.translatable("gui.unit_operations.fuel_cell_plant.hint1").getString(),
                cx, oy + HINT1_Y, C_SUB_INK, 0.9F, 1, INNER_W);
        drawTextClipped(g,
                Component.translatable("gui.unit_operations.fuel_cell_plant.hint2").getString(),
                cx, oy + HINT2_Y, C_SUB_INK, 0.9F, 1, INNER_W);
    }

    /** 页脚：细分隔线 + 铭牌小字。 */
    private void drawFooter(GuiGraphics g, int ox, int oy) {
        fill(g, ox + INNER_X, oy + FOOTER_LINE_Y, INNER_W, 1, C_PANEL_EDGE);
        drawText(g, Component.translatable("gui.unit_operations.fuel_cell_plant.footer").getString(),
                ox + FuelCellPlantMenu.PANEL_W / 2.0F, oy + FOOTER_TEXT_Y, C_SUB_INK, 0.75F, 1);
    }

    /** 千分位格式化（与 gen_preview.py 的 "{:,}".format 同口径）。 */
    private static String fmt(int n) {
        return String.format(Locale.ROOT, "%,d", n);
    }
}
