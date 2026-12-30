/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.worldgen;

import com.mojang.serialization.Codec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.SectionPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.OreConfiguration;

/**
 * <b>{@code unit_operations:large_vein}</b>（2026-11-23）—— 大型矿脉 Feature。
 *
 * <h2>🔴 形状</h2>
 * 以放置点为球心的<b>扁椭球</b>：水平半径 {@code size}、垂直半径
 * {@code height}。归一化距离 {@code d = (dx²/size²)+(dy²/height²)+(dz²/size²)}：
 * <ul>
 *   <li>{@code d > 1}：脉外，不写；</li>
 *   <li>{@code 0.60 <= d <= 1}：<b>脉壁</b>，写 {@code wall} 岩
 *       （照原版 IRON=tuff / COPPER=granite 的脉壁语义）；</li>
 *   <li>{@code d < 0.60}：<b>内芯</b>，按 {@code richness} 概率写矿；
 *       其中 {@code raw_chance} 概率写粗矿块（照 OreVeinifier 的 2%）。</li>
 * </ul>
 * 只有当前方块命中 {@code targets}（同一套 {@code *_replaceables} 标签）
 * 才会被替换 —— 不覆盖空气 / 原版矿 / 其他岩石。
 *
 * <h2>🔴 为什么不用原版 OreVeinifier</h2>
 * 它是 {@code NoiseChunk} 内的噪声注入，<b>不能由数据包给自定义矿加条目</b>
 * （已读 1.21.1 源码：{@code OreVeinifier} 只硬编码 IRON / COPPER）。
 * 本 Feature 是数据驱动入口，配 {@code rarity_filter} 实现「大而稀有」。
 *
 * <h2>🔴 确定性与性能</h2>
 * 只用 {@link FeaturePlaceContext#random()}（世界种子派生），不新建随机源；
 * 单次最多遍历 {@code (2*size+1)²*(2*height+1)} 个格（size 7 / height 5 ≈
 * 1000 格），稀有度由 placed_feature 的 {@code rarity_filter} 控制。
 *
 * <h2>🔴 必须裁到当前区块（边界安全）</h2>
 * 世界生成时传入的是 {@code WorldGenRegion}，不是普通 Level：
 * <ul>
 *   <li>{@code WorldGenRegion.getBlockState} 直接调 {@code getChunk(x>>4, z>>4)}；
 *       该方法是包在 {@code ChunkStatus} 依赖里的 —— 请求超出
 *       {@code generationStep.directDependencies()} 的区块会抛
 *       {@code ReportedException("Requested chunk unavailable during world generation")}
 *       （1.21.1 源码 {@code server/level/WorldGenRegion.java} 第 113–146 行）；</li>
 *   <li>{@code setBlock} 先走 {@code ensureCanWrite(pos)}：区块距离超过
 *       {@code generationStep.blockStateWriteRadius()} 时返回 false
 *       （同文件第 244–275 行），越界写会被静默拒绝。</li>
 * </ul>
 * 所以这里显式把遍历裁到 {@code origin} 所在区块的 16×16 X/Z 范围；
 * 大脉跨到相邻区块的部分会被裁断 —— <b>这是预期行为</b>，与原版 feature
 * 都是区块局部的口径一致。Y 仍按 {@code minY/maxY} +
 * {@code isOutsideBuildHeight} 检查。
 *
 * <p>⚠️ {@code target.target.test(current, random)} 只对
 * {@code tag_match} / {@code block_match} 是纯谓词；若将来有人把 target 换成
 * {@code random_block_match}，它会消耗随机数，循环顺序就会影响矿脉形态。
 * 当前 14 条配置全部是 {@code tag_match}，故无此问题。
 */
public class LargeVeinFeature extends Feature<LargeVeinConfig> {

    /** 内芯 / 脉壁的归一化分界（0.60 ⇒ 外壳约 40% 厚度）。 */
    private static final double WALL_BOUNDARY = 0.60D;

    public LargeVeinFeature(Codec<LargeVeinConfig> codec) {
        super(codec);
    }

    @Override
    public boolean place(FeaturePlaceContext<LargeVeinConfig> context) {
        WorldGenLevel level = context.level();
        RandomSource random = context.random();
        BlockPos origin = context.origin();
        LargeVeinConfig config = context.config();

        int rx = config.size();
        int ry = config.height();
        int rz = config.size();
        double rx2 = (double) rx * rx;
        double ry2 = (double) ry * ry;
        double rz2 = (double) rz * rz;

        // 所有 target 共用同一个矿方块状态（O1 的 ore 配置都只有一种 state）。
        BlockState ore = config.targets().isEmpty()
                ? null : config.targets().get(0).state;
        if (ore == null) {
            return false;
        }

        // 🔴 裁到 origin 所在区块的 16×16 X/Z（见类注释：WorldGenRegion
        // 的 getChunk 越界会抛 ReportedException；setBlock 越界被静默拒绝）。
        // 跨区块的脉体在边界被裁断是预期行为。
        int chunkMinX = SectionPos.blockToSectionCoord(origin.getX()) << 4;
        int chunkMinZ = SectionPos.blockToSectionCoord(origin.getZ()) << 4;
        int chunkMaxX = chunkMinX + 15;
        int chunkMaxZ = chunkMinZ + 15;

        int placed = 0;
        // 复用同一个坐标对象（WorldGenRegion 的 getBlockState / setBlock 立即读取坐标，
        // 不持有引用；矿 / 脉壁状态也没有 BlockEntity）⇒ 不再每格 new BlockPos。
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        for (int dy = -ry; dy <= ry; dy++) {
            int y = origin.getY() + dy;
            if (y < config.minY() || y > config.maxY()
                    || level.isOutsideBuildHeight(y)) {
                continue;
            }
            for (int dx = -rx; dx <= rx; dx++) {
                int wx = origin.getX() + dx;
                if (wx < chunkMinX || wx > chunkMaxX) {
                    continue;
                }
                for (int dz = -rz; dz <= rz; dz++) {
                    int wz = origin.getZ() + dz;
                    if (wz < chunkMinZ || wz > chunkMaxZ) {
                        continue;
                    }
                    double d = (double) (dx * dx) / rx2
                            + (double) (dy * dy) / ry2
                            + (double) (dz * dz) / rz2;
                    if (d > 1.0D) {
                        continue;
                    }
                    cursor.set(wx, y, wz);
                    BlockState current = level.getBlockState(cursor);
                    boolean replaceable = false;
                    for (OreConfiguration.TargetBlockState target : config.targets()) {
                        if (target.target.test(current, random)) {
                            replaceable = true;
                            break;
                        }
                    }
                    if (!replaceable) {
                        continue;
                    }
                    if (d >= WALL_BOUNDARY) {
                        // 脉壁：主岩外侧的蚀变/充填带（tuff / granite / 方解石…）
                        level.setBlock(cursor, config.wall(), 2);
                        placed++;
                    } else if (random.nextFloat() < config.richness()) {
                        BlockState out = random.nextFloat() < config.rawChance()
                                ? config.raw() : ore;
                        level.setBlock(cursor, out, 2);
                        placed++;
                    }
                }
            }
        }
        return placed > 0;
    }
}
