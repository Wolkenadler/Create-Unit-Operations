/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.Level;

import net.neoforged.neoforge.capabilities.BlockCapability;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;

/**
 * <b>自建气体管网的能力对象（{@code unit_operations:gas_handler}）与它的适配器</b>
 * —— P2 端点对接层的唯一落点。
 *
 * <h2>🔴 为什么必须有这么一个「我们自己的」能力</h2>
 * NeoForge 的能力查询分两半：<b>登记面</b>（{@code RegisterCapabilitiesEvent}）与
 * <b>查询面</b>（{@code level.getCapability(cap, pos, side)}）。两半都<b>只认能力对象</b>。
 * 我们另开一个能力对象 ⇒
 * <ul>
 *   <li>Create 的 {@code FluidPropagator.hasFluidCapability}（逐字查
 *       {@code Capabilities.FluidHandler.BLOCK}）<b>查不到</b>我们的任何一件
 *       ⇒ 「Create 的管 / 泵接上我们的罐」这条串线路断在能力层；</li>
 *   <li>我们的管道问「邻格能不能接」，问的是<b>同一个</b>对象 ⇒ 端点侧自洽。</li>
 * </ul>
 * ⚠️ 这一条与「同一个 {@code GasHandler} 实例同时也是一个 {@code IFluidHandler}」
 * 并不矛盾：<b>能不能被 Create 看见，取决于登记面，不取决于类型</b>
 * （见 {@link GasHandler} 的类 javadoc）。
 *
 * <h2>🔴 面语义 {@code BlockCapability<GasHandler, Direction>}</h2>
 * 与 NeoForge 的流体能力同款：{@code side} = <b>被问那一面</b>；
 * {@code side == null} = 「不问面」（= 「这块方块有没有这个能力」），
 * 由各件的 provider 自己决定给不给（管网连接<b>永远带面</b>）。
 *
 * <h2>为什么 {@link #of(IFluidHandler)} 是必要的</h2>
 * 各端点 BE 的内部实现是现成的 {@code IFluidHandler}
 * （{@code FluidTank} / 分离器的三端口视图 / 分气池的 {@code SmartFluidTank} …）。
 * 造一个平行实现没有收益（见 {@link GasHandler}）⇒ 这里给出<b>唯一一处</b>
 * 「{@code IFluidHandler} → {@code GasHandler}」的适配，其余各处只调它。
 *
 * @see GasHandler 我们自己的气体能力接口
 * @see com.rog.unit_operations.block.GasConnection 查本能力的连接层真值点
 */
public final class GasHandlers {

    /** 工具类，不许实例化。 */
    private GasHandlers() {
    }

    /**
     * <b>我们自己的气体能力</b> —— 注册名 {@code unit_operations:gas_handler}，按面
     * （{@link Direction}）。
     *
     * <p>🔴 <b>它不是</b> {@code Capabilities.FluidHandler.BLOCK}，也<b>永远不许</b>
     * 退回去用它：Create 认得的只有后者。
     */
    public static final BlockCapability<GasHandler, Direction> GAS_HANDLER =
            BlockCapability.createSided(
                    ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "gas_handler"),
                    GasHandler.class);

    /**
     * <b>把现成的 {@code IFluidHandler} 适配成 {@link GasHandler}</b>（登记面的唯一入口）。
     *
     * <p>🔴 <b>{@code null} 进 ⇒ {@code null} 出</b>：各件的 provider 用 {@code null}
     * 表示「这一面不是接口」，适配器不许把这个语义吃掉（否则「不是接口的面」会变成
     * 「有接口但空」⇒ 管道在装饰面上长臂 —— 用户实机报过的那一类）。
     * <p>已经是 {@code GasHandler} 的直接原样返回（管道 BE 自己实现该接口，零包装）。
     *
     * @param inner 现成的流体能力（可为 {@code null}）
     * @return 同一本账的 {@link GasHandler}；{@code inner} 为 {@code null} 时恒 {@code null}
     */
    public static GasHandler of(IFluidHandler inner) {
        if (inner == null) {
            return null;
        }
        if (inner instanceof GasHandler already) {
            return already;
        }
        return new View(inner);
    }

    /**
     * <b>按面查我们的气体能力</b> —— 全工程问「那一格交不交气」的<b>唯一</b>写法。
     *
     * <p>🔴 {@code side} 的语义与 NeoForge 一致：<b>被问方块的那一面</b>。
     * 「从本格指向邻格」的方向要传 {@code side.getOpposite()}
     * （见 {@link com.rog.unit_operations.block.GasConnection#canConnectTo}）。
     *
     * @param level 世界（可为 {@code null}，那时恒 {@code null}）
     * @param pos   被问的方块位置
     * @param side  被问的那一面（{@code null} = 不问面）
     * @return 那一面交出的气体能力；没有 ⇒ {@code null}
     */
    public static GasHandler get(Level level, BlockPos pos, Direction side) {
        if (level == null || pos == null) {
            return null;
        }
        return level.getCapability(GAS_HANDLER, pos, side);
    }

    /**
     * <b>一个气体能力里现在装了多少气</b>（逐罐求和，mB）。
     *
     * <p>🔴 只用于「势差」这条纯算术的<b>输入</b>（{@code GasFlow.moveAmount}）——
     * 真正的搬运一律走 {@code drain} / {@code fill} 的两步式（先 SIMULATE 后 EXECUTE），
     * 本方法<b>不</b>改任何账，因此不承担守恒责任。
     *
     * @param handler 气体能力（可为 {@code null}）
     * @return 0..总容量（mB）；{@code handler} 为 {@code null} ⇒ 0
     */
    public static int amountOf(IFluidHandler handler) {
        if (handler == null) {
            return 0;
        }
        int total = 0;
        for (int i = 0; i < handler.getTanks(); i++) {
            FluidStack in = handler.getFluidInTank(i);
            if (!in.isEmpty()) {
                total += in.getAmount();
            }
        }
        return total;
    }

    /**
     * <b>一个气体能力的总容量</b>（逐罐求和，mB）。
     *
     * <p>与 {@link #amountOf} 同一把尺：两者一起喂给 {@code GasFlow.moveAmount}。
     *
     * @param handler 气体能力（可为 {@code null}）
     * @return 总容量（mB）；{@code handler} 为 {@code null} ⇒ 0
     */
    public static int capacityOf(IFluidHandler handler) {
        if (handler == null) {
            return 0;
        }
        int total = 0;
        for (int i = 0; i < handler.getTanks(); i++) {
            total += Math.max(0, handler.getTankCapacity(i));
        }
        return total;
    }

    /**
     * <b>唯一的适配器实现</b> —— 逐方法转发给被包的 {@code IFluidHandler}。
     *
     * <p>刻意做成<b>纯转发</b>（不缓存、不算账、不判气体）：它只是把「这本账」挂到
     * 我们自己的能力对象下面，任何加工都会变成第二本账。
     */
    private static final class View implements GasHandler {

        /** 被包的现成流体能力（恒非 null）。 */
        private final IFluidHandler inner;

        /**
         * @param inner 被包的流体能力（调用方已挡掉 {@code null}）
         */
        private View(IFluidHandler inner) {
            this.inner = inner;
        }

        @Override
        public int getTanks() {
            return inner.getTanks();
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            return inner.getFluidInTank(tank);
        }

        @Override
        public int getTankCapacity(int tank) {
            return inner.getTankCapacity(tank);
        }

        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            return inner.isFluidValid(tank, stack);
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            return inner.fill(resource, action);
        }

        @Override
        public FluidStack drain(FluidStack resource, FluidAction action) {
            return inner.drain(resource, action);
        }

        @Override
        public FluidStack drain(int maxDrain, FluidAction action) {
            return inner.drain(maxDrain, action);
        }
    }
}
