/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.bootstrap.ModItems;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>人工基岩</b>（{@code unit_operations:artificial_bedrock}）—— 终局可放置方块。
 *
 * <ul>
 *   <li>外观对齐原版基岩（{@code minecraft:block/bedrock}，六面 cube_all）；</li>
 *   <li><b>仅基岩合金镐可摧毁</b>：{@link #getDestroyProgress} 只在主手为
 *       {@code unit_operations:bedrock_alloy_pickaxe} 时返回正常进度，其余工具 / 空手恒为 0；</li>
 *   <li>抗爆 3,600,000、{@code PushReaction.BLOCK}（活塞推不动）；
 *       并由数据标签 {@code minecraft:wither_immune} / {@code dragon_immune}
 *       挡住凋灵与末影龙破坏；</li>
 *   <li>基岩合金镐破坏后由战利品表掉落自身（{@code requiresCorrectToolForDrops}）。</li>
 * </ul>
 */
public class ArtificialBedrockBlock extends Block {

    public ArtificialBedrockBlock(Properties properties) {
        super(properties);
    }

    /**
     * 只有主手拿着基岩合金镐才能积累破坏进度；其他任何工具 / 空手返回 0（永远挖不动）。
     */
    @Override
    public float getDestroyProgress(BlockState state, Player player, BlockGetter level, BlockPos pos) {
        if (!isValidTool(player)) {
            return 0.0F;
        }
        return super.getDestroyProgress(state, player, level, pos);
    }

    /** 主手物品必须是基岩合金镐（其余一律无效）。 */
    public static boolean isValidTool(Player player) {
        return player.getMainHandItem().is(ModItems.BEDROCK_ALLOY_PICKAXE.get());
    }
}
