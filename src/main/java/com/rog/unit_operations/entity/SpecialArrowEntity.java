/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.entity;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.bootstrap.ModRangedDamage;
import com.rog.unit_operations.bootstrap.ModRangedGear;
import com.rog.unit_operations.bootstrap.RangedBalance;
import com.rog.unit_operations.bootstrap.SpecialArrowKind;

import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import org.joml.Vector3f;

import javax.annotation.Nullable;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

/**
 * <b>特殊箭统一实体</b>（{@code unit_operations:special_arrow}，R5 §7，信号箭按最终机制实现）
 * —— {@code SpecialArrowEntity extends AbstractArrow}，用同步的 {@link SpecialArrowKind} 分派效果。
 *
 * <p>继承自父类：穿透（构造时读武器栈的 Piercing）、Flame（{@code onProjectileSpawned}）、
 * 拾取（{@code pickupItemStack} = 特殊箭本身）、Power / Punch（经 {@code #minecraft:entity_type/arrows}
 * 标签 + 武器栈）。本类只追加“固定”的特殊效果，且<b>只有服务端生效</b>（伤害 / 点燃 / 发光 / 粒子 / 音效）。
 *
 * <h2>四种效果（命中路径）</h2>
 * <ul>
 *   <li><b>穿甲箭</b>：{@link #doPostHurtEffects} 里追加 {@link RangedBalance#ARMOR_PIERCING_BONUS_DAMAGE}
 *       点 {@code unit_operations:armor_piercing} 伤害（无视护甲 / 韧性 / 狼甲；{@code bypasses_cooldown}
 *       保证不被主箭的无敌帧吞掉；仍受保护附魔 / 抗性 / 吸收 / 终局减伤正常结算）；</li>
 *   <li><b>燃烧箭</b>：{@link #doPostHurtEffects} 里 {@code igniteForSeconds(10.0F)}，只点燃生物；
 *       命中方块只播粒子并插住（不点燃方块）；</li>
 *   <li><b>爆裂箭</b>：{@link #onHitEntity} / {@link #onHitBlock} 里首次命中即 {@link #detonate}
 *       （13 参 {@code explode(..., ExplosionInteraction.NONE, ...)} + {@link BlastArrowExplosionCalculator}），
 *       并追加 {@link #spawnBlastParticles} 可见爆炸粒子（大爆炸贴图 + 烟 + 火焰 + 火星）；
 *       命中即消耗、不回收、只炸一次；</li>
 *   <li><b>信号箭（最终机制，暂定参数）</b>：仍是普通箭，先按普通箭结算。
 *       <ul>
 *         <li><b>升空触发</b>：{@link #tick()} 服务端检查 {@code getY() >= baseY + 24.0}
 *             （{@code baseY} = 本箭生成时的初始 Y，见 {@link #baseY}）⇒ 仍在空中且未 discard 时
 *             调用 {@link #triggerSignalFlare()}：原位化作信号弹爆开——红色 {@link DustParticleOptions}
 *             大爆发 + 舞台烟花火星 {@code FIREWORK} + 白色爆闪，并在爆开后约 90 刻（4.5 秒）内
 *             由服务端 tick 调度持续放出向外扩散的红色余辉脉冲；爆响沿用大型烟花音效，
 *             以箭所在区块为中心的 3×3 区块（{@link RangedBalance#SIGNAL_FLARE_CHUNK_RADIUS} = 1，
 *             {@link RangedBalance#inSignalFlareChunkRange}）全高度内所有存活生物发光
 *             {@link RangedBalance#SIGNAL_FLARE_GLOW_TICKS} 刻（45 秒；不含射手），
 *             无伤害 / 不点燃 / 不破坏方块 / 不改光照；</li>
 *         <li><b>未达高度命中</b>：命中生物 → 点燃目标 {@link RangedBalance#SIGNAL_BURN_SECONDS} 秒
 *             （不缩短更久的火）；命中方块 → 命中点粒子 + {@link RangedBalance#SIGNAL_BURN_RADIUS} 格内存活生物
 *             点燃 {@link RangedBalance#SIGNAL_BURN_SECONDS_AREA} 秒（不含射手）；两种都<b>不放置火方块</b>，
 *             箭随后消耗（{@code discard()}）。</li>
 *       </ul>
 *   </li>
 * </ul>
 *
 * <p>🔴 红色余辉调度：{@link MinecraftServer#tell} 的 {@code TickTask} 在 1.21.1 里只要服务器有空就会
 * 立刻执行（{@code shouldRun = tick + 3 < tickCount || haveTime()}），不能当延时器用；因此余辉改用
 * 游戏总线 {@link ServerTickEvent.Post} + 静态到期表驱动（只服务端主线程读写，不新增实体类型 / 方块）。
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public class SpecialArrowEntity extends AbstractArrow {

    /** 同步的种类（序数，见 {@link SpecialArrowKind}）。 */
    private static final EntityDataAccessor<Byte> DATA_KIND =
            SynchedEntityData.defineId(SpecialArrowEntity.class, EntityDataSerializers.BYTE);

    /**
     * 信号箭的“发射时高度”基准：生成时的初始 Y（玩家 / 发射器生成位置；存档读回 {@code BaseY}）。
     * <p>首次 tick 时若尚未初始化（如 {@code /summon}），以当时位置为准。
     */
    private double baseY;
    /** {@link #baseY} 是否已确定。 */
    private boolean baseYInitialized;

    /** 爆裂箭防重入（命中实体与方块 / 穿透多段只炸一次）。 */
    private boolean detonated;
    /** 信号弹防重入（只爆一次）。 */
    private boolean signalTriggered;

    /**
     * 爆开后的红色余辉到期表（仅服务端主线程读写：{@link #triggerSignalFlare} 入队，
     * {@link #onServerTick} 每 tick 处理到期脉冲；队列为空时监听器零开销）。
     */
    private static final List<FlareAfterglow> AFTERGLOWS = new ArrayList<>();

    /** 一次信号弹爆开的红色余辉：记录所在服务器 / 维度和爆点，按刻数放 10 次外扩脉冲。 */
    private static final class FlareAfterglow {
        final MinecraftServer server;
        final ServerLevel level;
        final Vec3 center;
        final int totalPulses;
        int nextPulseTick;
        int pulse;

        FlareAfterglow(MinecraftServer server, ServerLevel level, Vec3 center,
                       int firstPulseTick, int totalPulses) {
            this.server = server;
            this.level = level;
            this.center = center;
            this.nextPulseTick = firstPulseTick;
            this.totalPulses = totalPulses;
        }
    }

    /** 实体工厂用：{@code (EntityType, Level)}（位置 / baseY 由读取存档或首次 tick 确定）。 */
    public SpecialArrowEntity(EntityType<? extends SpecialArrowEntity> entityType, Level level) {
        super(entityType, level);
    }

    /** 射手发射用（弓 / 弩 / 连弩的 {@code createArrow}）：baseY = 生成时的 Y（约射手眼高 − 0.1）。 */
    public SpecialArrowEntity(Level level, LivingEntity owner, ItemStack pickup, @Nullable ItemStack weapon,
                              SpecialArrowKind kind) {
        super(ModRangedGear.SPECIAL_ARROW.get(), owner, level, pickup, weapon);
        this.setKind(kind);
        this.baseY = this.getY();
        this.baseYInitialized = true;
    }

    /** 发射器 / 无主箭用（{@code asProjectile}）：baseY = 生成点 Y。 */
    public SpecialArrowEntity(Level level, double x, double y, double z, ItemStack pickup,
                              @Nullable ItemStack weapon, SpecialArrowKind kind) {
        super(ModRangedGear.SPECIAL_ARROW.get(), x, y, z, level, pickup, weapon);
        this.setKind(kind);
        this.baseY = this.getY();
        this.baseYInitialized = true;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(DATA_KIND, (byte) 0);
    }

    /** 当前种类（客户端读同步值；服务端读同一字段）。 */
    public SpecialArrowKind getKind() {
        return SpecialArrowKind.byId(this.entityData.get(DATA_KIND) & 0xFF);
    }

    private void setKind(SpecialArrowKind kind) {
        this.entityData.set(DATA_KIND, (byte) kind.ordinal());
    }

    /** 信号箭的发射高度基准（仅供自测 / 调试读取；网络不同步）。 */
    public double getBaseY() {
        return this.baseY;
    }

    // ══════════════════════════════════════════════════════════════════
    //  存档（kind / baseY；爆裂与信号弹是一次性的，不需要持久化）
    // ══════════════════════════════════════════════════════════════════

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putByte("Kind", (byte) this.getKind().ordinal());
        if (this.baseYInitialized) {
            tag.putDouble("BaseY", this.baseY);
        }
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.contains("Kind")) {
            this.setKind(SpecialArrowKind.byId(tag.getByte("Kind") & 0xFF));
        }
        if (tag.contains("BaseY")) {
            this.baseY = tag.getDouble("BaseY");
            this.baseYInitialized = true;
        }
    }

    // ══════════════════════════════════════════════════════════════════
    //  tick：信号箭升空判定（服务端）+ 拖尾粒子（客户端）
    // ══════════════════════════════════════════════════════════════════

    @Override
    public void tick() {
        if (!this.baseYInitialized) {
            // /summon 等未经上述构造器的生成路径：首个 tick 的位置即“发射时高度”。
            this.baseY = this.getY();
            this.baseYInitialized = true;
        }
        super.tick();
        if (this.level() instanceof ServerLevel serverLevel) {
            // 🔴 信号箭最终机制：仍在空中且高度达到 baseY + 24.0 就立即化作信号弹爆开
            //    （不造成伤害、不点燃、不破坏方块；已经命中 / 已 discard 的箭不会走到这里）。
            if (this.getKind() == SpecialArrowKind.FLARE && !this.signalTriggered && !this.isRemoved()
                    && !this.inGround
                    && RangedBalance.signalFlareTriggered(this.baseY, this.getY())) {
                this.triggerSignalFlare(serverLevel);
            }
        } else if (!this.inGround) {
            this.spawnClientTrail();
        }
    }

    /** 客户端拖尾（每种箭一种固定粒子；纯视觉，不影响服务端判定）。 */
    private void spawnClientTrail() {
        switch (this.getKind()) {
            case ARMOR_PIERCING -> this.level().addParticle(ParticleTypes.CRIT,
                    this.getX(), this.getY(), this.getZ(), 0.0, 0.0, 0.0);
            case INCENDIARY -> {
                this.level().addParticle(ParticleTypes.FLAME,
                        this.getX(), this.getY(), this.getZ(), 0.0, 0.0, 0.0);
                this.level().addParticle(ParticleTypes.SMOKE,
                        this.getX(), this.getY(), this.getZ(), 0.0, 0.0, 0.0);
            }
            case BLAST -> this.level().addParticle(ParticleTypes.SMOKE,
                    this.getX(), this.getY(), this.getZ(), 0.0, 0.0, 0.0);
            case FLARE -> this.level().addParticle(ParticleTypes.END_ROD,
                    this.getX(), this.getY(), this.getZ(), 0.0, 0.0, 0.0);
        }
    }

    // ══════════════════════════════════════════════════════════════════
    //  命中：实体 / 方块
    // ══════════════════════════════════════════════════════════════════

    @Override
    protected void onHitEntity(EntityHitResult result) {
        Entity target = result.getEntity();
        super.onHitEntity(result);
        if (!(this.level() instanceof ServerLevel serverLevel)) {
            return;
        }
        switch (this.getKind()) {
            case BLAST -> this.detonate(serverLevel, result.getLocation());
            case FLARE -> {
                // 最终机制：未达升空高度就命中生物 → 轻微燃烧（3 秒，只提高不缩短）+ 消耗。
                if (target instanceof LivingEntity living) {
                    living.igniteForSeconds(RangedBalance.SIGNAL_BURN_SECONDS);
                }
                this.spawnBurnParticles(serverLevel, result.getLocation());
                this.discard();
            }
            default -> {
                // 穿甲 / 燃烧在 doPostHurtEffects（仅主箭伤害结算成功后）处理。
            }
        }
    }

    @Override
    protected void onHitBlock(BlockHitResult result) {
        super.onHitBlock(result);
        if (!(this.level() instanceof ServerLevel serverLevel)) {
            return;
        }
        switch (this.getKind()) {
            case BLAST -> this.detonate(serverLevel, result.getLocation());
            case FLARE -> {
                // 最终机制：未达高度命中方块 → 命中点粒子 + 2.0 格内存活生物点燃 2 秒（不含射手），
                // 不放置火方块、不点燃 / 破坏方块；箭随后消耗。
                this.applyMinorBurnOnImpact(serverLevel, result.getLocation());
                this.discard();
            }
            case INCENDIARY -> this.spawnBurnParticles(serverLevel, result.getLocation());
            default -> {
                // 穿甲：仅插住（原版行为）。
            }
        }
    }

    /**
     * 主箭伤害结算成功后调用（{@code AbstractArrow.onHitEntity} 只在 {@code hurt} 成功时调）。
     * <ul>
     *   <li>穿甲箭：追加固定 4.0 点自定义 {@code armor_piercing} 伤害（{@link RangedBalance#ARMOR_PIERCING_BONUS_DAMAGE}）；</li>
     *   <li>燃烧箭：点燃目标 10 秒（{@link RangedBalance#INCENDIARY_BURN_SECONDS}；{@code igniteForSeconds} 只提高不缩短）。</li>
     * </ul>
     */
    @Override
    protected void doPostHurtEffects(LivingEntity target) {
        super.doPostHurtEffects(target);
        if (!(this.level() instanceof ServerLevel serverLevel)) {
            return;
        }
        switch (this.getKind()) {
            case ARMOR_PIERCING -> {
                Entity owner = this.getOwner();
                DamageSource source = ModRangedDamage.armorPiercing(serverLevel,
                        owner != null ? owner : this, this);
                target.hurt(source, RangedBalance.ARMOR_PIERCING_BONUS_DAMAGE);
            }
            case INCENDIARY -> {
                target.igniteForSeconds(RangedBalance.INCENDIARY_BURN_SECONDS);
                this.spawnBurnParticles(serverLevel,
                        new Vec3(target.getX(), target.getEyeY() - 0.2, target.getZ()));
            }
            default -> {
            }
        }
    }

    // ══════════════════════════════════════════════════════════════════
    //  信号箭：升空 → 信号弹；地面 / 生物命中 → 轻微燃烧
    // ══════════════════════════════════════════════════════════════════

    /**
     * <b>信号箭升空触发</b>（由 {@link #tick()} 在服务端、{@code getY() >= baseY + 24.0} 时调用）：
     * 立即消耗本箭并在原位爆成信号弹——
     * <ul>
     *   <li>视觉：<b>红色为主</b>——红色 {@link DustParticleOptions} 大爆发
     *       {@link RangedBalance#SIGNAL_FLARE_BURST_PARTICLES} 粒 + 外圈扩散 + 舞台烟花火星
     *       {@code FIREWORK} + 白色 {@code FLASH} / {@code END_ROD} 爆闪；随后由
     *       {@link #scheduleSignalFlareAfterglow} 在约 90 刻内持续放出向外扩散的红色余辉脉冲；
     *       2026-12-31 用户要求“范围调小一半但更密”：散布半径与初速全部减半、粒数提升，
     *       余辉球壳半径 3.2→1.6 格、每脉冲外扩 0.6→0.3 格、基准粒数 100→160；</li>
     *   <li>音效：大型烟花爆响 + 尾音（沿用原版音效，不新增音效文件）；</li>
     *   <li>以箭所在区块为中心的 <b>3×3 区块</b>（{@link RangedBalance#SIGNAL_FLARE_CHUNK_RADIUS} = 1，
     *       箭所在区块 + 周围 8 区块）全高度内所有存活 {@link LivingEntity} 获得发光
     *       {@code SIGNAL_FLARE_GLOW_TICKS} 刻（45 秒 = 900 刻，等级 0，{@code ambient=false, visible=false}），
     *       <b>排除射手</b>；</li>
     *   <li>不造成伤害、不点燃、不破坏方块、不改光照 / 方块。</li>
     * </ul>
     */
    private void triggerSignalFlare(ServerLevel level) {
        if (this.signalTriggered) {
            return;
        }
        this.signalTriggered = true;
        Vec3 center = this.position();
        Entity owner = this.getOwner();
        // 2026-12-31 用户要求“信号箭的荧光按区块实现：点亮自身所在周围的 9 个区块的所有生物”——
        // 不再用 32 格球形半径；以箭所在区块为中心，AABB 覆盖 (2R+1)×(2R+1) 区块（R=1 → 3×3）的全高度，
        // 再用 inSignalFlareChunkRange 按实体所在区块做精确过滤（球半径改区块方阵，不含射手）。
        ChunkPos centerChunk = this.chunkPosition();
        int minChunkX = centerChunk.x - RangedBalance.SIGNAL_FLARE_CHUNK_RADIUS;
        int minChunkZ = centerChunk.z - RangedBalance.SIGNAL_FLARE_CHUNK_RADIUS;
        int maxChunkX = centerChunk.x + RangedBalance.SIGNAL_FLARE_CHUNK_RADIUS;
        int maxChunkZ = centerChunk.z + RangedBalance.SIGNAL_FLARE_CHUNK_RADIUS;
        AABB search = new AABB(
                minChunkX << 4, level.getMinBuildHeight(), minChunkZ << 4,
                (maxChunkX + 1) << 4, level.getMaxBuildHeight(), (maxChunkZ + 1) << 4);
        for (LivingEntity living : level.getEntitiesOfClass(LivingEntity.class, search,
                e -> e.isAlive() && e != owner
                        && RangedBalance.inSignalFlareChunkRange(centerChunk.x, centerChunk.z,
                                e.chunkPosition().x, e.chunkPosition().z))) {
            living.addEffect(new MobEffectInstance(MobEffects.GLOWING,
                    RangedBalance.SIGNAL_FLARE_GLOW_TICKS, 0, false, false), this.getEffectSource());
        }
        spawnSignalFlareBurst(level, center);
        scheduleSignalFlareAfterglow(level, center);
        level.playSound(null, center.x, center.y, center.z,
                SoundEvents.FIREWORK_ROCKET_LARGE_BLAST, SoundSource.PLAYERS, 4.0F, 1.0F);
        level.playSound(null, center.x, center.y, center.z,
                SoundEvents.FIREWORK_ROCKET_TWINKLE, SoundSource.PLAYERS, 4.0F, 1.0F);
        this.discard();
    }

    // ══════════════════════════════════════════════════════════════════
    //  信号弹红色光效：爆点大爆发 + 约 60 刻红色余辉（仅服务端）
    // ══════════════════════════════════════════════════════════════════

    /** 红色尘粒（{@link DustParticleOptions}；1.21.1 构造 = {@code new DustParticleOptions(Vector3f, scale)}）。 */
    private static DustParticleOptions redDust(float green, float blue, float scale) {
        return new DustParticleOptions(new Vector3f(
                RangedBalance.SIGNAL_FLARE_RED_R, green, blue), scale);
    }

    /**
     * 爆点<b>红色大爆发</b>（主视觉）：480 粒主红尘粒（scale 4.0，散布 0.75 格 / 初速 0.07）+ 390 粒橙红外圈
     * 尘粒（scale 2.8，散布 1.6 / 初速 0.045）+ 72 粒舞台烟花火星（{@code ParticleTypes.FIREWORK}，散布 0.9 /
     * 初速 0.06）+ 48 粒 {@code END_ROD}（散布 0.5 / 初速 0.05）+ 白色 {@code FLASH} 爆闪。
     * 2026-12-31 用户要求“信号箭粒子范围过大，调小一半，但是要更密”：相对上一版（320/260/48/32、
     * 散布 1.5/3.2/1.8/1.0、初速 0.14/0.09/0.12/0.10）把散布与初速全部减半、粒数提升。
     */
    private static void spawnSignalFlareBurst(ServerLevel level, Vec3 center) {
        DustParticleOptions core = redDust(RangedBalance.SIGNAL_FLARE_RED_G,
                RangedBalance.SIGNAL_FLARE_RED_B, RangedBalance.SIGNAL_FLARE_BURST_SCALE);
        DustParticleOptions outer = redDust(0.32F, 0.12F, RangedBalance.SIGNAL_FLARE_OUTER_SCALE);
        level.sendParticles(core, center.x, center.y, center.z,
                RangedBalance.SIGNAL_FLARE_BURST_PARTICLES,
                RangedBalance.SIGNAL_FLARE_BURST_SPREAD, RangedBalance.SIGNAL_FLARE_BURST_SPREAD,
                RangedBalance.SIGNAL_FLARE_BURST_SPREAD, RangedBalance.SIGNAL_FLARE_BURST_SPEED);
        level.sendParticles(outer, center.x, center.y, center.z,
                RangedBalance.SIGNAL_FLARE_OUTER_PARTICLES,
                RangedBalance.SIGNAL_FLARE_OUTER_SPREAD, RangedBalance.SIGNAL_FLARE_OUTER_SPREAD,
                RangedBalance.SIGNAL_FLARE_OUTER_SPREAD, RangedBalance.SIGNAL_FLARE_OUTER_SPEED);
        // 舞台烟花火星：让信号弹爆炸更像一场真正的烟花（红主色 + 彩色余星）。
        level.sendParticles(ParticleTypes.FIREWORK, center.x, center.y, center.z,
                RangedBalance.SIGNAL_FLARE_FIREWORK_PARTICLES,
                RangedBalance.SIGNAL_FLARE_FIREWORK_SPREAD, RangedBalance.SIGNAL_FLARE_FIREWORK_SPREAD,
                RangedBalance.SIGNAL_FLARE_FIREWORK_SPREAD, RangedBalance.SIGNAL_FLARE_FIREWORK_SPEED);
        // 少量白色瞬间爆闪（只做点睛，主色仍是红）。
        level.sendParticles(ParticleTypes.FLASH, center.x, center.y, center.z,
                8, 0.0, 0.0, 0.0, 0.0);
        level.sendParticles(ParticleTypes.END_ROD, center.x, center.y, center.z,
                RangedBalance.SIGNAL_FLARE_ROD_PARTICLES,
                RangedBalance.SIGNAL_FLARE_ROD_SPREAD, RangedBalance.SIGNAL_FLARE_ROD_SPREAD,
                RangedBalance.SIGNAL_FLARE_ROD_SPREAD, RangedBalance.SIGNAL_FLARE_ROD_SPEED);
    }

    /** 把一次红色余辉注册进到期表：爆开 tick 之后每 6 刻一次、共 15 次（约 90 刻 = 4.5 秒）。 */
    private static void scheduleSignalFlareAfterglow(ServerLevel level, Vec3 center) {
        MinecraftServer server = level.getServer();
        if (server == null) {
            return;
        }
        int totalPulses = RangedBalance.signalFlareAfterglowPulses();
        if (totalPulses <= 0) {
            return;
        }
        AFTERGLOWS.add(new FlareAfterglow(server, level, center,
                server.getTickCount() + RangedBalance.SIGNAL_FLARE_AFTERGLOW_INTERVAL, totalPulses));
    }

    /**
     * 服务端每 tick（{@link ServerTickEvent.Post}）检查到期表：到点就放一次红色余辉脉冲。
     * <p>只服务端触发（该事件只在逻辑服务端发出）；队列为空直接返回；换了服务器实例（退出重进）时
     * 丢弃旧队列，避免跨存档残留；不报错、不新增实体类型 / 方块 / 音效。
     */
    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        if (AFTERGLOWS.isEmpty()) {
            return;
        }
        MinecraftServer server = event.getServer();
        int now = server.getTickCount();
        Iterator<FlareAfterglow> iterator = AFTERGLOWS.iterator();
        while (iterator.hasNext()) {
            FlareAfterglow afterglow = iterator.next();
            if (afterglow.server != server) {
                iterator.remove();
                continue;
            }
            if (afterglow.pulse >= afterglow.totalPulses) {
                iterator.remove();
                continue;
            }
            if (now < afterglow.nextPulseTick) {
                continue;
            }
            spawnSignalFlareAfterglowPulse(afterglow.level, afterglow.center,
                    afterglow.pulse, afterglow.totalPulses);
            afterglow.pulse++;
            afterglow.nextPulseTick = now + RangedBalance.SIGNAL_FLARE_AFTERGLOW_INTERVAL;
            if (afterglow.pulse >= afterglow.totalPulses) {
                iterator.remove();
            }
        }
    }

    /**
     * 一次红色余辉脉冲：红色尘粒按逐渐外扩的球壳分布（起始 1.6 格、每脉冲 +0.3 格；较旧版半径减半），
     * 粒数随脉冲推进略减；内圈橙红余烬 + 首次脉冲少量 {@code END_ROD}；不产生伤害 / 方块变化。
     */
    private static void spawnSignalFlareAfterglowPulse(ServerLevel level, Vec3 center,
                                                       int pulse, int totalPulses) {
        float fade = 1.0F - (float) pulse / (float) totalPulses;
        double shell = RangedBalance.SIGNAL_FLARE_AFTERGLOW_START_RADIUS
                + RangedBalance.SIGNAL_FLARE_AFTERGLOW_EXPAND * pulse;
        int count = Math.max(24, (int) (RangedBalance.SIGNAL_FLARE_AFTERGLOW_PARTICLES
                * (0.55F + 0.45F * fade)));
        DustParticleOptions crimson = redDust(RangedBalance.SIGNAL_FLARE_RED_G,
                RangedBalance.SIGNAL_FLARE_RED_B, RangedBalance.SIGNAL_FLARE_AFTERGLOW_SCALE);
        DustParticleOptions ember = redDust(0.28F, 0.12F, 2.0F);
        level.sendParticles(crimson, center.x, center.y, center.z,
                count, shell, shell * 0.75, shell, 0.02);
        level.sendParticles(ember, center.x, center.y, center.z,
                Math.max(12, count / 3), shell * 0.45, shell * 0.40, shell * 0.45, 0.01);
        if (pulse == 0) {
            level.sendParticles(ParticleTypes.END_ROD, center.x, center.y, center.z,
                    16, shell * 0.5, shell * 0.5, shell * 0.5, 0.02);
        }
    }

    /**
     * <b>信号箭未达高度、命中方块时的轻微燃烧</b>：命中点粒子 + 半径 2.0 格内存活生物点燃 2 秒
     * （不含射手）；不放置火方块、不点燃 / 破坏方块。箭本身由调用方随后 {@code discard()}。
     */
    private void applyMinorBurnOnImpact(ServerLevel level, Vec3 center) {
        this.spawnBurnParticles(level, center);
        Entity owner = this.getOwner();
        double radius = RangedBalance.SIGNAL_BURN_RADIUS;
        AABB search = new AABB(center, center).inflate(radius);
        for (LivingEntity living : level.getEntitiesOfClass(LivingEntity.class, search,
                e -> e.isAlive() && e != owner && e.distanceToSqr(center) <= radius * radius)) {
            living.igniteForSeconds(RangedBalance.SIGNAL_BURN_SECONDS_AREA);
        }
    }

    /** 命中点小火焰 / 烟粒子（燃烧箭 / 信号箭轻微燃烧共用；纯视觉）。 */
    private void spawnBurnParticles(ServerLevel level, Vec3 pos) {
        level.sendParticles(ParticleTypes.FLAME, pos.x, pos.y, pos.z, 8, 0.15, 0.15, 0.15, 0.02);
        level.sendParticles(ParticleTypes.SMOKE, pos.x, pos.y, pos.z, 4, 0.12, 0.12, 0.12, 0.01);
    }

    // ══════════════════════════════════════════════════════════════════
    //  爆裂箭：命中点小爆炸
    // ══════════════════════════════════════════════════════════════════

    /**
     * 爆裂箭引爆（首次命中实体或方块；{@link #detonated} 防重入）：
     * <ul>
     *   <li>{@code source = owner}（射手；无主箭为空 ⇒ 不排除任何实体），伤害来源显式
     *       {@code explosion(owner, this)}（击杀归属射手）；</li>
     *   <li>13 参 {@code Level#explode} + {@link BlastArrowExplosionCalculator} + {@code ExplosionInteraction.NONE}
     *       ⇒ 不破坏方块 / 不点燃 / 不引爆 TNT / 不触发红石，只保留伤害、击退、粒子、声音；</li>
     *   <li>在 explode 自带粒子之外再调 {@link #spawnBlastParticles} 放出清晰可见的爆炸视觉
     *       （EXPLOSION_EMITTER + EXPLOSION 贴图 + 大烟/普通烟 + 火焰 + CRIT/FIREWORK 火星）——纯视觉，
     *       不改伤害 10 / 半径 2.5 / 击退 ×0.5 / 不伤射手 / 不破坏方块 / 音效；</li>
     *   <li>命中即消耗（不回收）。</li>
     * </ul>
     */
    private void detonate(ServerLevel level, Vec3 center) {
        if (this.detonated) {
            return;
        }
        this.detonated = true;
        Entity owner = this.getOwner();
        BlastArrowExplosionCalculator calculator = new BlastArrowExplosionCalculator(
                center, RangedBalance.BLAST_RADIUS, RangedBalance.BLAST_CENTER_DAMAGE,
                RangedBalance.BLAST_KNOCKBACK_MULTIPLIER, owner);
        DamageSource damageSource = level.damageSources().explosion(owner, this);
        level.explode(owner, damageSource, calculator, center.x, center.y, center.z,
                RangedBalance.BLAST_RADIUS, false, Level.ExplosionInteraction.NONE, true,
                ParticleTypes.EXPLOSION, ParticleTypes.EXPLOSION_EMITTER, SoundEvents.GENERIC_EXPLODE);
        spawnBlastParticles(level, center);
        this.discard();
    }

    /**
     * <b>爆裂箭爆炸的可见粒子</b>（2026-12-31 用户要求“爆炸箭做一下爆炸的粒子效果”）——
     * 在 {@code explode} 自带的 1 个爆炸贴图之外再叠加一层肉眼清晰可见的爆炸视觉（全部为原版
     * {@code ParticleTypes}，数量来自 {@link RangedBalance} 的 {@code BLAST_*} 常量；纯视觉，无伤害、
     * 不改方块、不新增音效 / 贴图 / 实体）：
     * <ul>
     *   <li>{@code EXPLOSION_EMITTER} ×1（爆心大爆炸）+ {@code EXPLOSION} ×5（爆心周围约 0.9 格）；</li>
     *   <li>烟：{@code LARGE_SMOKE} 6 + {@code SMOKE} 28（合计 34 粒，约 2 格范围扩散）；</li>
     *   <li>火焰 {@code FLAME} 20 粒 + {@code CRIT} 火星 28 粒 + {@code FIREWORK} 火星 20 粒（合计 48 粒火星）。</li>
     * </ul>
     */
    private static void spawnBlastParticles(ServerLevel level, Vec3 center) {
        level.sendParticles(ParticleTypes.EXPLOSION_EMITTER, center.x, center.y, center.z,
                RangedBalance.BLAST_EXPLOSION_EMITTERS, 0.0, 0.0, 0.0, 0.0);
        level.sendParticles(ParticleTypes.EXPLOSION, center.x, center.y, center.z,
                RangedBalance.BLAST_EXPLOSION_SPRITES, 0.9, 0.5, 0.9, 0.0);
        level.sendParticles(ParticleTypes.LARGE_SMOKE, center.x, center.y, center.z,
                RangedBalance.BLAST_LARGE_SMOKE_PARTICLES, 1.2, 0.9, 1.2, 0.04);
        level.sendParticles(ParticleTypes.SMOKE, center.x, center.y, center.z,
                RangedBalance.BLAST_SMOKE_PARTICLES, 1.8, 1.2, 1.8, 0.06);
        level.sendParticles(ParticleTypes.FLAME, center.x, center.y, center.z,
                RangedBalance.BLAST_FLAME_PARTICLES, 1.0, 0.5, 1.0, 0.05);
        level.sendParticles(ParticleTypes.CRIT, center.x, center.y, center.z,
                RangedBalance.BLAST_SPARK_PARTICLES, 1.4, 0.8, 1.4, 0.35);
        level.sendParticles(ParticleTypes.FIREWORK, center.x, center.y, center.z,
                RangedBalance.BLAST_FIREWORK_PARTICLES, 1.2, 0.8, 1.2, 0.20);
    }

    /** 拾取物品：按种类返回对应特殊箭（例如穿甲箭 → {@code unit_operations:armor_piercing_arrow}）。 */
    @Override
    protected ItemStack getDefaultPickupItem() {
        return new ItemStack(this.getKind().item());
    }
}
