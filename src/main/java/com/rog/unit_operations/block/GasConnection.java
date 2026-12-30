/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.gas.GasHandlers;
import com.rog.unit_operations.gas.network.GasTransportBlock;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>气体管网唯一的「谁和谁能接」真值点</b>（换皮后口径，2026-12-27）。
 *
 * <h2>两路连接判据</h2>
 * <ol>
 *   <li>邻格是<b>气体输运件</b>（{@link GasTransportBlock}：管 / 阀 / 泵 / 将来的智能管）
 *       ⇒ 还要求它<b>朝我们这一面能过流</b>（{@code canHaveFlowToward(state, opposite)}）；</li>
 *   <li>否则邻格在朝我们这一面交出<b>我们自己的</b> {@code GasHandlers.GAS_HANDLER}（端点：
 *       储气罐 / 收集室 / 机器气口 / 拓展口 …）。</li>
 * </ol>
 * 🔴 永远不查 {@code Capabilities.FluidHandler.BLOCK}、不碰 Create 的流体类。
 *
 * <p>分类：{@link #isGasPipe} = 「是输运件」；{@link #isGasDevice} = 「非输运件且交出
 * GAS_HANDLER 的端点」（单参重载保留「非输运件」这一半分类，供纯几何 / 旧判据用）。
 */
public final class GasConnection {

    private GasConnection() {
    }

    /** 邻格是不是气体输运件（管 / 阀 / 泵 / 智能管）。 */
    public static boolean isGasPipe(BlockState neighbourState) {
        return neighbourState != null
                && neighbourState.getBlock() instanceof GasTransportBlock;
    }

    /**
     * 邻格是不是「装置」（非输运件那一类）。交出 GAS_HANDLER 的完整判据见
     * {@link #isGasDevice(Level, BlockPos)}。
     */
    public static boolean isGasDevice(BlockState neighbourState) {
        return neighbourState != null && !isGasPipe(neighbourState);
    }

    /** 邻格是不是交出我们气体能力的端点件（非输运件 + {@code GAS_HANDLER} 非 null）。 */
    public static boolean isGasDevice(Level level, BlockPos neighbourPos) {
        if (level == null || neighbourPos == null) {
            return false;
        }
        BlockState state = level.getBlockState(neighbourPos);
        return state != null && !isGasPipe(state)
                && GasHandlers.get(level, neighbourPos, null) != null;
    }

    /** 纯布尔内核：两路取或。 */
    public static boolean canConnect(boolean neighbourIsGasPipe,
                                     boolean neighbourExposesGasHandler) {
        return neighbourIsGasPipe || neighbourExposesGasHandler;
    }

    /** 单连接时死端管口方向（唯一连接的反方向）；0 / 多连接 ⇒ {@code null}。 */
    public static Direction deadEndCapDirection(int refreshed, Direction onlyOpen) {
        if (refreshed == 1 && onlyOpen != null) {
            return onlyOpen.getOpposite();
        }
        return null;
    }

    /**
     * 薄封装：六臂 {@link GasPipeBlock} 邻格<b>恒可连</b>（Create {@code isPipe(state) → true}
     * 同口径）；其它输运件（阀 / 智能管 / 泵）看 {@code canHaveFlowToward(对面)}；
     * 其余看端点是否交出 {@code GAS_HANDLER}（邻格朝我们那一面）。
     *
     * <p>🔴 <b>为什么六臂管必须无条件可连（2026-12-28 修「气体管道完全用不了」）</b>：
     * 新放下的管六臂全 false、{@code CAP_DIR=none}（零连接不造 stub 臂，2026-12-26 改）⇒
     * 若这里要求邻管 {@code canHaveFlowToward(对面)}，两根悬空新管 / 往直管中段接支管（T 接）
     * 的<b>双方都读对面为 false</b> ⇒ 永远互不相连（气完全不通）。Create 的
     * {@code FluidPipeBlock.canConnectTo} 对 {@code isPipe(neighbourState)} 直接返回 true ——
     * 臂由两端各自的 {@code updateBlockState} 补齐，连接判定不依赖对面已有的臂。
     * 直管/阀/泵/智能管的面由轴 / 朝向决定（与邻居无关）⇒ 仍查 {@code canHaveFlowToward}。</p>
     */
    public static boolean canConnectTo(BlockGetter level, BlockPos neighbourPos,
                                       BlockState neighbourState, Direction side) {
        if (neighbourState == null) {
            return false;
        }
        if (neighbourState.getBlock() instanceof GasPipeBlock) {
            // 六臂管：邻格是气体管道就一定可以互连（臂由双方 updateShape 补）。
            return true;
        }
        if (neighbourState.getBlock() instanceof GasTransportBlock transport) {
            return transport.canHaveFlowToward(neighbourState, side.getOpposite());
        }
        if (level instanceof Level realLevel && !realLevel.isLoaded(neighbourPos)) {
            return false;   // 未加载区块：别为了问能力把区块同步加载起来
        }
        return canConnect(false, exposesOurGasHandler(level, neighbourPos, side));
    }

    private static boolean exposesOurGasHandler(BlockGetter level, BlockPos neighbourPos,
                                                Direction side) {
        if (!(level instanceof Level realLevel)) {
            return false;
        }
        return GasHandlers.get(realLevel, neighbourPos, side.getOpposite()) != null;
    }
}
