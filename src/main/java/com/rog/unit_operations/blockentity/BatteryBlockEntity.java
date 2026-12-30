/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import com.rog.unit_operations.block.BatteryBlock;
import com.rog.unit_operations.block.BatteryEnergyStorage;
import com.rog.unit_operations.block.BatteryStructure;
import com.rog.unit_operations.block.BatteryTier;
import com.rog.unit_operations.bootstrap.ModBattery;

import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>储能电池 BE（9 档共用类型 {@code unit_operations:battery}）</b> ——
 * 设计定稿 {@code 预览/储能电池-20261229/设计.md} §1 / §5 / §6（2026-12-29 多方块合并改版）。
 *
 * <h2>🔴 一句话</h2>
 * 每块电池 = 一个本 BE + 一个 {@link BatteryEnergyStorage}（可充可放、满充满放 1:1
 * 无损），6 面交出 {@link #getEnergyStorage()}。<b>合法合并柱体（方形截面 1×1 / 2×2 /
 * 3×3 × 竖向任意高度，同档）共享同一个能量池</b>：controller BE 的 storage 容量 /
 * 速率 = 单块 × 块数（<b>long，不再 int 饱和</b>：T7/T8 5 块起可超过 2.1B），其余块
 * {@code controllerPos} 指向 controller 并交出
 * 同一个 storage 实例；非法形状每块独立 1×1×1。<b>无 ticker、无 GUI</b>；静态外观是
 * blockstate 64 态普通全方块（满立方 16×16×16，单块 / 合并顶面一律平齐、无任何凸起、
 * 无 BER）；结构只由放置 / 破坏 / 邻居变化的事件驱动重算（{@link BatteryStructureManager}）。
 *
 * <h2>🔴 谁是档位真值</h2>
 * 档位由所在方块（{@link BatteryBlock#tier()}）决定，数值全部来自 {@link BatteryTier}。
 * 储能回调 {@link #onStorageChanged()} 负责（只在服务端，controller 上触发）：
 * <ol>
 *   <li>{@code setChanged()}（落盘 + 比较器：{@code BlockEntity.setChanged} 会顺带
 *       {@code level.updateNeighbourForOutputSignal}）；</li>
 *   <li>{@code sendBlockUpdated} 把 stored 同步给客户端（护目镜 / 物品读取一致）；</li>
 *   <li>比较器信号变化时通知全体成员坐标（{@code updateNeighbourForOutputSignal}），
 *       所以贴在结构任意一块上的比较器都按整个池输出 {@code floor(15×stored/capacity)}。</li>
 * </ol>
 *
 * <h2>🔴 拆下带电 / 堆叠守恒（2026-12-29 多方块版）</h2>
 * <ul>
 *   <li>拆一块：{@code getDrops} 调 {@code BatteryStructureManager.takeDropShare(this)}
 *       只计算并记录份额 {@code floor(S / N)}（{@code dropReserved}，不扣池；玩家生存
 *       原版先 onRemove 后 getDrops，爆炸先 getDrops 后移除）；{@code onRemove} 统一从池里
 *       扣一次该份额（剩余 {@code S'}），再按剩余块新形状比例分回各单元；</li>
 *   <li>放一块：{@code setPlacedBy} 读组件灌进本 BE 自己的 storage → 结构管理器求和并
 *       配置池（容量 / 速率 ×N，long 求和 / 溢出 clamp）；</li>
 *   <li>空电 0 不写组件 ⇒ 可堆叠；中键复制 {@code floor(S/N)} 不扣池；</li>
 *   <li>旧存档（无 {@code PoolBlocks} / {@code Controller} / {@code Members}）缺省为
 *       独立单块，{@code onLoad} 重算时若拼成合法柱体会自动求和合并。</li>
 * </ul>
 */
public class BatteryBlockEntity extends BlockEntity implements IHaveGoggleInformation {

    /** NBT 键：本 BE 自身 storage 的存量 FE（long；旧存档为 int，读取时兼容）。 */
    private static final String KEY_ENERGY = "Energy";
    /** NBT 键：合并单元块数 N（controller 池容量 / 速率按 N ×单块；成员缓存一份）。 */
    private static final String KEY_POOL_BLOCKS = "PoolBlocks";
    /** NBT 键：controller 坐标（BlockPos.asLong）；controller 自己 = 自身坐标。 */
    private static final String KEY_CONTROLLER = "Controller";
    /** NBT 键：controller 保存的成员坐标 long 列表（拆块分裂 / 加载重算用）。 */
    private static final String KEY_MEMBERS = "Members";

    /** 本块档位（构造时由方块状态决定，运行期不变）。 */
    private final BatteryTier tier;

    /** 本 BE 自己的储能（controller / 独立块持有存量；成员闲置为 0）。 */
    private final BatteryEnergyStorage storage;

    /** 所属单元 controller 的位置（独立块 / controller = 自身坐标）。 */
    private BlockPos controllerPos;

    /** 所属单元块数 N（controller 上为整池块数；独立块 = 1）。 */
    private int structureSize = 1;

    /** controller 保存的整池成员坐标（含自身；独立块 = [自身]）。 */
    private final List<BlockPos> poolMembers = new ArrayList<>();

    /** 上一次广播给成员比较器的信号（0..15）；只在变化时通知。 */
    private int lastAnalogSignal;

    /**
     * 拆下块「已预留给掉落物品」的份额（FE）：-1 = 尚未预留。
     * <p>🔴 顺序坑：玩家生存拆除时原版先 {@code removeBlock → onRemove}，后
     * {@code playerDestroy → getDrops}；爆炸则先 {@code getDrops} 后移除。所以 getDrops
     * 只读/记录份额不扣池，真正从池里扣一次发生在 {@code onRemove}（见结构管理器）。
     */
    long dropReserved = -1L;

    /**
     * @param pos   方块位置
     * @param state 方块状态（读取 {@link BatteryBlock#tier()}）
     */
    public BatteryBlockEntity(BlockPos pos, BlockState state) {
        super(ModBattery.BATTERY_BE.get(), pos, state);
        this.tier = state.getBlock() instanceof BatteryBlock block
                ? block.tier() : BatteryTier.LEAD_ACID_BATTERY;
        this.storage = new BatteryEnergyStorage(tier);
        this.storage.setOnChanged(this::onStorageChanged);
        this.controllerPos = pos;
        this.poolMembers.add(pos);
    }

    /** @return 本块档位。 */
    public BatteryTier tier() {
        return tier;
    }

    /**
     * 6 面共用的储能实例：合并块返回 controller 的 storage（与 controller 同一实例）；
     * controller 断链时服务端补跑一次结构重算（不排 tick）。
     *
     * @return 本块对外暴露的 FE 储能
     */
    public BatteryEnergyStorage getEnergyStorage() {
        BatteryBlockEntity ctrl = controllerBE();
        if (ctrl != null) {
            return ctrl.storage;
        }
        if (level != null && !level.isClientSide && !BatteryStructureManager.isRunning()) {
            BatteryStructureManager.recomputeAt(level, worldPosition);
            ctrl = controllerBE();
            if (ctrl != null) {
                return ctrl.storage;
            }
        }
        return storage;
    }

    /**
     * 解析所属单元 controller：controllerPos == 自身 → 自己；否则查已加载的
     * controller BE（校验同档 + controller 自指 + 未被移除）。
     *
     * @return controller BE；未加载 / 断链返回 null
     */
    public BatteryBlockEntity controllerBE() {
        if (controllerPos == null || controllerPos.equals(worldPosition)) {
            return this;
        }
        if (level == null) {
            return null;
        }
        BlockEntity be = level.getBlockEntity(controllerPos);
        if (be instanceof BatteryBlockEntity c && c.tier == tier
                && c.controllerPos != null && c.controllerPos.equals(c.worldPosition)) {
            return c;
        }
        return null;
    }

    /** @return 所属单元 controller 坐标。 */
    public BlockPos controllerPos() {
        return controllerPos;
    }

    /** @return 所属单元块数 N（controller 上为整池块数；独立块 = 1）。 */
    public int structureSize() {
        return structureSize;
    }

    /** @return 整池成员坐标列表（controller 上维护；含自身）。 */
    public List<BlockPos> poolMembers() {
        return poolMembers;
    }

    // ── 池读数（任意一块都可读整池）──────────────────────────────────────────

    /** @return 当前存量（FE，long；合并块读整池，可超过 int）。 */
    public long stored() {
        BatteryBlockEntity ctrl = controllerBE();
        return ctrl != null ? ctrl.storage.storedLong() : storage.storedLong();
    }

    /** @return 容量（FE，long；合并块 = 单块容量 × N，不再 int 饱和）。 */
    public long capacity() {
        BatteryBlockEntity ctrl = controllerBE();
        return ctrl != null ? ctrl.storage.capacityLong() : storage.capacityLong();
    }

    /** @return 单元块数（合并块 N；独立块 1）。 */
    public int poolBlocks() {
        BatteryBlockEntity ctrl = controllerBE();
        int n = ctrl != null ? ctrl.structureSize : structureSize;
        return Math.max(1, n);
    }

    /** @return 整池最大充入（FE/t，long；单块 maxIn × N；T8 仍非对称）。 */
    public long poolMaxIn() {
        return BatteryStructure.poolRate(tier.maxIn(), poolBlocks());
    }

    /** @return 整池最大放出（FE/t，long；单块 maxOut × N）。 */
    public long poolMaxOut() {
        return BatteryStructure.poolRate(tier.maxOut(), poolBlocks());
    }

    /** @return 整池比较器信号 {@code floor(15 × stored / capacity)}（0..15；long 运算）。 */
    public int poolAnalogSignal() {
        return signalOf(stored(), capacity());
    }

    private static int signalOf(long stored, long cap) {
        if (cap <= 0L || stored <= 0L) {
            return 0;
        }
        long out = (15L * stored) / cap;
        return (int) Math.max(0L, Math.min(15L, out));
    }

    // ── 结构管理器调用的内部配置 ────────────────────────────────────────────

    /** @return 本 BE 自己 storage 的存量（不经 controller；long）。 */
    long ownStored() {
        return storage.storedLong();
    }

    /** 直接写本 BE 自己 storage（不经回调；结构重排用；long）。 */
    void setOwnStoredRaw(long value) {
        storage.setStored(value);
    }

    /** 把本 BE 自己 storage 清零（结构重排 / 拆除前捕获用）。 */
    void clearOwnStored() {
        storage.setStored(0L);
    }

    /**
     * 配置为合法合并单元 controller：controllerPos = 自己、成员表、容量 / 速率 ×N（long）、存量。
     */
    void configureAsController(int blocks, long capacity, long maxIn, long maxOut, long stored,
                               List<BlockPos> members) {
        this.controllerPos = worldPosition;
        this.structureSize = Math.max(1, blocks);
        this.poolMembers.clear();
        this.poolMembers.addAll(members);
        this.storage.configure(capacity, maxIn, maxOut);
        this.storage.setStored(stored);
        this.lastAnalogSignal = signalOf(storage.storedLong(), storage.capacityLong());
    }

    /** 配置为成员：controllerPos 指向 controller、自身 storage 清零（闲置）。 */
    void configureAsMember(BlockPos controller, int blocks) {
        this.controllerPos = controller.immutable();
        this.structureSize = Math.max(1, blocks);
        this.poolMembers.clear();
        this.poolMembers.add(worldPosition);
        this.storage.configure(tier.capacity(), tier.maxIn(), tier.maxOut());
        this.storage.setStored(0L);
    }

    /** 配置为独立单块（合法 1×1×1 或非法连通块里的独立块）：自己当 controller，单块容量。 */
    void configureAsSingle(long stored) {
        this.controllerPos = worldPosition;
        this.structureSize = 1;
        this.poolMembers.clear();
        this.poolMembers.add(worldPosition);
        this.storage.configure(tier.capacity(), tier.maxIn(), tier.maxOut());
        this.storage.setStored(stored);
        this.lastAnalogSignal = signalOf(storage.storedLong(), storage.capacityLong());
    }

    /**
     * 直接设置本 BE 自己 storage 的存量（int 兼容重载）：委托给 long 版。
     *
     * @param value 原始存量
     */
    public void setStored(int value) {
        setStored((long) value);
    }

    /**
     * 直接设置本 BE 自己 storage 的存量（放置读组件 / 调试）：夹到 {@code [0, capacity]}，
     * 服务端立即标脏、同步客户端。
     *
     * @param value 原始存量（long；可为负 / 越界）
     */
    public void setStored(long value) {
        storage.setStored(value);
        if (level != null && !level.isClientSide) {
            setChanged();
            sendUpdate();
        }
    }

    /**
     * 池存量在 storage 之外被直接改写后（拆块份额得主）补一次标脏 + 同步 + 比较器广播。
     */
    void markPoolChanged() {
        if (level == null || level.isClientSide) {
            return;
        }
        setChanged();
        sendUpdate();
        refreshComparators(false);
    }

    /**
     * 储能真变化回调（非 simulate 的充 / 放）：标脏 + 同步 + 成员比较器广播。
     * 由 {@link BatteryEnergyStorage#setOnChanged} 挂在构造里。
     */
    private void onStorageChanged() {
        if (level == null || level.isClientSide) {
            return;
        }
        setChanged();
        sendUpdate();
        refreshComparators(false);
    }

    /**
     * 比较器信号变化时通知全体成员坐标（{@code lastAnalogSignal} 去重；force 用于结构
     * 变化后强制刷新）。
     */
    private void refreshComparators(boolean force) {
        if (level == null || level.isClientSide) {
            return;
        }
        int sig = signalOf(storage.storedLong(), storage.capacityLong());
        if (!force && sig == lastAnalogSignal) {
            return;
        }
        lastAnalogSignal = sig;
        Block block = getBlockState().getBlock();
        for (BlockPos p : poolMembers) {
            if (p.equals(worldPosition)) {
                continue;
            }
            if (level.getBlockState(p).is(block)) {
                level.updateNeighbourForOutputSignal(p, block);
            }
        }
    }

    /** 把本 BE 数据同步给客户端（UPDATE_CLIENTS；沿用既有同步路径）。 */
    private void sendUpdate() {
        if (level != null && !level.isClientSide) {
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
        }
    }

    // ── 生命周期（事件驱动：加载 / 放置后补算一次结构；不是 ticker）──────────

    @Override
    public void onLoad() {
        super.onLoad();
        if (level != null && !level.isClientSide) {
            BatteryStructureManager.recomputeAt(level, worldPosition);
        }
    }

    // ── 读数（动作栏 / 护目镜）──────────────────────────────────────────────

    /**
     * 空手右键动作栏读数（合并块显示整池电量与 ×N 的充放速率）。
     *
     * @param player   点击玩家（服务端调用）
     * @param detailed true = 是否潜行（追加功率 / 满充满放无损耗）
     */
    public void sendReadout(Player player, boolean detailed) {
        long stored = stored();
        long cap = capacity();
        int pct = percentOf(stored, cap);
        Component line = Component.translatable("tooltip.unit_operations.battery.stored",
                fmt(stored), fmt(cap), pct);
        if (detailed) {
            // 2026-12-29 终稿：9 档全部可充、无效率分数，一律「满充满放 1:1 无损耗」
            line = line.copy().append(Component.literal("  ·  ")).append(
                    Component.translatable("tooltip.unit_operations.battery.rate_eff",
                            fmt(poolMaxIn()), fmt(poolMaxOut())));
        }
        // 动作栏（true）—— 不刷聊天框
        player.displayClientMessage(line, true);
    }

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        tooltip.add(Component.translatable("block.unit_operations." + tier.id()));
        long stored = stored();
        long cap = capacity();
        int pct = percentOf(stored, cap);
        tooltip.add(Component.translatable("tooltip.unit_operations.battery.stored",
                fmt(stored), fmt(cap), pct));
        tooltip.add(Component.translatable("tooltip.unit_operations.battery.rate_eff",
                fmt(poolMaxIn()), fmt(poolMaxOut())));
        if (isPlayerSneaking) {
            tooltip.add(Component.translatable("tooltip.unit_operations.battery.hint_push"));
        }
        return true;
    }

    /** 百分比 floor(100 × stored / capacity)（long，避免合并大池溢出；clamp 0..100）。 */
    private static int percentOf(long stored, long cap) {
        if (cap <= 0L || stored <= 0L) {
            return 0;
        }
        long pct = (stored / cap) * 100L + (stored % cap) * 100L / cap;
        return (int) Math.max(0L, Math.min(100L, pct));
    }

    /** 千分位格式化（%-format 在 lang 里只写 %s，避免 MC 的 Formatter 与 locale 差异）。 */
    private static String fmt(long value) {
        return String.format(Locale.ROOT, "%,d", value);
    }

    // ── 存档 / 同步 ─────────────────────────────────────────────────────────

    /**
     * 兼容读取 long 电量：新存档写 {@code TAG_LONG}（合并池可超过 int），旧存档
     * {@code Energy} 是 {@code TAG_INT}；NBT 的 {@code getLong} 对 int tag 会失败返回 0，
     * 所以按 tag 实际类型分派（int / short / byte / float / double 都转 long）。
     */
    private static long readEnergyCompat(CompoundTag tag, String key) {
        if (!tag.contains(key)) {
            return 0L;
        }
        Tag t = tag.get(key);
        if (t == null) {
            return 0L;
        }
        return switch (t.getId()) {
            case Tag.TAG_LONG -> tag.getLong(key);
            case Tag.TAG_INT -> tag.getInt(key);
            case Tag.TAG_SHORT -> tag.getShort(key);
            case Tag.TAG_BYTE -> tag.getByte(key);
            case Tag.TAG_FLOAT -> (long) tag.getFloat(key);
            case Tag.TAG_DOUBLE -> (long) tag.getDouble(key);
            default -> 0L;
        };
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.putLong(KEY_ENERGY, storage.storedLong());
        tag.putInt(KEY_POOL_BLOCKS, Math.max(1, structureSize));
        BlockPos ctrl = controllerPos == null ? worldPosition : controllerPos;
        tag.putLong(KEY_CONTROLLER, ctrl.asLong());
        if (ctrl.equals(worldPosition)) {
            ListTag members = new ListTag();
            for (BlockPos p : poolMembers) {
                members.add(net.minecraft.nbt.LongTag.valueOf(p.asLong()));
            }
            tag.put(KEY_MEMBERS, members);
        }
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        long energy = tag.contains(KEY_ENERGY) ? readEnergyCompat(tag, KEY_ENERGY) : 0L;
        int blocks = Math.max(1, tag.contains(KEY_POOL_BLOCKS) ? tag.getInt(KEY_POOL_BLOCKS) : 1);
        BlockPos ctrl = tag.contains(KEY_CONTROLLER) ? BlockPos.of(tag.getLong(KEY_CONTROLLER)) : worldPosition;
        if (ctrl == null) {
            ctrl = worldPosition;
        }
        this.controllerPos = ctrl;
        this.structureSize = blocks;
        this.poolMembers.clear();
        if (ctrl.equals(worldPosition)) {
            // controller：按保存块数恢复 ×N 容量 / 速率（long；先 configure 再写存量，避免被单块容量夹掉）
            storage.configure(BatteryStructure.poolCapacity(tier.capacity(), blocks),
                    BatteryStructure.poolRate(tier.maxIn(), blocks),
                    BatteryStructure.poolRate(tier.maxOut(), blocks));
            storage.setStored(energy);
            if (tag.contains(KEY_MEMBERS)) {
                ListTag list = tag.getList(KEY_MEMBERS, Tag.TAG_LONG);
                for (int i = 0; i < list.size(); i++) {
                    if (list.get(i) instanceof net.minecraft.nbt.LongTag lt) {
                        poolMembers.add(BlockPos.of(lt.getAsLong()));
                    }
                }
            }
            if (poolMembers.isEmpty()) {
                poolMembers.add(worldPosition);
            }
            this.lastAnalogSignal = signalOf(storage.storedLong(), storage.capacityLong());
        } else {
            // 成员：自身 storage 只保留单块容量（正常为 0；旧数据异常值留给 onLoad 重排求和）
            storage.configure(tier.capacity(), tier.maxIn(), tier.maxOut());
            storage.setStored(energy);
            poolMembers.add(worldPosition);
        }
    }

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
        tag.putLong(KEY_ENERGY, storage.storedLong());
        tag.putInt(KEY_POOL_BLOCKS, Math.max(1, structureSize));
        BlockPos ctrl = controllerPos == null ? worldPosition : controllerPos;
        tag.putLong(KEY_CONTROLLER, ctrl.asLong());
        return tag;
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }
}
