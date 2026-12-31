/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.V4ConnectedBlock;
import com.rog.unit_operations.block.V4ScreenBlock;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Set;

/**
 * <b>第四代「B · 1970s 搪瓷」31 个通用件方块 / 方块物品的注册器</b> —— 方块 id 即
 * {@code v4_beam} … {@code v4_win_quartz}（见 {@link #IDS}），方块物品同名。
 *
 * <h2>这是第四代实装的第一刀</h2>
 * <ul>
 *   <li>2026-12-25 用户拍板：<b>旧 23 核心全部抛弃、方块不再使用，统一多方块</b>
 *       （通用件 + 功能头 + 统一中控台，无专属核心方块）。本类只注册第四代通用件；
 *       旧 {@link ModMachineCores} / {@link ModMachineShapes} 的 Java 注册保留不动
 *       （避免破坏旧引用 / 自测 / 配方），但从创造栏 {@code MACHINE_CONSTRUCTION} 移除。</li>
 *   <li>每件都是整块方块（不 noOcclusion，六面画满 16³），除 {@code v4_screen} 外
 *       无 FACING、无 PALETTE、无 BlockEntity；饰面（暖瓷/军绿/钢灰/石墨/砖砌）用独立 id 表达
 *       （如 {@code v4_plinth} / {@code v4_plinth_brick}），不靠 blockstate 的 palette 属性。</li>
 *   <li><b>2026-12-31 决策 1：删除 8 个未使用的旧 {@code v4_head_*} 功能头</b>
 *       （blade / bond / carrier / ebeam / probe / scan / scope / target；39 → 31）。
 *       建筑装饰变体（v4_beam / busbar / win_* / roof_* / plinth_* / shell_* 等）全部保留。</li>
 *   <li><b>动态连纹（2026-12-25）</b>：{@link #IDS} 里 26 个有连纹面的方块注册为
 *       {@link V4ConnectedBlock}（6 个布尔属性 cn/cs/ce/cw/cu/cd → 64 个 blockstate
 *       变体 + {@code <id>_c00..c63} 模型），其余 5 个里 {@code v4_screen} 注册为
 *       {@link V4ScreenBlock}（水平四向 facing，4 变体 blockstate），另外 4 个
 *       （v4_crucible / v4_hotplate / v4_platter / v4_stage）保持普通 {@link Block}
 *       （blockstate 仍是单变体 {@code ""}）。可连纹集合见 {@link #CONNECTED_IDS}。</li>
 *   <li>资源（贴图 / 模型 / blockstate / 物品模型 / 掉落表 / lang）由
 *       {@code 工具/gen_v4_blocks_assets.py} 从 {@code 预览/第四代-机器-20261224} 的
 *       定稿生成逻辑（BASE_FACES / head_* / remap_finish）直接导出；
 *       连纹掩码贴图 / 64 态模型 / 64 变体 blockstate 由
 *       {@code 工具/gen_v4_conn_assets.py} 导出（复用预览的 {@code CONN} 平面函数）。</li>
 * </ul>
 *
 * <h2>🔴 注册 id 的写法与 {@code 工具/check_lang_keys.py}</h2>
 * <p>本类用 {@link #IDS} 字符串数组 + {@code for (String id : IDS)} 注册：
 * 判据脚本会把循环变量解析回 {@code IDS} 数组的字面量（ARRAY_DECL → lookup_array），
 * 从而看见全部 31 个方块 / 方块物品 id 并要求两份 lang 的
 * {@code block.unit_operations.<id>} 键齐全。
 * 改 id 或增删件时，{@link #IDS} 与 {@code gen_v4_blocks_assets.py} 的 {@code V4_BLOCKS}
 * 必须同步（顺序也一致：创造栏按本表顺序出）。
 */
public final class ModV4Blocks {

    private ModV4Blocks() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 方块物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /**
     * 31 个第四代方块 id（已定稿，逐字一致；顺序 = 创造栏 {@code ALL_ITEMS} 顺序）。
     * <p>🔴 与 {@code 工具/gen_v4_blocks_assets.py} 的 {@code V4_BLOCKS} 一一对应；
     * 资源 / lang 键都按这张表生成与校验。
     */
    public static final String[] IDS = {
            // ── 结构件（含饰面变体；基色：基座/柜体 = 暖瓷，重型壳 = 军绿）──
            "v4_beam",
            "v4_busbar",
            "v4_cabinet",
            "v4_cabinet_brick",
            "v4_cabinet_steel",
            "v4_conveyor",
            "v4_crucible",
            "v4_electrode",
            "v4_grille",
            // ── 功能件（无饰面）──
            "v4_hotplate",
            "v4_platter",
            // ── 基座 / 柜体 / 重型壳 / 屋面盖 · 饰面变体 ──
            "v4_plinth",
            "v4_plinth_brick",
            "v4_plinth_graphite",
            "v4_plinth_olive",
            "v4_plinth_steel",
            "v4_post",
            "v4_press_head",
            "v4_roof_brick",
            "v4_roof_graphite",
            "v4_roof_olive",
            "v4_screen",
            "v4_shell",
            "v4_shell_brick",
            "v4_shell_graphite",
            "v4_stage",
            "v4_tank",
            "v4_vent",
            // ── 三窗 ──
            "v4_win_amber",
            "v4_win_blue",
            "v4_win_quartz",
    };

    /**
     * <b>26 个可连纹方块</b>（注册为 {@link V4ConnectedBlock}）—— 来自
     * {@code 工具/gen_v4_machines_preview.py} 的 {@code LAYOUTS} 推导、
     * 且该件在 {@code CONN} 表里有连纹面的那些（与 {@code 工具/gen_v4_conn_assets.py}
     * 的 {@code EXPECTED_CONN_IDS} 逐字一致；改这里必须同时重跑生成器）。
     * <p>其余 5 个（crucible / hotplate / platter / screen / stage）里 {@code v4_screen}
     * 走 {@link V4ScreenBlock}，crucible / hotplate / platter / stage 渲染为普通 {@link Block}。
     * 连纹判定只看同方块 id（同饰面），跨机器相邻也会合并。
     */
    public static final Set<String> CONNECTED_IDS = Set.of(
            "v4_beam",
            "v4_busbar",
            "v4_cabinet",
            "v4_cabinet_brick",
            "v4_cabinet_steel",
            "v4_conveyor",
            "v4_electrode",
            "v4_grille",
            "v4_plinth",
            "v4_plinth_brick",
            "v4_plinth_graphite",
            "v4_plinth_olive",
            "v4_plinth_steel",
            "v4_post",
            "v4_press_head",
            "v4_roof_brick",
            "v4_roof_graphite",
            "v4_roof_olive",
            "v4_shell",
            "v4_shell_brick",
            "v4_shell_graphite",
            "v4_tank",
            "v4_vent",
            "v4_win_amber",
            "v4_win_blue",
            "v4_win_quartz");

    /**
     * 唯一带水平四向朝向的 v4 通用件：{@code v4_screen} 注册为 {@link V4ScreenBlock}
     * （放下面朝玩家 + 旋转；其余 30 件无属性整块）。
     */
    public static final String SCREEN_ID = "v4_screen";

    /** 全部 31 个方块（顺序 = {@link #IDS}）。 */
    public static final List<DeferredBlock<?>> ALL_BLOCKS = new ArrayList<>();

    /** 全部 31 个方块物品（顺序 = {@link #IDS}）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = new ArrayList<>();

    static {
        for (String id : IDS) {
            // 26 个连纹件 → V4ConnectedBlock（64 态）；其余 5 个 → screen（4 向）/ 普通 Block
            DeferredBlock<Block> block = BLOCKS.register(id, () -> createBlock(id));
            ALL_BLOCKS.add(block);
            ALL_ITEMS.add(ITEMS.registerSimpleBlockItem(id, block));
        }
    }

    /**
     * 按 id 造方块实例：{@link #CONNECTED_IDS} 里的是 {@link V4ConnectedBlock}，
     * {@link #SCREEN_ID}（{@code v4_screen}）是带水平四向朝向的 {@link V4ScreenBlock}，
     * 其余是普通 {@link Block}（共用同一份 {@link #properties()}）。
     *
     * @param id 方块 id（来自 {@link #IDS}）
     * @return 新方块实例（deferred supplier 每次注册调用一次）
     */
    private static Block createBlock(String id) {
        if (CONNECTED_IDS.contains(id)) {
            return new V4ConnectedBlock(properties());
        }
        if (SCREEN_ID.equals(id)) {
            return new V4ScreenBlock(properties());
        }
        return new Block(properties());
    }

    /**
     * 第四代通用件方块属性。
     * <p>参考旧通用件（{@link ModStructureBlocks#partProperties()}）：金属材质 / 需镐 /
     * 石级硬度（3.5F, 6.0F）/ 活塞推不动；<b>不</b>加 {@code noOcclusion()} ——
     * 第四代每件都是六面画满 16×16×16 的实心整块，不需要透空渲染。
     * <p>🔴 不加 {@code noLootTable()}：挖掉必须掉回自身
     * （掉落表在 {@code data/unit_operations/loot_table/blocks/<id>.json}）。
     */
    private static BlockBehaviour.Properties properties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK);
    }

    /** @return 不可变的方块列表（自测 / 创造页用） */
    public static List<DeferredBlock<?>> blocks() {
        return Collections.unmodifiableList(ALL_BLOCKS);
    }

    /** @return 不可变的物品列表（创造页用） */
    public static List<DeferredItem<?>> items() {
        return Collections.unmodifiableList(ALL_ITEMS);
    }

    /**
     * 按 id 取方块物品句柄（创造页图标 / 自测用）。
     *
     * @param id {@link #IDS} 之一（如 {@code "v4_plinth"}）
     * @return 对应的方块物品注册句柄
     * @throws IllegalArgumentException id 不在 {@link #IDS} 里
     */
    public static DeferredItem<?> item(String id) {
        for (int i = 0; i < IDS.length; i++) {
            if (IDS[i].equals(id)) {
                return ALL_ITEMS.get(i);
            }
        }
        throw new IllegalArgumentException("未知的第四代方块 id: " + id);
    }

    /**
     * 挂到 mod 总线上（由 {@link UnitOperations} 构造调用一次）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
    }
}
