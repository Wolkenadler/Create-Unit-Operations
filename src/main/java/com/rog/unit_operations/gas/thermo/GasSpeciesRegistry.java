/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.thermo;

import java.util.List;

/**
 * <b>气体种类的唯一名单</b> —— 纯类、零 {@code net.minecraft} import。
 *
 * <h2>🔴 它收掉的是哪三本账</h2>
 * 重构前「哪些算我们的气」至少有三份：
 * <ol>
 *   <li>{@code GasSeparation.SELECTABLE_GAS_IDS}（分离器滑块）；</li>
 *   <li>{@code ModFluids.isOneOfOurGases}（管网收不收这份流体）；</li>
 *   <li>{@code GasChamberBlockEntity.GAS_FLUID_PATHS}（收集室自己的一份硬编码）。</li>
 * </ol>
 * 新增第 5 种气要改三处 Java + 数据包 + lang，漏一处就是「气体走到某格凭空消失」。
 * ⇒ 从本波起，<b>凡是问「这是不是我们的气 / 是不是空气组分 / 分压取多少」，
 * 只能读本类</b>；边界层只负责把 {@code FluidStack} 的 id 转成这里的字符串。
 *
 * <h2>🔴 空气组成为什么是 780 / 210 / 9 / 1</h2>
 * 干燥空气体积分数：N₂ 78.084%、O₂ 20.946%、Ar 0.934%、CO₂ 0.042%。
 * 按千分比取整并保证和恒 1000 ⇒ 780 + 210 + 9 + 1 = 1000。
 * 这点舍入对玩法无影响，但**必须在静态块里自检**，否则以后手改一个数就会让
 * 「大气平衡」悄悄偏掉。
 *
 * @see GasSpecies 单种气体的物理常数
 * @see GasUnits#compositionPermille(int[]) 成分千分比的唯一算法
 */
public final class GasSpeciesRegistry {

    private GasSpeciesRegistry() {
    }

    /** 氯气 —— 氯碱工业的阳极产物。 */
    public static final GasSpecies CHLORINE = new GasSpecies(
            "unit_operations:chlorine", "氯气", "Chlorine",
            70.906, 3.214, 0x87915D, false, 0);

    /** 氢气 —— 电解的阴极产物。 */
    public static final GasSpecies HYDROGEN = new GasSpecies(
            "unit_operations:hydrogen", "氢气", "Hydrogen",
            2.016, 0.0899, 0xBAC3C4, false, 0);

    /** 氧气 —— 电解水阳极产物，也是空气组分。 */
    public static final GasSpecies OXYGEN = new GasSpecies(
            "unit_operations:oxygen", "氧气", "Oxygen",
            31.998, 1.429, 0x919BAB, true, 210);

    /** 氮气 —— 空气主组分；首版没有工艺用途，但倒灌污染需要它。 */
    public static final GasSpecies NITROGEN = new GasSpecies(
            "unit_operations:nitrogen", "氮气", "Nitrogen",
            28.014, 1.251, 0xB8C4D0, true, 780);

    /** 氩气 —— 空气组分；首版只用于大气组成。 */
    public static final GasSpecies ARGON = new GasSpecies(
            "unit_operations:argon", "氩气", "Argon",
            39.948, 1.784, 0xB69CFF, true, 9);

    /** 二氧化碳 —— 空气组分；首版只用于大气组成。 */
    public static final GasSpecies CARBON_DIOXIDE = new GasSpecies(
            "unit_operations:carbon_dioxide", "二氧化碳", "Carbon Dioxide",
            44.009, 1.977, 0x9A9A9A, true, 1);

    /** 二氧化硫 —— 硫粉 + 氧；硫酸桥（SO₂ → SO₃）的中间气。 */
    public static final GasSpecies SULFUR_DIOXIDE = new GasSpecies(
            "unit_operations:sulfur_dioxide", "二氧化硫", "Sulfur Dioxide",
            64.066, 2.860, 0xD6D0A8, false, 0);

    /** 三氧化硫 —— SO₂ + 氧（接触法）；遇水成硫酸。 */
    public static final GasSpecies SULFUR_TRIOXIDE = new GasSpecies(
            "unit_operations:sulfur_trioxide", "三氧化硫", "Sulfur Trioxide",
            80.066, 3.574, 0xD6D6D6, false, 0);

    /**
     * 氨 —— 合成氨塔（N₂ + 3H₂）的产品；氨氧化 → NO → 硝酸线的起点。
     * 颜色取气体线设计 20261226 的建议色 0x9FD0B8（淡青绿）。
     */
    public static final GasSpecies AMMONIA = new GasSpecies(
            "unit_operations:ammonia", "氨", "Ammonia",
            17.031, 0.769, 0x9FD0B8, false, 0);

    // ── 2026-12-26 · 气体线第二批：9 种新气体（追加在末尾，旧下标 0..8 不动）──
    //   颜色取 预览/气体线-20261226/design_data.py 的 SPECIES.color；
    //   均非空气组分（airPermille = 0）；都不进分离器 9 档（滑块清单不动），
    //   但都是注册物种 ⇒ ModFluids.isOneOfOurGases 的 GasSpeciesRegistry.isKnown 分支认它们。

    /** 一氧化碳 —— 蒸汽重整炉（煤气化 / 部分氧化）产物；羰基法 / 合成气。 */
    public static final GasSpecies CARBON_MONOXIDE = new GasSpecies(
            "unit_operations:carbon_monoxide", "一氧化碳", "Carbon Monoxide",
            28.010, 1.250, 0xD0B48C, false, 0);

    /** 水蒸气 —— 蒸汽重整炉汽化产物；煤气化 / 水煤气变换的反应气。 */
    public static final GasSpecies STEAM = new GasSpecies(
            "unit_operations:steam", "水蒸气", "Steam",
            18.015, 0.804, 0xE2E8EE, false, 0);

    /** 一氧化氮 —— 氨氧化（NH₃ + O₂）产物；NO + O₂ → NO₂。 */
    public static final GasSpecies NITRIC_OXIDE = new GasSpecies(
            "unit_operations:nitric_oxide", "一氧化氮", "Nitric Oxide",
            30.006, 1.340, 0xB7B0D6, false, 0);

    /** 二氧化氮 —— NO + O₂ 产物；NO₂ + 水 → 硝酸 + NO。 */
    public static final GasSpecies NITROGEN_DIOXIDE = new GasSpecies(
            "unit_operations:nitrogen_dioxide", "二氧化氮", "Nitrogen Dioxide",
            46.006, 2.050, 0xC8703E, false, 0);

    /** 氯化氢 —— H₂ + Cl₂ 合成 / CVD 尾气回收；Si + 3HCl → 三氯氢硅。 */
    public static final GasSpecies HYDROGEN_CHLORIDE = new GasSpecies(
            "unit_operations:hydrogen_chloride", "氯化氢", "Hydrogen Chloride",
            36.461, 1.639, 0xD6CFA0, false, 0);

    /** 三氯氢硅 —— Si + 3HCl 产物；西门子法 CVD / 制硅烷。 */
    public static final GasSpecies TRICHLOROSILANE = new GasSpecies(
            "unit_operations:trichlorosilane", "三氯氢硅", "Trichlorosilane",
            135.450, 6.043, 0xC4A6C9, false, 0);

    /** 硅烷 —— SiHCl₃ + 3H₂ 产物；CVD 热分解 / SiO₂ / Si₃N₄ 薄膜。 */
    public static final GasSpecies SILANE = new GasSpecies(
            "unit_operations:silane", "硅烷", "Silane",
            32.117, 1.434, 0x7FC4C8, false, 0);

    /** 臭氧 —— 臭氧发生器（O₂ 高压放电）产物；去胶强化 / SO₂ → SO₃。 */
    public static final GasSpecies OZONE = new GasSpecies(
            "unit_operations:ozone", "臭氧", "Ozone",
            47.997, 2.144, 0x6FA8E0, false, 0);

    /** 硫化氢 —— 硫粉 + H₂ 产物；克劳斯法（H₂S + SO₂ → 硫粉）。 */
    public static final GasSpecies HYDROGEN_SULFIDE = new GasSpecies(
            "unit_operations:hydrogen_sulfide", "硫化氢", "Hydrogen Sulfide",
            34.081, 1.539, 0xC7C08A, false, 0);

    /**
     * <b>注册顺序</b> —— 数组下标就是求解器里的物种编号。
     * <p>🔴 只许追加、不许重排：存档里的成分数组按这个下标写。
     */
    private static final List<GasSpecies> SPECIES = List.of(
            CHLORINE, HYDROGEN, OXYGEN, NITROGEN, ARGON, CARBON_DIOXIDE,
            // 2026-11-22 · 30-A：硫酸桥两种含硫气体（追加在末尾，旧下标不动）。
            SULFUR_DIOXIDE, SULFUR_TRIOXIDE,
            // 2026-12-26 · 气体线第一批：氨（追加在末尾，旧下标不动）。
            AMMONIA,
            // 2026-12-26 · 气体线第二批：9 种新气体（追加在末尾，旧下标不动）。
            CARBON_MONOXIDE, STEAM, NITRIC_OXIDE, NITROGEN_DIOXIDE,
            HYDROGEN_CHLORIDE, TRICHLOROSILANE, SILANE, OZONE, HYDROGEN_SULFIDE);

    /** 物种数（求解器数组长度）。 */
    public static final int COUNT = SPECIES.size();

    public static final int CHLORINE_INDEX = 0;
    public static final int HYDROGEN_INDEX = 1;
    public static final int OXYGEN_INDEX = 2;
    public static final int NITROGEN_INDEX = 3;
    public static final int ARGON_INDEX = 4;
    public static final int CARBON_DIOXIDE_INDEX = 5;
    public static final int SULFUR_DIOXIDE_INDEX = 6;
    public static final int SULFUR_TRIOXIDE_INDEX = 7;
    public static final int AMMONIA_INDEX = 8;
    // 2026-12-26 · 气体线第二批：9 种新气体下标 9..17（只追加，旧下标不动）。
    public static final int CARBON_MONOXIDE_INDEX = 9;
    public static final int STEAM_INDEX = 10;
    public static final int NITRIC_OXIDE_INDEX = 11;
    public static final int NITROGEN_DIOXIDE_INDEX = 12;
    public static final int HYDROGEN_CHLORIDE_INDEX = 13;
    public static final int TRICHLOROSILANE_INDEX = 14;
    public static final int SILANE_INDEX = 15;
    public static final int OZONE_INDEX = 16;
    public static final int HYDROGEN_SULFIDE_INDEX = 17;

    static {
        // 唯一性 + 空气组成和恒 1000 —— 两条件任一破坏都在类加载时炸。
        boolean[] seen = new boolean[COUNT];
        int airSum = 0;
        for (GasSpecies species : SPECIES) {
            int index = indexOf(species.id());
            if (index < 0 || seen[index]) {
                throw new IllegalStateException("气体 id 重复或查不到：" + species.id());
            }
            seen[index] = true;
            airSum += species.airPermille();
        }
        if (airSum != 1000) {
            throw new IllegalStateException("干燥空气千分比之和必须 = 1000，实际 " + airSum);
        }
        for (int i = 0; i < COUNT; i++) {
            if (SPECIES.get(i) != byIndex(i)) {
                throw new IllegalStateException("注册表下标与顺序不一致：" + i);
            }
        }
    }

    /** 物种数。 */
    public static int count() {
        return COUNT;
    }

    /**
     * 按命名空间 id 查下标。
     *
     * @param id 如 {@code unit_operations:chlorine}
     * @return 0..{@link #COUNT}-1；不认识 ⇒ {@code -1}
     */
    public static int indexOf(String id) {
        if (id == null) {
            return -1;
        }
        for (int i = 0; i < SPECIES.size(); i++) {
            if (SPECIES.get(i).id().equals(id)) {
                return i;
            }
        }
        return -1;
    }

    /**
     * 按注册顺序取物种。
     *
     * @throws IndexOutOfBoundsException 下标越界
     */
    public static GasSpecies byIndex(int index) {
        return SPECIES.get(index);
    }

    /** 是不是我们认识的气体。 */
    public static boolean isKnown(String id) {
        return indexOf(id) >= 0;
    }

    /**
     * 干燥空气的组成 —— 按注册顺序的千分比数组（和恒 1000）。
     * <p>返回副本，调用方改不到注册表。
     */
    public static int[] airPermille() {
        int[] out = new int[COUNT];
        for (int i = 0; i < COUNT; i++) {
            out[i] = SPECIES.get(i).airPermille();
        }
        return out;
    }

    /** 分离器 UI 里"混合气"那一档的 id（不是物种；它是流体层面的容器）。 */
    public static final String MIXED_GAS_ID = "unit_operations:mixed_gas";

    /**
     * 分离器可选的<b>物种</b>下标 —— 2026-12-26 气体线第一批扩到 8 个物种
     * （氮 / 氩 / 二氧化碳 从纸面物种管网化，追加进分离器档位）。
     * <p>🔴 分离器滑块必须读 {@link #selectableIds()}（含混合气容器），不许再自己写
     * 一份 {@code SELECTABLE_GAS_IDS}。
     */
    public static int[] selectableIndices() {
        return new int[]{CHLORINE_INDEX, HYDROGEN_INDEX, OXYGEN_INDEX,
                NITROGEN_INDEX, ARGON_INDEX, CARBON_DIOXIDE_INDEX,
                SULFUR_DIOXIDE_INDEX, SULFUR_TRIOXIDE_INDEX};
    }

    /**
     * <b>分离器 UI 的完整名单</b>（氯 / 氢 / 氧 / 氮 / 氩 / 二氧化碳 / 二氧化硫 / 三氧化硫 / 混合气）——
     * 顺序与 {@code GasSeparation.GAS_CHIP_COLORS} 一一对应。
     *
     * <p>🔴 为什么把 {@code mixed_gas} 也放进来：它不是一种物种，而是"混合气"这个
     * 流体容器；用户口径「全部已知气体」要求它在滑块里可选。
     * <p>🔴 {@code GasSeparation.SELECTABLE_GAS_IDS} 仍是字面量（工具/check_gas_separator.py
     * 按字面量解析并与 fluid tag 比对）；<b>第 95 组自测会断言它逐项等于本方法</b>
     * ⇒ 两份一旦漂移立刻红，不是两本账。
     */
    public static List<String> selectableIds() {
        return List.of(CHLORINE.id(), HYDROGEN.id(), OXYGEN.id(),
                NITROGEN.id(), ARGON.id(), CARBON_DIOXIDE.id(),
                SULFUR_DIOXIDE.id(), SULFUR_TRIOXIDE.id(), MIXED_GAS_ID);
    }
}
