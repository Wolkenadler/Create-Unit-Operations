/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;

/**
 * <b>新一系 v5 造型件里「无朝向、有连纹」的方块</b>（v5k_* / v5s_* 中 facing="none"
 * 且 conn 非空的件：地台 / 浸槽 / 各种连纹腔筒、炉膛、床面等）。
 *
 * <h2>🔴 6 个世界方向布尔 × 64 态</h2>
 * <ul>
 *   <li>连纹 mask 的 4 个 bit 是「该面四条边哪几条接着同件」；合起来 6 个世界方向都会
 *       影响某些面的 mask。</li>
 *   <li>属性集合：6 个布尔 {@code cn / cs / ce / cw / cu / cd}（世界方向，北/南/东/西/上/下），
 *       64 个状态；blockstate 64 变体 → {@code models/block/<id>_cNN.json}。</li>
 *   <li>状态位：cn=bit1、cs=bit2、ce=bit4、cw=bit8、cu=bit16、cd=bit32；变体键按
 *       字母序 {@code cd,ce,cn,cs,cu,cw}。与生成器
 *       {@code 工具/gen_v5_blocks_assets.py} 的 {@code PROP_BIT / variant_key} 同表。</li>
 * </ul>
 *
 * <h2>状态与邻居更新协议</h2>
 * <ol>
 *   <li><b>放置</b>：{@link #getStateForPlacement} 查 6 个邻格，邻居 {@code is(this)}
 *       （同方块 id）→ 对应方向属性置 true。</li>
 *   <li><b>邻居变化</b>：{@link #updateShape} 把该方向属性设成
 *       {@code neighborState.is(this)}；不排 tick、不写世界。</li>
 *   <li><b>旋转 / 镜像</b>：{@link #rotate} / {@link #mirror} 按方向置换 6 个属性。</li>
 * </ol>
 *
 * <p>有朝向前提的连纹件见子类 {@link V5FacingConnectedBlock}。
 *
 * <h2>碰撞 / 选择框</h2>
 * 无朝向 ⇒ 直接用 {@link V5Shapes} 里该 id 的 authored 模型盒组（父类 {@link V5Block}
 * 构造时并成 {@code VoxelShape} 缓存），连纹状态不影响几何盒子。
 */
public class V5ConnectedBlock extends V5Block {

    /** 北邻（-Z）是同件。 */
    public static final BooleanProperty CN = BooleanProperty.create("cn");
    /** 南邻（+Z）是同件。 */
    public static final BooleanProperty CS = BooleanProperty.create("cs");
    /** 东邻（+X）是同件。 */
    public static final BooleanProperty CE = BooleanProperty.create("ce");
    /** 西邻（-X）是同件。 */
    public static final BooleanProperty CW = BooleanProperty.create("cw");
    /** 上邻（+Y）是同件。 */
    public static final BooleanProperty CU = BooleanProperty.create("cu");
    /** 下邻（-Y）是同件。 */
    public static final BooleanProperty CD = BooleanProperty.create("cd");

    /**
     * 单参构造 —— 仅给 {@code simpleCodec} 兜底（未绑定 id ⇒ 整格形状）。
     *
     * @param properties 方块属性（见 {@link V5Block}）
     */
    public V5ConnectedBlock(Properties properties) {
        this(properties, null);
    }

    /**
     * 注册用构造：按 id 绑定 {@link V5Shapes} 模型盒表。
     *
     * @param properties 方块属性（见 {@link V5Block}）
     * @param id         方块注册 id（{@link V5Shapes#IDS} 之一；{@code null} = 整格兜底）
     */
    public V5ConnectedBlock(Properties properties, String id) {
        super(properties, id);
        registerDefaultState(connDefault(defaultBlockState()));
    }

    /**
     * 把 6 个连纹属性都显式置 false（默认态 = 孤立块）。
     *
     * @param state 起始状态
     * @return 六项全 false 的状态
     */
    protected static BlockState connDefault(BlockState state) {
        return state.setValue(CN, false)
                .setValue(CS, false)
                .setValue(CE, false)
                .setValue(CW, false)
                .setValue(CU, false)
                .setValue(CD, false);
    }

    /**
     * 世界方向 → 布尔属性（唯一映射入口）。
     *
     * @param direction 世界方向
     * @return 对应的 {@code cn/cs/ce/cw/cu/cd} 属性
     */
    public static BooleanProperty property(Direction direction) {
        return switch (direction) {
            case NORTH -> CN;
            case SOUTH -> CS;
            case EAST -> CE;
            case WEST -> CW;
            case UP -> CU;
            case DOWN -> CD;
        };
    }

    @Override
    protected MapCodec<? extends V5ConnectedBlock> codec() {
        return simpleCodec(V5ConnectedBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(CN, CS, CE, CW, CU, CD);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockState state = connDefault(defaultBlockState());
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        for (Direction d : Direction.values()) {
            boolean connected = level.getBlockState(pos.relative(d)).is(this);
            state = state.setValue(property(d), connected);
        }
        return state;
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighborState,
                                     LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        return state.setValue(property(direction), neighborState.is(this));
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        BlockState out = connDefault(defaultBlockState());
        for (Direction d : Direction.values()) {
            out = out.setValue(property(rotation.rotate(d)), state.getValue(property(d)));
        }
        return out;
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        BlockState out = connDefault(defaultBlockState());
        for (Direction d : Direction.values()) {
            out = out.setValue(property(mirror.mirror(d)), state.getValue(property(d)));
        }
        return out;
    }
}
