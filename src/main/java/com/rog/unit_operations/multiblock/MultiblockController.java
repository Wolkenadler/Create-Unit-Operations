/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.items.IItemHandler;

/**
 * <b>多方块控制器的最小公共接口</b> —— 端口方块 / 能力 provider 只认这一个，
 * 不认具体机器类。
 *
 * <h2>🔴 为什么端口不直接 import {@code MagneticPressBlockEntity}</h2>
 * 端口方块是通用的：{@code item_input_port} 在磁压机上用、以后在 22 台机器上
 * 也用。如果端口反过来 import 某一台机器的 BE，新增机器就得改端口。
 * 接口把「端口需要问控制器什么」固定下来：
 * <ul>
 *   <li>我是哪台机器（{@link #spec()}）+ 我成型没有（{@link #isStructureFormed()}）；</li>
 *   <li>输入 / 输出槽（{@link #inputItems()} / {@link #outputItems()}）；</li>
 *   <li>蓄电罐（{@link #energyStorage()}）；</li>
 *   <li>从应力端口读到的转速（{@link #kineticSpeed()}）。</li>
 * </ul>
 *
 * <h2>🔴 控制器本身不暴露物品 / FE 能力</h2>
 * 接口存在不代表控制器要在 {@code ModBlockCapabilities} 里登记。用户口径是
 * 「外部只能从端口进」⇒ 能力只登记在端口方块上，provider 再经本接口取控制器的
 * 槽 / 罐。<b>不要把控制器注册成万能口</b>，否则端口就失去意义。
 */
public interface MultiblockController {

    /**
     * <b>结构兜底重验间隔（刻）</b> = 20 刻 = 1 秒。
     *
     * <p>爆炸 / 活塞 / 其它模组直接改方块不一定发得到我们的放拆事件；
     * 每个控制器每 1 秒自己排一次核对，作为最后一道保险。
     * 23 台机器 × 每台最多 200 格 ≈ 每秒 4,600 次 {@code getBlockState}，可忽略。
     */
    int WATCHDOG_TICKS = 20;

    /** @return 本控制器的布局数据（永远非 null） */
    MachineSpec spec();

    /** @return 结构是否已成型（未成型 = 不加工、不吃电/应力） */
    boolean isStructureFormed();

    /** @return 载入后是否已经得到过一次结论性判定（未加载 ⇒ false） */
    boolean structureValidated();

    /** @return 未成型时对不上的格子数（成型时 0） */
    int structureMismatchCount();

    /** 排一次结构核对（同一 tick 多次通知只算一次）。 */
    void scheduleStructureValidation();

    /** @return 控制器方块自己的坐标 */
    BlockPos controllerPos();

    /** @return 控制器方块自己的水平朝向 */
    Direction controllerFacing();

    /**
     * @return 控制器的蓄电罐（FE 端口 provider 转交的<b>同一个实例</b>，
     *         绝不在 provider 里 new 一个新罐子）
     */
    IEnergyStorage energyStorage();

    /** @return 只暴露输入槽的物品视图（外部可插入、不可抽取） */
    IItemHandler inputItems();

    /** @return 只暴露输出槽的物品视图（外部可抽取、不可插入） */
    IItemHandler outputItems();

    /**
     * @return 从应力端口读到的转速（RPM，有符号）；端口缺失 / 未成型 ⇒ 0
     *         <p>🔴 控制器本身不是 {@code KineticBlock}；应力账记在端口网络上。
     */
    float kineticSpeed();

    /**
     * @return 本机占用的应力（SU）—— 应力端口 BE 的 {@code calculateStressApplied()}
     *         会反查控制器并返回这个值，<b>不把数值写死在端口里</b>，否则以后每台机器
     *         的应力不同就要复制一份端口 BE。
     */
    float stressApplied();

    /**
     * <b>本机是否吃 Create 应力</b>（决定 {@code machine_stress_port} 是否接轴 / 记 SU）。
     *
     * <p>🔴 2026-12-29 GAP-3：布局里所有机器都带 FE / STRESS 格，但只吃一种动力的
     * 机器不能让另一种端口「接得上但不生效」：{@code false} ⇒ 应力口
     * {@code hasShaftTowards} 恒 false（轴接不上）且 {@code calculateStressApplied()} 恒 0。
     * <p>默认 {@code true}（既有吃应力的控制器不变）；不吃应力的控制器（纯 FE 工位、
     * 电解池）覆盖为 {@code false}。
     *
     * @return 吃应力 → true
     */
    default boolean usesStress() {
        return true;
    }
}
