/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasWrenchGestures;
import com.rog.unit_operations.menu.ModMenus;

import com.simibubi.create.content.fluids.pipes.SmartFluidPipeBlockEntity;

import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.server.level.ServerPlayer;

import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/**
 * <b>「潜行 + 右键智能流体管道 ⇒ 打开过滤菜单」</b> —— 本工程唯一一处
 * <b>挂在别人（Create）方块上的右键入口</b>。
 *
 * <h2>🔴 为什么能挂上：Create 自己把潜行让出来了</h2>
 * Create 的 {@code ValueSettingsInputHandler.canInteract(Player)} <b>第一句</b>就是
 * 排除 {@code player.isShiftKeyDown()} ⇒ 潜行右键时它<b>对整段 {@code onBlockActivated}
 * 直接放行</b>（既不处理、也不取消）⇒ 我们的
 * {@link PlayerInteractEvent.RightClickBlock} 拿得到事件。
 * 另外 {@code SmartFluidPipeBlock} 自己也<b>没有</b> {@code useItemOn} /
 * {@code useWithoutItem} ⇒ 不会有人抢在事件之后消费这次右键。
 *
 * <h2>🔴🔴 唯一会打架的是扳手 ⇒ 必须先让路</h2>
 * Create 的 {@code WrenchItem#useOn} 在 {@code isShiftKeyDown() && 方块是 IWrenchable}
 * 时会调 {@code onSneakWrenched}（<b>= 把方块拆下来</b>）。智能管道是
 * {@code IWrenchable} ⇒ 潜行 + 扳手右键 = <b>玩家想拆管子</b>，不是想开过滤菜单。
 * ⇒ 本钩子的第一道闸就是工程已有的 {@link GasWrenchGestures#holdsWrench(Player)}
 * （它认的是 {@code WrenchItem} 本身，与真正接手的那一步<b>逐字同源</b>），
 * 拿扳手时<b>直接返回、什么都不做</b>。
 * <p>判据：{@code 工具/check_smart_pipe_filter.py} 钉住"让路那一句必须排在开菜单之前"
 * —— 把那一句删掉 / 挪到 openMenu 之后即红。
 *
 * <h2>🔴 为什么是事件，不是 mixin</h2>
 * 用户原话：<b>「我们不能 mixin 注入其他的 mod，除了游戏本体」</b>。
 * 而这条需求<b>用官方事件就够了</b> —— 所以本类一行注入都没有。
 * <p>🔸 引用 Create 的<b>公开类</b>（{@link SmartFluidPipeBlockEntity}）不违反
 * "气体件不建在 Create 流体类上"那条 —— 那条管的是<b>继承</b>（我们的件不许 extends
 * Create 的流体类），不是<b>引用</b>。
 *
 * <h2>🔴 客户端为什么要 cancel</h2>
 * 客户端这一侧也要走同一条判断（否则本地会先"预测成功"地摆一下手，
 * 或者把这次右键透传给别的逻辑）。做法与 Create 自己的
 * {@code ValueSettingsInputHandler} 同款：
 * <b>cancel + {@code setCancellationResult(InteractionResult.SUCCESS)}</b>。
 * 🔴 <b>{@code cancel} 只阻止本地预测</b> —— 客户端预测包无论如何都会发，
 * 所以服务端照样收得到、照样 {@code openMenu}（这也是"能开界面"的前提）。
 *
 * <h2>🔴 两侧判据必须逐字一致</h2>
 * 客户端与服务端走的是<b>同一段</b>代码（同一个静态方法、同一个事件），
 * 不许分叉 —— 否则会出现"客户端开了、服务端没开"（界面一闪就没）。
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public final class SmartPipeFilterInteraction {

    /** 工具类，不许实例化。 */
    private SmartPipeFilterInteraction() {
    }

    /**
     * <b>潜行右键智能流体管道 ⇒ 开过滤菜单</b>（两端都跑，判据逐字一致）。
     *
     * <p>闸门顺序（顺序本身就是判据的一部分）：
     * <ol>
     *   <li>只认主手（与 {@link GasWrenchGestures} 只认主手同口径 —— 第 3、4 步的
     *       原版右键管线也只对主手生效）；</li>
     *   <li>必须潜行（Create 让出右键的前提）；</li>
     *   <li><b>🔴 拿扳手 ⇒ 让路</b>（潜行 + 扳手是"拆管子"，不是"开菜单"）；</li>
     *   <li>目标那一格必须真的是智能流体管道；</li>
     *   <li>两端都 cancel + SUCCESS；服务端额外 {@code openMenu}。</li>
     * </ol>
     */
    @SubscribeEvent
    public static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        if (event.getHand() != InteractionHand.MAIN_HAND) {
            return;                                  // 只认主手（见 javadoc 闸门 1）
        }
        Player player = event.getEntity();
        if (player == null || !player.isShiftKeyDown()) {
            return;                                  // 不潜行 ⇒ 让 Create 自己处理
        }
        if (GasWrenchGestures.holdsWrench(player)) {
            return;                                  // 🔴 扳手让路：潜行 + 扳手 = 拆管子
        }
        if (!(event.getLevel() instanceof Level level)) {
            return;
        }
        BlockEntity be = level.getBlockEntity(event.getPos());
        if (!(be instanceof SmartFluidPipeBlockEntity pipe)) {
            return;                                  // 不是智能管道 ⇒ 不归我们管
        }

        // 🔴 两端同款：cancel + SUCCESS（只阻止本地预测，包照发 —— 见类 javadoc）。
        event.setCanceled(true);
        event.setCancellationResult(InteractionResult.SUCCESS);

        if (!level.isClientSide && player instanceof ServerPlayer serverPlayer) {
            ModMenus.openSmartPipeFilter(serverPlayer, pipe);
        }
    }
}
