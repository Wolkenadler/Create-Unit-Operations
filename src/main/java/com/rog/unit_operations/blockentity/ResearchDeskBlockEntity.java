/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.bootstrap.ComputerMaintenanceActions;
import com.rog.unit_operations.bootstrap.ModTransistorBlocks;
import com.rog.unit_operations.bootstrap.ModResearchDesk;
import com.rog.unit_operations.client.ResearchUiLayout;
import com.rog.unit_operations.network.ResearchSync;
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
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

import javax.annotation.Nullable;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

/**
 * <b>木质研究桌 BE（{@code research_desk}）</b> —— 前期单方块研究终端。
 *
 * <h2>口径（2026-12-28 拍板）</h2>
 * <ul>
 *   <li>全树 43 个可研节点可研；速度 ×0.50（CPU 0 列 + 无磁带）；队列 1 槽；</li>
 *   <li>免 FE、免过热（{@link ResearchMachine#configureForDesk()} 跳过供电 / 过热 / 温度平滑）；</li>
 *   <li>空白卡直接扣「使用这张桌子的玩家」背包，完成时把等量废卡塞回其背包（满了掉在桌旁）；</li>
 *   <li>停机条件只剩缺卡（缺卡时冻结、保留队列与进度）；</li>
 *   <li>共用世界 {@link ResearchSavedData}（done + queue）；驱动租约走
 *       {@link ComputerNetworkManager#isDriver(ServerLevel, ResearchTerminalHost)} ——
 *       计算终端（晶体管 / 小型机）优先，没有就绪终端时才由研究桌驱动，桌 + 主机并存不双倍推进；</li>
 *   <li>完成时 {@code setDirty} + 掩码变化广播（JEI 放行）。</li>
 * </ul>
 */
public class ResearchDeskBlockEntity extends BlockEntity
        implements ContainerData, IHaveGoggleInformation, ResearchTerminalHost {

    private static final String KEY_OWNER = "Owner";
    private static final String KEY_DATA = "Data";
    private static final double TICK_SECONDS = 1.0 / 20.0;
    private static final int SYNC_INTERVAL_TICKS = 10;
    private static final int REJECT_TTL_TICKS = 20;

    private final ResearchTree tree;
    private final List<ResearchNode> researchNodes;
    private final Map<String, Integer> researchIndex = new HashMap<>();
    private ResearchMachine machine;

    /** 最近一次使用研究桌的玩家（背包扣卡 / 退废卡对象；持久化 UUID）。 */
    @Nullable
    private UUID ownerId;

    private int rejectCode = ResearchUiLayout.FAULT_NONE;
    private int rejectTtl;
    private final int[] clientData = new int[ResearchUiLayout.DATA_COUNT];
    private int syncCooldown;
    private int lastSyncSignature;
    private boolean syncBaseline;

    public ResearchDeskBlockEntity(BlockPos pos, BlockState state) {
        this(ModResearchDesk.BE.get(), pos, state);
    }

    public ResearchDeskBlockEntity(net.minecraft.world.level.block.entity.BlockEntityType<?> type,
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
    }

    private ResearchMachine newMachine(ResearchState state) {
        ResearchMachine m = new ResearchMachine(this.tree, state);
        m.configureForDesk();
        m.restoreBuffers(0, 0, 0, 0.0, ResearchTuning.TEMP_IDLE, ResearchTuning.LOAD_IDLE);
        m.drainEvents();
        return m;
    }

    /** 对齐世界共享进度：SavedData 被重置命令整体替换过 ⇒ 重建桌面引擎。 */
    private ResearchSavedData ensureWorldState(ServerLevel server) {
        ResearchSavedData data = ResearchSavedData.get(server);
        if (this.machine.state() != data.state()) {
            this.machine = newMachine(data.state());
        }
        return data;
    }

    // ── 只读访问 ────────────────────────────────────────────────────────────

    public ResearchTree tree() {
        return this.tree;
    }

    public List<ResearchNode> researchNodes() {
        return this.researchNodes;
    }

    public int researchIndexOf(String nodeId) {
        Integer i = this.researchIndex.get(nodeId);
        return i == null ? -1 : i;
    }

    @Nullable
    private Player ownerPlayer(ServerLevel server) {
        if (this.ownerId != null) {
            Player p = server.getPlayerByUUID(this.ownerId);
            if (p != null) {
                return p;
            }
        }
        // 没有记录 / 原使用者离线：回落到 16 格内最近的玩家（拆换研究桌、老存档接续仍可扣卡）。
        Player best = null;
        double bestD = 16.0 * 16.0;
        for (Player p : server.players()) {
            if (p.isSpectator()) {
                continue;
            }
            double d = p.distanceToSqr(this.worldPosition.getX() + 0.5,
                    this.worldPosition.getY() + 0.5, this.worldPosition.getZ() + 0.5);
            if (d <= bestD) {
                bestD = d;
                best = p;
            }
        }
        if (best != null && !best.getUUID().equals(this.ownerId)) {
            this.ownerId = best.getUUID();
            setChanged();
        }
        return best;
    }

    private void setOwner(Player player) {
        if (player == null) {
            return;
        }
        if (!player.getUUID().equals(this.ownerId)) {
            this.ownerId = player.getUUID();
            setChanged();
        }
    }

    // ── 服务端 tick ─────────────────────────────────────────────────────────

    /** 是否已向 ComputerNetworkManager 登记（每 tick 不重复上锁登记）。 */
    private boolean networkRegistered;

    public void serverTick() {
        if (!(this.level instanceof ServerLevel server)) {
            return;
        }
        ResearchSavedData data = ensureWorldState(server);
        if (!this.networkRegistered) {
            this.networkRegistered = true;
            ComputerNetworkManager.register(server, this.worldPosition);
        }
        if (this.rejectTtl > 0 && --this.rejectTtl == 0) {
            this.rejectCode = ResearchUiLayout.FAULT_NONE;
        }
        if (ComputerNetworkManager.isDriver(server, this)) {
            tickResearch(server, data);
        }
        if (++this.syncCooldown >= SYNC_INTERVAL_TICKS) {
            this.syncCooldown = 0;
            syncIfChanged(server);
        }
    }

    private void tickResearch(ServerLevel server, ResearchSavedData data) {
        ResearchState state = this.machine.state();
        int doneBefore = state.researchDoneCount();
        int queueBefore = state.queueSize();
        ResearchSyncMask.Bits syncedBefore = ResearchSyncMask.encode(this.tree, state.done());

        Player owner = ownerPlayer(server);
        int invCards = owner == null ? 0 : ComputerMaintenanceActions.countInInventory(
                owner, ModTransistorBlocks.BLANK_PUNCH_CARD.get());
        this.machine.syncBuffers(invCards, 0);
        int cardsBefore = this.machine.cards();
        int spentBefore = this.machine.spent();
        this.machine.tick(TICK_SECONDS);
        int cardsAfter = this.machine.cards();
        int spentAfter = this.machine.spent();

        // 扣玩家背包空白卡（引擎在启动时从 cards 缓冲扣）
        int paid = cardsBefore - cardsAfter;
        if (paid > 0 && owner != null) {
            ComputerMaintenanceActions.consumeFromInventory(
                    owner, ModTransistorBlocks.BLANK_PUNCH_CARD.get(), paid);
        }
        // 完成吐等量废卡 → 塞回玩家背包；满了 / 离线掉在桌旁
        int refund = spentAfter - spentBefore;
        if (refund > 0) {
            if (owner != null) {
                giveItem(server, owner, ModTransistorBlocks.SPENT_PUNCH_CARD.get(), refund);
            } else {
                Block.popResource(server, this.worldPosition,
                        new ItemStack(ModTransistorBlocks.SPENT_PUNCH_CARD.get(), refund));
            }
        }

        boolean stateChanged = state.researchDoneCount() != doneBefore || state.queueSize() != queueBefore;
        if (stateChanged || queueBefore > 0 || state.queueSize() > 0) {
            data.setDirty();
        }
        ResearchSyncMask.Bits syncedNow = ResearchSyncMask.encode(this.tree, state.done());
        if (!syncedNow.equals(syncedBefore)) {
            ResearchSync.broadcast(server.getServer());
        }
        drainMachineEvents();
    }

    /** 逐件放回背包；放不下的掉在桌旁（不静默吞掉）。 */
    private void giveItem(ServerLevel server, Player player, Item item, int count) {
        for (int i = 0; i < count; i++) {
            if (!player.getInventory().add(new ItemStack(item))) {
                Block.popResource(server, this.worldPosition, new ItemStack(item));
            }
        }
    }

    private void drainMachineEvents() {
        List<String> events = this.machine.drainEvents();
        if (events.isEmpty() || !(this.level instanceof ServerLevel server)) {
            return;
        }
        for (String e : events) {
            if (e.startsWith("完成：") || e.startsWith("停机：")) {
                Component msg = Component.literal(e);
                for (var player : server.players()) {
                    if (player.blockPosition().closerThan(this.worldPosition, 32)) {
                        player.displayClientMessage(msg, false);
                    }
                }
            }
        }
    }

    // ── ResearchTerminalHost ────────────────────────────────────────────────

    @Override
    public boolean isDriveReady() {
        return true;
    }

    @Override
    public int hostKind() {
        return 1;
    }

    @Override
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

    /**
     * 界面按钮（带玩家 → 记为本桌的使用者；入队 / 移出走同一份世界队列）。
     * 1 槽队列：已在队列里 / 队列满时照旧拒绝。
     */
    @Override
    public boolean handleMenuButton(Player player, int buttonId) {
        if (!(this.level instanceof ServerLevel server)) {
            return false;
        }
        if (ResearchUiLayout.isEnqueueButton(buttonId) || ResearchUiLayout.isDequeueButton(buttonId)) {
            setOwner(player);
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

    @Override
    public boolean handleMenuButton(int buttonId) {
        return handleMenuButton(null, buttonId);
    }

    private void setReject(int code) {
        this.rejectCode = code;
        this.rejectTtl = REJECT_TTL_TICKS;
    }

    // ── ContainerData ───────────────────────────────────────────────────────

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

    private int ownerCount(Item item) {
        if (!(this.level instanceof ServerLevel server)) {
            return 0;
        }
        Player owner = ownerPlayer(server);
        return owner == null ? 0 : ComputerMaintenanceActions.countInInventory(owner, item);
    }

    private int getServerValue(int index) {
        ResearchState state = this.machine.state();
        return switch (index) {
            case ResearchUiLayout.D_DONE_MASK -> ResearchUiLayout.doneMaskLow(doneMask(state));
            case ResearchUiLayout.D_CARDS -> ownerCount(ModTransistorBlocks.BLANK_PUNCH_CARD.get());
            case ResearchUiLayout.D_SPENT -> ownerCount(ModTransistorBlocks.SPENT_PUNCH_CARD.get());
            case ResearchUiLayout.D_FE -> 0;
            case ResearchUiLayout.D_TEMP -> ResearchUiLayout.encodeTemp(this.machine.temp());
            case ResearchUiLayout.D_LOAD -> (int) Math.round(this.machine.load());
            case ResearchUiLayout.D_FAULT -> effectiveFaultCode();
            case ResearchUiLayout.D_PHASE -> phaseCode();
            case ResearchUiLayout.D_ACTIVE -> activeNodeIndex(state);
            case ResearchUiLayout.D_PROGRESS -> ResearchUiLayout.encodeProgress(this.machine.headProgress());
            case ResearchUiLayout.D_QUEUE_SIZE -> state.queueSize();
            case ResearchUiLayout.D_QUEUE_1 -> queuedIndexSlot(state, 1);
            case ResearchUiLayout.D_QUEUE_2, ResearchUiLayout.D_QUEUE_3,
                 ResearchUiLayout.D_QUEUE_4, ResearchUiLayout.D_QUEUE_5,
                 ResearchUiLayout.D_QUEUE_6, ResearchUiLayout.D_QUEUE_7,
                 ResearchUiLayout.D_QUEUE_8, ResearchUiLayout.D_QUEUE_9,
                 ResearchUiLayout.D_QUEUE_10, ResearchUiLayout.D_QUEUE_11,
                 ResearchUiLayout.D_QUEUE_12, ResearchUiLayout.D_QUEUE_13,
                 ResearchUiLayout.D_QUEUE_14, ResearchUiLayout.D_QUEUE_15,
                 ResearchUiLayout.D_QUEUE_16, ResearchUiLayout.D_QUEUE_17,
                 ResearchUiLayout.D_QUEUE_18, ResearchUiLayout.D_QUEUE_19 -> 0;
            case ResearchUiLayout.D_REJECT -> this.rejectCode;
            case ResearchUiLayout.D_CPU_COLS, ResearchUiLayout.D_STORAGE_COLS,
                 ResearchUiLayout.D_PSU_COLS, ResearchUiLayout.D_FAN_COLS,
                 ResearchUiLayout.D_CPU_COUNT, ResearchUiLayout.D_STORAGE_COUNT,
                 ResearchUiLayout.D_PSU_COUNT, ResearchUiLayout.D_FAN_COUNT,
                 ResearchUiLayout.D_TAPE_COUNT, ResearchUiLayout.D_READER_COUNT,
                 ResearchUiLayout.D_SUPPLY_W, ResearchUiLayout.D_DRAW_W,
                 ResearchUiLayout.D_POWER_RATIO_PCT, ResearchUiLayout.D_ENERGIZED_PSU,
                 ResearchUiLayout.D_CLUSTER_SIZE, ResearchUiLayout.D_COMP_CABINETS,
                 ResearchUiLayout.D_COMP_CONNECTORS, ResearchUiLayout.D_COMP_LINKS,
                 ResearchUiLayout.D_COMP_TERMINALS, ResearchUiLayout.D_MISSING_MASK,
                 ResearchUiLayout.D_NET_STATUS, ResearchUiLayout.D_WARN_UNITS,
                 ResearchUiLayout.D_RED_UNITS, ResearchUiLayout.D_EXT_INPUT_FE,
                 ResearchUiLayout.D_UNIT_COUNT,
                 ResearchUiLayout.D_NET_INCOMPLETE, ResearchUiLayout.D_HOST_TIER -> 0;
            case ResearchUiLayout.D_SPEED_X100 -> (int) Math.round(this.machine.speedMultiplier() * 100.0);
            case ResearchUiLayout.D_DONE_MASK_HI -> ResearchUiLayout.doneMaskMid(doneMask(state));
            case ResearchUiLayout.D_DONE_MASK_TOP -> ResearchUiLayout.doneMaskTop(doneMask(state));
            case ResearchUiLayout.D_DONE_MASK_TOP2 -> ResearchUiLayout.doneMaskTop2(doneMask(state));
            case ResearchUiLayout.D_DONE_MASK_TOP3 -> ResearchUiLayout.doneMaskTop3(doneMask(state));
            default -> 0;
        };
    }

    private ResearchUiLayout.DoneMask doneMask(ResearchState state) {
        ResearchUiLayout.DoneMask mask = ResearchUiLayout.DoneMask.EMPTY;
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

    private int effectiveFaultCode() {
        return ResearchUiLayout.faultCodeOf(this.machine.headFault());
    }

    // ── 客户端同步（菜单数据槽 + 护目镜 update tag）────────────────────────

    private int clientSyncSignature() {
        int h = 0;
        for (int i = 0; i < ResearchUiLayout.DATA_COUNT; i++) {
            h = 31 * h + getServerValue(i);
        }
        return h;
    }

    private void syncIfChanged(ServerLevel server) {
        int sig = clientSyncSignature();
        if (this.syncBaseline && sig == this.lastSyncSignature) {
            return;
        }
        this.lastSyncSignature = sig;
        this.syncBaseline = true;
        setChanged();
        server.sendBlockUpdated(this.worldPosition, getBlockState(), getBlockState(), Block.UPDATE_ALL);
    }

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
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

    private static String fmt2(double v) {
        return String.format(Locale.ROOT, "%.2f", v);
    }

    /** 空手右键 / 潜行右键 / 扳手右键共用的聊天栏状态。 */
    public Component statusComponent() {
        ResearchState state = this.machine.state();
        ResearchState.Task head = state.head();
        int done = state.researchDoneCount();
        if (head == null || !this.tree.hasNode(head.nodeId())) {
            return Component.translatable("tooltip.unit_operations.research_desk.status_idle",
                    done, fmt2(ResearchTuning.DESK_SPEED));
        }
        ResearchNode node = this.tree.node(head.nodeId());
        int pct = (int) Math.round(head.progress() * 100.0);
        String fault = head.fault();
        if (!fault.isEmpty()) {
            String faultKey = switch (fault) {
                case ResearchMachine.FAULT_NO_CARD -> "no_card";
                case ResearchMachine.FAULT_NO_POWER -> "no_power";
                case ResearchMachine.FAULT_OVERHEAT -> "overheat";
                default -> "none";
            };
            return Component.translatable("tooltip.unit_operations.research_desk.status_paused",
                    Component.translatable("gui.unit_operations.research_terminal.fault." + faultKey),
                    ResearchText.title(node), pct, done);
        }
        return Component.translatable("tooltip.unit_operations.research_desk.status_doing",
                ResearchText.title(node), pct, done, state.queueSize(), ResearchTuning.DESK_QUEUE_SLOTS);
    }

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        tooltip.add(Component.translatable("block.unit_operations.research_desk"));
        tooltip.add(Component.translatable("tooltip.unit_operations.research_desk.goggle.mode"));
        tooltip.add(Component.translatable("tooltip.unit_operations.research_desk.goggle.speed",
                fmt2(ResearchTuning.DESK_SPEED)));
        int active = get(ResearchUiLayout.D_ACTIVE);
        if (active >= 0 && active < this.researchNodes.size()) {
            tooltip.add(Component.translatable("tooltip.unit_operations.research_desk.goggle.active",
                    ResearchText.title(this.researchNodes.get(active)),
                    get(ResearchUiLayout.D_PROGRESS) / 10));
        } else {
            tooltip.add(Component.translatable("tooltip.unit_operations.research_desk.goggle.idle"));
        }
        tooltip.add(Component.translatable("tooltip.unit_operations.research_desk.goggle.queue",
                get(ResearchUiLayout.D_QUEUE_SIZE), ResearchTuning.DESK_QUEUE_SLOTS));
        tooltip.add(Component.translatable("tooltip.unit_operations.research_desk.goggle.cards",
                get(ResearchUiLayout.D_CARDS), get(ResearchUiLayout.D_SPENT)));
        int fault = get(ResearchUiLayout.D_FAULT);
        if (fault != ResearchUiLayout.FAULT_NONE) {
            String key = switch (fault) {
                case ResearchUiLayout.FAULT_NO_CARD -> "no_card";
                case ResearchUiLayout.FAULT_NO_POWER -> "no_power";
                case ResearchUiLayout.FAULT_OVERHEAT -> "overheat";
                default -> "none";
            };
            tooltip.add(Component.translatable("tooltip.unit_operations.research_desk.goggle.fault",
                    Component.translatable("gui.unit_operations.research_terminal.fault." + key)));
        }
        return true;
    }

    // ── 存档（只存使用者 UUID；进度在世界 ResearchSavedData）────────────────

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        if (this.ownerId != null) {
            tag.putUUID(KEY_OWNER, this.ownerId);
        }
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (tag.hasUUID(KEY_OWNER)) {
            this.ownerId = tag.getUUID(KEY_OWNER);
        }
        if (tag.contains(KEY_DATA)) {
            int[] data = tag.getIntArray(KEY_DATA);
            for (int i = 0; i < ResearchUiLayout.DATA_COUNT && i < data.length; i++) {
                this.clientData[i] = data[i];
            }
        }
    }

    @Override
    public void setRemoved() {
        this.networkRegistered = false;
        if (this.level instanceof ServerLevel server) {
            ComputerNetworkManager.unregister(server, this.worldPosition);
        }
        super.setRemoved();
    }

    /** 引擎实例（自测 / 调试）。 */
    public ResearchMachine machineForTest() {
        return this.machine;
    }
}
