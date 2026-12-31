/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.blockentity.FePortBlockEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>{@code fe_port}（电气接口块）</b> —— 与 {@code viewport} 同形的方向性结构件，
 * 只多一件事：<b>挂一个薄 BE</b>（{@link FePortBlockEntity}），让创想附加的电力连接器
 * 能自动识别这一格（根因见该 BE 的类 javadoc）。
 *
 * <h2>🔴 为什么单开一个子类，而不是给 {@link DirectionalStructurePartBlock} 加 {@code EntityBlock}</h2>
 * {@link DirectionalStructurePartBlock} 是<b>{@code viewport} 与 {@code fe_port} 共用</b>的
 * —— 在它上面实现 {@code EntityBlock} 会<b>顺带</b>给 {@code viewport} 也挂上 BE
 * （一台机器 3 个 viewport ⇒ 凭空多 3 个 BE，零收益）；
 * 给 {@link StructurePartBlock} 加则更糟（8 件对称件、一台 52 格全挂上）。
 * 单开 {@code FePortBlock} 把爆炸半径收敛到<b>恰好一个方块</b>，谁需要 BE 谁自己开口。
 *
 * <h2>🔴 性能：0 ticker / 0 per-tick / 0 网络包（刻意不写的东西）</h2>
 * <ul>
 *   <li><b>不重写 {@link EntityBlock#getTicker}</b> —— 默认返回 {@code null}
 *       ⇒ 这一格不进 {@code blockEntityTickers}，per-tick 恰好为 0；</li>
 *   <li><b>不重写 {@code getUpdatePacket} / {@code getUpdateTag}</b> —— 默认
 *       {@code null} / 空 tag ⇒ 零网络包；</li>
 *   <li>不注册渲染器、不注册能力（FE 仍按<b>方块</b>注册在
 *       {@code ModBlockCapabilities#register} ④，面门控「只从朝外那一面」不变）。</li>
 * </ul>
 * 别因为「BE 多写点更完整」而补上这三样 —— 那会把这一格从 0 变成每 tick 有开销。
 *
 * @see FePortBlockEntity 根因与性能证据
 * @see DirectionalStructurePartBlock 朝向 / 形状 / 代理读数全部照旧继承
 */
public class FePortBlock extends DirectionalStructurePartBlock implements EntityBlock {

    public FePortBlock(Properties properties) {
        // 🔴 形状 id 逐字 "fe_port" —— 与 StructureShapes.IDS 一致（拼错会立刻抛）。
        super(properties, "fe_port");
    }

    /**
     * 造 fe_port 的存在性 BE。
     * <p>🔴 {@link EntityBlock} 的默认实现返回 {@code null} ⇒ 不重写这一格就跟以前一样
     * 「没有 BE」⇒ 创想附加连接器自动模式恒 {@code None}（静默，不崩不报错）。
     */
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new FePortBlockEntity(pos, state);
    }

    // ── 🔴 以下三样故意【不】写（见类 javadoc）：─────────────────────────────
    //    · getTicker          —— 默认 null ⇒ 0 per-tick
    //    · getUpdatePacket    —— 默认 null ⇒ 0 脏包
    //    · getUpdateTag       —— 默认空 tag ⇒ 0 首同步
}
