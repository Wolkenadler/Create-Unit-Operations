/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.SortingTableBlock;
import com.rog.unit_operations.blockentity.SortingTableBlockEntity;
import com.rog.unit_operations.recipe.SortingRecipe;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * <b>30-C 低品位富集线 —— 自包含的一支注册器</b>（2026-11-23）。
 *
 * <h2>🔴 登记什么</h2>
 * <ul>
 *   <li><b>分选机</b> {@code sorting_table}：独立第 20 类机器（单方块 / 应力），
 *       方块 + 方块物品 + BE 类型；<b>不进</b> {@link ModProcessStations} /
 *       {@link com.rog.unit_operations.block.StationKind} 的 19 站口径；</li>
 *   <li><b>14 件物品</b>（{@link #ITEM_IDS}）：{@code stone_grit}、
 *       {@code tailings}、12 个 {@code low_grade_<矿>}。</li>
 * </ul>
 *
 * <h2>🔴 顺序：方块 → 物品（方块物品引用方块）→ BE 类型（引用方块）</h2>
 * 与 {@link ModMagneticPress} 同一支的形状。BE 类型的 {@code Builder.of(...)}
 * 读方块句柄，所以方块必须先注册。
 *
 * <h2>🔴 配方入口</h2>
 * <ul>
 *   <li>{@code unit_operations:sorting}（自定义类型，见 {@link SortingRecipe}）——
 *       {@code sort_stone_grit.json}；</li>
 *   <li>{@code create:crushing}（石头 → stone_grit）、
 *       {@code create:splashing}（low_grade + 水 → 既有粗矿 ×12）、
 *       {@code create:compacting}（尾矿 → 砂砾）。</li>
 * </ul>
 */
public final class ModLowGrade {

    private ModLowGrade() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** BE 类型注册器。 */
    public static final DeferredRegister<BlockEntityType<?>> BE_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /**
     * <b>本线的 14 件普通物品</b>（顺序 = 创造栏 / 自测）：
     * 石屑 → 12 个低品位矿 → 尾矿。
     *
     * <p>🔴 声明成 {@code String[]}（不是 {@code List}）：理由同
     * {@link ModOres#PRODUCT_IDS} —— {@code 工具/check_lang_keys.py}
     * 按「数组 → for 循环变量 → 注册实参」解析注册面。
     */
    public static final String[] ITEM_IDS = {
            "stone_grit",
            "low_grade_cassiterite", "low_grade_galena", "low_grade_fluorite",
            "low_grade_pyrite", "low_grade_borax", "low_grade_apatite",
            "low_grade_nickel", "low_grade_wolframite", "low_grade_ilmenite",
            "low_grade_manganese", "low_grade_cobalt", "low_grade_molybdenite",
            "tailings"};

    /** 分选机方块。 */
    public static final DeferredBlock<SortingTableBlock> SORTING_TABLE =
            BLOCKS.register("sorting_table",
                    () -> new SortingTableBlock(machineProperties()));

    /** 分选机方块物品。 */
    public static final DeferredItem<BlockItem> SORTING_TABLE_ITEM =
            ITEMS.registerSimpleBlockItem("sorting_table", SORTING_TABLE);

    /** 分选机 BE 类型。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<SortingTableBlockEntity>> BE =
            BE_TYPES.register("sorting_table",
                    () -> BlockEntityType.Builder.of(SortingTableBlockEntity::new,
                            SORTING_TABLE.get(), ModMachineConsoles.SORTING_CONSOLE.get())
                            .build(null));

    /** 14 件物品（创造栏循环）。 */
    public static final List<DeferredItem<Item>> ALL_ITEMS = new ArrayList<>();

    /** id → 物品句柄（自测 / 以后代码引用共用；注册期已填满）。 */
    public static final Map<String, DeferredItem<Item>> BY_ID;

    static {
        Map<String, DeferredItem<Item>> byId = new HashMap<>();
        for (String id : ITEM_IDS) {
            DeferredItem<Item> item = ITEMS.registerSimpleItem(id, new Item.Properties());
            ALL_ITEMS.add(item);
            byId.put(id, item);
        }
        BY_ID = Collections.unmodifiableMap(byId);
    }

    /**
     * 按 id 取本线的物品（拼错立刻炸，别静默给 null）。
     *
     * @param id {@link #ITEM_IDS} 之一
     * @return 物品句柄
     */
    public static DeferredItem<Item> item(String id) {
        DeferredItem<Item> item = BY_ID.get(id);
        if (item == null) {
            throw new IllegalArgumentException("ModLowGrade 里没有这个物品 id: " + id);
        }
        return item;
    }

    /** 金属机件口径：石级硬度 / 需镐 / 金属声 / 活塞推不动 / 非红石导体。 */
    private static BlockBehaviour.Properties machineProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK)
                .noOcclusion();   // 背面轴 / 筛床凸出格体
    }

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次）。
     * 顺序：方块 → 物品 → BE 类型。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
    }
}
