/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.worldgen;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.feature.configurations.FeatureConfiguration;
import net.minecraft.world.level.levelgen.feature.configurations.OreConfiguration;

import java.util.List;

/**
 * <b>大型矿脉配置</b>（2026-11-23）—— 照原版 {@code OreVeinifier} 的口径抽象出的
 * 数据驱动参数：大尺度椭球脉体 + 主矿 + 稀有粗矿块 + 外圈脉壁填充岩。
 *
 * <h2>🔴 为什么不是 {@code minecraft:ore} / {@code scattered_ore}</h2>
 * 原版 1.21.1 的大铁矿脉 / 大铜矿脉是 {@code OreVeinifier}，在
 * {@code NoiseChunk} 里按噪声直接注入，<b>没有 configured feature 入口</b>，
 * 数据包无法给自定义矿加条目（已读源码核实）。{@code minecraft:ore} 只是
 * 16³ 内的小团块，{@code scattered_ore} 是 ±7 内撒点，都不是「大而稀有」。
 * 所以这里写一个自定义 {@code unit_operations:large_vein} Feature，
 * 用椭球体近似 OreVeinifier 的「大脉 + 脉壁」形状；每种矿一条配置。
 *
 * <h2>字段</h2>
 * <ul>
 *   <li>{@code size}：水平半径（1–32），{@code height}：垂直半径（1–24）；</li>
 *   <li>{@code richness}：内芯填充概率（0–1，OreVeinifier 的 MIN/MAX_RICHNESS
 *       对应 0.1–0.3；这里取 0.30–0.35，略富以便玩家找得到）；</li>
 *   <li>{@code min_y}/{@code max_y}：脉体垂直夹取，超出即不写块；</li>
 *   <li>{@code raw_chance}：内芯改放粗矿块的概率（照 OreVeinifier 的
 *       {@code CHANCE_OF_RAW_ORE_BLOCK = 0.02}）；</li>
 *   <li>{@code wall}：外圈脉壁填充岩（照 IRON=tuff / COPPER=granite 的语义）；</li>
 *   <li>{@code raw}：粗矿块状态。O1 的 12 矿没有「粗矿块」方块形态，
 *       数据里先填矿方块本身（视觉等同）；将来补 raw 块时只改 JSON；</li>
 *   <li>{@code targets}：可被替换的母岩，复用各矿同一套
 *       {@code *_replaceables} 标签（含 R1 岩石 / 碳酸岩）。</li>
 * </ul>
 */
public record LargeVeinConfig(int size, int height, float richness,
                             int minY, int maxY, float rawChance,
                             BlockState wall, BlockState raw,
                             List<OreConfiguration.TargetBlockState> targets)
        implements FeatureConfiguration {

    /** JSON 编解码（字段名见类注释；全部必填，避免默认值把构造参数写错）。 */
    public static final Codec<LargeVeinConfig> CODEC =
            RecordCodecBuilder.create(instance -> instance.group(
                    Codec.intRange(1, 32).fieldOf("size")
                            .forGetter(LargeVeinConfig::size),
                    Codec.intRange(1, 24).fieldOf("height")
                            .forGetter(LargeVeinConfig::height),
                    Codec.floatRange(0.0F, 1.0F).fieldOf("richness")
                            .forGetter(LargeVeinConfig::richness),
                    Codec.INT.fieldOf("min_y").forGetter(LargeVeinConfig::minY),
                    Codec.INT.fieldOf("max_y").forGetter(LargeVeinConfig::maxY),
                    Codec.floatRange(0.0F, 1.0F).fieldOf("raw_chance")
                            .forGetter(LargeVeinConfig::rawChance),
                    BlockState.CODEC.fieldOf("wall")
                            .forGetter(LargeVeinConfig::wall),
                    BlockState.CODEC.fieldOf("raw")
                            .forGetter(LargeVeinConfig::raw),
                    OreConfiguration.TargetBlockState.CODEC.listOf()
                            .fieldOf("targets")
                            .forGetter(LargeVeinConfig::targets)
            ).apply(instance, LargeVeinConfig::new));
}
