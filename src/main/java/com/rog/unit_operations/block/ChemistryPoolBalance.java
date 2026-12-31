/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.rog.unit_operations.gas.thermo.GasSpeciesRegistry;

/**
 * <b>化学池新配方体系（{@code unit_operations:chemistry_pool}）的纯口径</b>。
 *
 * <h2>🔴 为什么单独一个纯类</h2>
 * 本类<b>零 {@code net.minecraft} / NeoForge / Create import</b>：
 * 容量常量、原料判定、物品贪心匹配、流体求和、优先级竞争、进度推进、校验、
 * 输出空间干跑、概率掷骰全部能离线自测（{@code UnitOperationsSelfTest} 第 137 组）。
 * BE / 配方序列化器只是把这些判据搬到真实世界对象上，不再各写一份。
 *
 * <h2>🔴 气体名单只有一个来源（2026-12-26 气体线收尾扩到全部物种）</h2>
 * 气体名单 = {@link GasSpeciesRegistry#isKnown} 全部注册物种 + mixed_gas（全部注册物种：氨 / 一氧化碳 / 臭氧 / 硝酸线气体 …）。
 * 不在本类再抄一份 —— 两处各写一份的后果是「加了新气、只改了一边」时静默漂移。
 * <b>硝酸 {@code nitric_acid} 不在物种表里 ⇒ 它是液体，不是气体。</b>
 */
public final class ChemistryPoolBalance {

    private ChemistryPoolBalance() {
    }

    // ── 缓冲容量（§3.1）──────────────────────────────────────────────────

    /** 输入物品格数（沿用旧池 18 格）。 */
    public static final int INPUT_ITEM_SLOTS = 18;
    /** 输出物品格数（沿用旧池 9 格）。 */
    public static final int OUTPUT_ITEM_SLOTS = 9;
    /** 单格堆叠上限。 */
    public static final int ITEM_SLOT_LIMIT = 64;

    /** 液体输入罐数 / 每罐容量 mB（2 × 4000 = 8000）。 */
    public static final int INPUT_LIQUID_TANKS = 2;
    public static final int INPUT_TANK_CAPACITY = 4000;
    /** 气体输入罐数 / 每罐容量 mB（2 × 4000 = 8000）。 */
    public static final int INPUT_GAS_TANKS = 2;
    /** 液体输出罐数（2 × 4000 = 8000）。 */
    public static final int OUTPUT_LIQUID_TANKS = 2;
    public static final int OUTPUT_TANK_CAPACITY = 4000;
    /** 气体输出罐数（2 × 4000 = 8000）。 */
    public static final int OUTPUT_GAS_TANKS = 2;

    /** processing_time 缺省刻数（5 秒）。 */
    public static final int DEFAULT_PROCESSING_TIME = 100;
    /** FE 蓄电罐容量 / 最大受电（与电解池同口径）。 */
    public static final int ENERGY_CAPACITY = 20_000;
    public static final int MAX_RECEIVE = 1_024;

    // ── 热判定常量（与 Create 枚举序号对齐，仅纯函数自测用）───────────────

    /** {@code HeatCondition} 序号：none。 */
    public static final int HEAT_NONE = 0;
    /** {@code HeatCondition} 序号：heated。 */
    public static final int HEAT_HEATED = 1;
    /** {@code HeatCondition} 序号：superheated。 */
    public static final int HEAT_SUPERHEATED = 2;

    /** {@code BlazeBurnerBlock.HeatLevel} 序号：none。 */
    public static final int BURNER_NONE = 0;
    /** {@code BlazeBurnerBlock.HeatLevel} 序号：smouldering。 */
    public static final int BURNER_SMOULDERING = 1;
    /** {@code BlazeBurnerBlock.HeatLevel} 序号：fading（Create 的 HEATED 也认它）。 */
    public static final int BURNER_FADING = 2;
    /** {@code BlazeBurnerBlock.HeatLevel} 序号：kindled。 */
    public static final int BURNER_KINDLED = 3;
    /** {@code BlazeBurnerBlock.HeatLevel} 序号：seething。 */
    public static final int BURNER_SEETHING = 4;

    // ── 状态机 ────────────────────────────────────────────────────────────

    /**
     * 化学池运行状态（纯枚举，随 NBT 同步给客户端画护目镜）。
     * <p>暂停类状态一律<b>冻结进度</b>：不清零、不退料。
     */
    public enum Status {
        /** 空转：没有在跑配方。 */
        IDLE,
        /** 正在推进。 */
        RUNNING,
        /** 热量不足（不扣 FE）。 */
        PAUSED_HEAT,
    /** 应力不足（未接入 / 网络过载 / 未转；不扣 FE）。枚举名沿用历史 PAUSED_RPM，lang 文案已改为“应力不足”。 */
    PAUSED_RPM,
        /** 电量不足（不扣 FE）。 */
        PAUSED_FE,
        /** 进度已满、输出缓冲放不下（不扣 FE，等端口抽走）。 */
        WAITING_OUTPUT,
        /** 结构未成型（进度 / 缓冲 / 当前配方原样保留）。 */
        UNFORMED,
        /** 当前 activeRecipeId 在配方表里找不到了（数据包被改）。 */
        MISSING_RECIPE
    }

    // ── 气体 / 液体判定 ──────────────────────────────────────────────────

    /** 混合气容器流体 id（成分挂在数据组件上，不是物种）。 */
    public static final String MIXED_GAS_ID = "unit_operations:mixed_gas";

    /** 纯气体物种的流体 id（属于我们的气体名单，且不是 mixed_gas）。 */
    public static boolean isPureRecipeGasId(String fluidId) {
        if (fluidId == null) {
            return false;
        }
        return !MIXED_GAS_ID.equals(fluidId) && isOneOfOurGasIds(fluidId);
    }

    /**
     * 属于我们气体管网的全部流体 id（含 mixed_gas；对应 {@code ModFluids.isOneOfOurGases}）：
     * {@link GasSpeciesRegistry#isKnown} 全部注册物种 ∪ mixed_gas。
     */
    public static boolean isOneOfOurGasIds(String fluidId) {
        if (fluidId == null) {
            return false;
        }
        return GasSpeciesRegistry.isKnown(fluidId) || MIXED_GAS_ID.equals(fluidId);
    }

    /** 配方 {@code gas_inputs / gas_outputs} 允许写的 id：已知物种或 mixed_gas。 */
    public static boolean isRecipeGasId(String fluidId) {
        return isPureRecipeGasId(fluidId) || MIXED_GAS_ID.equals(fluidId);
    }

    /** 可写进 {@code fluid_inputs / fluid_outputs} 的液体 id（不是气体名单里的任何一种）。 */
    public static boolean isRecipeLiquidId(String fluidId) {
        return fluidId != null && !isOneOfOurGasIds(fluidId);
    }

    // ── 纯函数：匹配 / 消耗 / 竞争 / 进度 / 热 / 概率 ─────────────────────

    /**
     * <b>物品贪心匹配（按数量）</b>：逐条 need、每条占 1 件，按槽位顺序找第一个
     * 剩余量 &gt; 0 且匹配的槽扣 1。
     *
     * <p>例：槽位剩余 {@code [石英×2, 煤×1]} 满足 need 序列
     * {@code [石英, 石英, 煤]}（同格可被多条同种条目消耗）；
     * {@code [石英×1, 煤×1]} 不满足。
     *
     * @param remaining      各槽可用件数（不改入参）
     * @param needMatchesSlot 每条需求对各槽的匹配表（{@code [need][slot]}）
     * @return 扣完之后的剩余件数；配不齐 ⇒ {@code null}
     */
    public static int[] greedyConsume(int[] remaining, boolean[][] needMatchesSlot) {
        if (remaining == null) {
            return null;
        }
        int[] left = remaining.clone();
        if (needMatchesSlot == null) {
            return left;
        }
        for (boolean[] row : needMatchesSlot) {
            if (row == null) {
                return null;
            }
            boolean found = false;
            for (int i = 0; i < left.length; i++) {
                if (left[i] > 0 && i < row.length && row[i]) {
                    left[i]--;
                    found = true;
                    break;
                }
            }
            if (!found) {
                return null;
            }
        }
        return left;
    }

    /** {@link #greedyConsume} 的布尔版。 */
    public static boolean greedyMatch(int[] remaining, boolean[][] needMatchesSlot) {
        return greedyConsume(remaining, needMatchesSlot) != null;
    }

    /** 各罐里同种流体（按 id 精确相同）的量求和（mB）。不同流体不混算。 */
    public static int sumMatchingFluid(String[] tankIds, int[] amounts, String fluidId) {
        if (tankIds == null || amounts == null || fluidId == null) {
            return 0;
        }
        int total = 0;
        int n = Math.min(tankIds.length, amounts.length);
        for (int i = 0; i < n; i++) {
            if (fluidId.equals(tankIds[i]) && amounts[i] > 0) {
                total += amounts[i];
            }
        }
        return total;
    }

    /** 同种流体跨罐求和是否达到 {@code required} mB。 */
    public static boolean fluidMatch(String[] tankIds, int[] amounts, String fluidId, int required) {
        return sumMatchingFluid(tankIds, amounts, fluidId) >= Math.max(0, required);
    }

    /**
     * <b>多配方竞争排序</b>（返回负数表示 A 排在前面）。
     * <ol>
     *   <li>{@code priority} 降序；</li>
     *   <li>输入条目数降序（更专门的配方优先，避免被泛配方抢跑）；</li>
     *   <li>配方 id 字典序升序（确定性兜底）。</li>
     * </ol>
     */
    public static int compareCandidates(int priorityA, int entryCountA, String idA,
                                        int priorityB, int entryCountB, String idB) {
        if (priorityA != priorityB) {
            return Integer.compare(priorityB, priorityA);
        }
        if (entryCountA != entryCountB) {
            return Integer.compare(entryCountB, entryCountA);
        }
        String a = idA == null ? "" : idA;
        String b = idB == null ? "" : idB;
        return a.compareTo(b);
    }

    /**
     * 推进一格进度：条件不满足时<b>冻结</b>（返回原进度，不归零）；条件满足 +1，封顶
     * {@code processing_time}。
     */
    public static int nextProgress(int progress, boolean canAdvance, int processingTime) {
        int time = Math.max(1, processingTime);
        int clamped = Math.max(0, Math.min(time, progress));
        if (!canAdvance) {
            return clamped;
        }
        return Math.min(time, clamped + 1);
    }

    /** 进度百分比（0..100；时长非法时 0）。 */
    public static int percent(int progress, int processingTime) {
        if (processingTime <= 0) {
            return 0;
        }
        int clamped = Math.max(0, Math.min(processingTime, progress));
        return (int) ((long) clamped * 100L / processingTime);
    }

    /**
     * 热条件判定（纯壳，序号对齐 Create 的 {@code HeatCondition} / {@code HeatLevel}）。
     * <p>语义逐条对齐 {@code HeatCondition.testBlazeBurner}（javap 核实）：
     * NONE 恒真；HEATED 认 FADING / KINDLED / SEETHING；SUPERHEATED 只认 SEETHING。
     */
    public static boolean heatSatisfied(int requiredHeat, int burnerLevel) {
        if (requiredHeat <= HEAT_NONE) {
            return true;
        }
        if (requiredHeat == HEAT_SUPERHEATED) {
            return burnerLevel == BURNER_SEETHING;
        }
        return burnerLevel >= BURNER_FADING;
    }

    /** 独立概率掷骰（{@code roll} 取 [0,1)）：chance ≥ 1 必出、≤ 0 永不出。 */
    public static boolean rollChance(double chance, double roll) {
        if (chance >= 1.0D) {
            return true;
        }
        if (chance <= 0.0D) {
            return false;
        }
        return roll < chance;
    }

    // ── 加载期校验（§1.5；纯函数）────────────────────────────────────────

    /**
     * <b>配方结构 / 容量 / 气液归属校验</b>（纯函数）。
     *
     * @return {@code null} = 合法；否则是给配方加载日志看的中文原因
     */
    public static String validate(
            int[] itemInputCounts,
            List<String> fluidInputIds, int[] fluidInputAmounts,
            List<String> gasInputIds, int[] gasInputAmounts,
            int[] itemOutputCounts,
            List<String> fluidOutputIds, int[] fluidOutputAmounts,
            List<String> gasOutputIds, int[] gasOutputAmounts) {
        return validate(itemInputCounts, fluidInputIds, fluidInputAmounts,
                gasInputIds, gasInputAmounts, null,
                itemOutputCounts, fluidOutputIds, fluidOutputAmounts,
                gasOutputIds, gasOutputAmounts, null);
    }

    /**
     * <b>带成分表的完整校验</b>（2026-12-26 气体线收尾：支持 {@code mixed_gas} + {@code comp}）。
     *
     * <p>与上一版相比只多两件事：
     * <ul>
     *   <li>{@code gas_inputs / gas_outputs} 允许 {@code unit_operations:mixed_gas}：</li>
     *       <ul>
     *         <li>输入带 {@code comp} = 指定成分（必须过成分校验：已知物种、正整数、和 = 1000）；
     *             不带 = 任意成分；</li>
     *         <li>输出必须带 {@code comp}（否则落盘出来的是没成分的混合气）；</li>
     *       </ul>
     *   <li>纯气体条目不允许带 {@code comp}（按物种直接匹配）。</li>
     * </ul>
     *
     * @param gasInputComps  {@code gas_inputs} 各条目的成分表（可为 {@code null} / 缺项 = 无成分）
     * @param gasOutputComps {@code gas_outputs} 各条目的成分表（同上）
     */
    public static String validate(
            int[] itemInputCounts,
            List<String> fluidInputIds, int[] fluidInputAmounts,
            List<String> gasInputIds, int[] gasInputAmounts,
            List<Map<String, Integer>> gasInputComps,
            int[] itemOutputCounts,
            List<String> fluidOutputIds, int[] fluidOutputAmounts,
            List<String> gasOutputIds, int[] gasOutputAmounts,
            List<Map<String, Integer>> gasOutputComps) {
        int itemIn = itemInputCounts == null ? 0 : itemInputCounts.length;
        int itemOut = itemOutputCounts == null ? 0 : itemOutputCounts.length;
        int fluidIn = fluidInputIds == null ? 0 : fluidInputIds.size();
        int gasIn = gasInputIds == null ? 0 : gasInputIds.size();
        int fluidOut = fluidOutputIds == null ? 0 : fluidOutputIds.size();
        int gasOut = gasOutputIds == null ? 0 : gasOutputIds.size();

        if (itemIn == 0 && fluidIn == 0 && gasIn == 0) {
            return "chemistry_pool 配方至少要有一个输入";
        }
        if (itemOut == 0 && fluidOut == 0 && gasOut == 0) {
            return "chemistry_pool 配方至少要有一个输出";
        }

        // 气液写错列表（结构层第一道；运行期 BE 还会再核一次纯气体）。
        String err = checkLiquidIds("fluid_inputs", fluidInputIds);
        if (err != null) {
            return err;
        }
        err = checkLiquidIds("fluid_outputs", fluidOutputIds);
        if (err != null) {
            return err;
        }
        err = checkGasIds("gas_inputs", gasInputIds, gasInputComps, false);
        if (err != null) {
            return err;
        }
        err = checkGasIds("gas_outputs", gasOutputIds, gasOutputComps, true);
        if (err != null) {
            return err;
        }

        // 罐数 / 容量上限（按同一 fluid 的 amount 求和；总量也受总容量约束）。
        err = checkTankCapacity("fluid_inputs", fluidInputIds, fluidInputAmounts,
                INPUT_LIQUID_TANKS, INPUT_TANK_CAPACITY);
        if (err != null) {
            return err;
        }
        err = checkTankCapacity("gas_inputs", gasInputIds, gasInputAmounts,
                INPUT_GAS_TANKS, INPUT_TANK_CAPACITY);
        if (err != null) {
            return err;
        }
        err = checkTankCapacity("fluid_outputs", fluidOutputIds, fluidOutputAmounts,
                OUTPUT_LIQUID_TANKS, OUTPUT_TANK_CAPACITY);
        if (err != null) {
            return err;
        }
        err = checkTankCapacity("gas_outputs", gasOutputIds, gasOutputAmounts,
                OUTPUT_GAS_TANKS, OUTPUT_TANK_CAPACITY);
        if (err != null) {
            return err;
        }

        // 物品条数上限（单条 + 总量）。
        err = checkItemCounts("item_inputs", itemInputCounts,
                INPUT_ITEM_SLOTS * ITEM_SLOT_LIMIT);
        if (err != null) {
            return err;
        }
        err = checkItemCounts("item_outputs", itemOutputCounts,
                OUTPUT_ITEM_SLOTS * ITEM_SLOT_LIMIT);
        if (err != null) {
            return err;
        }
        return null;
    }

    private static String checkLiquidIds(String listName, List<String> ids) {
        if (ids == null) {
            return null;
        }
        for (String id : ids) {
            if (id == null || id.isEmpty()) {
                return listName + " 里有流体 id 为空";
            }
            if (isOneOfOurGasIds(id)) {
                return id + " 是气体，请写进 gas_inputs / gas_outputs";
            }
        }
        return null;
    }

    private static String checkGasIds(String listName, List<String> ids,
                                      List<Map<String, Integer>> comps, boolean output) {
        if (ids == null) {
            return null;
        }
        for (int i = 0; i < ids.size(); i++) {
            String id = ids.get(i);
            if (id == null || id.isEmpty()) {
                return listName + " 里有气体 id 为空";
            }
            Map<String, Integer> comp = comps != null && i < comps.size() && comps.get(i) != null
                    ? comps.get(i) : Map.of();
            boolean mixed = MIXED_GAS_ID.equals(id);
            if (!isRecipeGasId(id)) {
                return id + " 不是可用的纯气体（可用：已知气体物种或 mixed_gas），"
                        + "或写进 fluid_inputs";
            }
            if (!comp.isEmpty()) {
                if (!mixed) {
                    return "comp 只能写在 mixed_gas 上: " + id;
                }
                String compErr = GasMachineBalance.validateComposition(comp);
                if (compErr != null) {
                    return listName + " " + compErr;
                }
            } else if (output && mixed) {
                return listName + " 的 mixed_gas 必须带 comp 成分表";
            }
        }
        return null;
    }

    private static String checkTankCapacity(String listName, List<String> ids, int[] amounts,
                                            int tankCount, int tankCapacity) {
        if (ids == null || ids.isEmpty()) {
            return null;
        }
        Map<String, Integer> perFluid = new LinkedHashMap<>();
        int total = 0;
        for (int i = 0; i < ids.size(); i++) {
            int amount = Math.max(1, i < amounts.length ? amounts[i] : 1);
            String id = ids.get(i);
            perFluid.merge(id, amount, Integer::sum);
            total += amount;
        }
        int max = tankCount * tankCapacity;
        if (perFluid.size() > tankCount) {
            return listName + " 的流体种类数 " + perFluid.size()
                    + " 超过罐数 " + tankCount;
        }
        for (Map.Entry<String, Integer> e : perFluid.entrySet()) {
            if (e.getValue() > max) {
                return listName + " 中 " + e.getKey() + " 的总量 " + e.getValue()
                        + " mB 超过容量上限 " + max + " mB";
            }
        }
        if (total > max) {
            return listName + " 总容量 " + total + " mB 超过上限 " + max + " mB";
        }
        return null;
    }

    private static String checkItemCounts(String listName, int[] counts, int max) {
        if (counts == null || counts.length == 0) {
            return null;
        }
        int total = 0;
        for (int raw : counts) {
            int count = Math.max(1, raw);
            if (count > max) {
                return listName + " 单条数量 " + count + " 超过上限 " + max;
            }
            total += count;
        }
        if (total > max) {
            return listName + " 总量 " + total + " 超过上限 " + max;
        }
        return null;
    }

    // ── 输出空间干跑（启动前 / 交付前共用；纯函数）────────────────────────

    /**
     * <b>物品输出干跑</b>：把 {@code addKeys/addCounts} 逐件放进输出槽。
     * 同 key（同物品同组件）合并、空格外放、单格上限 {@link #ITEM_SLOT_LIMIT}。
     *
     * @param slotKeys   现有各槽 key（{@code null}/空串 = 空槽）
     * @param slotCounts 现有各槽件数
     * @param addKeys    待放物品 key
     * @param addCounts  待放件数
     * @return 全部放得下 ⇒ true
     */
    public static boolean canFitItems(String[] slotKeys, int[] slotCounts,
                                      String[] addKeys, int[] addCounts) {
        if (slotKeys == null || slotCounts == null) {
            return addKeys == null || addKeys.length == 0;
        }
        int n = Math.min(slotKeys.length, slotCounts.length);
        String[] keys = new String[n];
        int[] counts = new int[n];
        for (int i = 0; i < n; i++) {
            keys[i] = slotKeys[i];
            counts[i] = Math.max(0, slotCounts[i]);
        }
        int m = addKeys == null ? 0 : Math.min(addKeys.length,
                addCounts == null ? 0 : addCounts.length);
        for (int a = 0; a < m; a++) {
            String key = addKeys[a];
            int remaining = addCounts[a];
            if (remaining <= 0) {
                continue;
            }
            if (key == null || key.isEmpty()) {
                return false;
            }
            // 先合并到已有同 key 的槽。
            for (int i = 0; i < n && remaining > 0; i++) {
                if (key.equals(keys[i])) {
                    int free = Math.max(0, ITEM_SLOT_LIMIT - counts[i]);
                    int take = Math.min(free, remaining);
                    counts[i] += take;
                    remaining -= take;
                }
            }
            // 再占空槽。
            for (int i = 0; i < n && remaining > 0; i++) {
                boolean empty = keys[i] == null || keys[i].isEmpty() || counts[i] <= 0;
                if (empty) {
                    int take = Math.min(ITEM_SLOT_LIMIT, remaining);
                    keys[i] = key;
                    counts[i] = take;
                    remaining -= take;
                }
            }
            if (remaining > 0) {
                return false;
            }
        }
        return true;
    }

    /**
     * <b>液体 / 气体输出干跑</b>：把待放流体逐条分进输出罐。
     * 先找同 key 且有空间（或空）的罐，再找空罐；单罐容量 {@code tankCapacity}。
     * 一条产出可跨两只同种流体的罐（例如 5000 mB 的流体产物分装两罐）。
     *
     * @param tankKeys     现有各罐流体 key（{@code null}/空串 = 空罐）
     * @param tankAmounts  现有各罐 mB
     * @param tankCapacity 每罐容量
     * @param addKeys      待放流体 key
     * @param addAmounts   待放 mB
     * @return 全部放得下 ⇒ true
     */
    public static boolean canFitFluids(String[] tankKeys, int[] tankAmounts, int tankCapacity,
                                       String[] addKeys, int[] addAmounts) {
        if (tankKeys == null || tankAmounts == null) {
            return addKeys == null || addKeys.length == 0;
        }
        int n = Math.min(tankKeys.length, tankAmounts.length);
        String[] keys = new String[n];
        int[] amounts = new int[n];
        for (int i = 0; i < n; i++) {
            keys[i] = tankKeys[i];
            amounts[i] = Math.max(0, tankAmounts[i]);
        }
        int m = addKeys == null ? 0 : Math.min(addKeys.length,
                addAmounts == null ? 0 : addAmounts.length);
        for (int a = 0; a < m; a++) {
            String key = addKeys[a];
            int remaining = addAmounts[a];
            if (remaining <= 0) {
                continue;
            }
            if (key == null || key.isEmpty() || tankCapacity <= 0) {
                return false;
            }
            // 先灌已有同流体的罐。
            for (int i = 0; i < n && remaining > 0; i++) {
                boolean same = key.equals(keys[i]) && amounts[i] > 0;
                if (same) {
                    int free = Math.max(0, tankCapacity - amounts[i]);
                    int take = Math.min(free, remaining);
                    amounts[i] += take;
                    remaining -= take;
                }
            }
            // 再占空罐（空罐 = 无 key 或量 0）。
            for (int i = 0; i < n && remaining > 0; i++) {
                boolean empty = keys[i] == null || keys[i].isEmpty() || amounts[i] <= 0;
                if (empty) {
                    int take = Math.min(tankCapacity, remaining);
                    keys[i] = key;
                    amounts[i] = take;
                    remaining -= take;
                }
            }
            if (remaining > 0) {
                return false;
            }
        }
        return true;
    }
}
