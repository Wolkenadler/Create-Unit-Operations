/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.relic;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.bootstrap.ModItems;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;

/**
 * <b>Boss 击杀掉落（附魔书方案 §7.3）</b> —— 服务端 {@link LivingDeathEvent} + 向
 * {@code ServerLevel} 直接添加 {@link ItemEntity}。
 *
 * <h2>🔴 为什么用 LivingDeathEvent 而不是 LivingDropsEvent</h2>
 * 末影龙的原生死亡路径不一定走普通的普通战利品掉落事件；统一监听 {@code LivingDeathEvent}
 * 并在死亡位置自己生成物品实体，三个 Boss 走同一条确定性路径，且不会与战利品事件
 * 重复触发（只挂这一个事件）。
 *
 * <h2>🔴 触发规则</h2>
 * <ul>
 *   <li>实体 id 仅 {@code minecraft:ender_dragon / minecraft:wither / minecraft:warden}；</li>
 *   <li>击杀者是 {@link ServerPlayer} 且该玩家尚未拿过该 Boss 首杀 →
 *       {@link RelicBossFirstKills#markFirstKill} 记账成功 → 首杀掉落
 *       （2 本专属随机 1 本 50/50 + 残卷×2）；</li>
 *   <li>其他情况（已拿过首杀 / 击杀者不是玩家）→ 重复掉落（15% 主题书 + 残卷 1 张必掉 +
 *       50% 额外 1 张），且<b>不写首杀记录</b>；</li>
 *   <li>被取消的死亡事件不处理；不设研究门禁；不每 tick 扫描。</li>
 * </ul>
 * 实际掉落表见 {@link RelicDrops}；本类只负责判定与生成物品实体。
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public final class RelicEvents {

    private RelicEvents() {
    }

    @SubscribeEvent
    public static void onLivingDeath(LivingDeathEvent event) {
        if (event.isCanceled()) {
            return;
        }
        LivingEntity entity = event.getEntity();
        if (!(entity.level() instanceof ServerLevel server)) {
            return;
        }
        String bossKey = RelicDrops.bossKey(entity.getType());
        if (bossKey == null) {
            return;
        }
        ServerPlayer killer = event.getSource().getEntity() instanceof ServerPlayer player ? player : null;
        boolean firstKill = false;
        if (killer != null) {
            firstKill = RelicBossFirstKills.get(server.getServer()).markFirstKill(killer.getUUID(), bossKey);
        }
        for (ItemStack stack : RelicDrops.rollBossDrops(
                bossKey, firstKill, server.registryAccess(), server.getRandom())) {
            spawnDrop(server, entity, stack);
        }
    }

    /** 在 Boss 死亡位置生成一个普通可拾取的物品实体。 */
    private static void spawnDrop(ServerLevel server, LivingEntity entity, ItemStack stack) {
        if (stack == null || stack.isEmpty()) {
            return;
        }
        ItemEntity item = new ItemEntity(server, entity.getX(), entity.getY() + 0.5D, entity.getZ(), stack);
        item.setDefaultPickUpDelay();
        server.addFreshEntity(item);
    }
}
