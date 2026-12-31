/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.block.ThermalPowerBalance;
import com.rog.unit_operations.client.gui.MachinePanelScreen;
import com.rog.unit_operations.menu.ThermalPowerMenu;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.level.material.Fluid;
import net.neoforged.neoforge.fluids.FluidStack;

/**
 * <b>火力发电机组专用面板</b> —— 对应 {@link ThermalPowerMenu}（{@code unit_operations:thermal_power}）。
 *
 * <h2>🔴 几何口径（与菜单建槽共用同一组常量，不许另抄一份数字）</h2>
 * <pre>
 *   整屏逻辑尺寸  196 × 296 = 面板 196×190 + 10 px 缝 + 原版物品栏框 176×96
 *   物品栏框      相对面板 (invX=10, invY=200)，由 {@link MachinePanelScreen} 统一绘制
 *   燃料槽        菜单槽位左上角 (FUEL_X=24, FUEL_Y=44) ⇒ 槽井 18×18 画在 (23,43)
 * </pre>
 * 缩放（1.0× 上限、不自动放大 / 0.8× 下限）、居中、槽位命中与 tooltip 全部继承
 * {@link MachinePanelScreen}；本类只重写 {@code drawMachine}（面板相对坐标，0,0 = 面板左上角）。
 *
 * <h2>🔴 为什么在 drawMachine 里把父类底板整块重涂</h2>
 * {@code MachinePanelScreen} 先画它自己的深蓝底板（{@code drawPanel}，private 不可覆写），
 * 再调 {@code drawMachine}，最后画物品栏框。本机要求「1970s 暖色工业仪表盘」——
 * 所以在 {@code drawMachine} 开头用 {@link #drawChassis} 把 196×190 整块盖成
 * 炭黑外框 + 米灰面板 + 砖红标题条；物品栏框（200..296）仍由父类原样绘制，不动。
 *
 * <h2>数据来源：只读 {@link ThermalPowerMenu} 的 getter</h2>
 * 全部动态读数走服务端 ContainerData 同步（12 个数据槽；2026-12-29 用户裁定取消燃烧室拓建，
 * 固定并炉倍率 S = 128，面板不再画燃烧室 N / 32 与并炉倍率行），本屏<b>不做任何本地状态修改</b>。
 * 唯一需要「还原名字」的是液体燃料罐的流体注册表 id（0 = 空）：
 * 客户端用 {@code BuiltInRegistries.FLUID.byId(id)} 取回 {@link Fluid}，再借
 * {@code new FluidStack(fluid, 1).getHoverName()} 拿当前语言的显示名（与气瓶 tooltip 同一口径），
 * 取不到名字时回落到注册表 key 字符串。
 *
 * <h2>版面（面板逻辑坐标，全部为面板相对 x / y）</h2>
 * <pre>
 *   y  2..16   砖红标题条「火力发电机组  THERMAL POWER UNIT」
 *   y 19..31   状态 LED + 运行状态（待校验 / 未成型 / 空转 / 运行中 / 缺燃料 / 缺水 / 输出缓冲满）
 *   y 43..73   燃料区：装饰锅炉图标 (8,44) · 燃料槽井 (23,43,18×18) · 槽右说明文字
 *   y 76..88   发电缓冲条（FE / 128,000）
 *   y 91       当前输出 X FE/t（左） · 额定 8192 FE/t（右）
 *   y 104..116 蓄水罐条（mB / 4,000，蓝）
 *   y 120..132 液体燃料罐条（mB / 4,000，琥珀；附流体名）
 *   y 136..148 燃烧进度条（(D-R)/D，附剩余刻数 / 无燃料在烧）
 *   y 151      本轮燃烧明细（已烧/总刻数 + 本轮总电量 FE）
 *   y 170      页脚分隔线 + 铭牌小字 + 底部两颗铆钉
 * </pre>
 */
public class ThermalPowerScreen extends MachinePanelScreen<ThermalPowerMenu> {

    // ── 1970s 工业仪表盘色板（米灰面板 + 炭黑框 + 砖红/焦橙点缀）─────────────
    /** 外框 / 深色描边：暖炭黑。 */
    private static final int C_FRAME = 0xFF26231F;
    /** 面板底色：暖米灰。 */
    private static final int C_PANEL = 0xFFA8A292;
    /** 面板高光（上缘 1 px）。 */
    private static final int C_PANEL_HI = 0xFFB8B2A2;
    /** 面板分隔线 / 页脚线：旧化灰。 */
    private static final int C_PANEL_EDGE = 0xFF6E685C;
    /** 主强调色：焦橙（发电 / 燃烧 / 液体燃料）。 */
    private static final int C_ORANGE = 0xFFB8702E;
    /** 焦橙高光（条上沿）。 */
    private static final int C_ORANGE_HI = 0xFFE0A050;
    /** 标题条砖红。 */
    private static final int C_BRICK = 0xFF8B3A2A;
    /** 标题条下沿 / 槽边亮橙。 */
    private static final int C_BURNT = 0xFFC4602A;
    /** 下沉凹槽底色（状态条 / 炉门）：近黑。 */
    private static final int C_RECESS = 0xFF1E1C1A;
    /** 凹槽上沿内阴影。 */
    private static final int C_RECESS_D = 0xFF0F0E0D;
    /** 标题 / 暗底上的纸色文字。 */
    private static final int C_PAPER = 0xFFEEDDBE;
    /** 米灰面板上的主文字墨色。 */
    private static final int C_INK = 0xFF26231F;
    /** 米灰面板上的次级文字。 */
    private static final int C_SUB_INK = 0xFF4A443A;
    /** 运行中 / 正常（亮绿）。 */
    private static final int C_GREEN_HI = 0xFF63C06C;
    // 2026-12-29 审查 P3-3：删掉从未被引用的死色板常量 C_AMBER（警示色统一走 C_AMBER_HI）。
    /** 警示条主体（水罐用蓝，与状态区分）。 */
    private static final int C_AMBER_HI = 0xFFEEA055;
    /** 错误 / 未成型（亮红）。 */
    private static final int C_RED_HI = 0xFFCF6230;
    /** 炉门火舌。 */
    private static final int C_FLAME = 0xFFFFB347;
    /** 蓄水罐条主体（蓝）。 */
    private static final int C_BLUE = 0xFF3E7CB8;
    /** 蓄水罐条高光（浅蓝）。 */
    private static final int C_BLUE_HI = 0xFF7FC4E8;

    // ── 版面常量（面板逻辑坐标：0,0 = 面板左上角）──────────────────────────
    /** 外框描边宽（四边各 2 px）。 */
    private static final int FRAME_B = 2;
    /** 内区左起 x（= 外框 2 + 留 6）。 */
    private static final int INNER_X = 8;
    /** 内区宽（196 - 8 - 8）。 */
    private static final int INNER_W = ThermalPowerMenu.PANEL_W - 16;
    /** 标题条高（y 2..16）。 */
    private static final int HEADER_H = 14;
    /** 状态凹槽 y / 高。 */
    private static final int STATUS_Y = 19;
    private static final int STATUS_H = 12;
    /** 发电缓冲条 y。 */
    private static final int ENERGY_Y = 76;
    /** 燃料 / 水 / 进度条通用条高。 */
    private static final int BAR_H = 12;
    /** 当前输出 / 额定功率文字行 y。 */
    private static final int OUTPUT_TEXT_Y = 91;
    /** 蓄水罐条 y。 */
    private static final int WATER_Y = 104;
    /** 液体燃料罐条 y。 */
    private static final int LIQUID_FUEL_Y = 120;
    /** 燃烧进度条 y。 */
    private static final int BURN_Y = 136;
    /** 本轮燃烧明细文字 y。 */
    private static final int BURN_TEXT_Y = 151;
    /** 页脚分隔线 y。 */
    private static final int FOOTER_LINE_Y = 170;
    /** 页脚铭牌小字 y。 */
    private static final int FOOTER_TEXT_Y = 173;

    public ThermalPowerScreen(ThermalPowerMenu menu, Inventory inventory, Component title) {
        // 交给共享外壳：panelW/panelH 决定 invX/invY 与整屏逻辑高 296、缩放与槽位命中。
        super(menu, inventory, title, ThermalPowerMenu.PANEL_W, ThermalPowerMenu.PANEL_H);
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 机器区绘制（父类画完深蓝底板后调用；ox/oy = 面板左上角的屏幕坐标）
    // ═══════════════════════════════════════════════════════════════════════

    @Override
    protected void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        drawChassis(g, ox, oy);
        drawStatusChip(g, ox, oy);
        drawFuelZone(g, ox, oy);
        drawEnergyZone(g, ox, oy);
        drawTankZone(g, ox, oy);
        drawBurnZone(g, ox, oy);
        drawFooter(g, ox, oy);
    }

    /**
     * 底盘：把父类的 196×190 深蓝底板整块重涂成暖色仪表盘。
     * 顺序：炭黑外框 → 米灰内板 → 上缘高光 → 砖红标题条 → 焦橙分隔线 → 标题文字 → 底部铆钉。
     */
    private void drawChassis(GuiGraphics g, int ox, int oy) {
        int w = ThermalPowerMenu.PANEL_W;
        int h = ThermalPowerMenu.PANEL_H;
        // 整块面板重涂：炭黑外框（盖住父类 COL_BORDER / COL_PANEL_BG）
        fill(g, ox, oy, w, h, C_FRAME);
        // 米灰内板（四边留 2 px 炭黑框）
        fill(g, ox + FRAME_B, oy + FRAME_B, w - FRAME_B * 2, h - FRAME_B * 2, C_PANEL);
        // 上缘 1 px 高光（轻微搪瓷质感）
        fill(g, ox + FRAME_B, oy + FRAME_B, w - FRAME_B * 2, 1, C_PANEL_HI);
        // 标题条：砖红底（y 2..16）
        fill(g, ox + FRAME_B, oy + FRAME_B, w - FRAME_B * 2, HEADER_H, C_BRICK);
        // 标题条下沿 burnt-orange 分隔线（y 16）
        fill(g, ox + FRAME_B, oy + FRAME_B + HEADER_H, w - FRAME_B * 2, 1, C_BURNT);
        // 标题文字（居中；含英文衬名，照设计稿逐字；走 lang 键 gui.unit_operations.thermal_power.title）
        drawText(g, Component.translatable("gui.unit_operations.thermal_power.title").getString(),
                ox + w / 2.0F, oy + 4, C_PAPER, 1.0F, 1);
        // 底部两颗铆钉（内板下缘）
        fill(g, ox + 4, oy + 183, 2, 2, C_FRAME);
        fill(g, ox + w - 6, oy + 183, 2, 2, C_FRAME);
    }

    /**
     * 状态凹槽：LED 色块 + 状态文字。
     * <ul>
     *   <li>结构 0（待校验）⇒ 琥珀；</li>
     *   <li>结构 2（未成型）⇒ 红 + 「对不上 N 格」（{@code getMismatchCount()}）；</li>
     *   <li>结构 1（成型）⇒ 按 {@code getStatusOrdinal()} 映射
     *       {@link ThermalPowerBalance.Status}：RUNNING 亮绿、UNFORMED 亮红、
     *       NO_FUEL / NO_WATER / OUTPUT_FULL 亮琥珀、IDLE 纸色。</li>
     * </ul>
     */
    private void drawStatusChip(GuiGraphics g, int ox, int oy) {
        int structure = this.menu.getStructureState();
        String text;
        int color;
        if (structure == 0) {
            text = Component.translatable("gui.unit_operations.thermal_power.structure.pending")
                    .getString();
            color = C_AMBER_HI;
        } else if (structure == 2) {
            text = Component.translatable("gui.unit_operations.thermal_power.structure.unformed",
                    Math.max(0, this.menu.getMismatchCount())).getString();
            color = C_RED_HI;
        } else if (!this.menu.isManualRunEnabled()) {
            // 手动停止 / 默认待机（2026-12-30）：盖过「运行中 / 空转」等旧状态文案。
            text = Component.translatable("gui.unit_operations.manual_run.status.stopped").getString();
            color = C_AMBER_HI;
        } else {
            ThermalPowerBalance.Status[] values = ThermalPowerBalance.Status.values();
            int ordinal = this.menu.getStatusOrdinal();
            ThermalPowerBalance.Status status = (ordinal >= 0 && ordinal < values.length)
                    ? values[ordinal] : ThermalPowerBalance.Status.IDLE;
            text = Component.translatable(status.translationKey()).getString();
            color = switch (status) {
                case RUNNING -> C_GREEN_HI;
                case UNFORMED -> C_RED_HI;
                case NO_FUEL, NO_WATER, OUTPUT_FULL -> C_AMBER_HI;
                case IDLE -> C_PAPER;
                default -> C_AMBER_HI;
            };
        }
        // 下沉凹槽（黑底 + 上沿内阴影），暗底上亮色文字才像仪表灯
        fill(g, ox + INNER_X, oy + STATUS_Y, INNER_W, STATUS_H, C_RECESS);
        fill(g, ox + INNER_X, oy + STATUS_Y, INNER_W, 1, C_RECESS_D);
        // 状态灯：炭黑灯座 + 4×4 亮芯
        fill(g, ox + INNER_X + 3, oy + STATUS_Y + 3, 6, 6, C_FRAME);
        fill(g, ox + INNER_X + 4, oy + STATUS_Y + 4, 4, 4, color);
        // 文字（凹槽内右移让开 LED；超宽省略截断）
        drawTextClipped(g,
                Component.translatable("gui.unit_operations.thermal_power.status.prefix", text)
                        .getString(),
                ox + INNER_X + 12, oy + STATUS_Y + 2,
                color, 1.0F, 0, INNER_W - 16);
    }

    /**
     * 燃料区：装饰锅炉图标 + 燃料槽井（菜单槽 {@code FUEL_X=24, FUEL_Y=44}，
     * 槽井按 {@link #drawSlotWell} 口径画在槽位左上角 -1 处即 (23,43) 18×18）+
     * 槽右两行说明文字。物品本体由 {@code super.render} 稍后画进槽井。
     */
    private void drawFuelZone(GuiGraphics g, int ox, int oy) {
        // 小锅炉图标（12×17，左缘 x=8，与槽井顶端对齐）：烟囱帽 / 炉体 / 炉门 / 火舌
        int bx = ox + INNER_X;
        int by = oy + 44;
        fill(g, bx + 2, by, 8, 3, C_FRAME);
        fill(g, bx, by + 3, 12, 14, C_FRAME);
        fill(g, bx + 1, by + 4, 10, 12, C_BURNT);
        fill(g, bx + 1, by + 4, 10, 1, C_ORANGE_HI);
        fill(g, bx + 3, by + 9, 6, 5, C_RECESS);
        fill(g, bx + 4, by + 11, 4, 3, C_FLAME);
        // 燃料槽井：菜单槽位左上角 = (FUEL_X, FUEL_Y)，槽井画在 (slotX-1, slotY-1)
        drawSlotWell(g, ox + ThermalPowerMenu.FUEL_X, oy + ThermalPowerMenu.FUEL_Y);
        // 槽下小标（4 字居中于 18 px 槽宽：24..42）
        drawText(g, Component.translatable("gui.unit_operations.thermal_power.fuel").getString(),
                ox + ThermalPowerMenu.FUEL_X, oy + ThermalPowerMenu.FUEL_Y + 20,
                C_INK, 1.0F, 0);
        // 槽右说明（x=48 起，避开槽井 23..41 与锅炉 8..20）
        drawText(g, Component.translatable("gui.unit_operations.thermal_power.fuel_items")
                        .getString(),
                ox + 48, oy + 45, C_INK, 1.0F, 0);
        drawTextClipped(g, Component.translatable(
                        "gui.unit_operations.thermal_power.fuel_fluid_hint").getString(),
                ox + 48, oy + 57,
                C_SUB_INK, 0.9F, 0, INNER_X + INNER_W - 48);
    }

    /** 发电缓冲条 + 当前输出 / 额定功率文字行。 */
    private void drawEnergyZone(GuiGraphics g, int ox, int oy) {
        int energy = Math.max(0, this.menu.getEnergy());
        int cap = this.menu.getEnergyCapacity();
        if (cap <= 0) {
            // 客户端数据槽尚未同步时兜底用纯类常量，避免条比例除零
            cap = ThermalPowerBalance.ENERGY_CAPACITY;
        }
        drawBar(g, ox + INNER_X, oy + ENERGY_Y, INNER_W, BAR_H,
                ratio(energy, cap), C_ORANGE, C_ORANGE_HI,
                Component.translatable("gui.unit_operations.thermal_power.energy_buffer")
                        .getString(),
                energy + " / " + cap + " FE");
        int power = Math.max(0, this.menu.getPower());
        drawText(g, Component.translatable("gui.unit_operations.thermal_power.power_now", power)
                        .getString(),
                ox + INNER_X, oy + OUTPUT_TEXT_Y, C_INK, 1.0F, 0);
        drawText(g, Component.translatable("gui.unit_operations.thermal_power.power_rated",
                        ThermalPowerBalance.MAX_POWER).getString(),
                ox + INNER_X + INNER_W, oy + OUTPUT_TEXT_Y, C_SUB_INK, 1.0F, 2);
    }

    /** 蓄水罐条（蓝）与液体燃料罐条（琥珀，附流体显示名）。 */
    private void drawTankZone(GuiGraphics g, int ox, int oy) {
        int water = Math.max(0, this.menu.getWaterAmount());
        drawBar(g, ox + INNER_X, oy + WATER_Y, INNER_W, BAR_H,
                ratio(water, ThermalPowerBalance.WATER_CAPACITY), C_BLUE, C_BLUE_HI,
                Component.translatable("gui.unit_operations.thermal_power.water_tank")
                        .getString(),
                water + " / " + ThermalPowerBalance.WATER_CAPACITY + " mB");

        int fuel = Math.max(0, this.menu.getFuelFluidAmount());
        drawBar(g, ox + INNER_X, oy + LIQUID_FUEL_Y, INNER_W, BAR_H,
                ratio(fuel, ThermalPowerBalance.FUEL_FLUID_CAPACITY), C_ORANGE, C_ORANGE_HI,
                Component.translatable("gui.unit_operations.thermal_power.liquid_fuel",
                        liquidFuelName()).getString(),
                fuel + " / " + ThermalPowerBalance.FUEL_FLUID_CAPACITY + " mB");
    }

    /**
     * 燃烧进度条 + 明细。
     * <p>⚠️ 「是否在烧」判 {@code remain > 0} 而不是 {@code duration > 0}：
     * BE 烧完一轮后 {@code burnDuration} 仍保留上轮的 d 而 {@code burnRemaining=0}
     * （见 {@code ThermalPowerBlockEntity.DATA_BURN_DURATION} 注释），若只看 duration，
     * 空转时会错误地画成 100% 进度条 +「剩余 0 刻」。
     */
    private void drawBurnZone(GuiGraphics g, int ox, int oy) {
        int duration = Math.max(0, this.menu.getBurnDuration());
        int remain = Math.max(0, this.menu.getBurnRemain());
        boolean burning = duration > 0 && remain > 0;
        int done = burning ? Math.min(duration, duration - remain) : 0;
        drawBar(g, ox + INNER_X, oy + BURN_Y, INNER_W, BAR_H,
                burning ? ratio(done, duration) : 0.0F, C_BRICK, C_BURNT,
                Component.translatable("gui.unit_operations.thermal_power.burn_progress")
                        .getString(),
                burning
                        ? Component.translatable(
                                "gui.unit_operations.thermal_power.burn_remaining", remain)
                                .getString()
                        : Component.translatable(
                                "gui.unit_operations.thermal_power.burn_idle").getString());
        String detail = burning
                ? Component.translatable("gui.unit_operations.thermal_power.burn_detail",
                        done, duration, Math.max(0, this.menu.getBurnTotalFe())).getString()
                : Component.translatable("gui.unit_operations.thermal_power.burn_hint").getString();
        drawTextClipped(g, detail, ox + INNER_X, oy + BURN_TEXT_Y,
                C_SUB_INK, 0.9F, 0, INNER_W);
    }

    /** 页脚：细分隔线 + 铭牌小字。 */
    private void drawFooter(GuiGraphics g, int ox, int oy) {
        fill(g, ox + INNER_X, oy + FOOTER_LINE_Y, INNER_W, 1, C_PANEL_EDGE);
        drawText(g, Component.translatable("gui.unit_operations.thermal_power.footer").getString(),
                ox + ThermalPowerMenu.PANEL_W / 2.0F, oy + FOOTER_TEXT_Y, C_SUB_INK, 0.75F, 1);
    }

    /**
     * 液体燃料罐当前流体的显示名。
     * <ul>
     *   <li>{@code fluidId <= 0}（BE 对空罐编码 0）⇒ {@code "空"}；</li>
     *   <li>{@code BuiltInRegistries.FLUID.byId(id)} 查不到 ⇒ {@code "未知流体"}；</li>
     *   <li>正常：{@code new FluidStack(fluid, 1).getHoverName().getString()}
     *       （走 FluidType 的本地化名，与气瓶 tooltip 同一口径）；</li>
     *   <li>名字为空串时回落到注册表 key（{@code namespace:path}）。</li>
     * </ul>
     */
    private String liquidFuelName() {
        int id = this.menu.getFuelFluidId();
        if (id <= 0) {
            return Component.translatable(
                    "gui.unit_operations.thermal_power.fluid.empty").getString();
        }
        Fluid fluid = BuiltInRegistries.FLUID.byId(id);
        if (fluid == null) {
            return Component.translatable(
                    "gui.unit_operations.thermal_power.fluid.unknown").getString();
        }
        String name = new FluidStack(fluid, 1).getHoverName().getString();
        if (name == null || name.isEmpty()) {
            ResourceLocation key = BuiltInRegistries.FLUID.getKey(fluid);
            return key != null ? key.toString()
                    : Component.translatable(
                            "gui.unit_operations.thermal_power.fluid.unknown").getString();
        }
        return name;
    }
}
