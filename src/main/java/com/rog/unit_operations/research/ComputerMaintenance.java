/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

/**
 * <b>计算设备新架构 v6 · 维护系统（纯类，零 MC import）</b>。
 *
 * <h2>维护单元 = 计算柜（只此一种柜机有寿命/灯/更换）</h2>
 * <ul>
 *   <li>每个 {@code computer_cabinet_cpu} = 1 个独立维护单元、贡献 1 列 CPU，
 *       寿命 0..100 存 BE NBT，方块态 {@code light}（0 绿 / 1 黄 / 2 红）同步客户端；</li>
 *   <li>其余 5 种柜机（存储/电源/散热/磁带/读卡）没有寿命、没有灯、不需要更换。</li>
 * </ul>
 * <p>🔸 2026-12-31 task-159：旧版固定模式（终端 BE 寿命数组 / 折算单元 / 旧版 CPU 折算）
 * 已删除；本类只服务 v6 网络模式。
 *
 * <h2>磨损 / 预警 / 失效</h2>
 * <ul>
 *   <li>只有研究<b>真正推进</b>（队列运行且未被停机冻结）时才磨损：按
 *       {@code dt × 负载% / 满寿命秒数} 扣寿命；停机 / 待机不磨损；</li>
 *   <li>满寿命：晶体管计算柜 3 小时（10,800 s 满载）、小型机计算柜 10 小时（36,000 s 满载）；</li>
 *   <li>寿命 &lt; {@link #WARN_THRESHOLD} 30%（且 &gt;0）：黄灯 + 黄字预警 + 整机速度 ×{@link #WARN_SPEED_FACTOR}
 *       （0.9，只乘一次不叠加）；</li>
 *   <li>寿命 = 0：红柜，该计算柜失效（不计 CPU）；
 *       全部计算柜失效 → 停机冻结保留进度；</li>
 *   <li>维护：消耗维护物品 → 该柜寿命回 100；进度 / 队列 / 已投入材料不清。</li>
 * </ul>
 *
 * <h2>维护物品</h2>
 * <ul>
 *   <li>晶体管计算柜（T2 / 晶体管计算机）：{@code transistor} 晶体管 ×{@link #TRANSISTOR_PER_CPU_CABINET} 4 / 柜；</li>
 *   <li>小型机计算柜（T1 / 1980 年代小型机）：{@code maintenance_kit} 保养套件 ×{@link #KIT_PER_CPU_CABINET} 1 / 柜。</li>
 * </ul>
 */
public final class ComputerMaintenance {

    private ComputerMaintenance() {
    }

    /** 维护物品代码：晶体管（晶体管计算机计算柜）。 */
    public static final int ITEM_TRANSISTOR = 0;
    /** 维护物品代码：保养套件（小型机计算柜）。 */
    public static final int ITEM_KIT = 1;

    /** 晶体管计算柜满载寿命（秒）—— 3 小时。 */
    public static final double LIFE_SECONDS_TRANSISTOR = 3.0 * 3600.0;
    /** 小型机计算柜满载寿命（秒）—— 10 小时。 */
    public static final double LIFE_SECONDS_MINICOMPUTER = 10.0 * 3600.0;

    /** 低寿命预警阈值（%）：低于此值黄灯 + 降速 ×0.9。 */
    public static final float WARN_THRESHOLD = 30.0F;
    /** 预警状态下整机速度倍率（只乘一次）。 */
    public static final double WARN_SPEED_FACTOR = 0.9;

    /** 每台晶体管计算柜维护消耗晶体管数。 */
    public static final int TRANSISTOR_PER_CPU_CABINET = 4;
    /** 每台小型机计算柜维护消耗保养套件数。 */
    public static final int KIT_PER_CPU_CABINET = 1;

    /** 方块态灯值：正常（绿）。 */
    public static final int LIGHT_GREEN = 0;
    /** 方块态灯值：低寿命预警（黄）。 */
    public static final int LIGHT_YELLOW = 1;
    /** 方块态灯值：失效 / 需要更换（红）。 */
    public static final int LIGHT_RED = 2;

    /** 初始 / 维护后寿命。 */
    public static final float MAX_DURABILITY = 100.0F;

    /** 档位 → 计算柜满载寿命（秒）：T2 = 3 h，T1 = 10 h。 */
    public static double lifeSeconds(int tierKind) {
        return tierKind == ComputerTerminalTier.KIND_TRANSISTOR
                ? LIFE_SECONDS_TRANSISTOR : LIFE_SECONDS_MINICOMPUTER;
    }

    /** 寿命 → 灯状态：≤0 红；&lt;30 黄；否则绿。 */
    public static int lightOf(float durability) {
        if (durability <= 0.0F) {
            return LIGHT_RED;
        }
        if (durability < WARN_THRESHOLD) {
            return LIGHT_YELLOW;
        }
        return LIGHT_GREEN;
    }

    /** 某寿命是否「需要更换」（红柜 = 已失效）。 */
    public static boolean needsReplacement(float durability) {
        return durability <= 0.0F;
    }

    /**
     * 磨损一步：返回新寿命（0..100）。负载 0..100，只有研究推进时才调用。
     *
     * @param durability   当前寿命（0..100）
     * @param loadPercent  当前 CPU 负载 %（0..100）
     * @param lifeSeconds  该档位计算柜满载寿命（秒）
     * @param activeSeconds 本 tick 实际推进的研究秒数（&gt;0）
     */
    public static float wear(float durability, double loadPercent, double lifeSeconds,
                             double activeSeconds) {
        if (!(activeSeconds > 0) || !(lifeSeconds > 0) || durability <= 0.0F) {
            return Math.max(0.0F, durability);
        }
        double load = Math.max(0.0, Math.min(1.0, loadPercent / 100.0));
        double delta = activeSeconds * load / lifeSeconds * MAX_DURABILITY;
        float next = (float) (durability - delta);
        return Math.max(0.0F, Math.min(MAX_DURABILITY, next));
    }

    /** 维护消耗：按物品代码返回每台计算柜需要几个。 */
    public static int costOf(int itemKind) {
        return itemKind == ITEM_TRANSISTOR ? TRANSISTOR_PER_CPU_CABINET : KIT_PER_CPU_CABINET;
    }

    /** 有没有任意计算柜处于低寿命预警（0 &lt; 寿命 &lt; 30）。 */
    public static boolean anyWarning(float[] durability) {
        if (durability == null) {
            return false;
        }
        for (float d : durability) {
            if (d > 0.0F && d < WARN_THRESHOLD) {
                return true;
            }
        }
        return false;
    }

}
