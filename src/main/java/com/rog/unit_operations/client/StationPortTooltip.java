/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ProcessStationBlock;
import com.rog.unit_operations.block.StationKind;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;

import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;

/**
 * <b>19 个工位的物品预览：动力端口提示</b>（照 {@link MachineStressTooltip} 的事件模板）。
 *
 * <p>玩家在背包 / JEI / 容器里看到工位方块物品时，直接告诉它两件事：
 * <ol>
 *   <li><b>吃哪种动力</b>：应力（铜色）、FE（冷蓝）或双动力；</li>
 *   <li><b>端口在哪</b>：单动力站按该站 {@link StationKind#side()} 显示左 / 右 / 背
 *       （与 {@code StationPorts} 的唯一真值点一致）；双动力站（区域熔炼炉 / 直拉单晶炉）
 *       各走 {@link StationKind#portLangKey()} 的专用短键（2026-12-30 用户要求简化：
 *       只留动力口径与基座两端的端口坐标/朝向，细节交给工法手册）。</li>
 * </ol>
 * 护目镜读数（{@code ProcessStationBlockEntity#addToGoggleTooltip}）用<b>同一组语言键</b>，
 * 所以世界里和物品栏里的口径不会分叉。
 *
 * <h2>🔴 判据用「方块实例」而不是物品 id 名单</h2>
 * 19 个工位都是原版 {@link BlockItem}，靠 id 名单维护 19 行迟早漏一个；
 * {@code BlockItem#getBlock() instanceof ProcessStationBlock} 一次覆盖全部，
 * 且不会命中别的模组的方块物品。
 *
 * <h2>⚠️ 事件可能在「没有玩家」的场合被调到</h2>
 * 启动期建搜索树时也会走 tooltip —— 本类一个字都不读玩家。
 */
@EventBusSubscriber(modid = UnitOperations.MODID, value = Dist.CLIENT)
public final class StationPortTooltip {

    /** 应力站：动力行。 */
    private static final String KEY_KINETIC = "tooltip.unit_operations.station.power.kinetic";

    /** FE 站：动力行。 */
    private static final String KEY_ENERGY = "tooltip.unit_operations.station.power.energy";

    /** 双动力站（两台竖炉）：动力行。 */
    private static final String KEY_HYBRID = "tooltip.unit_operations.station.power.hybrid";

    /** 吃气体配方的三站（蚀刻 / 氧化 / 去胶）：气体接口行。 */
    private static final String KEY_GAS = "tooltip.unit_operations.station.gas";

    /** 气体口面的三个语言键（与 {@link StationKind#gasSide()} 的侧别对应）。 */
    private static final String KEY_GAS_FACE_LEFT = "tooltip.unit_operations.station.gas.face.left";
    private static final String KEY_GAS_FACE_RIGHT = "tooltip.unit_operations.station.gas.face.right";
    private static final String KEY_GAS_FACE_BACK = "tooltip.unit_operations.station.gas.face.back";

    private StationPortTooltip() {
    }

    /**
     * 往工位方块物品的预览里补「动力 + 端口面」两行。
     *
     * @param event 物品 tooltip 事件（game bus，仅客户端）
     */
    @SubscribeEvent
    public static void onItemTooltip(ItemTooltipEvent event) {
        ItemStack stack = event.getItemStack();
        if (stack.isEmpty()) {
            return;
        }
        if (!(stack.getItem() instanceof BlockItem blockItem)
                || !(blockItem.getBlock() instanceof ProcessStationBlock station)) {
            return;
        }
        StationKind kind = station.kind(station.defaultBlockState());
        if (kind == null) {
            return;
        }
        if (kind.isHybrid()) {
            event.getToolTip().add(Component.translatable(KEY_HYBRID)
                    .withStyle(ChatFormatting.LIGHT_PURPLE));
            // 两路都在底盘基座：端口走 kind.portLangKey()（区域炉 / 直拉炉各用 per-kind 短键）。
            event.getToolTip().add(Component.translatable(kind.portLangKey())
                    .withStyle(ChatFormatting.GOLD));
            return;
        }
        boolean kinetic = kind.acceptsKinetic();
        event.getToolTip().add(Component.translatable(kinetic ? KEY_KINETIC : KEY_ENERGY)
                .withStyle(kinetic ? ChatFormatting.GOLD : ChatFormatting.AQUA));
        event.getToolTip().add(Component.translatable(kind.portLangKey())
                .withStyle(ChatFormatting.GRAY));
        // 2026-11-23 气体兼容：只有吃气体配方的三站（蚀刻/氧化/去胶）提示气体接法，
        // 面与 StationKind.gasSide() / 模型里的 gas_in_pipe 同一侧。
        if (kind.usesGasRecipes()) {
            String faceKey = switch (kind.gasSide()) {
                case LEFT -> KEY_GAS_FACE_LEFT;
                case RIGHT -> KEY_GAS_FACE_RIGHT;
                case BACK -> KEY_GAS_FACE_BACK;
            };
            event.getToolTip().add(Component.translatable(KEY_GAS,
                            Component.translatable(faceKey))
                    .withStyle(ChatFormatting.DARK_AQUA));
        }
    }
}
