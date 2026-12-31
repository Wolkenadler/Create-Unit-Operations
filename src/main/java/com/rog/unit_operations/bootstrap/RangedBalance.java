/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;

/**
 * <b>复合弓 / 连弩 / 特殊箭（R8）数值唯一出处</b> —— 纯类（零 MC import ⇒ 离线自测可直接断言）。
 *
 * <p>方案见 {@code 预览/复合弓与连弩-R6-20261230/方案.md} §6 / 附录 A；类设计沿用 R5 §6.5 / §7 / §9。
 * <b>R8（2026-12-31 用户批准，以最新修正为准）：5 把复合弓与 5 把连弩再次加码——弓的满蓄力伤害 / 耐久大幅提高；
 * 连弩“弹匣加大”，以特种钢 20 发为基准、青铜增幅最小（8/12/15/17/20 发）。数值以本文件为准（取代 R7）。
 * 特殊箭常量 / 红光余辉 / 信号弹保持 R7 口径（2026-12-31 追加：信号箭升空高度 32→24 格，信号弹爆炸/余辉加强）。</b>
 * 5 个 {@link BowSpec} + 5 个 {@link CrossbowSpec} + 特殊箭 / 信号弹常量全部只在这里写一次：
 * <ul>
 *   <li>{@link CompoundBowItem} 读拉满刻数 / 箭速 / 基础伤害 / 耐久 / 附魔值 / 修复 id；</li>
 *   <li>{@link RepeatingCrossbowItem} 读弹匣容量 / 单发 / 箭速 / 连发间隔 / 装填 / 耐久 / 附魔值 / 修复 id；</li>
 *   <li>{@code SpecialArrowEntity} / {@code BlastArrowExplosionCalculator} 读特殊箭与信号弹常量；</li>
 *   <li>{@link ModRangedGear} 读 id / 耐久 / 修复物品 id 来注册 23 件物品（箭镞坯已取消）。</li>
 * </ul>
 *
 * <h2>🔴 R8 口径（2026-12-31 用户批准，取代 R7；特殊箭保持 R7；不是 R4 / R5 / R6 旧值）</h2>
 * <ul>
 *   <li><b>复合弓</b>：拉满刻数 T / 满蓄力基础伤害 D / 箭速 V；基础伤害参数 B = D / V
 *       （{@code AbstractArrow#setBaseDamage}）；蓄力档位 = {@code clamp((x²+2x)/3)}，x = 已拉刻数 / T；
 *       拉满才暴击；暴击区间 D … D + floor(D/2) + 1（原版 {@code nextInt(D/2 + 2)} 随机口径）。</li>
 *   <li><b>连弩</b>：弹匣 N / 单发 D / 箭速 V / 连发间隔 I 刻 / 装填 R 刻；固定伤害不暴击，
 *       基础伤害参数同为 B = D / V；快充每级 −0.25 秒（−5 刻），下限 0。</li>
 *   <li><b>特殊箭（R7 数值，2026-12-31 追加视觉/区块调整）</b>：穿甲 +4.0（固定）；燃烧 10 秒；
 *       爆裂中心 10.0 / 半径 2.5 / 线性衰减 / 击退 ×0.5（爆炸追加可见粒子：大爆炸 + 烟 + 火焰 + 火星）；
 *       信号箭升空 24 格化作信号弹（箭所在区块 + 周围 8 个区块 = 3×3 区块全高度内发光 45 秒、不含射手；
 *       爆开为红色光效 + 舞台烟花火星 + 约 90 刻红色余辉），
 *       未达高度命中则轻微燃烧
 *       （生物 3 秒；命中方块周围 2 格内生物 2 秒）。以上均为 <b>暂定稿</b>。</li>
 * </ul>
 */
public final class RangedBalance {

    private RangedBalance() {
    }

    // ══════════════════════════════════════════════════════════════════
    //  复合弓（5）—— R8 数值
    // ══════════════════════════════════════════════════════════════════

    /**
     * 一档复合弓的全部数值。
     *
     * @param id              物品注册 id（路径，不含 {@code unit_operations:}）
     * @param fullDrawTicks   T：拉满刻数
     * @param arrowSpeed      V：满蓄力箭速
     * @param fullChargeDamage D：满蓄力基础伤害（非暴击下限）
     * @param durability      最大耐久
     * @param enchantmentValue 附魔值
     * @param repairItemId    修复材料完整物品 id（含命名空间）
     */
    public record BowSpec(String id, int fullDrawTicks, float arrowSpeed, int fullChargeDamage,
                          int durability, int enchantmentValue, String repairItemId) {

        /** 基础伤害参数 B = D / V（{@code setBaseDamage} 用；不取整）。 */
        public double baseDamage() {
            return fullChargeDamage / (double) arrowSpeed;
        }

        /** 暴击最大追加值 = floor(D/2) + 1（原版 {@code nextInt(D/2 + 2)} 的上界）。 */
        public int critBonusMax() {
            return fullChargeDamage / 2 + 1;
        }

        /** 暴击区间下限 = D。 */
        public int critMin() {
            return fullChargeDamage;
        }

        /** 暴击区间上限 = D + floor(D/2) + 1。 */
        public int critMax() {
            return fullChargeDamage + critBonusMax();
        }

        /** 暴击区间均值 = D + (floor(D/2)+1) / 2。 */
        public double critAverage() {
            return fullChargeDamage + critBonusMax() / 2.0;
        }

        /** 理想基础 DPS（每 T 刻一箭）= 20 / T × D。 */
        public double baseDps() {
            return RangedBalance.baseDps(fullDrawTicks, fullChargeDamage);
        }

        /** 平均暴击 DPS = 20 / T × 暴击均值。 */
        public double averageCritDps() {
            return RangedBalance.averageCritDps(fullDrawTicks, fullChargeDamage);
        }

        /**
         * Power V 时满蓄力基础下限 = ceil((D/V + 2.5) × V) = D + ceil(2.5 × V)。
         * <p>直接用 {@code D + ceil(2.5V)} 避免 {@code (D/V)*V} 的浮点误差（如碳纤维 4.4）。
         */
        public int powerVBaseDamage() {
            return fullChargeDamage + (int) Math.ceil(2.5 * arrowSpeed - 1.0E-6);
        }

        /** Power V 时满蓄力暴击上限 = 基础 + floor(基础/2) + 1。 */
        public int powerVCritMax() {
            int base = powerVBaseDamage();
            return base + base / 2 + 1;
        }

        /** 可发射的最低蓄力刻数（{@code powerForCharge >= 0.1} 的最小整刻）。 */
        public int minDrawTicksToShoot() {
            for (int ticks = 1; ticks <= fullDrawTicks; ticks++) {
                if (powerForCharge(ticks, fullDrawTicks) >= MIN_POWER_TO_SHOOT) {
                    return ticks;
                }
            }
            return fullDrawTicks;
        }

        /**
         * 模型 {@code unit_operations:pull} 达到阈值的首个整刻（如 0.65 / 0.9）。
         * <p>predicate 的 pull 值是“已拉刻数 / T”归一化进度，不是蓄力功率。
         */
        public int pullStageTicks(double normalizedThreshold) {
            for (int ticks = 1; ticks <= fullDrawTicks; ticks++) {
                if ((float) ticks / (float) fullDrawTicks >= (float) normalizedThreshold) {
                    return ticks;
                }
            }
            return fullDrawTicks;
        }
    }

    // ══════════════════════════════════════════════════════════════════
    //  连弩（5）—— R6 §6.2
    // ══════════════════════════════════════════════════════════════════

    /**
     * 一档连弩的全部数值。
     *
     * @param id               物品注册 id（路径）
     * @param magazineCapacity N：弹匣容量
     * @param singleShotDamage D：单发固定伤害（不暴击）
     * @param arrowSpeed       V：发射箭速
     * @param burstIntervalTicks I：连发间隔（刻）
     * @param reloadTicks      R：装填刻数（未计快充）
     * @param durability       最大耐久
     * @param enchantmentValue 附魔值
     * @param repairItemId     修复材料完整物品 id
     */
    public record CrossbowSpec(String id, int magazineCapacity, int singleShotDamage, float arrowSpeed,
                               int burstIntervalTicks, int reloadTicks, int durability,
                               int enchantmentValue, String repairItemId) {

        /** 基础伤害参数 B = D / V（{@code setBaseDamage} 用；不取整）。 */
        public double baseDamage() {
            return singleShotDamage / (double) arrowSpeed;
        }

        /** 倾泻窗口 W = (N − 1) × I 刻（首发到末发）。 */
        public int burstWindowTicks() {
            return (magazineCapacity - 1) * burstIntervalTicks;
        }

        /** 整匣倾泻总伤 = N × D。 */
        public int totalBurstDamage() {
            return magazineCapacity * singleShotDamage;
        }

        /** 整匣倾泻 DPS = 20 × N × D / ((N − 1) × I)。 */
        public double burstDps() {
            return RangedBalance.burstDps(magazineCapacity, singleShotDamage, burstIntervalTicks);
        }

        /** 持续循环刻数 = (N − 1) × I + R。 */
        public int sustainedCycleTicks() {
            return burstWindowTicks() + reloadTicks;
        }

        /** 持续 DPS（无快充）= 20 × N × D / ((N − 1) × I + R)。 */
        public double sustainedDps() {
            return RangedBalance.sustainedDps(magazineCapacity, singleShotDamage, burstIntervalTicks, reloadTicks);
        }

        /** 快充后装填刻数 = max(0, R − 5 × 等级)（每级 −0.25 秒 = −5 刻）。 */
        public int quickChargeReloadTicks(int quickChargeLevel) {
            return RangedBalance.quickChargeReloadTicks(reloadTicks, quickChargeLevel);
        }

        /** 快充后的持续 DPS（不改变连发间隔 I）。 */
        public double sustainedDpsWithQuickCharge(int quickChargeLevel) {
            int cycle = burstWindowTicks() + quickChargeReloadTicks(quickChargeLevel);
            if (cycle <= 0) {
                return 0.0;
            }
            return 20.0 * totalBurstDamage() / cycle;
        }

        /** 持续箭 / 秒（无快充）= 20 × N / ((N − 1) × I + R)。 */
        public double arrowsPerSecondSustained() {
            return RangedBalance.arrowsPerSecond(magazineCapacity, burstIntervalTicks, reloadTicks);
        }
    }

    // ── 五把复合弓（R8；顺序 = 创造栏：钢 → 碳纤维 → 不锈钢 → 钛 → 特种钢） ──
    /** 钢制复合弓（R8）：T16 / V3.7 / D15 / 耐久 1800 / 附魔 18 / 修钢锭。 */
    public static final BowSpec STEEL_BOW =
            new BowSpec("steel_compound_bow", 16, 3.7F, 15, 1800, 18, "unit_operations:steel_ingot");
    /** 碳纤维复合弓（R8）：T10 / V4.7 / D11 / 耐久 900 / 附魔 18 / 修碳纤维。 */
    public static final BowSpec CARBON_FIBER_BOW =
            new BowSpec("carbon_fiber_compound_bow", 10, 4.7F, 11, 900, 18, "unit_operations:carbon_fiber");
    /** 不锈钢复合弓（R8）：T16 / V3.9 / D17 / 耐久 2400 / 附魔 20 / 修不锈钢锭。 */
    public static final BowSpec STAINLESS_STEEL_BOW =
            new BowSpec("stainless_steel_compound_bow", 16, 3.9F, 17, 2400, 20,
                    "unit_operations:stainless_steel_ingot");
    /** 钛合金复合弓（R8）：T12 / V3.9 / D16 / 耐久 1700 / 附魔 20 / 修钛锭。 */
    public static final BowSpec TITANIUM_BOW =
            new BowSpec("titanium_compound_bow", 12, 3.9F, 16, 1700, 20, "unit_operations:titanium_ingot");
    /** 特种钢复合弓（R8）：T15 / V4.3 / D32 / 耐久 4400 / 附魔 22 / 修特种钢锭。 */
    public static final BowSpec SPECIAL_STEEL_BOW =
            new BowSpec("special_steel_compound_bow", 15, 4.3F, 32, 4400, 22,
                    "unit_operations:special_steel_ingot");

    /** 五把复合弓（创造栏顺序，也是 {@link #bow(String)} 的查找表）。 */
    public static final List<BowSpec> BOWS = List.of(
            STEEL_BOW, CARBON_FIBER_BOW, STAINLESS_STEEL_BOW, TITANIUM_BOW, SPECIAL_STEEL_BOW);

    // ── 五把连弩（R8：弹匣加大、以特种钢 20 发为基准、青铜增幅最小；顺序 = 创造栏：青铜 → 钢 → 不锈钢 → 钛 → 特种钢） ──
    /** 青铜连弩（R8）：8 发 / D8 / V3.1 / 间隔 8 刻 / 装填 24 刻 / 耐久 800 / 附魔 16 / 修青铜锭。 */
    public static final CrossbowSpec BRONZE_REPEATING_CROSSBOW =
            new CrossbowSpec("bronze_repeating_crossbow", 8, 8, 3.1F, 8, 24, 800, 16,
                    "unit_operations:bronze_ingot");
    /** 钢制连弩（R8）：12 发 / D11 / V3.4 / 间隔 6 刻 / 装填 24 刻 / 耐久 1600 / 附魔 18 / 修钢锭。 */
    public static final CrossbowSpec STEEL_REPEATING_CROSSBOW =
            new CrossbowSpec("steel_repeating_crossbow", 12, 11, 3.4F, 6, 24, 1600, 18,
                    "unit_operations:steel_ingot");
    /** 不锈钢连弩（R8）：15 发 / D12 / V3.5 / 间隔 6 刻 / 装填 28 刻 / 耐久 2200 / 附魔 20 / 修不锈钢锭。 */
    public static final CrossbowSpec STAINLESS_STEEL_REPEATING_CROSSBOW =
            new CrossbowSpec("stainless_steel_repeating_crossbow", 15, 12, 3.5F, 6, 28, 2200, 20,
                    "unit_operations:stainless_steel_ingot");
    /** 钛合金连弩（R8）：17 发 / D10 / V3.8 / 间隔 3 刻 / 装填 18 刻 / 耐久 1500 / 附魔 20 / 修钛锭。 */
    public static final CrossbowSpec TITANIUM_REPEATING_CROSSBOW =
            new CrossbowSpec("titanium_repeating_crossbow", 17, 10, 3.8F, 3, 18, 1500, 20,
                    "unit_operations:titanium_ingot");
    /** 特种钢连弩（R8）：20 发 / D18 / V4.2 / 间隔 4 刻 / 装填 28 刻 / 耐久 3600 / 附魔 22 / 修特种钢锭。 */
    public static final CrossbowSpec SPECIAL_STEEL_REPEATING_CROSSBOW =
            new CrossbowSpec("special_steel_repeating_crossbow", 20, 18, 4.2F, 4, 28, 3600, 22,
                    "unit_operations:special_steel_ingot");

    /** 五把连弩（创造栏顺序，也是 {@link #crossbow(String)} 的查找表）。 */
    public static final List<CrossbowSpec> CROSSBOWS = List.of(
            BRONZE_REPEATING_CROSSBOW, STEEL_REPEATING_CROSSBOW, STAINLESS_STEEL_REPEATING_CROSSBOW,
            TITANIUM_REPEATING_CROSSBOW, SPECIAL_STEEL_REPEATING_CROSSBOW);

    // ══════════════════════════════════════════════════════════════════
    //  特殊箭常量（R7 沿用至 R8 不变，暂定稿）
    // ══════════════════════════════════════════════════════════════════

    /** 穿甲箭追加伤害（R7）：固定 4.0 点（无视护甲 / 韧性 / 狼甲，不随 Power 放大，无击退）。 */
    public static final float ARMOR_PIERCING_BONUS_DAMAGE = 4.0F;
    /** 穿甲箭追加伤害的伤害类型 id（数据包 json 由数据同事建）。 */
    public static final String ARMOR_PIERCING_DAMAGE_TYPE_ID = "unit_operations:armor_piercing";

    /** 燃烧箭点燃秒数（R7：10 秒 = 200 刻）；只点燃生物，不点燃方块。 */
    public static final float INCENDIARY_BURN_SECONDS = 10.0F;

    /** 爆裂箭爆炸半径（R7：2.5 格）。 */
    public static final float BLAST_RADIUS = 2.5F;
    /** 爆裂箭爆心伤害（R7：10.0；线性衰减到 0，按 getSeenPercent 再折减）。 */
    public static final float BLAST_CENTER_DAMAGE = 10.0F;
    /** 爆裂箭击退倍率（半径内 ×0.5）。 */
    public static final float BLAST_KNOCKBACK_MULTIPLIER = 0.5F;

    // ── 爆裂箭爆炸的可见粒子（2026-12-31 用户要求“爆炸箭做一下爆炸的粒子效果”；纯视觉，不改伤害/半径/击退/音效） ──
    /** 爆裂箭爆炸：{@code ParticleTypes.EXPLOSION_EMITTER} 大爆炸贴图数量（1 个居爆心）。 */
    public static final int BLAST_EXPLOSION_EMITTERS = 1;
    /** 爆裂箭爆炸：{@code ParticleTypes.EXPLOSION} 爆炸贴图数量（散布在爆心周围约 0.9 格）。 */
    public static final int BLAST_EXPLOSION_SPRITES = 5;
    /** 爆裂箭爆炸：大烟 {@code ParticleTypes.LARGE_SMOKE} 数量。 */
    public static final int BLAST_LARGE_SMOKE_PARTICLES = 6;
    /** 爆裂箭爆炸：普通烟 {@code ParticleTypes.SMOKE} 数量（与大烟合计 34，约 2 格范围扩散）。 */
    public static final int BLAST_SMOKE_PARTICLES = 28;
    /** 爆裂箭爆炸：火焰 {@code ParticleTypes.FLAME} 数量。 */
    public static final int BLAST_FLAME_PARTICLES = 20;
    /** 爆裂箭爆炸：{@code ParticleTypes.CRIT} 火星数量。 */
    public static final int BLAST_SPARK_PARTICLES = 28;
    /** 爆裂箭爆炸：{@code ParticleTypes.FIREWORK} 火星数量（与 CRIT 合计 48 粒）。 */
    public static final int BLAST_FIREWORK_PARTICLES = 20;

    /**
     * 信号箭升空触发高度：相对“生成时 Y”（{@code baseY}）的高度差（格），达到即化作信号弹。
     * <p>2026-12-31 用户实机反馈“信号键的高度改为32吧”：16.0 → 32.0；
     * 随后用户再定“信号箭高度改为24格”：32.0 → <b>24.0</b>；其余触发条件（3×3 区块发光 / 45 秒 / 未达高度轻微燃烧）不变。
     */
    public static final double SIGNAL_FLARE_TRIGGER_HEIGHT = 24.0;
    /**
     * 信号弹发光范围（以区块为单位）：{@code 1} = 箭所在区块 + 周围 8 个区块 = <b>3×3 = 9 个区块</b>，
     * 全高度内所有存活生物（不含射手）发光。2026-12-31 用户要求“按区块来实现，点亮自身所在周围的 9 个区块的所有生物”，
     * 取代原“32 格半径”口径。
     */
    public static final int SIGNAL_FLARE_CHUNK_RADIUS = 1;
    /** 信号弹发光持续刻数（R7：45 秒 = 900 刻），等级 0，不含射手。 */
    public static final int SIGNAL_FLARE_GLOW_TICKS = 900;

    // ── 信号弹爆开的红色光效（2026-12-31 用户反馈“爆炸用红光，时间长一点”；暂定参数） ──
    /** 爆开红尘粒主色 R（DustParticleOptions 的 RGB，红为主）。 */
    public static final float SIGNAL_FLARE_RED_R = 1.0F;
    /** 爆开红尘粒主色 G。 */
    public static final float SIGNAL_FLARE_RED_G = 0.12F;
    /** 爆开红尘粒主色 B。 */
    public static final float SIGNAL_FLARE_RED_B = 0.08F;
    /** 爆点红色尘粒大爆发数量（2026-12-31 用户要求“范围减半但更密”：320 → 480）。 */
    public static final int SIGNAL_FLARE_BURST_PARTICLES = 480;
    /** 爆点红色尘粒尺寸（保持 4.0）。 */
    public static final float SIGNAL_FLARE_BURST_SCALE = 4.0F;
    /** 爆点主尘粒散布半径（格；2026-12-31 用户要求“范围调小一半”：1.5 → 0.75）。 */
    public static final float SIGNAL_FLARE_BURST_SPREAD = 0.75F;
    /** 爆点主尘粒初速（范围减半：0.14 → 0.07）。 */
    public static final float SIGNAL_FLARE_BURST_SPEED = 0.07F;
    /** 外圈橙红扩散尘粒数量（更密：260 → 390）。 */
    public static final int SIGNAL_FLARE_OUTER_PARTICLES = 390;
    /** 外圈尘粒尺寸（保持 2.8）。 */
    public static final float SIGNAL_FLARE_OUTER_SCALE = 2.8F;
    /** 外圈尘粒散布半径（格；范围减半：3.2 → 1.6）。 */
    public static final float SIGNAL_FLARE_OUTER_SPREAD = 1.6F;
    /** 外圈尘粒初速（范围减半：0.09 → 0.045）。 */
    public static final float SIGNAL_FLARE_OUTER_SPEED = 0.045F;
    /** 舞台烟花火星（{@code ParticleTypes.FIREWORK}）数量（更密：48 → 72）。 */
    public static final int SIGNAL_FLARE_FIREWORK_PARTICLES = 72;
    /** 舞台烟花火星散布半径（格；范围减半：1.8 → 0.9）。 */
    public static final float SIGNAL_FLARE_FIREWORK_SPREAD = 0.9F;
    /** 舞台烟花火星初速（范围减半：0.12 → 0.06）。 */
    public static final float SIGNAL_FLARE_FIREWORK_SPEED = 0.06F;
    /** 白色 {@code END_ROD} 粒数（更密：32 → 48）。 */
    public static final int SIGNAL_FLARE_ROD_PARTICLES = 48;
    /** 白色 {@code END_ROD} 散布半径（格；范围减半：1.0 → 0.5）。 */
    public static final float SIGNAL_FLARE_ROD_SPREAD = 0.5F;
    /** 白色 {@code END_ROD} 初速（范围减半：0.10 → 0.05）。 */
    public static final float SIGNAL_FLARE_ROD_SPEED = 0.05F;
    /** 红色余辉持续刻数（2026-12-31 提升：60 → 90 刻 = 4.5 秒）。 */
    public static final int SIGNAL_FLARE_AFTERGLOW_TICKS = 90;
    /** 红色余辉脉冲间隔（每 6 刻一次，90 / 6 = 15 次）。 */
    public static final int SIGNAL_FLARE_AFTERGLOW_INTERVAL = 6;
    /** 每次余辉脉冲的红色尘粒基准数量（更密：100 → 160）。 */
    public static final int SIGNAL_FLARE_AFTERGLOW_PARTICLES = 160;
    /** 余辉球壳起始半径（格，逐脉冲外扩；范围减半：3.2 → 1.6）。 */
    public static final double SIGNAL_FLARE_AFTERGLOW_START_RADIUS = 1.6;
    /** 每次余辉脉冲球壳外扩量（格；范围减半：0.6 → 0.3）。 */
    public static final double SIGNAL_FLARE_AFTERGLOW_EXPAND = 0.3;
    /** 余辉尘粒尺寸（DustParticleOptions scale；保持 3.0）。 */
    public static final float SIGNAL_FLARE_AFTERGLOW_SCALE = 3.0F;
    /** 信号箭未升空、命中生物时的点燃秒数（3 秒 = 60 刻）。 */
    public static final float SIGNAL_BURN_SECONDS = 3.0F;
    /** 信号箭未升空、命中方块时波及生物的半径（格）。 */
    public static final double SIGNAL_BURN_RADIUS = 2.0;
    /** 信号箭未升空、命中方块时波及生物的点燃秒数（2 秒 = 40 刻）。 */
    public static final float SIGNAL_BURN_SECONDS_AREA = 2.0F;

    // ══════════════════════════════════════════════════════════════════
    //  纯函数（离线索 / 游戏逻辑共用同一套算式）
    // ══════════════════════════════════════════════════════════════════

    /** 可发射的最低蓄力功率（原版 {@code f >= 0.1} 门槛）。 */
    public static final float MIN_POWER_TO_SHOOT = 0.1F;
    /** 模型第一档拉弓阈值（归一化进度 0.65，同原版）。 */
    public static final double PULL_STAGE_1 = 0.65;
    /** 模型满拉弓阈值（归一化进度 0.9，同原版）。 */
    public static final double PULL_STAGE_2 = 0.9;

    /**
     * 蓄力功率：{@code clamp((x² + 2x) / 3)}，x = 已拉刻数 / 档位拉满刻数 T。
     * <p>与 {@code BowItem#getPowerForTime} 同式，只把写死的 20 换成档位 T。
     */
    public static float powerForCharge(int chargeTicks, int fullDrawTicks) {
        if (chargeTicks <= 0 || fullDrawTicks <= 0) {
            return 0.0F;
        }
        float x = (float) chargeTicks / (float) fullDrawTicks;
        float power = (x * x + x * 2.0F) / 3.0F;
        return power > 1.0F ? 1.0F : power;
    }

    /** 暴击区间下限 = D（满蓄力、非暴击基础）。 */
    public static int critMinDamage(int baseDamage) {
        return baseDamage;
    }

    /** 暴击区间上限 = D + floor(D/2) + 1。 */
    public static int critMaxDamage(int baseDamage) {
        return baseDamage + baseDamage / 2 + 1;
    }

    /** 暴击区间均值 = D + (floor(D/2)+1) / 2。 */
    public static double critAverageDamage(int baseDamage) {
        return baseDamage + (baseDamage / 2 + 1) / 2.0;
    }

    /** 理想基础 DPS = 20 / T × D。 */
    public static double baseDps(int fullDrawTicks, int baseDamage) {
        if (fullDrawTicks <= 0) {
            return 0.0;
        }
        return 20.0 * baseDamage / fullDrawTicks;
    }

    /** 平均暴击 DPS = 20 / T × 暴击均值。 */
    public static double averageCritDps(int fullDrawTicks, int baseDamage) {
        if (fullDrawTicks <= 0) {
            return 0.0;
        }
        return 20.0 * critAverageDamage(baseDamage) / fullDrawTicks;
    }

    /** 快充后装填刻数 = max(0, R − 5 × 等级)（原版每级 −0.25 秒）。 */
    public static int quickChargeReloadTicks(int baseReloadTicks, int quickChargeLevel) {
        return Math.max(0, baseReloadTicks - 5 * Math.max(0, quickChargeLevel));
    }

    /** 整匣倾泻 DPS = 20 × N × D / ((N − 1) × I)。 */
    public static double burstDps(int magazineCapacity, int singleShotDamage, int burstIntervalTicks) {
        int window = (magazineCapacity - 1) * burstIntervalTicks;
        if (window <= 0) {
            return 0.0;
        }
        return 20.0 * magazineCapacity * singleShotDamage / window;
    }

    /** 持续 DPS = 20 × N × D / ((N − 1) × I + R)。 */
    public static double sustainedDps(int magazineCapacity, int singleShotDamage, int burstIntervalTicks,
                                      int reloadTicks) {
        int cycle = (magazineCapacity - 1) * burstIntervalTicks + reloadTicks;
        if (cycle <= 0) {
            return 0.0;
        }
        return 20.0 * magazineCapacity * singleShotDamage / cycle;
    }

    /** 持续箭 / 秒 = 20 × N / ((N − 1) × I + R)。 */
    public static double arrowsPerSecond(int magazineCapacity, int burstIntervalTicks, int reloadTicks) {
        int cycle = (magazineCapacity - 1) * burstIntervalTicks + reloadTicks;
        if (cycle <= 0) {
            return 0.0;
        }
        return 20.0 * magazineCapacity / cycle;
    }

    /**
     * 爆裂箭在距离 dist 处的基础伤害（未计 {@code getSeenPercent} 遮挡折减）：
     * R7：{@code 10.0 × clamp(1 − dist / 2.5, 0, 1)}。0 → 10、0.5 → 8、1 → 6、1.5 → 4、2 → 2、≥2.5 → 0。
     */
    public static double blastDamageAt(double distance) {
        if (distance < 0.0 || distance >= BLAST_RADIUS) {
            return distance < 0.0 ? BLAST_CENTER_DAMAGE : 0.0;
        }
        return BLAST_CENTER_DAMAGE * (1.0 - distance / BLAST_RADIUS);
    }

    /** 爆裂箭伤害含遮挡折减：{@code blastDamageAt(dist) × seenPercent}（seen 夹到 [0,1]）。 */
    public static double blastDamageAt(double distance, double seenPercent) {
        double seen = Math.max(0.0, Math.min(1.0, seenPercent));
        return blastDamageAt(distance) * seen;
    }

    /** 爆裂箭击退倍率：距爆心 &lt; 半径时 0.5，其余 0。 */
    public static double blastKnockbackAt(double distance) {
        return distance >= 0.0 && distance < BLAST_RADIUS ? BLAST_KNOCKBACK_MULTIPLIER : 0.0;
    }

    /** 信号箭是否达到升空触发高度：{@code currentY >= baseY + 24.0}（RangedBalance.SIGNAL_FLARE_TRIGGER_HEIGHT）。 */
    public static boolean signalFlareTriggered(double baseY, double currentY) {
        return currentY >= baseY + SIGNAL_FLARE_TRIGGER_HEIGHT;
    }

    /**
     * 信号弹区块范围判定：目标区块 (targetChunkX, targetChunkZ) 是否在以
     * (centerChunkX, centerChunkZ) 为中心的 (2×{@link #SIGNAL_FLARE_CHUNK_RADIUS}+1)² 区块内。
     * <p>半径 1 ⇒ |dx| ≤ 1 且 |dz| ≤ 1 ⇒ 3×3 = 9 个区块（含中心区块）。纯整数运算，零 MC 依赖。
     */
    public static boolean inSignalFlareChunkRange(int centerChunkX, int centerChunkZ,
                                                  int targetChunkX, int targetChunkZ) {
        return Math.abs(targetChunkX - centerChunkX) <= SIGNAL_FLARE_CHUNK_RADIUS
                && Math.abs(targetChunkZ - centerChunkZ) <= SIGNAL_FLARE_CHUNK_RADIUS;
    }

    /** 是否在信号箭命中方块后的轻微燃烧半径内（2.0 格）。 */
    public static boolean inSignalBurnRadius(double distance) {
        return distance >= 0.0 && distance <= SIGNAL_BURN_RADIUS;
    }

    /** 信号箭命中生物时点燃刻数（3 秒 = 60 刻）。 */
    public static int signalBurnTicks() {
        return (int) (SIGNAL_BURN_SECONDS * 20.0F);
    }

    /** 信号箭命中方块时波及生物的点燃刻数（2 秒 = 40 刻）。 */
    public static int signalBurnAreaTicks() {
        return (int) (SIGNAL_BURN_SECONDS_AREA * 20.0F);
    }

    /** 信号弹发光刻数（R7：45 秒 = 900 刻）。 */
    public static int signalFlareGlowTicks() {
        return SIGNAL_FLARE_GLOW_TICKS;
    }

    /** 红色余辉脉冲次数 = {@code SIGNAL_FLARE_AFTERGLOW_TICKS / SIGNAL_FLARE_AFTERGLOW_INTERVAL}（90 / 6 = 15）。 */
    public static int signalFlareAfterglowPulses() {
        return SIGNAL_FLARE_AFTERGLOW_TICKS / SIGNAL_FLARE_AFTERGLOW_INTERVAL;
    }

    // ── 按 id 查表（GEAR 注册 / 自测 / 文档共用） ──
    /** 按物品路径 id 查复合弓数值；未知 id 抛 {@link IllegalArgumentException}。 */
    public static BowSpec bow(String id) {
        for (BowSpec spec : BOWS) {
            if (spec.id().equals(id)) {
                return spec;
            }
        }
        throw new IllegalArgumentException("未知复合弓 id: " + id);
    }

    /** 按物品路径 id 查连弩数值；未知 id 抛 {@link IllegalArgumentException}。 */
    public static CrossbowSpec crossbow(String id) {
        for (CrossbowSpec spec : CROSSBOWS) {
            if (spec.id().equals(id)) {
                return spec;
            }
        }
        throw new IllegalArgumentException("未知连弩 id: " + id);
    }
}
