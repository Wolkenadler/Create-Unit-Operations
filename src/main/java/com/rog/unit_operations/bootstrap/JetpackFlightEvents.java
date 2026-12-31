/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.common.NeoForgeMod;
import net.neoforged.neoforge.event.entity.living.LivingEquipmentChangeEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/**
 * <b>基岩合金胸甲 · 集成式喷气背包飞行</b>（方案 A：随胸甲授予的创造式飞行）。
 *
 * <h2>🔴 依据与口径</h2>
 * <ul>
 *   <li><b>官方入口是属性，不是 {@code abilities.mayfly}</b>：NeoForge 提供
 *       {@link NeoForgeMod#CREATIVE_FLIGHT} 布尔属性（{@code neoforge.creative_flight}，
 *       {@code setSyncable(true)}），注释写明它控制“非创造模式下玩家是否可使用创造飞行”。
 *       {@code Abilities.mayfly} 已弃用；直接写它也无法与其他 mod 的授予并存。</li>
 *   <li><b>开启写法</b>：{@code BooleanAttribute} 只认可 {@code ADD_VALUE + 1.0} 开启
 *       （{@code ADD_MULTIPLIED_TOTAL + -1} 才是强制关闭）；多个开启修饰符合法并存，
 *       只有全部移除才关闭，且游戏模式自带的创造 / 旁观飞行不受该属性影响。</li>
 *   <li><b>穿胸甲即授予</b>：只绑 {@link EquipmentSlot#CHEST} 这一件基岩合金胸甲
 *       （{@link ModItems#BEDROCK_ALLOY_CHESTPLATE}），<b>不要求全套</b>；头盔 / 护腿 / 靴子
 *       不触发，其他胸甲也不触发（先按固定 id 移除，再仅穿胸甲时添加）。</li>
 *   <li><b>操作沿用原版</b>：客户端 {@code mayFly()} 为真后，7 刻内双击跳跃由原版切换
 *       {@code abilities.flying} 并发 {@code ServerboundPlayerAbilitiesPacket}；服务端
 *       {@code handlePlayerAbilities} 用 {@code mayFly()} 校验；<b>不新增按键、网络包、
 *       燃料或服务端每 tick 逻辑</b>（客户端松手惯性在 {@code client.JetpackInertiaClient}，
 *       只是速度阻尼修正）。</li>
 *   <li><b>卸下自动停飞</b>：移除修饰符后，服务端在下一 tick 发现
 *       {@code flying && !mayFly()}，自动清 {@code flying} 并回发 abilities 包。</li>
 *   <li><b>必须知悉的原版副作用</b>：{@code Player.causeFallDamage} 读到 {@code mayFly()}
 *       即直接免摔落，所以<b>穿着胸甲（哪怕没有在飞）就免疫摔落伤害</b>，与靴子的按件免疫
 *       摔落能力重叠；此外 {@code mayFly()} 还会让低饥饿也能起跑（次要）。</li>
 * </ul>
 *
 * <h2>🔴 三个挂点（全部事件驱动，照 {@code ModEvents.syncBootsSpeed} 的幂等写法）</h2>
 * <ol>
 *   <li>{@link LivingEquipmentChangeEvent}（仅 {@code CHEST} 槽、仅玩家）—— 穿 / 脱 / 换装；</li>
 *   <li>{@link PlayerEvent.PlayerLoggedInEvent} —— 登录时已穿着（transient 修饰符不写存档）；</li>
 *   <li>{@link PlayerEvent.PlayerRespawnEvent} —— 死亡重生是新的 {@code ServerPlayer}，
 *       属性只搬基础值、不搬修饰符 ⇒ 必须重挂。</li>
 * </ol>
 * 维度切换不重建玩家实体，修饰符原样保留，不需要补挂。
 *
 * <h2>🔴 客户端松手惯性已拆到 client 包</h2>
 * 客户端每 tick 的松手惯性（{@code k = 1.02}）在
 * {@code com.rog.unit_operations.client.JetpackInertiaClient}（{@code value = Dist.CLIENT}）。
 * 本类只保留服务端属性同步逻辑，<b>不引用任何客户端类</b>，专服可安全加载。
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public final class JetpackFlightEvents {

    private JetpackFlightEvents() {
    }

    /** 固定 id：幂等的关键 —— 先按同一个 id 移除，再按需挂一份。 */
    private static final ResourceLocation JETPACK_FLIGHT_MODIFIER_ID =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID,
                    "bedrock_alloy_chestplate_flight");

    /** 胸甲穿 / 脱 / 换（服务端）。 */
    @SubscribeEvent
    public static void onChestEquipmentChange(LivingEquipmentChangeEvent event) {
        if (event.getSlot() != EquipmentSlot.CHEST) {
            return;
        }
        if (!(event.getEntity() instanceof Player player)) {
            return;
        }
        syncJetpackFlight(player);
    }

    /** 登录时补挂（transient 修饰符不写存档）。 */
    @SubscribeEvent
    public static void onPlayerLoggedIn(PlayerEvent.PlayerLoggedInEvent event) {
        syncJetpackFlight(event.getEntity());
    }

    /** 死亡重生时补挂（重生是新实体，属性只搬基础值、不搬修饰符）。 */
    @SubscribeEvent
    public static void onPlayerRespawn(PlayerEvent.PlayerRespawnEvent event) {
        syncJetpackFlight(event.getEntity());
    }

    /**
     * 把“飞行许可”同步到当前状态：先按固定 id 移除，再仅在穿着基岩合金胸甲时挂一份。
     *
     * <p>{@code CREATIVE_FLIGHT} 是 NeoForge 的布尔属性：开启 = {@code ADD_VALUE} + 数值 1.0；
     * 必须是 transient（不写存档，登录 / 重生由上面三处补挂，与靴子移速同口径）。
     * 仅服务端执行，客户端属性由服务端同步。
     */
    private static void syncJetpackFlight(Player player) {
        if (player.level().isClientSide) {
            return;                                  // 属性由服务端同步，客户端别自己挂
        }
        AttributeInstance flight = player.getAttribute(NeoForgeMod.CREATIVE_FLIGHT);
        if (flight == null) {
            return;
        }
        // 🔴 幂等关键：先移除同 id，杜绝叠成 +2 / 残留
        flight.removeModifier(JETPACK_FLIGHT_MODIFIER_ID);
        ItemStack chest = player.getItemBySlot(EquipmentSlot.CHEST);
        if (chest.is(ModItems.BEDROCK_ALLOY_CHESTPLATE.get())) {
            flight.addTransientModifier(new AttributeModifier(
                    JETPACK_FLIGHT_MODIFIER_ID, 1.0,
                    AttributeModifier.Operation.ADD_VALUE));
        }
    }

}
