/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.blockentity.LithographyControllerBlockEntity;
import com.rog.unit_operations.menu.ModMenus;

import com.simibubi.create.content.equipment.wrench.WrenchItem;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.BlockHitResult;

/**
 * <b>光刻机控制器（主机柜 {@code control_panel}）</b> —— 本机<b>唯一存机器状态</b>的带 BE 方块，
 * 也是「结构检测式大型多方块」的心跳。它由 {@link DirectionalStructurePartBlock}
 * 派生（<b>碰撞/选中盒、朝向、放下朝向、结构旋转/镜像全部照旧</b>），只多两件事：
 * <p>🔸 更正（2026-10-04）：原文写「本机<b>唯一</b>的带 BE 方块」—— 现在 {@code fe_port}
 * 也有一个薄 BE（{@link FePortBlock}，只为连接器自动模式，不存状态）；控制器仍是唯一
 * <b>存状态</b>的那个。
 * <ol>
 *   <li><b>{@code formed} 方块属性 + 方块光</b>：未成型全暗、成型后照亮
 *       （{@code lightLevel}，学 {@code MachineLayout.lampBlockLight} 的 Sodium 兼容口径
 *       —— 方块级光进世界光照引擎，任何渲染器都得照它画）；</li>
 *   <li><b>触发成型判定</b>：靠 {@link #onPlace} / {@link #neighborChanged} 排一次验证，
 *       BE 在 tick 里合并处理（详见 {@link LithographyControllerBlockEntity}）。</li>
 * </ol>
 *
 * <h2>🔴 为什么成型态要落成方块属性（而不是只存 BE）</h2>
 * 方块光的唯一来源是 {@code BlockBehaviour.Properties#lightLevel(state -> ...)}，
 * 它<b>只能读方块状态</b>；BE 里的一个 boolean 照不亮世界。
 * <p>连带的三件事都因此自动正确：① 状态随区块持久化 ⇒ 存档重载灯是对的；
 * ② {@code setBlock(UPDATE_ALL)} 会把状态同步给客户端 ⇒ 客户端也亮；
 * ③ 自测/检查脚本能离线核对 blockstate 的变体覆盖。
 *
 * <h2>🔴 扳手（结论 + 理由）</h2>
 * <ul>
 *   <li><b>不转向</b> —— 与机床/车床/池子一致（{@code LatheBlock#getRotatedBlockState}
 *       返回原状态）；换朝向 = 拆了重放。<b>本类刻意不实现 {@code IWrenchable}</b>，
 *       于是 Create 扳手对它是 PASS，落到本类的 {@link #useItemOn}；</li>
 *   <li><b>已成型 → 拆解</b>（退回未成型、结构件保留、控制器不掉）；</li>
 *   <li><b>未成型 → 立即验一次并报缺</b>（哪几格相对控制器差在哪）。
 *       这条与 {@code LithographyControllerBlockEntity#scheduleValidation} 的
 *       "排到 tick"不同：扳手是玩家显式动作，当场给结果。</li>
 * </ul>
 * 🔴 手里拿着扳手时返回 {@code SKIP_DEFAULT_BLOCK_INTERACTION}
 * （照 {@code LatheBlock.java:367-368}）—— 别把扳手行为抢成"放下手里的东西"。
 *
 * @see LithographyLayout 布局 / 偏移 / 朝向 / 判定（纯类）
 * @see LithographyControllerBlockEntity 成型判定与 FE 蓄电罐
 */
public class LithographyControllerBlock extends DirectionalStructurePartBlock implements EntityBlock {

    /**
     * <b>成型态</b> —— 整台 60 格全对时为 {@code true}，方块光随之点亮（15）。
     * <p>默认 {@code false}（未成型全暗）。BE 在判定后 {@code setBlock} 改它。
     */
    public static final BooleanProperty FORMED = BooleanProperty.create("formed");

    /**
     * @param properties 方块属性（在 {@code ModStructureBlocks} 里给定：与其余 12 件同款 +
     *                   {@code lightLevel(state -> state.getValue(FORMED) ? 15 : 0)}）
     * @param shapeId    {@link StructureShapes} 里的注册 id（{@code "control_panel"}）
     */
    public LithographyControllerBlock(Properties properties, String shapeId) {
        super(properties, shapeId);
        registerDefaultState(defaultBlockState().setValue(FORMED, false));
    }

    /** 把 {@code FACING}（继承）与 {@code FORMED}（本类）登记进方块状态。 */
    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, FORMED);
    }

    // ── 方块实体 ───────────────────────────────────────────────────────────

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new LithographyControllerBlockEntity(pos, state);
    }

    /**
     * 控制器<b>只在服务端 tick</b>（判定是服务端的事，客户端只照 blockstate 画光）。
     * <p>🔴 返回的 ticker 每 tick 都进，但 {@code serverTick()} 里
     * <b>没有待办就立刻返回</b>（见 BE），所以不存在"每 tick 扫 60 格"。
     */
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        if (level.isClientSide) {
            return null;
        }
        return (lvl, pos, st, be) -> {
            if (be instanceof LithographyControllerBlockEntity controller) {
                controller.serverTick();
            }
        };
    }

    // ── 触发点：放置 / 邻居变化（拆一格/放一格都是邻居变化或结构件的显式通知）──

    /** 控制器被放下 ⇒ 排一次验证（放下那一刻整台当然还没齐，但照排，行为统一）。 */
    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                           boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        if (!level.isClientSide && level.getBlockEntity(pos) instanceof LithographyControllerBlockEntity controller) {
            controller.scheduleValidation();
        }
    }

    /**
     * <b>邻居变了一格</b> ⇒ 排一次验证。
     * <p>⚠️ 它只覆盖<b>紧贴控制器</b>的那些格；离控制器远的格子被改写由
     * {@code StructurePartBlock#onPlace/#onRemove} 的那次小范围通知兜住
     * （见 BE javadoc 的触发点清单）。
     */
    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighborBlock,
                                   BlockPos fromPos, boolean movedByPiston) {
        super.neighborChanged(state, level, pos, neighborBlock, fromPos, movedByPiston);
        if (!level.isClientSide && level.getBlockEntity(pos) instanceof LithographyControllerBlockEntity controller) {
            controller.scheduleValidation();
        }
    }

    // ── 右键：扳手 ─────────────────────────────────────────────────────────

    /**
     * <b>手持扳手右键</b> ⇒ 报缺 / 拆解（详见类 javadoc）。
     * <p>其余物品一律退回默认（本轮没有 UI / 装料交互）。
     */
    /**
     * <b>右键</b>：
     * <ul>
     *   <li><b>扳手</b> ⇒ 报缺 / 拆解（{@link LithographyControllerBlockEntity#onWrenched}），
     *       并返回 {@code SKIP_DEFAULT_BLOCK_INTERACTION} 放行走 Create 扳手余下的链路；</li>
     *   <li><b>其它任何物品</b> ⇒ <b>打开曝光面板</b>（掩模版槽 / 晶圆槽 / 产物槽 / 进度 / FE）——
     *       与机床那套一致（{@code MachineToolBlock#useItemOn} 的口径）。</li>
     * </ul>
     * 🔴 手里拿着扳手时返回 {@code SKIP_DEFAULT_BLOCK_INTERACTION}
     * （照 {@code LatheBlock.java:367-368}）—— 别把扳手行为抢成「放下手里的东西」。
     */
    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level,
                                              BlockPos pos, Player player, InteractionHand hand,
                                              BlockHitResult hit) {
        if (hand != InteractionHand.MAIN_HAND) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (stack.getItem() instanceof WrenchItem) {
            if (!level.isClientSide
                    && level.getBlockEntity(pos) instanceof LithographyControllerBlockEntity controller) {
                controller.onWrenched(player);
            }
            // 🔴 与 LatheBlock 同款：放行走 Create 扳手余下的链路，别被"放下手中物品"抢走。
            return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;
        }
        // 其它物品（含空手不会走到这里）⇒ 开面板。
        openPanel(level, pos, player);
        return ItemInteractionResult.SUCCESS;
    }

    /** <b>空手右键</b> ⇒ 打开曝光面板（与机床一致；潜行不做别的，本机没有"倒出"语义）。 */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
                                               Player player, BlockHitResult hit) {
        if (level.isClientSide) {
            return InteractionResult.sidedSuccess(true);
        }
        openPanel(level, pos, player);
        return InteractionResult.CONSUME;
    }

    /** 服务端把面板开给玩家（客户端那半由 {@code ModMenus} 的工厂重建）。 */
    private static void openPanel(Level level, BlockPos pos, Player player) {
        if (!level.isClientSide
                && player instanceof ServerPlayer serverPlayer
                && level.getBlockEntity(pos) instanceof LithographyControllerBlockEntity controller) {
            ModMenus.openLithography(serverPlayer, controller);
        }
    }

    /**
     * <b>拆掉控制器</b> ⇒ 把三格（掩模版 / 涂胶晶圆 / 产物）吐到世界里，再走父类的通知。
     * <p>🔴 不吐的话：拆掉机器，槽里的东西静默消失（不掉落、不退还）。
     */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock())
                && !level.isClientSide
                && level.getBlockEntity(pos) instanceof LithographyControllerBlockEntity controller) {
            controller.dropContents();
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }
}
