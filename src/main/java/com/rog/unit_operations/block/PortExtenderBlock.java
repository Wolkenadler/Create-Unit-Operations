/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.PortExtenderBlockEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;

/**
 * <b>{@code port_extender}（拓展接口）</b> —— 贴在标准端口朝外面外侧的无状态能力延长段。
 *
 * <h2>🔴 语义与朝向</h2>
 * {@code FACING} = <b>朝外主面</b>（模型 {@code north} 面 = 十字汇流），与所贴端口
 * <b>同朝向</b>；背面 = {@code FACING.getOpposite()}，宿主就在背面那一格。
 * 只有一个水平四向属性 {@code FACING}（默认 {@code north}），没有 flow / enabled 等状态，
 * 自己<b>不存</b>物品 / 流体 / 气体 / 电量，也没有任何持久化数据。
 *
 * <h2>🔴 放置口径（贴在端口朝外的面上）</h2>
 * <ol>
 *   <li>点击面是水平方向，且被点击的那一格是端口方块 / 拓展接口、其 {@code FACING}
 *       正好等于点击面 ⇒ 取 {@code FACING = 点击面}（= 与宿主同朝向）；</li>
 *   <li>否则点击面是水平方向 ⇒ 仍取 {@code FACING = 点击面}（正面朝点击面外侧）；</li>
 *   <li>点击顶 / 底面 ⇒ 回落 {@code 玩家水平朝向的反向}
 *       （与 {@link MachineReservedPortBlock} / {@link MachineFePortBlock} 同口径）。</li>
 * </ol>
 * 放置<b>不要求</b>宿主一定存在 / 是端口（可自由放置）；能力是否给由运行时链解析决定
 * （{@code ModBlockCapabilities} 的 port_extender provider）。
 *
 * <h2>🔴 能力转发（全部在 {@code ModBlockCapabilities}，不在本类）</h2>
 * 除背面外的 5 个面（正面 + 东 / 西 / 上 / 下）按宿主类型转发四类能力：
 * 物品 / 流体 / 气体 / FE。宿主链只认五类标准端口：
 * {@code item_input_port} / {@code item_output_port} / {@code machine_fe_port} /
 * {@code machine_fluid_port} / {@code machine_gas_port}；同朝向的拓展接口可级联；
 * 链长上限 32 格；任何一跳不符 ⇒ 全部能力 {@code null}。
 * 纯口径在 {@link com.rog.unit_operations.multiblock.PortExtenderChain}（零 MC import）。
 *
 * <h2>🔴 为什么加「存在性 BE」</h2>
 * 能力本身按<b>方块</b>登记（{@code registerBlock}，四类能力各一条），BE 不参与能力。
 * 但创想附加 1.7.2 的 {@code ConnectorMode.test(Level, BlockPos, Direction)} 第一件事
 * 是 {@code level.getBlockEntity(pos)}，为 null 直接 {@code None} ⇒ 若不加 BE，
 * 连接器<b>自动模式</b>永远识别不到贴在拓展接口上的 FE 口。故仿
 * {@link MachineFePortBlock} 挂一个 0 tick / 0 包的存在性 BE
 * （{@link PortExtenderBlockEntity}）。手动 Push 模式与其它能力不受此影响。
 *
 * <h2>形状</h2>
 * 与模型一致为整块 16×16×16 ⇒ 直接继承 {@code Block} 的默认形状，不重写
 * {@code getShape} / {@code getCollisionShape}。
 */
public class PortExtenderBlock extends Block implements EntityBlock {

    /** 正面（朝外主面）朝向。模型正面 = {@code north}，blockstate 四向旋转。 */
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;

    public PortExtenderBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    /** 存在性 BE（连接器自动模式的前提；0 tick / 0 包，不参与能力）。 */
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new PortExtenderBlockEntity(pos, state);
    }

    @Override
    protected MapCodec<? extends PortExtenderBlock> codec() {
        return simpleCodec(PortExtenderBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        // 🔴 只有 FACING 一个属性（blockstate 恰好 4 个变体）。
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Direction clicked = context.getClickedFace();
        if (clicked.getAxis().isHorizontal()) {
            BlockPos neighbourPos = context.getClickedPos().relative(clicked.getOpposite());
            BlockState neighbour = context.getLevel().getBlockState(neighbourPos);
            if (neighbour.hasProperty(FACING)
                    && neighbour.getValue(FACING) == clicked
                    && isPortOrExtender(neighbour.getBlock())) {
                // ① 贴在端口 / 拓展接口朝外那一面：与宿主同朝向（= 点击面）。
                return defaultBlockState().setValue(FACING, clicked);
            }
            // ② 其它水平点击面：正面朝点击面外侧。
            return defaultBlockState().setValue(FACING, clicked);
        }
        // ③ 顶 / 底面：回落玩家水平反向（与既有端口同口径）。
        return defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
    }

    /**
     * 被点击的邻居是不是「端口方块或拓展接口」（只用于放置时抄同朝向；
     * 不参与能力解析 —— 能力宿主白名单在 {@code PortExtenderChain}）。
     */
    private static boolean isPortOrExtender(Block block) {
        return block instanceof PortExtenderBlock
                || block instanceof MachineItemPortBlock
                || block instanceof MachineFePortBlock
                || block instanceof MachineStressPortBlock
                || block instanceof MachineReservedPortBlock;
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }
}
