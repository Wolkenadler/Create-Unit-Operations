/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.rog.unit_operations.gas.thermo.GasSpeciesRegistry;

/**
 * <b>气体机器（{@code unit_operations:machine_recipe}）的纯口径</b> ——
 * 零 {@code net.minecraft} / NeoForge / Create import。
 *
 * <h2>🔴 为什么单独一个纯类</h2>
 * 容量常量、机器 id ↔ 中控台方块 id 映射、气体种类 / 成分校验、进气匹配与扣减、
 * 出气罐空间干跑、每刻 FE 分摊、热 / 应力条件、进度推进与状态机全部能离线自测
 * （{@code UnitOperationsSelfTest} 第 141 组）。BE / 配方序列化器只把这些判据搬到
 * 真实世界对象上，不再各写一份。
 *
 * <h2>🔴 气体成分口径（与 {@code ModFluids.GasComposition} / {@link GasMixture} 对齐）</h2>
 * <ul>
 *   <li>气体 id 是<b>完整命名空间 id</b>（如 {@code unit_operations:nitrogen}）；</li>
 *   <li>成分表是<b>物种短名归一后的完整 id → 千分比</b>（键 {@code unit_operations:nitrogen}，
 *       和恒 1000）；配方 JSON 里写短名 {@code nitrogen} 由 {@code MachineRecipe} 的 codec
 *       调 {@link #normalizeSpeciesId(String)} 归一；</li>
 *   <li>纯气罐的成分表为空；{@code mixed_gas} 罐的成分表非空（千分比，和 1000）；</li>
 *   <li><b>混合气进气</b>：进气罐是 {@code mixed_gas} 时按成分表千分比扣减所需物种的 mB
 *       （{@code floor(amount * permille / 1000)}，剩余成分用
 *       {@link GasMixture#permilleAfterExtraction} 最大余数法归一）；纯气直接按物种匹配。</li>
 * </ul>
 *
 * <h2>🔴 两台机器的容量口径</h2>
 * 合成氨塔这轮走纯气两路（N₂ 500 + H₂ 1500）：进气罐必须能同时存 ≥2 种气体
 * ⇒ 照化学池 2 × 4000 mB；出气罐 1 × 4000 mB（空分塔一批 mixed_gas 4000 mB
 * 恰好装满一罐，抽走再产下一批）。物品输入 / 输出各 4 格（本轮两条配方都不吃物品，
 * 为后面的蒸汽重整炉等留框架）。
 */
public final class GasMachineBalance {

    private GasMachineBalance() {
    }

    // ── 机器 id / 中控台方块 id ────────────────────────────────────────────

    /** 深冷空分塔的机器 id（{@code MachineSpecs.byId} / 配方 {@code machine} 字段共用）。 */
    public static final String CRYO_AIR_TOWER = "cryo_air_tower";
    /** 合成氨塔的机器 id。 */
    public static final String AMMONIA_SYNTHESIS_TOWER = "ammonia_synthesis_tower";
    /** 蒸汽重整炉的机器 id（第二批 · 2026-12-26）。 */
    public static final String STEAM_REFORMER = "steam_reformer";
    /** 臭氧发生器的机器 id（第二批 · 2026-12-26）。 */
    public static final String OZONE_GENERATOR = "ozone_generator";
    /** 气相沉积炉的机器 id（第二批 · 2026-12-26）。 */
    public static final String CVD_FURNACE = "cvd_furnace";
    /** 气体混配器的机器 id（第二批 · 2026-12-26）。 */
    public static final String GAS_MIXER = "gas_mixer";
    /** 大气收集机的机器 id（气体线第七台 · 2026-12-27）。 */
    public static final String ATMOSPHERE_COLLECTOR = "atmosphere_collector";
    /** 灌装台的机器 id（气体线第八台 · 2026-12-27 第 4 期）。 */
    public static final String BOTTLING_STATION = "bottling_station";
    /** 焙烧回转窑的机器 id（冶金缺失机器 · 2026-12-28）。 */
    public static final String ROASTING_KILN = "roasting_kiln";
    /** 真空电弧炉的机器 id（冶金缺失机器 · 2026-12-28）。 */
    public static final String VACUUM_ARC_FURNACE = "vacuum_arc_furnace";
    /** 真空烧结炉的机器 id（冶金缺失机器 · 2026-12-28）。 */
    public static final String SINTERING_FURNACE = "sintering_furnace";
    /** 选矿浸出槽的机器 id（冶金缺失机器 · 2026-12-28）。 */
    public static final String LEACHING_VAT = "leaching_vat";
    /** 板框压滤机的机器 id（压滤 · 2026-12-28）。 */
    public static final String FILTER_PRESS = "filter_press";
    /** 车床的机器 id（机床 / 车床重置 · 2026-12-28）。 */
    public static final String LATHE = "lathe";
    /** 卧式铣床的机器 id（机床 / 车床重置 · 2026-12-28）。 */
    public static final String MACHINE_TOOL = "machine_tool";
    /** 超固态物质聚合场的机器 id（终局奇观 · 2026-12-28）。 */
    public static final String AGGREGATION_FIELD = "aggregation_field";
    /** 分子重组仪的机器 id（终局奇观 · 2026-12-28）。 */
    public static final String MOLECULAR_REASSEMBLER = "molecular_reassembler";
    /** 虚空蒸馏塔的机器 id（终局奇观 · 2026-12-28）。 */
    public static final String VOID_DISTILLATION_TOWER = "void_distillation_tower";
    /** 基岩合金熔铸炉的机器 id（终局奇观 · 2026-12-28）。 */
    public static final String BEDROCK_FOUNDRY = "bedrock_foundry";
    /** 空间压缩工厂的机器 id（终局奇观 · 2026-12-28）。 */
    public static final String SPATIAL_COMPRESSOR = "spatial_compressor";
    /** 发酵浸取罐的机器 id（独立一路 · 2026-12-31，5×5×4，中控台 machine_console_fermenter）。 */
    public static final String FERMENTER = "fermenter";
    /** 深冷空分塔中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_CRYO_AIR_TOWER = "machine_console_cryo_air_tower";
    /** 合成氨塔中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_AMMONIA_SYNTHESIS_TOWER =
            "machine_console_ammonia_synthesis_tower";
    /** 蒸汽重整炉中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_STEAM_REFORMER = "machine_console_steam_reformer";
    /** 臭氧发生器中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_OZONE_GENERATOR = "machine_console_ozone_generator";
    /** 气相沉积炉中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_CVD_FURNACE = "machine_console_cvd_furnace";
    /** 气体混配器中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_GAS_MIXER = "machine_console_gas_mixer";
    /** 大气收集机中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_ATMOSPHERE_COLLECTOR =
            "machine_console_atmosphere_collector";
    /** 灌装台中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_BOTTLING_STATION = "machine_console_bottling_station";
    /** 焙烧回转窑中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_ROASTING_KILN = "machine_console_roasting_kiln";
    /** 真空电弧炉中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_VACUUM_ARC_FURNACE = "machine_console_vacuum_arc_furnace";
    /** 真空烧结炉中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_SINTERING_FURNACE = "machine_console_sintering_furnace";
    /** 选矿浸出槽中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_LEACHING_VAT = "machine_console_leaching_vat";
    /** 板框压滤机中控台方块（= 布局 CONTROLLER 格）。 */
    public static final String CONSOLE_FILTER_PRESS = "machine_console_filter_press";
    /** 车床中控台方块（= 布局 CONTROLLER 格；机床 / 车床重置 · 2026-12-28）。 */
    public static final String CONSOLE_LATHE = "machine_console_lathe";
    /** 卧式铣床中控台方块（= 布局 CONTROLLER 格；机床 / 车床重置 · 2026-12-28）。 */
    public static final String CONSOLE_MACHINE_TOOL = "machine_console_machine_tool";
    /** 超固态物质聚合场中控台方块（终局奇观 · 2026-12-28）。 */
    public static final String CONSOLE_AGGREGATION_FIELD = "machine_console_aggregation_field";
    /** 分子重组仪中控台方块（终局奇观 · 2026-12-28）。 */
    public static final String CONSOLE_MOLECULAR_REASSEMBLER =
            "machine_console_molecular_reassembler";
    /** 虚空蒸馏塔中控台方块（终局奇观 · 2026-12-28）。 */
    public static final String CONSOLE_VOID_DISTILLATION_TOWER =
            "machine_console_void_distillation_tower";
    /** 基岩合金熔铸炉中控台方块（终局奇观 · 2026-12-28）。 */
    public static final String CONSOLE_BEDROCK_FOUNDRY = "machine_console_bedrock_foundry";
    /** 空间压缩工厂中控台方块（终局奇观 · 2026-12-28）。 */
    public static final String CONSOLE_SPATIAL_COMPRESSOR = "machine_console_spatial_compressor";
    /** 发酵浸取罐中控台方块（= 布局 CONTROLLER 格；2026-12-31 独立一路）。 */
    public static final String CONSOLE_FERMENTER = "machine_console_fermenter";
    /**
     * 二十一台共用 {@code machine_recipe} 的机器 id（8 气体 + 5 冶金 / 压滤 + 2 机床 + 5 终局奇观
     * + 发酵浸取罐 fermenter）。
     * <p>🔸 2026-12-31 金属链优化：{@code melting_furnace}（熔铸炉）整机删除，从中移除；
     * 其 12 条配方改走 Create（{@code heat_metallurgy} 节点）。
     * <p>🔸 2026-12-31 发酵浸取罐：{@link #FERMENTER} 追加末尾（机器配方
     * {@code ferment_wheat_protein} / {@code ferment_caffeine_extract} 的 {@code machine} 字段）。
     */
    public static final List<String> KNOWN_MACHINES = List.of(
            CRYO_AIR_TOWER, AMMONIA_SYNTHESIS_TOWER,
            STEAM_REFORMER, OZONE_GENERATOR, CVD_FURNACE, GAS_MIXER,
            ATMOSPHERE_COLLECTOR, BOTTLING_STATION,
            ROASTING_KILN, VACUUM_ARC_FURNACE,
            SINTERING_FURNACE, LEACHING_VAT, FILTER_PRESS,
            LATHE, MACHINE_TOOL,
            AGGREGATION_FIELD, MOLECULAR_REASSEMBLER, VOID_DISTILLATION_TOWER,
            BEDROCK_FOUNDRY, SPATIAL_COMPRESSOR, FERMENTER);

    /**
     * 中控台方块注册名 → 机器 id（{@code MachineSpecs.byId} 的键）。
     * <p>与 {@code ModPoolBlocks.machineIdForBlockPath} 同一形态：方块名带
     * {@code machine_console_} 前缀，spec id 不带。认不出原样返回（调用方
     * {@code byId} 返回 null 时按「不是本 BE 的方块」处理）。
     */
    public static String machineIdForBlockPath(String path) {
        if (path == null) {
            return "";
        }
        if (CONSOLE_CRYO_AIR_TOWER.equals(path)) {
            return CRYO_AIR_TOWER;
        }
        if (CONSOLE_AMMONIA_SYNTHESIS_TOWER.equals(path)) {
            return AMMONIA_SYNTHESIS_TOWER;
        }
        if (CONSOLE_STEAM_REFORMER.equals(path)) {
            return STEAM_REFORMER;
        }
        if (CONSOLE_OZONE_GENERATOR.equals(path)) {
            return OZONE_GENERATOR;
        }
        if (CONSOLE_CVD_FURNACE.equals(path)) {
            return CVD_FURNACE;
        }
        if (CONSOLE_GAS_MIXER.equals(path)) {
            return GAS_MIXER;
        }
        if (CONSOLE_ATMOSPHERE_COLLECTOR.equals(path)) {
            return ATMOSPHERE_COLLECTOR;
        }
        if (CONSOLE_BOTTLING_STATION.equals(path)) {
            return BOTTLING_STATION;
        }
        if (CONSOLE_ROASTING_KILN.equals(path)) {
            return ROASTING_KILN;
        }
        if (CONSOLE_VACUUM_ARC_FURNACE.equals(path)) {
            return VACUUM_ARC_FURNACE;
        }
        if (CONSOLE_SINTERING_FURNACE.equals(path)) {
            return SINTERING_FURNACE;
        }
        if (CONSOLE_LEACHING_VAT.equals(path)) {
            return LEACHING_VAT;
        }
        if (CONSOLE_FILTER_PRESS.equals(path)) {
            return FILTER_PRESS;
        }
        if (CONSOLE_LATHE.equals(path)) {
            return LATHE;
        }
        if (CONSOLE_MACHINE_TOOL.equals(path)) {
            return MACHINE_TOOL;
        }
        if (CONSOLE_AGGREGATION_FIELD.equals(path)) {
            return AGGREGATION_FIELD;
        }
        if (CONSOLE_MOLECULAR_REASSEMBLER.equals(path)) {
            return MOLECULAR_REASSEMBLER;
        }
        if (CONSOLE_VOID_DISTILLATION_TOWER.equals(path)) {
            return VOID_DISTILLATION_TOWER;
        }
        if (CONSOLE_BEDROCK_FOUNDRY.equals(path)) {
            return BEDROCK_FOUNDRY;
        }
        if (CONSOLE_SPATIAL_COMPRESSOR.equals(path)) {
            return SPATIAL_COMPRESSOR;
        }
        if (CONSOLE_FERMENTER.equals(path)) {
            return FERMENTER;
        }
        return path;
    }

    /** 机器 id → 中控台方块注册名（自测 / 布局构造共用）。 */
    public static String consoleIdForMachine(String machineId) {
        if (CRYO_AIR_TOWER.equals(machineId)) {
            return CONSOLE_CRYO_AIR_TOWER;
        }
        if (AMMONIA_SYNTHESIS_TOWER.equals(machineId)) {
            return CONSOLE_AMMONIA_SYNTHESIS_TOWER;
        }
        if (STEAM_REFORMER.equals(machineId)) {
            return CONSOLE_STEAM_REFORMER;
        }
        if (OZONE_GENERATOR.equals(machineId)) {
            return CONSOLE_OZONE_GENERATOR;
        }
        if (CVD_FURNACE.equals(machineId)) {
            return CONSOLE_CVD_FURNACE;
        }
        if (GAS_MIXER.equals(machineId)) {
            return CONSOLE_GAS_MIXER;
        }
        if (ATMOSPHERE_COLLECTOR.equals(machineId)) {
            return CONSOLE_ATMOSPHERE_COLLECTOR;
        }
        if (BOTTLING_STATION.equals(machineId)) {
            return CONSOLE_BOTTLING_STATION;
        }
        if (ROASTING_KILN.equals(machineId)) {
            return CONSOLE_ROASTING_KILN;
        }
        if (VACUUM_ARC_FURNACE.equals(machineId)) {
            return CONSOLE_VACUUM_ARC_FURNACE;
        }
        if (SINTERING_FURNACE.equals(machineId)) {
            return CONSOLE_SINTERING_FURNACE;
        }
        if (LEACHING_VAT.equals(machineId)) {
            return CONSOLE_LEACHING_VAT;
        }
        if (FILTER_PRESS.equals(machineId)) {
            return CONSOLE_FILTER_PRESS;
        }
        if (LATHE.equals(machineId)) {
            return CONSOLE_LATHE;
        }
        if (MACHINE_TOOL.equals(machineId)) {
            return CONSOLE_MACHINE_TOOL;
        }
        if (AGGREGATION_FIELD.equals(machineId)) {
            return CONSOLE_AGGREGATION_FIELD;
        }
        if (MOLECULAR_REASSEMBLER.equals(machineId)) {
            return CONSOLE_MOLECULAR_REASSEMBLER;
        }
        if (VOID_DISTILLATION_TOWER.equals(machineId)) {
            return CONSOLE_VOID_DISTILLATION_TOWER;
        }
        if (BEDROCK_FOUNDRY.equals(machineId)) {
            return CONSOLE_BEDROCK_FOUNDRY;
        }
        if (SPATIAL_COMPRESSOR.equals(machineId)) {
            return CONSOLE_SPATIAL_COMPRESSOR;
        }
        if (FERMENTER.equals(machineId)) {
            return CONSOLE_FERMENTER;
        }
        return "machine_console_" + machineId;
    }

    /** 机器 id 是不是共用 {@code machine_recipe} 的二十一台机器之一（8 气体 + 5 冶金 / 压滤 + 2 机床 + 5 终局奇观 + 发酵浸取罐）。 */
    public static boolean isKnownMachine(String machineId) {
        return KNOWN_MACHINES.contains(machineId);
    }

    // ── 气体 id / 成分工具 ────────────────────────────────────────────────

    /** 混合气容器流体 id（成分挂在数据组件上，不是物种）。 */
    public static final String MIXED_GAS_ID = "unit_operations:mixed_gas";

    /** 本工程命名空间。 */
    public static final String NS = "unit_operations";

    /** 千分比分母（与 {@code GasComposition.TOTAL_PERMILLE} 同口径）。 */
    public static final int TOTAL_PERMILLE = 1000;

    /**
     * 把成分键归一成完整流体 id：带冒号原样保留；不带冒号（配方 JSON 里的
     * 物种短名，如 {@code nitrogen}）补 {@code unit_operations:} 前缀。
     * <p>🔴 为什么要补前缀：{@code ResourceLocation.CODEC} 对裸名会默认挂
     * {@code minecraft:} ⇒ {@code nitrogen} 会变成 {@code minecraft:nitrogen}，
     * 与 {@code GasComposition} 里的 {@code unit_operations:nitrogen} 对不上。
     */
    public static String normalizeSpeciesId(String raw) {
        if (raw == null) {
            return "";
        }
        String s = raw.trim();
        if (s.isEmpty() || s.indexOf(':') >= 0) {
            return s;
        }
        return NS + ":" + s;
    }

    /** 是不是我们已知的气体物种（{@link GasSpeciesRegistry} 唯一名单）。 */
    public static boolean isKnownSpecies(String gasId) {
        return gasId != null && GasSpeciesRegistry.isKnown(gasId);
    }

    /**
     * 配方 {@code gases} 里允许写的流体 id：已知物种，或混合气容器
     * {@code unit_operations:mixed_gas}。
     */
    public static boolean isKnownGasId(String gasId) {
        return isKnownSpecies(gasId) || MIXED_GAS_ID.equals(gasId);
    }

    /** 成分表的千分比之和（空表 ⇒ 0；正常应恰为 1000）。 */
    public static int permilleSum(Map<String, Integer> comp) {
        if (comp == null) {
            return 0;
        }
        int sum = 0;
        for (Integer v : comp.values()) {
            sum += v == null ? 0 : v;
        }
        return sum;
    }

    /**
     * 成分表校验：非空时每键必须是已知物种、每值 &gt; 0、和恰为 1000。
     *
     * @return {@code null} = 合法；否则为中文错误原因
     */
    public static String validateComposition(Map<String, Integer> comp) {
        if (comp == null || comp.isEmpty()) {
            return null;
        }
        int sum = 0;
        for (Map.Entry<String, Integer> e : comp.entrySet()) {
            String key = e.getKey();
            Integer value = e.getValue();
            if (key == null || key.isEmpty() || !isKnownSpecies(key)) {
                return "comp 含未知气体物种: " + key;
            }
            if (value == null || value <= 0) {
                return "comp 千分比必须为正整数: " + key + "=" + value;
            }
            sum += value;
        }
        if (sum != TOTAL_PERMILLE) {
            return "comp 千分比之和必须 = 1000，实际 " + sum;
        }
        return null;
    }

    // ── 容量 / 节拍口径 ────────────────────────────────────────────────────

    /** 输入物品格数。 */
    public static final int INPUT_ITEM_SLOTS = 4;
    /** 输出物品格数。 */
    public static final int OUTPUT_ITEM_SLOTS = 4;
    /** 单格堆叠上限。 */
    public static final int ITEM_SLOT_LIMIT = 64;

    /** 进气罐数（同时存 ≥2 种气体：合成氨塔纯气 N₂ + H₂ 两路）。 */
    public static final int INPUT_GAS_TANKS = 2;
    /**
     * 出气罐数（2 个）。
     * <p>🔴 2026-12-26 第二批：蒸汽重整炉 / 气相沉积炉有<b>多气体输出</b>
     * （煤气化 CO 500 + H₂ 500、水煤气变换 CO₂ 1000 + H₂ 1000、西门子法 HCl 3000 与物品同出），
     * 1 只出气罐装不下两种气体 ⇒ 扩到 2 罐（同一批最多 2 种输出气体，各占一罐）。
     */
    public static final int OUTPUT_GAS_TANKS = 2;
    /** 每只气罐容量（mB）：空分塔一批 mixed_gas 4000 mB 恰好装满一罐。 */
    public static final int GAS_TANK_CAPACITY = 4000;

    /**
     * 深冷空分塔单只出气罐容量（mB）：2 × 20000（≤ 32767，可进 {@code ContainerData}）。
     * <p>通用分离塔 8 条配方每批产 2 种气（目标纯气 + 余气）；4000 一罐只够装 1 批，
     * 扩到 20000 后可攒 5 批再统一导出（与 §6.5 口径一致）。
     */
    public static final int CRYO_OUTPUT_GAS_TANK_CAPACITY = 20_000;

    /**
     * 某台气体机器的单只出气罐容量（mB）：深冷空分塔 20000，其余机器 4000。
     *
     * @param machineId 机器 id（{@link #KNOWN_MACHINES} / {@link #CRYO_AIR_TOWER}）
     * @return 单只出气罐容量
     */
    public static int outputCapacityFor(String machineId) {
        return CRYO_AIR_TOWER.equals(machineId)
                ? CRYO_OUTPUT_GAS_TANK_CAPACITY : GAS_TANK_CAPACITY;
    }

    /**
     * 液体输入罐数（2 个，各 4000 mB）。
     * <p>🔴 2026-12-26 第二批：蒸汽重整炉有 {@code machine_fluid_port}（FLUID_IN），
     * 汽化配方 {@code gas_reform_boil_steam} 吃 {@code minecraft:water} 1000 mB。
     * <p>🔴 2026-12-28 终局奇观：双液配方（选矿浸出槽 酸+水、熔铸炉 星馏分+息馏分、
     * 分子重组仪 星馏分+息馏分）需要同时存 2 种液体 ⇒ 1 罐扩到 2 罐（单一 FLUID_IN 端口
     * 在 BE 内部分接这组罐，按流体种类自动分罐）。
     */
    public static final int INPUT_FLUID_TANKS = 2;
    /**
     * 每只液体输入罐容量（mB）：照化学池口径 4000 mB
     * （水 1000 mB/次 ⇒ 一罐能存 4 批）。
     */
    public static final int FLUID_TANK_CAPACITY = 4000;
    /**
     * 液体输出罐数（2 个，各 4000 mB；终局奇观 · 2026-12-28）。
     * <p>虚空蒸馏塔一批同时出「馏分 + 釜残」两种液体（{@code FLUID_OUT} 单端口在
     * BE 内部分接这组罐，按流体种类自动分罐）。
     */
    public static final int OUTPUT_FLUID_TANKS = 2;
    /** 每只液体输出罐容量（mB）：4000（{@code melt_liquid_netherite_ingot} 5000 跨两罐）。 */
    public static final int FLUID_OUT_TANK_CAPACITY = 4000;

    /** FE 蓄电罐容量（FE）：与化学池同口径，合成氨塔一批 20,000 FE 正好一罐。 */
    public static final int ENERGY_CAPACITY = 20_000;
    /** 最大受电速率（FE/t）。 */
    public static final int MAX_RECEIVE = 1_024;

    /**
     * 应力口最低转速（RPM）：只要求「转起来了」（非 0）。
     * <p>🔴 为什么不拿 SU 数去比 RPM：{@code stress} 是 SU 占用，Create 网络自己按
     * 容量结算；若网络容量不够，端口会被判过载、{@code getSpeed()} 归一成 0
     * ⇒ 这里「非 0」就是「网络供得起这份应力且机器在转」。
     */
    public static final float MIN_SPIN_RPM = 1.0F;

    // ── 状态机 / 热档 ──────────────────────────────────────────────────────

    /**
     * 气体机器运行状态（纯枚举，随 NBT 同步给客户端画护目镜）。
     * <p>暂停类状态一律<b>冻结进度</b>：不清零、不退料、不扣 FE。
     */
    public enum Status {
        /** 空转：没有在跑配方。 */
        IDLE,
        /** 正在推进。 */
        RUNNING,
        /** 热量不足（加热 / 高温配方没有 FE 供电 ⇒ 机内电加热不成立）。 */
        PAUSED_HEAT,
        /** 应力不足（应力口未接入 / 网络过载 / 未转；需求应力见配方 stress）。 */
        PAUSED_STRESS,
        /** 电量不足（够不到每刻分摊的 FE）。 */
        PAUSED_FE,
        /** 进度已满、输出缓冲放不下（不扣 FE，等端口抽走）。 */
        WAITING_OUTPUT,
        /** 结构未成型（进度 / 缓冲 / 当前配方原样保留）。 */
        UNFORMED,
        /** 当前 activeRecipeId 在配方表里找不到了（数据包被改）。 */
        MISSING_RECIPE,
        /** 缺冷却液 / 水（机床）：停机冻结，进度保留，补液后续跑。 */
        PAUSED_COOLANT,
        /** 缺刀头（机床）：刀头槽空或不匹配，停机冻结，进度保留。 */
        PAUSED_TOOL
    }

    /**
     * 配方热档（{@code heat} 字段）：{@code "—"} / {@code "加热"} / {@code "高温"}。
     * <p>🔴 机内电加热：非 {@code —} 时只要 FE 供电充足（正在按刻消耗）即满足，
     * 不加烈焰人锚点（设计 §5.6「机内热台/石墨电极 + FE 满足」）。
     */
    public enum Heat {
        /** 无需加热。 */
        NONE("—"),
        /** 加热。 */
        HEATED("加热"),
        /** 高温。 */
        SUPERHEATED("高温");

        private final String label;

        Heat(String label) {
            this.label = label;
        }

        /** @return 设计表里的中文标签（写回 JSON / 护目镜用） */
        public String label() {
            return this.label;
        }

        /**
         * 解析 JSON 里的热档字符串。
         *
         * @param raw {@code "—"} / {@code "加热"} / {@code "高温"}（宽容空串 / {@code "-"} / 英文）
         * @return 热档；认不出 ⇒ {@code null}（调用方在加载期报错）
         */
        public static Heat parse(String raw) {
            if (raw == null) {
                return NONE;
            }
            String s = raw.trim();
            if (s.isEmpty() || "—".equals(s) || "-".equals(s) || "none".equalsIgnoreCase(s)) {
                return NONE;
            }
            if ("加热".equals(s) || "heated".equalsIgnoreCase(s)) {
                return HEATED;
            }
            if ("高温".equals(s) || "superheated".equalsIgnoreCase(s)) {
                return SUPERHEATED;
            }
            return null;
        }
    }

    // ── 纯函数：条件 / 节拍 ────────────────────────────────────────────────

    /**
     * <b>每刻分摊的 FE</b> = {@code ceil(fe / ticks)}。
     * <p>设计给的是「每条配方总 FE」，按刻付就必然有取整：向上取整保证
     * 跑满 {@code ticks} 刻后<b>至少</b>付清整条配方的 {@code fe}（不会少付）。
     * 本批两条配方都能整除（4000/200=20、20000/200=100）。
     *
     * @param fe    每条配方总 FE（≤0 ⇒ 0）
     * @param ticks 加工刻数（≤0 按 1 计）
     * @return 每刻 FE
     */
    public static int fePerTick(int fe, int ticks) {
        if (fe <= 0) {
            return 0;
        }
        int t = Math.max(1, ticks);
        return (int) (((long) fe + t - 1L) / t);
    }

    /**
     * 热条件是否满足（机内电加热口径）。
     * <p>{@link Heat#NONE} 恒满足；加热 / 高温要求「FE 供电充足」：
     * 每刻要烧的 FE &gt; 0 且罐里存着至少一 tick 的量（本 tick 要消耗它）。
     */
    public static boolean heatSatisfied(Heat heat, int fePerTick, int storedFe) {
        if (heat == null || heat == Heat.NONE) {
            return true;
        }
        return fePerTick > 0 && storedFe >= fePerTick;
    }

    /**
     * <b>应力需求是否满足</b>（统一口径；自测第 141 组锚点，保持语义不变）。
     * <p>配方 {@code stress} 为 0 不需要转；&gt;0 时要求应力口接入且确实在转——只保留
     * {@code |speed| >= MIN_SPIN_RPM}（1 RPM）的最低事实门槛，不再是 32 RPM 之类的转速需求；
     * 网络是否供得起这份 SU 由 Create 过载判定（调用方另看 {@code isOverStressed()}）与转速归零体现。
     * 不再有 {@code recipe.min_rpm} 门槛。
     */
    public static boolean stressSatisfied(int stress, float speed) {
        if (stress <= 0) {
            return true;
        }
        return Math.abs(speed) >= MIN_SPIN_RPM;
    }

    /** 进度推进一步：能跑才 +1，封顶在 {@code processingTime}（与化学池同一个纯函数口径）。 */
    public static int nextProgress(int progress, boolean canRun, int processingTime) {
        if (!canRun) {
            return Math.max(0, Math.min(progress, Math.max(0, processingTime)));
        }
        int cap = Math.max(0, processingTime);
        return Math.min(cap, Math.max(0, progress) + 1);
    }

    /** 空输入 / 空输出 / 成分表统一用不可变拷贝（外部拿副本改不动）。 */
    static Map<String, Integer> immutableCopy(Map<String, Integer> comp) {
        if (comp == null || comp.isEmpty()) {
            return Map.of();
        }
        LinkedHashMap<String, Integer> out = new LinkedHashMap<>();
        for (Map.Entry<String, Integer> e : comp.entrySet()) {
            if (e.getKey() != null && e.getValue() != null) {
                out.put(e.getKey(), e.getValue());
            }
        }
        return Collections.unmodifiableMap(out);
    }

    // ── 纯函数：气体罐状态 / 配方气体条目 ──────────────────────────────────

    /**
     * 一只进气 / 出气罐的快照。
     *
     * @param gasId 流体 id（空罐 ⇒ {@code ""}）
     * @param amount 现有量（mB）
     * @param comp  成分表（纯气 / 空罐 ⇒ 空 map；mixed_gas ⇒ 和 1000）
     */
    public record GasTankState(String gasId, int amount, Map<String, Integer> comp) {

        /** 空罐。 */
        public static final GasTankState EMPTY =
                new GasTankState("", 0, Map.of());

        public GasTankState {
            gasId = gasId == null ? "" : gasId;
            amount = Math.max(0, amount);
            comp = immutableCopy(comp);
            if (amount <= 0 || gasId.isEmpty()) {
                gasId = "";
                amount = 0;
                comp = Map.of();
            }
        }

        /** @return 是不是空罐 */
        public boolean isEmpty() {
            return this.amount <= 0 || this.gasId.isEmpty();
        }

        /** 扣掉 {@code take} mB，成分不变（返新快照；扣空 ⇒ {@link #EMPTY}）。 */
        public GasTankState take(int take) {
            int left = this.amount - Math.max(0, take);
            return left <= 0 ? EMPTY : new GasTankState(this.gasId, left, this.comp);
        }
    }

    /**
     * 配方里的一条气体条目（输入需求或产出）。
     *
     * @param gasId  流体 id（如 {@code unit_operations:nitrogen}）
     * @param amount mB（≥1）
     * @param comp   成分千分比表（纯气 / 空 ⇒ 空 map；mixed_gas 带成分）
     */
    public record GasAmount(String gasId, int amount, Map<String, Integer> comp) {

        public GasAmount {
            gasId = gasId == null ? "" : gasId;
            amount = Math.max(0, amount);
            comp = immutableCopy(comp);
        }

        /** @return 是否带成分表 */
        public boolean hasComp() {
            return !this.comp.isEmpty();
        }
    }

    // ── 纯函数：进气匹配 / 扣减 ────────────────────────────────────────────

    /**
     * <b>一条进气罐里的气体能不能算作某条需求的原料</b>（只看种类 / 成分，不看量）。
     *
     * <ul>
     *   <li>需求带 {@code comp}（指定成分的混合气）：罐必须是同 id + 同成分；</li>
     *   <li>需求是 {@code mixed_gas} 且不带 comp：任何 {@code mixed_gas} 罐都认；</li>
     *   <li>需求是纯物种 S：纯 S 罐认；{@code mixed_gas} 罐只要成分里有 S（千分比 &gt; 0）也认
     *       （混合气进气按成分扣减）；</li>
     *   <li>其余不认（不吞用不上的料）。</li>
     * </ul>
     */
    public static boolean gasInputUsable(String gasId, Map<String, Integer> comp, GasAmount need) {
        if (gasId == null || gasId.isEmpty() || need == null || need.amount() <= 0) {
            return false;
        }
        Map<String, Integer> c = comp == null ? Map.of() : comp;
        if (need.hasComp()) {
            return gasId.equals(need.gasId()) && need.comp().equals(c);
        }
        if (MIXED_GAS_ID.equals(need.gasId())) {
            return MIXED_GAS_ID.equals(gasId);
        }
        if (gasId.equals(need.gasId())) {
            return c.isEmpty();
        }
        if (MIXED_GAS_ID.equals(gasId) && !c.isEmpty()) {
            Integer p = c.get(need.gasId());
            return p != null && p > 0;
        }
        return false;
    }

    /**
     * <b>这批气体能不能进某台机器的进气罐</b>（端口拒收口径）：只要有一条本机
     * 配方需求的条目认它，就收；哪条都不认 ⇒ 拒收（不吞料）。
     */
    public static boolean acceptsGasInput(List<GasAmount> allNeeds, String gasId,
                                          Map<String, Integer> comp) {
        if (gasId == null || gasId.isEmpty() || !isKnownGasId(gasId)) {
            return false;
        }
        if (allNeeds == null) {
            return false;
        }
        for (GasAmount need : allNeeds) {
            if (gasInputUsable(gasId, comp, need)) {
                return true;
            }
        }
        return false;
    }

    /**
     * <b>按需求扣减进气罐（只读计划，不改入参）</b>。
     *
     * <p>逐条需求、逐罐顺序扣：
     * <ul>
     *   <li>需求带 comp：只从同 id + 同成分的罐扣总量（等比例抽走，成分不变）；</li>
     *   <li>需求是 mixed_gas 无 comp：从任意 mixed_gas 罐扣总量（成分不变）；</li>
     *   <li>需求是纯物种 S：纯 S 罐直接扣；{@code mixed_gas} 罐按成分扣物种
     *       {@code floor(amount * permille / 1000)} 为上限，扣 {@code take} mB 后
     *       剩余量 = amount − take，剩余成分走
     *       {@link GasMixture#permilleAfterExtraction}（最大余数法归一，和恒 1000）。</li>
     * </ul>
     *
     * @param tanks   进气罐快照（不改）
     * @param needs   配方气体需求（顺序即扣减顺序）
     * @return 扣完之后的罐快照；任何一条需求凑不齐 ⇒ {@code null}
     */
    public static GasTankState[] planGasConsume(GasTankState[] tanks, List<GasAmount> needs) {
        if (tanks == null) {
            return null;
        }
        GasTankState[] work = new GasTankState[tanks.length];
        for (int i = 0; i < tanks.length; i++) {
            work[i] = tanks[i] == null ? GasTankState.EMPTY : tanks[i];
        }
        if (needs == null) {
            return work;
        }
        for (GasAmount need : needs) {
            if (need == null || need.amount() <= 0) {
                continue;
            }
            int remaining = need.amount();
            for (int i = 0; i < work.length && remaining > 0; i++) {
                GasTankState tank = work[i];
                if (tank.isEmpty()) {
                    continue;
                }
                if (need.hasComp()) {
                    // 指定成分的混合气：整罐同 id + 同成分才认
                    if (tank.gasId().equals(need.gasId()) && tank.comp().equals(need.comp())) {
                        int take = Math.min(remaining, tank.amount());
                        work[i] = tank.take(take);
                        remaining -= take;
                    }
                    continue;
                }
                if (MIXED_GAS_ID.equals(need.gasId())) {
                    // 只要「一些混合气」：任意混合气罐都行，按总量扣、成分不变
                    if (MIXED_GAS_ID.equals(tank.gasId())) {
                        int take = Math.min(remaining, tank.amount());
                        work[i] = tank.take(take);
                        remaining -= take;
                    }
                    continue;
                }
                if (tank.gasId().equals(need.gasId()) && tank.comp().isEmpty()) {
                    // 纯气直接按物种匹配
                    int take = Math.min(remaining, tank.amount());
                    work[i] = tank.take(take);
                    remaining -= take;
                    continue;
                }
                if (MIXED_GAS_ID.equals(tank.gasId()) && !tank.comp().isEmpty()) {
                    // 混合气进气：按成分表千分比扣减所需物种的 mB，剩余成分最大余数法归一
                    int permille = tank.comp().getOrDefault(need.gasId(), 0);
                    int content = GasMixture.targetContent(tank.amount(), permille);
                    int take = Math.min(remaining, content);
                    if (take <= 0) {
                        continue;
                    }
                    int left = tank.amount() - take;
                    Map<String, Integer> nextComp = GasMixture.permilleAfterExtraction(
                            tank.comp(), need.gasId(), tank.amount(), take);
                    work[i] = (left <= 0 || nextComp.isEmpty())
                            ? GasTankState.EMPTY
                            : new GasTankState(tank.gasId(), left, nextComp);
                    remaining -= take;
                }
            }
            if (remaining > 0) {
                return null;
            }
        }
        return work;
    }

    // ── 纯函数：出气罐空间 ────────────────────────────────────────────────

    /**
     * <b>把气体产出放进出气罐（只读计划）</b>：同 id + 同成分的罐先叠，再找空罐；
     * 放不下（剩余 &gt; 0）⇒ {@code null}（调用方进 WAITING_OUTPUT 等抽走）。
     * <p>只支持「一罐一种气体 / 一种成分」：同 id 但成分不同的 mixed_gas 不能混装。
     */
    public static GasTankState[] planGasOutputs(GasTankState[] tanks, int capacity,
                                                List<GasAmount> outputs) {
        if (tanks == null) {
            return null;
        }
        GasTankState[] work = new GasTankState[tanks.length];
        for (int i = 0; i < tanks.length; i++) {
            work[i] = tanks[i] == null ? GasTankState.EMPTY : tanks[i];
        }
        if (outputs == null) {
            return work;
        }
        int cap = Math.max(0, capacity);
        for (GasAmount out : outputs) {
            if (out == null || out.amount() <= 0) {
                continue;
            }
            int remaining = out.amount();
            // ① 同 id + 同成分的罐先叠
            for (int i = 0; i < work.length && remaining > 0; i++) {
                GasTankState tank = work[i];
                if (tank.isEmpty() || tank.amount() >= cap) {
                    continue;
                }
                if (tank.gasId().equals(out.gasId()) && tank.comp().equals(out.comp())) {
                    int add = Math.min(cap - tank.amount(), remaining);
                    work[i] = new GasTankState(tank.gasId(), tank.amount() + add, tank.comp());
                    remaining -= add;
                }
            }
            // ② 空罐
            for (int i = 0; i < work.length && remaining > 0; i++) {
                if (!work[i].isEmpty()) {
                    continue;
                }
                int add = Math.min(cap, remaining);
                work[i] = new GasTankState(out.gasId(), add, out.comp());
                remaining -= add;
            }
            if (remaining > 0) {
                return null;
            }
        }
        return work;
    }

    // ── 纯函数：液体输入（蒸汽重整炉 FLUID_IN）──────────────────────────────

    /**
     * 配方里的一条液体需求（纯类口径；与 {@code MachineRecipe.FluidAmount} 同形）。
     *
     * @param fluidId 流体 id（如 {@code minecraft:water}）
     * @param amount  mB（≥1）
     */
    public record FluidNeed(String fluidId, int amount) {

        public FluidNeed {
            fluidId = fluidId == null ? "" : fluidId.trim();
            amount = Math.max(1, amount);
        }
    }

    /**
     * 一只液体输入罐的快照。
     *
     * @param fluidId 流体 id（空罐 ⇒ {@code ""}）
     * @param amount  现有量（mB）
     */
    public record FluidTankState(String fluidId, int amount) {

        /** 空罐。 */
        public static final FluidTankState EMPTY = new FluidTankState("", 0);

        public FluidTankState {
            fluidId = fluidId == null ? "" : fluidId;
            amount = Math.max(0, amount);
            if (fluidId.isEmpty() || amount <= 0) {
                fluidId = "";
                amount = 0;
            }
        }

        /** @return 是不是空罐 */
        public boolean isEmpty() {
            return this.amount <= 0 || this.fluidId.isEmpty();
        }

        /** 加入 {@code add} mB（同种液体叠罐用；返新快照；add ≤ 0 原样返回）。 */
        public FluidTankState grow(int add) {
            if (add <= 0) {
                return this;
            }
            if (this.isEmpty()) {
                return EMPTY;
            }
            return new FluidTankState(this.fluidId, this.amount + add);
        }
    }

    /**
     * 流体 id 归一：不带冒号的裸名补 {@code unit_operations:} 前缀（与物种短名同口径）。
     * <p>{@code minecraft:water} 这类带冒号的 id 原样保留。
     */
    public static String normalizeFluidId(String raw) {
        return normalizeSpeciesId(raw);
    }

    /**
     * <b>这批液体能不能进本机的液体输入罐</b>（端口拒收口径）：
     * 只要有一条本机配方需求的流体条目认它（同 id），就收；否则拒收（不吞料）。
     */
    public static boolean acceptsFluidInput(List<FluidNeed> allNeeds, String fluidId) {
        if (fluidId == null || fluidId.isEmpty() || allNeeds == null) {
            return false;
        }
        for (FluidNeed need : allNeeds) {
            if (need != null && need.amount() > 0 && fluidId.equals(need.fluidId())) {
                return true;
            }
        }
        return false;
    }

    /**
     * <b>按需求扣减液体输入罐（只读计划，不改入参）</b>：同 id 跨罐顺序扣。
     *
     * @param tanks 液体输入罐快照（不改）
     * @param needs 配方液体需求
     * @return 扣完之后的罐快照；任何一条凑不齐 ⇒ {@code null}
     */
    public static FluidTankState[] planFluidConsume(FluidTankState[] tanks,
                                                    List<FluidNeed> needs) {
        if (tanks == null) {
            return null;
        }
        FluidTankState[] work = new FluidTankState[tanks.length];
        for (int i = 0; i < tanks.length; i++) {
            work[i] = tanks[i] == null ? FluidTankState.EMPTY : tanks[i];
        }
        if (needs == null) {
            return work;
        }
        for (FluidNeed need : needs) {
            if (need == null || need.amount() <= 0) {
                continue;
            }
            int remaining = need.amount();
            for (int i = 0; i < work.length && remaining > 0; i++) {
                FluidTankState tank = work[i];
                if (tank.isEmpty() || !tank.fluidId().equals(need.fluidId())) {
                    continue;
                }
                int take = Math.min(remaining, tank.amount());
                int left = tank.amount() - take;
                work[i] = left <= 0 ? FluidTankState.EMPTY
                        : new FluidTankState(tank.fluidId(), left);
                remaining -= take;
            }
            if (remaining > 0) {
                return null;
            }
        }
        return work;
    }

    // ── 纯函数：液体输出罐空间（终局奇观 FLUID_OUT）─────────────────────────

    /**
     * <b>把液体产出放进液体输出罐（只读计划，仿 {@link #planGasOutputs}）</b>：
     * 同 id 的罐先叠，再找空罐；放不下（剩余 &gt; 0）⇒ {@code null}
     * （调用方进 WAITING_OUTPUT 等抽走）。
     * <p>单罐容量 4000 mB：{@code melt_liquid_netherite_ingot} 产 5000 mB 会先装满第 1 罐
     * 4000 再溢到第 2 罐 1000（同 id 跨罐）；两种液体（馏分 + 釜残）各占一罐。
     *
     * @param tanks    液体输出罐快照（不改）
     * @param capacity 单罐容量（mB）
     * @param outputs  配方液体产出（{@link FluidNeed} 同形：fluidId + amount）
     * @return 放完之后的罐快照；放不下 ⇒ {@code null}
     */
    public static FluidTankState[] planFluidOutputs(FluidTankState[] tanks, int capacity,
                                                    List<FluidNeed> outputs) {
        if (tanks == null) {
            return null;
        }
        FluidTankState[] work = new FluidTankState[tanks.length];
        for (int i = 0; i < tanks.length; i++) {
            work[i] = tanks[i] == null ? FluidTankState.EMPTY : tanks[i];
        }
        if (outputs == null) {
            return work;
        }
        int cap = Math.max(0, capacity);
        for (FluidNeed out : outputs) {
            if (out == null || out.amount() <= 0) {
                continue;
            }
            int remaining = out.amount();
            // ① 同 id 的罐先叠（跨罐溢出）
            for (int i = 0; i < work.length && remaining > 0; i++) {
                FluidTankState tank = work[i];
                if (tank.isEmpty() || tank.amount() >= cap) {
                    continue;
                }
                if (tank.fluidId().equals(out.fluidId())) {
                    int add = Math.min(cap - tank.amount(), remaining);
                    work[i] = tank.grow(add);
                    remaining -= add;
                }
            }
            // ② 空罐（含第二个同 id 罐）
            for (int i = 0; i < work.length && remaining > 0; i++) {
                if (!work[i].isEmpty()) {
                    continue;
                }
                int add = Math.min(cap, remaining);
                work[i] = new FluidTankState(out.fluidId(), add);
                remaining -= add;
            }
            if (remaining > 0) {
                return null;
            }
        }
        return work;
    }

    // ── 纯函数：气瓶成分匹配（气体混配器）───────────────────────────────────

    /**
     * 气瓶满瓶容量（mB）—— 与 {@code GasBottleFluidHandler.CAPACITY} 同口径（一桶当量）。
     * <p>本纯类不 import MC 类，故在此复写同一常量；两处必须一起改。
     */
    public static final int BOTTLE_FLUID_CAPACITY = 1000;

    /**
     * <b>气瓶成分匹配（纯判定）</b>：配方条目的 {@code bottle_fluid} 写了要求的气体 id 时，
     * 物品栈里那只气瓶实际装的气体必须同 id 且是<b>满瓶</b>
     * （存量 == {@link #BOTTLE_FLUID_CAPACITY} = 1000 mB，排除 1 mB 残瓶刷产出）；
     * 没写 {@code bottle_fluid}（空串）⇒ 任意气瓶（只要物品 id 匹配）。
     * <p>匹配 / 模拟 / 消耗三处共用此口径：{@code MachineRecipe.stackMatches} →
     * {@code matches}/{@code consumeAll} 都按整瓶扣，要求满瓶保证「扣掉一瓶 = 换一份配料」。
     *
     * @param bottleFluid 配方要求的气体流体 id（空串 = 不限制）
     * @param actualFluid 气瓶里实际气体的流体 id（空瓶 ⇒ 空串）
     * @param actualAmount 气瓶里实际存量（mB）
     * @return 是否匹配
     */
    public static boolean bottleFluidMatches(String bottleFluid, String actualFluid,
                                             int actualAmount) {
        if (bottleFluid == null || bottleFluid.isEmpty()) {
            return true;
        }
        if (actualFluid == null || actualFluid.isEmpty()
                || actualAmount != BOTTLE_FLUID_CAPACITY) {
            return false;
        }
        return normalizeFluidId(bottleFluid).equals(normalizeFluidId(actualFluid));
    }

    // ── 纯函数：物品空间 ──────────────────────────────────────────────────

    /**
     * <b>输出槽能不能放下这批物品</b>（同 key 先叠、再找空格，单格上限
     * {@link #ITEM_SLOT_LIMIT} 与物品最大堆叠取小）。纯函数（与化学池同口径）。
     *
     * @param slotKeys    各槽现有物品 key（空槽 ⇒ {@code null}）
     * @param slotCounts  各槽现有件数（空槽 ⇒ 0）
     * @param addKeys     待放入物品 key
     * @param addCounts   待放入件数
     * @param maxStackOf  每个待放入物品的最大堆叠（与 addKeys 同长；缺省 64）
     */
    public static boolean canFitItems(String[] slotKeys, int[] slotCounts,
                                      String[] addKeys, int[] addCounts, int[] maxStackOf) {
        if (slotKeys == null || slotCounts == null) {
            return false;
        }
        int n = slotKeys.length;
        String[] keys = slotKeys.clone();
        int[] counts = slotCounts.clone();
        for (int k = 0; k < addKeys.length; k++) {
            String addKey = addKeys[k];
            int remaining = addCounts[k];
            int maxStack = maxStackOf != null && k < maxStackOf.length
                    ? Math.max(1, maxStackOf[k]) : ITEM_SLOT_LIMIT;
            int limit = Math.min(ITEM_SLOT_LIMIT, maxStack);
            for (int i = 0; i < n && remaining > 0; i++) {
                if (addKey.equals(keys[i]) && counts[i] < limit) {
                    int add = Math.min(limit - counts[i], remaining);
                    counts[i] += add;
                    remaining -= add;
                }
            }
            for (int i = 0; i < n && remaining > 0; i++) {
                if (keys[i] == null && counts[i] == 0) {
                    int add = Math.min(limit, remaining);
                    keys[i] = addKey;
                    counts[i] = add;
                    remaining -= add;
                }
            }
            if (remaining > 0) {
                return false;
            }
        }
        return true;
    }

    // ── 自测辅助：把整条需求列表拆成每条 need（单个物种）───────────────────

    /**
     * @return 由 {@code (gasId → permille)} 生成一条混合气需求（自测构造用）
     */
    public static GasAmount mixed(int amount, Map<String, Integer> comp) {
        return new GasAmount(MIXED_GAS_ID, amount, comp);
    }

    /**
     * @return {@code gasId} 在 {@code comp} 里的 mB 含量（空表 / 不在表里 ⇒ 0）
     */
    public static int contentOf(int amount, Map<String, Integer> comp, String gasId) {
        if (comp == null || gasId == null) {
            return 0;
        }
        Integer p = comp.get(gasId);
        return p == null ? 0 : GasMixture.targetContent(amount, p);
    }

    /** 复制一份可变的 tank 数组（自测用；生产代码只读）。 */
    public static GasTankState[] copyTanks(GasTankState[] tanks) {
        if (tanks == null) {
            return new GasTankState[0];
        }
        List<GasTankState> list = new ArrayList<>(tanks.length);
        for (GasTankState t : tanks) {
            list.add(t == null ? GasTankState.EMPTY : t);
        }
        return list.toArray(new GasTankState[0]);
    }
}
