/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>药剂与药用中间体（2026-12-31 用户确认实装）</b> —— 独立、自包含的
 * {@link DeferredRegister.Items}（与 {@link ModFoodItems} 不抢改共享 {@code ModItems}）。
 *
 * <h2>🔴 9 种药剂（{@link FormulaDrinkItem}，<b>不是</b> {@code PotionItem}；堆叠 8；32 刻饮用）</h2>
 * <table border="1">
 *   <caption>效果 / 时长 / 冷却（MobEffectInstance 概率均为 1.0）</caption>
 *   <tr><th>id</th><th>中文</th><th>效果</th><th>冷却</th></tr>
 *   <tr><td>{@code oxygen_carrier}</td><td>携氧剂</td><td>水下呼吸 I 4:00（4800 刻）</td><td>60s（1200 刻）</td></tr>
 *   <tr><td>{@code thermal_serum}</td><td>御热血清</td><td>抗火 I 2:00（2400）+ 伤害吸收 I 0:30（600）</td><td>45s（900 刻）</td></tr>
 *   <tr><td>{@code neuro_stimulant}</td><td>神经兴奋剂</td><td>急迫 I 1:30（1800）+ 速度 I 0:45（900）</td><td>90s（1800 刻）</td></tr>
 *   <tr><td>{@code broad_antidote}</td><td>广谱解毒剂</td><td>清除中毒 + 凋零；抗性提升 I 0:15（300）</td><td>60s（1200 刻）</td></tr>
 *   <tr><td>{@code analgesic}</td><td>止痛药</td><td><b>击退抗性 +0.4（属性修饰符，非 MobEffect）75 秒 / 1500 刻</b></td><td>60s（1200 刻）</td></tr>
 *   <tr><td>{@code hemostatic_gel}</td><td>止血凝胶</td><td>再生 II 0:05（100，amp 1）+ 伤害吸收 I 0:10（200）</td><td>70s（1400 刻）</td></tr>
 *   <tr><td>{@code antivenom}</td><td>抗蛇毒血清</td><td>清除中毒；再生 I 0:08（160）</td><td>45s（900 刻）</td></tr>
 *   <tr><td>{@code antibiotic}</td><td>抗生素</td><td>抗性提升 I 0:40（800）</td><td>55s（1100 刻）</td></tr>
 *   <tr><td>{@code epinephrine}</td><td>肾上腺素</td><td>速度 II 0:08（160，amp 1）+ 伤害吸收 I 0:10（200）</td><td>45s（900 刻）</td></tr>
 * </table>
 * 饮用结算（效果服务端应用、返还空玻璃瓶、创造模式不扣不返）见 {@link FormulaDrinkItem}。
 *
 * <h2>🔴 2 件药用中间体（普通物品，堆叠 64）</h2>
 * {@code salicylic_acid}（水杨酸）、{@code sodium_alginate}（海藻酸钠）；仅登记物品，不写配方。
 *
 * <h2>🔴 止痛药（analgesic）：属性修饰符生命周期（非 MobEffect）</h2>
 * <ul>
 *   <li>饮用时 {@link #applyAnalgesic(ServerPlayer)}：给
 *       {@link Attributes#KNOCKBACK_RESISTANCE} 先按固定 id 移除旧修饰符、再挂
 *       {@code ADD_VALUE +0.4} 的 <b>transient</b> 修饰符（id =
 *       {@code unit_operations:analgesic}）⇒ 重饮只刷新不叠加；属性是加法的，
 *       与“定力”等既有击退抗性修饰符共存；</li>
 *   <li>同时登记“到期时间 = 主世界 gameTime + 1500 刻”（{@link #ANALGESIC_EXPIRY}，按 UUID）；
 *       <b>不加任何 MobEffect</b>、不进状态栏、不减免伤害；</li>
 *   <li>清理（全部服务端事件，只处理自己或遍历有状态的 Map，不扫全服玩家）：
 *       <ul>
 *         <li>到点：{@link ServerTickEvent.Post} 只遍历 {@link #ANALGESIC_EXPIRY}（稳态为空），
 *             到期移除修饰符并移除状态；</li>
 *         <li>死亡：{@code LivingDeathEvent}（ServerPlayer）→ 立即移除；</li>
 *         <li>换维度：{@code PlayerChangedDimensionEvent} → 立即移除；</li>
 *         <li>登出：{@code PlayerLoggedOutEvent} → 立即移除（transient 修饰符本就不写存档）；</li>
 *         <li>登录：{@code PlayerLoggedInEvent} → 清掉可能残留的状态与修饰符（防快速重登读回旧到期）；</li>
 *         <li>服务器停止 / 客户端切换服务器：{@code ServerStoppedEvent} 清空 Map；</li>
 *       </ul></li>
 * </ul>
 *
 * <p>集成：{@code UnitOperations} 构造调用 {@link #register(IEventBus)}（在 {@code ModRecipes} 之前）；
 * 创造栏（2026-12-31 用户要求自化学页迁入主栏「机械动力：工法」）：{@link #BASIC_FORMULAS} 4 件并入
 * {@code main.formulations}（与基础食物合计 8），{@link #MEDICAL_ITEMS} 7 件进 {@code main.medical}。
 * 配方 / 语言键 / 研究树由 ranged-data / r3-data 负责。
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public final class ModFormulaItems {

    private ModFormulaItems() {
    }

    /** 物品注册器（自包含一份）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    // ── 冷却常量（刻；1 秒 = 20 刻）───────────────────────────────────
    public static final int COOLDOWN_OXYGEN_CARRIER = 60 * 20;
    public static final int COOLDOWN_THERMAL_SERUM = 45 * 20;
    public static final int COOLDOWN_NEURO_STIMULANT = 90 * 20;
    public static final int COOLDOWN_BROAD_ANTIDOTE = 60 * 20;
    public static final int COOLDOWN_ANALGESIC = 60 * 20;
    public static final int COOLDOWN_HEMOSTATIC_GEL = 70 * 20;
    public static final int COOLDOWN_ANTIVENOM = 45 * 20;
    public static final int COOLDOWN_ANTIBIOTIC = 55 * 20;
    public static final int COOLDOWN_EPINEPHRINE = 45 * 20;

    // ── 止痛药常量 ─────────────────────────────────────────────────────
    /** 止痛药击退抗性修饰符的固定 id：{@code unit_operations:analgesic}。 */
    public static final ResourceLocation ANALGESIC_MODIFIER_ID =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "analgesic");
    /** 击退抗性加法量：+0.4。 */
    public static final double ANALGESIC_KNOCKBACK_RESISTANCE = 0.4D;
    /** 止痛药持续时长：75 秒 = 1500 刻。 */
    public static final int ANALGESIC_DURATION_TICKS = 75 * 20;
    /** 有止痛药状态的玩家：UUID → 到期主世界 gameTime（只存有状态玩家，稳态为空）。 */
    private static final Map<UUID, Long> ANALGESIC_EXPIRY = new HashMap<>();

    // ── 9 种药剂（FormulaDrinkItem；堆叠 8；32 刻饮用）─────────────────

    /** 携氧剂：水下呼吸 I 4800 刻；冷却 60s。 */
    public static final DeferredItem<FormulaDrinkItem> OXYGEN_CARRIER =
            ITEMS.register("oxygen_carrier", () -> new FormulaDrinkItem(
                    new Item.Properties().stacksTo(8),
                    List.of(new MobEffectInstance(MobEffects.WATER_BREATHING, 4800)),
                    COOLDOWN_OXYGEN_CARRIER, false, false, false));

    /** 御热血清：抗火 I 2400 刻 + 伤害吸收 I 600 刻；冷却 45s。 */
    public static final DeferredItem<FormulaDrinkItem> THERMAL_SERUM =
            ITEMS.register("thermal_serum", () -> new FormulaDrinkItem(
                    new Item.Properties().stacksTo(8),
                    List.of(new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 2400),
                            new MobEffectInstance(MobEffects.ABSORPTION, 600)),
                    COOLDOWN_THERMAL_SERUM, false, false, false));

    /** 神经兴奋剂：急迫 I 1800 刻 + 速度 I 900 刻；冷却 90s。 */
    public static final DeferredItem<FormulaDrinkItem> NEURO_STIMULANT =
            ITEMS.register("neuro_stimulant", () -> new FormulaDrinkItem(
                    new Item.Properties().stacksTo(8),
                    List.of(new MobEffectInstance(MobEffects.DIG_SPEED, 1800),
                            new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 900)),
                    COOLDOWN_NEURO_STIMULANT, false, false, false));

    /** 广谱解毒剂：清除中毒 + 凋零；抗性提升 I 300 刻；冷却 60s。 */
    public static final DeferredItem<FormulaDrinkItem> BROAD_ANTIDOTE =
            ITEMS.register("broad_antidote", () -> new FormulaDrinkItem(
                    new Item.Properties().stacksTo(8),
                    List.of(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 300)),
                    COOLDOWN_BROAD_ANTIDOTE, true, true, false));

    /** 止痛药：击退抗性 +0.4 属性修饰符 1500 刻（非 MobEffect，不减免伤害）；冷却 60s。 */
    public static final DeferredItem<FormulaDrinkItem> ANALGESIC =
            ITEMS.register("analgesic", () -> new FormulaDrinkItem(
                    new Item.Properties().stacksTo(8),
                    List.of(),
                    COOLDOWN_ANALGESIC, false, false, true));

    /** 止血凝胶：再生 II 100 刻（amp 1）+ 伤害吸收 I 200 刻；冷却 70s。 */
    public static final DeferredItem<FormulaDrinkItem> HEMOSTATIC_GEL =
            ITEMS.register("hemostatic_gel", () -> new FormulaDrinkItem(
                    new Item.Properties().stacksTo(8),
                    List.of(new MobEffectInstance(MobEffects.REGENERATION, 100, 1),
                            new MobEffectInstance(MobEffects.ABSORPTION, 200)),
                    COOLDOWN_HEMOSTATIC_GEL, false, false, false));

    /** 抗蛇毒血清：清除中毒；再生 I 160 刻；冷却 45s。 */
    public static final DeferredItem<FormulaDrinkItem> ANTIVENOM =
            ITEMS.register("antivenom", () -> new FormulaDrinkItem(
                    new Item.Properties().stacksTo(8),
                    List.of(new MobEffectInstance(MobEffects.REGENERATION, 160)),
                    COOLDOWN_ANTIVENOM, true, false, false));

    /** 抗生素：抗性提升 I 800 刻；冷却 55s。 */
    public static final DeferredItem<FormulaDrinkItem> ANTIBIOTIC =
            ITEMS.register("antibiotic", () -> new FormulaDrinkItem(
                    new Item.Properties().stacksTo(8),
                    List.of(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 800)),
                    COOLDOWN_ANTIBIOTIC, false, false, false));

    /** 肾上腺素：速度 II 160 刻（amp 1）+ 伤害吸收 I 200 刻；冷却 45s。 */
    public static final DeferredItem<FormulaDrinkItem> EPINEPHRINE =
            ITEMS.register("epinephrine", () -> new FormulaDrinkItem(
                    new Item.Properties().stacksTo(8),
                    List.of(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 160, 1),
                            new MobEffectInstance(MobEffects.ABSORPTION, 200)),
                    COOLDOWN_EPINEPHRINE, false, false, false));

    // ── 2 件药用中间体（普通物品，堆叠 64）────────────────────────────

    /** 水杨酸（{@code salicylic_acid}）—— 普通物品，堆叠 64。 */
    public static final DeferredItem<Item> SALICYLIC_ACID =
            ITEMS.registerSimpleItem("salicylic_acid", new Item.Properties());

    /** 海藻酸钠（{@code sodium_alginate}）—— 普通物品，堆叠 64。 */
    public static final DeferredItem<Item> SODIUM_ALGINATE =
            ITEMS.registerSimpleItem("sodium_alginate", new Item.Properties());

    // ── 列表（创造栏 / 自测）───────────────────────────────────────────

    /** 基础药剂 4 件（并入 {@code main.formulations}，排在基础食物 4 之后）：携氧剂 → 御热血清 → 神经兴奋剂 → 广谱解毒剂。 */
    public static final List<DeferredItem<?>> BASIC_FORMULAS =
            List.of(OXYGEN_CARRIER, THERMAL_SERUM, NEURO_STIMULANT, BROAD_ANTIDOTE);

    /** 医疗分区 7 件（{@code main.medical}）：止痛药 → 止血凝胶 → 抗蛇毒血清 → 抗生素 → 肾上腺素 → 水杨酸 → 海藻酸钠。 */
    public static final List<DeferredItem<?>> MEDICAL_ITEMS =
            List.of(ANALGESIC, HEMOSTATIC_GEL, ANTIVENOM, ANTIBIOTIC, EPINEPHRINE,
                    SALICYLIC_ACID, SODIUM_ALGINATE);

    /** 全部 11 件（基础药剂 4 + 医疗分区 7）。 */
    public static final List<DeferredItem<?>> ALL = List.of(
            OXYGEN_CARRIER, THERMAL_SERUM, NEURO_STIMULANT, BROAD_ANTIDOTE,
            ANALGESIC, HEMOSTATIC_GEL, ANTIVENOM, ANTIBIOTIC, EPINEPHRINE,
            SALICYLIC_ACID, SODIUM_ALGINATE);

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次，必须在 {@code ModRecipes} 之前）。
     * 事件方法由类上的 {@code @EventBusSubscriber} 自动挂到游戏总线。
     *
     * @param modBus mod 事件总线
     */
    public static void register(IEventBus modBus) {
        ITEMS.register(modBus);
    }

    // ── 止痛药：属性修饰符 + 生命周期 ───────────────────────────────────

    /**
     * 饮用止痛药：先按固定 id 移除旧修饰符，再挂一份 {@code ADD_VALUE +0.4} 的 transient
     * 修饰符，并把到期时间刷新为 1500 刻后（不叠加、不产生 MobEffect）。
     */
    public static void applyAnalgesic(ServerPlayer player) {
        AttributeInstance resistance = player.getAttribute(Attributes.KNOCKBACK_RESISTANCE);
        if (resistance != null) {
            resistance.removeModifier(ANALGESIC_MODIFIER_ID);
            resistance.addTransientModifier(new AttributeModifier(
                    ANALGESIC_MODIFIER_ID, ANALGESIC_KNOCKBACK_RESISTANCE,
                    AttributeModifier.Operation.ADD_VALUE));
        }
        ANALGESIC_EXPIRY.put(player.getUUID(),
                player.serverLevel().getServer().overworld().getGameTime() + ANALGESIC_DURATION_TICKS);
    }

    /** 仅移除修饰符（不碰 Map）。 */
    private static void removeAnalgesicModifier(Player player) {
        AttributeInstance resistance = player.getAttribute(Attributes.KNOCKBACK_RESISTANCE);
        if (resistance != null) {
            resistance.removeModifier(ANALGESIC_MODIFIER_ID);
        }
    }

    /** 清掉某个玩家的止痛药状态 + 修饰符（死亡 / 换维度 / 登出 / 重登兜底）。 */
    public static void clearAnalgesic(ServerPlayer player) {
        ANALGESIC_EXPIRY.remove(player.getUUID());
        removeAnalgesicModifier(player);
    }

    /** 该玩家当前是否带止痛药修饰符（自测 / 调试）。 */
    public static boolean isAnalgesicActive(Player player) {
        AttributeInstance resistance = player.getAttribute(Attributes.KNOCKBACK_RESISTANCE);
        return resistance != null && resistance.getModifier(ANALGESIC_MODIFIER_ID) != null;
    }

    /** 当前有止痛药状态的玩家数（稳态 0；自测 / 调试）。 */
    public static int activeAnalgesicCount() {
        return ANALGESIC_EXPIRY.size();
    }

    /** 到点清理：只遍历有状态的玩家 Map（稳态为空），不扫描全服玩家。 */
    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        if (ANALGESIC_EXPIRY.isEmpty()) {
            return;
        }
        MinecraftServer server = event.getServer();
        long now = server.overworld().getGameTime();
        Iterator<Map.Entry<UUID, Long>> iterator = ANALGESIC_EXPIRY.entrySet().iterator();
        while (iterator.hasNext()) {
            Map.Entry<UUID, Long> entry = iterator.next();
            if (now < entry.getValue()) {
                continue;
            }
            ServerPlayer player = server.getPlayerList().getPlayer(entry.getKey());
            if (player != null) {
                removeAnalgesicModifier(player);
            }
            iterator.remove();
        }
    }

    /** 死亡清理。 */
    @SubscribeEvent
    public static void onLivingDeath(LivingDeathEvent event) {
        if (event.isCanceled()) {
            return;
        }
        if (event.getEntity() instanceof ServerPlayer player) {
            clearAnalgesic(player);
        }
    }

    /** 登出清理（transient 修饰符随实体卸载；同时清 Map 防残留）。 */
    @SubscribeEvent
    public static void onPlayerLoggedOut(PlayerEvent.PlayerLoggedOutEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            clearAnalgesic(player);
        }
    }

    /** 切换维度清理（按要求换维度即撤掉止痛药）。 */
    @SubscribeEvent
    public static void onPlayerChangedDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            clearAnalgesic(player);
        }
    }

    /** 登录兜底：清掉可能残留的止痛药状态（快速重登 / 异常断线）。 */
    @SubscribeEvent
    public static void onPlayerLoggedIn(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            clearAnalgesic(player);
        }
    }

    /** 服务器停止 / 切换：清空状态表（玩家已全部断开）。 */
    @SubscribeEvent
    public static void onServerStopped(ServerStoppedEvent event) {
        ANALGESIC_EXPIRY.clear();
    }
}
