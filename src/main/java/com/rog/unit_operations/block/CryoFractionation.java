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

import com.rog.unit_operations.block.GasMachineBalance.GasAmount;
import com.rog.unit_operations.block.GasMachineBalance.GasTankState;

/**
 * <b>深冷空分塔「分出一股 + 放掉多股 + 余气」的纯数学</b>（零 MC import）。
 *
 * <p>每批读选中进气罐的整罐 {@code mixed_gas}（任意成分，≤18 种）：
 * <ul>
 *   <li>{@code 分出_t = floor(A × comp[t] / 1000)}；</li>
 *   <li>{@code 放掉_d = floor(A × comp[d] / 1000)}（按行序 {@link SeparationTargets#ALL_GAS_IDS}，
 *       floor=0 的不进放空清单，份额仍留在余气）；</li>
 *   <li>{@code 余气 = A − 分出 − Σ放掉}；余气 comp = 原成分去掉目标与实际放掉种后
 *       按最大余数法归一到 1000‰（{@link GasMixture#permilleAfterExtraction(Map, int, Map, java.util.Set)}）；</li>
 *   <li>尾差：余气量 &gt; 0 而余气组分为空 ⇒ 余量并入最后一个实际放掉种；</li>
 *   <li>产出 = 纯目标气（若 &gt; 0）+ mixed_gas 余气（若余气 &gt; 0）；放空不进 outputs。</li>
 * </ul>
 */
public final class CryoFractionation {

    private CryoFractionation() {
    }

    /** 拒绝态（NONE = 本批可启动）。 */
    public enum Reject {
        NONE,
        NO_MIXED_GAS,
        TARGET_ABSENT,
        TOO_DILUTE,
        OUTPUT_FULL
    }

    /**
     * 一批的分离计划快照（启动时扣料并写入 NBT，交付时照此执行）。
     */
    public record Plan(Reject reject,
                       int inputTank,
                       int batchAmount,
                       String target,
                       int targetAmount,
                       int remainderAmount,
                       Map<String, Integer> remainderComp,
                       Map<String, Integer> vents,
                       int ventTotal,
                       List<GasAmount> outputs) {

        public Plan {
            reject = reject == null ? Reject.NONE : reject;
            target = target == null ? "" : target;
            remainderComp = immutableOrdered(remainderComp);
            vents = immutableOrdered(vents);
            outputs = outputs == null ? List.of() : List.copyOf(outputs);
        }

        /** @return 是不是可启动 / 可交付的有效计划 */
        public boolean ok() {
            return this.reject == Reject.NONE;
        }
    }

    /**
     * 选进气罐：在 {@code mixed_gas} 且 comp 非空的进气罐里选目标千分比最高者；
     * 平手取量小者；再平手取下标小。放掉不影响选罐。
     *
     * @return 罐下标；没有可用混合气 ⇒ -1
     */
    public static int pickInputTank(GasTankState[] inTanks, String targetId) {
        if (inTanks == null) {
            return -1;
        }
        String target = normalizeGasId(targetId);
        int best = -1;
        int bestPermille = -1;
        int bestAmount = Integer.MAX_VALUE;
        for (int i = 0; i < inTanks.length; i++) {
            GasTankState tank = inTanks[i];
            if (tank == null || tank.isEmpty()
                    || !GasMachineBalance.MIXED_GAS_ID.equals(tank.gasId())
                    || tank.comp().isEmpty()) {
                continue;
            }
            int p = tank.comp().getOrDefault(target, 0);
            if (best < 0 || p > bestPermille
                    || (p == bestPermille && tank.amount() < bestAmount)) {
                best = i;
                bestPermille = p;
                bestAmount = tank.amount();
            }
        }
        return best;
    }

    /**
     * 计算本批计划（纯函数，不改入参）。
     *
     * @param inTanks     进气罐快照（0/1）
     * @param targetId    目标纯气 id（8 个可分种之一）
     * @param discardMask 放掉位掩码（18 位，位 k ↔ {@link SeparationTargets#ALL_GAS_IDS}[k]）
     * @param outTanks    出气罐快照（null = 跳过 OUTPUT_FULL 检查）
     * @param outCap      单只出气罐容量
     * @return 计划（{@link Plan#ok()} 为 false 时看 {@link Plan#reject()}）
     */
    public static Plan plan(GasTankState[] inTanks, String targetId, int discardMask,
                            GasTankState[] outTanks, int outCap) {
        String target = normalizeGasId(targetId);
        int targetRow = SeparationTargets.targetIndex(target);
        int tankIndex = pickInputTank(inTanks, target);
        if (tankIndex < 0) {
            return rejected(Reject.NO_MIXED_GAS, -1, 0, target, 0, Map.of(), Map.of());
        }
        GasTankState tank = inTanks[tankIndex];
        int batch = tank.amount();
        Map<String, Integer> comp = tank.comp();
        if (targetRow < 0 || comp.getOrDefault(target, 0) <= 0) {
            return rejected(Reject.TARGET_ABSENT, tankIndex, batch, target, 0, Map.of(), Map.of());
        }
        int targetAmount = GasMixture.targetContent(batch, comp.get(target));
        if (targetAmount <= 0) {
            return rejected(Reject.TOO_DILUTE, tankIndex, batch, target, 0, Map.of(), Map.of());
        }

        int mask = discardMask & SeparationTargets.DISCARD_MAX;
        if (targetRow >= 0 && targetRow < 31) {
            mask &= ~(1 << targetRow);
        }
        LinkedHashMap<String, Integer> vents = new LinkedHashMap<>();
        LinkedHashMap<String, Integer> extracted = new LinkedHashMap<>();
        java.util.LinkedHashSet<String> dropped = new java.util.LinkedHashSet<>();
        for (int row = 0; row < SeparationTargets.ALL_GAS_IDS.size(); row++) {
            if ((mask & (1 << row)) == 0) {
                continue;
            }
            String gas = SeparationTargets.ALL_GAS_IDS.get(row);
            if (gas.equals(target)) {
                continue;
            }
            int permille = comp.getOrDefault(gas, 0);
            if (permille <= 0) {
                continue;
            }
            int vent = GasMixture.targetContent(batch, permille);
            if (vent <= 0) {
                continue;   // floor 0：不进放空清单，份额仍留在余气 comp 里
            }
            vents.put(gas, vent);
            extracted.put(gas, vent);
            dropped.add(gas);
        }
        extracted.put(target, targetAmount);

        int ventTotal = 0;
        for (int v : vents.values()) {
            ventTotal += v;
        }
        int remainderAmount = batch - targetAmount - ventTotal;
        Map<String, Integer> remainderComp = Map.of();
        if (remainderAmount > 0) {
            remainderComp = GasMixture.permilleAfterExtraction(comp, batch, extracted, dropped);
            if (remainderComp.isEmpty()) {
                // 尾差：余气无组分可留 ⇒ 余量并入最后一个被放空组分（行序）。
                if (!vents.isEmpty()) {
                    List<String> keys = new ArrayList<>(vents.keySet());
                    String tailKey = keys.get(keys.size() - 1);
                    vents.put(tailKey, vents.get(tailKey) + remainderAmount);
                    ventTotal += remainderAmount;
                }
                remainderAmount = 0;
            } else {
                remainderComp = canonicalOrder(remainderComp);
            }
        }
        if (remainderAmount <= 0) {
            remainderAmount = 0;
            remainderComp = Map.of();
        }

        List<GasAmount> outputs = new ArrayList<>(2);
        if (targetAmount > 0) {
            outputs.add(new GasAmount(target, targetAmount, Map.of()));
        }
        if (remainderAmount > 0) {
            outputs.add(new GasAmount(GasMachineBalance.MIXED_GAS_ID, remainderAmount,
                    remainderComp));
        }
        if (outTanks != null && GasMachineBalance.planGasOutputs(outTanks, outCap, outputs) == null) {
            return new Plan(Reject.OUTPUT_FULL, tankIndex, batch, target, targetAmount,
                    remainderAmount, remainderComp, vents, ventTotal, List.of());
        }
        return new Plan(Reject.NONE, tankIndex, batch, target, targetAmount,
                remainderAmount, remainderComp, vents, ventTotal, outputs);
    }

    private static Plan rejected(Reject reject, int tank, int batch, String target,
                                 int targetAmount, Map<String, Integer> comp,
                                 Map<String, Integer> vents) {
        return new Plan(reject, tank, batch, target, targetAmount, 0, comp, vents, 0, List.of());
    }

    /** 裸名补 {@code unit_operations:} 前缀。 */
    public static String normalizeGasId(String raw) {
        if (raw == null) {
            return "";
        }
        String s = raw.trim();
        return s.isEmpty() || s.indexOf(':') >= 0 ? s : "unit_operations:" + s;
    }

    /** 按 18 行行序重排 comp（未知物种排最后，保持原序）。 */
    private static Map<String, Integer> canonicalOrder(Map<String, Integer> comp) {
        if (comp == null || comp.isEmpty()) {
            return Map.of();
        }
        LinkedHashMap<String, Integer> out = new LinkedHashMap<>();
        for (String gas : SeparationTargets.ALL_GAS_IDS) {
            Integer v = comp.get(gas);
            if (v != null && v > 0) {
                out.put(gas, v);
            }
        }
        for (Map.Entry<String, Integer> e : comp.entrySet()) {
            if (!out.containsKey(e.getKey()) && e.getValue() != null && e.getValue() > 0) {
                out.put(e.getKey(), e.getValue());
            }
        }
        return out;
    }

    private static Map<String, Integer> immutableOrdered(Map<String, Integer> comp) {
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
}
