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
 * <b>R1 岩石底座</b>（2026-11-22）—— 5 种天然岩石方块 + 5 件岩石加工产物。
 *
 * <h2>🔴 为什么独立成表</h2>
 * 这 10 件不属于 19 个工位、也不是芯片链中间物；它们是一整块可整体摘掉的
 * 「自然资源层」。参考 {@link ModStructureBlocks} / {@link ModFurnacePowerPort}
 * 的做法，自包含一个方块注册器 + 一个物品注册器，不往
 * {@link ModBlocks} / {@link ModFabItems} 里塞。
 *
 * <h2>🔴 方块口径</h2>
 * 全部是<b>简单 {@link Block}（无 BE、无属性、无 ticker）</b>，完整 16×16×16
 * 立方体（不做 {@code noOcclusion}）：石级硬度 / {@link SoundType#STONE} /
 * {@code requiresCorrectToolForDrops}。掉落表掉自身、survives_explosion。
 * <ul>
 *   <li>石英岩 / 石墨片岩 / 铝土矿：硬度 2.5~3.0，需石镐（进
 *       {@code minecraft:needs_stone_tool}）；</li>
 *   <li>高岭土 / 岩盐：软岩，木镐即可（不进 needs_stone_tool）。</li>
 * </ul>
 *
 * <h2>🔴 产物口径</h2>
 * 5 件普通物品（盐 / 耐火粘土 / 石墨粉 / 铝土粉 / 氧化铝）。它们由
 * {@code create:crushing} / {@code create:mixing} / {@code create:compacting}
 * 产出或消耗，配方 JSON 在 {@code data/unit_operations/recipe/rock_*.json}。
 *
 * <h2>🔴 世界生成</h2>
 * 全部数据驱动，<b>不写 Java 生成器</b>：5 组
 * {@code configured_feature} + {@code placed_feature} +
 * {@code neoforge/biome_modifier}，路径见
 * {@code data/unit_operations/worldgen/} 与
 * {@code data/unit_operations/neoforge/biome_modifier/}。
 */
public final class ModRocks {

    private ModRocks() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 物品注册器（5 个方块物品 + 5 件产物）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /**
     * <b>5 种天然岩石</b>，顺序 = 世界生成 / 创造栏 / 自测共用的顺序。
     * 顺序只在本表定义一次，别在别处重抄。
     * <p>🔴 声明成 {@code String[]}（不是 {@code List}）：{@code 工具/check_lang_keys.py}
     * 按「数组 → for 循环变量 → 注册实参」解析注册面；写 {@code List.of(...)} 会让
     * 它解析不出 id 而 fail-closed（exit 2）。
     */
    public static final String[] ROCK_IDS = {
            "quartzite", "kaolin", "graphite_schist", "halite", "bauxite"};

    /** <b>5 件岩石加工产物</b>（同样用数组，理由见 {@link #ROCK_IDS}）。 */
    public static final String[] PRODUCT_IDS = {
            "salt", "refractory_clay", "graphite_powder", "bauxite_dust", "alumina"};

    /** id → 岩石方块句柄（只读视图；注册期已填满）。 */
    public static final Map<String, DeferredBlock<Block>> ROCK_BLOCKS;

    /** id → 岩石方块物品句柄（只读视图）。 */
    public static final Map<String, DeferredItem<BlockItem>> ROCK_ITEMS;

    /** 创造栏用：5 个方块物品（顺序 = {@link #ROCK_IDS}）。 */
    public static final List<DeferredItem<BlockItem>> BLOCK_ITEMS = new ArrayList<>();

    /** 创造栏用：5 件产物（顺序 = {@link #PRODUCT_IDS}）。 */
    public static final List<DeferredItem<Item>> PRODUCT_ITEMS = new ArrayList<>();

    static {
        Map<String, DeferredBlock<Block>> blocks = new LinkedHashMap<>();
        Map<String, DeferredItem<BlockItem>> blockItems = new LinkedHashMap<>();
        for (String rockId : ROCK_IDS) {
            DeferredBlock<Block> block = BLOCKS.register(rockId,
                    () -> new Block(propertiesFor(rockId)));
            DeferredItem<BlockItem> item = ITEMS.registerSimpleBlockItem(rockId, block);
            blocks.put(rockId, block);
            blockItems.put(rockId, item);
            BLOCK_ITEMS.add(item);
        }
        for (String productId : PRODUCT_IDS) {
            PRODUCT_ITEMS.add(ITEMS.registerSimpleItem(productId, new Item.Properties()));
        }
        ROCK_BLOCKS = Collections.unmodifiableMap(blocks);
        ROCK_ITEMS = Collections.unmodifiableMap(blockItems);
    }

    /**
     * 逐件属性 —— <b>每件按材质单独定</b>，不给 5 件套一份模板（那会让软岩与
     * 硬岩的采掘手感一样）。共同项：石声、需正确工具、完整方块。
     *
     * @param id 岩石 id（必须是 {@link #ROCK_IDS} 之一；拼错直接抛）
     */
    private static BlockBehaviour.Properties propertiesFor(String id) {
        BlockBehaviour.Properties props = BlockBehaviour.Properties.of()
                .sound(SoundType.STONE)
                .requiresCorrectToolForDrops();
        return switch (id) {
            case "quartzite" -> props.mapColor(MapColor.QUARTZ).strength(2.5F, 6.0F);
            case "kaolin" -> props.mapColor(MapColor.CLAY).strength(1.2F, 3.0F);
            case "graphite_schist" ->
                    props.mapColor(MapColor.COLOR_BLACK).strength(3.0F, 6.0F);
            case "halite" -> props.mapColor(MapColor.TERRACOTTA_WHITE).strength(1.5F, 3.0F);
            case "bauxite" ->
                    props.mapColor(MapColor.TERRACOTTA_ORANGE).strength(3.0F, 6.0F);
            default -> throw new IllegalArgumentException("ModRocks 里没有这个岩石 id: " + id);
        };
    }

    /**
     * 按 id 取岩石方块（世界生成 / 配方 / 自测共用；拼错立刻炸，别静默给 null）。
     */
    public static DeferredBlock<Block> block(String id) {
        DeferredBlock<Block> block = ROCK_BLOCKS.get(id);
        if (block == null) {
            throw new IllegalArgumentException("ModRocks 里没有这个岩石 id: " + id);
        }
        return block;
    }

    /**
     * 挂到 mod 总线上（由 {@link UnitOperations} 构造调用一次）。
     * 顺序：方块 → 物品（方块物品引用方块）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
    }
}
