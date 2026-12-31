/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.mixin;

import com.rog.unit_operations.enchant.SculkSilence;

import net.minecraft.core.Holder;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.level.gameevent.GameEventDispatcher;
import net.minecraft.world.phys.Vec3;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/**
 * <b>幽匿静默 {@code sculk_silence}：符合条件时阻止振动事件进入 {@code GameEventDispatcher}（完全静默）</b>。
 *
 * <p>锚点：1.21.1 / NeoForge 21.1.250 的 {@code ServerLevel#gameEvent(Holder, Vec3, GameEvent.Context)}：
 * 先 {@code CommonHooks.onVanillaGameEvent(...)}（NeoForge 的 {@code VanillaGameEvent}，保持原样触发，
 * 其它模组监听者仍看到原始事件），随后调用
 * {@code this.gameEventDispatcher.post(event, pos, context)}。
 * 这里只 {@code @Redirect} 最后这次 {@code post}：
 * <ul>
 *   <li>{@link SculkSilence#shouldSilence(ServerLevel, Holder, GameEvent.Context)} 返回 {@code true}
 *       （服务端潜行玩家、靴/腿任一带有「幽匿静默」、事件为 {@code step} / {@code block_open} /
 *       {@code block_destroy}，且该玩家距上次静默已满 20 刻）→ <b>直接 return，不调用 post</b>：
 *       幽匿传感器 / 校频传感器 / 尖啸体 / 监守者的振动监听都收不到这次振动；</li>
 *   <li>否则原样调用 {@code dispatcher.post(event, position, context)}，零行为变化。</li>
 * </ul>
 * 不改 {@code GameEventDispatcher} 本身、不替换全局注册的 {@code GameEvent}、不改监听半径 / 频率；
 * 非潜行、其它实体、其它事件（含 {@code shriek}）与监守者直接检测均不受影响。
 * 完整语义与边界见 {@link SculkSilence} 类注释。
 */
@Mixin(ServerLevel.class)
public abstract class SculkSilenceServerLevelMixin {

    @Redirect(
            method = "gameEvent(Lnet/minecraft/core/Holder;Lnet/minecraft/world/phys/Vec3;Lnet/minecraft/world/level/gameevent/GameEvent$Context;)V",
            at = @At(
                    value = "INVOKE",
                    target = "Lnet/minecraft/world/level/gameevent/GameEventDispatcher;post(Lnet/minecraft/core/Holder;Lnet/minecraft/world/phys/Vec3;Lnet/minecraft/world/level/gameevent/GameEvent$Context;)V"))
    private void unitOperations$postOrSilenceVibration(
            GameEventDispatcher dispatcher,
            Holder<GameEvent> event,
            Vec3 position,
            GameEvent.Context context) {
        if (SculkSilence.shouldSilence((ServerLevel) (Object) this, event, context)) {
            return;                                  // 完全静默：不投递给任何振动监听器
        }
        dispatcher.post(event, position, context);
    }
}
