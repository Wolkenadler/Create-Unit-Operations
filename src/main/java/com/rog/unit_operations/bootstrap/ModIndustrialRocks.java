/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * <b>30-C 工业岩石</b>（2026-11-23）—— 5 种工业岩石方块 + 2 件工业岩石加工物。
 *
 * <h2>🔴 这是什么、为什么单开一支</h2>
 * 工业岩石是<b>加工件</b>（不是天然岩石、也不参与世界生成）：铅玻璃 / 硼硅玻璃块 /
 * 耐酸砖（化工陶瓷）/ 铸石 / 滑石（皂石）＋ 滑石粉 / 玄武岩纤维。它们由现有 Create
 * 工序（压床 / 搅拌 / 粉碎 / 加热）制得，定位是<b>工业建筑材料</b>（辐射屏蔽观察窗、
 * 耐热玻璃、化学池内衬、耐磨基座 / 隔热）。
 *
 * <p>照 {@link ModRocks} / {@link ModAdvancedMaterials} 的做法自包含一个方块注册器 +
 * 一个物品注册器，不往 {@link ModBlocks} / {@link ModFabItems} 里塞：这一整块可以
 * 整体摘掉，且<b>不改动 R1 五岩 / O1 十二矿 / 19 站工位计数</b>。
 *
 * <h2>🔴 方块口径</h2>
 * <ul>
 *   <li><b>铅玻璃 / 硼硅玻璃块</b>：半透明 —— {@code noOcclusion()}、不挡视线 /
 *       不窒息 / 非红石导体 / 不在其上生成生物，{@link SoundType#GLASS}，硬度 0.3；
 *       模型 {@code render_type = minecraft:translucent}。</li>
 *   <li><b>耐酸砖 / 铸石 / 滑石</b>：完整 16³ 不透明立方体，石声 / 需正确工具 /
 *       按材质定硬度与地图色，无 {@code noOcclusion}、无 BE、无 ticker。</li>
 * </ul>
 * 掉落表掉自身 + {@code survives_explosion}（{@code data/unit_operations/loot_table/blocks/}）。
 *
 * <h2>🔴 世界生成</h2>
 * <b>不新增任何世界生成</b>。12 矿 1080 + R1 948 = 2028 的密度预算保持不变；
 * 滑石粉由既有 {@code carbonatite} 粉碎副产，不另立母岩。
 *
 * <h2>🔴 声明口径</h2>
 * {@link #BLOCK_IDS} / {@link #ITEM_IDS} 必须是 {@code String[]}（不是 {@code List}）：
 * {@code 工具/check_lang_keys.py} 按「数组 → for 循环变量 → 注册实参」解析注册面；
 * 写 {@code List.of(...)} 会让它解析不出 id 而 fail-closed（exit 2）。理由与
 * {@link ModRocks#ROCK_IDS} 完全一致。
 */
public final class ModIndustrialRocks {

    private ModIndustrialRocks() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 物品注册器（5 个方块物品 + 2 件加工物）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /**
     * <b>5 种工业岩石方块</b>，顺序 = 资产生成器 / 创造栏 / 自测共用的顺序。
     * <pre>
     * lead_glass               铅玻璃（半透明 · 辐射屏蔽观察窗）
     * borosilicate_glass_block 硼硅玻璃块（半透明 · 耐热玻璃）
     * acid_resistant_brick     耐酸砖 / 化工陶瓷（化学池 / 刻蚀槽内衬）
     * cast_stone               铸石（玄武岩基 · 耐磨基座）
     * talc                     滑石 / 皂石（软岩）
     * </pre>
     */
    public static final String[] BLOCK_IDS = {
            "lead_glass", "borosilicate_glass_block", "acid_resistant_brick",
            "cast_stone", "talc"};

    /** <b>2 件工业岩石加工物</b>（同样用数组，理由见 {@link #BLOCK_IDS}）。 */
    public static final String[] ITEM_IDS = {"talc_powder", "basalt_fiber"};

    /** id → 方块句柄（只读视图；注册期已填满）。 */
    public static final Map<String, DeferredBlock<Block>> BLOCK_BY_ID;

    /** id → 方块物品句柄（只读视图）。 */
    public static final Map<String, DeferredItem<BlockItem>> BLOCK_ITEM_BY_ID;

    /** 创造栏用：5 个方块物品（顺序 = {@link #BLOCK_IDS}）。 */
    public static final List<DeferredItem<BlockItem>> BLOCK_ITEMS = new ArrayList<>();

    /** 创造栏用：2 件加工物（顺序 = {@link #ITEM_IDS}）。 */
    public static final List<DeferredItem<Item>> ITEM_ITEMS = new ArrayList<>();

    static {
        Map<String, DeferredBlock<Block>> blocks = new LinkedHashMap<>();
        Map<String, DeferredItem<BlockItem>> blockItems = new LinkedHashMap<>();
        for (String blockId : BLOCK_IDS) {
            DeferredBlock<Block> block = BLOCKS.register(blockId,
                    () -> new Block(propertiesFor(blockId)));
            DeferredItem<BlockItem> item = ITEMS.registerSimpleBlockItem(blockId, block);
            blocks.put(blockId, block);
            blockItems.put(blockId, item);
            BLOCK_ITEMS.add(item);
        }
        for (String itemId : ITEM_IDS) {
            ITEM_ITEMS.add(ITEMS.registerSimpleItem(itemId, new Item.Properties()));
        }
        BLOCK_BY_ID = Collections.unmodifiableMap(blocks);
        BLOCK_ITEM_BY_ID = Collections.unmodifiableMap(blockItems);
    }

    /** 该 id 是不是半透明玻璃件（供资产脚本 / 自测共用；不是注册白名单的唯一真相）。 */
    public static boolean isGlass(String id) {
        return "lead_glass".equals(id) || "borosilicate_glass_block".equals(id);
    }

    /**
     * 逐件属性 —— <b>每件按材质单独定</b>，木声与石声、玻璃与砖各不同。
     *
     * @param id 方块 id（必须是 {@link #BLOCK_IDS} 之一；拼错直接抛）
     */
    private static BlockBehaviour.Properties propertiesFor(String id) {
        return switch (id) {
            case "lead_glass" -> glassProperties(MapColor.COLOR_LIGHT_GRAY);
            case "borosilicate_glass_block" -> glassProperties(MapColor.COLOR_LIGHT_BLUE);
            case "acid_resistant_brick" -> BlockBehaviour.Properties.of()
                    .mapColor(MapColor.TERRACOTTA_RED)
                    .strength(2.0F, 6.0F)
                    .sound(SoundType.STONE)
                    .requiresCorrectToolForDrops();
            case "cast_stone" -> BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_BLACK)
                    .strength(3.5F, 7.0F)
                    .sound(SoundType.STONE)
                    .requiresCorrectToolForDrops();
            case "talc" -> BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_LIGHT_GRAY)
                    .strength(1.0F, 3.0F)
                    .sound(SoundType.STONE)
                    .requiresCorrectToolForDrops();
            default -> throw new IllegalArgumentException(
                    "ModIndustrialRocks 里没有这个方块 id: " + id);
        };
    }

    /**
     * 半透明玻璃件共用属性（铅玻璃 / 硼硅玻璃块）。
     * <p>🔴 {@code noOcclusion()} + 不挡视线 / 不窒息 / 非红石导体 / 不在其上生成，
     * 是「能看穿、但又不把相邻面剔除」的最小集合；模型侧还需
     * {@code render_type = minecraft:translucent}（见资产生成器）。
     */
    private static BlockBehaviour.Properties glassProperties(MapColor mapColor) {
        return BlockBehaviour.Properties.of()
                .mapColor(mapColor)
                .strength(0.3F)
                .sound(SoundType.GLASS)
                .noOcclusion()
                .isValidSpawn((state, level, pos, type) -> false)
                .isRedstoneConductor((state, level, pos) -> false)
                .isSuffocating((state, level, pos) -> false)
                .isViewBlocking((state, level, pos) -> false);
    }

    /** 按 id 取方块（配方 / 自测共用；拼错立刻炸，别静默给 null）。 */
    public static DeferredBlock<Block> block(String id) {
        DeferredBlock<Block> block = BLOCK_BY_ID.get(id);
        if (block == null) {
            throw new IllegalArgumentException("ModIndustrialRocks 里没有这个方块 id: " + id);
        }
        return block;
    }

    /**
     * 挂到 mod 总线上（由 {@link UnitOperations} 构造调用一次）。
     * <p>⚠️ 必须排在自定义配方（{@code ModRecipes}）之前：配方数据包加载时按名反查。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
    }
}
