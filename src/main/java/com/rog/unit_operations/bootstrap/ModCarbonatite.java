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

/**
 * <b>碳酸岩（carbonatite）</b>（2026-11-23）—— 第 6 种天然岩石，单独一支。
 *
 * <h2>🔴 为什么单开，不并进 {@link ModRocks}</h2>
 * {@link ModRocks} 的 {@code ROCK_IDS} 是「R1 五岩」的唯一真值点：它同时被
 * {@code 工具/gen_rock_preview.py} 解析、被自测第 106 组逐项钉死、并且每条
 * R1 岩石都配一条 {@code rock_crush_<id>} 配方。碳酸岩本轮<b>只做世界生成
 * 入口</b>（稀土化学链在 3a 才接），没有 crush 配方；塞进 R1 会让预览与
 * 106 组把「6 岩 6 产物」当成新口径，反而制造假绿。所以自包含一支，
 * 只注册 1 个方块 + 1 个方块物品。
 *
 * <h2>🔴 构造理由（为什么它能当独居石 / 氟碳铈矿的母岩）</h2>
 * 碳酸岩是碳酸盐岩浆结晶的产物，全球最主要的稀土矿床（白云鄂博）就是
 * 碳酸岩型 REE（独居石 / 氟碳铈矿）。所以：
 * <ul>
 *   <li>{@code bastnasite_replaceables} 与 {@code monazite_replaceables}
 *       都加入 {@code unit_operations:carbonatite}；</li>
 *   <li>碳酸岩特征放在 {@code local_modifications}（早于
 *       {@code underground_ores}），保证矿石看得到它；</li>
 *   <li>它自己也替换 stone / deepslate / tuff（岩浆侵入围岩），
 *       所以 {@code carbonatite_replaceables} 用这三类。</li>
 * </ul>
 *
 * <h2>🔴 方块口径</h2>
 * 简单 {@link Block}（无 BE / 无属性 / 无 ticker）、完整 16³、石声、
 * {@code requiresCorrectToolForDrops}；硬度 3.0 / 抗爆 4.5（R1 天然岩石
 * 口径，铁镐），地图色 {@link MapColor#STONE}。掉落掉自身 + survives_explosion。
 *
 * <h2>🔴 贴图写口</h2>
 * 方块贴图 / cube_all 模型 / blockstate / 物品模型 / 掉落表全部由
 * {@code 工具/gen_rock_assets.py}（天然岩石唯一写口）产出，本类不写资源。
 */
public final class ModCarbonatite {

    private ModCarbonatite() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 物品注册器（只 1 个方块物品）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** 方块 id（只此一处；世界生成 / 标签 / 自测共用）。 */
    public static final String ID = "carbonatite";

    /** 碳酸岩方块。 */
    public static final DeferredBlock<Block> BLOCK = BLOCKS.register(ID,
            () -> new Block(BlockBehaviour.Properties.of()
                    .sound(SoundType.STONE)
                    .requiresCorrectToolForDrops()
                    .mapColor(MapColor.STONE)
                    .strength(3.0F, 4.5F)));

    /** 方块物品。 */
    public static final DeferredItem<BlockItem> ITEM =
            ITEMS.registerSimpleBlockItem(ID, BLOCK);

    /**
     * 挂到 mod 总线上（由 {@link UnitOperations} 构造调用一次）。
     * <p>⚠️ 必须排在自定义配方（{@code ModRecipes}）之前。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
    }
}
