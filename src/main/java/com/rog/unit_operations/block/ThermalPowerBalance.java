/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>火力发电机组（{@code thermal_power_unit}）的纯口径</b> ——
 * 零 {@code net.minecraft} / NeoForge / Create import。
 *
 * <h2>🔴 为什么单独一个纯类</h2>
 * 「一份燃料烧多久 / 总共发多少 FE / 并炉后每刻发多少 / 要扣多少水」全部是
 * {@code 预览/火力发电-20261229/设计.md} §3、§4、§5 的数值函数；
 * 离线自测（{@code UnitOperationsSelfTest}）加载不了 MC 类型 ⇒ 把判据与常数
 * 集中在这个零依赖类里，BE 只负责把真实世界的燃烧刻 / 储罐量搬进来。
 * 任何一处数字改动都只动这里，自测与 BE 自动同口径。
 *
 * <h2>🔴 2026-12-29 用户裁定：取消「燃烧室拓建」，并炉倍率固定 S = 128</h2>
 * 不再是「N 间燃烧室 × 16」的可变口径，而是一台机器固定并炉倍率
 * {@link #POWER_MULTIPLIER} = 128（等价旧设计的 N = 8 间）：
 * 煤 4923 FE/t（d=13）、煤炭块 8115 FE/t（d=125）、岩浆 8184 FE/t（d=162，封顶拉长）。
 * <p>⚠️ 2026-12-29 用户裁定：火电数值整体 ×4（因电池已大幅上调，原 2048 FE/t 过于保守；
 * 同时要远强于创想附加 Alternator 的 360 FE/t）⇒ {@link #BASE_FE} 16,000→64,000、
 * {@link #MAX_POWER} / {@link #MAX_EXTRACT} 2,048→8,192、{@link #ENERGY_CAPACITY} 32,000→128,000；
 * {@link #POWER_MULTIPLIER} 仍为 128（燃烧刻数不变：煤 13 / 煤炭块 125 / 岩浆 162）。
 *
 * <h2>🔴 公式（定稿）</h2>
 * <pre>
 *   b = 燃烧刻（物品：stack.getBurnTime(null)；液体：createaddition:liquid_burning 的 burn_time，1000 mB 口径）
 *   E(b) = round( 64000 × (b / 1600)^1.2 )   // 每份燃料总电量 FE；b 夹到 [1, 1_000_000]
 *   S    = POWER_MULTIPLIER = 128            // 固定并炉倍率
 *   d    = max(1, round(b / S))              // 燃烧刻数
 *   P    = E / d                             // 输出功率 FE/t
 *   若 E > 8192 × d：d = ceil(E / 8192)      // 额定上限 8192 FE/t，总电量 E 不变（只拉长燃烧时间）
 * </pre>
 * 取整口径：总电量 {@link #totalFeLong} 四舍五入到整 FE；燃烧刻数
 * {@link #burnDuration} 也是四舍五入（{@code Math.round}）。每刻实发走
 * {@link #feForTick}：前 {@code d-1} 刻各发 {@code floor(E/d)}，余数
 * {@code E % d} 全部进<b>最后一刻</b> ⇒ 全程求和<b>严格等于 E</b>（设计 §5
 * 「每刻把 E/d 释放进缓冲（余数进最后一刻）」）。BE 实际逐刻分摊时把余数摊到最后
 * {@code E % d} 刻各 +1（同样求和等于 E，且每刻严格 ≤ ceil(E/d) ≤ MAX_POWER）。
 *
 * <h2>📊 代表值（S = 128 固定；展示值 = round(E/d)，实发基数 = floor(E/d)）</h2>
 * <table border="1">
 *   <caption>火力发电机组代表值（S = 128）</caption>
 *   <tr><th>燃料</th><th>b</th><th>E (FE)</th><th>S</th><th>d</th><th>P 展示</th><th>实发基数（末刻补余）</th></tr>
 *   <tr><td>煤 / 木炭</td><td>1600</td><td>64,000</td><td>128</td><td>13</td><td>4923</td><td>4923（余 1）</td></tr>
 *   <tr><td>煤炭块</td><td>16000</td><td>1,014,332</td><td>128</td><td>125</td><td>8115</td><td>8114（余 82）</td></tr>
 *   <tr><td>岩浆（1000 mB / 岩浆桶）</td><td>20000</td><td>1,325,782</td><td>128</td><td>162</td><td>8184（封顶拉长）</td><td>8183（余 136）</td></tr>
 * </table>
 * 岩浆（物品桶）与 1000 mB 岩浆（液体）都是 b = 20000 ⇒ 同一函数、同一个 E = 1,325,782 FE。
 * 水耗见 {@link #waterCost}：煤 200 mB、煤炭块 2000 mB、岩浆 2500 mB（ceil(b/8)）。
 */
public final class ThermalPowerBalance {

    private ThermalPowerBalance() {
    }

    // ── 常量（设计.md §3 / §4 / §5 定稿；BE / GUI / 自测共用这一份）──────────

    /**
     * 基准总电量（FE）：b = 1600 刻（原版煤 / 木炭）时的 E。
     * <p>2026-12-29 用户裁定 ×4：16,000 → 64,000（电池大幅上调后旧值过于保守）。
     */
    public static final int BASE_FE = 64_000;
    /** 电量曲线指数：E ∝ (b / 1600)^1.2（长燃烧料有超额收益，但次线性防爆炸）。 */
    public static final double EXPONENT = 1.2;
    /** 固定并炉倍率 S（2026-12-29 用户裁定：取消燃烧室拓建，固定等价旧 N = 8）。 */
    public static final int POWER_MULTIPLIER = 128;
    /** 额定输出功率上限（FE/t；2026-12-29 用户裁定 ×4：2048 → 8192）；超过就拉长燃烧刻数 d，总电量 E 不变。 */
    public static final int MAX_POWER = 8_192;
    /** 燃烧刻上限：b 夹到 1,000,000 刻（约 13.9 小时），防极端数据包数值失控。 */
    public static final int BURN_TICKS_CAP = 1_000_000;
    /** 内部 FE 缓冲容量（FE，2026-12-29 用户裁定 ×4：32,000 → 128,000）：发电缓冲，满了冻结燃烧进度（不吞料）。 */
    public static final int ENERGY_CAPACITY = 128_000;
    /** FE 端口（朝外蓝色 {@code machine_fe_port}）每刻最多可被抽走多少（= {@link #MAX_POWER} 8192，与 GeneratorEnergyStorage.super 一致）。 */
    public static final int MAX_EXTRACT = 8_192;
    /** 蓄水罐容量（mB，只认 minecraft:water）。 */
    public static final int WATER_CAPACITY = 4000;
    /** 液体燃料罐容量（mB）。 */
    public static final int FUEL_FLUID_CAPACITY = 4000;
    /**
     * 液体燃料的<b>名义量子</b>（mB）：Create Addition 原版 {@code liquid_burning} 配方的
     * 默认 {@code amount} 是 1000，故文档 / GUI 提示按 1000 mB 口径书写。
     * <p>⚠️ 2026-12-29 审查 P3-3：BE 起烧实际扣量走配方自己的 {@code getFluidInput().amount()}
     * 并按 {@link #fluidBurnTicks} 缩放（数据包可写别的量），不直接读本常量；保留此常量是
     * 为了与设计表 / 提示文案 / 离线自测的 1000 mB 口径逐项对照。
     */
    public static final int FUEL_QUANTUM_MB = 1000;
    /** 水耗换算：每 8 燃烧刻耗 1 mB 水（ceil(b / 8)）。 */
    public static final int WATER_TICKS_PER_MB = 8;

    /** 公式参照点：b = 1600 刻 ⇒ E = BASE_FE（原版煤口径）。 */
    private static final int REF_BURN_TICKS = 1_600;

    // ── 纯函数：燃烧刻 / 总电量 ────────────────────────────────────────────

    /**
     * 燃烧刻夹取：{@code <= 0}（不可燃 / 数据缺失）⇒ 0；否则夹到 {@link #BURN_TICKS_CAP}。
     * <p>先夹取再算 E / d，保证后续全部函数对同一个 b 有一致结果，
     * 也保证 {@link #waterCost(int)} 的 {@code b + 7} 永不超过 int。
     *
     * @param raw 原始燃烧刻（来自 {@code getBurnTime} 或配方 burn_time）
     * @return 夹取后的燃烧刻（0 = 不可燃）
     */
    public static int clampBurnTicks(int raw) {
        if (raw <= 0) {
            return 0;
        }
        return Math.min(raw, BURN_TICKS_CAP);
    }

    /**
     * 一份燃料的总电量（FE，long 版）：{@code round(BASE_FE × (b / 1600)^1.2)}。
     * <p>b 先经 {@link #clampBurnTicks(int)}；{@code b <= 0} ⇒ 0。
     * 中间量用 double 算再用 {@code Math.round} 四舍五入（设计 §3 的 round）；
     * 返回 long 是为了自测 / {@link #feForTick} 求和时不丢精度。
     *
     * @param burnTicks 燃烧刻（任意 int，内部夹取）
     * @return 总电量 FE（≥ 0）
     */
    public static long totalFeLong(int burnTicks) {
        int b = clampBurnTicks(burnTicks);
        if (b <= 0) {
            return 0L;
        }
        double ratio = b / (double) REF_BURN_TICKS;
        return Math.round(BASE_FE * Math.pow(ratio, EXPONENT));
    }

    /**
     * 一份燃料的总电量（FE，int 版）：{@link #totalFeLong} 夹到
     * {@code [0, Integer.MAX_VALUE]}（设计 §3「E/P/d 全部 long 中间量夹到 int」）。
     *
     * @param burnTicks 燃烧刻
     * @return 总电量 FE（0..Integer.MAX_VALUE）
     */
    public static int totalFe(int burnTicks) {
        long e = totalFeLong(burnTicks);
        if (e <= 0L) {
            return 0;
        }
        return (int) Math.min(e, (long) Integer.MAX_VALUE);
    }

    // ── 纯函数：燃烧时长 / 每刻功率（固定 S = POWER_MULTIPLIER）──────────────

    /**
     * 燃烧刻数 {@code d}（固定并炉倍率 {@link #POWER_MULTIPLIER}）：
     * <ol>
     *   <li>{@code b <= 0} ⇒ 0（不可燃）；</li>
     *   <li>{@code d = max(1, round(b / S))}；</li>
     *   <li>若 {@code E > 8192 × d}：{@code d = max(d, ceil(E / 8192))} ——
     *       额定功率封顶，总电量 E 不变（只把火拉长）。</li>
     * </ol>
     * 比较 / 上升全部用 long：{@code 8192 × d} 在 d 接近 1e6 时超 int。
     *
     * @param burnTicks 燃烧刻（内部夹取）
     * @return 燃烧刻数 d（0 = 不能起烧）
     */
    public static int burnDuration(int burnTicks) {
        int b = clampBurnTicks(burnTicks);
        if (b <= 0) {
            return 0;
        }
        long d = Math.max(1L, Math.round(b / (double) POWER_MULTIPLIER));
        long e = totalFeLong(b);
        if (e > (long) MAX_POWER * d) {
            // 整数向上取整 = ceil(E / MAX_POWER)，比 double ceil 精确且无浮点边界误差
            long need = (e + (long) MAX_POWER - 1L) / MAX_POWER;
            d = Math.max(d, need);
        }
        return (int) Math.min(d, (long) Integer.MAX_VALUE);
    }

    /**
     * 输出功率展示 / 实发基数 {@code floor(E / d)}（FE/t）。
     * <p>🔴 为什么是 floor 而不是 round：{@link #feForTick} 按「前 d-1 刻各发
     * {@code base = floor(E/d)}，余数 {@code E % d} 全进最后一刻」分摊，这样
     * 求和严格等于 E（d 已被 {@link #burnDuration} 保证 {@code E <= MAX_POWER × d}）。
     * 设计表里的展示值（如煤炭块 S=128 的 8115）是 {@code round(E/d)}，比这里的
     * 基数大 1 是正常的（余数在最后一刻补回）。
     *
     * @param burnTicks 燃烧刻
     * @return 每刻实发基数（0 = 不能起烧；否则 ≤ {@link #MAX_POWER}）
     */
    public static int powerPerTick(int burnTicks) {
        int b = clampBurnTicks(burnTicks);
        if (b <= 0) {
            return 0;
        }
        int d = burnDuration(b);
        if (d <= 0) {
            return 0;
        }
        long e = totalFeLong(b);
        return (int) Math.min(e / d, (long) MAX_POWER);
    }

    /**
     * <b>第 {@code tickIndex} 刻（0 基）应发多少 FE</b>：前 {@code d-1} 刻各发
     * {@code floor(E / d)}，<b>最后一刻</b>（{@code tickIndex == d - 1}）发
     * {@code floor(E / d) + (E % d)}。文档级保证：
     * {@code Σ_{i=0}^{d-1} feForTick(b, i) == totalFeLong(b)}（不丢 1 FE、不多 1 FE）。
     * <p>越界 / 不可燃 / tickIndex 不在 {@code [0, d)} ⇒ 0（调用方应先按
     * {@link #burnDuration} 推进进度，越界视为无效读取）。
     * <p>⚠️ BE 逐刻实发不直接调本方法（余数集中在末刻在 S=128 的煤炭块会瞬时超过
     * 8192 FE/t），而是把余数摊到最后 {@code E % d} 刻各 +1 —— 求和同样严格等于 E，
     * 且每刻 ≤ ceil(E/d) ≤ {@link #MAX_POWER}。
     *
     * @param burnTicks 起烧时缓存的燃烧刻（只在「取料那一刻」查一次）
     * @param tickIndex 本次燃烧的第几刻（0 基，0..d-1）
     * @return 该刻 FE
     */
    public static int feForTick(int burnTicks, int tickIndex) {
        int b = clampBurnTicks(burnTicks);
        if (b <= 0) {
            return 0;
        }
        int d = burnDuration(b);
        if (d <= 0 || tickIndex < 0 || tickIndex >= d) {
            return 0;
        }
        long e = totalFeLong(b);
        long base = e / d;
        long remainder = e % d;
        long out = (tickIndex == d - 1) ? base + remainder : base;
        return (int) Math.min(out, (long) Integer.MAX_VALUE);
    }

    // ── 纯函数：水耗 / 液体燃料换算 ────────────────────────────────────────

    /**
     * 起烧一份燃料要扣的水（mB）= {@code ceil(b / 8)}（设计 §4）。
     * <p>起烧时一次扣清（不是每刻扣）：煤 1600 ⇒ 200 mB、煤炭块 16000 ⇒ 2000 mB、
     * 岩浆 20000 ⇒ 2500 mB。水不足 ⇒ 状态「缺水」，冻结不扣料不耗燃料。
     * b 已夹到 ≤ 1,000,000，{@code b + 7} 不会溢出 int。
     *
     * @param burnTicks 燃烧刻（内部夹取）
     * @return 水耗 mB（0 = 不可燃）
     */
    public static int waterCost(int burnTicks) {
        int b = clampBurnTicks(burnTicks);
        if (b <= 0) {
            return 0;
        }
        return (b + WATER_TICKS_PER_MB - 1) / WATER_TICKS_PER_MB;
    }

    /**
     * 液体燃料换算（设计 §3）：{@code burn_time} 配方字段是「每 1000 mB 烧多少刻」，
     * 给定实际用量 {@code amountMb} 换算成等效燃烧刻：
     * {@code clampBurnTicks(floor(burnTime × amountMb / 1000))}。
     * <p>long 乘法防 {@code burnTime × amountMb} 溢出 int；结果先夹到
     * {@link #BURN_TICKS_CAP} 再转 int，避免大数转 int 回绕成负数。
     * Create Addition 原版配方 {@code amount} = {@link #FUEL_QUANTUM_MB}（1000 mB）⇒ 直接等于
     * burn_time；数据包配方写别的 amount 时 BE 按配方值扣量并经本函数等比缩放。
     *
     * @param burnTimePer1000mb 配方 burn_time（刻 / 1000 mB；岩浆 20000）
     * @param amountMb          实际液体量（mB）
     * @return 等效燃烧刻（0 = 不可燃 / 无配方 / 无量）
     */
    public static int fluidBurnTicks(int burnTimePer1000mb, int amountMb) {
        if (burnTimePer1000mb <= 0 || amountMb <= 0) {
            return 0;
        }
        long raw = (long) burnTimePer1000mb * (long) amountMb / 1000L;
        if (raw >= BURN_TICKS_CAP) {
            return BURN_TICKS_CAP;
        }
        return clampBurnTicks((int) raw);
    }

    // ── 状态机 ─────────────────────────────────────────────────────────────

    /**
     * 火力发电机组运行状态（纯枚举，随 NBT / ContainerData 同步给客户端画护目镜与 GUI 状态灯）。
     * <p>暂停类状态（{@link #UNFORMED} / {@link #NO_FUEL} / {@link #NO_WATER} /
     * {@link #OUTPUT_FULL}）一律<b>冻结燃烧进度</b>：不清零、不退料、不耗燃料
     * （设计 §5「缓冲满时冻结燃烧进度（不吞料）」）。
     */
    public enum Status {
        /** 空转：成型，但没在烧（无燃料 / 未起烧）。 */
        IDLE("空转"),
        /** 运行中：正在燃烧并往缓冲发电。 */
        RUNNING("运行中"),
        /** 结构未成型。 */
        UNFORMED("未成型"),
        /** 缺燃料：物品槽无可燃物且液体燃料罐 < 1000 mB 或没有液体燃烧配方。 */
        NO_FUEL("缺燃料"),
        /** 缺水：蓄水罐不够本份燃料的 ceil(b/8) mB，冻结不扣料。 */
        NO_WATER("缺水"),
        /** 输出缓冲满：128,000 FE 缓冲装不下本刻产出，冻结燃烧进度（不吞料）。 */
        OUTPUT_FULL("输出缓冲满");

        private final String zh;

        Status(String zh) {
            this.zh = zh;
        }

        /** @return 中文显示名（离线自测断言用；界面文案已改走 {@link #translationKey()}） */
        public String zh() {
            return this.zh;
        }

        /**
         * 界面翻译键（2026-12-29 审查 P2-1）：GUI 状态灯 / 护目镜 / statusComponent
         * 统一用 {@code Component.translatable(key)} 取当前语言文本，不再硬编码中文。
         * 键定义在 {@code assets/unit_operations/lang/{zh_cn,en_us}.json}
         * （由 {@code 工具/gen_thermal_power_lang.py} 写入）。
         *
         * @return 翻译键 {@code gui.unit_operations.thermal_power.status.<name>}
         */
        public String translationKey() {
            return switch (this) {
                case IDLE -> "gui.unit_operations.thermal_power.status.idle";
                case RUNNING -> "gui.unit_operations.thermal_power.status.running";
                case UNFORMED -> "gui.unit_operations.thermal_power.status.unformed";
                case NO_FUEL -> "gui.unit_operations.thermal_power.status.no_fuel";
                case NO_WATER -> "gui.unit_operations.thermal_power.status.no_water";
                case OUTPUT_FULL -> "gui.unit_operations.thermal_power.status.output_full";
            };
        }
    }
}
