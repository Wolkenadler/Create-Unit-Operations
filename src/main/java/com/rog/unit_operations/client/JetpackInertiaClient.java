/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.bootstrap.ModItems;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.Input;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;

/**
 * <b>基岩合金胸甲 · 集成式喷气背包飞行 —— 客户端松手惯性（R3 定稿，k = 1.02）</b>。
 *
 * <h2>🔴 为什么独立成 {@code client/} 包类</h2>
 * 本类常量池里全是 {@code net.minecraft.client.*}（{@link Minecraft} / {@link LocalPlayer} / {@link Input}）。
 * 按工程既有「客户端纪律」：客户端类只许住在 {@code client/} 包，并且要标
 * {@code value = Dist.CLIENT}（写法同 {@link MachineGhostClient}）——
 * 少了 {@code Dist.CLIENT}，专服也会加载它 ⇒ {@code NoClassDefFoundError}；
 * 留在 {@code bootstrap/} 包则会在专服加载时触碰客户端类。
 * <p>服务端属性逻辑（穿胸甲授予 / 卸下移除创造式飞行许可）仍在
 * {@code bootstrap.JetpackFlightEvents}；本类只做客户端本地的速度阻尼修正，不读写属性、不发网络包。
 *
 * <h2>🔴 生效条件（全部满足才执行，无任何持久状态）</h2>
 * <ul>
 *   <li>本地玩家非空（{@code Minecraft.getInstance().player}）；</li>
 *   <li>{@code abilities.flying} 为真（正在用创造式飞行）；</li>
 *   <li>胸槽是基岩合金胸甲（{@link ModItems#BEDROCK_ALLOY_CHESTPLATE}）；</li>
 *   <li>非旁观 / 非骑乘 / 非水中 / 非鞘翅滑翔（{@code isFallFlying}）；</li>
 *   <li>{@code input.leftImpulse} 与 {@code input.forwardImpulse} 都为 0（按 &lt; 1e-4F 判零）。</li>
 * </ul>
 *
 * <h2>🔴 动作与效果</h2>
 * 只把水平速度 (x, z) × {@link #JETPACK_COAST_K}，<b>y 不变</b>；
 * 原版空中阻尼 0.91 × 1.02 = 0.9282，松手后水平滑行时间常数约 11.11 → 13.93 刻（+25.4%）。
 * 按住方向键时有输入即 return（加速曲线与最高水平速度不变）；垂直升降、鞘翅滑翔照常。
 * 挂在 {@link ClientTickEvent.Post}（仅逻辑客户端触发）；无状态、不写存档、不改按键。
 */
@EventBusSubscriber(modid = UnitOperations.MODID, value = Dist.CLIENT)
public final class JetpackInertiaClient {

    private JetpackInertiaClient() {
    }

    /**
     * 松手后每刻额外保留系数（R3 定稿 k = 1.02）：仅无水平输入时把水平速度 ×k，y 不变。
     * 唯一常量，public 便于等值断言；回调 1.0 即关闭惯性。
     */
    public static final double JETPACK_COAST_K = 1.02;

    /**
     * 客户端松手惯性：仅在“穿着基岩合金胸甲 + 正在创造式飞行 + 没有方向输入”时，
     * 把水平速度 (x, z) 乘 {@link #JETPACK_COAST_K}（y 不变）。
     *
     * <p>旁观 / 骑乘 / 水中 / 鞘翅滑翔中都不介入；正常按住方向键（任一 impulse 非零）直接返回，
     * 所以加速曲线与最高速度保持原版。客户端本地速度修正，无状态、不写存档。
     */
    @SubscribeEvent
    public static void onClientTick(ClientTickEvent.Post event) {
        LocalPlayer p = Minecraft.getInstance().player;
        if (p == null) {
            return;
        }
        if (!p.getAbilities().flying) {
            return;
        }
        if (p.isPassenger() || p.isInWater() || p.isFallFlying() || p.isSpectator()) {
            return;
        }
        if (!p.getItemBySlot(EquipmentSlot.CHEST).is(ModItems.BEDROCK_ALLOY_CHESTPLATE.get())) {
            return;
        }
        Input in = p.input;
        if (in == null) {
            return;
        }
        if (Math.abs(in.leftImpulse) >= 1.0E-4F || Math.abs(in.forwardImpulse) >= 1.0E-4F) {
            return;
        }
        Vec3 v = p.getDeltaMovement();
        p.setDeltaMovement(v.x * JETPACK_COAST_K, v.y, v.z * JETPACK_COAST_K);
    }
}
