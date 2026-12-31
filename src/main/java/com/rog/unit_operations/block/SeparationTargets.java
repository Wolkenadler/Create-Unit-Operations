/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.List;

import com.rog.unit_operations.gas.thermo.GasSpeciesRegistry;

/**
 * <b>深冷空分塔（通用分离塔）的物种口径</b> ——
 * 零 {@code net.minecraft} / NeoForge / Create import（离线可自测，第 151 组）。
 *
 * <h2>18 种列表行序</h2>
 * {@link #ALL_GAS_IDS} = 前 8 个可分种 {@link #SEPARABLE_GAS_IDS}
 * （N₂ O₂ Ar CO₂ Cl₂ H₂ CO SiH₄；前 6 个与旧 6 档同序 ⇒ 旧存档 SepTarget 0..5 语义不变）
 * + 后 10 个不可分种 {@link #OTHER_GAS_IDS}（= {@link GasSpeciesRegistry} 注册序去掉可分种；
 * 只能放掉 / 留余气）。
 *
 * <p>行序 k（0..17）同时是：放掉位掩码位号（{@code 1 << k}）、按钮号 {@code 8 + k}、
 * {@link CryoFractionation} 的放掉顺序；成分槽里的 speciesIndex 是注册序（在
 * {@code CryoSepLayout.encodeComp} 里编码）。
 */
public final class SeparationTargets {

    private SeparationTargets() {
    }

    /** 分离塔机器 id（只认这一台；其余气体机器不走分离控制）。 */
    public static final String SEPARATOR_MACHINE_ID = "cryo_air_tower";

    /** 混合气容器 id（与 {@link GasMachineBalance#MIXED_GAS_ID} 同值；纯类不互相依赖）。 */
    public static final String MIXED_GAS_ID = "unit_operations:mixed_gas";

    /** 每批固定节拍：加工刻数。 */
    public static final int RECIPE_TICKS = 200;
    /** 每批固定节拍：总 FE。 */
    public static final int RECIPE_FE = 4000;
    /** 每批固定节拍：应力 SU。 */
    public static final int RECIPE_STRESS = 64;
    /** 输入批次上限（整罐进气 ≤ 4000 mB）。 */
    public static final int INPUT_AMOUNT = 4000;

    /** 可分出的物种数（行 0..7，[分出] 可用）。 */
    public static final int SEPARABLE_COUNT = 8;
    /** 全部物种数（行 0..17；18 位放掉掩码）。 */
    public static final int ALL_SPECIES_COUNT = 18;
    /** 放掉位掩码上限（18 位：0..0x3FFFF）。 */
    public static final int DISCARD_MAX = (1 << ALL_SPECIES_COUNT) - 1;
    /** 面板按钮号基偏移：[放掉] 第 k 行 = {@code BTN_DISCARD_BASE + k}（8..25）。 */
    public static final int BTN_DISCARD_BASE = SEPARABLE_COUNT;

    private static final String NS = "unit_operations:";

    /** 可分物种（固定顺序：N₂ O₂ Ar CO₂ Cl₂ H₂ CO SiH₄；旧 6 档前缀不变）。 */
    public static final List<String> SEPARABLE_GAS_IDS = List.of(
            NS + "nitrogen",
            NS + "oxygen",
            NS + "argon",
            NS + "carbon_dioxide",
            NS + "chlorine",
            NS + "hydrogen",
            NS + "carbon_monoxide",
            NS + "silane");

    /** 不可分物种（注册序：SO₂ SO₃ NH₃ H₂O NO NO₂ HCl SiHCl₃ O₃ H₂S）。 */
    public static final List<String> OTHER_GAS_IDS = List.of(
            NS + "sulfur_dioxide",
            NS + "sulfur_trioxide",
            NS + "ammonia",
            NS + "steam",
            NS + "nitric_oxide",
            NS + "nitrogen_dioxide",
            NS + "hydrogen_chloride",
            NS + "trichlorosilane",
            NS + "ozone",
            NS + "hydrogen_sulfide");

    /** 面板 18 行行序 = 可分 8 + 不可分 10。 */
    public static final List<String> ALL_GAS_IDS = List.of(
            NS + "nitrogen",
            NS + "oxygen",
            NS + "argon",
            NS + "carbon_dioxide",
            NS + "chlorine",
            NS + "hydrogen",
            NS + "carbon_monoxide",
            NS + "silane",
            NS + "sulfur_dioxide",
            NS + "sulfur_trioxide",
            NS + "ammonia",
            NS + "steam",
            NS + "nitric_oxide",
            NS + "nitrogen_dioxide",
            NS + "hydrogen_chloride",
            NS + "trichlorosilane",
            NS + "ozone",
            NS + "hydrogen_sulfide");

    /** 化学式短名（与行序对齐；语言无关，lang 的 {@code fluid_short.*} 同值）。 */
    private static final List<String> SHORT_NAMES = List.of(
            "N2", "O2", "Ar", "CO2", "Cl2", "H2", "CO", "SiH4",
            "SO2", "SO3", "NH3", "H2O", "NO", "NO2", "HCl", "SiHCl3", "O3", "H2S");

    /** 短名 lang 键前缀（{@code gui.unit_operations.fluid_short.<ns>.<path>}）。 */
    public static final String SHORT_KEY_PREFIX = "gui.unit_operations.fluid_short.";

    /** @return 是不是分离塔（只认 {@code cryo_air_tower}） */
    public static boolean isSeparator(String machineId) {
        return SEPARATOR_MACHINE_ID.equals(machineId);
    }

    /** 把目标下标夹到 0..{@link #SEPARABLE_COUNT}-1（越界 / 负数回落 0 或 7）。 */
    public static int clamp(int target) {
        return Math.max(0, Math.min(SEPARABLE_COUNT - 1, target));
    }

    /** @return 全部 18 行里的流体 id；越界 ⇒ 空串 */
    public static String gasId(int rowIndex) {
        if (rowIndex < 0 || rowIndex >= ALL_GAS_IDS.size()) {
            return "";
        }
        return ALL_GAS_IDS.get(rowIndex);
    }

    /** @return 目标档位（0..7）对应的纯气流体 id；越界 ⇒ 空串 */
    public static String targetGasId(int targetIndex) {
        if (targetIndex < 0 || targetIndex >= SEPARABLE_COUNT) {
            return "";
        }
        return SEPARABLE_GAS_IDS.get(targetIndex);
    }

    /** @return 物种（完整 id 或裸短名）在 18 行里的行序；不认识 ⇒ -1 */
    public static int rowIndex(String gasId) {
        if (gasId == null || gasId.isEmpty()) {
            return -1;
        }
        String full = gasId.indexOf(':') >= 0 ? gasId : NS + gasId;
        return ALL_GAS_IDS.indexOf(full);
    }

    /** @return 物种在 0..7 可分目标里的下标；不可分 / 不认识 ⇒ -1 */
    public static int targetIndex(String gasId) {
        if (gasId == null || gasId.isEmpty()) {
            return -1;
        }
        String full = gasId.indexOf(':') >= 0 ? gasId : NS + gasId;
        return SEPARABLE_GAS_IDS.indexOf(full);
    }

    /** @return 行序是否可分（0..7） */
    public static boolean isSeparable(int rowIndex) {
        return rowIndex >= 0 && rowIndex < SEPARABLE_COUNT;
    }

    /** @return 流体 id 是不是 8 个可分目标之一 */
    public static boolean isSeparableGas(String gasId) {
        return targetIndex(gasId) >= 0;
    }

    /** @return 第 {@code rowIndex} 行的化学式短名（N2 / O2 / …）；越界 ⇒ 空串 */
    public static String shortName(int rowIndex) {
        if (rowIndex < 0 || rowIndex >= SHORT_NAMES.size()) {
            return "";
        }
        return SHORT_NAMES.get(rowIndex);
    }

    /** @return 物种（完整 id 或裸短名）的化学式短名；不认识 ⇒ 空串 */
    public static String shortName(String gasId) {
        return shortName(rowIndex(gasId));
    }

    /** @return 第 {@code rowIndex} 行的流体名键（{@code fluid_type.unit_operations.<短名>}）；越界 ⇒ 空串 */
    public static String nameKey(int rowIndex) {
        String gas = gasId(rowIndex);
        return gas.isEmpty() ? "" : "fluid_type." + gas.replace(':', '.');
    }

    /** @return 第 {@code rowIndex} 行的面板短名键（{@code gui.unit_operations.fluid_short.*}）；越界 ⇒ 空串 */
    public static String labelKey(int rowIndex) {
        String gas = gasId(rowIndex);
        return gas.isEmpty() ? "" : SHORT_KEY_PREFIX + gas.replace(':', '.');
    }

    /** @return 物种（完整 id 或裸短名）的面板短名键；不认识 ⇒ 空串 */
    public static String labelKeyForGas(String gasId) {
        return labelKey(rowIndex(gasId));
    }

    /** @return 第 {@code rowIndex} 行的色片色（{@code 0xAARRGGBB}，取物种色）；越界 ⇒ 0 */
    public static int chipColor(int rowIndex) {
        String gas = gasId(rowIndex);
        if (gas.isEmpty()) {
            return 0;
        }
        int species = GasSpeciesRegistry.indexOf(gas);
        if (species < 0) {
            return 0;
        }
        return 0xFF000000 | GasSpeciesRegistry.byIndex(species).tint();
    }

    /** @return 物种（完整 id 或裸短名）的色片色；不认识 ⇒ 0 */
    public static int chipColorOf(String gasId) {
        return chipColor(rowIndex(gasId));
    }

    /** @return 第 {@code rowIndex} 行是不是 8 个可分目标；越界 ⇒ -1 */
    public static int indexOfGas(String gasId) {
        return targetIndex(gasId);
    }
}
