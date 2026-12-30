/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.block.ComputerCabinetBlock;
import com.rog.unit_operations.blockentity.ComputerCabinetBlockEntity;
import com.rog.unit_operations.research.ComputerCableGraph;
import com.rog.unit_operations.research.ComputerCabinetRole;
import com.rog.unit_operations.research.ComputerLinkSavedData;
import com.rog.unit_operations.research.ComputerMaintenance;
import com.rog.unit_operations.research.ComputerNetworkRules;
import com.rog.unit_operations.research.ComputerTerminalTier;
import com.rog.unit_operations.research.ResearchMachine;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

/**
 * <b>计算设备新架构 v6 · 单个终端的网络快照与重算（服务端）</b>。
 *
 * <p>从终端出发做 BFS：自动边 = 6 邻接（终端 / 6 柜机 / 数据接线柱
 * {@code unit_operations:data_connector}），手动边 = {@link ComputerLinkSavedData} 里的接线柱 Links；
 * 不扫任何包围盒。
 * 结果写入本对象的快照字段（归属 / 冲突 / 计数 / W 供电 / 维护寿命），供终端 BE、
 * 界面、护目镜、维护菜单读取。
 *
 * <h2>未加载区块</h2>
 * 上一次已知节点所在区块未加载（或链接对端未加载）⇒ 本次<b>冻结上次快照</b>（{@link #incomplete}=true），
 * 研究不推进；区块恢复后重走 BFS 自动恢复。
 */
public final class TerminalNetworkState {

    /** 方块 id 字符串缓存（按 Block 对象）。 */
    private static final Map<Block, String> ID_CACHE = new ConcurrentHashMap<>();

    /** 当前是否网络模式（哨兵未命中；false = 旧固定多方块模式）。 */
    public boolean networkMode;

    /** 需要重算（事件 / 数据线连断 / 穿戴）。 */
    public boolean dirty = true;

    /** 2026-12-28 性能：两次自动重扫的最小间隔（tick）。区块连续加载/卸载会连续
     *  markAllDirty()，不加节流时每个已加载终端每 tick 重跑整网 BFS（开局跑图会卡）。 */
    public static final int MIN_RESCAN_INTERVAL_TICKS = 5;

    /** 上次 rescan 的 world gameTime（-1 = 从未）。 */
    private long lastRescanGameTime = Long.MIN_VALUE;
    /** 5 秒看门狗计数（tick）。 */
    public int watchdog;

    // ── 快照（对外可读）──────────────────────────────────────────────────────
    public boolean incomplete;
    public boolean conflict;
    public int terminalsInComp;
    public int clusterSize;
    public int compNodes;
    public int compCabinets;
    public int compConnectors;
    public int compLinks;
    /** 计算柜总数（组件内，未按档位夹紧；用于判断「全部失效」）。 */
    public int cpuRaw;
    /** 计入的有效计算柜（夹到档位上限、排除失效）。 */
    public int cpuActive;
    public int storage;
    public int psu;
    public int fan;
    public int tape;
    public int reader;
    public int energizedPsu;
    public int supplyW;
    public int drawW;
    public double powerRatio;
    public double inputFePerSec;
    public int missingMask;
    public int status = ComputerNetworkRules.STATUS_MISSING;
    public int warnUnits;
    public int redUnits;
    public double warnFactor = 1.0;
    /** 组件内计算柜坐标（字典序稳定）。 */
    public List<BlockPos> cpuPositions = List.of();
    /** 计入供电的电源柜坐标（字典序稳定，前 maxPsu 台）。 */
    public List<BlockPos> psuPositions = List.of();
    /** 组件内计算柜寿命快照（与 {@link #cpuPositions} 同序）。 */
    public float[] cpuDurability = new float[0];
    /** 上一次 BFS 走到的全部节点坐标（未加载冻结判定用）。 */
    private List<BlockPos> knownNodes = List.of();

    private final int tierKind;
    private final int maxCpu;
    private final int maxStorage;
    private final int maxPsu;
    private final int maxFan;
    private final int maxTape;
    private final int maxReader;

    public TerminalNetworkState(int tierKind) {
        this.tierKind = tierKind;
        ComputerTerminalTier tier = ComputerTerminalTier.of(tierKind);
        this.maxCpu = tier.maxCpu();
        this.maxStorage = tier.maxStorage();
        this.maxPsu = tier.maxPsu();
        this.maxFan = tier.maxFan();
        this.maxTape = tier.maxTape();
        this.maxReader = tier.maxReader();
    }

    /** 是否可运行（归属唯一终端、无冲突、加载完整、缺项为零、有可用 CPU、有供电）。 */
    public boolean operational() {
        return networkMode && !incomplete && !conflict && missingMask == 0
                && cpuActive > 0 && supplyW > 0 && status == ComputerNetworkRules.STATUS_OK;
    }

    /** 实际速度倍率 = 供电倍率 × 维护预警倍率（0 = 不推进）。 */
    public double speedFactor() {
        return powerRatio * warnFactor;
    }

    // ── 方块分类 ────────────────────────────────────────────────────────────

    public static String blockIdOf(BlockState state) {
        return ID_CACHE.computeIfAbsent(state.getBlock(), b ->
                net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(b).toString());
    }

    /** 是否任何终端方块。 */
    public static boolean isTerminalId(String id) {
        return "unit_operations:transistor_computer_terminal".equals(id)
                || "unit_operations:minicomputer_terminal".equals(id);
    }

    /** 数据接线柱（{@code unit_operations:data_connector}）。 */
    public static final String DATA_CONNECTOR_ID = "unit_operations:data_connector";

    /** 是否数据接线柱（只认我方 {@code unit_operations:data_connector}）。 */
    public static boolean isConnectorId(String id) {
        return DATA_CONNECTOR_ID.equals(id);
    }

    /** 机柜角色（按方块 id）；不是新机柜返回 null。 */
    public static ComputerCabinetRole roleOfId(String id) {
        if (id == null || !id.startsWith("unit_operations:")) {
            return null;
        }
        return ComputerCabinetRole.byBlockId(id.substring("unit_operations:".length()));
    }

    /** 节点分类：0 其他 / 1 终端 / 2 机柜 / 3 接线柱。 */
    private static int kindOfId(String id) {
        if (isTerminalId(id)) {
            return 1;
        }
        if (isConnectorId(id)) {
            return 3;
        }
        return roleOfId(id) != null ? 2 : 0;
    }

    /** BlockPos → 图坐标。 */
    public static ComputerCableGraph.Pos toPos(BlockPos p) {
        return new ComputerCableGraph.Pos(p.getX(), p.getY(), p.getZ());
    }

    /** 图坐标 → BlockPos。 */
    public static BlockPos toBlock(ComputerCableGraph.Pos p) {
        return new BlockPos(p.x(), p.y(), p.z());
    }

    // ── 旧版固定模式哨兵 ─────────────────────────────────────────────────────

    /**
     * 旧版固定结构哨兵（5 个紧邻格，全部命中才走旧多方块模式）：
     * <ul>
     *   <li>晶体管终端：下方 {@code item_input_port} + 上 / 北 / 东 / 西 {@code v4_screen}
     *       （东西侧也接受 {@code v4_cabinet_brick}）；</li>
     *   <li>小型机终端：下方 {@code item_input_port} + 北 {@code v4_cabinet_brick} +
     *       东 / 西 {@code v4_screen}。</li>
     * </ul>
     * 按终端 {@code facing} 旋转（authored = 朝南）。
     */
    /** 每线程复用的游标（旧版每次 rotate 建 int[3] + BlockPos.offset 各 6 个对象；服务端线程零分配）。 */
    private static final ThreadLocal<BlockPos.MutableBlockPos> SENTINEL_CURSOR =
            ThreadLocal.withInitial(BlockPos.MutableBlockPos::new);

    public static boolean oldSentinelHeld(ServerLevel server, BlockPos pos, int tierKind,
                                          int facingIndex) {
        int steps = (facingIndex - 2 + 4) % 4; // authored = SOUTH(2)
        BlockPos.MutableBlockPos cursor = SENTINEL_CURSOR.get();
        // authored 偏移：down / up / north / south / west / east
        String down = idAt(server, pos, 0, -1, 0, steps, cursor);
        if (!"unit_operations:item_input_port".equals(down)) {
            return false;
        }
        if (tierKind == ComputerTerminalTier.KIND_TRANSISTOR) {
            String up = idAt(server, pos, 0, 1, 0, steps, cursor);
            String north = idAt(server, pos, 0, 0, -1, steps, cursor);
            String west = idAt(server, pos, -1, 0, 0, steps, cursor);
            String east = idAt(server, pos, 1, 0, 0, steps, cursor);
            boolean sides = isScreenOrCabinet(west) && isScreenOrCabinet(east);
            return "unit_operations:v4_screen".equals(up)
                    && "unit_operations:v4_screen".equals(north) && sides;
        }
        String north = idAt(server, pos, 0, 0, -1, steps, cursor);
        String west = idAt(server, pos, -1, 0, 0, steps, cursor);
        String east = idAt(server, pos, 1, 0, 0, steps, cursor);
        return "unit_operations:v4_cabinet_brick".equals(north)
                && isScreen(west) && isScreen(east);
    }

    private static boolean isScreen(String id) {
        return "unit_operations:v4_screen".equals(id);
    }

    private static boolean isScreenOrCabinet(String id) {
        return isScreen(id) || "unit_operations:v4_cabinet_brick".equals(id);
    }

    private static String idAt(ServerLevel server, BlockPos origin, int dx, int dy, int dz,
                               int steps, BlockPos.MutableBlockPos cursor) {
        int ox;
        int oz;
        switch (steps) {
            case 1 -> { ox = -dz; oz = dx; }
            case 2 -> { ox = -dx; oz = -dz; }
            case 3 -> { ox = dz; oz = -dx; }
            default -> { ox = dx; oz = dz; }
        }
        cursor.set(origin.getX() + ox, origin.getY() + dy, origin.getZ() + oz);
        if (!server.isLoaded(cursor)) {
            return "";
        }
        return blockIdOf(server.getBlockState(cursor));
    }

    /** 距上次重扫是否已过节流间隔（或从未扫过）。 */
    public boolean rescanCooldownElapsed(ServerLevel server) {
        return lastRescanGameTime == Long.MIN_VALUE
                || server.getGameTime() - lastRescanGameTime >= MIN_RESCAN_INTERVAL_TICKS;
    }

    // ── 重算（BFS：6 邻接 + Links）───────────────────────────────────────────

    /**
     * 从终端位置重算整个连通组件并写快照；未加载时保留上次快照并置 {@link #incomplete}。
     *
     * @param terminalPos 终端坐标
     */
    public void rescan(ServerLevel server, BlockPos terminalPos) {
        dirty = false;
        watchdog = 0;
        lastRescanGameTime = server.getGameTime();
        // ① 上一次已知节点所在区块未加载 ⇒ 冻结上次快照（不把未加载误判为断线）
        for (BlockPos p : knownNodes) {
            if (!server.isLoaded(p)) {
                incomplete = true;
                return;
            }
        }
        ComputerLinkSavedData linkData = ComputerLinkSavedData.get(server);
        Map<ComputerCableGraph.Pos, ComputerCableGraph.Node> nodes = new HashMap<>();
        Set<ComputerCableGraph.Link> links = new LinkedHashSet<>();
        Set<ComputerCableGraph.Pos> visited = new HashSet<>();
        ArrayDeque<ComputerCableGraph.Pos> queue = new ArrayDeque<>();
        ComputerCableGraph.Pos start = toPos(terminalPos);
        nodes.put(start, ComputerCableGraph.Node.terminal(start));
        visited.add(start);
        queue.add(start);
        boolean unloaded = false;
        int invalidLinksRemoved = 0;
        while (!queue.isEmpty()) {
            ComputerCableGraph.Pos cur = queue.poll();
            BlockPos cpos = toBlock(cur);
            ComputerCableGraph.Node node = nodes.get(cur);
            if (node != null && node.type() == ComputerCableGraph.NODE_CONNECTOR) {
                List<BlockPos> peers = linkData.peersOf(cpos);
                for (BlockPos peerBp : peers) {
                    if (!server.isLoaded(peerBp)) {
                        unloaded = true;
                        continue;
                    }
                    String pid = blockIdOf(server.getBlockState(peerBp));
                    if (!isConnectorId(pid)) {
                        // 失效链接（对端已不是接线器，如支撑被拆 / 被活塞推走）：清理并掉落返还数据线
                        linkData.removeLink(cpos, peerBp);
                        invalidLinksRemoved++;
                        net.minecraft.world.Containers.dropItemStack(server,
                                peerBp.getX() + 0.5, peerBp.getY() + 0.5, peerBp.getZ() + 0.5,
                                new net.minecraft.world.item.ItemStack(
                                        com.rog.unit_operations.bootstrap.ModComputerBlocks.DATA_CABLE.get()));
                        continue;
                    }
                    ComputerCableGraph.Pos pp = toPos(peerBp);
                    links.add(new ComputerCableGraph.Link(cur, pp));
                    if (visited.add(pp) && !nodes.containsKey(pp)) {
                        nodes.put(pp, ComputerCableGraph.Node.connector(pp));
                        queue.add(pp);
                    }
                }
            }
            for (int[] d : ComputerCableGraph.DIRS6) {
                BlockPos nb = cpos.offset(d[0], d[1], d[2]);
                if (!server.isLoaded(nb)) {
                    continue;
                }
                ComputerCableGraph.Pos np = toPos(nb);
                if (visited.contains(np)) {
                    continue;
                }
                String id = blockIdOf(server.getBlockState(nb));
                int kind = kindOfId(id);
                if (kind == 0) {
                    continue;
                }
                visited.add(np);
                if (kind == 1) {
                    nodes.put(np, ComputerCableGraph.Node.terminal(np));
                } else if (kind == 3) {
                    nodes.put(np, ComputerCableGraph.Node.connector(np));
                } else {
                    nodes.put(np, ComputerCableGraph.Node.cabinet(np, roleOfId(id)));
                }
                queue.add(np);
            }
        }
        if (invalidLinksRemoved > 0) {
            // 失效链接被清理：同步客户端渲染（青绿线立即消失）
            com.rog.unit_operations.network.ComputerWireSync.broadcast(server);
        }
        if (unloaded) {
            incomplete = true;
            dirty = true; // 下一 tick 再看（区块恢复后自动恢复）
            return;
        }
        incomplete = false;
        ComputerCableGraph.Component comp = ComputerCableGraph.componentFrom(start, nodes, links);
        terminalsInComp = comp.terminals().size();
        conflict = comp.owner() == ComputerCableGraph.OWNER_CONFLICT;
        compNodes = comp.nodeCount();
        compCabinets = comp.cabinets().size();
        compConnectors = comp.connectors().size();
        compLinks = comp.links();
        clusterSize = ComputerCableGraph.clusterSize(start, nodes);
        List<BlockPos> known = new ArrayList<>(nodes.size());
        for (ComputerCableGraph.Pos p : nodes.keySet()) {
            known.add(toBlock(p));
        }
        knownNodes = List.copyOf(known);

        if (conflict) {
            // 冲突：柜机谁都不计；清归属缓存；红字由界面读 status
            for (ComputerCableGraph.Cabinets c : comp.cabinets()) {
                BlockPos bp = toBlock(c.pos());
                if (server.isLoaded(bp) && server.getBlockEntity(bp) instanceof ComputerCabinetBlockEntity cab) {
                    cab.setOwnerTerminal(null);
                }
            }
            clearCounts(ComputerNetworkRules.STATUS_CONFLICT);
            return;
        }

        // 归属：组件恰好 1 台终端 → 全部柜机归它
        List<BlockPos> cpuList = new ArrayList<>();
        List<BlockPos> psuList = new ArrayList<>();
        int storageN = 0;
        int fanN = 0;
        int tapeN = 0;
        int readerN = 0;
        for (ComputerCableGraph.Cabinets c : comp.cabinets()) {
            BlockPos bp = toBlock(c.pos());
            if (server.isLoaded(bp) && server.getBlockEntity(bp) instanceof ComputerCabinetBlockEntity cab) {
                cab.setOwnerTerminal(terminalPos);
            }
            switch (c.role()) {
                case CPU -> cpuList.add(bp);
                case PSU -> psuList.add(bp);
                case STORAGE -> storageN++;
                case FAN -> fanN++;
                case TAPE -> tapeN++;
                case READER -> readerN++;
            }
        }
        cpuList.sort(ComputerLinkSavedData::compare);
        psuList.sort(ComputerLinkSavedData::compare);
        cpuPositions = Collections.unmodifiableList(cpuList);
        float[] durs = new float[cpuList.size()];
        int activeCpu = 0;
        for (int i = 0; i < cpuList.size(); i++) {
            BlockPos bp = cpuList.get(i);
            float d = 100.0F;
            if (server.isLoaded(bp) && server.getBlockEntity(bp) instanceof ComputerCabinetBlockEntity cab) {
                d = cab.durability();
            }
            durs[i] = d;
            if (d > 0.0F) {
                activeCpu++;
            }
        }
        cpuDurability = durs;
        cpuRaw = cpuList.size();
        int warn = 0;
        int red = 0;
        for (float d : durs) {
            if (d <= 0.0F) {
                red++;
            } else if (d < ComputerMaintenance.WARN_THRESHOLD) {
                warn++;
            }
        }
        warnUnits = warn;
        redUnits = red;
        warnFactor = ComputerMaintenance.anyWarning(durs)
                ? ComputerMaintenance.WARN_SPEED_FACTOR : 1.0;

        int[] c = ComputerNetworkRules.clampCounts(ComputerTerminalTier.of(tierKind),
                activeCpu, storageN, psuList.size(), fanN, tapeN, readerN);
        cpuActive = c[0];
        storage = c[1];
        psu = c[2];
        fan = c[3];
        tape = c[4];
        reader = c[5];
        // 电源柜：按坐标序只算档位上限内的前 maxPsu 台
        int countedPsu = Math.min(psuList.size(), maxPsu);
        psuPositions = Collections.unmodifiableList(new ArrayList<>(psuList.subList(0, countedPsu)));
        int energized = 0;
        double inputRate = 0.0;
        long now = server.getGameTime();
        for (int i = 0; i < countedPsu; i++) {
            BlockPos bp = psuList.get(i);
            if (server.isLoaded(bp) && server.getBlockEntity(bp) instanceof ComputerCabinetBlockEntity cab
                    && cab.isEnergized(now)) {
                energized++;
                inputRate += cab.inputFePerSec(now);
            }
        }
        energizedPsu = energized;
        inputFePerSec = inputRate;
        supplyW = ComputerNetworkRules.totalSupplyW(energized, ComputerTerminalTier.of(tierKind));
        drawW = ComputerNetworkRules.totalDrawW(cpuActive, storage, fan, tape, reader);
        powerRatio = ComputerNetworkRules.powerRatio(drawW, supplyW);
        missingMask = ComputerNetworkRules.missingMask(cpuActive, storage, psu, fan);
        status = ComputerNetworkRules.resolveStatus(missingMask, cpuRaw > 0, cpuActive, supplyW);
    }

    private void clearCounts(int statusCode) {
        cpuRaw = 0;
        cpuActive = 0;
        storage = 0;
        psu = 0;
        fan = 0;
        tape = 0;
        reader = 0;
        energizedPsu = 0;
        supplyW = 0;
        drawW = 0;
        powerRatio = 0.0;
        inputFePerSec = 0.0;
        missingMask = 0;
        status = statusCode;
        warnUnits = 0;
        redUnits = 0;
        warnFactor = 1.0;
        cpuPositions = List.of();
        psuPositions = List.of();
        cpuDurability = new float[0];
    }

    /**
     * 研究推进后按时间 × 负载给组件内每个计算柜扣寿命。
     *
     * @return 是否有灯变色（红 / 黄阈值跨越；调用方据此标 dirty 触发重扫）
     */
    public boolean applyWear(ServerLevel server, ResearchMachine machine) {
        double adv = machine.lastAdvanceSeconds();
        if (!(adv > 0.0) || cpuPositions.isEmpty()) {
            return false;
        }
        double life = ComputerMaintenance.lifeSeconds(tierKind);
        double load = machine.load();
        boolean lightChanged = false;
        float[] durs = new float[cpuPositions.size()];
        for (int i = 0; i < cpuPositions.size(); i++) {
            BlockPos bp = cpuPositions.get(i);
            float d = 100.0F;
            if (server.isLoaded(bp) && server.getBlockEntity(bp) instanceof ComputerCabinetBlockEntity cab && cab.isCpu()) {
                float next = ComputerMaintenance.wear(cab.durability(), load, life, adv);
                float delta = cab.durability() - next;
                if (delta > 0.0F) {
                    if (cab.applyWear(delta)) {
                        lightChanged = true;
                    }
                }
                d = cab.durability();
            }
            durs[i] = d;
        }
        cpuDurability = durs;
        // 同步刷新预警计数（即使灯未变色，百分比也可能已变）
        int warn = 0;
        int red = 0;
        int active = 0;
        for (float d : durs) {
            if (d <= 0.0F) {
                red++;
            } else {
                active++;
                if (d < ComputerMaintenance.WARN_THRESHOLD) {
                    warn++;
                }
            }
        }
        warnUnits = warn;
        redUnits = red;
        warnFactor = ComputerMaintenance.anyWarning(durs)
                ? ComputerMaintenance.WARN_SPEED_FACTOR : 1.0;
        if (red > 0) {
            // 失效柜立即不计 CPU —— 直接重算派生字段（下一 tick 还会重扫）
            int[] c = ComputerNetworkRules.clampCounts(ComputerTerminalTier.of(tierKind),
                    active, storage, psu, fan, tape, reader);
            cpuActive = c[0];
            drawW = ComputerNetworkRules.totalDrawW(cpuActive, storage, fan, tape, reader);
            powerRatio = ComputerNetworkRules.powerRatio(drawW, supplyW);
            missingMask = ComputerNetworkRules.missingMask(cpuActive, storage, psu, fan);
            status = ComputerNetworkRules.resolveStatus(missingMask, cpuRaw > 0, cpuActive, supplyW);
        }
        return lightChanged;
    }

    /** 该坐标是否为本终端认领的柜机（读卡柜能力 / 机柜护目镜判定）。 */
    public boolean ownsCabinet(BlockPos pos) {
        if (pos == null || !networkMode || conflict || incomplete) {
            return false;
        }
        for (BlockPos p : cpuPositions) {
            if (p.equals(pos)) {
                return true;
            }
        }
        // 非 CPU 柜机不在 cpuPositions 里：按已知节点里该角色判断（由 BE 设置 owner 后再校验）
        return knownNodes.contains(pos) && !conflict;
    }

    /** 标记需要重算（事件回调）。 */
    public void markDirty() {
        dirty = true;
    }

    /** 旧版固定模式磨损数组一步（返回灯是否变色）。 */
    public static boolean wearOld(float[] durability, int tierKind, double activeSeconds,
                                  double loadPercent) {
        if (durability == null || !(activeSeconds > 0.0)) {
            return false;
        }
        double life = ComputerMaintenance.lifeSeconds(tierKind);
        boolean lightChanged = false;
        for (int i = 0; i < durability.length; i++) {
            int oldLight = ComputerMaintenance.lightOf(durability[i]);
            durability[i] = ComputerMaintenance.wear(durability[i], loadPercent, life, activeSeconds);
            if (ComputerMaintenance.lightOf(durability[i]) != oldLight) {
                lightChanged = true;
            }
        }
        return lightChanged;
    }
}
