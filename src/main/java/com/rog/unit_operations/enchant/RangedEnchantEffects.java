/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.enchant;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.bootstrap.ModRangedComponents;
import com.rog.unit_operations.bootstrap.RepeatingCrossbowItem;

import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.boss.enderdragon.EnderDragon;
import net.minecraft.world.entity.boss.wither.WitherBoss;
import net.minecraft.world.entity.monster.warden.Warden;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.FireworkRocketEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.ItemEnchantments;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;

/**
 * <b>遗物附魔：远程 / 鞘翅 6 条效果</b>（R8 实装；数据驱动 18 条附魔 JSON 的空 {@code effects} 由此类事件层实现）。
 *
 * <p>覆盖（只服务端生效；每 tick 只遍历在线玩家 / 少量已追踪对象，不扫全服实体）：
 * <ol>
 *   <li><b>弹道校准 {@code ballistic_calibration}</b>（弓 / 弩，I–III）：箭矢 / 弩箭重力
 *       −10% / −20% / −30%。箭生成（{@link EntityJoinLevelEvent}）时按发射武器上的等级把箭设为
 *       {@code noGravity}，由本类每 tick 补回“折算后的重力” {@code 0.05 × (1 − 0.1 × 等级)}；
 *       不改箭速、伤害与散布。</li>
 *   <li><b>超压供弹 {@code overpressure_feed}</b>（连弩，I–II）：弹匣最后一发（击发后弹匣清空的那一发）
 *       固定 +1 / +2 伤害（{@link RepeatingCrossbowItem} 在 {@code customArrow} 里登记尾发箭，
 *       本类在 {@link LivingIncomingDamageEvent}（护甲 / 附魔减免之前）把固定值加到该箭的伤害上，
 *       随后与原箭伤走同一套护甲 / 保护减免；每匣最多一次，不随力量 / 附魔倍率放大）。</li>
 *   <li><b>震荡弹头 {@code shock_warhead}</b>（弓 / 弩，I）：命中生物后移动速度 −20% 持续 2 秒
 *       （Boss：末影龙 / 凋零 / 坚守者只 1 秒）；同一目标 8 秒内不重复触发。
 *       减速用瞬态属性修饰符 {@code ADD_MULTIPLIED_TOTAL −0.20} 实现，到期由本类移除。</li>
 *   <li><b>自装填 {@code self_loading}</b>（连弩，I）：连弩被收起 / 切到其他物品后，每 3 秒（60 刻）
 *       从背包消耗 1 支 {@code #minecraft:arrows} 箭补 1 发直至弹匣满；手持（主手或副手）即停止并重置计时；
 *       不耗经验；创造模式不扣箭。单一箭种：弹匣非空时只取与首发同种的箭；弹匣空时取背包首个可用箭，
 *       创造模式背包完全无箭时用 {@code getDefaultCreativeAmmo}（默认普通箭）补 1 发。每补 1 发后
 *       {@code getInventory().setChanged()} 标脏背包（同步 / 存档）。</li>
 *   <li><b>长航 {@code long_flight}</b>（原版鞘翅 / 人工鞘翅 / 基岩合金胸甲，I–III）：
 *       烟花助推期间维持“最高初速”的时间 +1.0 / +1.5 / +2.0 秒（20 / 30 / 40 刻），不提高最高速度上限。
 *       原版附着式烟花（{@link FireworkRocketEntity}）在存活期间每 tick 都施加同一份全推力
 *       （把滑翔速度拉向“视线 × 1.5 格/刻”），所以把火箭的 {@code lifetime} 延长 20/30/40 刻
 *       就是延长“全推力 / 最高初速”窗口；火箭到期仍按原版爆炸消失。</li>
 *   <li><b>矢量喷口 {@code vector_thruster}</b>（人工鞘翅 / 基岩合金胸甲，I）：滑翔且烟花助推生效时，
 *       潜行触发一次前向冲刺——沿触发时视线的水平方向 0.8 格/刻 × 0.4 秒（8 刻）；
 *       每次烟花助推仅 1 次，冷却 4 秒；不耗烟花、不改垂直速度；骑乘 / 水中 / 落地不触发。</li>
 * </ol>
 *
 * <p><b>粒子反馈（2026-12-31 用户追加“附魔有没有对应粒子效果”；全部服务端原版 {@link ParticleTypes}、
 * 只在触发点 / 节流点放出，纯视觉、不改任何数值 / 冷却 / 逻辑）：</b>
 * 弹道校准（箭飞行每 3 刻 1 粒 END_ROD 尾迹）、超压供弹（生效时目标处 CRIT 9 + ENCHANTED_HIT 6）、
 * 震荡弹头（首次施加减速时目标处 ELECTRIC_SPARK 10 + CLOUD 4）、自装填（补 1 发成功时玩家处
 * ENCHANTED_HIT 4 + CLOUD 2）、长航（延长成功时玩家处一次性 FIREWORK 8 + END_ROD 8）、矢量喷口
 * （触发时玩家处 FIREWORK 16 + END_ROD 12 + CLOUD 6；冲刺每 tick 追加 2 粒 CLOUD 拖尾）。
 *
 * <p>冷却 / 计时用按 UUID 的轻量静态表（仅服务端主线程读写），记录的是 {@code server.getTickCount()} 游戏刻；
 * 服务器实例切换（退出重进新存档）时清空，防止旧刻数残留。
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public final class RangedEnchantEffects {

    private RangedEnchantEffects() {
    }

    // ══════════════════════════════════════════════════════════════════
    //  常量（public：自测 / 文档共用）
    // ══════════════════════════════════════════════════════════════════

    /** 原版箭矢默认重力（{@code AbstractArrow#getDefaultGravity()} = 0.05 格/刻²）。 */
    public static final double ARROW_BASE_GRAVITY = 0.05;
    /** 弹道校准每级减少的重力比例：0.1（I → 0.9、II → 0.8、III → 0.7）。 */
    public static final double BALLISTIC_GRAVITY_REDUCTION_PER_LEVEL = 0.10;

    /** 超压供弹最高等级（I–II）。 */
    public static final int OVERPRESSURE_MAX_LEVEL = 2;
    /** 震荡弹头减速倍率：−20%（{@code ADD_MULTIPLIED_TOTAL}）。 */
    public static final double SHOCK_SLOW_MULTIPLIER = -0.20;
    /** 震荡弹头减速刻数：2 秒 = 40 刻。 */
    public static final int SHOCK_SLOW_TICKS = 40;
    /** 震荡弹头对 Boss（末影龙 / 凋零 / 坚守者）减速刻数：1 秒 = 20 刻。 */
    public static final int SHOCK_SLOW_BOSS_TICKS = 20;
    /** 震荡弹头同一目标的冷却：8 秒 = 160 刻。 */
    public static final long SHOCK_TARGET_COOLDOWN_TICKS = 160L;

    /** 自装填间隔：3 秒 = 60 刻补 1 发。 */
    public static final int SELF_LOAD_INTERVAL_TICKS = 60;
    /** 自装填 / 周期检查粒度：每 10 刻（0.5 秒）检查一次（避免每 tick 扫背包）。 */
    public static final int SELF_LOAD_CHECK_PERIOD = 10;

    /** 长航 I 级延长的“全推力 / 最高初速维持”刻数：+1.0 秒 = 20 刻（BASE）。 */
    public static final int LONG_FLIGHT_BASE_BONUS_TICKS = 20;
    /** 长航每高一级额外延长的刻数：+0.5 秒 = 10 刻（I→20、II→30、III→40 刻 = +1.0/+1.5/+2.0 秒）。 */
    public static final int LONG_FLIGHT_BONUS_TICKS_PER_LEVEL = 10;
    /** 长航最高等级（I–III）。 */
    public static final int LONG_FLIGHT_MAX_LEVEL = 3;

    /** 矢量喷口冲刺持续刻数：0.4 秒 = 8 刻。 */
    public static final int VECTOR_THRUST_TICKS = 8;
    /** 矢量喷口冲刺速度：0.8 格/刻（沿触发时视线水平方向）。 */
    public static final double VECTOR_THRUST_SPEED = 0.8;
    /** 矢量喷口冷却：4 秒 = 80 刻。 */
    public static final long VECTOR_COOLDOWN_TICKS = 80L;

    // ── 6 条附魔的粒子反馈常量（2026-12-31 追加；全部服务端原版 ParticleTypes，纯视觉） ──
    /** 弹道校准：尾迹节流间隔（每 3 刻 1 粒 END_ROD；不每 tick）。 */
    public static final int BALLISTIC_TRAIL_INTERVAL_TICKS = 3;
    /** 弹道校准：每次尾迹的 END_ROD 数量（1 粒）。 */
    public static final int BALLISTIC_TRAIL_PARTICLES = 1;
    /** 超压供弹：生效时目标处 CRIT 数量（8–10 取 9）。 */
    public static final int OVERPRESSURE_CRIT_PARTICLES = 9;
    /** 超压供弹：生效时目标处 ENCHANTED_HIT 数量。 */
    public static final int OVERPRESSURE_ENCHANTED_HIT_PARTICLES = 6;
    /** 震荡弹头：首次施加减速时目标处 ELECTRIC_SPARK 数量。 */
    public static final int SHOCK_ELECTRIC_SPARK_PARTICLES = 10;
    /** 震荡弹头：首次施加减速时目标处 CLOUD 数量。 */
    public static final int SHOCK_CLOUD_PARTICLES = 4;
    /** 自装填：补 1 发成功时玩家处 ENCHANTED_HIT 数量。 */
    public static final int SELF_LOAD_ENCHANTED_HIT_PARTICLES = 4;
    /** 自装填：补 1 发成功时玩家处 CLOUD 数量。 */
    public static final int SELF_LOAD_CLOUD_PARTICLES = 2;
    /** 长航：实际延长成功时玩家处一次性 FIREWORK 数量。 */
    public static final int LONG_FLIGHT_FIREWORK_PARTICLES = 8;
    /** 长航：实际延长成功时玩家处一次性 END_ROD 数量。 */
    public static final int LONG_FLIGHT_END_ROD_PARTICLES = 8;
    /** 矢量喷口：触发冲刺时玩家处 FIREWORK 数量。 */
    public static final int VECTOR_TRIGGER_FIREWORK_PARTICLES = 16;
    /** 矢量喷口：触发冲刺时玩家处 END_ROD 数量。 */
    public static final int VECTOR_TRIGGER_END_ROD_PARTICLES = 12;
    /** 矢量喷口：触发冲刺时玩家处 CLOUD 数量。 */
    public static final int VECTOR_TRIGGER_CLOUD_PARTICLES = 6;
    /** 矢量喷口：冲刺进行中每 tick 的轻量拖尾 CLOUD 数量。 */
    public static final int VECTOR_TRAIL_CLOUD_PARTICLES = 2;

    /** 震荡弹头减速的属性修饰符 id（所有目标共用；触发前先移除，天然不叠加）。 */
    private static final ResourceLocation SHOCK_SLOW_MODIFIER_ID =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "shock_warhead_slow");

    // ══════════════════════════════════════════════════════════════════
    //  轻量状态（仅服务端主线程；onServerTick 发现 MinecraftServer 实例变化即清空）
    // ══════════════════════════════════════════════════════════════════

    /** 上一次执行 tick 的服务器实例；用于退出重进新存档时清空计时表。 */
    private static MinecraftServer lastServer;

    /** 弹道校准：已被本类接管重力的箭（{@code noGravity = true}，由 tick 补回折算重力）。 */
    private static final List<BallisticArrow> BALLISTIC_ARROWS = new ArrayList<>();
    /** 超压供弹：本次发射“弹匣最后一发”箭 → 固定追加伤害（1/2）；箭被结算后移除（WeakHashMap 自动回收）。 */
    private static final Map<AbstractArrow, Integer> OVERPRESSURE_ARROWS = new WeakHashMap<>();
    /** 震荡弹头：目标 UUID → 可再次触发的游戏刻（同目标 8 秒冷却）。 */
    private static final Map<UUID, Long> SHOCK_TARGET_READY = new HashMap<>();
    /** 震荡弹头：减速到期表。 */
    private static final List<SlowExpiry> SLOW_EXPIRIES = new ArrayList<>();
    /** 自装填：玩家 UUID → 下一次可补弹的游戏刻。 */
    private static final Map<UUID, Long> SELF_LOAD_READY = new HashMap<>();
    /** 矢量喷口：玩家 UUID → 冷却结束游戏刻。 */
    private static final Map<UUID, Long> THRUSTER_READY = new HashMap<>();
    /** 矢量喷口：玩家 UUID → 已用于冲刺的烟花火箭实体 id（每次烟花助推仅 1 次）。 */
    private static final Map<UUID, Integer> THRUSTER_USED_ROCKET = new HashMap<>();
    /** 矢量喷口：正在进行的冲刺（8 刻 × 0.8 格/刻，保留垂直速度）。 */
    private static final List<ThrusterDash> THRUSTER_DASHES = new ArrayList<>();

    private static final class BallisticArrow {
        final AbstractArrow arrow;
        final int level;
        final MinecraftServer server;

        BallisticArrow(AbstractArrow arrow, int level, MinecraftServer server) {
            this.arrow = arrow;
            this.level = level;
            this.server = server;
        }
    }

    private static final class SlowExpiry {
        final LivingEntity target;
        final MinecraftServer server;
        final long expireTick;

        SlowExpiry(LivingEntity target, MinecraftServer server, long expireTick) {
            this.target = target;
            this.server = server;
            this.expireTick = expireTick;
        }
    }

    private static final class ThrusterDash {
        final UUID player;
        final ServerLevel level;
        final double dirX;
        final double dirZ;
        int ticksLeft;

        ThrusterDash(UUID player, ServerLevel level, double dirX, double dirZ, int ticksLeft) {
            this.player = player;
            this.level = level;
            this.dirX = dirX;
            this.dirZ = dirZ;
            this.ticksLeft = ticksLeft;
        }
    }

    // ══════════════════════════════════════════════════════════════════
    //  公共工具（自测 / 其它效果类可复用）
    // ══════════════════════════════════════════════════════════════════

    /**
     * 读取物品栈上某条附魔的等级（0 = 未附魔）。直接读 {@code minecraft:enchantments} 组件，
     * 不依赖附魔注册表 Holder 查找，离线 / 客户端 / 服务端皆安全。
     */
    public static int enchantLevel(ItemStack stack, ResourceKey<Enchantment> enchantment) {
        if (stack == null || stack.isEmpty()) {
            return 0;
        }
        ItemEnchantments enchantments = stack.getOrDefault(DataComponents.ENCHANTMENTS, ItemEnchantments.EMPTY);
        for (var entry : enchantments.entrySet()) {
            Holder<Enchantment> holder = entry.getKey();
            if (holder.is(enchantment)) {
                return entry.getIntValue();
            }
        }
        return 0;
    }

    /** 弹道校准：重力倍率 = 1 − 0.1 × clamp(等级, 0, 3)（0 级 1.0、I 0.9、II 0.8、III 0.7）。 */
    public static double arrowGravityMultiplier(int level) {
        int clamped = Math.max(0, Math.min(3, level));
        return 1.0 - BALLISTIC_GRAVITY_REDUCTION_PER_LEVEL * clamped;
    }

    /** 超压供弹：固定附加伤害 = clamp(等级, 0, 2)（I → +1、II → +2）。 */
    public static int overpressureBonus(int level) {
        return Math.max(0, Math.min(OVERPRESSURE_MAX_LEVEL, level));
    }

    /** 震荡弹头：减速刻数——Boss（末影龙 / 凋零 / 坚守者）1 秒（20 刻），其余 2 秒（40 刻）。 */
    public static int shockSlowTicks(boolean boss) {
        return boss ? SHOCK_SLOW_BOSS_TICKS : SHOCK_SLOW_TICKS;
    }

    /** Boss 判定：末影龙 / 凋零 / 坚守者（与 Boss 专属附魔的来源口径一致）。 */
    public static boolean isBoss(LivingEntity entity) {
        return entity instanceof EnderDragon || entity instanceof WitherBoss || entity instanceof Warden;
    }

    /**
     * 长航：延长“全推力 / 最高初速维持窗口”的刻数 = 0 / 20 / 30 / 40（等级 0 / I / II / III），
     * 即 +1.0 / +1.5 / +2.0 秒；= BASE 20 + 10 × (clamp(等级, 1, 3) − 1)。9 级以上按 3 级封顶（40 刻）。
     */
    public static int longFlightBonusTicks(int level) {
        int clamped = Math.max(0, Math.min(LONG_FLIGHT_MAX_LEVEL, level));
        if (clamped <= 0) {
            return 0;
        }
        return LONG_FLIGHT_BASE_BONUS_TICKS + LONG_FLIGHT_BONUS_TICKS_PER_LEVEL * (clamped - 1);
    }

    /** 超压供弹登记（由 {@link RepeatingCrossbowItem#customArrow} 在“弹匣最后一发”上调用）。 */
    public static void markOverpressureArrow(AbstractArrow arrow, int bonus) {
        if (arrow != null && bonus > 0) {
            OVERPRESSURE_ARROWS.put(arrow, bonus);
        }
    }

    // ══════════════════════════════════════════════════════════════════
    //  实体加入世界：弹道校准（箭）/ 长航（烟花火箭）
    // ══════════════════════════════════════════════════════════════════

    @SubscribeEvent
    public static void onEntityJoinLevel(EntityJoinLevelEvent event) {
        if (!(event.getLevel() instanceof ServerLevel serverLevel)) {
            return;
        }
        Entity entity = event.getEntity();
        if (entity instanceof AbstractArrow arrow) {
            // 弹道校准：按“发射这把弓箭的武器栈”上的附魔等级折算箭的重力。
            int level = enchantLevel(arrow.getWeaponItem(), RelicEnchantKeys.BALLISTIC_CALIBRATION);
            if (level > 0) {
                startBallisticTracking(serverLevel, arrow, level);
            }
        } else if (entity instanceof FireworkRocketEntity rocket) {
            extendLongFlightWindow(serverLevel, rocket);
        }
    }

    /** 弹道校准：箭设 noGravity，由 {@link #onServerTick} 每 tick 补回折算重力（0.05 × 倍率）。 */
    private static void startBallisticTracking(ServerLevel level, AbstractArrow arrow, int enchantLevel) {
        MinecraftServer server = level.getServer();
        if (server == null) {
            return;
        }
        int clamped = Math.max(1, Math.min(3, enchantLevel));
        BALLISTIC_ARROWS.removeIf(tracked -> tracked.arrow == arrow);
        arrow.setNoGravity(true);
        BALLISTIC_ARROWS.add(new BallisticArrow(arrow, clamped, server));
    }

    /**
     * 长航：附着在“正在滑翔的玩家”身上的烟花火箭，按胸槽装备（原版鞘翅 / 人工鞘翅 / 基岩合金胸甲）的
     * 长航等级，把火箭 {@code lifetime} 延长 20/30/40 刻（+1.0 / +1.5 / +2.0 秒）。
     * <p>原版 {@code FireworkRocketEntity.tick()} 在 {@code life <= lifetime} 期间每 tick 都施加同一份
     * 全推力（把滑翔速度拉向“视线 × 1.5 格/刻”），所以延长 lifetime = 延长“全推力 / 最高初速的维持时间”，
     * 不提高最高速度上限（1.5 格/刻的目标速度不变）。火箭到期后仍按原版爆炸消失，不留下无推力尾巴。
     * <p>不改 {@code JetpackFlightEvents} / 人工鞘翅 / 基岩胸甲的任何既有滑翔逻辑，只在火箭生成瞬间改寿命。
     */
    private static void extendLongFlightWindow(ServerLevel level, FireworkRocketEntity rocket) {
        // 附着助推火箭：不是斜射烟花（shotAtAngle=false），主人在滑翔，且就在主人身边。
        if (rocket.isShotAtAngle()) {
            return;
        }
        Entity owner = rocket.getOwner();
        if (!(owner instanceof Player player) || !player.isFallFlying()) {
            return;
        }
        if (rocket.distanceToSqr(player) > 9.0) {
            return;
        }
        int level2 = enchantLevel(player.getItemBySlot(EquipmentSlot.CHEST), RelicEnchantKeys.LONG_FLIGHT);
        int bonus = longFlightBonusTicks(level2);
        if (bonus <= 0) {
            return;
        }
        // FireworkRocketEntity 的 lifetime 是私有字段、无公开 setter：走 NBT 往返（LifeTime 字段）。
        CompoundTag tag = new CompoundTag();
        rocket.addAdditionalSaveData(tag);
        int current = tag.getInt("LifeTime");
        tag.putInt("LifeTime", current + bonus);
        rocket.readAdditionalSaveData(tag);
        // 粒子反馈（一次性提示，不每 tick）：玩家处 FIREWORK 8 + END_ROD 8。
        level.sendParticles(ParticleTypes.FIREWORK, player.getX(), player.getY(0.6), player.getZ(),
                LONG_FLIGHT_FIREWORK_PARTICLES, 0.4, 0.4, 0.4, 0.08);
        level.sendParticles(ParticleTypes.END_ROD, player.getX(), player.getY(0.6), player.getZ(),
                LONG_FLIGHT_END_ROD_PARTICLES, 0.4, 0.4, 0.4, 0.04);
    }

    // ══════════════════════════════════════════════════════════════════
    //  伤害结算：超压供弹（尾发固定 +1/+2）+ 震荡弹头（命中减速）
    // ══════════════════════════════════════════════════════════════════

    /**
     * 超压供弹：在护甲 / 附魔减免<b>之前</b>把固定 +1/+2 加到“弹匣最后一发”箭的原始伤害上
     * （{@link LivingIncomingDamageEvent} 在受击无敌帧检查之后、一切减免之前触发）。
     * 固定值本身不随力量 / 附魔 / 箭速缩放；随后与原箭伤一起受护甲 / 保护减免；每匣最多 1 次。
     */
    @SubscribeEvent
    public static void onLivingIncomingDamage(LivingIncomingDamageEvent event) {
        DamageSource source = event.getSource();
        if (!(source.getDirectEntity() instanceof AbstractArrow arrow)) {
            return;
        }
        Integer bonus = OVERPRESSURE_ARROWS.remove(arrow);
        if (bonus != null) {
            event.setAmount(event.getAmount() + bonus);
            // 粒子反馈：实际加上尾发固定伤害时，目标处 CRIT 9 + ENCHANTED_HIT 6（“尾发强化命中”）。
            LivingEntity target = event.getEntity();
            if (target.level() instanceof ServerLevel serverLevel) {
                serverLevel.sendParticles(ParticleTypes.CRIT, target.getX(), target.getY(0.5), target.getZ(),
                        OVERPRESSURE_CRIT_PARTICLES, 0.35, 0.4, 0.35, 0.15);
                serverLevel.sendParticles(ParticleTypes.ENCHANTED_HIT,
                        target.getX(), target.getY(0.5), target.getZ(),
                        OVERPRESSURE_ENCHANTED_HIT_PARTICLES, 0.35, 0.4, 0.35, 0.10);
            }
        }
    }

    /** 震荡弹头：箭的伤害通过减免并实际结算时（{@link LivingDamageEvent.Pre}）才触发减速。 */
    @SubscribeEvent
    public static void onLivingDamagePre(LivingDamageEvent.Pre event) {
        DamageSource source = event.getSource();
        if (!(source.getDirectEntity() instanceof AbstractArrow arrow)) {
            return;
        }
        LivingEntity target = event.getEntity();
        if (!(target.level() instanceof ServerLevel serverLevel)) {
            return;
        }
        int shockLevel = enchantLevel(arrow.getWeaponItem(), RelicEnchantKeys.SHOCK_WARHEAD);
        if (shockLevel > 0) {
            applyShockWarhead(serverLevel, target);
        }
    }

    /**
     * 震荡弹头减速：给目标挂瞬态属性修饰符 {@code ADD_MULTIPLIED_TOTAL −0.20}（移动速度 −20%），
     * 2 秒（Boss 1 秒）后由 {@link #onServerTick} 移除；同一目标 8 秒内不重复触发（不叠加）。
     */
    private static void applyShockWarhead(ServerLevel level, LivingEntity target) {
        MinecraftServer server = level.getServer();
        if (server == null) {
            return;
        }
        long now = server.getTickCount();
        UUID id = target.getUUID();
        Long ready = SHOCK_TARGET_READY.get(id);
        if (ready != null && now < ready) {
            return;
        }
        AttributeInstance speed = target.getAttribute(Attributes.MOVEMENT_SPEED);
        if (speed == null) {
            return;
        }
        speed.removeModifier(SHOCK_SLOW_MODIFIER_ID);
        speed.addTransientModifier(new AttributeModifier(SHOCK_SLOW_MODIFIER_ID, SHOCK_SLOW_MULTIPLIER,
                AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
        int ticks = shockSlowTicks(isBoss(target));
        SHOCK_TARGET_READY.put(id, now + SHOCK_TARGET_COOLDOWN_TICKS);
        SLOW_EXPIRIES.removeIf(expiry -> expiry.target == target);
        SLOW_EXPIRIES.add(new SlowExpiry(target, server, now + ticks));
        // 粒子反馈：首次施加减速时目标处 ELECTRIC_SPARK 10 + CLOUD 4（冷却内不再触发，粒子同样不重复）。
        level.sendParticles(ParticleTypes.ELECTRIC_SPARK, target.getX(), target.getY(0.5), target.getZ(),
                SHOCK_ELECTRIC_SPARK_PARTICLES, 0.4, 0.5, 0.4, 0.12);
        level.sendParticles(ParticleTypes.CLOUD, target.getX(), target.getY(0.5), target.getZ(),
                SHOCK_CLOUD_PARTICLES, 0.3, 0.3, 0.3, 0.03);
    }

    // ══════════════════════════════════════════════════════════════════
    //  服务端每 tick：弹道重力 / 减速到期 / 自装填 / 矢量喷口
    // ══════════════════════════════════════════════════════════════════

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        MinecraftServer server = event.getServer();
        long now = server.getTickCount();
        if (lastServer != server) {
            if (lastServer != null) {
                // 退出重进 / 换存档：计时表是按旧服务器刻数记的，必须清空；追踪对象来自旧服务器，一并丢弃。
                BALLISTIC_ARROWS.clear();
                OVERPRESSURE_ARROWS.clear();
                SHOCK_TARGET_READY.clear();
                SLOW_EXPIRIES.clear();
                SELF_LOAD_READY.clear();
                THRUSTER_READY.clear();
                THRUSTER_USED_ROCKET.clear();
                THRUSTER_DASHES.clear();
            }
            lastServer = server;
        }

        tickBallisticArrows(server);
        tickSlowExpiries(server, now);
        if (now % 1200L == 0L && !SHOCK_TARGET_READY.isEmpty()) {
            SHOCK_TARGET_READY.entrySet().removeIf(entry -> entry.getValue() <= now);
        }

        List<ServerPlayer> players = server.getPlayerList().getPlayers();
        if (!players.isEmpty()) {
            if (now % SELF_LOAD_CHECK_PERIOD == 0L) {
                for (ServerPlayer player : players) {
                    tickSelfLoading(server, player, now);
                }
            }
            tickVectorThruster(server, players, now);
        }
    }

    /**
     * 弹道校准：给被接管的箭每 tick 补回 {@code −0.05 × 重力倍率}（drag 顺序与原版一致：本 tick 由箭自身
     * 做 0.99 拖拽与移动，本类在 tick 末把折算后的重力加回速度，下一 tick 生效）。
     */
    private static void tickBallisticArrows(MinecraftServer server) {
        if (BALLISTIC_ARROWS.isEmpty()) {
            return;
        }
        Iterator<BallisticArrow> iterator = BALLISTIC_ARROWS.iterator();
        while (iterator.hasNext()) {
            BallisticArrow tracked = iterator.next();
            AbstractArrow arrow = tracked.arrow;
            if (tracked.server != server || arrow.isRemoved() || !(arrow.level() instanceof ServerLevel arrowLevel)
                    || arrowLevel.getServer() != server || !arrowLevel.hasChunkAt(arrow.blockPosition())) {
                iterator.remove();
                continue;
            }
            if (!arrow.isPickable() || arrow.isNoPhysics()) {
                // 插在方块上 / noPhysics 阶段与其它箭一致：不施加下落。
                continue;
            }
            double gravity = ARROW_BASE_GRAVITY * arrowGravityMultiplier(tracked.level);
            arrow.setDeltaMovement(arrow.getDeltaMovement().add(0.0, -gravity, 0.0));
            // 粒子反馈：弹道校准箭飞行时每 3 刻在箭位置放 1 粒 END_ROD 尾迹（不每 tick）。
            if (arrow.tickCount % BALLISTIC_TRAIL_INTERVAL_TICKS == 0) {
                arrowLevel.sendParticles(ParticleTypes.END_ROD, arrow.getX(), arrow.getY(), arrow.getZ(),
                        BALLISTIC_TRAIL_PARTICLES, 0.0, 0.0, 0.0, 0.0);
            }
        }
    }

    /** 移除到期的震荡弹头减速修饰符。 */
    private static void tickSlowExpiries(MinecraftServer server, long now) {
        if (SLOW_EXPIRIES.isEmpty()) {
            return;
        }
        Iterator<SlowExpiry> iterator = SLOW_EXPIRIES.iterator();
        while (iterator.hasNext()) {
            SlowExpiry expiry = iterator.next();
            if (expiry.server != server || expiry.target.isRemoved()) {
                iterator.remove();
                continue;
            }
            if (now < expiry.expireTick) {
                continue;
            }
            AttributeInstance speed = expiry.target.getAttribute(Attributes.MOVEMENT_SPEED);
            if (speed != null) {
                speed.removeModifier(SHOCK_SLOW_MODIFIER_ID);
            }
            iterator.remove();
        }
    }

    // ── 自装填 ──

    private static boolean isSelfLoadingCrossbow(ItemStack stack) {
        return stack.getItem() instanceof RepeatingCrossbowItem
                && enchantLevel(stack, RelicEnchantKeys.SELF_LOADING) > 0;
    }

    /**
     * 自装填（每 10 刻检查一次）：手持（主手 / 副手）带自装填的连弩 → 停止并重置 3 秒计时；
     * 否则每 3 秒为每把收起的自装填连弩从背包消耗 1 支箭补 1 发（直至满），不耗经验。
     * <p>计时（R9-D 复核）：{@link #onServerTick} 每 10 刻调用本方法；手持自装填连弩时每次检查都把
     * {@code SELF_LOAD_READY} 重置为 now+60 → 收起后第 60～70 刻首次补弹，之后每 60 刻 1 发；
     * 再次手持立即停止并重置。{@code computeIfAbsent} 保证登录后首次也是 3 秒后而非立刻。
     */
    private static void tickSelfLoading(MinecraftServer server, ServerPlayer player, long now) {
        UUID id = player.getUUID();
        if (isSelfLoadingCrossbow(player.getMainHandItem()) || isSelfLoadingCrossbow(player.getOffhandItem())) {
            SELF_LOAD_READY.put(id, now + SELF_LOAD_INTERVAL_TICKS);
            return;
        }
        long ready = SELF_LOAD_READY.computeIfAbsent(id, key -> now + SELF_LOAD_INTERVAL_TICKS);
        if (now < ready) {
            return;
        }
        boolean loadedAny = false;
        List<ItemStack> items = player.getInventory().items;
        for (int slot = 0; slot < items.size(); slot++) {
            if (slot == player.getInventory().selected) {
                continue; // 当前主手槽：手持中，不算收起
            }
            ItemStack stack = items.get(slot);
            if (!isSelfLoadingCrossbow(stack)) {
                continue;
            }
            if (reloadOneRound(player, stack)) {
                loadedAny = true;
            }
        }
        if (loadedAny) {
            SELF_LOAD_READY.put(id, now + SELF_LOAD_INTERVAL_TICKS);
        }
    }

    /**
     * 给一把收起的自装填连弩补 1 发（FIFO 追加到弹匣尾部）：成功 true；弹匣已满 / 无可用箭 → false。
     * <ul>
     *   <li><b>单一箭种</b>：弹匣非空 → 只取与首发弹同种（{@code isSameItemSameComponents}）的箭，不同种不补；</li>
     *   <li><b>弹匣空</b> → 取背包首个可用箭（副手 → 物品栏 0..35，{@code #minecraft:arrows}）；</li>
     *   <li><b>创造模式兜底</b>：弹匣空且背包完全没有箭 → 用 {@code item.getDefaultCreativeAmmo(player, crossbow)}
     *       （默认普通箭）补 1 发、不扣物品；生存无箭不补；创造有箭时同样不扣物品；</li>
     *   <li>写入的是调用方传入的背包实际栈对象；写入后 {@code player.getInventory().setChanged()} 标脏背包
     *       （确保同步 / 存档落盘），再放粒子。</li>
     * </ul>
     */
    private static boolean reloadOneRound(Player player, ItemStack crossbow) {
        if (!(crossbow.getItem() instanceof RepeatingCrossbowItem item)) {
            return false;
        }
        int capacity = item.spec().magazineCapacity();
        List<ItemStack> magazine = ModRangedComponents.sanitizedMagazineOf(crossbow, capacity);
        if (magazine.size() >= capacity) {
            return false;
        }
        boolean creative = player.hasInfiniteMaterials();
        ItemStack arrow;
        if (magazine.isEmpty()) {
            arrow = takeOneArrow(player, crossbow, ItemStack.EMPTY);
            if (arrow.isEmpty() && creative) {
                // 创造模式无箭兜底（与手动装填口径一致）：getDefaultCreativeAmmo（默认普通箭）补 1 发、不扣物品。
                ItemStack filler = item.getDefaultCreativeAmmo(player, crossbow);
                if (ModRangedComponents.isArrowAmmo(filler)) {
                    arrow = filler.copyWithCount(1);
                }
            }
        } else {
            // 单一箭种：弹匣非空时只取与首发同种的箭；不同种不补。
            arrow = takeOneArrow(player, crossbow, magazine.get(0));
        }
        if (arrow.isEmpty()) {
            return false;
        }
        List<ItemStack> updated = new ArrayList<>(magazine);
        updated.add(arrow.copyWithCount(1));
        ModRangedComponents.writeMagazine(crossbow, updated, capacity);
        // 写入的是实际背包栈对象；标脏背包（同步 / 存档）。此前缺这一步，客户端 / 存档可能不刷新。
        player.getInventory().setChanged();
        // 粒子反馈：补 1 发成功时玩家处 ENCHANTED_HIT 4 + CLOUD 2。
        if (player.level() instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(ParticleTypes.ENCHANTED_HIT, player.getX(), player.getY(0.8), player.getZ(),
                    SELF_LOAD_ENCHANTED_HIT_PARTICLES, 0.35, 0.45, 0.35, 0.12);
            serverLevel.sendParticles(ParticleTypes.CLOUD, player.getX(), player.getY(0.8), player.getZ(),
                    SELF_LOAD_CLOUD_PARTICLES, 0.3, 0.3, 0.3, 0.02);
        }
        return true;
    }

    /**
     * 从背包取 1 支可用箭：先副手、再物品栏 0..35（与手动装填“副手优先”一致；跳过 crossbow 自身槽）。
     * {@code requiredType} 非空时只接受 {@link ItemStack#isSameItemSameComponents} 的同种箭；
     * 为空则接受任意 {@code #minecraft:arrows}。创造模式不扣减，生存模式扣 1。
     */
    private static ItemStack takeOneArrow(Player player, ItemStack crossbow, ItemStack requiredType) {
        boolean creative = player.hasInfiniteMaterials();
        List<ItemStack> slots = new ArrayList<>();
        slots.add(player.getOffhandItem());
        slots.addAll(player.getInventory().items);
        for (ItemStack slot : slots) {
            if (slot == crossbow || !ModRangedComponents.isArrowAmmo(slot)) {
                continue;
            }
            if (!requiredType.isEmpty() && !ItemStack.isSameItemSameComponents(requiredType, slot)) {
                continue;
            }
            ItemStack one = slot.copyWithCount(1);
            if (!creative) {
                slot.shrink(1);
            }
            return one;
        }
        return ItemStack.EMPTY;
    }

    // ── 矢量喷口 ──

    /**
     * 矢量喷口：
     * <ul>
     *   <li>先推进已在进行的冲刺：每 tick 把水平速度设为触发时视线水平方向 × 0.8，保留当前 y 速度
     *       （不改垂直速度），共 8 刻（0.4 秒）；中止条件：不再滑翔 / 骑乘 / 入水 / 离开。</li>
     *   <li>再检查输入：滑翔 + 潜行 + 主人在身边的附着式烟花火箭（烟花助推生效中）+ 胸槽
     *       （人工鞘翅 / 基岩合金胸甲）带矢量喷口 + 不在骑乘 / 水中 / 落地 + 冷却结束 + 本次助推未用过
     *       → 沿视线水平方向触发一次冲刺，冷却 80 刻（4 秒），并记录本次烟花火箭实体 id
     *       （同一枚火箭只触发一次；新火箭 = 新的助推）。</li>
     * </ul>
     */
    private static void tickVectorThruster(MinecraftServer server, List<ServerPlayer> players, long now) {
        if (!THRUSTER_DASHES.isEmpty()) {
            Iterator<ThrusterDash> iterator = THRUSTER_DASHES.iterator();
            while (iterator.hasNext()) {
                ThrusterDash dash = iterator.next();
                if (dash.level.getServer() != server) {
                    iterator.remove();
                    continue;
                }
                ServerPlayer player = server.getPlayerList().getPlayer(dash.player);
                if (player == null || player.isRemoved() || !player.isFallFlying() || player.isPassenger()
                        || player.isInWater()) {
                    iterator.remove();
                    continue;
                }
                Vec3 motion = player.getDeltaMovement();
                player.setDeltaMovement(dash.dirX * VECTOR_THRUST_SPEED, motion.y, dash.dirZ * VECTOR_THRUST_SPEED);
                // 粒子反馈：冲刺进行中每 tick 少量 CLOUD 拖尾（每 tick 2 粒，轻量）。
                dash.level.sendParticles(ParticleTypes.CLOUD, player.getX(), player.getY(0.6), player.getZ(),
                        VECTOR_TRAIL_CLOUD_PARTICLES, 0.25, 0.25, 0.25, 0.02);
                dash.ticksLeft--;
                if (dash.ticksLeft <= 0) {
                    iterator.remove();
                }
            }
        }
        for (ServerPlayer player : players) {
            if (!player.isFallFlying() || !player.isShiftKeyDown() || player.isPassenger() || player.isInWater()
                    || player.onGround()) {
                continue;
            }
            ItemStack chest = player.getItemBySlot(EquipmentSlot.CHEST);
            if (enchantLevel(chest, RelicEnchantKeys.VECTOR_THRUSTER) <= 0) {
                continue;
            }
            UUID id = player.getUUID();
            Long ready = THRUSTER_READY.get(id);
            if (ready != null && now < ready) {
                continue;
            }
            if (isDashing(id)) {
                continue;
            }
            FireworkRocketEntity boostRocket = findBoostRocket(player);
            if (boostRocket == null) {
                continue;
            }
            Integer usedRocket = THRUSTER_USED_ROCKET.get(id);
            if (usedRocket != null && usedRocket.intValue() == boostRocket.getId()) {
                continue; // 本次烟花助推已经冲刺过一次：必须等下一枚烟花
            }
            Vec3 look = player.getLookAngle();
            double dx = look.x;
            double dz = look.z;
            double horizontal = Math.sqrt(dx * dx + dz * dz);
            if (horizontal < 1.0E-4) {
                continue; // 视线垂直：没有水平前进方向，不触发
            }
            dx /= horizontal;
            dz /= horizontal;
            THRUSTER_READY.put(id, now + VECTOR_COOLDOWN_TICKS);
            THRUSTER_USED_ROCKET.put(id, boostRocket.getId());
            ServerLevel playerLevel = (ServerLevel) player.level();
            // 粒子反馈：触发冲刺时玩家处 FIREWORK 16 + END_ROD 12 + CLOUD 6。
            playerLevel.sendParticles(ParticleTypes.FIREWORK, player.getX(), player.getY(0.6), player.getZ(),
                    VECTOR_TRIGGER_FIREWORK_PARTICLES, 0.5, 0.4, 0.5, 0.10);
            playerLevel.sendParticles(ParticleTypes.END_ROD, player.getX(), player.getY(0.6), player.getZ(),
                    VECTOR_TRIGGER_END_ROD_PARTICLES, 0.5, 0.4, 0.5, 0.06);
            playerLevel.sendParticles(ParticleTypes.CLOUD, player.getX(), player.getY(0.6), player.getZ(),
                    VECTOR_TRIGGER_CLOUD_PARTICLES, 0.6, 0.3, 0.6, 0.04);
            THRUSTER_DASHES.add(new ThrusterDash(id, playerLevel, dx, dz, VECTOR_THRUST_TICKS));
        }
    }

    private static boolean isDashing(UUID id) {
        for (ThrusterDash dash : THRUSTER_DASHES) {
            if (dash.player.equals(id)) {
                return true;
            }
        }
        return false;
    }

    /** 找到正附着在该玩家身上、提供烟花助推的火箭（原版附着式烟花跟随玩家，在 2.5 格内）。 */
    private static FireworkRocketEntity findBoostRocket(Player player) {
        List<FireworkRocketEntity> rockets = player.level().getEntitiesOfClass(FireworkRocketEntity.class,
                player.getBoundingBox().inflate(2.5),
                rocket -> rocket.getOwner() == player && !rocket.isShotAtAngle());
        return rockets.isEmpty() ? null : rockets.get(0);
    }
}
