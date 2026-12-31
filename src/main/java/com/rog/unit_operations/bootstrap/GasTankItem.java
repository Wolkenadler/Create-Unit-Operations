/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.block.GasTankBlock;
import com.rog.unit_operations.blockentity.GasTankBlockEntity;

import com.simibubi.create.content.equipment.symmetryWand.SymmetryWandItem;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>储气罐的方块物品</b> —— 补上 Create 储罐那套
 * <b>「放一格 ⇒ 自动铺满整层方形底面」</b>的放置手势（用户 2026-10-04 点名的
 * 「<b>储气罐放置做个类似于机械动力原版的自动补全</b>」）。
 *
 * <h2>🔴 根因：这不是"合并"的事，是<b>物品类</b>的事</h2>
 * 用户实机截图里储气罐的 Jade 读数 = <b>32,000 mB = 8 格 = 2×2×2</b> ⇒ <b>合并本来是好的</b>
 * （合并链在 {@link com.rog.unit_operations.block.GasTankMerge} / {@code GasTankBlockEntity}）。
 * 真正缺的是 Create 的 <b>{@code FluidTankItem}</b>（{@code AllBlocks} 引用的就是它，javap 现核）：
 * <pre>
 *   FluidTankItem extends BlockItem            （javap 现核 create-1.21.1-6.0.10）
 *     place(ctx):
 *       r = super.place(ctx);                 // 先照常放一格
 *       if (r.consumesAction()) tryMultiPlace(ctx);   // 🔴 再"补全"
 *     tryMultiPlace(ctx): 私有，见下
 * </pre>
 * 我们原先用 {@code ITEMS.registerSimpleBlockItem(TANK_ID, GAS_TANK)} = 原版 {@code BlockItem}
 * ⇒ <b>差的就是这一行</b>。本类把 {@code tryMultiPlace} 的行为<b>照搬</b>过来。
 *
 * <h2>🔴 2026-10-06（P6）：找控制器不再借 Create 的 {@code ConnectivityHandler}</h2>
 * 旧版这里 {@code ConnectivityHandler.partAt(GAS_TANK_BE.get(), level, pos)} + 转型
 * {@code FluidTankBlockEntity} —— 那要「按 {@code BE.getType()} 全等匹配」的一整套
 * Create 多方块引擎。P6 自建后，控制器指针由我们自己的 BE 维护：
 * <b>直接问被点那一格的 BE，{@code getControllerBE()} 顺指针找控制器</b>
 * （双端都成立）⇒ 少一个 Create 依赖，行为不变。
 *
 * <h2>🔴 {@code tryMultiPlace} 的口径（逐条照 {@code FluidTankItem} 的字节码）</h2>
 * <ol>
 *   <li>任何一条不满足就<b>只放那一格</b>（不报错、不提示）；</li>
 *   <li>玩家为 null / <b>潜行</b> ⇒ 返回（潜行 = 只要一格，是"拆解式"精细摆放的口子）；</li>
 *   <li><b>点击面必须是竖直的</b>（顶/底）⇒ 只在<b>上下方向</b>补层；点四个侧面 ⇒ 返回；</li>
 *   <li>被点的那个方块必须是<b>储罐</b>（{@link GasTankBlock#isTank}，{@code instanceof}
 *       ⇒ 我们的罐），否则返回；</li>
 *   <li>玩家快捷栏里有 <b>Create 对称杖</b> ⇒ 返回（那条路交给对称杖）；</li>
 *   <li>被点格必须挂着<b>我们的罐 BE</b>；{@code getControllerBE()} 拿控制器；找不到 ⇒ 返回；</li>
 *   <li>控制器 <b>width == 1</b> ⇒ 返回（1×1 的一层本来就只有一格，没什么可补）；</li>
 *   <li>要补的那一层 = 控制器上方{@code height}格（点顶面）或下方一格（点底面），
 *       且必须与刚放下的那一格<b>同 Y</b>（点顶面时新格子就在这一层）；</li>
 *   <li>扫 width×width：格子已经是罐 ⇒ 跳过；否则必须 <b>可替换</b>，只要有一格放不下
 *       ⇒ <b>整层都不补</b>（不做半层）；</li>
 *   <li>数出还缺几格；<b>非创造</b>且手上数量不够 ⇒ 返回（创造不扣，不受这条约束）；</li>
 *   <li>逐格 {@link BlockPlaceContext#at} + {@code super.place(...)} 落盘
 *       （走原版管线：音效 / BE 回灌 / 扣物品）—— <b>用 {@code super} 防止递归回本方法</b>。</li>
 * </ol>
 *
 * <h2>⚠️ 一处刻意差异（免得下一个人照抄时困惑）</h2>
 * <b>不写 {@code SilenceTankSound}</b>：Create 用它抑制它自己那段罐体放置音；
 * 我们的罐没有那一段，写了也没人读。
 *
 * @see ModGasTank#GAS_TANK_ITEM 注册点（从 registerSimpleBlockItem 换成 registerItem）
 * @see com.rog.unit_operations.block.GasTankBlock 方块层（自建：属性 / 合并 / 扳手 / 比较器）
 */
public class GasTankItem extends BlockItem {

    /**
     * @param block      方块（我们的 {@code gas_tank}）
     * @param properties 物品属性（注册侧给 {@code new Item.Properties()}，与原来的
     *                   {@code registerSimpleBlockItem} 逐字一致）
     */
    public GasTankItem(Block block, Properties properties) {
        super(block, properties);
    }

    /**
     * <b>先照常放一格，放成了再"补全"整层</b>（照 {@code FluidTankItem#place} 的字节码：
     * {@code r = super.place(ctx); if (r.consumesAction()) tryMultiPlace(ctx); return r;}）。
     */
    @Override
    public InteractionResult place(BlockPlaceContext context) {
        InteractionResult result = super.place(context);
        if (result.consumesAction()) {
            tryMultiPlace(context);
        }
        return result;
    }

    /**
     * <b>把刚放下的那一格所在的方形层补齐</b> —— 逐条口径见类 javadoc。
     * <p>🔴 全程<b>只在服务端生效</b>：客户端的 {@code place} 也会跑到这里，但
     * {@code ConnectivityHandler.partAt} / {@code BlockItem.place} 在客户端拿不到 BE、
     * 也无法真正落盘；服务端那一次才是权威（原版放置本来就是双端各跑一次、服务端为准）。
     *
     * @param context 放置上下文（{@code getClickedPos()} = 刚放下的那一格）
     */
    private void tryMultiPlace(BlockPlaceContext context) {
        Player player = context.getPlayer();
        if (player == null) {
            return;
        }
        if (player.isShiftKeyDown()) {
            return;
        }
        Direction face = context.getClickedFace();
        if (!face.getAxis().isVertical()) {
            return;
        }
        ItemStack stack = context.getItemInHand();
        Level level = context.getLevel();
        BlockPos placedPos = context.getClickedPos();
        BlockPos clickedTankPos = placedPos.relative(face.getOpposite());
        if (!GasTankBlock.isTank(level.getBlockState(clickedTankPos))) {
            return;
        }
        if (SymmetryWandItem.presentInHotbar(player)) {
            return;
        }
        // 🔴 双端各跑一次（与 Create 一致）：客户端这一次是预测，服务端那一次才是权威。
        //    🔸 2026-10-06 P6：不再借 Create 的 ConnectivityHandler.partAt（那要按
        //    BE.getType() 全等匹配，且是 Create 的多方块引擎）—— 自建后直接问被点那一格
        //    的 BE，顺 controller 指针找控制器（getControllerBE 由 BE 自己维护）。
        if (!(level.getBlockEntity(clickedTankPos) instanceof GasTankBlockEntity part)) {
            return;
        }
        GasTankBlockEntity controller = part.getControllerBE();
        if (controller == null) {
            return;
        }
        int width = controller.getWidth();
        if (width == 1) {
            return;
        }
        BlockPos layer = face == Direction.DOWN
                ? controller.getBlockPos().below()
                : controller.getBlockPos().above(controller.getHeight());
        if (layer.getY() != placedPos.getY()) {
            return;
        }
        int missing = 0;
        for (int x = 0; x < width; x++) {
            for (int z = 0; z < width; z++) {
                BlockState state = level.getBlockState(layer.offset(x, 0, z));
                if (GasTankBlock.isTank(state)) {
                    continue;
                }
                if (!state.canBeReplaced()) {
                    return;               // 有一格放不下 ⇒ 整层都不补
                }
                missing++;
            }
        }
        if (!player.isCreative() && stack.getCount() < missing) {
            return;
        }
        for (int x = 0; x < width; x++) {
            for (int z = 0; z < width; z++) {
                BlockPos target = layer.offset(x, 0, z);
                if (GasTankBlock.isTank(level.getBlockState(target))) {
                    continue;
                }
                // super.place —— 绝不能调本类的 place，否则递归回 tryMultiPlace。
                super.place(BlockPlaceContext.at(context, target, face));
            }
        }
    }
}
