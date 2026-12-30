/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import java.util.List;

/**
 * <b>研究科技树的一个节点</b> —— 纯数据（零 MC import ⇒ 离线自测可加载）。
 *
 * <h2>它对应什么</h2>
 * <ul>
 *   <li><b>机器节点</b>（20 台 P1+ 机器）：{@code machine} / {@code console} 非空，
 *       {@code recipes} = 中控台配方 + 该工作站的全部处理配方；</li>
 *   <li><b>档位节点</b>（10 / 6 / 3 / 1μm）：{@code machine} / {@code console} 为空，
 *       {@code recipes} = 该档曝光配方 + 芯片应用配方；</li>
 *   <li><b>P0 工艺节点</b>（化学工程 / 电解 / 电弧冶金）：同上，机器为空；</li>
 *   <li><b>起点</b>「基础计算」（{@code root = true}）：无成本、无解锁配方，
 *       主机开机即自动完成；P0 配方默认放行。</li>
 * </ul>
 *
 * <p>字段与 {@code data/unit_operations/research_tree.json} 一一对应；
 * 解析与校验在 {@link ResearchTree}，配方归属查询在 {@link ResearchGate}。
 *
 * @param id      节点唯一标识（= JSON 里的 id；不是配方 id）
 * @param title   标题
 * @param sub     副题
 * @param desc    说明文本
 * @param stage   叙事阶段（P0..P4；与合成线路阶段阶梯对齐）
 * @param branch  分支（root / chem / metal / fab / mask / back）
 * @param rank    成本档（0 只给起点；1..6 对应 {@code RANK_COST}）
 * @param root    是否起点节点（自动完成、不耗卡）
 * @param prereq  前置节点 id 列表（DAG，不是树）
 * @param cards   空白打孔卡张数（开始研究时一次性扣）
 * @param fe      研究总 FE（按进度线性扣）
 * @param seconds 基准时间（秒；有效时长 = seconds ÷ 研究速度倍率）
 * @param item    样件物品 id（可空；仅作设计 / 终端料槽提示，仿真不扣）
 * @param machine 机器 id（可空）
 * @param console 中控台 / 终端配方 id（可空，必须也在 {@code recipes} 里）
 * @param recipes 本节点解锁的配方 id 列表（全限定 {@code namespace:path}）
 * @param col     科技树列（0..10；= 最长前置链深度）
 * @param row     科技树行（同列内 0 起）
 * @param gate    门槛 / 钥匙（提示文本，可空串）
 */
public record ResearchNode(
        String id,
        String title,
        String sub,
        String desc,
        String stage,
        String branch,
        int rank,
        boolean root,
        List<String> prereq,
        int cards,
        int fe,
        int seconds,
        String item,
        String machine,
        String console,
        List<String> recipes,
        int col,
        int row,
        String gate) {

    public ResearchNode {
        prereq = prereq == null ? List.of() : List.copyOf(prereq);
        recipes = recipes == null ? List.of() : List.copyOf(recipes);
    }

    /** 这个节点有没有研究成本（起点没有）。 */
    public boolean hasCost() {
        return cards > 0 || fe > 0 || seconds > 0;
    }
}
