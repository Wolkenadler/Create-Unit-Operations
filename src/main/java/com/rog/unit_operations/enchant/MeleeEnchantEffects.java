/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.enchant;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.mixin.MeleeLivingEntityAccessor;

import net.minecraft.core.Holder;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.boss.wither.WitherBoss;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

import java.util.Optional;
import java.util.Queue;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.ConcurrentMap;

/**
 * <b>《机械动力：工法》遗物附魔书 · 近战 / Boss 专属 5 条附魔的 Java 效果层</b>
 * （R8 实装；数据定义在 {@code data/unit_operations/enchantment/<id>.json}）。
 *
 * <p>本类只负责「效果」，不注册附魔、不写标签 / 语言 / 配方：
 * <ul>
 *   <li><b>龙息附着</b> {@code dragon_breath_imbue}：近战命中额外 3 点 {@code magic} 伤害
 *       （固定值、无视护甲、无冷却、不随锋利 / 力量 / 附魔倍率放大；目标被盾牌完全挡下时不触发）。</li>
 *   <li><b>凋零侵蚀</b> {@code withering_touch}：近战命中给目标挂凋零 I 5 秒（100 刻，刷新不叠级；
 *       {@code addEffect} 对凋零 Boss 等免疫者返回 false，自然无效；不增加伤害）。</li>
 *   <li><b>凋零汲取</b> {@code wither_siphon}：近战<b>击杀</b>时——凋零 Boss（{@link WitherBoss}）
 *       直接回复 4 点（无视其凋零免疫）；其余带 {@code MobEffects.WITHER} 的目标回复 2 点；
 *       冷却 3 秒（60 刻）、单次上限 4 点、不增加伤害、凋零来源不限。</li>
 *   <li><b>幽匿声波</b> {@code sculk_sonic}：主手持附魔剑（{@code #minecraft:swords}，含唐刀）
 *       潜行 + 右键，向视线方向 16 格发射弱化声波：被碰撞方块阻挡、命中首个生物造成
 *       4 点 {@code magic} 伤害、原版声波音效与粒子、冷却 6 秒（120 刻）、不耗箭。</li>
 * </ul>
 *
 * <p><b>幽匿静默</b> {@code sculk_silence}（靴 / 腿）在 {@link SculkSilence} +
 * {@code SculkSilenceServerLevelMixin} 中；其真实语义见该辅助类注释。
 *
 * <p><b>近战判据（三条近战附魔共用）</b>：{@code LivingDamageEvent.Post} / {@code LivingDeathEvent}
 * 的来源必须是 {@code minecraft:player_attack} 且直接实体与造成实体都是该玩家——
 * 箭矢、三叉戟、药水、爆炸以及本类追加的 {@code magic} 伤害都不会误触发；
 * 再检查主手物品属于 {@code #minecraft:swords} 或 {@code #minecraft:axes} 且带对应附魔
 * （唐刀已在 {@code #minecraft:swords} 标签内）。全部判定都在服务端。
 *
 * <p><b>龙息附着的追加伤害为什么排队到同一 tick 末尾</b>：{@code LivingDamageEvent.Post}
 * 仍在 {@code LivingEntity#hurt} 调用栈内，此刻目标的 {@code invulnerableTime} 已被主攻击设为 20、
 * {@code lastHurt} 等于主攻击原始伤害；若当场再 {@code hurt(magic, 3)}，会被无敌帧吞掉（3 ≤ lastHurt），
 * 且若追加伤害击杀目标，会在外层 {@code hurt} 尚未结束时嵌套 {@code die()}。
 * 因此这里把追加伤害排入轻量队列，在 {@link ServerTickEvent.Post}（当前 tick 末尾、外层 hurt
 * 已完全返回）统一结算：结算时暂存 {@code invulnerableTime} 与 {@code lastHurt}，清零无敌帧后
 * 调用 {@code target.hurt(magicSource, 3.0F)} 再原样恢复，保证每次命中稳定追加 3 点且不改写原版攻击的
 * 无敌帧窗口与伤害阈值。{@code lastHurt} 为 protected，经 {@link MeleeLivingEntityAccessor} 访问。
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public final class MeleeEnchantEffects {

    private MeleeEnchantEffects() {
    }

    // ── 数值（与方案 §6 / Q11 定稿一致） ──
    /** 龙息附着：每次近战命中额外造成的 magic 伤害（固定 3 点，不随任何倍率放大）。 */
    public static final float DRAGON_BREATH_DAMAGE = 3.0F;
    /** 凋零侵蚀：凋零 I 持续时间（5 秒 = 100 刻）。 */
    public static final int WITHERING_TOUCH_DURATION_TICKS = 100;
    /** 凋零汲取：击杀带凋零效果的非 Boss 目标回复 2 点。 */
    public static final float WITHER_SIPHON_WITHERED_HEAL = 2.0F;
    /** 凋零汲取：击杀凋零 Boss 直接回复 4 点（单次上限 4 点）。 */
    public static final float WITHER_SIPHON_BOSS_HEAL = 4.0F;
    /** 凋零汲取：冷却 3 秒 = 60 刻。 */
    public static final int WITHER_SIPHON_COOLDOWN_TICKS = 60;
    /** 幽匿声波：射程 16 格。 */
    public static final double SCULK_SONIC_RANGE = 16.0D;
    /** 幽匿声波：命中首个生物的固定伤害 4 点（magic 伤害类型，不按难度缩放）。 */
    public static final float SCULK_SONIC_DAMAGE = 4.0F;
    /** 幽匿声波：冷却 6 秒 = 120 刻。 */
    public static final int SCULK_SONIC_COOLDOWN_TICKS = 120;
    /** 幽匿声波：原版声波粒子沿射线每 1 格播撒一颗。 */
    private static final double SCULK_SONIC_PARTICLE_STEP = 1.0D;

    /** 凋零汲取冷却：玩家 UUID → 可再次生效的 gameTime（刻）。只在触发后写入。 */
    private static final ConcurrentMap<UUID, Long> WITHER_SIPHON_READY_AT = new ConcurrentHashMap<>();
    /** 幽匿声波冷却：玩家 UUID → 可再次施放的 gameTime（刻）。只在成功施放后写入。 */
    private static final ConcurrentMap<UUID, Long> SCULK_SONIC_READY_AT = new ConcurrentHashMap<>();
    /** 龙息附着待结算队列（同 tick 末尾在 ServerTickEvent.Post 统一结算，正常只有个位数条目）。 */
    private static final Queue<PendingMagic> PENDING_DRAGON_BREATH = new ConcurrentLinkedQueue<>();
    /** 冷却表周期清理间隔（刻）；另在玩家登出时即时清理。 */
    private static final int PRUNE_INTERVAL_TICKS = 64;
    /** 判定「时钟回退 / 换世界」的容差（刻）：剩余时间超过冷却 + 该值视为陈旧条目。 */
    private static final long CLOCK_RESET_SLACK_TICKS = 200L;

    // ══════════════════════════════════════════════════════════════════════
    //  公共工具：附魔读取 / 近战判据 / magic 伤害源 / 武器标签
    // ══════════════════════════════════════════════════════════════════════

    /**
     * 读取物品上的自定义附魔等级；附魔定义缺失（数据包未加载 / 被移除）时安全返回 0，不抛异常。
     * 自定义附魔是 1.21.1 的数据驱动注册表对象，必须从当前世界的动态注册表取 Holder，不能静态缓存。
     */
    public static int enchantmentLevel(Level level, ItemStack stack, ResourceKey<Enchantment> key) {
        if (level == null || stack == null || stack.isEmpty() || key == null) {
            return 0;
        }
        Optional<Holder.Reference<Enchantment>> holder =
                level.registryAccess().registryOrThrow(Registries.ENCHANTMENT).getHolder(key);
        // 1.21.1：ItemStack#getEnchantmentLevel(Holder)（NeoForge 扩展）直接读 ENCHANTMENTS 组件，等级为 0 即未附魔。
        return holder.map(h -> stack.getEnchantmentLevel(h)).orElse(0);
    }

    /** 物品是否带有指定自定义附魔（等级 ≥ 1）。 */
    public static boolean hasEnchantment(Level level, ItemStack stack, ResourceKey<Enchantment> key) {
        return enchantmentLevel(level, stack, key) > 0;
    }

    /** 近战适用武器：剑 / 斧（唐刀已在 {@code #minecraft:swords} 标签内）。 */
    public static boolean isMeleeWeapon(ItemStack stack) {
        return !stack.isEmpty() && (stack.is(ItemTags.SWORDS) || stack.is(ItemTags.AXES));
    }

    /**
     * 近战攻击者判据：伤害类型必须是 {@code minecraft:player_attack}，且直接实体与造成实体都是同一个玩家。
     * 直接排除箭矢 / 三叉戟 / 药水 / 爆炸，也排除本类自己追加的 {@code magic} 伤害（防止递归）。
     */
    private static Player meleeAttacker(DamageSource source) {
        if (source == null || !source.is(DamageTypes.PLAYER_ATTACK)) {
            return null;
        }
        if (!(source.getDirectEntity() instanceof Player player)) {
            return null;
        }
        return source.getEntity() == player ? player : null;
    }

    /**
     * 构造「玩家造成的 magic 伤害源」：伤害类型严格为 {@code minecraft:magic}
     * （在 {@code #minecraft:bypasses_armor}、{@code #minecraft:bypasses_shield} 内），
     * 并带上玩家作为直接 / 造成实体——玩家是生物且非「非玩家生物」，
     * {@code when_caused_by_living_non_player} 缩放不会生效（固定伤害、不随难度缩放），
     * 同时击杀能正常归功于玩家（掉落 / 经验 / 统计）。
     */
    private static DamageSource playerMagicSource(ServerLevel level, Player player) {
        Holder<DamageType> magic = level.registryAccess()
                .registryOrThrow(Registries.DAMAGE_TYPE)
                .getHolderOrThrow(DamageTypes.MAGIC);
        return new DamageSource(magic, player, player);
    }

    // ══════════════════════════════════════════════════════════════════════
    //  龙息附着 + 凋零侵蚀：近战命中（LivingDamageEvent.Post）
    // ══════════════════════════════════════════════════════════════════════

    /**
     * 近战命中结算：主手武器带「凋零侵蚀」→ 目标获得凋零 I 5 秒（免疫者 addEffect 返回 false 自然无效）；
     * 主手武器带「龙息附着」→ 把追加的 3 点 magic 伤害排进本 tick 末尾的结算队列。
     *
     * <p>被盾牌完全挡下的攻击（{@code blockedDamage > 0}）不算「命中」：两条附魔都不触发。
     * 主攻击已经击杀目标时，凋零不再挂（目标已死）；龙息条目仍会入队，但结算时目标已不存活会直接跳过。
     */
    @SubscribeEvent
    public static void onLivingDamagePost(LivingDamageEvent.Post event) {
        LivingEntity target = event.getEntity();
        if (!(target.level() instanceof ServerLevel level)) {
            return;                                  // 只认服务端
        }
        Player attacker = meleeAttacker(event.getSource());
        if (attacker == null) {
            return;                                  // 不是玩家近战攻击（含本类追加的 magic）
        }
        if (event.getBlockedDamage() > 0.0F) {
            return;                                  // 盾牌挡下了这次命中
        }
        ItemStack weapon = attacker.getMainHandItem();
        if (!isMeleeWeapon(weapon)) {
            return;                                  // 主手不是剑 / 斧（含唐刀）
        }

        if (hasEnchantment(level, weapon, RelicEnchantKeys.WITHERING_TOUCH)
                && target.isAlive() && !target.isDeadOrDying()) {
            // 凋零 I（amplifier 0）= 每 40 刻 1 点；持续 100 刻 = 5 秒；重复命中由 addEffect 刷新时长、不叠等级。
            // 凋零 Boss 的 canBeAffected(WITHER) 为 false，addEffect 返回 false —— 免疫者不生效。
            boolean witherApplied =
                    target.addEffect(new MobEffectInstance(MobEffects.WITHER, WITHERING_TOUCH_DURATION_TICKS, 0));
            if (witherApplied) {
                // 纯视觉反馈（服务端）：只有真正挂上 / 刷新了凋零效果才放；免疫者（addEffect=false）不放。
                double witherY = target.getY() + target.getBbHeight() * 0.5D;
                level.sendParticles(ParticleTypes.WITCH, target.getX(), witherY, target.getZ(),
                        8, 0.35D, 0.35D, 0.35D, 0.02D);
                level.sendParticles(ParticleTypes.SMOKE, target.getX(), witherY, target.getZ(),
                        4, 0.25D, 0.25D, 0.25D, 0.01D);
            }
        }

        if (hasEnchantment(level, weapon, RelicEnchantKeys.DRAGON_BREATH_IMBUE)) {
            PENDING_DRAGON_BREATH.add(new PendingMagic(
                    target, level, attacker.getUUID(), playerMagicSource(level, attacker)));
        }
    }

    // ══════════════════════════════════════════════════════════════════════
    //  凋零汲取：近战击杀（LivingDeathEvent）
    // ══════════════════════════════════════════════════════════════════════

    /**
     * 近战击杀结算：主手武器带「凋零汲取」→
     * 凋零 Boss（{@link WitherBoss}）回复 4 点（它免疫凋零效果，故提前特判，不看 hasEffect）；
     * 其余带 {@code MobEffects.WITHER} 的目标回复 2 点（凋零来源不限）。
     * 3 秒（60 刻）冷却、单次上限 4 点、不增加伤害。
     *
     * <p>只认 {@code player_attack} 的击杀（同 {@link #meleeAttacker}）：弓弩 / 声波 / 药水击杀不触发。
     * 玩家满血时 heal 无意义，此时不占用冷却；实际回复了生命才写入冷却。
     */
    @SubscribeEvent
    public static void onLivingDeath(LivingDeathEvent event) {
        LivingEntity target = event.getEntity();
        if (!(target.level() instanceof ServerLevel level)) {
            return;                                  // 只认服务端
        }
        Player killer = meleeAttacker(event.getSource());
        if (killer == null) {
            return;                                  // 不是玩家近战击杀
        }
        ItemStack weapon = killer.getMainHandItem();
        if (!isMeleeWeapon(weapon) || !hasEnchantment(level, weapon, RelicEnchantKeys.WITHER_SIPHON)) {
            return;
        }

        float healAmount;
        if (target instanceof WitherBoss) {
            healAmount = WITHER_SIPHON_BOSS_HEAL;    // 凋零 Boss：无视其凋零免疫，直接回 4 点
        } else if (target.hasEffect(MobEffects.WITHER)) {
            healAmount = WITHER_SIPHON_WITHERED_HEAL; // 带凋零效果（原版 / 自己 / 他人）= 回 2 点
        } else {
            return;                                  // 目标不带凋零，也不是凋零 Boss
        }

        if (killer.getHealth() >= killer.getMaxHealth()) {
            return;                                  // 满血：不回复也不占冷却
        }
        long now = level.getGameTime();
        UUID id = killer.getUUID();
        Long readyAt = WITHER_SIPHON_READY_AT.get(id);
        if (readyAt != null) {
            long remaining = readyAt - now;
            if (remaining > 0L && remaining <= WITHER_SIPHON_COOLDOWN_TICKS + CLOCK_RESET_SLACK_TICKS) {
                return;                              // 3 秒冷却中
            }
            WITHER_SIPHON_READY_AT.remove(id, readyAt); // 已到期（或跨存档时钟回退）：清掉旧条目
        }
        killer.heal(healAmount);                     // heal 自动不超过最大生命
        WITHER_SIPHON_READY_AT.put(id, now + WITHER_SIPHON_COOLDOWN_TICKS);
        // 纯视觉反馈（服务端）：实际回血并进入冷却后，在玩家胸口高度放 HEART + HAPPY_VILLAGER。
        double siphonY = killer.getY() + killer.getBbHeight() * 0.65D;
        level.sendParticles(ParticleTypes.HEART, killer.getX(), siphonY, killer.getZ(),
                6, 0.5D, 0.5D, 0.5D, 0.05D);
        level.sendParticles(ParticleTypes.HAPPY_VILLAGER, killer.getX(), siphonY, killer.getZ(),
                3, 0.4D, 0.4D, 0.4D, 0.02D);
    }

    // ══════════════════════════════════════════════════════════════════════
    //  龙息附着：tick 末尾统一结算（ServerTickEvent.Post）
    // ══════════════════════════════════════════════════════════════════════

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        deliverPendingMagic(event.getServer());
        if ((event.getServer().getTickCount() % PRUNE_INTERVAL_TICKS) == 0) {
            pruneCooldowns(event.getServer());
        }
    }

    /**
     * 结算本 tick 排队的龙息附着追加伤害：暂存目标的 {@code invulnerableTime} 与 {@code lastHurt}，
     * 清零无敌帧后 hurt 3 点 magic，再原样恢复——保证每次命中稳定追加 3 点、且不改变原版攻击留下的
     * 无敌帧窗口与伤害阈值。外层 {@code hurt} 此时已完全返回，追加伤害击杀目标不会嵌套 {@code die()}。
     */
    private static void deliverPendingMagic(MinecraftServer server) {
        if (PENDING_DRAGON_BREATH.isEmpty()) {
            return;
        }
        PendingMagic pending;
        while ((pending = PENDING_DRAGON_BREATH.poll()) != null) {
            if (pending.level().getServer() != server) {
                continue;                            // 旧服务器残留
            }
            if (pending.level().getPlayerByUUID(pending.attacker()) == null) {
                continue;                            // 攻击者已离线：不再补刀
            }
            LivingEntity target = pending.target();
            if (target.isRemoved() || !target.isAlive() || target.level() != pending.level()) {
                continue;                            // 目标已死 / 已移除 / 已切换世界
            }
            int savedInvulnerableTime = target.invulnerableTime;
            float savedLastHurt = ((MeleeLivingEntityAccessor) target).getLastHurt();
            target.invulnerableTime = 0;
            boolean extraDamageApplied;
            try {
                extraDamageApplied = target.hurt(pending.source(), DRAGON_BREATH_DAMAGE);
            } finally {
                target.invulnerableTime = savedInvulnerableTime;
                ((MeleeLivingEntityAccessor) target).setLastHurt(savedLastHurt);
            }
            if (extraDamageApplied) {
                // 纯视觉反馈（服务端）：3 点额外 magic 伤害实际结算成功后，在目标躯干中心放龙息 + 附魔命中粒子。
                double breathY = target.getY() + target.getBbHeight() * 0.5D;
                pending.level().sendParticles(ParticleTypes.DRAGON_BREATH, target.getX(), breathY, target.getZ(),
                        10, 0.35D, 0.35D, 0.35D, 0.02D);
                pending.level().sendParticles(ParticleTypes.ENCHANTED_HIT, target.getX(), breathY, target.getZ(),
                        6, 0.3D, 0.3D, 0.3D, 0.02D);
            }
        }
    }

    // ══════════════════════════════════════════════════════════════════════
    //  幽匿声波：潜行 + 右键（RightClickItem / RightClickBlock / EntityInteract）
    // ══════════════════════════════════════════════════════════════════════

    /** 空点右键（不指向方块 / 实体时，服务端收到的 UseItem 包走这里）。 */
    @SubscribeEvent
    public static void onRightClickItem(PlayerInteractEvent.RightClickItem event) {
        handleSonicInteract(event, event.getHand());
    }

    /** 指向方块右键（4.5 格内）：同样可以施放声波，并吞掉这次方块交互，避免一按两用。 */
    @SubscribeEvent
    public static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        handleSonicInteract(event, event.getHand());
    }

    /**
     * 指向实体右键：Vanilla 这条路径不会再发 RightClickItem；补上它，近身瞄准生物时「潜行 + 右键」同样能放声波。
     * 与上面两条互斥（EntityInteract 被吞后不会再落到 RightClickItem）。
     */
    @SubscribeEvent
    public static void onEntityInteract(PlayerInteractEvent.EntityInteract event) {
        handleSonicInteract(event, event.getHand());
    }

    /**
     * 幽匿声波统一入口：主手必须是带「幽匿声波」的剑（{@code #minecraft:swords}，含唐刀）且正在潜行。
     * 触发条件成立时两端（客户端预测 + 服务端）都 cancel + SUCCESS，阻止原版右键交互；服务端再判 6 秒冷却。
     * 未附魔 / 非剑 / 非主手 / 未潜行时原样放行，不影响原版行为。不消耗任何物品（箭矢 / 耐久）。
     */
    private static void handleSonicInteract(PlayerInteractEvent event, InteractionHand hand) {
        if (hand != InteractionHand.MAIN_HAND) {
            return;                                  // 只认主手
        }
        Player player = event.getEntity();
        Level level = event.getLevel();
        if (player == null || level == null || !player.isShiftKeyDown()) {
            return;                                  // 必须潜行
        }
        ItemStack stack = player.getMainHandItem();
        if (!stack.is(ItemTags.SWORDS)
                || !hasEnchantment(level, stack, RelicEnchantKeys.SCULK_SONIC)) {
            return;                                  // 仅主手剑（含唐刀）且带「幽匿声波」
        }

        // 触发条件成立：吞掉这次右键交互（客户端取消只阻止本地预测，数据包仍会发到服务端）。
        if (event instanceof PlayerInteractEvent.RightClickBlock blockEvent) {
            blockEvent.setCanceled(true);            // 该重写同时把 useBlock / useItem 置为 FALSE
            blockEvent.setCancellationResult(InteractionResult.SUCCESS);
        } else if (event instanceof PlayerInteractEvent.RightClickItem itemEvent) {
            itemEvent.setCanceled(true);
            itemEvent.setCancellationResult(InteractionResult.SUCCESS);
        } else if (event instanceof PlayerInteractEvent.EntityInteract entityEvent) {
            entityEvent.setCanceled(true);
            entityEvent.setCancellationResult(InteractionResult.SUCCESS);
        } else {
            return;
        }

        if (!(level instanceof ServerLevel serverLevel) || !(player instanceof ServerPlayer)) {
            return;                                  // 客户端只做预测取消，真正施放只在服务端
        }
        tryCastSonic(serverLevel, player);
    }

    /** 6 秒冷却判定；通过后先写冷却再施放（命中与否都占冷却）。 */
    private static boolean tryCastSonic(ServerLevel level, Player player) {
        long now = level.getGameTime();
        UUID id = player.getUUID();
        Long readyAt = SCULK_SONIC_READY_AT.get(id);
        if (readyAt != null) {
            long remaining = readyAt - now;
            if (remaining > 0L && remaining <= SCULK_SONIC_COOLDOWN_TICKS + CLOCK_RESET_SLACK_TICKS) {
                return false;                        // 冷却中：不施放、不出声
            }
            SCULK_SONIC_READY_AT.remove(id, readyAt); // 已到期（或跨存档时钟回退）：清掉旧条目
        }
        SCULK_SONIC_READY_AT.put(id, now + SCULK_SONIC_COOLDOWN_TICKS);
        fireSonic(level, player);
        return true;
    }

    /**
     * 施放弱化声波：从眼睛沿视线 16 格射线。
     * <ol>
     *   <li>先用 {@code ClipContext.Block.COLLIDER + Fluid.NONE} 取方块碰撞距离（固体方块阻挡、不穿墙，流体不挡）；</li>
     *   <li>再在该段内取最近的一个存活 {@link LivingEntity}（排除自己 / 观察者 / 不可选中实体）；</li>
     *   <li>沿射线播撒原版 {@code SONIC_BOOM} 粒子，播放 {@code WARDEN_SONIC_BOOM} 音效（音量 3.0 / 音高 1.0，同监守者）；</li>
     *   <li>命中则造成固定 4 点 {@code magic} 伤害（无视护甲；不破坏方块、不点火、无击退）。</li>
     * </ol>
     */
    private static void fireSonic(ServerLevel level, Player player) {
        Vec3 eye = player.getEyePosition();
        Vec3 direction = player.getViewVector(1.0F);
        Vec3 maxEnd = eye.add(direction.scale(SCULK_SONIC_RANGE));

        BlockHitResult blockHit = level.clip(
                new ClipContext(eye, maxEnd, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        double blockDistance = blockHit.getType() == HitResult.Type.MISS
                ? SCULK_SONIC_RANGE
                : eye.distanceTo(blockHit.getLocation());
        Vec3 traceEnd = eye.add(direction.scale(blockDistance));

        LivingEntity target = null;
        Vec3 impact = traceEnd;
        EntityHitResult entityHit = ProjectileUtil.getEntityHitResult(
                level, player, eye, traceEnd,
                player.getBoundingBox().expandTowards(direction.scale(blockDistance)).inflate(1.0D),
                entity -> entity instanceof LivingEntity living
                        && living != player
                        && living.isAlive()
                        && !living.isSpectator()
                        && living.isPickable());
        if (entityHit != null && entityHit.getEntity() instanceof LivingEntity living) {
            target = living;
            Vec3 targetEye = living.getEyePosition();
            // 粒子终点不超过方块命中点（实体眼位在方块后就仍以方块命中点为终点）
            impact = targetEye.distanceToSqr(eye) <= traceEnd.distanceToSqr(eye) ? targetEye : traceEnd;
        }

        double impactDistance = eye.distanceTo(impact);
        for (double travelled = SCULK_SONIC_PARTICLE_STEP;
                travelled < impactDistance;
                travelled += SCULK_SONIC_PARTICLE_STEP) {
            Vec3 point = eye.add(direction.scale(travelled));
            level.sendParticles(ParticleTypes.SONIC_BOOM, point.x, point.y, point.z, 1, 0.0D, 0.0D, 0.0D, 0.0D);
        }
        level.sendParticles(ParticleTypes.SONIC_BOOM, impact.x, impact.y, impact.z, 1, 0.0D, 0.0D, 0.0D, 0.0D);

        level.playSound(null, player.getX(), player.getY(), player.getZ(),
                SoundEvents.WARDEN_SONIC_BOOM, SoundSource.HOSTILE, 3.0F, 1.0F);
        player.swing(InteractionHand.MAIN_HAND, true);

        if (target != null) {
            target.hurt(playerMagicSource(level, player), SCULK_SONIC_DAMAGE);
        }
    }

    // ══════════════════════════════════════════════════════════════════════
    //  冷却表清理：玩家登出即时清、ServerTick 周期清
    // ══════════════════════════════════════════════════════════════════════

    @SubscribeEvent
    public static void onPlayerLoggedOut(PlayerEvent.PlayerLoggedOutEvent event) {
        UUID id = event.getEntity().getUUID();
        WITHER_SIPHON_READY_AT.remove(id);
        SCULK_SONIC_READY_AT.remove(id);
        SculkSilence.forget(id);
    }

    /** 周期清理过期 / 时钟回退的冷却条目；队列为空时零开销。 */
    private static void pruneCooldowns(MinecraftServer server) {
        if (server == null) {
            return;
        }
        long now = server.overworld().getGameTime();
        pruneReadyMap(WITHER_SIPHON_READY_AT, now, WITHER_SIPHON_COOLDOWN_TICKS);
        pruneReadyMap(SCULK_SONIC_READY_AT, now, SCULK_SONIC_COOLDOWN_TICKS);
        SculkSilence.prune(now);
    }

    private static void pruneReadyMap(ConcurrentMap<UUID, Long> map, long now, int cooldownTicks) {
        if (map.isEmpty()) {
            return;
        }
        map.entrySet().removeIf(entry -> {
            long remaining = entry.getValue() - now;
            return remaining <= 0L || remaining > cooldownTicks + CLOCK_RESET_SLACK_TICKS;
        });
    }

    /** 龙息附着待结算条目：目标、所在服务端世界、攻击者 UUID、magic 伤害源。 */
    private record PendingMagic(LivingEntity target, ServerLevel level, UUID attacker, DamageSource source) {
    }
}
