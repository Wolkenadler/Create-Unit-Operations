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

/**
 * <b>5 台终局奇观面板按钮协议（纯类，零 MC import）</b>。
 *
 * <p>面板按钮 → {@code handleInventoryButtonClick(containerId, id)} → 服务端
 * {@code EndgameMachineMenu.clickMenuButton} → {@link #machineId} 对应的
 * {@code GasMachineBlockEntity} 方法 → 真实改 BE 状态（暂停 / 选配方组 / 自动 /
 * 复位 / 取出产物）。按钮 id 固定，5 台共用同一套：
 * <ul>
 *   <li>{@link #BTN_RUN} = 0 运行 / 恢复（清手动暂停）；</li>
 *   <li>{@link #BTN_PAUSE} = 1 暂停（置手动暂停）；</li>
 *   <li>{@link #BTN_RESET} = 2 复位（中止当前批次、清进度、清手动暂停）；</li>
 *   <li>{@link #BTN_AUTO} = 3 自动（在「自动匹配全部配方」与「只跑当前选中档」之间切换）；</li>
 *   <li>{@link #BTN_PREV} = 4 上一件 / 上一档（循环）；</li>
 *   <li>{@link #BTN_NEXT} = 5 下一件 / 下一档（循环）；</li>
 *   <li>{@link #BTN_EXTRACT} = 6 取出成品（把输出槽搬进玩家背包）；</li>
 *   <li>{@link #BTN_SELECT_BASE} = 10..18 直接选中第 i 个配方组。</li>
 * </ul>
 * 「配方组」把同机多条配方归为面板上的一个档位（例如熔铸炉的「熔融下界合金」
 * 覆盖 3 条熔化配方）；{@code selectedGroup < 0} 表示自动（任意匹配配方都能开跑）。
 */
public final class EndgameMachineControl {

    private EndgameMachineControl() {
    }

    public static final int BTN_RUN = 0;
    public static final int BTN_PAUSE = 1;
    public static final int BTN_RESET = 2;
    public static final int BTN_AUTO = 3;
    public static final int BTN_PREV = 4;
    public static final int BTN_NEXT = 5;
    public static final int BTN_EXTRACT = 6;
    public static final int BTN_SELECT_BASE = 10;
    /** 直接选择按钮的合法上限（10..18，共 9 档；5 台现存机器最多 6 组，保留上限作协议兼容）。 */
    public static final int SELECT_LIMIT = 9;

    /** 配方组（每组 1..n 条本机配方 id，按面板显示顺序）。 */
    private static final Map<String, String[][]> GROUPS;

    static {
        Map<String, String[][]> m = new LinkedHashMap<>();
        m.put("aggregation_field", new String[][] {
            {"unit_operations:aggregate_artificial_bedrock"},
        });
        m.put("molecular_reassembler", new String[][] {
            {"unit_operations:synthesize_artificial_star"},
            {"unit_operations:reassemble_gold"},
            {"unit_operations:reassemble_iridium"},
        });
        m.put("void_distillation_tower", new String[][] {
            {"unit_operations:distill_void_star"},
            {"unit_operations:distill_bionic_breath"},
            {"unit_operations:distill_vanilla_star_emergency",
                    "unit_operations:distill_vanilla_breath_emergency"},
        });
        m.put("bedrock_foundry", new String[][] {
            {"unit_operations:cast_bedrock_alloy"},
            {"unit_operations:melt_liquid_netherite_ingot",
                    "unit_operations:melt_liquid_netherite_debris",
                    "unit_operations:melt_liquid_netherite_scrap"},
        });
        // 空间压缩工厂：下标 = mode * 2 + dir（mode 0 基岩合金块 / 1 金块 / 2 铁块；dir 0 压缩 / 1 解压）
        m.put("spatial_compressor", new String[][] {
            {"unit_operations:spatial_compress_bedrock_alloy_block"},
            {"unit_operations:spatial_decompress_bedrock_alloy_block"},
            {"unit_operations:spatial_compress_gold_block"},
            {"unit_operations:spatial_decompress_gold_block"},
            {"unit_operations:spatial_compress_iron_block"},
            {"unit_operations:spatial_decompress_iron_block"},
        });
        GROUPS = Collections.unmodifiableMap(m);
    }

    /** @return 该机器是否由终局面板按钮控制（仅 5 台终局奇观）。 */
    public static boolean isControllable(String machineId) {
        return machineId != null && GROUPS.containsKey(machineId);
    }

    /** @return 面板档位（配方组）数；非可控机器 ⇒ 0。 */
    public static int groupCount(String machineId) {
        String[][] g = machineId == null ? null : GROUPS.get(machineId);
        return g == null ? 0 : g.length;
    }

    /** @return 第 {@code group} 组覆盖的配方 id；越界 ⇒ 空数组。 */
    public static String[] recipesOfGroup(String machineId, int group) {
        String[][] g = machineId == null ? null : GROUPS.get(machineId);
        if (g == null || group < 0 || group >= g.length) {
            return new String[0];
        }
        return g[group].clone();
    }

    /**
     * @param selectedGroup -1 = 自动（全部档位）；≥0 = 只取该档
     * @return 本次选择允许开跑的全部配方 id（自动 = 按面板档位顺序拼接全部组；
     *         越界 / 非可控机器 ⇒ 空数组）。供屏幕按科研门禁显示「需研究」提示。
     */
    public static String[] recipesForSelection(String machineId, int selectedGroup) {
        String[][] g = machineId == null ? null : GROUPS.get(machineId);
        if (g == null) {
            return new String[0];
        }
        if (selectedGroup >= 0) {
            return selectedGroup < g.length ? g[selectedGroup].clone() : new String[0];
        }
        List<String> all = new ArrayList<>();
        for (String[] group : g) {
            Collections.addAll(all, group);
        }
        return all.toArray(new String[0]);
    }

    /**
     * @param selectedGroup -1 = 自动（全部配方）；≥0 = 只允许该组配方
     * @param recipeId      配方完整 id（{@code namespace:path}）
     * @return 该配方在本次选择下是否允许开跑
     */
    public static boolean allowsRecipe(String machineId, int selectedGroup, String recipeId) {
        String[][] g = machineId == null ? null : GROUPS.get(machineId);
        if (g == null) {
            return true;
        }
        if (selectedGroup < 0) {
            return true;
        }
        if (selectedGroup >= g.length || recipeId == null) {
            return false;
        }
        for (String id : g[selectedGroup]) {
            if (id.equals(recipeId)) {
                return true;
            }
        }
        return false;
    }

    /** @return 直接选择按钮 id（{@link #BTN_SELECT_BASE} + index）是否合法。 */
    public static boolean isValidSelect(String machineId, int index) {
        return index >= 0 && index < groupCount(machineId);
    }

    /** @return 协议按钮 id 是否属于本类定义的范围。 */
    public static boolean isProtocolButton(int id) {
        return (id >= BTN_RUN && id <= BTN_EXTRACT)
                || (id >= BTN_SELECT_BASE && id < BTN_SELECT_BASE + SELECT_LIMIT);
    }
}
