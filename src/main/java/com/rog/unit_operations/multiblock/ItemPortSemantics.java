/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

/**
 * <b>物品端口的单向语义</b> —— 纯类，零 MC import。
 *
 * <p>输入口只进不出、输出口只出不进。这条规则<b>不能只写在能力 wrapper 里</b>：
 * wrapper 是 MC 类型，离线自测验不了；而且「进/出」的意图应该只有一处真值。
 * 所以把真值表放这里，运行期的 {@code IItemHandler} 包装逐条问它。
 *
 * <h2>🔴 为什么非端口角色一律「既不进也不出」</h2>
 * 漏写默认值会让「控制器 / FE 端口」也意外得到一个物品能力 —— 玩家把漏斗
 * 贴在 FE 端子上却看见一个物品槽，属于「端口语义破功」。默认全 false，
 * 只显式打开两种物品角色。
 */
public final class ItemPortSemantics {

    private ItemPortSemantics() {
    }

    /**
     * @param role 角色
     * @return 外部能否<b>插入</b>这个角色的槽（仅 {@link MachineRole#ITEM_IN}）
     */
    public static boolean allowsInsert(MachineRole role) {
        return role == MachineRole.ITEM_IN;
    }

    /**
     * @param role 角色
     * @return 外部能否<b>抽取</b>这个角色的槽（仅 {@link MachineRole#ITEM_OUT}）
     */
    public static boolean allowsExtract(MachineRole role) {
        return role == MachineRole.ITEM_OUT;
    }

    /**
     * @param role 角色
     * @return 这个角色是否暴露物品能力（进或出至少一项）
     */
    public static boolean isItemPort(MachineRole role) {
        return role != null && role.isItemPort();
    }

    /**
     * @param role 角色
     * @return 该角色对应的控制器槽下标：输入口 → 0、输出口 → 1、其它 → -1。
     *         <p>🔴 槽下标的唯一真值在这里；wrapper 与 BE 内部都问它，防止
     *         「输入口插进了输出槽」这种单边 bug。
     */
    public static int controllerSlot(MachineRole role) {
        if (role == MachineRole.ITEM_IN) {
            return 0;
        }
        if (role == MachineRole.ITEM_OUT) {
            return 1;
        }
        return -1;
    }
}
