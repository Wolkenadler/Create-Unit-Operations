/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.enchant;

import net.minecraft.core.Holder;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.gameevent.GameEvent;

import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * <b>幽匿静默 {@code sculk_silence}（靴 / 腿任一；I）· 1.21.1「完全静默」实现</b>。
 *
 * <p><b>最终语义（返工定稿，可实机感知）</b>：
 * 服务端玩家<b>正在潜行</b>、<b>靴子或护腿任一</b>带「幽匿静默」时，该玩家发出的以下三类游戏事件
 * <b>完全不向 {@code GameEventDispatcher} 投递</b>：
 * <ul>
 *   <li>{@code minecraft:step}（行走；潜行时发出的 STEP）；</li>
 *   <li>{@code minecraft:block_open}（开门 / 活板门 / 栅栏门，来源为该玩家）；</li>
 *   <li>{@code minecraft:block_destroy}（玩家破坏方块，来源为该玩家）。</li>
 * </ul>
 * 因为事件在派发器入口就被丢弃，<b>幽匿传感器（监听半径 8）、校频传感器（16）、幽匿尖啸体（8）、
 * 监守者的振动监听（16）全都收不到该振动</b>——不触发红石、不充能、不惊动监守者、不会由这次振动
 * 触发尖啸体；也不再有任何「通知半径 −1」的包装 Holder（原方案在 1.21.1 几乎无感，已移除）。
 *
 * <p><b>边界（严格限定，不做更多）</b>：
 * <ul>
 *   <li><b>节流</b>：每名玩家每 20 刻（1 秒）最多静默 1 次；窗口内后续符合条件的事件照常原样投递
 *       （不是整秒内全部静默）。按玩家 UUID 记录在轻量 {@link ConcurrentHashMap}；过期条目在下次判定时
 *       清掉、玩家登出时 {@link #forget(UUID)}、每 64 刻随 {@code MeleeEnchantEffects} 的周期清理顺手清。</li>
 *   <li><b>只认服务端潜行玩家</b>：非潜行（疾跑 / 跳跃 / 攻击等）不静默；其它实体（怪物、投射物、
 *       讲台、红石装置等）不静默；非上述三类事件不静默；无附魔不静默；观察者 / 已死亡不静默。</li>
 *   <li><b>不免疫尖啸 / 直接检测</b>：{@code GameEvent.SHRIEK}（半径 32）本身不在处理范围，
 *       尖啸体被其它来源（红石、被触发后的尖啸连锁等）激发的尖啸照常；监守者靠视觉 / 接触 / 近身
 *       直接锁定目标（非振动监听）的检测完全不受影响。</li>
 *   <li><b>多件不叠加</b>：靴子或护腿任一（或两件都带）都只按「静默一次」处理。</li>
 *   <li>与迅捷潜行等原版附魔无冲突（本类不读取、不改动潜行速度）。</li>
 *   <li>{@code ServerLevel#gameEvent} 中的 NeoForge {@code VanillaGameEvent} 仍在 Redirect 之前照常触发，
 *       其它模组监听 {@code VanillaGameEvent} 仍能看到原始事件；被静默的只是 {@code GameEventDispatcher}
 *       向振动监听器（幽匿传感器家族 / 监守者）的投递。</li>
 * </ul>
 *
 * <p><b>与原版的关系</b>：原版 {@code VibrationSystem.User#isValidVibration} 本就会忽略潜行者的
 * {@code #minecraft:ignore_vibrations_sneaking} 事件（含 {@code step}），因此潜行行走原本对传感器就多半
 * 不触发；本次「完全静默」让 {@code block_open}（潜行开门）与 {@code block_destroy}（潜行破坏方块）
 * 也不再投递给任何振动监听器，效果在实机可直接对比：带附魔潜行开门 / 挖方块，旁边幽匿传感器不亮、
 * 监守者不循声而来（每 1 秒只静默第一个事件；窗口内第二个事件仍会正常振动）。
 */
public final class SculkSilence {

    /** 每名玩家两次静默之间的最小间隔：20 刻 = 1 秒。 */
    public static final int THROTTLE_TICKS = 20;
    /** 会被静默的振动事件：行走 / 开门 / 破坏方块（来源必须是潜行的服务端玩家）。 */
    private static final Set<ResourceKey<GameEvent>> SILENCED_EVENTS = Set.of(
            GameEvent.STEP.key(), GameEvent.BLOCK_OPEN.key(), GameEvent.BLOCK_DESTROY.key());
    /** 节流表：玩家 UUID → 上一次成功静默时的 gameTime（刻）。条目只在 20 刻内保留。 */
    private static final Map<UUID, Long> LAST_SILENCED_AT = new ConcurrentHashMap<>();
    /** 定期清理阈值：条目超过这个数量时顺手清掉过期项（常态个位数）。 */
    private static final int OPPORTUNISTIC_PRUNE_SIZE = 32;
    /** 判定时钟回退（换世界 / 时间重置）的容差（刻）。 */
    private static final long CLOCK_RESET_SLACK_TICKS = 200L;

    private SculkSilence() {
    }

    /**
     * 纯事件类别判定（不改任何状态，供自测 / 调试）：是否为「行走 / 开门 / 破坏方块」三类事件之一。
     * 依赖 Holder 的注册表 key，与原版 {@code GameEvent.STEP} / {@code BLOCK_OPEN} / {@code BLOCK_DESTROY} 对照。
     */
    public static boolean isSilencedEvent(Holder<GameEvent> event) {
        if (event == null) {
            return false;
        }
        Optional<ResourceKey<GameEvent>> key = event.unwrapKey();
        return key.isPresent() && SILENCED_EVENTS.contains(key.get());
    }

    /**
     * 纯资格判定（不含 1 秒节流、不改任何状态，供自测 / 调试）：
     * 服务端潜行玩家 + 存活非观察者 + 靴或护腿任一带有「幽匿静默」+ 事件属于三类静默事件。
     */
    public static boolean isEligible(ServerLevel level, Holder<GameEvent> event, GameEvent.Context context) {
        if (level == null || event == null || context == null) {
            return false;
        }
        if (!(context.sourceEntity() instanceof ServerPlayer player)) {
            return false;                            // 只认服务端玩家发出的振动
        }
        if (!player.isAlive() || player.isSpectator() || !player.isShiftKeyDown()) {
            return false;                            // 必须活着、非观察者、正在潜行
        }
        if (!isSilencedEvent(event)) {
            return false;                            // 只处理行走 / 开门 / 破坏方块
        }
        return hasSilenceEquipped(level, player);
    }

    /**
     * 最终判定（供 {@code SculkSilenceServerLevelMixin} 调用）：资格成立且该玩家距上次静默已满 20 刻时
     * 返回 {@code true}，并记入节流时间表；否则返回 {@code false}（调用方照常向派发器投递原事件）。
     * 返回 {@code true} 时顺手在玩家脚边放 4 颗原版 {@code SCULK_SOUL} 粒子作为极轻的视觉提示（纯视觉、仅服务端）；
     * 节流失败 / 资格不足不返回 {@code true}，自然也不会放粒子。
     */
    public static boolean shouldSilence(ServerLevel level, Holder<GameEvent> event, GameEvent.Context context) {
        if (!isEligible(level, event, context)) {
            return false;
        }
        ServerPlayer player = (ServerPlayer) context.sourceEntity();
        long now = level.getGameTime();
        UUID id = player.getUUID();
        Long last = LAST_SILENCED_AT.get(id);
        if (last != null) {
            long elapsed = now - last;
            if (elapsed >= 0L && elapsed < THROTTLE_TICKS) {
                return false;                        // 1 秒内已静默过 1 次：本次事件原样投递
            }
            LAST_SILENCED_AT.remove(id, last);       // 过期 / 时钟回退：清掉旧条目
        }
        LAST_SILENCED_AT.put(id, now);
        if (LAST_SILENCED_AT.size() > OPPORTUNISTIC_PRUNE_SIZE) {
            prune(now);
        }
        // 纯视觉反馈（服务端）：真正静默了一次事件才在玩家脚边放 SCULK_SOUL；不会每 tick 播放。
        level.sendParticles(ParticleTypes.SCULK_SOUL, player.getX(), player.getY() + 0.3D, player.getZ(),
                4, 0.35D, 0.35D, 0.35D, 0.01D);
        return true;
    }

    /** 靴子或护腿任一带有「幽匿静默」；两件都带也只算一次（不叠加、不延长节流）。 */
    public static boolean hasSilenceEquipped(ServerLevel level, Player player) {
        if (level == null || player == null) {
            return false;
        }
        return MeleeEnchantEffects.hasEnchantment(level, player.getItemBySlot(EquipmentSlot.FEET),
                    RelicEnchantKeys.SCULK_SILENCE)
                || MeleeEnchantEffects.hasEnchantment(level, player.getItemBySlot(EquipmentSlot.LEGS),
                    RelicEnchantKeys.SCULK_SILENCE);
    }

    /** 玩家登出时清除节流条目（由 {@code MeleeEnchantEffects#onPlayerLoggedOut} 调用）。 */
    public static void forget(UUID playerId) {
        if (playerId != null) {
            LAST_SILENCED_AT.remove(playerId);
        }
    }

    /** 周期清理：删除 20 刻前（或时钟明显回退）的条目，避免离线玩家残留。 */
    public static void prune(long now) {
        if (LAST_SILENCED_AT.isEmpty()) {
            return;
        }
        LAST_SILENCED_AT.entrySet().removeIf(entry -> {
            long elapsed = now - entry.getValue();
            return elapsed >= THROTTLE_TICKS || elapsed < -CLOCK_RESET_SLACK_TICKS;
        });
    }
}
