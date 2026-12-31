/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;

import java.util.List;

/**
 * <b>淘洗盘（{@code gold_pan}）</b> —— 前期零研究物品：对着沙 / 砂砾按住右键 1.5 s（需 3 格内有水），
 * 消耗该方块并按概率掷产物、扣 1 耐久（耐久 96）；不产出可回填尾砂（防无限循环）。
 */
public class GoldPanItem extends Item {

    public GoldPanItem(Properties properties) {
        super(properties);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        player.startUsingItem(hand);
        return InteractionResultHolder.sidedSuccess(player.getItemInHand(hand), level.isClientSide());
    }

    @Override
    public int getUseDuration(ItemStack stack, LivingEntity entity) {
        return EarlyGameBalance.PAN_USE_TICKS;
    }

    @Override
    public ItemStack finishUsingItem(ItemStack stack, Level level, LivingEntity entity) {
        if (!(entity instanceof ServerPlayer player) || level.isClientSide()) {
            return stack;
        }
        BlockHitResult hit = getPlayerPOVHitResult(level, player, ClipContext.Fluid.NONE);
        if (hit.getType() != HitResult.Type.BLOCK) {
            return stack;
        }
        BlockPos pos = hit.getBlockPos();
        BlockState state = level.getBlockState(pos);
        boolean sand = state.is(Blocks.SAND);
        boolean gravel = state.is(Blocks.GRAVEL);
        if ((!sand && !gravel) || !waterNear(level, pos)) {
            return stack;
        }
        List<EarlyGameBalance.Drop> table = gravel
                ? EarlyGameBalance.GRAVEL_DROPS : EarlyGameBalance.SAND_DROPS;
        // 消耗方块（无回填尾砂）
        level.destroyBlock(pos, false);
        for (EarlyGameBalance.Drop drop : table) {
            if (level.random.nextFloat() * 100.0F < drop.chancePercent()) {
                ResourceLocation rl = ResourceLocation.tryParse(drop.itemId());
                if (rl == null) {
                    continue;
                }
                Item item = BuiltInRegistries.ITEM.get(rl);
                if (item != null && item != Items.AIR) {
                    Block.popResource(level, pos, new ItemStack(item));
                }
            }
        }
        stack.hurtAndBreak(1, player, LivingEntity.getSlotForHand(player.getUsedItemHand()));
        return stack;
    }

    /** 目标方块周围 ±3 格内是否有水源。 */
    public static boolean waterNear(Level level, BlockPos center) {
        int r = EarlyGameBalance.PAN_WATER_RADIUS;
        for (BlockPos p : BlockPos.betweenClosed(center.offset(-r, -r, -r), center.offset(r, r, r))) {
            if (level.getFluidState(p).is(FluidTags.WATER)) {
                return true;
            }
        }
        return false;
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context,
                                List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("tooltip.unit_operations.gold_pan.1")
                .withStyle(ChatFormatting.GRAY));
        tooltip.add(Component.translatable("tooltip.unit_operations.gold_pan.2")
                .withStyle(ChatFormatting.GRAY));
    }
}
