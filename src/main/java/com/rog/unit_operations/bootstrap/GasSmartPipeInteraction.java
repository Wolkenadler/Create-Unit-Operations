/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasWrenchGestures;
import com.rog.unit_operations.blockentity.GasSmartPipeBlockEntity;
import com.rog.unit_operations.menu.ModMenus;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/**
 * <b>「潜行 + 右键智能气体管 ⇒ 打开过滤菜单」</b> —— 照 {@link SmartPipeFilterInteraction}
 * 的闸门顺序（那一处服务 Create 的方块，本处服务我们自己的 {@link GasSmartPipeBlockEntity}；
 * 不做 mixin，只用官方事件）。
 *
 * <p>闸门顺序（顺序本身就是判据的一部分）：
 * <ol>
 *   <li>只认主手；</li>
 *   <li>必须潜行；</li>
 *   <li><b>🔴 持扳手让路</b>（{@link GasWrenchGestures#holdsWrench}：潜行 + 扳手 =
 *       拆管子，由 Create {@code WrenchItem#useOn} → {@code onSneakWrenched} 接手）；</li>
 *   <li>目标那一格必须是 {@link GasSmartPipeBlockEntity}；</li>
 *   <li>两端都 {@code cancel + SUCCESS}；服务端 {@link ModMenus#openGasSmartPipeFilter}。</li>
 * </ol>
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public final class GasSmartPipeInteraction {

    private GasSmartPipeInteraction() {
    }

    @SubscribeEvent
    public static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        if (event.getHand() != InteractionHand.MAIN_HAND) {
            return;                                  // 只认主手
        }
        Player player = event.getEntity();
        if (player == null || !player.isShiftKeyDown()) {
            return;                                  // 必须潜行
        }
        if (GasWrenchGestures.holdsWrench(player)) {
            return;                                  // 🔴 扳手让路：潜行 + 扳手 = 拆管子
        }
        if (!(event.getLevel() instanceof Level level)) {
            return;
        }
        BlockEntity be = level.getBlockEntity(event.getPos());
        if (!(be instanceof GasSmartPipeBlockEntity pipe)) {
            return;                                  // 只认智能气体管
        }

        // 两端同款：cancel + SUCCESS（只阻止本地预测；服务端照常收到并开菜单）。
        event.setCanceled(true);
        event.setCancellationResult(InteractionResult.SUCCESS);

        if (!level.isClientSide && player instanceof ServerPlayer serverPlayer) {
            ModMenus.openGasSmartPipeFilter(serverPlayer, pipe);
        }
    }
}
