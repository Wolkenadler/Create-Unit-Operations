/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>储能电池九档阶梯的数值真值表</b>（{@code 预览/储能电池-20261229/设计.md} §2，2026-12-29 终稿；
 * 全档超创想附加蓄能块 CA 2,000,000 FE / 5,000 FE/t / 100%）。
 *
 * <h2>🔴 纯类，零 Minecraft import</h2>
 * 档位表是离线自测（{@code UnitOperationsSelfTest} 第 169 组）与方块 / BE / 能力共用的
 * <b>唯一真值点</b>：容量、最大充放都只在这里写一次。
 * 后续波次的材料链、配方、研究节点只按 {@link #id()} 反查，不要再抄一份数字。
 *
 * <h2>🔴 全档超 CA 的强度阶梯（用户终稿：从 T0 起就要比 CA 蓄能块厉害）</h2>
 * 对照 CA 2,000,000 FE / 5,000 FE/t：T0 即 2.048× 容量 / 1.64× 功率，每档 2× 上移；
 * 全部可充（干电池不再是方块），满充满放 1:1 无损耗：
 * <ul>
 *   <li>T0 铅酸蓄电池（Pb–PbO₂） 4,096,000 / 8,192 / 8,192（2.05× 容量 / 1.64× 功率 CA）；</li>
 *   <li>T1 镍氢电池（NiMH） 8,192,000 / 16,384 / 16,384（4.1× / 3.28× CA）；</li>
 *   <li>T2 钠离子电池（Na-ion） 16,384,000 / 32,768 / 32,768（8.19× / 6.55× CA）；</li>
 *   <li>T3 钴酸锂电池（LCO 18650） 32,768,000 / 65,536 / 65,536（16.38× / 13.11× CA）；</li>
 *   <li>T4 磷酸铁锂刀片电池（LFP） 65,536,000 / 131,072 / 131,072（32.77× / 26.21× CA）；</li>
 *   <li>T5 三元锂电池（NCM811） 131,072,000 / 262,144 / 262,144（65.54× / 52.43× CA）；</li>
 *   <li>T6 固态电池（LATP） 262,144,000 / 524,288 / 524,288（131.07× / 104.86× CA）；</li>
 *   <li>T7 锂硫电池（Li–S） 524,288,000 / 1,048,576 / 1,048,576（262.14× / 209.72× CA，容量之王）；</li>
 *   <li>T8 超级电容器（EDLC） 524,288,000 / 充 1,048,576 / 放 4,194,304（同 T7 容量、充电同级、放电 4× T7；充 209.72× / 放 838.86× CA，放 = 4× 充，功率之王）。</li>
 * </ul>
 * 单块 int 安全：最大容量 524,288,000、最大速率 4,194,304 均在 int 内（&lt; 2^31−1）；
 * <b>合并结构的池容量 / 速率 / 存量 / 份额全部用 long</b>（2026-12-30 long 化）：
 * 2×2×2 或 3×3 起 T7/T8 容量 = 524,288,000 × N 会越过 {@link Integer#MAX_VALUE}
 * （如 8 块 = 4,194,304,000），结构管理 / storage / 物品组件 / NBT 一律 long。
 *
 * <h2>🔴 为什么没有效率分数（满充满放 1:1）</h2>
 * 用户口径：「往返蓄电去掉吧，就是可以满充满放」。旧版的 {@code effNum/effDen}
 * （充电端折损）已<b>整体移除</b>：充多少存多少、放多少出多少，
 * {@code BatteryEnergyStorage.receiveEnergy} 与 {@code extractEnergy} 都是无损 1:1。
 *
 * <h2>🔴 干电池（dry_battery）不在这里</h2>
 * 终稿：干电池不再是方块 / 不占电池档位 / 没有 {@code depleted} 态，降级为普通物品
 * （{@code ModBatteryMaterials} 注册、{@code item.unit_operations.dry_battery}），
 * 作为低级配方原料使用。9 档电池全部可充，合成产出即空电（0 FE、不带组件）。
 */
public enum BatteryTier {

    /** T0 铅酸蓄电池（Pb–PbO₂；便宜起步但已超 CA：2.05× 容量 / 1.64× 功率）。 */
    LEAD_ACID_BATTERY("lead_acid_battery", "Pb", 4_096_000, 8_192, 8_192),
    /** T1 镍氢电池（NiMH；储氢合金 + 碱性电解液）。 */
    NIMH_BATTERY("nimh_battery", "NiMH", 8_192_000, 16_384, 16_384),
    /** T2 钠离子电池（Na-ion；无锂无钴）。 */
    SODIUM_ION_BATTERY("sodium_ion_battery", "Na", 16_384_000, 32_768, 32_768),
    /** T3 钴酸锂电池（LCO 18650；蓝钢壳圆柱）。 */
    LCO_18650_BATTERY("lco_18650_battery", "LCO", 32_768_000, 65_536, 65_536),
    /** T4 磷酸铁锂刀片电池（LFP；CTP 无模组）。 */
    LFP_BLADE_BATTERY("lfp_blade_battery", "LFP", 65_536_000, 131_072, 131_072),
    /** T5 三元锂电池（NCM811 + 硅碳负极）。 */
    NCM_4680_BATTERY("ncm_4680_battery", "NCM", 131_072_000, 262_144, 262_144),
    /** T6 固态电池（LATP 陶瓷固态电解质）。 */
    SOLID_STATE_BATTERY("solid_state_battery", "SS", 262_144_000, 524_288, 524_288),
    /** T7 锂硫电池（Li–S；硫碳正极 + 锂箔负极；容量之王）。 */
    LI_S_BATTERY("li_s_battery", "LiS", 524_288_000, 1_048_576, 1_048_576),
    /** T8 超级电容器（EDLC；功率之王：充 1,048,576 = T7 同级 / 放 4,194,304 = 4× 充 = 4× T7 放电）。 */
    SUPERCAPACITOR("supercapacitor", "SC", 524_288_000, 1_048_576, 4_194_304);

    private final String id;
    private final String mark;
    private final int capacity;
    private final int maxIn;
    private final int maxOut;

    BatteryTier(String id, String mark, int capacity, int maxIn, int maxOut) {
        this.id = id;
        this.mark = mark;
        this.capacity = capacity;
        this.maxIn = maxIn;
        this.maxOut = maxOut;
    }

    /** 注册 id（方块 / 物品 / 贴图前缀同名，如 {@code lead_acid_battery}）。 */
    public String id() {
        return id;
    }

    /** 侧面短标（{@code Pb / NiMH / Na / LCO / LFP / NCM / SS / LiS / SC}；贴图生成器与自测共用）。 */
    public String mark() {
        return mark;
    }

    /**
     * 贴图前缀（与 {@code 工具/gen_battery_assets.py} TIERS.short 及预览脚本一致）：
     * 多数为 id 去掉 {@code _battery}，超级电容器例外为 {@code supercap}。
     * 供客户端 BER 拼贴图路径 {@code battery_<short>_<face>_m00.png}（合并结构顶面中央凸起），
     * 不改变 {@link #id()} / 构造函数 / 数值。
     *
     * @return 贴图前缀（如 {@code lead_acid} / {@code supercap}）
     */
    public String textureShort() {
        return switch (this) {
            case LEAD_ACID_BATTERY -> "lead_acid";
            case NIMH_BATTERY -> "nimh";
            case SODIUM_ION_BATTERY -> "sodium_ion";
            case LCO_18650_BATTERY -> "lco_18650";
            case LFP_BLADE_BATTERY -> "lfp_blade";
            case NCM_4680_BATTERY -> "ncm_4680";
            case SOLID_STATE_BATTERY -> "solid_state";
            case LI_S_BATTERY -> "li_s";
            case SUPERCAPACITOR -> "supercap";
        };
    }

    /** 单块容量（FE）。 */
    public int capacity() {
        return capacity;
    }

    /** 最大充入（FE/t）；9 档全部可充（> 0）。 */
    public int maxIn() {
        return maxIn;
    }

    /** 最大放出（FE/t）。 */
    public int maxOut() {
        return maxOut;
    }

    /** 是否可充：9 档电池全部可充（干电池已移出方块表）。充放 1:1 无损耗，无效率分数。 */
    public boolean chargeable() {
        return maxIn > 0;
    }

    /**
     * 按注册 id 反查档位（后续配方 / 研究节点 / JEI 用）。
     *
     * @param id 方块 id（如 {@code lead_acid_battery}）
     * @return 对应档位；未知 id 返回 {@code null}
     */
    public static BatteryTier byId(String id) {
        if (id == null) {
            return null;
        }
        for (BatteryTier tier : values()) {
            if (tier.id.equals(id)) {
                return tier;
            }
        }
        return null;
    }

    /**
     * 把任意来源的电量值夹到本档 {@code [0, capacity]}（组件 / 存档 / 命令越界兜底）。
     *
     * @param value 原始 FE（可为负 / 超过容量）
     * @return 夹取后的存量
     */
    public int clampCharge(int value) {
        return Math.max(0, Math.min(capacity, value));
    }

    /**
     * long 版夹取（合并结构 / 组件的 long 电量越界兜底）：夹到本档 {@code [0, capacity]}。
     *
     * @param value 原始 FE（可为负 / 超过容量）
     * @return 夹取后的存量（long）
     */
    public long clampCharge(long value) {
        return Math.max(0L, Math.min((long) capacity, value));
    }
}
