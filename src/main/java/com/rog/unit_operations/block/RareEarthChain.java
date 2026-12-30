/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * <b>3a-2 / 3b v1 / 3c 稀土链的纯图（零 {@code net.minecraft} import）</b> —— 离线自测用它验证
 * 「每个产出要么有下游、要么是明确终端」，而不是靠人肉读 10+ 份配方 JSON。
 *
 * <h2>🔴 2026-12-28：稀土前端按矿种写实化（退役精矿 / 浆料黑盒）</h2>
 * <ul>
 *   <li><b>氟碳铈矿</b>（轻稀土氟碳酸盐）：粗矿 → 焙烧回转窑氧化焙烧 → {@code roasted_bastnasite}
 *       → 硫酸酸浸（加热）→ {@code rare_earth_leachate} + 125 mB {@code hydrofluoric_acid}；</li>
 *   <li><b>独居石</b>（稀土磷酸盐）：粗矿 → NaOH 碱分解（加热）→ {@code rare_earth_hydroxide}
 *       （碱饼）+ 50% {@code phosphate_rock} → 硫酸溶解（加热）→ {@code rare_earth_leachate}；</li>
 *   <li><b>汇合</b>：浸出液 → 压滤（盆 + 滤布）→ 滤液 800 + 滤饼 → NaOH 净化除铁 → 净化液
 *       → 硫酸沉析 → {@code rare_earth_sulfate}（后续 P507 两级 SX 不变）。</li>
 * </ul>
 * <p>退休 id：{@code rare_earth_concentrate}（稀土精矿）与 {@code rare_earth_slurry}（浆料）。
 *
 * <h2>🔴 2026-11-23 收尾：P507 两级 SX（load → strip）</h2>
 * 不再是「一条盆配方硬分三氧化物」：真实溶剂萃取拆成两步 ——
 * <ol>
 *   <li><b>萃取段</b> {@code re_extract_load}：稀土硫酸盐 + P507（+ NaOH 皂化）
 *       → {@code loaded_extractant}（负载有机相）。<b>萃余液本版不建模</b>：
 *       现有稀土液体会回流成硫酸盐，等于把萃余液无限循环回进料（REE 凭空增殖）；
 *       真实萃余液是终端废液，本轮不新增流体，故不产出；</li>
 *   <li><b>反萃段</b> {@code re_extract_strip}：负载有机相 + 硫酸（加热）
 *       → CeO₂ / Nd₂O₃ / La₂O₃ + {@code spent_extractant}，<b>正好 4 个产出</b>。</li>
 * </ol>
 * Create 盆单条配方最多 4 个物品产出 ⇒ 荧光粉走平行支线：同一萃取段的选择性
 * 变体先负载荧光组分（{@code loaded_extractant_phosphor}），再单独反萃出
 * {@code rare_earth_phosphor}（2 产出）。
 * <p>🔴 P507 自身也闭环：{@code phosphate_rock + coal + Cl₂ → PCl₃}，
 * {@code PCl₃ + 2-乙基己醇 + 苯 → p507_extractant}（O-06：2-乙基己醇为真实烷基化原料，苯作稀释剂近似煤油）；{@code spent_extractant + NaOH → p507_extractant}。荧光组分另走平行支线：
 * {@code rare_earth_sulfate → loaded_extractant_phosphor → rare_earth_phosphor + spent_extractant}。
 * 荧光支线是同一 P507 体系「不同 pH / 级数选择性」的简化，不是第二种萃取剂。
 * <p>🔴 临时的「硫酸盐 → 氢氧化物 → 煅烧分离」旁路已退役（{@code re_hydroxide} /
 * {@code re_calcine_separate} 删除）；{@code rare_earth_hydroxide} 仅用于独居石碱分解。
 *
 * <h2>🔴 3c-1：Nd₂O₃ 进现有电解池</h2>
 * {@code neodymium_oxide → neodymium_metal}（现有电解池：FE + 电极 + 熔盐），
 * 不新建 3×3×2 电解槽。
 *
 * <h2>🔴 3c-2：NdFeB 磁体线（务实版）</h2>
 * {@code neodymium_metal → ndfeb_alloy → ndfeb_powder → ndfeb_green_compact → ndfeb_magnet}：
 * 合金用加热混合，制粉用 Create 粉碎，生坯用 Create 压机（磁压机 = 应力 + FE 门槛），
 * 烧结用鼓风。磁压机只做「压机 + FE」，不做取向质量系统。
 *
 * <h2>节点命名</h2>
 * 物品用注册 id 的 path（不带命名空间），流体同样；这样本类不需要任何注册表。
 * 终端的判定只认「本链到此为止」：CeO₂ / La₂O₃ / 荧光粉交给 3c；滤饼 / 铁渣 / 废萃取剂是副产；
 * 磁体是 3c-2 的终端。
 */
public final class RareEarthChain {

    private RareEarthChain() {
    }

    /** 本链新增的 16 件物品（顺序 = 创造栏 / 生成器 / 自测）。 */
    public static final List<String> CHAIN_ITEMS = List.of(
            "crushed_monazite", "crushed_bastnasite",
            "roasted_bastnasite", "rare_earth_hydroxide", "rare_earth_sulfate",
            "p507_extractant", "cerium_oxide", "neodymium_oxide",
            "neodymium_metal", "ndfeb_alloy", "ndfeb_powder",
            "ndfeb_green_compact", "ndfeb_magnet",
            "lanthanum_oxide", "rare_earth_phosphor", "spent_extractant");

    /** 本链新增的 1 种流体（另有 leachate / filtrate 作为上下游）。 */
    public static final String PURIFIED_FLUID = "rare_earth_purified";

    /** 浸出液流体（氟碳铈矿酸浸 / 独居石碱饼硫酸溶解的汇合点）。 */
    public static final String LEACHATE_FLUID = "rare_earth_leachate";

    /** 外部输入：本链不再有「只在链条外生产」的件（P507 已由 PCl₃ 路线生产）。 */
    public static final Set<String> EXTERNAL_INPUTS = Set.of();

    /** 本链的明确终端：交给 3c / 3c-2 或作为副产。 */
    public static final Set<String> TERMINALS = Set.of(
            "cerium_oxide",
            // 3c-2：钕铁硼磁体是磁体线终端。
            "ndfeb_magnet",
            // 副产 / 过滤饼：交给既有链（磷酸 / 氟化氢 / 石膏 / 铁渣）。
            "phosphate_rock", "fluorite_dust", "hydrofluoric_acid", "filter_cake", "iron_slag",
            // O-09：La2O3 / 荧光粉已有外链下游（抛光粉 / 荧光粉做荧光石），
            // 其终点落回 fab 线 polished_wafer 与原版 glowstone。
            "polished_wafer", "glowstone");

    /**
     * <b>有向边：一个节点 → 它的直接下游</b>。
     *
     * <p>矿石 / 3a-1 的流体也进来了，因为它们是链的一部分；自测会逐条核对
     * 「这些 id 真实存在」与「每个节点都有下游或终端判定」。
     */
    public static final Map<String, List<String>> DOWNSTREAM;

    static {
        Map<String, List<String>> m = new LinkedHashMap<>();
        m.put("monazite", List.of("crushed_monazite"));
        m.put("bastnasite", List.of("crushed_bastnasite"));
        // 独居石：NaOH 碱分解 → 稀土氢氧化物碱饼 + 磷矿石副产。
        m.put("crushed_monazite", List.of("rare_earth_hydroxide", "phosphate_rock"));
        m.put("rare_earth_hydroxide", List.of("rare_earth_leachate"));
        // 氟碳铈矿：焙烧 → 硫酸酸浸 → 稀土浸出液 + 氢氟酸副产。
        m.put("crushed_bastnasite", List.of("roasted_bastnasite"));
        m.put("roasted_bastnasite", List.of("rare_earth_leachate", "hydrofluoric_acid"));
        // 两条矿线在浸出液汇合 → 压滤 → 净化 → 硫酸盐。
        m.put("rare_earth_leachate", List.of("rare_earth_filtrate", "filter_cake"));
        m.put("rare_earth_filtrate", List.of("rare_earth_purified", "iron_slag"));
        m.put("rare_earth_purified", List.of("rare_earth_sulfate"));
        // 2026-11-23：两级 SX —— 硫酸盐先被 P507 负载，反萃再出三种氧化物。
        // 另开一条选择性萃取支线负载荧光组分，单独反萃出荧光粉（不挤 4 产出上限）。
        m.put("rare_earth_sulfate", List.of("loaded_extractant", "loaded_extractant_phosphor"));
        m.put("loaded_extractant", List.of(
                "cerium_oxide", "neodymium_oxide", "lanthanum_oxide"));
        // O-09：La2O3 → 氧化镧抛光粉（rock_polish_wafer_lanthana → polished_wafer）；
        // 稀土荧光粉 → 荧光石（phosphor_glowstone → glowstone）。二者不再是无下游终端。
        m.put("lanthanum_oxide", List.of("polished_wafer"));
        m.put("rare_earth_phosphor", List.of("glowstone"));
        m.put("loaded_extractant_phosphor", List.of(
                "rare_earth_phosphor", "spent_extractant"));
        // P507 闭环：PCl₃ → P507 → 负载 → 废萃取剂 → 再生回 P507。
        m.put("phosphate_rock", List.of("phosphorus_trichloride"));
        m.put("phosphorus_trichloride", List.of("p507_extractant"));
        m.put("p507_extractant", List.of("loaded_extractant"));
        m.put("spent_extractant", List.of("p507_extractant"));
        // 3c-1：Nd₂O₃ 进现有电解池 → 钕金属。
        m.put("neodymium_oxide", List.of("neodymium_metal"));
        // 3c-2：NdFeB 磁体线。
        m.put("neodymium_metal", List.of("ndfeb_alloy"));
        m.put("ndfeb_alloy", List.of("ndfeb_powder"));
        m.put("ndfeb_powder", List.of("ndfeb_green_compact"));
        m.put("ndfeb_green_compact", List.of("ndfeb_magnet"));
        DOWNSTREAM = Map.copyOf(m);
    }

    /** @return 该 id 是不是本链的明确终端 / 副产 */
    public static boolean isTerminal(String id) {
        return id != null && TERMINALS.contains(id);
    }

    /** @return 该节点是否有本链下游 */
    public static boolean hasDownstream(String id) {
        return id != null && DOWNSTREAM.containsKey(id);
    }

    /** @return 该 id 是不是本链的外部输入（如 P507，v1 无生产配方） */
    public static boolean isExternalInput(String id) {
        return id != null && EXTERNAL_INPUTS.contains(id);
    }

    /**
     * <b>链连通性总判据</b>：每个有向边的终点，要么有下游，要么是终端。
     *
     * <p>🔴 这条判据的意义：以后有人把某个中间物改名 / 删掉、或新增一个没有下游的
     * 中间物，自测立刻红，而不是等到游戏里「东西做出来了但没法继续」。
     *
     * @return 全部终点都可达下游或终端
     */
    public static boolean everyOutputResolves() {
        for (List<String> outs : DOWNSTREAM.values()) {
            for (String out : outs) {
                if (!hasDownstream(out) && !isTerminal(out)) {
                    return false;
                }
            }
        }
        return true;
    }

    /**
     * @param id 节点 id
     * @return 该节点是否在本链的图里（起点 / 中间物 / 终端）
     */
    public static boolean isKnownNode(String id) {
        return hasDownstream(id) || isTerminal(id) || isExternalInput(id);
    }
}
