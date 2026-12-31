/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ShovelItem;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.ItemAbilities;

/**
 * 基岩合金锹 —— 带**范围采掘**（同镐）与**范围铲草径**。
 *
 * <h2>🔴 范围铲草径：潜行右键 ⇒ 一次铲出 3×3</h2>
 * <ul>
 *   <li><b>开关</b>：与范围采掘同款 —— <b>潜行</b>才展开，默认完全走原版单格；</li>
 *   <li><b>平面</b>：垂直于<b>点击面</b>的那个平面（{@link AreaShape}）；</li>
 *   <li><b>合法性</b>：照原版判定 —— 调
 *       {@code BlockState#getToolModifiedState(context, SHOVEL_FLATTEN, false)}
 *       过一遍（含其它 mod 能挂的 {@code BlockToolModificationEvent}），
 *       <b>不自己列白名单</b>；再叠加原版的"上方必须是空气"前置；</li>
 *   <li><b>结果</b>：{@code minecraft:dirt_path}（由原版返回的 BlockState 决定）。</li>
 * </ul>
 *
 * <h2>🔴 四个坑的落点</h2>
 * <ol>
 *   <li><b>不递归调 useOn 9 次</b>：中心那格交给 {@code super}（音效/粒子/耐久
 *       都<b>各只发生一次</b>），其余 8 格只调 {@code Level#setBlock} 改方块 ——
 *       它们<b>不发声、不掉耐久</b>。总耐久 = 1，与范围采掘口径一致
 *       （挖掘那边 8 格走 {@code Level#destroyBlock}，同样不掉耐久，
 *       只有中心经 {@code Item#mineBlock} 掉 1 点）。</li>
 *   <li><b>每格都过原版前置</b>：{@code above().isAir()} + 原版 flatten 判定；
 *       不满足<b>跳过</b>，绝不强行 setBlock。</li>
 *   <li><b>不需要 {@code aoeGuard} 那种守卫</b>：本路径改方块走的是
 *       {@code Level#setBlock}，它<b>不会</b>回头再触发一次
 *       {@code PlayerInteractEvent}/{@code useOn}（那是玩家输入管线才走的）。
 *       挖掘那边之所以要守卫，是因为 {@code Level#destroyBlock} 会再次触发
 *       {@code BlockEvent.BreakEvent} ⇒ 事件<b>回环</b>；右键这条没有回环。</li>
 *   <li><b>只影响锹</b>：逻辑在<b>本类</b>的 useOn 里，其它工具根本不进这段代码。</li>
 * </ol>
 */
public class BedrockAlloyShovelItem extends ShovelItem implements AreaMiner {

    public BedrockAlloyShovelItem(Tier tier, Item.Properties properties) {
        super(tier, properties);
    }

    @Override
    public int getMaxDamage(ItemStack stack) {
        return ModMaterials.DUR_SHOVEL;
    }

    /**
     * 🔴 <b>不潜行 ⇒ 原封不动地走原版</b>（这一行都不许变）；潜行时先让
     * {@code super} 按原版把<b>中心</b>铲平，再把同一平面里的其余 8 格补上。
     */
    @Override
    public InteractionResult useOn(UseOnContext context) {
        Player player = context.getPlayer();
        if (player == null || !player.isShiftKeyDown()) {
            return super.useOn(context);             // 默认单格：完全原版行为
        }

        Level level = context.getLevel();
        BlockPos clicked = context.getClickedPos();

        // 🔴 先问"中心那格按原版会不会被铲平" —— 与 super 用的是同一个调用。
        //    只有中心确实要铲平，才允许展开；否则（点的是石头/营火等）
        //    返回值交给 super 自己，我们一个字都不加。
        boolean centerFlattens = context.getClickedFace() != Direction.DOWN
                && level.getBlockState(clicked).getToolModifiedState(
                        context, ItemAbilities.SHOVEL_FLATTEN, false) != null
                && level.getBlockState(clicked.above()).isAir();

        InteractionResult result = super.useOn(context);   // 中心格：音效 + 耐久 + setBlock 全在这里
        if (!centerFlattens || !result.consumesAction()) {
            return result;
        }

        // 只在服务端改方块（与 super 一致；客户端靠服务端同步）。
        if (!level.isClientSide) {
            Direction face = context.getClickedFace();
            int axis = AreaShape.dominantAxis(face.getStepX(), face.getStepY(), face.getStepZ());
            for (int[] off : AreaShape.planeOffsets(axis)) {
                if (off[0] == 0 && off[1] == 0 && off[2] == 0) {
                    continue;                        // 中心已由 super 处理
                }
                flattenAt(level, clicked.offset(off[0], off[1], off[2]), context);
            }
        }
        return result;
    }

    /**
     * 把单格按<b>原版口径</b>铲平 —— 供中心以外的 8 格使用。
     *
     * <p>🔴 一发 {@code setBlock}，<b>不发声、不喷粒子、不掉耐久</b>：
     * 这三样整次操作只做一遍（见类注释坑 1）。
     */
    private static void flattenAt(Level level, BlockPos pos, UseOnContext origin) {
        BlockState state = level.getBlockState(pos);
        if (!level.getBlockState(pos.above()).isAir()) {
            return;                              // 原版前置：上方必须是空气
        }
        UseOnContext ctx = new UseOnContext(level, origin.getPlayer(), origin.getHand(),
                origin.getItemInHand(),
                new BlockHitResult(Vec3.atCenterOf(pos), origin.getClickedFace(), pos, false));
        BlockState flattened = state.getToolModifiedState(
                ctx, ItemAbilities.SHOVEL_FLATTEN, false);
        if (flattened == null) {
            return;                              // 原版判定：这格不归铲子管 ⇒ 跳过
        }
        level.setBlock(pos, flattened, 11);      // flags 11 = 原版 ShovelItem 同款
        level.gameEvent(GameEvent.BLOCK_CHANGE, pos,
                GameEvent.Context.of(origin.getPlayer(), flattened));
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context,
                                List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("tooltip.unit_operations.bedrock_alloy.area_mine")
                .withStyle(ChatFormatting.GRAY));
        tooltip.add(Component.translatable("tooltip.unit_operations.bedrock_alloy.area_flatten")
                .withStyle(ChatFormatting.GRAY));
    }
}
