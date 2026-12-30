/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.block.ComputerCabinetBlock;
import com.rog.unit_operations.bootstrap.ModComputerBlocks;
import com.rog.unit_operations.research.ComputerCabinetRole;
import com.rog.unit_operations.research.ComputerMaintenance;
import com.rog.unit_operations.research.ComputerNetworkRules;

import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.items.IItemHandler;

import java.util.List;

/**
 * <b>计算设备新架构 v6 · 6 种单格机柜共用 BE（无 ticker）</b>。
 *
 * <ul>
 *   <li><b>角色</b>：由所在方块（{@link ComputerCabinetBlock#role()}）决定；</li>
 *   <li><b>计算柜（CPU）</b>：独立寿命 0..100（{@link ComputerMaintenance}），存 NBT；
 *       方块态 {@code light}（0 绿 / 1 黄 / 2 红）由终端驱动同步客户端；</li>
 *   <li><b>电源柜（PSU）</b>：只注册<b>只进不出</b>的 FE 能力（外部 FE 入库）；
 *       近 5 秒（100 tick）有外部 FE 入库才算「已接电」（600 W/台）；无 FE 容量上限语义
 *       （内部缓冲只为接住外部 FE，不当作旧版 FE 上限）；</li>
 *   <li><b>读卡柜（READER）</b>：只注册物品输入/输出视图 —— 由终端 BE 的 2 格内部清单
 *       （0 空白卡只进 / 1 废卡只出）代理；未接入终端时能力返回 null；</li>
 *   <li>终端 / 其它 5 种柜机 / 接线柱：零能力。</li>
 * </ul>
 */
public class ComputerCabinetBlockEntity extends BlockEntity implements IHaveGoggleInformation {

    private static final String KEY_DURABILITY = "Durability";
    private static final String KEY_FE = "Fe";
    private static final String KEY_LAST_INPUT = "LastInput";

    /** PSU 内部 FE 接收缓冲上限（只用于接住外部 FE，不是旧版 FE 上限口径）。 */
    public static final int PSU_FE_BUFFER = 1_000_000;

    private final ComputerCabinetRole role;

    // ── 计算柜寿命（只 CPU 角色使用）────────────────────────────────────────
    private float durability = ComputerMaintenance.MAX_DURABILITY;

    // ── 电源柜外部 FE ───────────────────────────────────────────────────────
    private double fe;
    private long lastInputGameTime = -1L;
    private long rateTick = -1L;
    private double rateAccum;
    private double inputFePerSec;

    // ── 归属终端（瞬态；终端每次重算写入，不落盘）──────────────────────────
    private BlockPos ownerTerminal;

    /** 最近一次同步给客户端的 PSU 外部输入功率（护目镜读）。 */
    private double syncedInputRate;
    private long lastPsuSyncTick = -1L;

    private final IEnergyStorage energyView = new PsuEnergyView();
    private final IItemHandler readerView = new ReaderItemView();

    public ComputerCabinetBlockEntity(BlockPos pos, BlockState state) {
        super(ModComputerBlocks.CABINET_BE.get(), pos, state);
        this.role = state.getBlock() instanceof ComputerCabinetBlock cab
                ? cab.role() : ComputerCabinetRole.STORAGE;
    }

    /** 机柜角色。 */
    public ComputerCabinetRole role() {
        return role;
    }

    public boolean isCpu() {
        return role == ComputerCabinetRole.CPU;
    }

    public boolean isPsu() {
        return role == ComputerCabinetRole.PSU;
    }

    public boolean isReader() {
        return role == ComputerCabinetRole.READER;
    }

    // ── 计算柜寿命 / 灯 ─────────────────────────────────────────────────────

    /** 当前寿命（0..100；非 CPU 恒 100）。 */
    public float durability() {
        return isCpu() ? durability : ComputerMaintenance.MAX_DURABILITY;
    }

    /** 当前灯状态（0 绿 / 1 黄 / 2 红；非 CPU 恒绿）。 */
    public int lightState() {
        return isCpu() ? ComputerMaintenance.lightOf(durability) : ComputerMaintenance.LIGHT_GREEN;
    }

    /**
     * 磨损一步（只有终端在研究真正推进时调用）；返回灯是否变色。
     * <p>寿命变化后：标脏；整数百分比变化或灯变化时同步客户端（UPDATE_CLIENTS，不触发邻居级联）。
     */
    public boolean applyWear(float delta) {
        if (!isCpu() || !(delta > 0.0F)) {
            return false;
        }
        int oldInt = (int) Math.floor(durability);
        int oldLight = lightState();
        float next = Math.max(0.0F, Math.min(ComputerMaintenance.MAX_DURABILITY, durability - delta));
        if (next == durability) {
            return false;
        }
        durability = next;
        setChanged();
        int newInt = (int) Math.floor(durability);
        int newLight = lightState();
        if (newLight != oldLight) {
            applyLightState(newLight);
        }
        if (newInt != oldInt || newLight != oldLight) {
            sendUpdate();
        }
        return newLight != oldLight;
    }

    /** 维护：寿命回满；返回灯是否变色。 */
    public boolean restoreFull() {
        if (!isCpu()) {
            return false;
        }
        return setDurability(ComputerMaintenance.MAX_DURABILITY);
    }

    /** 直接设寿命（0..100）。 */
    public boolean setDurability(float value) {
        if (!isCpu()) {
            return false;
        }
        int oldLight = lightState();
        float next = Math.max(0.0F, Math.min(ComputerMaintenance.MAX_DURABILITY, value));
        durability = next;
        setChanged();
        int newLight = lightState();
        if (newLight != oldLight) {
            applyLightState(newLight);
        }
        sendUpdate();
        return newLight != oldLight;
    }

    /** 写方块态 light（UPDATE_CLIENTS：只通知客户端换模型，不触发邻居 updateShape 级联）。 */
    private void applyLightState(int light) {
        if (level == null || level.isClientSide) {
            return;
        }
        BlockState st = getBlockState();
        if (st.getBlock() instanceof ComputerCabinetBlock cab && cab.role() == ComputerCabinetRole.CPU
                && st.hasProperty(ComputerCabinetBlock.LIGHT)
                && st.getValue(ComputerCabinetBlock.LIGHT) != light) {
            level.setBlock(worldPosition, st.setValue(ComputerCabinetBlock.LIGHT, light),
                    Block.UPDATE_CLIENTS);
        }
    }

    private void sendUpdate() {
        if (level != null && !level.isClientSide) {
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
        }
    }

    // ── 归属终端（瞬态）────────────────────────────────────────────────────

    public void setOwnerTerminal(BlockPos pos) {
        BlockPos next = pos == null ? null : pos.immutable();
        boolean changed = (this.ownerTerminal == null) ? next != null
                : !this.ownerTerminal.equals(next);
        this.ownerTerminal = next;
        if (changed) {
            sendUpdate();
        }
    }

    public BlockPos ownerTerminal() {
        return ownerTerminal;
    }

    /** 解析当前归属终端 BE（已加载、网络模式、且确实认领本柜机）；否则 null。 */
    public ResearchTerminalHost owningTerminalHost() {
        if (level == null || ownerTerminal == null) {
            return null;
        }
        if (!(level.getBlockEntity(ownerTerminal) instanceof ResearchTerminalHost host)) {
            return null;
        }
        if (!host.isNetworkMode() || !host.ownsCabinet(worldPosition)) {
            return null;
        }
        return host;
    }

    /** 解析当前归属终端控制器（MultiblockController 视图：卡槽 / FE 口）。 */
    private com.rog.unit_operations.multiblock.MultiblockController owningController() {
        ResearchTerminalHost h = owningTerminalHost();
        return h instanceof com.rog.unit_operations.multiblock.MultiblockController mc ? mc : null;
    }

    // ── 电源柜 FE（只进不出）────────────────────────────────────────────────

    /** 能力视图（只有电源柜注册；其它角色永不暴露）。 */
    public IEnergyStorage energyStorageView() {
        return isPsu() ? energyView : null;
    }

    /** 近 5 秒（100 tick）内有外部 FE 入库 = 已接电。 */
    public boolean isEnergized(long gameTime) {
        return isPsu() && lastInputGameTime >= 0
                && gameTime - lastInputGameTime <= ComputerNetworkRules.PSU_ACTIVE_WINDOW_TICKS;
    }

    /** 外部 FE 输入功率（FE/s，显示用；客户端读同步值）。 */
    public double inputFePerSec(long gameTime) {
        if (level != null && level.isClientSide) {
            return isEnergized(gameTime) ? syncedInputRate : 0.0;
        }
        if (!isEnergized(gameTime)) {
            return 0.0;
        }
        return inputFePerSec;
    }

    public double storedFe() {
        return fe;
    }

    /** 研究能耗从电源柜内部 FE 缓冲抽走（网络模式节点原 FE 成本）；返回实际抽出量。 */
    public double drainFe(double max) {
        if (!isPsu() || !(max > 0.0)) {
            return 0.0;
        }
        double taken = Math.min(max, fe);
        if (taken > 0.0) {
            fe -= taken;
            setChanged();
        }
        return taken;
    }

    private void noteInput(double amount, long gameTime) {
        if (rateTick < 0) {
            rateTick = gameTime;
            rateAccum = 0.0;
        }
        long dt = gameTime - rateTick;
        if (dt > 0) {
            inputFePerSec = rateAccum * 20.0 / dt;
            rateTick = gameTime;
            rateAccum = 0.0;
        }
        rateAccum += amount;
        lastInputGameTime = gameTime;
    }

    private final class PsuEnergyView implements IEnergyStorage {
        @Override
        public int receiveEnergy(int toReceive, boolean simulate) {
            if (!isPsu() || toReceive <= 0) {
                return 0;
            }
            double room = Math.max(0.0, PSU_FE_BUFFER - fe);
            int accepted = (int) Math.floor(Math.min(toReceive, room));
            if (accepted <= 0) {
                return 0;
            }
            if (!simulate) {
                fe += accepted;
                long t = level != null ? level.getGameTime() : 0L;
                noteInput(accepted, t);
                setChanged();
                // 客户端护目镜读数节流同步（每 10 tick 一次）
                if (t - lastPsuSyncTick >= 10) {
                    lastPsuSyncTick = t;
                    sendUpdate();
                }
            }
            return accepted;
        }

        @Override
        public int extractEnergy(int toExtract, boolean simulate) {
            return 0; // 只进不出
        }

        @Override
        public int getEnergyStored() {
            return (int) Math.floor(Math.min(Integer.MAX_VALUE, fe));
        }

        @Override
        public int getMaxEnergyStored() {
            return PSU_FE_BUFFER;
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

    // ── 读卡柜物品视图（代理归属终端的 2 格内部清单）─────────────────────────

    /** 读卡柜能力视图（只有读卡柜且已接入终端时非 null）。 */
    public IItemHandler readerItemView() {
        if (!isReader() || owningController() == null) {
            return null;
        }
        return readerView;
    }

    /**
     * 合并视图：槽 0 = 空白卡（只进），槽 1 = 废卡（只出）；每次都实时解析归属终端，
     * 终端被拆 / 断线后自动失效（插入被拒、抽取为空）。
     */
    private final class ReaderItemView implements IItemHandler {
        private com.rog.unit_operations.multiblock.MultiblockController ctrl() {
            return owningController();
        }

        @Override
        public int getSlots() {
            return 2;
        }

        @Override
        public ItemStack getStackInSlot(int slot) {
            var c = ctrl();
            if (c == null) {
                return ItemStack.EMPTY;
            }
            if (slot == 0) {
                return c.inputItems() == null ? ItemStack.EMPTY : c.inputItems().getStackInSlot(0);
            }
            if (slot == 1) {
                return c.outputItems() == null ? ItemStack.EMPTY : c.outputItems().getStackInSlot(0);
            }
            return ItemStack.EMPTY;
        }

        @Override
        public ItemStack insertItem(int slot, ItemStack stack, boolean simulate) {
            var c = ctrl();
            if (c == null || slot != 0 || c.inputItems() == null) {
                return stack;
            }
            return c.inputItems().insertItem(0, stack, simulate);
        }

        @Override
        public ItemStack extractItem(int slot, int amount, boolean simulate) {
            var c = ctrl();
            if (c == null || slot != 1 || c.outputItems() == null) {
                return ItemStack.EMPTY;
            }
            return c.outputItems().extractItem(0, amount, simulate);
        }

        @Override
        public int getSlotLimit(int slot) {
            return 64;
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            var c = ctrl();
            return c != null && slot == 0 && c.inputItems() != null
                    && c.inputItems().isItemValid(0, stack);
        }
    }

    // ── 护目镜 ─────────────────────────────────────────────────────────────

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        tooltip.add(Component.translatable("block.unit_operations." + role.blockId()));
        tooltip.add(Component.translatable("tooltip.unit_operations.computer_cabinet.role."
                + role.name().toLowerCase(java.util.Locale.ROOT)));
        if (isCpu()) {
            int pct = Math.round(durability);
            int light = lightState();
            tooltip.add(Component.translatable("tooltip.unit_operations.computer_cabinet.durability",
                    pct));
            tooltip.add(Component.translatable("tooltip.unit_operations.computer_cabinet.light."
                    + (light == ComputerMaintenance.LIGHT_RED ? "red"
                    : light == ComputerMaintenance.LIGHT_YELLOW ? "yellow" : "green")));
            if (durability < ComputerMaintenance.MAX_DURABILITY) {
                tooltip.add(Component.translatable(
                        "tooltip.unit_operations.computer_cabinet.needs_repair",
                        ComputerMaintenance.TRANSISTOR_PER_CPU_CABINET));
            }
        } else if (isPsu()) {
            long t = level != null ? level.getGameTime() : 0L;
            boolean on = isEnergized(t);
            tooltip.add(Component.translatable(on
                    ? "tooltip.unit_operations.computer_cabinet.psu_powered"
                    : "tooltip.unit_operations.computer_cabinet.psu_unpowered",
                    String.format(java.util.Locale.ROOT, "%.0f", inputFePerSec(t)),
                    ComputerNetworkRules.PSU_W_PER_CABINET));
        }
        if (isCpu() || isPsu() || isReader()) {
            BlockPos owner = ownerTerminal;
            boolean claimed = owningTerminalHost() != null;
            if (claimed && owner != null) {
                tooltip.add(Component.translatable("tooltip.unit_operations.computer_cabinet.owner",
                        owner.getX(), owner.getY(), owner.getZ()));
            } else {
                tooltip.add(Component.translatable("tooltip.unit_operations.computer_cabinet.unowned"));
            }
        }
        return true;
    }

    // ── 同步 ───────────────────────────────────────────────────────────────

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
        tag.putFloat(KEY_DURABILITY, durability);
        tag.putDouble(KEY_FE, fe);
        tag.putLong("Owner", ownerTerminal == null ? Long.MIN_VALUE : ownerTerminal.asLong());
        long t = level != null ? level.getGameTime() : 0L;
        tag.putDouble("InputRate", isPsu() && isEnergized(t) ? inputFePerSec : 0.0);
        tag.putLong(KEY_LAST_INPUT, lastInputGameTime);
        return tag;
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        if (isCpu()) {
            tag.putFloat(KEY_DURABILITY, durability);
        }
        if (isPsu()) {
            tag.putDouble(KEY_FE, fe);
            tag.putLong(KEY_LAST_INPUT, lastInputGameTime);
        }
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (isCpu() && tag.contains(KEY_DURABILITY)) {
            durability = Math.max(0.0F, Math.min(ComputerMaintenance.MAX_DURABILITY,
                    tag.getFloat(KEY_DURABILITY)));
        }
        if (isPsu()) {
            fe = Math.max(0.0, Math.min(PSU_FE_BUFFER, tag.getDouble(KEY_FE)));
            lastInputGameTime = tag.getLong(KEY_LAST_INPUT);
            if (tag.contains("InputRate")) {
                syncedInputRate = tag.getDouble("InputRate");
            }
        }
        if (tag.contains("Owner")) {
            long packed = tag.getLong("Owner");
            ownerTerminal = packed == Long.MIN_VALUE ? null : BlockPos.of(packed);
        }
    }

    /** 供客户端 / 调试：灯状态 → 显示键后缀。 */
    public static String lightKey(int light) {
        return light == ComputerMaintenance.LIGHT_RED ? "red"
                : light == ComputerMaintenance.LIGHT_YELLOW ? "yellow" : "green";
    }

    /** 是否已加载（工具方法）。 */
    public static boolean isLoaded(Level level, BlockPos pos) {
        return level != null && level.isLoaded(pos);
    }
}
