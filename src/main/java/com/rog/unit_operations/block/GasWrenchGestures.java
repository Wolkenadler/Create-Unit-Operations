/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.simibubi.create.content.equipment.wrench.WrenchItem;

import net.minecraft.world.entity.player.Player;

/**
 * <b>「这一次右键该走谁」的唯一判据</b> —— 手里拿着 Create 扳手时，右键该走
 * <b>Create 的扳手管线</b>（{@code WrenchItem#useOn} → {@code IWrenchable#onWrenched / onSneakWrenched}），
 * <b>不该</b>走方块自己的 {@code useWithoutItem} 手势。
 *
 * <h2>🔴 为什么需要它：原版右键的<b>时序</b>（反编译核实，不是猜）</h2>
 * 玩家右键方块时，{@code ServerPlayerGameMode#useItemOn}（MC 1.21.1 / NeoForge 21.1 源）依次跑：
 * <ol>
 *   <li>{@code stack.onItemUseFirst(...)} —— Create 扳手<b>不</b>覆写它（javap 现核）⇒ 永远 PASS；</li>
 *   <li>{@code blockstate.useItemOn(...)} —— 我们没覆写 ⇒ PASS_TO_DEFAULT；</li>
 *   <li>🔴 {@code blockstate.useWithoutItem(...)} —— <b>空手与拿着扳手都会走到这里</b>；
 *       一旦这里返回「消费」（SUCCESS/CONSUME），第 4 步就被<b>整个跳过</b>；</li>
 *   <li>{@code stack.useOn(context)} —— {@code WrenchItem#useOn} 才在这里调
 *       {@code onWrenched}（转 90°）或 {@code onSneakWrenched}（潜行收回）。</li>
 * </ol>
 * ⇒ 一个把「右键」写进 {@code useWithoutItem} 的机器（气泵翻手轮 / 分离器开面板），
 * 如果不在手里拿扳手时<b>让路</b>，扳手手势<b>永远到不了</b>第 4 步
 * （症状：拿扳手右键只会翻开关 / 开面板，转不动）。
 *
 * <h2>🔴 为什么认 {@code instanceof WrenchItem} 而不是某个物品标签</h2>
 * 第 4 步真正接手的是 {@code WrenchItem#useOn}（javap 现核：它 <b>没有</b> {@code onItemUseFirst}，
 * 逻辑全在 {@code useOn} 里），所以「会让路」的判据必须与它<b>逐字同源</b> —— 即「手里是不是
 * {@code WrenchItem}（或其子类）」。
 * <p>Create 6.0.10 的 {@code AllTags.AllItemTags} <b>没有</b> WRENCH 这一项（javap 现核，
 * 只有 VALVE_HANDLES / SANDPAPER …）⇒ 不存在可用的物品标签；而 {@code create:wrench_pickup}
 * 是<b>方块</b>标签、语义不同（那是「非 IWrenchable 的装饰件捡起」那条路）。
 *
 * <h2>⚠️ 只认主手</h2>
 * 上面第 3、4 步都只对 {@code InteractionHand.MAIN_HAND} 生效，本判据读
 * {@code getMainHandItem()} —— 与那两步逐条对齐。副手扳手不参与这次右键。
 *
 * @see GasPumpBlock#useWithoutItem 翻手轮 —— 持扳手时让路
 * @see GasSeparatorBlock#useWithoutItem 开面板 —— 持扳手时让路
 */
public final class GasWrenchGestures {

    private GasWrenchGestures() {
    }

    /**
     * 玩家主手拿的是不是 Create 扳手。
     *
     * @param player 玩家（允许为 null —— 某些自动化/假玩家路径）
     * @return true ⇒ 这一次右键应交回 Create 的扳手管线，方块自己的 use 手势要让路
     */
    public static boolean holdsWrench(Player player) {
        return player != null && player.getMainHandItem().getItem() instanceof WrenchItem;
    }
}
