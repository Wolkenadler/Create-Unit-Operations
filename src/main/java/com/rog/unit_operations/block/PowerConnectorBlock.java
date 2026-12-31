/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.PowerConnectorBlockEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

import org.jetbrains.annotations.Nullable;

/**
 * <b>高压 / 特高压电力连接器（表面贴装小接线柱）</b> ——
 * 设计：{@code 预览/电力连接器-20261229/design.md} §3（第 4 版：按用户实机反馈改成仿 Create Addition 的
 * 小接线柱：HV 4 盒 · 高 7 px · 截面 4×4；UHV 5 盒 · 高 9 px · 截面 6×6）。
 *
 * <ul>
 *   <li><b>6 向 {@link #FACING}</b> = 被贴宿主方块的那一面（{@code getClickedFace().getOpposite()}，照 CA
 *       {@code SmallConnectorBlock}）；柱身沿 {@code FACING.getOpposite()} 朝外伸出，可贴在任意方块
 *       （FE 口 / 发电机 / 电池 / 机器 / 普通建筑方块）的<b>任意一面（地面 / 天花 / 四侧）</b>；</li>
 *   <li><b>blockstate x / y 旋转</b>适配 6 向（本地基形 = 柱身朝上 = {@code facing=down}，贴方块顶面）：
 *       {@code down} 无旋转 · {@code up} x=180 · {@code north} x=270 · {@code south} x=90 ·
 *       {@code west} x=270,y=270 · {@code east} x=270,y=90；</li>
 *   <li><b>小 VoxelShape</b>（按 FACING 旋转，选取 / 描边用）+ 无碰撞（properties {@code noCollission}）+
 *       {@code noOcclusion}；宿主被拆 / 不存在 → {@code canSurvive} 为假、{@code neighborChanged} 掉落自身；</li>
 *   <li>每刻由 {@link PowerConnectorBlockEntity#serverTick()} 在 6 邻上认 FE 源与受电方块（相邻即耦合）；
 *       本身不注册任何 FE 能力（不是储能、零缓存）。</li>
 * </ul>
 */
public class PowerConnectorBlock extends Block implements EntityBlock {

    /** 6 向朝向：= 被贴宿主方块的那一面（本地基形 facing=down = 柱身朝上）。 */
    public static final DirectionProperty FACING = BlockStateProperties.FACING;

    /** 两件小接线柱的本地盒表（柱身朝上 = facing=down；与预览 parts.py / 生成器同一份真值）。 */
    public static final int[][] HV_BOXES = {
            {6, 0, 6, 10, 2, 10},   // 暖瓷底座法兰 4×2
            {7, 2, 7, 9, 4, 9},     // 暖瓷柱身 2×2
            {6, 4, 6, 10, 5, 10},   // 紫铜顶帽 4×1
            {7, 5, 7, 9, 7, 9},     // 紫铜接线耳 2×2（顶面 y=7 = 导线锚点）
    };
    public static final int[][] UHV_BOXES = {
            {5, 0, 5, 11, 2, 11},   // 银灰钢底座法兰 6×2
            {6, 2, 6, 10, 6, 10},   // 暖瓷柱身 4×4
            {5, 3, 5, 11, 4, 11},   // 琥珀识别环 6×1
            {5, 6, 5, 11, 7, 11},   // 紫铜 / 金顶帽 6×1
            {6, 7, 6, 10, 9, 10},   // 紫铜 / 金接线耳 4×2（顶面 y=9 = 导线锚点）
    };

    private final PowerConnectorTier tier;
    /** 6 个朝向的选取形状（index = Direction.ordinal()）。 */
    private final VoxelShape[] shapes = new VoxelShape[Direction.values().length];

    public PowerConnectorBlock(PowerConnectorTier tier, BlockBehaviour.Properties properties) {
        super(properties);
        this.tier = tier;
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.DOWN));
        int[][] boxes = tier == PowerConnectorTier.UHV ? UHV_BOXES : HV_BOXES;
        for (Direction d : Direction.values()) {
            VoxelShape s = Shapes.empty();
            for (int[] b : boxes) {
                int[] r = rotateBox(b, d);
                s = Shapes.or(s, Shapes.box(r[0] / 16.0, r[1] / 16.0, r[2] / 16.0,
                        r[3] / 16.0, r[4] / 16.0, r[5] / 16.0));
            }
            shapes[d.ordinal()] = s.optimize();
        }
    }

    /** 本方块的电压等级（HV 16,384 FE/t / UHV 65,536 FE/t）。 */
    public PowerConnectorTier tier() {
        return tier;
    }

    /**
     * 本地基形盒（柱身朝上 = facing=down）→ 某 FACING 下的世界盒（16×16×16 格内坐标）。
     * 映射与生成器写出的 blockstate x / y 旋转逐一对应（MC {@code BlockModelRotation}：先绕 X 转 -x、再绕 Y 转 -y）：
     * <pre>
     *   DOWN  : id              （无旋转）
     *   UP    : x, 16-y, 16-z   （x=180）
     *   NORTH : x, 16-z, y      （x=270；柱身朝 +Z 南）
     *   SOUTH : x, z, 16-y      （x=90；柱身朝 -Z 北）
     *   WEST  : y, 16-z, 16-x   （x=270, y=270；柱身朝 +X 东）
     *   EAST  : 16-y, 16-z, x   （x=270, y=90；柱身朝 -X 西）
     * </pre>
     */
    public static int[] rotateBox(int[] b, Direction facing) {
        int x0 = b[0], y0 = b[1], z0 = b[2], x1 = b[3], y1 = b[4], z1 = b[5];
        // 两个对角点分别变换后取 min/max
        int[][] pts = {{x0, y0, z0}, {x1, y1, z1}};
        int[] lo = {16, 16, 16};
        int[] hi = {0, 0, 0};
        for (int[] pt : pts) {
            int x = pt[0], y = pt[1], z = pt[2];
            int nx, ny, nz;
            switch (facing) {
                case UP -> {
                    nx = x;
                    ny = 16 - y;
                    nz = 16 - z;
                }
                case NORTH -> {
                    nx = x;
                    ny = 16 - z;
                    nz = y;
                }
                case SOUTH -> {
                    nx = x;
                    ny = z;
                    nz = 16 - y;
                }
                case WEST -> {
                    nx = y;
                    ny = 16 - z;
                    nz = 16 - x;
                }
                case EAST -> {
                    nx = 16 - y;
                    ny = 16 - z;
                    nz = x;
                }
                default -> {
                    nx = x;
                    ny = y;
                    nz = z;
                }
            }
            lo[0] = Math.min(lo[0], nx);
            lo[1] = Math.min(lo[1], ny);
            lo[2] = Math.min(lo[2], nz);
            hi[0] = Math.max(hi[0], nx);
            hi[1] = Math.max(hi[1], ny);
            hi[2] = Math.max(hi[2], nz);
        }
        return new int[] {lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]};
    }

    @Override
    protected MapCodec<? extends PowerConnectorBlock> codec() {
        return simpleCodec(props -> new PowerConnectorBlock(tier, props));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new PowerConnectorBlockEntity(pos, state);
    }

    /** 仅服务端 tick（网络领队算本网输电）；客户端返回 null 不白跑。 */
    @Nullable
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        if (level.isClientSide) {
            return null;
        }
        return (lvl, pos, st, be) -> {
            if (be instanceof PowerConnectorBlockEntity connector) {
                connector.serverTick();
            }
        };
    }

    /** 放下：FACING = 点击面反向（被贴宿主方块那一面，照 CA SmallConnectorBlock）；宿主不是实体面 ⇒ 放不下。 */
    @Nullable
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Direction facing = context.getClickedFace().getOpposite();
        BlockState state = defaultBlockState().setValue(FACING, facing);
        return state.canSurvive(context.getLevel(), context.getClickedPos()) ? state : null;
    }

    /** 被贴宿主方块（{@code FACING} 侧）的对应面必须是实体面（可贴地面 / 天花 / 四侧任意实体方块）。 */
    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        Direction facing = state.getValue(FACING);
        BlockPos host = pos.relative(facing);
        return level.getBlockState(host).isFaceSturdy(level, host, facing.getOpposite());
    }

    /** 宿主被拆 / 不是实体面 → 掉落自身（线由 onRemove 清链退线）。 */
    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighborBlock,
                                   BlockPos neighborPos, boolean movedByPiston) {
        if (!level.isClientSide && !state.canSurvive(level, pos)) {
            Block.dropResources(state, level, pos);
            level.removeBlock(pos, false);
        }
        super.neighborChanged(state, level, pos, neighborBlock, neighborPos, movedByPiston);
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }

    /** 小形状（按 FACING 旋转后的柱体；选取框 / 描边）。 */
    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos,
                                  CollisionContext context) {
        return shapes[state.getValue(FACING).ordinal()];
    }

    /**
     * 手持物品右键：
     * <ul>
     *   <li>🔸 2026-12-31 线轴化：手持 <b>Create Addition 空线轴</b>（{@code createaddition:spool}）
     *       时由方块直接处理（选起点 / 断链 / 潜行拆全部）—— 空轴物品不归我们改，无法覆写它的
     *       {@code useOn}，所以在方块这一层拦截；</li>
     *   <li>其它非空手直接跳过方块默认交互，交回物品 {@code useOn}
     *       （已装导线轴 {@link PowerConnectorSpoolItem} 才能收到右键并建链）；空手才走
     *       {@link #useWithoutItem}。</li>
     * </ul>
     * 注意：NeoForge 1.21.1 的 {@code ServerPlayerGameMode#useItemOn} 在方块
     * {@code useItemOn} 返回 {@code PASS_TO_DEFAULT_BLOCK_INTERACTION} 时，会先调
     * {@code useWithoutItem}，若它消费了交互就不会再调 {@code ItemStack#useOn} ——
     * 旧实现没拦这一层，导线右键全被空手状态查询吃掉。
     */
    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
                                              Player player, InteractionHand hand, BlockHitResult hitResult) {
        if (PowerConnectorSpoolItem.isEmptySpool(stack)) {
            if (!level.isClientSide && level instanceof ServerLevel server && player instanceof ServerPlayer sp) {
                PowerConnectorInteractions.handleEmptySpoolClick(server, sp, pos, player.isShiftKeyDown());
            }
            return ItemInteractionResult.sidedSuccess(level.isClientSide);
        }
        if (!stack.isEmpty()) {
            return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;
        }
        return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
    }

    /** 空手右键：潜行 = 拆除全部链接并返还已装导线轴；否则报状态（电压等级 / 额定 / 当前 FE/t / 状态 / 链接数）。 */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
                                               BlockHitResult hitResult) {
        if (!player.getMainHandItem().isEmpty() || !player.getOffhandItem().isEmpty()) {
            return InteractionResult.PASS;
        }
        if (!level.isClientSide && level instanceof ServerLevel server && player instanceof ServerPlayer sp) {
            PowerConnectorInteractions.handleEmptyClick(server, sp, pos, player.isShiftKeyDown());
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }

    /** 拆方块：清掉该连接器的全部链接并掉落对应已装导线轴（不吞线轴）。 */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && level instanceof ServerLevel server) {
            PowerConnectorInteractions.cutAllAndRefund(server, pos, null);
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }
}
