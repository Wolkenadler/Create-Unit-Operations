/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.world.item.BlockItem;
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
 * <b>30-B1 稀土矿脉</b>（2026-11-23）—— 独居石 + 氟碳铈矿，2 种天然矿方块
 * 与各自的方块物品。
 *
 * <h2>🔴 为什么单开一张表，不塞进 {@link ModOres}</h2>
 * {@link ModOres} 是 O1 波次（12 种 P0/P1 矿）的登记面，它的 {@code ORE_IDS}
 * 同时是创造栏顺序、自测第 107 组与 {@code 工具/ore_design.json} 的对照表；
 * 30-B1 的数值权威是另一份 {@code 工具/phase30b_rare_earth_design.json}，
 * 而且稀土矿的母岩 / 群系 / 工具等级跟 O1 没有一一映射（两种都走钻石镐，
 * 但 O1 的钻石镐是「稀有高值」三件，语义不同）。两波分开登记，谁也别替谁
 * 排序；将来 30-B2 精制矿也不会改动这里。
 *
 * <h2>🔴 方块口径（与 O1 / R1 完全同款）</h2>
 * 简单 {@link Block}（无 BE、无属性、无 ticker）、完整不透明立方体、石声、
 * {@code requiresCorrectToolForDrops}、掉落表掉自身 + {@code survives_explosion}。
 * 唯一逐矿差异是 hardness / resistance / {@link MapColor}，数值逐字段取自
 * {@code 工具/phase30b_rare_earth_design.json}：
 * <ul>
 *   <li>独居石 {@code monazite}：花岗岩 / 石头母岩，硬度 4.0、抗爆 1200.0
 *       （与远古残骸 / 黑曜石同档，不可被 TNT 炸毁），
 *       地图色 {@link MapColor#COLOR_YELLOW}；</li>
 *   <li>氟碳铈矿 {@code bastnasite}：Create 石灰岩 / 方解石 / 石头母岩，
 *       硬度 3.5、抗爆 1200.0，地图色 {@link MapColor#TERRACOTTA_WHITE}。</li>
 * </ul>
 * 两者都进 {@code minecraft:needs_diamond_tool}（需钻石镐；钴 / 辉钼矿已升下界合金级，
 * 不在本表），<b>不</b>进
 * {@code needs_iron_tool} / {@code needs_stone_tool}（工具等级是数据包标签的事，
 * 不在 {@link #propertiesFor} 里写）。
 * <p>🔸 2026-12-31 用户拍板矿级（Q4）：两种稀土矿的抗爆由 4.5 / 4.0 改为 <b>1200.0F</b>
 * （不可被 TNT 炸毁），硬度 4.0 / 3.5 与钻石级工具等级不变。
 *
 * <h2>🔴 世界生成不在本类</h2>
 * 与 O1 一样纯数据驱动：2 组 {@code configured_feature} + {@code placed_feature}
 * + {@code neoforge/biome_modifier}、2 个自定义替换标签、1 个群系标签，
 * 路径见 {@code data/unit_operations/worldgen/}、
 * {@code data/unit_operations/neoforge/biome_modifier/} 与
 * {@code data/unit_operations/tags/}。本类只负责「方块 / 方块物品存在」。
 *
 * <h2>🔴 为什么 {@code ORE_IDS} 声明成 {@code String[]}</h2>
 * 与 {@link ModOres#ORE_IDS} 同一理由：{@code 工具/check_lang_keys.py}
 * 按「数组 → for 循环变量 → 注册实参」解析注册面；写成 {@code List.of(...)}
 * 会让它解析不出 id 而 fail-closed（exit 2）。
 */
public final class ModRareEarthOres {

    private ModRareEarthOres() {
    }

    /** 方块注册器（自包含，不碰 {@link ModOres} / {@link ModRocks} 的表）。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 物品注册器（只放 2 个方块物品；稀土产物 / 化学链由后续段负责）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /**
     * <b>2 种稀土矿</b>，顺序 = 设计 JSON 的 {@code ores[]} = 创造栏 / 自测顺序。
     * <p>🔴 顺序只在本表定义一次，别在别处重抄。
     */
    public static final String[] ORE_IDS = {"monazite", "bastnasite"};

    /** id → 矿石方块句柄（只读视图；注册期已填满）。 */
    public static final Map<String, DeferredBlock<Block>> ORE_BLOCKS;

    /** id → 矿石方块物品句柄（只读视图）。 */
    public static final Map<String, DeferredItem<BlockItem>> ORE_ITEMS;

    /** 创造栏用：2 个方块物品（顺序 = {@link #ORE_IDS}）。 */
    public static final List<DeferredItem<BlockItem>> BLOCK_ITEMS = new ArrayList<>();

    static {
        Map<String, DeferredBlock<Block>> blocks = new LinkedHashMap<>();
        Map<String, DeferredItem<BlockItem>> blockItems = new LinkedHashMap<>();
        for (String oreId : ORE_IDS) {
            DeferredBlock<Block> block = BLOCKS.register(oreId,
                    () -> new Block(propertiesFor(oreId)));
            DeferredItem<BlockItem> item = ITEMS.registerSimpleBlockItem(oreId, block);
            blocks.put(oreId, block);
            blockItems.put(oreId, item);
            BLOCK_ITEMS.add(item);
        }
        ORE_BLOCKS = Collections.unmodifiableMap(blocks);
        ORE_ITEMS = Collections.unmodifiableMap(blockItems);
    }

    /**
     * 逐件属性 —— 数值逐字段取自 {@code 工具/phase30b_rare_earth_design.json}
     * 的 {@code hardness} / {@code resistance} / {@code mapColor}。
     * 共同项：石声、需正确工具、完整方块（不给 {@code noOcclusion}）。
     * <p>🔴 <b>工具等级不在这里</b>：钻石镐由数据包标签
     * {@code minecraft:needs_diamond_tool} 决定，本方法只定采掘时间与抗爆。
     * <p>🔸 2026-12-31：两种稀土矿的 resistance = {@code 1200.0F}（不可被 TNT 炸毁）；
     * hardness 不变（4.0 / 3.5）。
     *
     * @param id 矿石 id（必须是 {@link #ORE_IDS} 之一；拼错直接抛）
     */
    private static BlockBehaviour.Properties propertiesFor(String id) {
        BlockBehaviour.Properties props = BlockBehaviour.Properties.of()
                .sound(SoundType.STONE)
                .requiresCorrectToolForDrops();
        return switch (id) {
            // 独居石：花岗岩型，硬度 4.0 不变 / 抗爆 4.5 → 1200.0（不可被 TNT 炸毁）；地图上偏黄（黄褐矿粒）
            case "monazite" ->
                    props.mapColor(MapColor.COLOR_YELLOW).strength(4.0F, 1200.0F);
            // 氟碳铈矿：石灰岩 / 方解石型，硬度 3.5 不变 / 抗爆 4.0 → 1200.0（不可被 TNT 炸毁）；地图色近白陶土
            case "bastnasite" ->
                    props.mapColor(MapColor.TERRACOTTA_WHITE).strength(3.5F, 1200.0F);
            default -> throw new IllegalArgumentException(
                    "ModRareEarthOres 里没有这个矿石 id: " + id);
        };
    }

    /**
     * 按 id 取矿石方块（世界生成 / 配方 / 自测共用；拼错立刻炸，别静默给 null）。
     */
    public static DeferredBlock<Block> block(String id) {
        DeferredBlock<Block> block = ORE_BLOCKS.get(id);
        if (block == null) {
            throw new IllegalArgumentException(
                    "ModRareEarthOres 里没有这个矿石 id: " + id);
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
