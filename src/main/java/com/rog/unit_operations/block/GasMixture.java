/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * <b>混合气成分的纯数学（零 {@code net.minecraft} import）</b> ——
 * 从已退役的旋转填料床纯类 {@code GasSeparation} 里搬出来的守恒算法
 * （2026-12-27 第 5 期）。生产代码唯一调用方是 {@link GasMachineBalance}
 * （通用分离塔 / 灌装台按成分扣减与放气），离线自测可直接断言。
 *
 * <h2>守恒口径</h2>
 * 混合气是<b>一种流体 + 成分随栈走</b>（数据组件 {@code unit_operations:gas_composition}，
 * <b>千分比</b>，和恒 1000）。
 * <pre>
 *   目标含量   content   = floor(amount * permille / 1000)     （{@link #targetContent}）
 *   拆出量     extracted = min(content, 空位, 步长)             （{@link #extractAmount}）
 *   剩余量     remaining = amount - extracted                  （{@link #remainingAmount}）
 *   剩余成分   permille' = 最大余数法归一(各气 n_i / remaining)
 *           其中 n_i = amount * permille_i − [i == 目标] extracted * 1000
 * </pre>
 * Σn_i = (amount − extracted) × 1000 ⇒ 剩余成分的和仍恰好 1000，且
 * <b>extracted + remaining == amount</b> 逐字节成立（不靠概率、不靠误差容忍）。
 */
public final class GasMixture {

    /** 工具类，不许实例化。 */
    private GasMixture() {
    }

    /** 千分比的分母（与 {@code ModFluids.GasComposition#TOTAL_PERMILLE} 同口径）。 */
    public static final int TOTAL_PERMILLE = 1000;

    /**
     * <b>目标气在一个总量为 {@code amount} mB 的混合气里占多少 mB</b>（向下取整）。
     *
     * @param amount   混合气总量（mB）
     * @param permille 目标气的千分比（0..1000）
     * @return 目标气的 mB 含量；非正输入 ⇒ 0
     */
    public static int targetContent(int amount, int permille) {
        if (amount <= 0 || permille <= 0) {
            return 0;
        }
        return (int) ((long) amount * permille / TOTAL_PERMILLE);
    }

    /**
     * <b>本次最多能拆出多少纯目标气</b> = min(目标气含量, 目标罐空位, 步长)。
     *
     * @param amount   混合气总量（mB）
     * @param permille 目标气的千分比
     * @param room     产品罐空位（mB）
     * @param step     步长上限（mB）
     * @return 可拆出的量（0 表示拆不动）
     */
    public static int extractAmount(int amount, int permille, int room, int step) {
        int content = targetContent(amount, permille);
        if (content <= 0 || room <= 0 || step <= 0) {
            return 0;
        }
        return Math.min(content, Math.min(room, step));
    }

    /**
     * <b>拆走 {@code extracted} mB 纯目标气之后，剩下那份混合气的总量</b>。
     *
     * <p>守恒的一半就在这里：{@code extracted + remainingAmount == amount}。
     *
     * @param amount    拆之前的混合气总量
     * @param extracted 拆出去的纯目标气量
     * @return 剩余量（不小于 0）
     */
    public static int remainingAmount(int amount, int extracted) {
        int left = amount - extracted;
        return Math.max(left, 0);
    }

    /**
     * <b>拆走 {@code extracted} mB 纯目标气之后，剩余混合气的千分比成分</b>。
     *
     * <p>算法：每种气保留的「mB × 1000」为
     * {@code n_i = amount * permille_i − [i == target] extracted * 1000}；
     * Σn_i = (amount − extracted) × 1000 恒成立 ⇒ 归一之后<b>和恰好 1000</b>。
     * 用<b>最大余数法</b>补足，避免逐项向下取整少 1。
     *
     * <p>目标被扣干净（{@code n_target <= 0}）⇒ 结果里不再有它。
     *
     * @param permille  拆之前的成分（气体 id → 千分比）
     * @param target    本次拆走的气体 id
     * @param amount    拆之前的混合气总量（mB）
     * @param extracted 拆出去的纯目标气量（mB）
     * @return 剩余成分（和恒 1000；拆干净 / 空 ⇒ 空 map）
     */
    public static Map<String, Integer> permilleAfterExtraction(Map<String, Integer> permille,
                                                               String target,
                                                               int amount,
                                                               int extracted) {
        Map<String, Integer> ex = new LinkedHashMap<>();
        if (target != null) {
            ex.put(target, Math.max(0, extracted));
        }
        return permilleAfterExtraction(permille, amount, ex, java.util.Set.of());
    }

    /**
     * <b>拆走 / 放掉多股气体之后，剩余混合气的千分比成分</b>（泛化版；{@code dropped}
     * 里的物种整个从余气成分去掉）。
     *
     * <p>算法与 {@link #permilleAfterExtraction(Map, String, int, int)} 相同：
     * {@code n_i = amount * permille_i − extracted_i * 1000}（i ∉ dropped，n_i ≤ 0 丢弃），
     * 再按最大余数法归一到 1000（余数并列按原 comp 顺序）。
     * 旧签名 = {@code extracted = {target: extracted}, dropped = ∅} 的特例。
     *
     * @param comp      原成分（气体 id → 千分比；迭代序用作并列稳定序）
     * @param amount    拆之前总量（mB）
     * @param extracted 本次拆走 / 放空的气体 id → mB（可空）
     * @param dropped   从余气成分里整个去掉的物种 id 集合（可空）
     * @return 余气成分（和恒 1000；余气为空 / 无可留组分 ⇒ 空 map）
     */
    public static Map<String, Integer> permilleAfterExtraction(Map<String, Integer> comp,
                                                               int amount,
                                                               Map<String, Integer> extracted,
                                                               java.util.Set<String> dropped) {
        long removed = 0L;
        if (extracted != null) {
            for (Integer v : extracted.values()) {
                if (v != null && v > 0) {
                    removed += v;
                }
            }
        }
        long remaining = (long) amount - removed;
        if (comp == null || comp.isEmpty() || remaining <= 0) {
            return Map.of();
        }
        Map<String, Long> numerator = new LinkedHashMap<>();
        for (Map.Entry<String, Integer> e : comp.entrySet()) {
            if (e.getKey() == null || e.getValue() == null || e.getValue() <= 0) {
                continue;
            }
            if (dropped != null && dropped.contains(e.getKey())) {
                continue;
            }
            int ex = extracted == null || extracted.get(e.getKey()) == null
                    ? 0 : extracted.get(e.getKey());
            long n = (long) amount * e.getValue() - (long) ex * TOTAL_PERMILLE;
            if (n <= 0) {
                continue;
            }
            numerator.put(e.getKey(), n);
        }
        if (numerator.isEmpty()) {
            return Map.of();
        }

        Map<String, Integer> out = new LinkedHashMap<>();
        Map<String, Long> remainders = new LinkedHashMap<>();
        int assigned = 0;
        for (Map.Entry<String, Long> e : numerator.entrySet()) {
            out.put(e.getKey(), (int) (e.getValue() / remaining));
            remainders.put(e.getKey(), e.getValue() % remaining);
            assigned += out.get(e.getKey());
        }
        List<Map.Entry<String, Long>> order = new ArrayList<>(remainders.entrySet());
        order.sort((a, b) -> {
            int c = Long.compare(b.getValue(), a.getValue());
            if (c != 0) {
                return c;
            }
            return Integer.compare(indexIn(numerator, a.getKey()), indexIn(numerator, b.getKey()));
        });
        int deficit = TOTAL_PERMILLE - assigned;
        for (int i = 0; i < deficit && !order.isEmpty(); i++) {
            String gas = order.get(i % order.size()).getKey();
            out.merge(gas, 1, Integer::sum);
        }
        Map<String, Integer> filtered = new LinkedHashMap<>();
        for (Map.Entry<String, Integer> e : out.entrySet()) {
            if (e.getValue() != null && e.getValue() > 0) {
                filtered.put(e.getKey(), e.getValue());
            }
        }
        return filtered;
    }

    /** 一个键在 {@code map} 里的插入序（最大余数法平分时的稳定排序用；不存在 ⇒ 大值）。 */
    private static int indexIn(Map<String, Long> map, String key) {
        int i = 0;
        for (String k : map.keySet()) {
            if (k.equals(key)) {
                return i;
            }
            i++;
        }
        return Integer.MAX_VALUE;
    }

    /** 成分里千分比之和（自测 / 断言用；正常恒 = {@link #TOTAL_PERMILLE}）。 */
    public static int permilleSum(Map<String, Integer> permille) {
        int sum = 0;
        for (int v : permille.values()) {
            sum += v;
        }
        return sum;
    }
}
