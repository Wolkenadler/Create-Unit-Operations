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
 * <b>O1 世界生成矿石</b>（2026-11-22）—— 12 种天然矿方块 + 各自的方块物品，
 * 外加第二阶段的 32 件加工产物（普通物品，见 {@link #PRODUCT_IDS}）。
 *
 * <h2>🔴 为什么独立成表</h2>
 * 这 12 件不属于 19 个工位、也不是芯片链中间物；它们和 {@link ModRocks} 一样，
 * 是一整块可整体摘掉的「自然资源层」。照 {@link ModRocks} / {@link ModStructureBlocks}
 * 的做法，自包含一个方块注册器 + 一个物品注册器，不往 {@link ModBlocks} /
 * {@link ModFabItems} 里塞。R1 是岩石、O1 是矿石，两张表各管各的：
 * 岩石是世界生成的母岩，矿石是母岩里的矿点，谁也别替谁注册。
 *
 * <h2>🔴 方块口径</h2>
 * 全部是<b>简单 {@link Block}（无 BE、无属性、无 ticker）</b>，完整 16×16×16
 * 立方体（不做 {@code noOcclusion}）：石声 / {@code requiresCorrectToolForDrops} /
 * 按矿定 hardness（采掘时间）、resistance（抗爆）与 {@link MapColor}（地图色）。
 * 掉落表掉自身、{@code survives_explosion}，与 R1 岩石一致。
 * <ul>
 *   <li>硼砂：软蒸发岩，木镐即可（<b>不</b>进任何 {@code needs_*_tool} 标签）；</li>
 *   <li>锡石 / 方铅矿 / 萤石 / 硫铁矿 / 磷灰石 / 镍 / 钛铁矿 / 锰：需铁镐
 *       （进 {@code minecraft:needs_iron_tool}）；</li>
 *   <li>钨锰铁矿：稀有高值，需钻石镐（进 {@code minecraft:needs_diamond_tool}）；</li>
 *   <li>钴 / 辉钼矿：需下界合金镐（进 {@code minecraft:needs_netherite_tool}；
 *       {@code minecraft:needs_diamond_tool} 通过 {@code #minecraft:needs_netherite_tool} 间接包含它们，
 *       钻石镐由 {@code incorrect_for_diamond_tool} 拦下）。</li>
 * </ul>
 * <p>🔸 2026-12-31 用户拍板矿级（Q1/Q2/Q5/Q6）：钴 / 辉钼矿升为下界合金级（钨锰铁矿仍为钻石级）；
 * 钨锰铁矿 / 钴 / 辉钼矿的抗爆统一改为 <b>{@code 1200.0F}</b>（与远古残骸 / 黑曜石同档，
 * 不可被 TNT 炸毁），硬度保持 4.5 / 4.0 / 3.5 不变。分选的低品位产出
 * （{@code SortingBalance} 的钨锰铁矿 / 钴 / 辉钼矿）<b>照旧保留、未删未改</b>。
 *
 * <h2>🔴 为什么没有 BE / ticker / 渲染器</h2>
 * 矿石是纯装饰性世界生成方块：不接受物品、不耗能、不产气，右键与普通石头同义。
 * 给它挂 BE 只会白占内存、还要额外维护能力注册；{@code noOcclusion} 也会让
 * 贴图在相邻方块边缘出现镂空透视。<b>「完整不透明立方体 + 无 BE」就是它的全部行为。</b>
 *
 * <h2>🔴 世界生成</h2>
 * 全部数据驱动，<b>不写 Java 生成器</b>：12 组
 * {@code configured_feature} + {@code placed_feature} +
 * {@code neoforge/biome_modifier}，路径见
 * {@code data/unit_operations/worldgen/} 与
 * {@code data/unit_operations/neoforge/biome_modifier/}（另由 worldgen 批次落盘）。
 * 本类只负责「方块 / 产物存在」，不参与替换标签 / 密度 / 群系。
 */
public final class ModOres {

    private ModOres() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 物品注册器（12 个方块物品 + 32 件加工产物）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /**
     * <b>12 种矿石</b>，顺序 = 世界生成 / 创造栏 / 自测共用的顺序
     * （与 {@code 工具/ore_design.json} 的 {@code ores[]} 一致）。顺序只在本表定义一次，
     * 别在别处重抄。
     * <p>🔴 声明成 {@code String[]}（不是 {@code List}）：{@code 工具/check_lang_keys.py}
     * 按「数组 → for 循环变量 → 注册实参」解析注册面；写 {@code List.of(...)} 会让
     * 它解析不出 id 而 fail-closed（exit 2）。
     */
    public static final String[] ORE_IDS = {
            "cassiterite", "galena", "fluorite", "pyrite",
            "borax", "apatite", "nickel", "wolframite",
            "ilmenite", "manganese", "cobalt", "molybdenite"};

    /**
     * <b>O1 第二阶段的 32 件加工产物</b>（普通物品，无方块形态），顺序 =
     * {@code 工具/ore_design.json} 的 {@code products[]}（也是创造栏 / 加工链的顺序）。
     *
     * <p>🔴 声明成 {@code String[]}（不是 {@code List}）：理由同 {@link #ORE_IDS} ——
     * {@code 工具/check_lang_keys.py} 按「数组 → for 循环变量 → 注册实参」解析注册面。
     *
     * <p>🔴 <b>唯一一处偏离 spec 的 id</b>：spec 里硼砂产物的 id 写作 {@code borax}，
     * 但本表第 5 个矿石方块已经叫 {@code borax}（它的方块物品也占用了
     * {@code unit_operations:borax} 这个物品 id）。方块物品与普通物品同属
     * {@code ITEMS} 注册器，同名会在注册期直接冲突，所以产物改注册为
     * {@code borax_dust}（显示名仍是「硼砂 / Borax」）。下游写配方时请用
     * {@code unit_operations:borax_dust}。
     */
    public static final String[] PRODUCT_IDS = {
            "crushed_cassiterite", "tin_nugget", "tin_ingot",
            "crushed_galena", "lead_nugget", "lead_ingot",
            "silver_nugget", "silver_ingot", "solder_ingot",
            "crushed_fluorite", "fluorite_dust", "crushed_pyrite", "sulfur_dust",
            "crushed_borax", "borax_dust", "crushed_apatite", "phosphate_rock",
            "crushed_nickel", "nickel_nugget", "nickel_ingot",
            "crushed_wolframite", "tungsten_concentrate",
            "crushed_ilmenite", "titanium_dioxide",
            "crushed_manganese", "manganese_nugget", "manganese_ingot",
            "crushed_cobalt", "cobalt_nugget", "cobalt_ingot",
            "crushed_molybdenite", "molybdenum_concentrate"};

    /** id → 矿石方块句柄（只读视图；注册期已填满）。 */
    public static final Map<String, DeferredBlock<Block>> ORE_BLOCKS;

    /** id → 矿石方块物品句柄（只读视图）。 */
    public static final Map<String, DeferredItem<BlockItem>> ORE_ITEMS;

    /** 创造栏用：12 个方块物品（顺序 = {@link #ORE_IDS}）。 */
    public static final List<DeferredItem<BlockItem>> BLOCK_ITEMS = new ArrayList<>();

    /** 创造栏用：32 件加工产物（顺序 = {@link #PRODUCT_IDS}）。 */
    public static final List<DeferredItem<Item>> PRODUCT_ITEMS = new ArrayList<>();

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
        for (String productId : PRODUCT_IDS) {
            PRODUCT_ITEMS.add(ITEMS.registerSimpleItem(productId, new Item.Properties()));
        }
        ORE_BLOCKS = Collections.unmodifiableMap(blocks);
        ORE_ITEMS = Collections.unmodifiableMap(blockItems);
    }

    /**
     * 逐件属性 —— <b>每件按矿种单独定</b>（数值取自 {@code 工具/ore_design.json} 的
     * {@code hardness} / {@code resistance} / {@code mapColor}），不给 12 件套一份
     * 模板（那会让软脉与硬脉的采掘手感一样）。共同项：石声、需正确工具、完整方块。
     * <p>🔴 <b>工具等级不在这里</b>：木/铁/钻石镐的层级由数据包标签
     * （{@code minecraft:needs_iron_tool} / {@code needs_diamond_tool} /
     * {@code needs_netherite_tool}）决定，本方法只定 hardness / resistance（采掘时间与抗爆）。
     * <p>🔸 2026-12-31：钨锰铁矿 / 钴 / 辉钼矿的 resistance = {@code 1200.0F}
     * （不可被 TNT 炸毁）；hardness 不变（4.5 / 4.0 / 3.5）。
     *
     * @param id 矿石 id（必须是 {@link #ORE_IDS} 之一；拼错直接抛）
     */
    private static BlockBehaviour.Properties propertiesFor(String id) {
        BlockBehaviour.Properties props = BlockBehaviour.Properties.of()
                .sound(SoundType.STONE)
                .requiresCorrectToolForDrops();
        return switch (id) {
            case "cassiterite" -> props.mapColor(MapColor.STONE).strength(3.0F, 3.0F);
            case "galena" -> props.mapColor(MapColor.DEEPSLATE).strength(3.5F, 3.5F);
            case "fluorite" -> props.mapColor(MapColor.COLOR_PURPLE).strength(2.5F, 3.0F);
            case "pyrite" -> props.mapColor(MapColor.COLOR_YELLOW).strength(3.0F, 3.0F);
            case "borax" -> props.mapColor(MapColor.TERRACOTTA_WHITE).strength(2.0F, 2.5F);
            case "apatite" -> props.mapColor(MapColor.COLOR_CYAN).strength(3.0F, 3.0F);
            case "nickel" -> props.mapColor(MapColor.DEEPSLATE).strength(3.5F, 3.5F);
            // 钨锰铁矿：高级矿，钻石级；硬度 4.5 不变，抗爆 5.0 → 1200.0（不可被 TNT 炸毁）
            case "wolframite" -> props.mapColor(MapColor.COLOR_BLACK).strength(4.5F, 1200.0F);
            case "ilmenite" -> props.mapColor(MapColor.COLOR_BLACK).strength(3.5F, 3.5F);
            case "manganese" -> props.mapColor(MapColor.COLOR_BLACK).strength(3.0F, 3.0F);
            // 钴：高级矿，下界合金级；硬度 4.0 不变，抗爆 4.5 → 1200.0（不可被 TNT 炸毁）
            case "cobalt" -> props.mapColor(MapColor.COLOR_PINK).strength(4.0F, 1200.0F);
            // 辉钼矿：高级矿，下界合金级；硬度 3.5 不变，抗爆 4.0 → 1200.0（不可被 TNT 炸毁）
            case "molybdenite" ->
                    props.mapColor(MapColor.COLOR_LIGHT_BLUE).strength(3.5F, 1200.0F);
            default -> throw new IllegalArgumentException("ModOres 里没有这个矿石 id: " + id);
        };
    }

    /**
     * 按 id 取矿石方块（世界生成 / 配方 / 自测共用；拼错立刻炸，别静默给 null）。
     */
    public static DeferredBlock<Block> block(String id) {
        DeferredBlock<Block> block = ORE_BLOCKS.get(id);
        if (block == null) {
            throw new IllegalArgumentException("ModOres 里没有这个矿石 id: " + id);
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
