/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.DirectionalStructurePartBlock;
import com.rog.unit_operations.block.FePortBlock;
import com.rog.unit_operations.block.LithographyControllerBlock;
import com.rog.unit_operations.block.StructurePartBlock;
import com.rog.unit_operations.block.StructureShapes;
import com.rog.unit_operations.blockentity.FePortBlockEntity;
import com.rog.unit_operations.blockentity.LithographyControllerBlockEntity;


import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.List;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;

/**
 * <b>本轮新增的 30 个静态方块</b>（光刻机 12 件结构件 + 两种竖炉 4 件结构件
 * + 重工业耐火炉 7 件结构件 + 直拉炉石墨/钢/云母 5 件结构件）的注册表 ——
 * 自包含的一份 {@link DeferredRegister}，不往 {@link ModBlocks} / {@link ModPoolBlocks} 里塞。
 *
 * <p>🔸 独立成表的好处（同 {@link ModPoolBlocks}）：这一整块（方块 + 物品 + 资产）
 * 可以整体摘掉，而不用在一张已装了两台机床的大表里做减法。
 *
 * <h2>🔴 注册口径</h2>
 * <ul>
 *   <li><b>顺序 = {@link StructureShapes#IDS}</b> —— 一张表同时管「注册哪个 id」
 *       与「用哪个形状」。循环注册而不是抄 24 遍
 *       （抄 24 遍就是给"某一行的 id 与形状对不上"留位置）；</li>
 *   <li><b>只有 5 件方向性</b>（{@link #DIRECTIONAL}）：{@code control_panel} /
 *       {@code viewport} / {@code fe_port} / {@code heat_window} / {@code mica_window}，用
 *       {@link DirectionalStructurePartBlock}
 *       （带 {@code FACING}，blockstate 4 个变体）——🔸 {@code fe_port} 走它的子类
 *       {@link FePortBlock}（2026-10-04 起多挂一个「存在性 BE」，仍带 FACING）；
 *       其余 24 件用
 *       {@link StructurePartBlock}（<b>没有</b>属性，blockstate 单变体 {@code ""}）；
 *       🔸 2026-11-21 F11b 追加的 4 件竖炉结构件属于「其余」——
 *       四向对称、无 FACING、无 BE，不加进 {@link #DIRECTIONAL}；
 *       🔸 2026-11-22 重工业耐火炉的 {@code heat_window} 是方向件（正面 = north），
 *       必须同时出现在本表与资产脚本的 {@code DIRECTIONAL} 里；其余 6 件四向对称；
 *       🔸 2026-11-22 直拉炉套件的 {@code mica_window} 同样是方向件（正面 = north），
 *       与 {@code heat_window} 口径一致；其余 4 件四向对称；
 *       🔸 2026-11-22 外挂烟囱 {@code exhaust_stack} 走 {@link ChimneyBlock}
 *       （只多客户端 {@code animateTick} 冒烟，仍无 FACING / 无 BE / 不进结构格）；</li>
 *   <li>属性取向取自「金属机件」：石级硬度 / 需镐 / 金属声 / {@code noOcclusion()}
 *       （多数模型画不满一格，去掉它邻居的面会被错误剔除）/ 活塞推不动 /
 *       非红石导体；<b>砖件</b>（{@code firebrick_base} / {@code firebrick_wall}）
 *       改走 {@link #brickProperties()}（陶瓦红 / 石声 / 石级硬度）；<b>石墨件</b>
 *       （{@code graphite_base}）改走 {@link #graphiteProperties()}
 *       （黑 / 石声 / 石级硬度）。</li>
 * </ul>
 *
 * <p>🔴 <b>{@link #DIRECTIONAL} 必须与资产脚本 {@code 工具/gen_structure_assets.py}
 * 的 {@code DIRECTIONAL} 一致</b> —— 一边给方块加 {@code FACING}、另一边 blockstate
 * 却只写单变体，症状是「放下即 missing model」。自测第 24 组按<b>写死的</b>方向性名单
 * 逐块读 blockstate 变体数，把这条钉住。
 */
public final class ModStructureBlocks {

    private ModStructureBlocks() {
    }

    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /**
     * <b>有正面的那 5 件</b>（模型的 element 盒组绕 Y 转 90° 与自身不全等）。
     * ⚠ 上一轮报告只列了 2 件、漏了 {@code fe_port} —— 判据与证据见
     * {@link DirectionalStructurePartBlock} 的类 javadoc。
     * 🔸 2026-11-22：{@code heat_window} 的正面固定在 north（暖橙云母窗），必须在这里。
     * 🔸 2026-11-22：直拉炉套件的 {@code mica_window} 同样正面 = north（冷云母竖窗）。
     */
    public static final Set<String> DIRECTIONAL =
            Set.of("control_panel", "viewport", "fe_port");

    /**
     * <b>全部 12 个方块的注册句柄</b>，顺序逐字等于 {@link StructureShapes#IDS}
     * （物品注册、创造栏、自测三处共用这一份顺序，防漂移）。
     */
    public static final List<DeferredBlock<? extends Block>> ALL = new ArrayList<>();

    /** id → 方块句柄（能力登记 / BE 类型要按 id 取具体那一件，别靠下标）。 */
    private static final Map<String, DeferredBlock<? extends Block>> BY_ID = new LinkedHashMap<>();

    static {
        for (String id : StructureShapes.IDS) {
            DeferredBlock<? extends Block> holder;
            if ("control_panel".equals(id)) {
                // 主机柜 = 光刻机控制器：带 formed 属性 + 方块光 + BE（见 LithographyControllerBlock）。
                holder = BLOCKS.register(id,
                        () -> new LithographyControllerBlock(controllerProperties(), id));
            } else if ("fe_port".equals(id)) {
                // 🔴 2026-10-04：fe_port 换成带「存在性 BE」的 FePortBlock ——
                //    创想附加的 ConnectorMode.test 先 getBlockEntity，无 BE 就恒 None
                //    ⇒ 自动模式一 FE 不输（根因见 FePortBlockEntity 的类 javadoc）。
                //    ⚠️ 只有 fe_port 走这支；viewport 仍是无 BE 的 DirectionalStructurePartBlock。
                holder = BLOCKS.register(id, () -> new FePortBlock(partProperties()));
            } else if (DIRECTIONAL.contains(id)) {
                holder = BLOCKS.register(id,
                        () -> new DirectionalStructurePartBlock(partProperties(), id));
            } else {
                holder = BLOCKS.register(id,
                        () -> new StructurePartBlock(partProperties(), id));
            }
            ALL.add(holder);
            BY_ID.put(id, holder);
        }
    }

    /**
     * 按注册 id 取方块句柄。
     *
     * @throws IllegalArgumentException id 不在 12 件里（拼错立刻炸，别静默给 null）
     */
    public static DeferredBlock<? extends Block> byId(String id) {
        DeferredBlock<? extends Block> holder = BY_ID.get(id);
        if (holder == null) {
            throw new IllegalArgumentException("ModStructureBlocks 里没有这个 id: " + id);
        }
        return holder;
    }

    /** 该 id 是不是方向件（供注册与资产口径共用；不是注册表白名单的唯一真相，见类 javadoc）。 */
    public static boolean isDirectional(String id) {
        return DIRECTIONAL.contains(id);
    }

    /**
     * 30 个方块共用的一份属性。
     * <p>🔸 取个方法而不是复制 30 遍：它们本来就该逐字相同，复制一份就是给"漂移"留位置。
     * <p>🔴 <b>不加 {@code noLootTable()}</b> —— 与机床从方块不同，这批结构件是
     * <b>玩家自己搭</b>的结构件，挖掉必须掉回一份（战利品表在
     * {@code data/unit_operations/loot_table/blocks/<id>.json}）。
     */
    public static BlockBehaviour.Properties partProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .sound(SoundType.METAL)
                .requiresCorrectToolForDrops()
                .noOcclusion()
                .pushReaction(PushReaction.BLOCK)
                .isRedstoneConductor((state, level, pos) -> false);
    }

    /**
     * <b>控制器（{@code control_panel}）专用属性</b> —— 与其余金属件逐字相同，
     * 只多一条 {@code lightLevel}：成型态（{@link LithographyControllerBlock#FORMED}）
     * 为真时自身发光 <b>15</b>，否则 0。
     *
     * <p>🔴 <b>为什么用「方块级光」而不是面级 {@code block_light}</b>：Sodium 不认
     * 面级的 {@code ExtraFaceData / block_light}（它读的是世界光照引擎里那一格的光），
     * 方块级光两者都照 ⇒ 与原版下都亮。口径同 {@code MachineLayout.lampBlockLight}。
     * <p>⚠️ 代价（与机床灯格相同、用户已接受）：它会<b>照亮周围</b>，且是「整格亮」。
     */
    public static BlockBehaviour.Properties controllerProperties() {
        return partProperties().lightLevel(
                state -> state.getValue(LithographyControllerBlock.FORMED) ? 15 : 0);
    }

    // ── 光刻机控制器的 BE 类型 ──────────────────────────────────────────────
    //   🔴 顺序：BE 类型引用方块，故 BLOCK_ENTITY_TYPES 必须在 BLOCKS 之后挂载
    //      （见 register()）。builder 的方块参数是延迟求值的 —— 在静态初始化里直接
    //      get() 会拿到 null，症状是「控制器不 tick / 没有 BE」。

    /** 光刻机控制器 BE 类型注册器。 */
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITY_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /** 光刻机控制器（{@code control_panel}）的 BE 类型。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<LithographyControllerBlockEntity>>
            LITHO_CONTROLLER =
            BLOCK_ENTITY_TYPES.register("lithography_controller",
                    () -> BlockEntityType.Builder.of(LithographyControllerBlockEntity::new,
                            byId("control_panel").get()).build(null));

    /**
     * <b>{@code fe_port}（电气接口块）的「存在性 BE」类型</b>（2026-10-04）。
     *
     * <p>🔴 <b>单开一个类型，不与 {@code viewport} 共用</b>：{@code viewport} 不需要 BE，
     * 共用一个类型就得把 viewport 也写进 {@code validBlocks}（凭空多 3 个 BE/台）。
     * 本类型的 {@code validBlocks} <b>恰好只有 fe_port 一格</b>。
     * <p>🔴 <b>它不 tick、不同步</b>：类型只负责「造出 BE」，ticker 由方块层
     * {@code EntityBlock#getTicker} 决定 —— {@link FePortBlock} 不重写它（默认 null）。
     *
     * @see FePortBlockEntity 根因（ConnectorMode.test 先 getBlockEntity）
     */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<FePortBlockEntity>>
            FE_PORT_BE =
            BLOCK_ENTITY_TYPES.register("fe_port",
                    () -> BlockEntityType.Builder.of(FePortBlockEntity::new,
                            byId("fe_port").get()).build(null));

    public static void register(IEventBus bus) {
        // 🔴 顺序不能反：BLOCKS 先注册，BE 类型的 builder 才能拿到非 null 的 control_panel。
        BLOCKS.register(bus);
        BLOCK_ENTITY_TYPES.register(bus);
    }
}
