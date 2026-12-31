/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.bootstrap.ModRangedComponents.RepeaterPhase;
import com.rog.unit_operations.bootstrap.ModRangedComponents.RepeaterState;
import com.rog.unit_operations.enchant.RangedEnchantEffects;
import com.rog.unit_operations.enchant.RelicEnchantKeys;

import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.util.Unit;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.CrossbowItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.enchantment.EnchantmentEffectComponents;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.function.Predicate;

/**
 * <b>连弩（5 把共用一个类）</b> —— {@code RepeatingCrossbowItem extends CrossbowItem}，构造传一档
 * {@link RangedBalance.CrossbowSpec}。数值按 <b>R8</b>（唯一真值源 {@link RangedBalance}），状态机 / 组件按 R5 §6.3 / §6.5。
 *
 * <h2>操作（长按连发 + 连点；同一最小间隔 I，按下即射若冷却已好；空仓即停，松开留弹；换弹后必须重按）</h2>
 * <ol>
 *   <li><b>弹匣非空</b>按右键（{@link #use}）：若冷却已结束（{@code now >= state.nextShotGameTick()}）则按下瞬间
 *       <b>立即发射一轮</b>（{@link #fireVolley}，用传入 hand），并进入使用状态（{@code UseAnim.CROSSBOW}）：
 *       <ul>
 *         <li><b>长按</b>：之后由 {@code onUseTick → tickFiring} 每 I 刻继续一轮，直到空仓；空仓立刻置
 *             {@code IDLE}（本次按住不再做任何事，不自动装填）；</li>
 *         <li><b>连续短按（连点）与长按共用同一最小间隔 I</b>：松手 {@code releaseUsing} 把状态置 {@code IDLE}
 *             但<b>保留 {@code nextShotGameTick}</b>；冷却内再次点击（{@code now < nextShotGameTick}）<b>不会发射</b>，
 *             只置 {@code FIRING, nextShotGameTick} 并进入使用状态——一直按住则到点由 tickFiring 发射，
 *             提前松手则这次点击不出弹；冷却结束后点击即首发。每次按下最多 1 轮；</li>
 *       </ul>
 *   </li>
 *   <li><b>弹匣空</b>按右键：有箭（或创造）→ {@code RELOADING}；没有 → {@code fail}（不进入使用状态）；</li>
 *   <li><b>装填中</b>按住：经过 {@code R_eff} 刻（含快充：每级 −0.25 秒、下限 0）→ 按<b>单一箭种</b>规则扫背包
 *       填入弹匣（{@link #fillMagazine}：副手 → 主手（若是箭）→ 快捷栏 / 背包 0..35 遇到的<b>第一种箭</b>为唯一
 *       箭种，之后只装同种箭、绝不混装；创造模式选中箭种后整匣复制该箭种、不扣物品也不受堆叠数量限制；
 *       生存模式只扣同种箭实际数量、不足则留空；背包完全没有箭时创造才用默认弹药补满）→ 状态置 {@code IDLE} 并结束本次使用
 *       （{@code stopUsingItem}，若为 {@code ServerPlayer}）；<b>不转 {@code FIRING}、不自动射击</b>，
 *       弹匣保留。装填完成后<b>必须松开右键、再重新按住</b>（新一次 {@link #use}）才会开火
 *       （R7 用户要求“连弩换弹后不要立刻进行射击”；新一次 use 同样按下立即首发）；</li>
 *   <li><b>任意时刻松开右键</b>（{@link #releaseUsing}）：置 {@code IDLE}；<b>弹匣里已有的箭保留</b>，
 *       未完成的装填清零（不扣箭、不部分装填）；再按住（新一次 {@link #use}）：有弹且冷却已好 → 立即首发并进入连发、
 *       空仓 → 重新装填。</li>
 * </ol>
 *
 * <h2>关键实现口径</h2>
 * <ul>
 *   <li>使用时长 72000、{@code useOnRelease = true}：避免按住到固定时长被 {@code completeUsingItem} 截断
 *       {@code onUseTick}；松手由 {@code releaseUsing} 清状态。</li>
 *   <li>装填 / 发射只在服务端执行（{@code level instanceof ServerLevel}）；客户端只读同步组件做模型。</li>
 *   <li><b>R9 发射重构</b>：{@link #fireVolley}(level, player, stack, hand, now) 被两处共用——
 *       {@link #use}（服务端、弹匣非空时<b>立即同步调用</b>，hand = 本次使用传入的 hand；此刻尚未
 *       startUsingItem，不能依赖 {@code getUsedItemHand()}）与 {@link #tickFiring}（到点后调用，
 *       hand = {@code player.getUsedItemHand()}）。fireVolley 内取队首 min(多重射击数, 弹匣数) 发 →
 *       shoot → 写剩余弹匣：剩余非空 → {@code FIRING, now + I}，否则 {@code IDLE}；超压供弹尾发判定与
 *       pending 字段在此设置 / 清零（try/finally 保证异常也不遗留）；武器被打碎（stack 为空）不再写组件。</li>
 *   <li><b>R9-A 冷却门（连点不得突破 I）</b>：{@code use} 只在 {@code now >= nextShotGameTick} 时发射；
 *       冷却中只置 {@code FIRING, nextShotGameTick} 等 tickFiring 到点。{@code releaseUsing} 写
 *       {@code IDLE + 保留 nextShotGameTick}（{@link ModRangedComponents#stateOf} 读回；直接写组件，
 *       因 {@code ModRangedComponents.setState(IDLE, x)} 会归一为 0）。装填完成与空仓 / 打空弹匣仍写
 *       {@code IDLE, 0}（换弹后重按即首发；空仓按键本来就是 RELOADING）。</li>
 *   <li><b>物品提示</b>：按用户要求删除数值长行（{@code TOOLTIP_STATS_KEY} 已移除），只保留动态弹匣状态词条——
 *       {@link #TOOLTIP_MAGAZINE_KEY} 4 参数 (当前数量, 容量, {@link #magazineSummary(List) 已装箭种汇总}, 下一发名称)，
 *       空仓用 {@link #TOOLTIP_EMPTY_KEY}；数值 / 操作说明见工法手册。</li>
 *   <li><b>创造射箭回收</b>：{@link #fireVolley} 在射手有无限材料时给传出的每发副本打
 *       {@code DataComponents.INTANGIBLE_PROJECTILE} → 原版 {@code AbstractArrow} 置 {@code pickup = CREATIVE_ONLY}
 *       （仅创造玩家可捡、不入背包）；生存射箭不加标记 → {@code ALLOWED}。</li>
 *   <li>固定伤害不暴击（{@code shoot(..., isCrit = false, ...)}），基础伤害 {@code B = D / V}；
 *       继承的 {@code shoot} 自动处理 Multishot 散布 / 逐发扣 1 耐久 / Piercing / Flame。</li>
 *   <li>Multishot：{@code processProjectileCount} = 3 时一次扳机取队首 min(3, 弹匣数) 发，
 *       按原版散布（0 / ±10°）发射，耗 3 发 / 3 耐久；剩余不足 3 发就按剩余发射。</li>
 *   <li>不放烟花：{@link #getSupportedHeldProjectiles()} / {@link #getAllSupportedProjectiles()} 都是
 *       {@code ARROW_ONLY}（读 {@code #minecraft:arrows}，含 4 种特殊箭）；弹匣只收箭。</li>
 *   <li>重登后弹匣保留（{@code magazine} 持久）；{@code repeater_state} 不持久 ⇒ 自动回 {@code IDLE}。</li>
 *   <li><b>遗物附魔（事件层，见 {@link RangedEnchantEffects}）</b>：{@code overpressure_feed} 超压供弹——
 *       {@link #tickFiring} 在“弹匣最后一发”的齐射上把固定附加伤害（I +1 / II +2）交给
 *       {@link #customArrow} 登记到该箭，由 {@code RangedEnchantEffects} 的伤害事件加上（固定值、不受
 *       力量 / 附魔倍率放大、每匣最多 1 次）；{@code self_loading} 自装填 / 弹道校准 / 震荡弹头 /
 *       长航 / 矢量喷口均在 {@link RangedEnchantEffects} 里实现，本类只挂超压供弹的尾发标记。</li>
 *   <li>装填完成后“仍算正在持握、但状态为 {@code IDLE}”：{@code stopUsingItem} 后立刻以 {@code IDLE}
 *       重新 {@code startUsingItem}，堵住客户端“按住右键且未处于使用态时每 4 tick 自动重发 use()”的
 *       原版输入循环（详见 {@link #tickReloading} 末段注释）。按住期间既不装填也不射击；松开后
 *       新一次 use() 才开火。模型 {@code reloading} 立刻变 0、{@code loaded} 变 1（弹匣非空）。</li>
 * </ul>
 */
public class RepeatingCrossbowItem extends CrossbowItem {

    /** 工具提示 lang 键：当前数量 / 容量 / 已装箭种汇总 / 下一发（4 个参数；本类唯一保留的物品提示）。 */
    public static final String TOOLTIP_MAGAZINE_KEY = "tooltip.unit_operations.repeating_crossbow.magazine";
    /** 工具提示 lang 键：空弹匣提示（无参数）。 */
    public static final String TOOLTIP_EMPTY_KEY = "tooltip.unit_operations.repeating_crossbow.empty";

    /** 装填音效默认值（与 {@code CrossbowItem} 内置默认一致；其 {@code getChargingSounds} 是包内方法不可调）。 */
    private static final CrossbowItem.ChargingSounds DEFAULT_CHARGING_SOUNDS =
            new CrossbowItem.ChargingSounds(
                    Optional.of(SoundEvents.CROSSBOW_LOADING_START),
                    Optional.of(SoundEvents.CROSSBOW_LOADING_MIDDLE),
                    Optional.of(SoundEvents.CROSSBOW_LOADING_END));

    private final RangedBalance.CrossbowSpec spec;

    /**
     * 超压供弹（{@code overpressure_feed}）：本次 {@link #shoot} 的齐射里，第
     * {@link #pendingOverpressureProjectiles} 发（= 最后一发）要附加的固定伤害（0 = 本次不触发）。
     * <p>仅服务端主线程使用：{@link #fireVolley} 在调用 {@code shoot} 前设置，{@link #customArrow}
     * 在 {@code shoot} 同步回调里逐发递减并登记，{@code shoot} 返回后清零。仅当这一轮打完后弹匣为空
     * （即打到“弹匣内最后 1 发”）才设置；每匣最多 1 次。
     */
    private int pendingOverpressureBonus;
    /** 本次 {@link #shoot} 还剩几发未在 {@link #customArrow} 里登记（到 0 的那一发 = 弹匣最后一发）。 */
    private int pendingOverpressureProjectiles;

    public RepeatingCrossbowItem(RangedBalance.CrossbowSpec spec, Item.Properties properties) {
        super(properties);
        this.spec = spec;
    }

    /** 这一把的数值（RangedBalance 唯一真值源）。 */
    public RangedBalance.CrossbowSpec spec() {
        return this.spec;
    }

    // ══════════════════════════════════════════════════════════════════
    //  右键 / 按住 / 松开
    // ══════════════════════════════════════════════════════════════════

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        List<ItemStack> magazine = ModRangedComponents.sanitizedMagazineOf(stack, this.spec.magazineCapacity());
        boolean hasRounds = !magazine.isEmpty();
        boolean canReload = hasRounds || player.hasInfiniteMaterials() || !player.getProjectile(stack).isEmpty();
        if (!canReload) {
            return InteractionResultHolder.fail(stack);
        }
        if (!level.isClientSide) {
            if (hasRounds) {
                // 🔴 R9-A：连点与长按共用同一最小间隔 I（spec.burstIntervalTicks）。
                //    - 冷却已好（now >= nextShotGameTick）：按下瞬间立即发射一轮（长按 = 之后 onUseTick 每 I 刻继续；
                //      连点 = 每次按下最多 1 轮，松开保留冷却，不能绕过 I）。此刻还没 startUsingItem，必须用本次
                //      use 传入的 hand 调 shoot，不能用 player.getUsedItemHand()。
                //    - 冷却中（now < nextShotGameTick）：不发射，只置 FIRING, readyAt 并进入使用状态——一直按住
                //      则到 readyAt 由 tickFiring 发射；提前松手则本次点击不出弹。
                RepeaterState state = ModRangedComponents.stateOf(stack);
                long now = level.getGameTime();
                long readyAt = state.nextShotGameTick();
                if (now >= readyAt) {
                    this.fireVolley((ServerLevel) level, player, stack, hand, now);
                    if (stack.isEmpty()) {
                        // 这一轮把连弩耐久打空（stack 被 hurtAndBreak 打碎）：不能再 startUsingItem。
                        return InteractionResultHolder.consume(stack);
                    }
                } else {
                    ModRangedComponents.setState(stack, RepeaterPhase.FIRING, readyAt);
                }
            } else {
                // 空仓且能找到箭 / 创造：先装填；装填完成后保持 IDLE 停火（R7），必须松开再按才开火。
                ModRangedComponents.setState(stack, RepeaterPhase.RELOADING, 0L);
            }
        }
        player.startUsingItem(hand);
        return InteractionResultHolder.consume(stack);
    }

    /**
     * 松开右键：状态置 {@code IDLE}，<b>保留弹匣</b>，并<b>保留当前连发冷却 {@code nextShotGameTick}</b>
     * （R9-A：松开后立刻再点，若还在冷却内也不会立即开火——连点不能绕过最小间隔 I；冷却结束后点击即首发）。
     * 装填中 / 原本就是 IDLE 0 的 nextShot 为 0，保持 0；装填进度清零（填弹只在完成那一刻发生）。
     * <p>注意：{@code ModRangedComponents.setState(stack, IDLE, x)} 会把状态归一为 {@code RepeaterState.IDLE(0)}，
     * 所以这里直接写组件以保留冷却刻。
     */
    @Override
    public void releaseUsing(ItemStack stack, Level level, LivingEntity entityLiving, int timeLeft) {
        if (!level.isClientSide && !stack.isEmpty()) {
            long keepNextShot = ModRangedComponents.stateOf(stack).nextShotGameTick();
            stack.set(ModRangedComponents.REPEATER_STATE.get(),
                    new RepeaterState(RepeaterPhase.IDLE, keepNextShot));
        }
    }

    @Override
    public void onUseTick(Level level, LivingEntity livingEntity, ItemStack stack, int count) {
        if (!(level instanceof ServerLevel serverLevel) || !(livingEntity instanceof Player player)) {
            return;
        }
        RepeaterState state = ModRangedComponents.stateOf(stack);
        long now = level.getGameTime();
        switch (state.phase()) {
            case RELOADING -> this.tickReloading(serverLevel, player, stack, count);
            case FIRING -> this.tickFiring(serverLevel, player, stack, state, now);
            case IDLE -> {
                // 空仓停火后本次按住不再做事；必须松开再按才会重新装填 / 连发。
            }
        }
    }

    /** 使用时长拉满到 72000（同弓）：装填 / 连发节奏由状态机与 {@code nextShotGameTick} 自己管。 */
    @Override
    public int getUseDuration(ItemStack stack, LivingEntity entity) {
        return 72000;
    }

    /** 必须为 true：松手才走 {@code releaseUsing} 而不是 {@code completeUsingItem}。 */
    @Override
    public boolean useOnRelease(ItemStack stack) {
        return true;
    }

    /** 连弩不放烟花：手持弹药与背包弹药都只认 {@code #minecraft:arrows}。 */
    @Override
    public Predicate<ItemStack> getSupportedHeldProjectiles() {
        return ARROW_ONLY;
    }

    /** 弹匣只收箭（{@code ARROW_ONLY} 读 {@code #minecraft:arrows}，含 4 种特殊箭，不含烟花）。 */
    @Override
    public Predicate<ItemStack> getAllSupportedProjectiles() {
        return ARROW_ONLY;
    }

    // ══════════════════════════════════════════════════════════════════
    //  状态机：装填
    // ══════════════════════════════════════════════════════════════════

    /**
     * 装填中：按 {@code elapsed} 播 20% / 50% 音效；到 {@code R_eff} 扫背包填弹、置 {@code IDLE} 并结束
     * 本次使用（R7：<b>不转 FIRING、不自动射击</b>；玩家松开后再按住才开火）。
     */
    private void tickReloading(ServerLevel level, Player player, ItemStack stack, int remainingUseTicks) {
        int elapsed = this.getUseDuration(stack, player) - remainingUseTicks;
        int reloadTicks = this.effectiveReloadTicks(stack, player);
        CrossbowItem.ChargingSounds sounds = chargingSounds(stack);
        int startAt = Math.max(1, reloadTicks / 5);
        int midAt = Math.max(1, reloadTicks / 2);
        if (elapsed == startAt) {
            playChargingSound(level, player, sounds.start(), 0.5F, 1.0F);
        }
        if (elapsed == midAt) {
            playChargingSound(level, player, sounds.mid(), 0.5F, 1.0F);
        }
        if (elapsed < reloadTicks) {
            return;
        }
        List<ItemStack> loaded = this.fillMagazine(player, stack);
        if (loaded.isEmpty()) {
            ModRangedComponents.setState(stack, RepeaterPhase.IDLE, 0L);
            return;
        }
        ModRangedComponents.writeMagazine(stack, loaded, this.spec.magazineCapacity());
        // 🔴 R7：装填完成只补弹 + 停火——组件置 IDLE，不切 FIRING、本 tick / 下一 tick 都不发射；弹匣保留。
        ModRangedComponents.setState(stack, RepeaterPhase.IDLE, 0L);
        playChargingSound(level, player, sounds.end(), 1.0F,
                1.0F / (level.getRandom().nextFloat() * 0.5F + 1.0F) + 0.2F);
        if (player instanceof ServerPlayer serverPlayer) {
            InteractionHand usedHand = serverPlayer.getUsedItemHand();
            // 结束本次“装填使用”（清使用态 / 进度；音效与进度不再推进）。
            serverPlayer.stopUsingItem();
            // ⚠️ 为什么要紧接着以 IDLE 重新 startUsingItem，而不是停在这里：
            //    原版客户端 Minecraft.handleKeybinds 在“右键按住 && rightClickDelay==0 &&
            //    !player.isUsingItem()”时会自动重复 startUseItem()（约每 4 tick 一次）。若服务端
            //    只 stopUsingItem，客户端同步到“未使用”后下一 tick 就会自动重发 use()；此时弹匣已满
            //    ⇒ 服务端 use() 立刻切 FIRING 并开火，正好回到“换弹后立刻射击”的旧行为。
            //    这里立刻以 IDLE 重新持握（不写 FIRING、不发射）：客户端始终看到“使用中”，不会自动
            //    重发 use()；按住期间 onUseTick 走 IDLE 分支什么都不做（不装填也不射击），松开时
            //    releaseUsing 清状态，之后新一次 use() 才 FIRING。
            serverPlayer.startUsingItem(usedHand);
        }
    }

    /**
     * 有效装填刻数：{@code max(0, floor(modifyCrossbowChargingTime(stack, shooter, R / 20F) × 20F))}。
     * <p>原版快充每级 −0.25 秒（−5 刻）；{@code +1e-3} 刻容差抵消 {@code R/20F} 与 {@code −0.25F}
     * 的浮点误差（不加容差 26 刻会被 floor 成 25、快充 III 后 11 刻变 10 刻）。容差远小于 1 刻，
     * 不改变任何真实的装填刻数。
     */
    public int effectiveReloadTicks(ItemStack stack, LivingEntity shooter) {
        float seconds = this.spec.reloadTicks() / 20.0F;
        float modified = EnchantmentHelper.modifyCrossbowChargingTime(stack, shooter, seconds);
        return Math.max(0, Mth.floor(modified * 20.0F + 1.0E-3F));
    }

    /**
     * 从背包扫箭填入弹匣 —— <b>每次只装一种箭，绝不混装</b>（2026-12-31 用户 bug 修复：
     * “目前的装填有 bug，会乱装，尤其是创造模式下，副手拿穿甲箭，但是会混进去普通箭和其他箭”）。
     *
     * <p><b>选种顺序</b>（与旧扫描顺序一致）：① 副手 → ② 主手（若也是箭；连弩在副手时主手箭优先）→
     * ③ {@code inventory.items} 0..35（快捷栏 0–8 → 背包 9–35）→ 遇到的第一种箭（{@code #minecraft:arrows}）
     * 即本次唯一箭种。若弹匣里已有弹（边界情况，例如数据包写入 / 中途补装），以<b>首发弹的箭种</b>为准。
     * “同种箭”用 {@link ItemStack#isSameItemSameComponents(ItemStack, ItemStack)} 判定（同类药水箭按药水区分）。
     *
     * <ul>
     *   <li><b>创造模式</b>：选中箭种后把整个弹匣（至容量）全部填成该箭种（复制该箭种 {@code copyWithCount(1)}），
     *       <b>不扣物品、也不受该堆叠数量限制</b>——例如副手只有 1 支穿甲箭，也整匣（如 20 发特种钢连弩）都是
     *       穿甲箭，绝不混入普通箭或其他箭；背包里<b>完全没有箭</b>时才用 {@link #getDefaultCreativeAmmo}
     *       （默认普通箭）补满；</li>
     *   <li><b>生存模式</b>：只从同箭种的多组堆叠（副手 → 主手 → 物品栏 0..35）按实际数量逐支扣减补至容量；
     *       该箭种总数不足容量就只装实际数量（其余空着），<b>绝不拿普通箭或其他箭种补满</b>；</li>
     *   <li>每项都是 {@code copyWithCount(1)}；保留容量上限、FIFO 出弹、扣减与主手去重逻辑。</li>
     * </ul>
     */
    private List<ItemStack> fillMagazine(Player player, ItemStack weapon) {
        int capacity = this.spec.magazineCapacity();
        List<ItemStack> loaded = new ArrayList<>(
                ModRangedComponents.sanitizedMagazineOf(weapon, capacity));
        boolean creative = player.hasInfiniteMaterials();
        // 单一箭种不变量：若弹匣已有弹（边界情况），只保留与首发弹同种的弹，绝不让旧数据/其它来源造成混装。
        if (!loaded.isEmpty()) {
            ItemStack firstRound = loaded.get(0);
            loaded.removeIf(round -> !isSameAmmoType(round, firstRound));
        }
        // 选种：已有弹 → 首发弹箭种；否则按 ①副手 → ②主手 → ③物品栏 0..35 找第一种箭。
        ItemStack typeStack = loaded.isEmpty() ? null : loaded.get(0);
        if (typeStack == null && ModRangedComponents.isArrowAmmo(player.getOffhandItem())) {
            typeStack = player.getOffhandItem();
        }
        if (typeStack == null && ModRangedComponents.isArrowAmmo(player.getMainHandItem())) {
            typeStack = player.getMainHandItem();
        }
        for (int slot = 0; typeStack == null && slot < player.getInventory().items.size(); slot++) {
            ItemStack candidate = player.getInventory().items.get(slot);
            if (ModRangedComponents.isArrowAmmo(candidate)) {
                typeStack = candidate;
            }
        }
        if (typeStack == null) {
            // 背包完全没有箭：创造模式才用默认弹药（普通箭）补满；生存模式返回已有（通常为空）。
            if (creative && loaded.size() < capacity) {
                ItemStack filler = this.getDefaultCreativeAmmo(player, weapon);
                if (ModRangedComponents.isArrowAmmo(filler)) {
                    while (loaded.size() < capacity) {
                        loaded.add(filler.copyWithCount(1));
                    }
                }
            }
            return loaded;
        }
        if (creative) {
            // 创造：选中箭种后整匣（至容量）全部复制该箭种；不扣物品、不受该堆叠数量限制。
            while (loaded.size() < capacity) {
                loaded.add(typeStack.copyWithCount(1));
            }
            return loaded;
        }
        // 生存：只从同箭种的多组堆叠扣减，顺序同扫描顺序（副手 → 主手 → 物品栏 0..35）。
        if (isSameAmmoType(player.getOffhandItem(), typeStack)) {
            takeAmmoFrom(player.getOffhandItem(), loaded, capacity, typeStack);
        }
        boolean mainHandScanned = false;
        if (loaded.size() < capacity && isSameAmmoType(player.getMainHandItem(), typeStack)) {
            takeAmmoFrom(player.getMainHandItem(), loaded, capacity, typeStack);
            mainHandScanned = true;
        }
        for (int slot = 0; slot < player.getInventory().items.size() && loaded.size() < capacity; slot++) {
            if (mainHandScanned && slot == player.getInventory().selected) {
                // 主手箭已在上面扫过，避免同一格重复计数。
                continue;
            }
            ItemStack candidate = player.getInventory().items.get(slot);
            if (isSameAmmoType(candidate, typeStack)) {
                takeAmmoFrom(candidate, loaded, capacity, typeStack);
            }
        }
        return loaded;
    }

    /** 是否为与 {@code typeStack} 同种的箭（{@code isSameItemSameComponents}；空栈 / 非箭一律 false）。 */
    private static boolean isSameAmmoType(ItemStack candidate, ItemStack typeStack) {
        return ModRangedComponents.isArrowAmmo(candidate)
                && ItemStack.isSameItemSameComponents(candidate, typeStack);
    }

    /** 从一个槽位取同种箭：最多取到容量满；生存模式逐支扣减该槽位（调用前已确认同种箭）。 */
    private static void takeAmmoFrom(ItemStack source, List<ItemStack> loaded, int capacity, ItemStack typeStack) {
        if (loaded.size() >= capacity || !isSameAmmoType(source, typeStack)) {
            return;
        }
        int take = Math.min(capacity - loaded.size(), source.getCount());
        for (int i = 0; i < take; i++) {
            loaded.add(source.copyWithCount(1));
        }
        source.shrink(take);
    }

    // ══════════════════════════════════════════════════════════════════
    //  状态机：连发
    // ══════════════════════════════════════════════════════════════════

    /**
     * 连发中：到点后发射一轮（长按节奏）。空仓立刻 {@code IDLE}；未到 {@code nextShotGameTick} 不射。
     * <p>持握中的 hand 用 {@link Player#getUsedItemHand()}（此时已在 startUsingItem 状态）。
     */
    private void tickFiring(ServerLevel level, Player player, ItemStack stack, RepeaterState state, long now) {
        List<ItemStack> magazine = ModRangedComponents.sanitizedMagazineOf(stack, this.spec.magazineCapacity());
        if (magazine.isEmpty()) {
            ModRangedComponents.setState(stack, RepeaterPhase.IDLE, 0L);
            return;
        }
        if (now < state.nextShotGameTick()) {
            return;
        }
        this.fireVolley(level, player, stack, player.getUsedItemHand(), now);
    }

    /**
     * <b>发射一轮齐射</b>（R9 重构：{@link #use} 按下瞬间与 {@link #tickFiring} 长按到点共用）：
     * <ul>
     *   <li>取弹匣队首 {@code min(多重射击数, 弹匣数)} 发（Multishot：processProjectileCount 无附魔 = 1、
     *       多重 = 3；不足 3 发按剩余发射；固定伤害不暴击）；</li>
     *   <li>调用继承的 {@code shoot(level, player, hand, stack, volley, V, 1.0F, false, null)}——
     *       <b>hand 显式传入</b>：{@link #use} 里此时尚未 startUsingItem，必须使用本次 use 的 hand；
     *       {@link #tickFiring} 里传 {@code player.getUsedItemHand()}；</li>
     *   <li>遗物附魔「超压供弹」：仅当这一轮打空弹匣（{@code rounds == magazine.size()}）时，按
     *       {@code overpressure_feed} 等级给最后一发登记固定 +1/+2（{@link #customArrow} 同步回调消费
     *       pending 字段）；pending 字段用 try/finally 清零，任何早退 / 异常都不遗留；</li>
     *   <li>写剩余弹匣并更新状态：剩余非空 → {@code FIRING, now + I}（长按下一轮在 I 刻后；松手后
     *       releaseUsing 置 IDLE 但保留 nextShot = now + I，故连点仍受同一最小间隔 I 约束）；空 → {@code IDLE, 0}；</li>
     *   <li>武器在本轮被耐久耗尽打碎（{@code stack} 变空）→ 不再写任何组件。</li>
     * </ul>
     */
    private void fireVolley(ServerLevel level, Player player, ItemStack stack, InteractionHand hand, long now) {
        List<ItemStack> magazine = ModRangedComponents.sanitizedMagazineOf(stack, this.spec.magazineCapacity());
        if (magazine.isEmpty()) {
            if (!stack.isEmpty()) {
                ModRangedComponents.setState(stack, RepeaterPhase.IDLE, 0L);
            }
            return;
        }
        // Multishot：processProjectileCount 无附魔 = 1、Multishot = 3；不足 3 发按剩余发射。
        int requested = EnchantmentHelper.processProjectileCount(level, stack, player, 1);
        int rounds = Math.min(Math.max(1, requested), magazine.size());
        // 创造模式射箭的回收规则（对齐原版 ProjectileWeaponItem.useAmmo / AbstractArrow 的 CREATIVE_ONLY）：
        // 创造射手射出的每一发都在“传给 shoot 的副本”上打 INTANGIBLE_PROJECTILE 标记（不动弹匣原栈），
        // AbstractArrow 构造器读到标记后置 pickup = CREATIVE_ONLY（只有创造模式玩家能捡、捡了不入背包）；
        // 生存射手不加标记 → pickup = ALLOWED（普通箭可回收）。普通箭与 SpecialArrowEntity 都走同一构造器逻辑。
        boolean creative = player.hasInfiniteMaterials();
        List<ItemStack> volley = new ArrayList<>(rounds);
        for (int i = 0; i < rounds; i++) {
            ItemStack round = magazine.get(i).copy();
            if (creative) {
                round.set(DataComponents.INTANGIBLE_PROJECTILE, Unit.INSTANCE);
            }
            volley.add(round);
        }
        // 继承的 shoot：逐发 createProjectile（customArrow 设 B=D/V）/ 散布（多重 0、±10°）/
        // addFreshEntity / hurtAndBreak(1, ...)；固定伤害不暴击（isCrit = false）。
        // 遗物附魔「超压供弹」：只有这一轮会打空弹匣（rounds == magazine.size()）时，尾发才带固定 +1/+2。
        boolean lastVolley = rounds == magazine.size();
        int overpressure = lastVolley
                ? RangedEnchantEffects.overpressureBonus(
                        RangedEnchantEffects.enchantLevel(stack, RelicEnchantKeys.OVERPRESSURE_FEED))
                : 0;
        this.pendingOverpressureBonus = overpressure;
        this.pendingOverpressureProjectiles = overpressure > 0 ? rounds : 0;
        try {
            this.shoot(level, player, hand, stack, volley,
                    this.spec.arrowSpeed(), 1.0F, false, null);
        } finally {
            this.pendingOverpressureBonus = 0;
            this.pendingOverpressureProjectiles = 0;
        }
        List<ItemStack> remaining = new ArrayList<>(magazine.subList(rounds, magazine.size()));
        // 连弩可能在本轮被耐久耗尽打碎（hurtAndBreak 后 stack 为空）：空了就不必再写组件。
        if (!stack.isEmpty()) {
            ModRangedComponents.writeMagazine(stack, remaining, this.spec.magazineCapacity());
            if (remaining.isEmpty()) {
                ModRangedComponents.setState(stack, RepeaterPhase.IDLE, 0L);
            } else {
                ModRangedComponents.setState(stack, RepeaterPhase.FIRING,
                        now + this.spec.burstIntervalTicks());
            }
        }
    }

    /** 基础伤害参数 {@code B = D / V}（固定伤害不暴击；远程衰减仍按原版箭速口径）。 */
    @Override
    public AbstractArrow customArrow(AbstractArrow arrow, ItemStack projectileStack, ItemStack weaponStack) {
        arrow.setBaseDamage(this.spec.baseDamage());
        // 超压供弹：shoot 按弹匣 FIFO 顺序同步回调 customArrow；递减到 0 的那一发就是“弹匣内最后 1 发”。
        if (this.pendingOverpressureBonus > 0 && this.pendingOverpressureProjectiles > 0) {
            this.pendingOverpressureProjectiles--;
            if (this.pendingOverpressureProjectiles == 0) {
                RangedEnchantEffects.markOverpressureArrow(arrow, this.pendingOverpressureBonus);
                this.pendingOverpressureBonus = 0;
            }
        }
        return arrow;
    }

    // ══════════════════════════════════════════════════════════════════
    //  附魔值 / 修复 / 工具提示
    // ══════════════════════════════════════════════════════════════════

    /** 附魔值按档覆写（R6：16 / 16 / 18 / 18 / 20）。 */
    @Override
    public int getEnchantmentValue() {
        return this.spec.enchantmentValue();
    }

    /** 修复材料按档：青铜连弩 = {@code unit_operations:bronze_ingot}，其余 = 对应档锭。 */
    @Override
    public boolean isValidRepairItem(ItemStack stack, ItemStack repairCandidate) {
        return CompoundBowItem.matchesItemId(repairCandidate, this.spec.repairItemId());
    }

    /**
     * 工具提示（按用户最新要求只保留“动态弹匣状态词条”，不再显示数值长行；数值 / 操作说明见工法手册）：
     * <ul>
     *   <li>弹匣非空：{@link #TOOLTIP_MAGAZINE_KEY} 4 参数 = (当前数量, 容量, 已装箭种汇总, 下一发物品名)，
     *       例如“当前弹匣 3/20 · 已装：穿甲箭×2、钢矢×1 · 下一发：穿甲箭”；汇总由 {@link #magazineSummary(List)} 生成；</li>
     *   <li>空仓：{@link #TOOLTIP_EMPTY_KEY}（“弹匣空 · 按住右键装填”）。</li>
     * </ul>
     */
    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context, List<Component> tooltip,
                                TooltipFlag flag) {
        List<ItemStack> magazine = ModRangedComponents.sanitizedMagazineOf(stack, this.spec.magazineCapacity());
        if (magazine.isEmpty()) {
            tooltip.add(Component.translatable(TOOLTIP_EMPTY_KEY).withStyle(ChatFormatting.DARK_GRAY));
        } else {
            tooltip.add(Component.translatable(TOOLTIP_MAGAZINE_KEY,
                            magazine.size(),
                            this.spec.magazineCapacity(),
                            magazineSummary(magazine),
                            magazine.get(0).getHoverName())
                    .withStyle(ChatFormatting.GRAY));
        }
    }

    /**
     * <b>弹匣已装箭种汇总</b>（工具提示第 3 个参数的纯展示 helper）：
     * 按弹匣 FIFO 顺序把同种箭（{@link ItemStack#isSameItemSameComponents(ItemStack, ItemStack)}，箭名取
     * {@code getHoverName()} 的字符串）合并成“箭名×数量”，多种箭按首次出现顺序用中文顿号“、”分隔。
     * 例：[钢矢, 钢矢, 钢矢] → “钢矢×3”；[穿甲箭, 钢矢, 穿甲箭] → “穿甲箭×2、钢矢×1”。
     * 空列表 / null → 空串。不修改传入的栈、不读组件以外的任何状态。
     */
    public static String magazineSummary(List<ItemStack> rounds) {
        if (rounds == null || rounds.isEmpty()) {
            return "";
        }
        List<ItemStack> types = new ArrayList<>();
        List<Integer> counts = new ArrayList<>();
        for (ItemStack round : rounds) {
            if (round == null || round.isEmpty()) {
                continue;
            }
            boolean merged = false;
            for (int i = 0; i < types.size(); i++) {
                if (ItemStack.isSameItemSameComponents(types.get(i), round)) {
                    counts.set(i, counts.get(i) + 1);
                    merged = true;
                    break;
                }
            }
            if (!merged) {
                types.add(round.copyWithCount(1));
                counts.add(1);
            }
        }
        StringBuilder summary = new StringBuilder();
        for (int i = 0; i < types.size(); i++) {
            if (i > 0) {
                summary.append('、');
            }
            summary.append(types.get(i).getHoverName().getString()).append('×').append(counts.get(i));
        }
        return summary.toString();
    }

    // ══════════════════════════════════════════════════════════════════
    //  音效 helpers（装填）
    // ══════════════════════════════════════════════════════════════════

    /** 取装上附魔改写的装填音效（原版 {@code pickHighestLevel} + {@code CROSSBOW_CHARGING_SOUNDS}）。 */
    private static CrossbowItem.ChargingSounds chargingSounds(ItemStack stack) {
        return EnchantmentHelper.pickHighestLevel(stack, EnchantmentEffectComponents.CROSSBOW_CHARGING_SOUNDS)
                .orElse(DEFAULT_CHARGING_SOUNDS);
    }

    /** 播一条装填音效（空 {@code Optional} 表示该节点无音效）。 */
    private static void playChargingSound(ServerLevel level, Player player,
                                           Optional<Holder<SoundEvent>> sound,
                                           float volume, float pitch) {
        sound.ifPresent(holder -> level.playSound(null, player.getX(), player.getY(), player.getZ(),
                holder.value(), SoundSource.PLAYERS, volume, pitch));
    }
}
