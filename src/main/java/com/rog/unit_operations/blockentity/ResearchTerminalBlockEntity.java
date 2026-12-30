/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.block.TransistorComputerTerminalBlock;
import com.rog.unit_operations.bootstrap.ModTransistorBlocks;
import com.rog.unit_operations.client.ResearchUiLayout;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MachineValidationGate;
import com.rog.unit_operations.multiblock.MultiblockController;
import com.rog.unit_operations.multiblock.TransistorComputerLayout;
import com.rog.unit_operations.bootstrap.ComputerMaintenanceActions;
import com.rog.unit_operations.network.ResearchSync;
import com.rog.unit_operations.research.ComputerMaintenance;
import com.rog.unit_operations.research.ComputerNetworkRules;
import com.rog.unit_operations.research.ComputerTerminalTier;
import com.rog.unit_operations.research.ResearchMachine;
import com.rog.unit_operations.research.ResearchNode;
import com.rog.unit_operations.research.ResearchSavedData;
import com.rog.unit_operations.research.ResearchState;
import com.rog.unit_operations.research.ResearchSyncMask;
import com.rog.unit_operations.research.ResearchText;
import com.rog.unit_operations.research.ResearchTree;
import com.rog.unit_operations.research.ResearchTuning;

import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Containers;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;

import javax.annotation.Nullable;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * <b>晶体管计算机终端控制器 BE（{@code transistor_computer_terminal}）</b> —— 双模式：
 * <ul>
 *   <li><b>v6 网络模式（默认）</b>：终端 + 6 邻接柜机 / 数据接线柱组成网络，由
 *       {@link TerminalNetworkState#rescan} 重算归属 / 供电 / 维护寿命；世界共享进度在
 *       {@link ResearchSavedData} 的 {@link ResearchState}。</li>
 *   <li><b>旧固定模式（兼容）</b>：仅当结构哨兵命中时按 {@link TransistorComputerLayout#SPEC}
 *       （32×5×15）成型，固定主机规格 + 旧标准端口照旧。</li>
 * </ul>
 * 方块自身不注册物品 / FE 能力，能力只从标准端口反查。2 格内部清单：0 空白卡 / 1 废卡；
 * 拆方块时由方块 {@code onRemove} 调用 {@link #dropContents()} 掉落。
 */
public class ResearchTerminalBlockEntity extends BlockEntity
        implements MultiblockController, ContainerData, IHaveGoggleInformation, ResearchTerminalHost,
        NetworkTerminalHost, ComputerMaintenanceHost {

    // ── 存档键 ──────────────────────────────────────────────────────────────
    private static final String KEY_ITEMS = "Items";
    private static final String KEY_FE = "Fe";
    private static final String KEY_TEMP = "Temp";
    private static final String KEY_LOAD = "Load";
    private static final String KEY_FORMED = "Formed";
    private static final String KEY_VALIDATED = "Validated";
    private static final String KEY_MISMATCH = "Mismatch";
    private static final String KEY_DATA = "Data";
    /** 旧版固定模式 CPU 计算单元寿命数组（晶体管计算机 4 组 × 2 列）。 */
    private static final String KEY_OLD_CPU_DURABILITY = "OldCpuDur";

    /** 低频兜底重验间隔（tick）—— 与所有控制器共用（20 tick = 1 秒）。 */
    private static final int WATCHDOG_TICKS = MultiblockController.WATCHDOG_TICKS;

    /** 客户端同步节流（tick）：护目镜读数每 10 tick 推一次。 */
    private static final int SYNC_INTERVAL_TICKS = 10;

    /**
     * 方块 → 完整 id 字符串缓存（结构校验整机 2,400 格复用）。
     * <p>原实现每格 {@code BuiltInRegistries.BLOCK.getKey(...).toString()} 分配新字符串；
     * 绝大多数格是重复的机器件 / 空气，缓存后只有首次见到该方块类型才分配。
     */
    private static final Map<Block, String> BLOCK_ID_CACHE = new java.util.concurrent.ConcurrentHashMap<>();

    /** 每 tick 推进的研究时间步（秒）：1/20 s（20 TPS）。 */
    private static final double TICK_SECONDS = 1.0 / 20.0;

    /** 入队被拒码在界面停留的 tick 数。 */
    private static final int REJECT_TTL_TICKS = 20;

    /** 研究树（随包 JSON；双端可用）。 */
    private final ResearchTree tree;

    /** 研究节点列表（不含起点；GUI 节点下标 0..32 = 这里的顺序）。 */
    private final List<ResearchNode> researchNodes;

    /** 节点 id → GUI 下标（0..32）。 */
    private final Map<String, Integer> researchIndex = new HashMap<>();

    /** 运转核心（世界共享的持久部分在 ResearchSavedData 里，瞬时缓冲在本 BE 的机器实例里）。 */
    private ResearchMachine machine;

    // ── 结构状态 ────────────────────────────────────────────────────────────
    private boolean structureFormed;
    private boolean structureValidated;
    private boolean validateQueued = true;
    private int[] mismatch = new int[0];

    /** 网络模式（v6 邻接簇 + 数据线）看门狗间隔（5 秒）与快照。 */
    private static final int NET_WATCHDOG_TICKS = 100;
    private final TerminalNetworkState netState =
            new TerminalNetworkState(ComputerTerminalTier.KIND_TRANSISTOR);
    /** 旧版固定模式 CPU 计算单元寿命（满 100；失效单元不计 CPU 列）。 */
    private float[] oldCpuDurability = ComputerMaintenance.full(ComputerTerminalTier.T2.oldCpuUnits());

    // 主机列数固定 = 阵内单柜列数（TransistorComputerLayout.HOST_*；无扩展机柜）

    // ── 入队被拒（瞬时；20 tick 后清 0）────────────────────────────────────
    private int rejectCode = ResearchUiLayout.FAULT_NONE;
    private int rejectTtl;

    // ── 客户端同步缓存（菜单 ContainerData.set / update tag 写入）─────────────
    private final int[] clientData = new int[ResearchUiLayout.DATA_COUNT];

    private int watchdog;
    private int syncCooldown;
    /** 上一次推给客户端的可见状态签名（没变化就不发包）；false = 还没建立基线。 */
    private int lastSyncSignature;
    private boolean syncBaseline;
    /** 起点「基础计算」的首次开机提示是否已发过（只发一次聊天栏提示；完成态本身由新状态自带）。 */
    private boolean rootAnnounced;

    /** 2 格内部清单：0 = 空白卡（只插 blank_punch_card），1 = 废卡（只插 spent_punch_card）。 */
    private final ItemStackHandler items = new ItemStackHandler(2) {
        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            if (slot == 0) {
                return stack.is(ModTransistorBlocks.BLANK_PUNCH_CARD.get());
            }
            if (slot == 1) {
                return stack.is(ModTransistorBlocks.SPENT_PUNCH_CARD.get());
            }
            return false;
        }
    };

    /** 输入口视图（只暴露 0 号格，只插入、不可抽取）。 */
    private final IItemHandler inputView = new SlotView(true);
    /** 输出口视图（只暴露 1 号格，只抽取、不可插入）。 */
    private final IItemHandler outputView = new SlotView(false);

    /** FE 能力视图（端口 provider 转交的就是它；只进不出）。 */
    private final IEnergyStorage energyView = new TerminalEnergyView();

    public ResearchTerminalBlockEntity(BlockPos pos, BlockState state) {
        this(ModTransistorBlocks.BE.get(), pos, state);
    }

    public ResearchTerminalBlockEntity(net.minecraft.world.level.block.entity.BlockEntityType<?> type,
                                       BlockPos pos, BlockState state) {
        super(type, pos, state);
        this.tree = ResearchTree.bundled();
        List<ResearchNode> nodes = new ArrayList<>();
        for (ResearchNode n : this.tree.nodes().values()) {
            if (!n.root()) {
                this.researchIndex.put(n.id(), nodes.size());
                nodes.add(n);
            }
        }
        this.researchNodes = List.copyOf(nodes);
        this.machine = newMachine(new ResearchState(this.tree));
        // 方块瞬时缓冲初值：0 卡 / 0 废卡 / 0 FE / 闲置温度 / 8% 负载（区别于纯类的仿真初始值）
        this.machine.restoreBuffers(0, 0, 0, 0.0, 40.0, 8.0);
        this.machine.drainEvents();
    }

    private ResearchMachine newMachine(ResearchState state) {
        ResearchMachine m = new ResearchMachine(this.tree, state);
        m.configureForHost(TransistorComputerLayout.HOST_CPU, TransistorComputerLayout.HOST_STORAGE,
                TransistorComputerLayout.HOST_PSU, TransistorComputerLayout.HOST_FANS,
                TransistorComputerLayout.HOST_TAPE, false);
        return m;
    }

    // ── 世界共享进度接入 ────────────────────────────────────────────────────

    /**
     * 对齐世界共享的 {@link ResearchState}：SavedData 被重置命令整体替换过 ⇒ 重建机器实例，
     * 保留瞬时缓冲（卡 / 废卡 / FE / 温度 / 负载）与主机列数。
     */
    private ResearchSavedData ensureWorldState(ServerLevel server) {
        ResearchSavedData data = ResearchSavedData.get(server);
        if (this.machine.state() != data.state()) {
            int cards = this.machine.cards();
            int spent = this.machine.spent();
            int paper = this.machine.paper();
            double fe = this.machine.fe();
            double temp = this.machine.temp();
            double load = this.machine.load();
            this.machine = newMachine(data.state());
            this.machine.restoreBuffers(cards, spent, paper, fe, temp, load);
            this.machine.drainEvents();
        }
        return data;
    }

    /** @return 研究树。 */
    public ResearchTree tree() {
        return this.tree;
    }

    /** @return 研究节点列表（不含起点；GUI 顺序）。 */
    public List<ResearchNode> researchNodes() {
        return this.researchNodes;
    }

    /** @return 节点 id → GUI 下标；未知返回 -1。 */
    public int researchIndexOf(String nodeId) {
        Integer i = this.researchIndex.get(nodeId);
        return i == null ? -1 : i;
    }

    // ── MultiblockController ────────────────────────────────────────────────

    @Override
    public MachineSpec spec() {
        return TransistorComputerLayout.SPEC;
    }

    @Override
    public boolean isStructureFormed() {
        // 网络模式不认旧标准端口（物品 / FE 只能从机柜进出）；旧固定模式照旧。
        return this.structureFormed && !this.netState.networkMode;
    }

    @Override
    public boolean structureValidated() {
        return this.structureValidated;
    }

    @Override
    public int structureMismatchCount() {
        return this.mismatch.length;
    }

    @Override
    public void scheduleStructureValidation() {
        this.validateQueued = true;
    }

    @Override
    public BlockPos controllerPos() {
        return this.worldPosition;
    }

    @Override
    public Direction controllerFacing() {
        BlockState state = getBlockState();
        return state.hasProperty(TransistorComputerTerminalBlock.FACING)
                ? state.getValue(TransistorComputerTerminalBlock.FACING)
                : Direction.NORTH;
    }

    @Override
    public IEnergyStorage energyStorage() {
        return this.energyView;
    }

    @Override
    public IItemHandler inputItems() {
        return this.inputView;
    }

    @Override
    public IItemHandler outputItems() {
        return this.outputView;
    }

    @Override
    public float kineticSpeed() {
        return 0.0F;   // 研究主机只吃电，不吃应力
    }

    @Override
    public float stressApplied() {
        return 0.0F;
    }

    // ── 结构核对 ────────────────────────────────────────────────────────────

    /**
     * 真做一次 2,400 格核对（1,332 个自由格 ignored=true 直接跳过；无扩展扫描）。
     *
     * @param server 服务端世界
     * @return 判定结果；{@code null} = 本次因未加载<b>不下结论</b>
     */
    @Nullable
    public MachineSpec.Result runStructureValidation(ServerLevel server) {
        MachineSpec spec = spec();
        int machineFacing = machineFacingIndex();
        int count = spec.cellCount();
        String[] ids = new String[count];
        int[] facings = new int[count];
        Arrays.fill(facings, MachineSpec.NO_FACING);

        for (int cell = 0; cell < count; cell++) {
            // 自由格 / 必需空气格不参与成型判定（MachineSpec.validate 直接 continue）⇒
            // 跳过世界读取：2,400 格里 1,332 个自由格不再 isLoaded + getBlockState。
            if (spec.isIgnored(cell) || spec.isAir(cell)) {
                continue;
            }
            int[] offset = spec.worldOffset(cell, machineFacing);
            BlockPos p = this.worldPosition.offset(offset[0], offset[1], offset[2]);
            if (!server.isLoaded(p)) {
                // 未加载 ⇒ 本次不下结论（保留上一次 formed），下 tick 重试
                if (MachineValidationGate.decide(false, false)
                        != MachineValidationGate.Status.PENDING_UNLOADED) {
                    throw new IllegalStateException("结构闸门把未加载误判成结论");
                }
                this.validateQueued = true;
                if (this.structureValidated) {
                    this.structureValidated = false;
                    setChanged();
                }
                return null;
            }
            BlockState there = server.getBlockState(p);
            ids[cell] = blockIdOf(there.getBlock());
            if (there.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) {
                facings[cell] = PoolGeometry.facingIndexFrom2D(
                        there.getValue(BlockStateProperties.HORIZONTAL_FACING).get2DDataValue());
            }
        }

        MachineSpec.Result result = spec.validate(ids, facings, machineFacing);
        int[] newMismatch = result.mismatchCells();
        boolean mismatchChanged = !Arrays.equals(this.mismatch, newMismatch);
        this.mismatch = newMismatch;
        MachineValidationGate.Status status = MachineValidationGate.decide(true, result.formed());
        this.structureValidated = MachineValidationGate.isConclusive(status);
        boolean wasFormed = this.structureFormed;
        this.structureFormed = status == MachineValidationGate.Status.FORMED;
        boolean formedChanged = wasFormed != this.structureFormed;

        // 固定主机规格（取消扩展机柜）：每次核对都按阵内单柜列数重写，不读 NBT / 不扫扩展列
        this.machine.configureForHost(TransistorComputerLayout.HOST_CPU,
                TransistorComputerLayout.HOST_STORAGE, TransistorComputerLayout.HOST_PSU,
                TransistorComputerLayout.HOST_FANS, TransistorComputerLayout.HOST_TAPE, false);

        if (formedChanged || mismatchChanged) {
            setChanged();
            syncNow(server, clientSyncSignature());
        }
        return result;
    }

    /** 方块 → 完整 id（带缓存，见 {@link #BLOCK_ID_CACHE}）。 */
    private static String blockIdOf(Block block) {
        String id = BLOCK_ID_CACHE.get(block);
        if (id == null) {
            id = BuiltInRegistries.BLOCK.getKey(block).toString();
            BLOCK_ID_CACHE.put(block, id);
        }
        return id;
    }

    /** 整机朝向下标（0=north / 1=east / 2=south / 3=west）。 */
    private int machineFacingIndex() {
        BlockState state = getBlockState();
        if (!state.hasProperty(TransistorComputerTerminalBlock.FACING)) {
            return MachineSpec.SOUTH;
        }
        return PoolGeometry.facingIndexFrom2D(
                state.getValue(TransistorComputerTerminalBlock.FACING).get2DDataValue());
    }

    // ── 服务端 tick ─────────────────────────────────────────────────────────

    /** 是否已向 ComputerNetworkManager 登记（每 tick 不重复上锁登记）。 */
    private boolean networkRegistered;

    /** 服务端每 tick（由 {@link TransistorComputerTerminalBlock#getTicker} 挂）。 */
    public void serverTick() {
        if (!(this.level instanceof ServerLevel server)) {
            return;
        }
        ResearchSavedData data = ensureWorldState(server);
        if (!this.networkRegistered) {
            this.networkRegistered = true;
            ComputerNetworkManager.register(server, this.worldPosition);
        }

        // 双模式：旧版固定结构哨兵全命中 → 旧多方块模式；否则 → 网络模式（邻接簇 + 数据线）
        boolean oldMode = TerminalNetworkState.oldSentinelHeld(server, this.worldPosition,
                ComputerTerminalTier.KIND_TRANSISTOR, machineFacingIndex());
        this.netState.networkMode = !oldMode;

        if (oldMode) {
            boolean validatedThisTick = false;
            if (this.validateQueued) {
                this.validateQueued = false;
                runStructureValidation(server);
                validatedThisTick = true;
            }
            if (validatedThisTick) {
                // 本 tick 已核对过（事件 / 载入触发的排队）⇒ 不重复跑兜底重验。
                this.watchdog = 0;
            } else if (++this.watchdog >= WATCHDOG_TICKS) {
                this.watchdog = 0;
                runStructureValidation(server);
            }
            if (this.rejectTtl > 0 && --this.rejectTtl == 0) {
                this.rejectCode = ResearchUiLayout.FAULT_NONE;
            }
            if (this.structureFormed && ComputerNetworkManager.isDriver(server, this)) {
                tickResearch(server, data);
            }
        } else {
            // 网络模式：不跑旧 2,400 格结构扫描；事件 dirty / 5 秒看门狗驱动 BFS 重算
            if (this.rejectTtl > 0 && --this.rejectTtl == 0) {
                this.rejectCode = ResearchUiLayout.FAULT_NONE;
            }
            if ((this.netState.dirty && this.netState.rescanCooldownElapsed(server))
                    || ++this.netState.watchdog >= NET_WATCHDOG_TICKS) {
                this.netState.rescan(server, this.worldPosition);
            }
            tickNetworkResearch(server, data);
        }

        // 护目镜读数：每 10 tick 检查一次；只在客户端可见状态（结构态 / 成型后的读数）真的
        // 变化时才推 update tag（未成型且缺格表没变 ⇒ 不重复发包）。
        if (++this.syncCooldown >= SYNC_INTERVAL_TICKS) {
            this.syncCooldown = 0;
            syncIfChanged(server);
        }
    }

    /** 客户端（护目镜 / update tag）可见状态的轻量签名。 */
    private int clientSyncSignature() {
        int h = (this.structureFormed ? 1 : 0) * 31 + (this.structureValidated ? 2 : 0);
        h = 31 * h + Arrays.hashCode(this.mismatch);
        if (this.structureFormed) {
            for (int i = 0; i < ResearchUiLayout.DATA_COUNT; i++) {
                h = 31 * h + getServerValue(i);
            }
        }
        return h;
    }

    /** 签名没变就不发包；变了才 {@link #syncNow}。 */
    private void syncIfChanged(ServerLevel server) {
        int sig = clientSyncSignature();
        if (this.syncBaseline && sig == this.lastSyncSignature) {
            return;
        }
        syncNow(server, sig);
    }

    private void tickResearch(ServerLevel server, ResearchSavedData data) {
        ResearchState state = this.machine.state();
        int doneBefore = state.researchDoneCount();
        int queueBefore = state.queueSize();
        long syncedDoneBefore = ResearchSyncMask.encode(this.tree, state.done());
        boolean rootMarkedNow = false;

        // 旧版固定模式维护：失效计算单元不计 CPU 列；低寿命预警 ×0.9 速度
        // （网络模式由 tickNetworkResearch 按连通组件计数配置引擎，这里不覆盖。）
        if (!this.netState.networkMode) {
            int effCpu = ComputerMaintenance.effectiveCpu(TransistorComputerLayout.HOST_CPU,
                    this.oldCpuDurability, ComputerTerminalTier.T2.oldCpuColsPerUnit());
            this.machine.configureForHost(effCpu, TransistorComputerLayout.HOST_STORAGE,
                    TransistorComputerLayout.HOST_PSU, TransistorComputerLayout.HOST_FANS,
                    TransistorComputerLayout.HOST_TAPE, false);
            this.machine.setSpeedFactor(ComputerMaintenance.warnSpeedFactor(this.oldCpuDurability));
        }

        int slot0 = this.items.getStackInSlot(0).getCount();
        int slot1 = this.items.getStackInSlot(1).getCount();
        this.machine.syncBuffers(slot0, slot1);
        this.machine.tick(TICK_SECONDS);
        applyBuffersToItems(slot0, slot1);

        // 旧版固定模式：研究真正推进时给 4 个 CPU 计算单元扣寿命
        // （网络模式由 netState.applyWear 磨损计算柜）
        if (!this.netState.networkMode) {
            double advanced = this.machine.lastAdvanceSeconds();
            if (advanced > 0.0 && TerminalNetworkState.wearOld(this.oldCpuDurability,
                    ComputerTerminalTier.KIND_TRANSISTOR, advanced, this.machine.load())) {
                setChanged();
            }
        }

        // 起点「基础计算」：首次成型 + 收到 FE（缓冲里确实有电 ⇒ 只可能来自 FE 口）→
        // 确保根节点在已完成集里（新状态本来就自带，markDone 幂等）并只提示一次。
        if (this.machine.fe() > 0.0) {
            if (!state.isDone(this.tree.rootId())) {
                state.markDone(this.tree.rootId());
                data.setDirty();
                rootMarkedNow = true;
            }
            if (!this.rootAnnounced) {
                this.rootAnnounced = true;
                Component msg = Component.translatable("message.unit_operations.research_terminal.root_done");
                for (var player : server.players()) {
                    if (player.blockPosition().closerThan(this.worldPosition, 64)) {
                        player.displayClientMessage(msg, false);
                    }
                }
            }
        }
        boolean stateChanged = state.researchDoneCount() != doneBefore || state.queueSize() != queueBefore;
        if (stateChanged || queueBefore > 0 || state.queueSize() > 0) {
            data.setDirty();
        }
        // 研究完成 / 根节点自动完成 → 把 33 节点完成位掩码广播给所有在线玩家（JEI 提示用）。
        long syncedDoneNow = ResearchSyncMask.encode(this.tree, this.machine.state().done());
        if (rootMarkedNow || syncedDoneNow != syncedDoneBefore) {
            ResearchSync.broadcast(server.getServer());
        }
        drainMachineEvents();
    }

    /** 引擎卡片缓冲写回 2 格内部清单（废卡超出 64 张的部分直接掉在控制器位置）。 */
    private void applyBuffersToItems(int oldSlot0, int oldSlot1) {
        int cards = this.machine.cards();
        if (cards != oldSlot0) {
            setCount(0, cards);
        }
        int spent = this.machine.spent();
        if (spent > 64) {
            // 废卡堆满 64：溢出的吐出到世界（不静默吞掉）
            int overflow = spent - 64;
            if (this.level != null) {
                Block.popResource(this.level, this.worldPosition,
                        new ItemStack(ModTransistorBlocks.SPENT_PUNCH_CARD.get(), overflow));
            }
            spent = 64;
            this.machine.syncBuffers(cards, spent);
        }
        if (spent != oldSlot1) {
            setCount(1, spent);
        }
    }

    private void setCount(int slot, int count) {
        if (count <= 0) {
            this.items.setStackInSlot(slot, ItemStack.EMPTY);
            return;
        }
        Item item = slot == 0 ? ModTransistorBlocks.BLANK_PUNCH_CARD.get()
                : ModTransistorBlocks.SPENT_PUNCH_CARD.get();
        ItemStack stack = this.items.getStackInSlot(slot);
        if (stack.isEmpty() || !stack.is(item)) {
            this.items.setStackInSlot(slot, new ItemStack(item, count));
        } else {
            stack.setCount(count);
            this.items.setStackInSlot(slot, stack);
        }
    }

    private void drainMachineEvents() {
        List<String> events = this.machine.drainEvents();
        if (events.isEmpty()) {
            return;
        }
        // 只把关键事件（完成 / 停机 / 根节点）转发给附近玩家，避免每 tick 刷屏
        if (!(this.level instanceof ServerLevel)) {
            return;
        }
        for (String e : events) {
            if (e.startsWith("完成：") || e.startsWith("停机：")) {
                Component msg = Component.literal(e);
                for (var player : ((ServerLevel) this.level).players()) {
                    if (player.blockPosition().closerThan(this.worldPosition, 32)) {
                        player.displayClientMessage(msg, false);
                    }
                }
            }
        }
    }

    // ── 计算设备新架构 v6：网络模式推进 / 维护 / 接口 ────────────────────────

    /**
     * 网络模式每 tick：
     * 1) 不满足最低柜机 / 冲突 / 未加载 / 全部计算柜失效 / 电源柜未接电 → 冻结（进度保留）；
     * 2) 驱动租约（最小坐标就绪终端驱动共享队列）；
     * 3) 把电源柜内部 FE 拨入终端缓冲（节点原 FE 成本保留为研究能耗）；
     * 4) configureForHost(有效计数) + 供电倍率 × 维护预警倍率；
     * 5) 复用 {@link #tickResearch} 推进；推进后按时间×负载磨损组件内计算柜。
     */
    private void tickNetworkResearch(ServerLevel server, ResearchSavedData data) {
        if (!this.netState.operational()) {
            return;
        }
        if (!ComputerNetworkManager.isDriver(server, this)) {
            return;
        }
        this.machine.configureForHost(this.netState.cpuActive, this.netState.storage,
                this.netState.psu, this.netState.fan, this.netState.tape, false);
        this.machine.setSpeedFactor(this.netState.speedFactor());
        // 研究能耗：从已计入供电的电源柜内部 FE 缓冲拨入终端缓冲
        long cap = this.machine.feCapacity();
        double room = cap - this.machine.fe();
        if (room > 0.0) {
            double taken = 0.0;
            for (BlockPos p : this.netState.psuPositions) {
                if (taken >= room) {
                    break;
                }
                if (server.isLoaded(p) && server.getBlockEntity(p) instanceof ComputerCabinetBlockEntity cab && cab.isPsu()) {
                    taken += cab.drainFe(room - taken);
                }
            }
            if (taken > 0.0) {
                this.machine.receiveFe(taken);
            }
        }
        tickResearch(server, data);
        if (this.machine.lastAdvanceSeconds() > 0.0) {
            if (this.netState.applyWear(server, this.machine)) {
                this.netState.markDirty();
            }
        }
    }

    // ── NetworkTerminalHost ────────────────────────────────────────────────

    @Override
    public void scheduleNetworkRescan() {
        this.netState.markDirty();
    }

    @Override
    public boolean isNetworkMode() {
        return this.netState.networkMode;
    }

    @Override
    public boolean isDriveReady() {
        return this.netState.networkMode ? this.netState.operational() : this.structureFormed;
    }

    @Override
    public TerminalNetworkState networkState() {
        return this.netState;
    }

    @Override
    public ResearchMachine machineForNetwork() {
        return this.machine;
    }

    @Override
    public ItemStackHandler cardItemsForNetwork() {
        return this.items;
    }

    @Override
    public void markMaintenanceDirty() {
        this.netState.markDirty();
        this.maintCacheTick = -1L;
        this.maintCache = null;
        setChanged();
    }

    @Override
    public float[] oldCpuDurability() {
        return this.oldCpuDurability;
    }

    @Override
    public boolean ownsCabinet(BlockPos pos) {
        return this.netState.ownsCabinet(pos);
    }

    @Override
    public int tierKind() {
        return ComputerTerminalTier.KIND_TRANSISTOR;
    }

    // ── ComputerMaintenanceHost ────────────────────────────────────────────

    @Override
    public int maintenanceUnitCount() {
        if (this.netState.networkMode) {
            return this.netState.cpuPositions.size();
        }
        return this.oldCpuDurability.length;
    }

    /** 维护单元列表缓存（同一游戏 tick 内 ContainerData 会连问同一批下标）。 */
    private long maintCacheTick = -1L;
    private java.util.List<ComputerMaintenanceHost.MaintenanceUnit> maintCache;

    @Override
    public ComputerMaintenanceHost.MaintenanceUnit maintenanceUnit(int index) {
        if (!(this.level instanceof ServerLevel server)) {
            return null;
        }
        if (index < 0 || index >= maintenanceUnitCount()) {
            return null;
        }
        long now = server.getGameTime();
        if (this.maintCache == null || this.maintCacheTick != now) {
            this.maintCache = ComputerMaintenanceActions.unitsOf(server, this);
            this.maintCacheTick = now;
        }
        return index < this.maintCache.size() ? this.maintCache.get(index) : null;
    }

    @Override
    public boolean restoreMaintenanceUnit(int index) {
        if (!(this.level instanceof ServerLevel server)) {
            return false;
        }
        boolean ok = ComputerMaintenanceActions.restoreUnit(server, this, index);
        if (ok) {
            this.netState.markDirty();
            this.maintCacheTick = -1L;
            this.maintCache = null;
            setChanged();
        }
        return ok;
    }

    @Override
    public boolean handleMaintenanceButton(Player player, int buttonId) {
        if (!(this.level instanceof ServerLevel server)) {
            return false;
        }
        if (buttonId >= 0 && buttonId < 64) {
            return ComputerMaintenanceActions.maintainUnitFromInventory(server, this, player, buttonId);
        }
        if (buttonId == 64) {
            return ComputerMaintenanceActions.maintainAllFromInventory(server, this, player);
        }
        return false;
    }

    /** 网络模式聊天栏摘要。 */
    public Component networkStatusComponent() {
        if (this.netState.conflict) {
            return Component.translatable("tooltip.unit_operations.computer_terminal.net_conflict");
        }
        if (this.netState.incomplete) {
            return Component.translatable("tooltip.unit_operations.computer_terminal.net_incomplete");
        }
        if (this.netState.status == ComputerNetworkRules.STATUS_MISSING) {
            return Component.translatable("tooltip.unit_operations.computer_terminal.net_missing",
                    missingNames(this.netState.missingMask));
        }
        if (this.netState.status == ComputerNetworkRules.STATUS_ALL_CPU_FAILED) {
            return Component.translatable("tooltip.unit_operations.computer_terminal.net_cpu_failed");
        }
        if (this.netState.status == ComputerNetworkRules.STATUS_NO_POWER) {
            return Component.translatable("tooltip.unit_operations.computer_terminal.net_no_psu",
                    this.netState.energizedPsu, this.netState.psu);
        }
        return Component.translatable("tooltip.unit_operations.computer_terminal.net_summary",
                this.netState.drawW, this.netState.supplyW,
                Math.round(this.netState.speedFactor() * 100),
                this.netState.cpuActive, this.netState.storage, this.netState.psu,
                this.netState.fan, this.netState.tape, this.netState.reader,
                this.netState.clusterSize, this.netState.compConnectors, this.netState.compLinks,
                this.netState.warnUnits, this.netState.redUnits);
    }

    /** 缺项位掩码 → 「计算柜、存储柜…」文本。 */
    static Component missingNames(int mask) {
        java.util.List<Component> parts = new java.util.ArrayList<>();
        if ((mask & ComputerNetworkRules.MISSING_CPU) != 0) {
            parts.add(Component.translatable("tooltip.unit_operations.computer_terminal.cab_cpu"));
        }
        if ((mask & ComputerNetworkRules.MISSING_STORAGE) != 0) {
            parts.add(Component.translatable("tooltip.unit_operations.computer_terminal.cab_storage"));
        }
        if ((mask & ComputerNetworkRules.MISSING_PSU) != 0) {
            parts.add(Component.translatable("tooltip.unit_operations.computer_terminal.cab_psu"));
        }
        if ((mask & ComputerNetworkRules.MISSING_FAN) != 0) {
            parts.add(Component.translatable("tooltip.unit_operations.computer_terminal.cab_fan"));
        }
        if (parts.isEmpty()) {
            return Component.literal("-");
        }
        Component out = parts.get(0);
        for (int i = 1; i < parts.size(); i++) {
            out = out.copy().append(Component.literal("、")).append(parts.get(i));
        }
        return out;
    }

    /** 有效故障码（网络模式优先网络红字；正常时回落引擎故障 缺卡/缺电/过热）。 */
    private int effectiveFaultCode() {
        if (this.netState.networkMode) {
            int net = ResearchUiLayout.networkFaultCode(this.netState.status, this.netState.missingMask);
            if (net != ResearchUiLayout.FAULT_NONE) {
                return net;
            }
        }
        return ResearchUiLayout.faultCodeOf(this.machine.headFault());
    }

    // ── 界面动作（clickMenuButton 转发）─────────────────────────────────────

    /**
     * 终端界面的按钮（{@code clickMenuButton} 转发到这里）。
     *
     * @param buttonId {@code 0..32} 入队节点下标；{@code 64..96} 移出队列（下标 = id − 64）
     * @return 按钮是否被接受（越界 / 未成型 / 移出失败 → false）
     */
    public boolean handleMenuButton(int buttonId) {
        if (!(this.level instanceof ServerLevel server)) {
            return false;
        }
        if (!this.structureFormed && !this.netState.networkMode) {
            return false;
        }
        ResearchSavedData data = ensureWorldState(server);
        if (ResearchUiLayout.isEnqueueButton(buttonId)) {
            if (buttonId >= this.researchNodes.size()) {
                return false;
            }
            String nodeId = this.researchNodes.get(buttonId).id();
            ResearchState.EnqueueResult r = this.machine.enqueue(nodeId);
            switch (r) {
                case OK -> {
                    data.setDirty();
                    return true;
                }
                case MISSING_PREREQ -> setReject(ResearchUiLayout.FAULT_PREREQ);
                case QUEUE_FULL -> setReject(ResearchUiLayout.FAULT_QUEUE_FULL);
                default -> {
                    return false;
                }
            }
            return false;
        }
        if (ResearchUiLayout.isDequeueButton(buttonId)) {
            int idx = buttonId - ResearchUiLayout.BTN_DEQUEUE_BASE;
            if (idx < 0 || idx >= this.researchNodes.size()) {
                return false;
            }
            String nodeId = this.researchNodes.get(idx).id();
            if (this.machine.removeQueued(nodeId)) {
                data.setDirty();
                return true;
            }
            return false;
        }
        return false;
    }

    private void setReject(int code) {
        this.rejectCode = code;
        this.rejectTtl = REJECT_TTL_TICKS;
    }

    /** 界面 / 菜单还该不该开着。 */
    public boolean stillValid(Player player) {
        if (this.level == null || this.isRemoved()) {
            return false;
        }
        if (this.level.getBlockEntity(this.worldPosition) != this) {
            return false;
        }
        return player.distanceToSqr(this.worldPosition.getX() + 0.5,
                this.worldPosition.getY() + 0.5, this.worldPosition.getZ() + 0.5) <= 64.0;
    }

    /** 拆控制器时把 2 格内部清单吐到世界里。 */
    public void dropContents() {
        if (this.level == null) {
            return;
        }
        for (int slot = 0; slot < 2; slot++) {
            ItemStack stack = this.items.getStackInSlot(slot);
            if (!stack.isEmpty()) {
                Containers.dropItemStack(this.level, this.worldPosition.getX() + 0.5,
                        this.worldPosition.getY() + 0.5, this.worldPosition.getZ() + 0.5, stack);
                this.items.setStackInSlot(slot, ItemStack.EMPTY);
            }
        }
    }

    // ── 端口视图（IItemHandler）─────────────────────────────────────────────

    /** 只暴露 0 号（空白卡，只插）或 1 号（废卡，只抽）格的 1 槽视图。 */
    private final class SlotView implements IItemHandler {
        private final boolean input;

        private SlotView(boolean input) {
            this.input = input;
        }

        private int slot() {
            return this.input ? 0 : 1;
        }

        @Override
        public int getSlots() {
            return 1;
        }

        @Override
        public ItemStack getStackInSlot(int slot) {
            return slot == 0 ? items.getStackInSlot(slot()) : ItemStack.EMPTY;
        }

        @Override
        public ItemStack insertItem(int slot, ItemStack stack, boolean simulate) {
            if (!this.input || slot != 0) {
                return stack;
            }
            return items.insertItem(0, stack, simulate);
        }

        @Override
        public ItemStack extractItem(int slot, int amount, boolean simulate) {
            if (this.input || slot != 0) {
                return ItemStack.EMPTY;
            }
            return items.extractItem(1, amount, simulate);
        }

        @Override
        public int getSlotLimit(int slot) {
            return 64;
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return this.input && slot == 0 && items.isItemValid(0, stack);
        }
    }

    // ── FE 视图（IEnergyStorage：只进不出，上限随电源柜列数）───────────────

    private final class TerminalEnergyView implements IEnergyStorage {
        @Override
        public int receiveEnergy(int toReceive, boolean simulate) {
            if (toReceive <= 0) {
                return 0;
            }
            double room = Math.max(0.0, machine.feCapacity() - machine.fe());
            int accepted = (int) Math.floor(Math.min(toReceive, room));
            if (!simulate && accepted > 0) {
                machine.receiveFe(accepted);
                setChanged();
            }
            return Math.max(0, accepted);
        }

        @Override
        public int extractEnergy(int toExtract, boolean simulate) {
            return 0;   // 只进不出
        }

        @Override
        public int getEnergyStored() {
            return (int) Math.floor(Math.min(Integer.MAX_VALUE, machine.fe()));
        }

        @Override
        public int getMaxEnergyStored() {
            return (int) Math.min(Integer.MAX_VALUE, machine.feCapacity());
        }

        @Override
        public boolean canExtract() {
            return false;
        }

        @Override
        public boolean canReceive() {
            return true;
        }
    }

    // ── ContainerData（DATA_COUNT 个 int）───────────────────────────────────

    @Override
    public int getCount() {
        return ResearchUiLayout.DATA_COUNT;
    }

    @Override
    public int get(int index) {
        if (index < 0 || index >= ResearchUiLayout.DATA_COUNT) {
            return 0;
        }
        if (this.level != null && !this.level.isClientSide) {
            return getServerValue(index);
        }
        return this.clientData[index];
    }

    @Override
    public void set(int index, int value) {
        if (index >= 0 && index < ResearchUiLayout.DATA_COUNT) {
            this.clientData[index] = value;
        }
    }

    private int getServerValue(int index) {
        ResearchState state = this.machine.state();
        return switch (index) {
            case ResearchUiLayout.D_DONE_MASK -> ResearchUiLayout.doneMaskLow(doneMask(state));
            case ResearchUiLayout.D_CARDS -> this.items.getStackInSlot(0).getCount();
            case ResearchUiLayout.D_SPENT -> this.items.getStackInSlot(1).getCount();
            case ResearchUiLayout.D_FE -> (int) Math.floor(Math.min(Integer.MAX_VALUE, this.machine.fe()));
            case ResearchUiLayout.D_TEMP -> ResearchUiLayout.encodeTemp(this.machine.temp());
            case ResearchUiLayout.D_LOAD -> (int) Math.round(this.machine.load());
            case ResearchUiLayout.D_FAULT -> effectiveFaultCode();
            case ResearchUiLayout.D_PHASE -> phaseCode();
            case ResearchUiLayout.D_ACTIVE -> activeNodeIndex(state);
            case ResearchUiLayout.D_PROGRESS -> ResearchUiLayout.encodeProgress(this.machine.headProgress());
            case ResearchUiLayout.D_QUEUE_SIZE -> state.queueSize();
            case ResearchUiLayout.D_QUEUE_1 -> queuedIndexSlot(state, 1);
            case ResearchUiLayout.D_QUEUE_2 -> queuedIndexSlot(state, 2);
            case ResearchUiLayout.D_QUEUE_3 -> queuedIndexSlot(state, 3);
            case ResearchUiLayout.D_REJECT -> this.rejectCode;
            case ResearchUiLayout.D_CPU_COLS -> this.netState.networkMode
                    ? this.netState.cpuActive
                    : ComputerMaintenance.effectiveCpu(TransistorComputerLayout.HOST_CPU,
                    this.oldCpuDurability, ComputerTerminalTier.T2.oldCpuColsPerUnit());
            case ResearchUiLayout.D_STORAGE_COLS -> this.netState.networkMode
                    ? this.netState.storage : TransistorComputerLayout.HOST_STORAGE;
            case ResearchUiLayout.D_PSU_COLS -> this.netState.networkMode
                    ? this.netState.psu : TransistorComputerLayout.HOST_PSU;
            case ResearchUiLayout.D_FAN_COLS -> this.netState.networkMode
                    ? this.netState.fan : TransistorComputerLayout.HOST_FANS;
            case ResearchUiLayout.D_NET_MODE -> this.netState.networkMode ? 1 : 0;
            case ResearchUiLayout.D_CPU_COUNT -> this.netState.networkMode
                    ? this.netState.cpuActive
                    : ComputerMaintenance.effectiveCpu(TransistorComputerLayout.HOST_CPU,
                    this.oldCpuDurability, ComputerTerminalTier.T2.oldCpuColsPerUnit());
            case ResearchUiLayout.D_STORAGE_COUNT -> this.netState.networkMode
                    ? this.netState.storage : TransistorComputerLayout.HOST_STORAGE;
            case ResearchUiLayout.D_PSU_COUNT -> this.netState.networkMode
                    ? this.netState.psu : TransistorComputerLayout.HOST_PSU;
            case ResearchUiLayout.D_FAN_COUNT -> this.netState.networkMode
                    ? this.netState.fan : TransistorComputerLayout.HOST_FANS;
            case ResearchUiLayout.D_TAPE_COUNT -> this.netState.networkMode
                    ? this.netState.tape : TransistorComputerLayout.HOST_TAPE;
            case ResearchUiLayout.D_READER_COUNT -> this.netState.networkMode
                    ? this.netState.reader : 0;
            case ResearchUiLayout.D_SUPPLY_W -> this.netState.supplyW;
            case ResearchUiLayout.D_DRAW_W -> this.netState.drawW;
            case ResearchUiLayout.D_POWER_RATIO_PCT -> (int) Math.round(this.netState.powerRatio * 100.0);
            case ResearchUiLayout.D_ENERGIZED_PSU -> this.netState.energizedPsu;
            case ResearchUiLayout.D_CLUSTER_SIZE -> this.netState.clusterSize;
            case ResearchUiLayout.D_COMP_CABINETS -> this.netState.compCabinets;
            case ResearchUiLayout.D_COMP_CONNECTORS -> this.netState.compConnectors;
            case ResearchUiLayout.D_COMP_LINKS -> this.netState.compLinks;
            case ResearchUiLayout.D_COMP_TERMINALS -> this.netState.terminalsInComp;
            case ResearchUiLayout.D_MISSING_MASK -> this.netState.networkMode ? this.netState.missingMask : 0;
            case ResearchUiLayout.D_NET_STATUS -> this.netState.networkMode ? this.netState.status : 0;
            case ResearchUiLayout.D_WARN_UNITS -> this.netState.networkMode
                    ? this.netState.warnUnits : ComputerMaintenance.warnCount(this.oldCpuDurability);
            case ResearchUiLayout.D_RED_UNITS -> this.netState.networkMode
                    ? this.netState.redUnits : ComputerMaintenance.redCount(this.oldCpuDurability);
            case ResearchUiLayout.D_EXT_INPUT_FE -> (int) Math.round(this.netState.inputFePerSec);
            case ResearchUiLayout.D_SPEED_X100 -> (int) Math.round(this.machine.speedMultiplier()
                    * (this.netState.networkMode
                    ? this.netState.speedFactor()
                    : ComputerMaintenance.warnSpeedFactor(this.oldCpuDurability)) * 100.0);
            case ResearchUiLayout.D_UNIT_COUNT -> this.netState.networkMode
                    ? this.netState.cpuPositions.size() : this.oldCpuDurability.length;
            case ResearchUiLayout.D_NET_INCOMPLETE -> this.netState.networkMode && this.netState.incomplete ? 1 : 0;
            case ResearchUiLayout.D_HOST_TIER -> ComputerTerminalTier.KIND_TRANSISTOR;
            case ResearchUiLayout.D_QUEUE_4 -> queuedIndexSlot(state, 4);
            case ResearchUiLayout.D_QUEUE_5 -> queuedIndexSlot(state, 5);
            case ResearchUiLayout.D_QUEUE_6 -> queuedIndexSlot(state, 6);
            case ResearchUiLayout.D_QUEUE_7 -> queuedIndexSlot(state, 7);
            case ResearchUiLayout.D_QUEUE_8 -> queuedIndexSlot(state, 8);
            case ResearchUiLayout.D_QUEUE_9 -> queuedIndexSlot(state, 9);
            case ResearchUiLayout.D_QUEUE_10 -> queuedIndexSlot(state, 10);
            case ResearchUiLayout.D_QUEUE_11 -> queuedIndexSlot(state, 11);
            case ResearchUiLayout.D_QUEUE_12 -> queuedIndexSlot(state, 12);
            case ResearchUiLayout.D_QUEUE_13 -> queuedIndexSlot(state, 13);
            case ResearchUiLayout.D_QUEUE_14 -> queuedIndexSlot(state, 14);
            case ResearchUiLayout.D_QUEUE_15 -> queuedIndexSlot(state, 15);
            case ResearchUiLayout.D_QUEUE_16 -> queuedIndexSlot(state, 16);
            case ResearchUiLayout.D_QUEUE_17 -> queuedIndexSlot(state, 17);
            case ResearchUiLayout.D_QUEUE_18 -> queuedIndexSlot(state, 18);
            case ResearchUiLayout.D_QUEUE_19 -> queuedIndexSlot(state, 19);
            case ResearchUiLayout.D_DONE_MASK_HI -> ResearchUiLayout.doneMaskMid(doneMask(state));
            case ResearchUiLayout.D_DONE_MASK_TOP -> ResearchUiLayout.doneMaskTop(doneMask(state));
            case ResearchUiLayout.D_DONE_MASK_TOP2 -> ResearchUiLayout.doneMaskTop2(doneMask(state));
            default -> 0;
        };
    }

    /** 33 节点完成掩码（long；同步经 3 段 16 位，见 {@link ResearchUiLayout#D_DONE_MASK}）。 */
    private long doneMask(ResearchState state) {
        long mask = 0L;
        for (int i = 0; i < this.researchNodes.size(); i++) {
            if (state.isDone(this.researchNodes.get(i).id())) {
                mask = ResearchUiLayout.markDone(mask, i);
            }
        }
        return mask;
    }

    private int phaseCode() {
        ResearchState.Phase p = this.machine.headPhase();
        if (p == null) {
            return ResearchUiLayout.PHASE_IDLE;
        }
        return switch (p) {
            case RUNNING -> ResearchUiLayout.PHASE_RUNNING;
            case PAUSED -> ResearchUiLayout.PHASE_PAUSED;
            default -> ResearchUiLayout.PHASE_IDLE;
        };
    }

    private int activeNodeIndex(ResearchState state) {
        ResearchState.Task head = state.head();
        if (head == null) {
            return -1;
        }
        return researchIndexOf(head.nodeId());
    }

    private int queuedIndexSlot(ResearchState state, int queueIndex) {
        if (queueIndex < 0 || queueIndex >= state.queueSize()) {
            return 0;
        }
        return ResearchUiLayout.encodeSlot(researchIndexOf(state.queue().get(queueIndex).nodeId()));
    }

    // ── 客户端同步（getUpdateTag / Packet）──────────────────────────────────

    private void syncNow(ServerLevel server, int signature) {
        this.lastSyncSignature = signature;
        this.syncBaseline = true;
        setChanged();
        server.sendBlockUpdated(this.worldPosition, getBlockState(), getBlockState(), Block.UPDATE_ALL);
    }

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
        tag.putBoolean(KEY_FORMED, this.structureFormed);
        tag.putBoolean(KEY_VALIDATED, this.structureValidated);
        tag.putIntArray(KEY_MISMATCH, this.mismatch);
        int[] snapshot = new int[ResearchUiLayout.DATA_COUNT];
        if (this.level != null && !this.level.isClientSide) {
            for (int i = 0; i < snapshot.length; i++) {
                snapshot[i] = getServerValue(i);
            }
        }
        tag.putIntArray(KEY_DATA, snapshot);
        return tag;
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    // ── 状态文案 / 护目镜 ───────────────────────────────────────────────────

    /** 结构 / 运转状态文案（空手右键 / 潜行 / 护目镜共用；键走 lang）。 */
    public Component statusComponent() {
        if (this.netState.networkMode) {
            return networkStatusComponent();
        }
        if (!this.structureValidated) {
            return Component.translatable("tooltip.unit_operations.transistor_computer.pending");
        }
        if (this.structureFormed) {
            return Component.translatable("tooltip.unit_operations.transistor_computer.formed",
                    TransistorComputerLayout.HOST_CPU, TransistorComputerLayout.HOST_STORAGE,
                    TransistorComputerLayout.HOST_PSU, TransistorComputerLayout.HOST_FANS);
        }
        return Component.translatable("tooltip.unit_operations.transistor_computer.missing",
                this.mismatch.length);
    }

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        tooltip.add(Component.translatable("block.unit_operations.transistor_computer_terminal"));
        if (get(ResearchUiLayout.D_NET_MODE) == 1) {
            appendNetworkGoggle(tooltip);
            return true;
        }
        tooltip.add(statusComponent());
        if (!this.structureFormed) {
            return true;
        }
        int fe = get(ResearchUiLayout.D_FE);
        int feCap = (int) Math.min(Integer.MAX_VALUE, this.machine.feCapacity());
        tooltip.add(Component.translatable("tooltip.unit_operations.transistor_computer.energy", fe, feCap));
        tooltip.add(Component.translatable("tooltip.unit_operations.transistor_computer.thermal",
                Math.round(ResearchUiLayout.decodeTemp(get(ResearchUiLayout.D_TEMP))),
                this.machine.heatCapacity()));
        int active = get(ResearchUiLayout.D_ACTIVE);
        if (active >= 0 && active < this.researchNodes.size()) {
            tooltip.add(Component.translatable("tooltip.unit_operations.transistor_computer.active",
                    ResearchText.title(this.researchNodes.get(active)), get(ResearchUiLayout.D_PROGRESS) / 10));
        } else {
            tooltip.add(Component.translatable("tooltip.unit_operations.transistor_computer.idle"));
        }
        tooltip.add(Component.translatable("tooltip.unit_operations.transistor_computer.queue",
                get(ResearchUiLayout.D_QUEUE_SIZE), this.machine.queueSlots()));
        if (TransistorComputerLayout.HOST_TAPE > 0) {
            tooltip.add(Component.translatable("tooltip.unit_operations.transistor_computer.tape",
                    TransistorComputerLayout.HOST_TAPE, String.format(java.util.Locale.ROOT, "%.2f",
                            ResearchTuning.tapeSpeedMultiplier(TransistorComputerLayout.HOST_TAPE))));
        }
        int fault = get(ResearchUiLayout.D_FAULT);
        if (fault != ResearchUiLayout.FAULT_NONE) {
            tooltip.add(Component.translatable("tooltip.unit_operations.transistor_computer.fault."
                    + faultKey(fault)));
        }
        int unitCount = get(ResearchUiLayout.D_UNIT_COUNT);
        if (unitCount > 0) {
            tooltip.add(Component.translatable("tooltip.unit_operations.computer_terminal.net_maintenance",
                    get(ResearchUiLayout.D_WARN_UNITS), get(ResearchUiLayout.D_RED_UNITS), unitCount));
        }
        return true;
    }

    /** 护目镜：网络模式摘要（读客户端同步数据槽，服务端 / 客户端同口径）。 */
    private void appendNetworkGoggle(List<Component> tooltip) {
        int status = get(ResearchUiLayout.D_NET_STATUS);
        if (status != 0) {
            int code = ResearchUiLayout.networkFaultCode(status, get(ResearchUiLayout.D_MISSING_MASK));
            tooltip.add(Component.translatable("tooltip.unit_operations.computer_terminal.net_status."
                    + (code == ResearchUiLayout.FAULT_NET_CONFLICT ? "conflict"
                    : code == ResearchUiLayout.FAULT_NET_UNLOADED ? "incomplete"
                    : code == ResearchUiLayout.FAULT_NO_PSU ? "no_psu"
                    : code == ResearchUiLayout.FAULT_CPU_FAILED ? "cpu_failed" : "missing")));
        }
        tooltip.add(Component.translatable("tooltip.unit_operations.computer_terminal.net_power",
                get(ResearchUiLayout.D_DRAW_W), get(ResearchUiLayout.D_SUPPLY_W),
                get(ResearchUiLayout.D_POWER_RATIO_PCT)));
        tooltip.add(Component.translatable("tooltip.unit_operations.computer_terminal.net_counts",
                get(ResearchUiLayout.D_CPU_COUNT), get(ResearchUiLayout.D_STORAGE_COUNT),
                get(ResearchUiLayout.D_PSU_COUNT), get(ResearchUiLayout.D_FAN_COUNT),
                get(ResearchUiLayout.D_TAPE_COUNT), get(ResearchUiLayout.D_READER_COUNT)));
        tooltip.add(Component.translatable("tooltip.unit_operations.computer_terminal.net_wiring",
                get(ResearchUiLayout.D_CLUSTER_SIZE), get(ResearchUiLayout.D_COMP_CABINETS),
                get(ResearchUiLayout.D_COMP_CONNECTORS), get(ResearchUiLayout.D_COMP_LINKS),
                get(ResearchUiLayout.D_COMP_TERMINALS)));
        tooltip.add(Component.translatable("tooltip.unit_operations.computer_terminal.net_psu",
                get(ResearchUiLayout.D_ENERGIZED_PSU), get(ResearchUiLayout.D_PSU_COUNT),
                get(ResearchUiLayout.D_SUPPLY_W), get(ResearchUiLayout.D_EXT_INPUT_FE)));
        tooltip.add(Component.translatable("tooltip.unit_operations.computer_terminal.net_maintenance",
                get(ResearchUiLayout.D_WARN_UNITS), get(ResearchUiLayout.D_RED_UNITS),
                get(ResearchUiLayout.D_UNIT_COUNT)));
        tooltip.add(Component.translatable("tooltip.unit_operations.transistor_computer.thermal",
                Math.round(ResearchUiLayout.decodeTemp(get(ResearchUiLayout.D_TEMP))),
                this.machine.heatCapacity()));
        int active = get(ResearchUiLayout.D_ACTIVE);
        if (active >= 0 && active < this.researchNodes.size()) {
            tooltip.add(Component.translatable("tooltip.unit_operations.transistor_computer.active",
                    ResearchText.title(this.researchNodes.get(active)), get(ResearchUiLayout.D_PROGRESS) / 10));
        } else {
            tooltip.add(Component.translatable("tooltip.unit_operations.transistor_computer.idle"));
        }
        tooltip.add(Component.translatable("tooltip.unit_operations.transistor_computer.queue",
                get(ResearchUiLayout.D_QUEUE_SIZE), this.machine.queueSlots()));
        int fault = get(ResearchUiLayout.D_FAULT);
        if (fault != ResearchUiLayout.FAULT_NONE) {
            tooltip.add(Component.translatable("tooltip.unit_operations.transistor_computer.fault."
                    + faultKey(fault)));
        }
    }

    private static String faultKey(int code) {
        return switch (code) {
            case ResearchUiLayout.FAULT_NO_CARD -> "no_card";
            case ResearchUiLayout.FAULT_NO_POWER -> "no_power";
            case ResearchUiLayout.FAULT_OVERHEAT -> "overheat";
            case ResearchUiLayout.FAULT_NET_CONFLICT -> "net_conflict";
            case ResearchUiLayout.FAULT_NET_UNLOADED -> "net_unloaded";
            case ResearchUiLayout.FAULT_NO_PSU -> "no_psu";
            case ResearchUiLayout.FAULT_MISSING_CABINET -> "missing_cabinet";
            case ResearchUiLayout.FAULT_CPU_FAILED -> "cpu_failed";
            default -> "none";
        };
    }

    // ── 存档 ────────────────────────────────────────────────────────────────

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.put(KEY_ITEMS, this.items.serializeNBT(registries));
        tag.putDouble(KEY_FE, this.machine.fe());
        tag.putDouble(KEY_TEMP, this.machine.temp());
        tag.putDouble(KEY_LOAD, this.machine.load());
        tag.putBoolean(KEY_FORMED, this.structureFormed);
        tag.putBoolean(KEY_VALIDATED, this.structureValidated);
        tag.putIntArray(KEY_MISMATCH, this.mismatch);
        if (this.oldCpuDurability != null) {
            int[] enc = new int[this.oldCpuDurability.length];
            for (int i = 0; i < enc.length; i++) {
                enc[i] = Math.round(this.oldCpuDurability[i] * 100.0F);
            }
            tag.putIntArray(KEY_OLD_CPU_DURABILITY, enc);
        }
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (tag.contains(KEY_ITEMS)) {
            this.items.deserializeNBT(registries, tag.getCompound(KEY_ITEMS));
        }
        if (tag.contains(KEY_FE) || tag.contains(KEY_TEMP) || tag.contains(KEY_LOAD)) {
            double fe = tag.getDouble(KEY_FE);
            double temp = tag.contains(KEY_TEMP) ? tag.getDouble(KEY_TEMP) : 40.0;
            double load = tag.contains(KEY_LOAD) ? tag.getDouble(KEY_LOAD) : 8.0;
            this.machine.restoreBuffers(this.items.getStackInSlot(0).getCount(),
                    this.items.getStackInSlot(1).getCount(), 0, fe, temp, load);
        }
        // 固定主机规格（取消扩展机柜；旧存档里的 *Cols 键一律不读）
        this.machine.configureForHost(TransistorComputerLayout.HOST_CPU,
                TransistorComputerLayout.HOST_STORAGE, TransistorComputerLayout.HOST_PSU,
                TransistorComputerLayout.HOST_FANS, TransistorComputerLayout.HOST_TAPE, false);
        if (tag.contains(KEY_FORMED)) {
            this.structureFormed = tag.getBoolean(KEY_FORMED);
        }
        if (tag.contains(KEY_VALIDATED)) {
            this.structureValidated = tag.getBoolean(KEY_VALIDATED);
        }
        if (tag.contains(KEY_MISMATCH)) {
            this.mismatch = tag.getIntArray(KEY_MISMATCH);
        }
        if (tag.contains(KEY_OLD_CPU_DURABILITY)) {
            int[] arr = tag.getIntArray(KEY_OLD_CPU_DURABILITY);
            float[] fixed = ComputerMaintenance.full(ComputerTerminalTier.T2.oldCpuUnits());
            for (int i = 0; i < fixed.length && i < arr.length; i++) {
                fixed[i] = Math.max(0.0F, Math.min(ComputerMaintenance.MAX_DURABILITY,
                        arr[i] / 100.0F));
            }
            this.oldCpuDurability = fixed;
        }
        if (tag.contains(KEY_DATA)) {
            int[] data = tag.getIntArray(KEY_DATA);
            for (int i = 0; i < ResearchUiLayout.DATA_COUNT && i < data.length; i++) {
                this.clientData[i] = data[i];
            }
        }
        // 载入后必须重验：结构可能已被改过 / 载入时存档态不可信
        this.validateQueued = true;
    }

    /** 方块被移除时让菜单自动关（stillValid 已查 removed）。 */
    @Override
    public void setRemoved() {
        this.networkRegistered = false;
        if (this.level instanceof ServerLevel server) {
            ComputerNetworkManager.unregister(server, this.worldPosition);
        }
        super.setRemoved();
    }

    /** @return 结构是否成型（自测 / 调试）。 */
    public boolean formedForTest() {
        return this.structureFormed;
    }

    /** @return 固定主机列数（自测 / 调试）：{cpu, storage, psu, fans}。 */
    public int[] hostColsForTest() {
        return new int[] {TransistorComputerLayout.HOST_CPU, TransistorComputerLayout.HOST_STORAGE,
                TransistorComputerLayout.HOST_PSU, TransistorComputerLayout.HOST_FANS};
    }

    /** @return 固定磁带列数（自测 / 调试）。 */
    public int tapeColsForTest() {
        return TransistorComputerLayout.HOST_TAPE;
    }

    /** @return 网络快照（自测 / 调试用）。 */
    public TerminalNetworkState networkStateForTest() {
        return this.netState;
    }

    /** @return 引擎实例（自测 / 调试用）。 */
    public ResearchMachine machineForTest() {
        return this.machine;
    }

    /** @return 内部清单（自测 / 调试用）。 */
    public ItemStackHandler itemsForTest() {
        return this.items;
    }

    /** @return 整机包围盒（32×5×15，相对控制器 (15,1,14)；无扩展槽位；调试用）。 */
    public AABB structureBounds() {
        return new AABB(
                this.worldPosition.getX() - TransistorComputerLayout.CONTROLLER_X,
                this.worldPosition.getY() - TransistorComputerLayout.CONTROLLER_Y,
                this.worldPosition.getZ() - TransistorComputerLayout.CONTROLLER_Z,
                this.worldPosition.getX() - TransistorComputerLayout.CONTROLLER_X + TransistorComputerLayout.SIZE_X,
                this.worldPosition.getY() - TransistorComputerLayout.CONTROLLER_Y + TransistorComputerLayout.SIZE_Y,
                this.worldPosition.getZ() - TransistorComputerLayout.CONTROLLER_Z + TransistorComputerLayout.SIZE_Z);
    }
}
