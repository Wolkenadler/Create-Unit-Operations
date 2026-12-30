/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import java.util.List;

import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.block.GasTankBlock;
import com.rog.unit_operations.block.GasTankCapacity;
import com.rog.unit_operations.block.GasTankMerge;
import com.rog.unit_operations.bootstrap.ModGasTank;
import com.rog.unit_operations.gas.GasHandler;
import com.rog.unit_operations.gas.GasHandlers;

import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;

/**
 * <b>储气罐的方块实体</b> —— 一条方形棱柱的<b>唯一一本容量账</b> + 一次 O(27) 的合并解算。
 *
 * <h2>🔴 2026-10-06（P6）：不再继承 Create 的 {@code FluidTankBlockEntity}</h2>
 * 旧实现继承 {@code FluidTankBlockEntity}（一个 {@code SmartBlockEntity}），白送
 * 多方块合并 / 容量累加 / 外形自适应；`单格 4000` 是靠<b>覆盖 Create 的四个内部口</b>
 * （{@code createInventory} / {@code applyFluidTankSize} / {@code getTankSize} / {@code read}）
 * 硬掰出来的 —— 那是最脆的一种耦合。自建后：
 * <ul>
 *   <li><b>容量</b> = {@link GasTankMerge#capacity}（原生 4000/格，不再是「覆盖回来的」）；</li>
 *   <li><b>合并</b> = {@link GasTankMerge#resolve}（一次有界扫描，算法住纯类、离线可断言）；</li>
 *   <li><b>没有</b> {@code SmartBlockEntity} / {@code BoilerData} / {@code SmartFluidTank}
 *       / {@code LerpedFloat fluidLevel} / {@code IMultiBlockEntityContainer}。</li>
 * </ul>
 *
 * <h2>🔴 数据流（放下 → 合并；挖掉 → 裂开）</h2>
 * <pre>
 *   放下/挖掉 → GasTankBlock.onPlace / onRemove / neighborChanged
 *                 └─ 只做一件事：给受影响的 BE 置 updateConnectivity=true（标脏）
 *   下一拍 → 本 BE serverTick()（服务端专有）
 *                 └─ updateConnectivity ⇒ rebuild()
 *                       GasTankMerge.resolve(占用查询) → Merge{w,h,控制器偏移}
 *                       把整条棱柱的：控制器指针 / 容量 / BOTTOM·TOP·SHAPE 方块态
 *                       一次性对齐（幂等；由任一格触发都会对齐整条棱柱）
 * </pre>
 * 🔴 <b>绝不每 tick 重算</b>：稳态下 {@code serverTick} 只做「两个 boolean + 一个倒计时」
 * 的检查；合并只在标脏后的那一拍发生（性能口径见设计文档 §5.2）。
 *
 * <h2>🔴 容量账只有一本（控制器那一格）</h2>
 * 成员格只存一个 {@code controller}(BlockPos)，<b>不存自己的坐标、不存气</b>
 * ⇒ 与 Create 同构。合并时把成员格那点气<b>搬进控制器</b>（容量恒够，见
 * {@link #rebuild}），裂开时<b>气留在控制器那一格、其余格不 carry</b>（设计文档 §八.4）。
 *
 * <h2>🔴 老存档（P6 必核项，结论见交付报告）</h2>
 * 本类的 NBT 键名<b>逐个沿用 Create {@code FluidTankBlockEntity} 的</b>
 * （{@code Controller} / {@code Size} / {@code Height} / {@code Window} / {@code TankContent}，
 * javap 现核）：旧 NBT 里存着气的老罐（无论是否已合并）<b>读档零损失</b> ——
 * 罐内容（含成分组件）/ 控制器 / 宽高 / 开窗全部按名读回，容量读档后按
 * {@link GasTankMerge#capacity} 重算（数值与旧实现一致，恒 4000/格）。
 * 仅 Create 专有的 {@code Boiler} / {@code Luminosity} / {@code LastKnownPos} 等键被忽略
 * （那些本工程从来不用）。
 *
 * @see GasTankBlock 方块层（属性 / 放下 / 挖掉 / 扳手 / 比较器）
 * @see GasTankMerge 合并 / 容量 / shape / 比较器四条口径的唯一真相源（纯类）
 * @see ModGasTank 能力重登（用 public API 组等价 provider）
 */
public class GasTankBlockEntity extends BlockEntity implements IHaveGoggleInformation {

    // ── NBT 键（🔴 逐个沿用 Create 的键名 ⇒ 老存档按名读回，见类 javadoc）─────

    /** 成员格指向控制器的 {@code BlockPos}（**不**写出的是控制器自己）。 */
    private static final String KEY_CONTROLLER = "Controller";

    /** 控制器：底面边长。 */
    private static final String KEY_SIZE = "Size";

    /** 控制器：层高。 */
    private static final String KEY_HEIGHT = "Height";

    /** 控制器：开窗开关。 */
    private static final String KEY_WINDOW = "Window";

    /** 控制器：罐内容（{@code FluidTank.writeToNBT} 的复合 tag）。 */
    private static final String KEY_TANK = "TankContent";

    /**
     * 「还没初始化过连通性」标 —— 也是 Create 的键名。
     * <p>它与旧实现语义一致：新建的 BE 先置 {@code true}，第一次 {@code serverTick}
     * 重建后清掉；读档时按它决定要不要补一次重建（旧档常态为 {@code false} ⇒ 不重建）。
     */
    private static final String KEY_UNINITIALIZED = "Uninitialized";

    /** 客户端同步节流（刻）—— 与 Create {@code SYNC_RATE=8} / {@code GasPortBlockEntity} 同值。 */
    private static final int SYNC_INTERVAL_TICKS = 8;

    // ── 账 ─────────────────────────────────────────────────────────────────

    /** 控制器位置；{@code null} = <b>本格就是控制器</b>。 */
    private BlockPos controller;

    /** 底面边长（只有控制器有意义；成员恒 1）。 */
    private int width = 1;

    /** 层高（只有控制器有意义；成员恒 1）。 */
    private int height = 1;

    /**
     * <b>开窗开关</b>（只有控制器有意义）。
     *
     * <p>🔴 <b>2026-10-06：初值 {@code false} → {@code true}</b> —— 用户原话
     * 「<b>储罐的默认放置是要带窗的，而不是全封死的</b>」。改的是<b>初值</b>，
     * 不是语义：老存档 / 已有罐照样按存档里的 {@code Window} 键读回
     * （见 {@link #loadAdditional}），只有<b>新放下</b>的那一格从「放下即带窗」起步。
     * <ul>
     *   <li>单格（1×1）的「带窗」= {@link GasTankMerge#shapeIndex} 给
     *       {@code SHAPE_WINDOW} ⇒ <b>四面墙各开一整片窗</b>（几何事实，没有
     *       "开几面"的余地）；</li>
     *   <li>2×2 / 3×3 合并态的角窗是<b>按宽度算</b>的（同一函数），<b>不受</b>
     *       这条初值影响；</li>
     *   <li>只改初值 ⇒ <b>不用跑生成器、模型 json 一个字不动</b>（带窗模型
     *       {@code gas_tank_single_window.json} 早在盘上）。</li>
     * </ul>
     *
     * <p>沿革（旧句逐字留此，可核对）：「开窗开关（只有控制器有意义）。」
     * —— 旧句没写初值，Java 字段默认 {@code false} ⇒ <b>放下即全封死</b>
     * （单格重建后是 {@code SHAPE_PLAIN}），与本波用户口径正好相反。
     *
     * <p>🔴 <b>2026-12-28 用户拍板（「选A改为无窗方案」）</b>：新放置的储气罐
     * <b>默认无窗</b>（{@code window} 初值改回 {@code false} ⇒ 单格重建给
     * {@code SHAPE_PLAIN}，使用不带窗的 plain 模型）。window* 模型与 {@code _win}
     * 贴图仍保留；玩家用扳手仍可切到带窗（旧存档按 NBT {@code Window} 读回）。
     * 沿革：2026-10-06 曾按当时口径把初值改为 true（放下即带窗），本条按最新口径覆盖。
     */
    private boolean window = false;

    /**
     * <b>罐</b>（本格那本账；只有控制器那格会真的存气）。
     * <p>🔴 用 NeoForge 官方 {@link FluidTank}，<b>不再</b>用 Create 的
     * {@code SmartFluidTank}（那是 Create 的流体罐 API，正是要拆掉的东西）。
     */
    private final FluidTank tank = new FluidTank(GasTankCapacity.PER_BLOCK) {
        @Override
        protected void onContentsChanged() {
            markChanged();
        }
    };

    /** 交出去的气体能力（恒包着同一本账，缓存保证「同一本账交出去的永远是同一个对象」）。 */
    private final GasHandler gasHandler = GasHandlers.of(tank);

    /** 「还没按新拓扑重建过」（下一拍重建的开关）。 */
    private boolean updateConnectivity = true;

    /** 有没有「罐 / 指针变了、还没推给客户端」的事（护目镜与观察窗染色要新鲜）。 */
    private boolean syncDirty;

    /** 客户端同步节流倒计时（仅服务端有意义）。 */
    private int syncCooldown;

    /**
     * @param pos   方块位置
     * @param state 方块状态
     */
    public GasTankBlockEntity(BlockPos pos, BlockState state) {
        super(ModGasTank.GAS_TANK_BE.get(), pos, state);
    }

    // ── 对外读数 / 能力入口（给方块层 / 注册表 / 护目镜用）───────────────────

    /**
     * 本格那本罐（<b>可写</b>）—— 控制器那格才是真账。
     *
     * @return 本格的 {@link FluidTank}（恒非 {@code null}）
     */
    public FluidTank getTankInventory() {
        return tank;
    }

    /**
     * 交出去的气体能力 —— 相邻 {@code gas_pipe} 问的就是它。
     * <p>恒返回同一个对象（无状态，只是本 BE 的一扇门）。
     *
     * @return 本 BE 的罐包成的 {@link GasHandler}（恒非 {@code null}）
     */
    public GasHandler getFluidCapability() {
        return gasHandler;
    }

    /** @return 本格是不是控制器（{@code controller == null}）。 */
    public boolean isController() {
        return controller == null;
    }

    /**
     * @return 控制器位置；本格是控制器时返回本格位置（与 Create 同款）
     */
    public BlockPos getController() {
        return controller == null ? worldPosition : controller;
    }

    /**
     * <b>取控制器那一格的 BE</b> —— 本格是控制器 ⇒ 返回本格；否则按 {@code controller}
     * 位置去世界里取（取不到返回 {@code null}，与 Create 同款）。
     *
     * <p>🔴 客户端也成立：成员格的 {@code Controller} 位置随 {@link #getUpdateTag} 同步，
     * 护目镜 / 观察窗染色在客户端也能顺着它找到控制器的罐。
     *
     * @return 控制器 BE；解析不到 ⇒ {@code null}
     */
    public GasTankBlockEntity getControllerBE() {
        if (controller == null) {
            return this;
        }
        if (level == null) {
            return null;
        }
        BlockEntity be = level.getBlockEntity(controller);
        return be instanceof GasTankBlockEntity tank ? tank : null;
    }

    /** @return 底面边长（控制器口径；成员恒 1）。 */
    public int getWidth() {
        return width;
    }

    /** @return 层高（控制器口径；成员恒 1）。 */
    public int getHeight() {
        return height;
    }

    /** @return 是否开窗（控制器口径）。 */
    public boolean hasWindow() {
        return window;
    }

    // ── 服务端每拍 ─────────────────────────────────────────────────────────

    /**
     * <b>服务端每刻一次</b>（由 {@code GasTankBlock#getTicker} 挂）：下一拍重建 + 节流同步。
     *
     * <p>客户端不挂 ticker，所以这里只会在服务端进。
     * <p>🔴 <b>稳态零重算</b>：{@code updateConnectivity} 为假时这里只做两个 boolean 判定。
     */
    public void serverTick() {
        if (level == null || level.isClientSide) {
            return;
        }
        if (updateConnectivity) {
            updateConnectivity = false;
            rebuild();
        }
        if (syncCooldown > 0) {
            syncCooldown--;
        }
        if (syncDirty && syncCooldown == 0) {
            syncDirty = false;
            syncCooldown = SYNC_INTERVAL_TICKS;
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_ALL);
        }
    }

    /** 把本格标成「下一拍重建」（由方块层的 onPlace / onRemove / neighborChanged 调）。 */
    public void markConnectivityDirty() {
        updateConnectivity = true;
    }

    /**
     * <b>扳手切窗</b>（转发到控制器那一格）—— 语义同 Create
     * {@code FluidTankBlockEntity.toggleWindows}（无蒸汽锅炉，故少了锅炉那一档早退）。
     */
    public void toggleWindows() {
        GasTankBlockEntity controllerBe = getControllerBE();
        if (controllerBe == null) {
            return;
        }
        controllerBe.window = !controllerBe.window;
        controllerBe.rebuild();
        controllerBe.setChanged();
    }

    // ── 重建（合并解算的唯一落点）──────────────────────────────────────────

    /**
     * <b>把包含本格的棱柱对齐一遍</b> —— 由 {@link #serverTick} 在标脏后的那一拍调用。
     *
     * <h2>做什么</h2>
     * <ol>
     *   <li>解出包含本格的最大方形棱柱（{@link GasTankMerge#resolve}），拿到控制器位置；</li>
     *   <li>把控制器那本罐的容量设成 {@link GasTankMerge#capacity}（合并变多 / 裂开变少）；</li>
     *   <li>遍历整条棱柱：成员格的<b>气搬进控制器</b>（容量恒够 ⇒ 无损）、指针指向控制器、
     *       方块态写 {@code bottom/top/shape}；控制器格的指针清空、宽高写回；</li>
     *   <li>缩容溢出照 Create {@code applyFluidTankSize} 的规则 {@code drain} 掉。</li>
     * </ol>
     *
     * <h2>🔴 幂等</h2>
     * 由棱柱里<b>任意一格</b>触发都会把整条棱柱对齐到同一个结果；第二次跑时成员罐已空、
     * 方块态已对 ⇒ 不再写方块（只在状态真的变了才 {@code setBlock}）。
     */
    private void rebuild() {
        if (level == null || level.isClientSide) {
            return;
        }
        GasTankMerge.Merge merge = GasTankMerge.resolve(this::isTankAt);
        // 🔴 不同气体不许合成一条棱柱 —— 复刻 Create ConnectivityHandler 里那句
        //    `FluidStack.isSameFluidSameComponents` 早退（javap 现核：基准气与候选格
        //    不同 ⇒ 这次成形作废）。少了它，隔壁一罐氯气与一罐氧气凑成一个方形底时会被
        //    「合并」掉，其中一种气就会卡在成员格里变得不可见（隐性丢气）。
        //    两步解算：先按形状解一次拿「基准气」（本格那点气优先，否则取棱柱里第一个
        //    有气的格子），再用「形状 + 同气」解第二次。
        FluidStack reference = referenceGas(merge);
        if (reference != null) {
            merge = GasTankMerge.resolve((dx, dy, dz) ->
                    isTankAt(dx, dy, dz) && sameGasAs(dx, dy, dz, reference));
        }
        BlockPos controllerPos = worldPosition.offset(merge.originX(), merge.originY(), merge.originZ());
        if (!(level.getBlockEntity(controllerPos) instanceof GasTankBlockEntity controllerBe)) {
            return;
        }
        FluidTank controllerTank = controllerBe.tank;
        // ① 先定容量（合并变大 ⇒ 下面搬气一滴不丢；裂开变小 ⇒ 末尾溢出 drain）。
        controllerTank.setCapacity(merge.capacity());
        controllerBe.controller = null;
        controllerBe.width = merge.width();
        controllerBe.height = merge.height();

        for (int dy = 0; dy < merge.height(); dy++) {
            for (int dx = 0; dx < merge.width(); dx++) {
                for (int dz = 0; dz < merge.width(); dz++) {
                    BlockPos pos = controllerPos.offset(dx, dy, dz);
                    if (!(level.getBlockEntity(pos) instanceof GasTankBlockEntity other)) {
                        continue;
                    }
                    if (other != controllerBe) {
                        collectGas(controllerTank, other);
                        other.controller = controllerPos;
                        other.width = 1;
                        other.height = 1;
                        other.setChanged();
                        other.syncDirty = true;
                    }
                    boolean bottom = dy == 0;
                    boolean top = dy == merge.height() - 1;
                    int shape = GasTankMerge.shapeIndex(merge.width(), dx, dz, controllerBe.window);
                    applyState(pos, bottom, top, shape);
                }
            }
        }
        // ② 缩容溢出（旧口径同款：超出的部分 drain 掉）。
        int overflow = controllerTank.getFluidAmount() - controllerTank.getCapacity();
        if (overflow > 0) {
            controllerTank.drain(overflow, IFluidHandler.FluidAction.EXECUTE);
        }
        controllerBe.setChanged();
        controllerBe.syncDirty = true;
    }

    /**
     * <b>取这条（先按形状解出来的）棱柱的「基准气」</b> —— 本格那点气优先，否则取棱柱里
     * 第一个有气的格子；整条都空 ⇒ {@code null}（= 不做同气约束）。
     *
     * <p>本格优先是为了保证「锚点自己永远与基准气相容」（否则第二遍解算里锚点会被判成
     * 不相容而解不出任何棱柱）。
     *
     * @param merge 先按形状解出来的棱柱
     * @return 基准气；全空 ⇒ {@code null}
     */
    private FluidStack referenceGas(GasTankMerge.Merge merge) {
        if (!tank.getFluid().isEmpty()) {
            return tank.getFluid();
        }
        BlockPos origin = worldPosition.offset(merge.originX(), merge.originY(), merge.originZ());
        for (int dy = 0; dy < merge.height(); dy++) {
            for (int dx = 0; dx < merge.width(); dx++) {
                for (int dz = 0; dz < merge.width(); dz++) {
                    if (level.getBlockEntity(origin.offset(dx, dy, dz))
                            instanceof GasTankBlockEntity other
                            && !other.tank.getFluid().isEmpty()) {
                        return other.tank.getFluid();
                    }
                }
            }
        }
        return null;
    }

    /**
     * 那一格是不是「空罐 / 与基准气同种同组件」的罐（不同气 = 墙，不许合成一条棱柱）。
     *
     * @param dx        相对本格的 X 偏移
     * @param dy        相对本格的 Y 偏移
     * @param dz        相对本格的 Z 偏移
     * @param reference 基准气
     * @return 空罐或同气 ⇒ {@code true}
     */
    private boolean sameGasAs(int dx, int dy, int dz, FluidStack reference) {
        if (!(level.getBlockEntity(worldPosition.offset(dx, dy, dz))
                instanceof GasTankBlockEntity other)) {
            return false;
        }
        FluidStack gas = other.tank.getFluid();
        return gas.isEmpty() || FluidStack.isSameFluidSameComponents(gas, reference);
    }

    /**
     * <b>把成员格那点气搬进控制器</b>（两步式守恒：先问能接多少，再只按这个量搬）。
     *
     * <p>🔴 容量恒够：合并后容量 = 格数×4000 = 所有格容量之和 ⇒ 正常情况下
     * {@code accepted} 恒等于成员那点量、成员被清空。极端输入（某成员被外部塞爆）
     * 下超出部分留在原格，等下一拍再搬 —— 不凭空生灭。
     *
     * @param controllerTank 控制器那本罐（已按新容量设好）
     * @param member         成员格 BE
     */
    private static void collectGas(FluidTank controllerTank, GasTankBlockEntity member) {
        FluidStack gas = member.tank.getFluid();
        if (gas.isEmpty()) {
            return;
        }
        int accepted = controllerTank.fill(gas, IFluidHandler.FluidAction.SIMULATE);
        if (accepted <= 0) {
            return;
        }
        controllerTank.fill(gas.copyWithAmount(accepted), IFluidHandler.FluidAction.EXECUTE);
        member.tank.drain(accepted, IFluidHandler.FluidAction.EXECUTE);
    }

    /**
     * <b>把一格的 {@code bottom/top/shape} 对齐到给定值</b>（只在真的变了才写，
     * 且只用 {@code UPDATE_CLIENTS} —— 这三个属性是纯外观，没有邻居语义，
     * 不必也不该触发邻居级联）。
     *
     * @param pos    目标格
     * @param bottom 是否底盖
     * @param top    是否顶盖
     * @param shape  形状下标（{@link GasTankMerge#shapeIndex}）
     */
    private void applyState(BlockPos pos, boolean bottom, boolean top, int shape) {
        BlockState state = level.getBlockState(pos);
        if (!(state.getBlock() instanceof GasTankBlock)) {
            return;
        }
        BlockState wanted = state
                .setValue(GasTankBlock.BOTTOM, bottom)
                .setValue(GasTankBlock.TOP, top)
                .setValue(GasTankBlock.SHAPE, GasTankBlock.Shape.byIndex(shape));
        if (wanted != state) {
            level.setBlock(pos, wanted, Block.UPDATE_CLIENTS);
        }
    }

    /**
     * <b>占用查询</b>（{@link GasTankMerge.Occupancy} 的世界实现）—— 相对本格的偏移。
     *
     * @param dx 相对本格的 X 偏移
     * @param dy 相对本格的 Y 偏移
     * @param dz 相对本格的 Z 偏移
     * @return 那一格是「我们的罐方块 + 我们的罐 BE」⇒ {@code true}
     */
    private boolean isTankAt(int dx, int dy, int dz) {
        if (level == null) {
            return dx == 0 && dy == 0 && dz == 0;
        }
        BlockPos pos = worldPosition.offset(dx, dy, dz);
        return level.getBlockState(pos).getBlock() instanceof GasTankBlock
                && level.getBlockEntity(pos) instanceof GasTankBlockEntity;
    }

    // ── 存档 / 同步 ────────────────────────────────────────────────────────

    /** 标脏（存档）+ 标记「等一会推给客户端」。 */
    private void markChanged() {
        setChanged();
        syncDirty = true;
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        if (updateConnectivity) {
            tag.putBoolean(KEY_UNINITIALIZED, true);
        }
        if (controller != null) {
            // 成员格：只写控制器位置（宽高 / 开窗 / 罐内容都在控制器那格）。
            tag.put(KEY_CONTROLLER, NbtUtils.writeBlockPos(controller));
            return;
        }
        tag.putBoolean(KEY_WINDOW, window);
        tag.putInt(KEY_SIZE, width);
        tag.putInt(KEY_HEIGHT, height);
        CompoundTag tankTag = new CompoundTag();
        tank.writeToNBT(registries, tankTag);
        tag.put(KEY_TANK, tankTag);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        updateConnectivity = tag.contains(KEY_UNINITIALIZED);
        if (tag.contains(KEY_CONTROLLER)) {
            controller = NbtUtils.readBlockPos(tag, KEY_CONTROLLER).orElse(null);
            width = 1;
            height = 1;
            return;
        }
        controller = null;
        window = tag.getBoolean(KEY_WINDOW);
        width = Math.max(1, tag.getInt(KEY_SIZE));
        height = Math.max(1, tag.getInt(KEY_HEIGHT));
        // 🔴 容量读档后必须按宽高重算（NeoForge FluidTank 不把容量写进 NBT），
        //    与旧实现的 read 覆盖等价、数值一致（恒 4000/格）。
        tank.setCapacity(GasTankMerge.capacity(width, height));
        if (tag.contains(KEY_TANK)) {
            tank.readFromNBT(registries, tag.getCompound(KEY_TANK));
        }
    }

    /** <b>首次同步给客户端的数据</b>（进服 / 区块重载）—— 全量。 */
    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        return saveWithoutMetadata(registries);
    }

    /** <b>方块更新时发给客户端的那一包</b>（{@code sendBlockUpdated} 的落点）。 */
    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    // ── 护目镜读数 ─────────────────────────────────────────────────────────

    /**
     * <b>护目镜读数</b>：<b>「罐内容」那一段</b>（走我们自己的气体能力、读控制器那格）
     * + <b>混合气成分明细</b>。
     *
     * <p>🔴 成分明细复用唯一一份共用实现 {@code ModFluids.addCompositionLines}
     * （格式与收集室 / 气瓶 / 池子逐字一致）；纯气 / 空罐没有成分组件 ⇒ 那个辅助一行都不加
     * ⇒ 纯气显示与旧实现完全一致。
     * <p>🔴 不需要新的同步机制：罐内容随本 BE 的 {@link #getUpdateTag} /
     * {@link #getUpdatePacket} 到客户端，成分挂在 {@code FluidStack} 的数据组件上、
     * 声明了 {@code networkSynchronized} ⇒ 客户端读得到。
     *
     * @param tooltip          护目镜正在拼的那一列
     * @param isPlayerSneaking 玩家是否潜行（本件不用）
     * @return 有内容可显示 ⇒ {@code true}
     */
    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        GasTankBlockEntity controllerBe = getControllerBE();
        if (controllerBe == null) {
            return false;
        }
        boolean shown = containedFluidTooltip(tooltip, isPlayerSneaking,
                controllerBe.getFluidCapability());
        FluidTank inventory = controllerBe.getTankInventory();
        if (inventory != null) {
            ModFluids.addCompositionLines(tooltip, inventory.getFluid());
        }
        return shown;
    }
}
