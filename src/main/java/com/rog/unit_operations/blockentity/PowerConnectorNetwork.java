/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.rog.unit_operations.block.MachineFePortBlock;
import com.rog.unit_operations.block.PowerConnectorBlock;
import com.rog.unit_operations.block.PowerConnectorRules;
import com.rog.unit_operations.block.PowerConnectorTier;
import com.rog.unit_operations.network.PowerConnectorWireSync;
import com.rog.unit_operations.research.PowerConnectorLinks;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.energy.IEnergyStorage;

/**
 * <b>高压 / 特高压连接器每刻输电（网络领队制）</b> ——
 * 设计：{@code 预览/电力连接器-20261229/design.md} §5.3 相邻耦合 / §5.5 每刻算法。
 *
 * <h2>每刻做什么</h2>
 * <ol>
 *   <li><b>找网</b>：沿同型链接 BFS 找连通分量（只走已加载的同类连接器；失效链接顺手清掉并同步）；</li>
 *   <li><b>领队</b>：只有坐标字典序最小的那个连接器执行本网的 tick（其它连接器直接返回）——
 *       每个网每刻只算一次，不会重复抽 / 重复送；</li>
 *   <li><b>供需（只模拟）</b>：每个连接器 6 邻各自问
 *       {@code Capabilities.EnergyStorage.BLOCK}（相邻方块朝连接器那一面，{@code dir.getOpposite()}）：
 *       {@code canExtract} 且模拟可抽 &gt; 0 ⇒ FE 源；{@code canReceive} 且模拟可收 &gt; 0 ⇒ 受电方块；
 *       每连接器夹到额定（{@link PowerConnectorRules#supplyCap}/{@link PowerConnectorRules#demandCap}）；</li>
 *   <li><b>即时送（零缓存 · 无损）</b>：按「连接器 → 受电方块」确定性顺序逐个来：先模拟受电能收多少
 *       （{@code receiveEnergy(room, true)}，夹 ≤ 本连接器额定余量），再从本网各连接器的相邻 FE 源
 *       按确定性顺序即时抽出（每连接器 ≤ 额定余量；每源方块每刻 ≤ {@code min(自身 maxExtract, 65,536)} ——
 *       见 {@link #BUDGETS} 与 {@code FePortCapStorage}），抽到多少就立刻 {@code receiveEnergy(..., false)}
 *       送进受电方块 —— 抽多少送多少，不缓存、不丢量；</li>
 *   <li><b>回写读数</b>：每个连接器 BE 记 {@code lastState / lastFlow / lastPulled} 给 HUD 看。</li>
 * </ol>
 *
 * <p>🔴 本类不新增任何方块储能；连接器 BE 不 extends EnergyStorage、不注册能力。
 * <p>第 4 版：连接器是表面贴装小接线柱（6 向 FACING）；取 / 送电只看 6 邻方块与「朝向连接器那一面」的能力
 * （{@link #energyAt}：{@code machine_fe_port} 任意一面贴靠都绑定其朝外面 → 控制器蓄电罐）。
 */
public final class PowerConnectorNetwork {

    private PowerConnectorNetwork() {
    }

    private static final Direction[] DIRS = Direction.values();

    /** 每维每刻「源方块已抽额度」（同一源方块每刻合计 ≤ 65,536 FE/t；按 gameTime 惰性清零）。 */
    private static final Map<ResourceKey<Level>, TickBudget> BUDGETS = new HashMap<>();

    private static final class TickBudget {
        long tick = Long.MIN_VALUE;
        final Map<Long, Integer> pulled = new HashMap<>();

        void roll(long now) {
            if (now != tick) {
                tick = now;
                pulled.clear();
            }
        }

        int pulledAt(long pos) {
            Integer v = pulled.get(pos);
            return v == null ? 0 : v;
        }

        void add(long pos, int n) {
            pulled.merge(pos, n, Integer::sum);
        }
    }

    /**
     * <b>相邻方块某一面的 FE 能力（任意面贴靠）</b>：先按标准问那一面
     * （{@code level.getCapability(Capabilities.EnergyStorage.BLOCK, pos, faceTowardConnector)}）；
     * 若为 null 且相邻方块是 <b>{@code machine_fe_port}</b>，改问它的<b>朝外面</b>
     * （该端口只在朝外面暴露控制器蓄电罐，{@code cappedView} 每刻合计 ≤ min(源 maxExtract, 65,536)）——
     * 因此贴靠 {@code machine_fe_port} 的<b>任意一面</b>都能取电（同口 6 面各最多 1 个连接器、合计不超 65,536）。
     */
    static IEnergyStorage energyAt(ServerLevel level, BlockPos host, Direction faceTowardConnector) {
        IEnergyStorage cap = level.getCapability(Capabilities.EnergyStorage.BLOCK, host, faceTowardConnector);
        if (cap != null) {
            return cap;
        }
        BlockState hs = level.getBlockState(host);
        if (hs.getBlock() instanceof MachineFePortBlock && hs.hasProperty(MachineFePortBlock.FACING)) {
            return level.getCapability(Capabilities.EnergyStorage.BLOCK, host,
                    hs.getValue(MachineFePortBlock.FACING));
        }
        return null;
    }

    private static TickBudget budgetOf(ServerLevel level) {
        TickBudget b = BUDGETS.computeIfAbsent(level.dimension(), k -> new TickBudget());
        b.roll(level.getGameTime());
        return b;
    }

    /**
     * 服务端每刻入口（由 {@link PowerConnectorBlockEntity#serverTick()} 调）。
     *
     * @param level 服务端世界
     * @param self  被 tick 的连接器 BE
     */
    public static void serverTick(ServerLevel level, PowerConnectorBlockEntity self) {
        BlockPos start = self.getBlockPos();
        PowerConnectorTier tier = self.tier();
        PowerConnectorLinks data = PowerConnectorLinks.get(level);
        if (data.degreeOf(start) == 0) {
            self.setRuntime(PowerConnectorRules.State.UNLINKED, 0, 0);
            return;
        }
        // ① 找网（只走已加载、同型、方块还在的连接器；失效链接顺手清掉）
        List<BlockPos> net = new ArrayList<>();
        Set<BlockPos> seen = new HashSet<>();
        ArrayDeque<BlockPos> queue = new ArrayDeque<>();
        queue.add(start);
        seen.add(start);
        boolean pruned = false;
        while (!queue.isEmpty()) {
            BlockPos cur = queue.poll();
            net.add(cur);
            for (PowerConnectorLinks.Link l : data.linksOf(cur)) {
                BlockPos other = l.other(cur);
                if (other == null) {
                    continue;
                }
                if (!level.isLoaded(other)) {
                    continue;
                }
                BlockState st = level.getBlockState(other);
                if (!(st.getBlock() instanceof PowerConnectorBlock b) || b.tier() != l.tier() || b.tier() != tier) {
                    pruned |= data.removeLink(l.a(), l.b());
                    continue;
                }
                if (seen.add(other)) {
                    queue.add(other);
                }
            }
        }
        if (pruned) {
            PowerConnectorWireSync.broadcast(level);
        }
        // ② 领队：坐标字典序最小的连接器执行本网 tick
        BlockPos leader = start;
        for (BlockPos p : net) {
            if (PowerConnectorLinks.compare(p, leader) < 0) {
                leader = p;
            }
        }
        if (!leader.equals(start)) {
            return;
        }
        tickNet(level, net, tier);
    }

    /** 一个邻格 FE 能力条目（连接器 × 方向 × 相邻方块），含模拟可抽 / 可收量。 */
    private static final class Slot {
        final int connector;
        final Direction dir;
        final BlockPos pos;
        final int extract;
        final int receive;

        Slot(int connector, Direction dir, BlockPos pos, int extract, int receive) {
            this.connector = connector;
            this.dir = dir;
            this.pos = pos;
            this.extract = extract;
            this.receive = receive;
        }
    }

    /** 每刻角色：源 = 1 / 受电 = 2（同一方块位置每刻只能是其中一种，杜绝自充自放 / 来回搬运）。 */
    private static final int ROLE_SOURCE = 1;
    private static final int ROLE_SINK = 2;

    /**
     * <b>相邻方块角色仲裁</b>（纯逻辑，每刻一次）：
     * <ul>
     *   <li>纯源（只可抽不可收，如发电机 FE 口 maxReceive=0）→ 源；</li>
     *   <li>纯汇（只可收不可抽，如机器 / 空电池 / 不可充电池）→ 受电；</li>
     *   <li>双向方块（可充可放的电池）：网内有纯源 ⇒ 受电（充电优先）；否则网内有纯汇 ⇒ 源（放电）；
     *       只有双向方块时按坐标字典序奇偶交替分配角色（确定性地至少一个源、一个汇，单向不互搬）。</li>
     * </ul>
     * 角色按方块位置（BlockPos）而不是连接器 / 面分配 ⇒ 同一电池不会既当源又当汇。
     */
    private static Map<Long, Integer> assignRoles(Map<Long, boolean[]> flags) {
        boolean anyPureSource = false;
        boolean anyPureSink = false;
        for (boolean[] f : flags.values()) {
            boolean ex = f[0];
            boolean rc = f[1];
            if (ex && !rc) {
                anyPureSource = true;
            } else if (rc && !ex) {
                anyPureSink = true;
            }
        }
        Map<Long, Integer> roles = new HashMap<>();
        List<Long> bidirOnly = new ArrayList<>();
        for (Map.Entry<Long, boolean[]> e : flags.entrySet()) {
            boolean ex = e.getValue()[0];
            boolean rc = e.getValue()[1];
            if (ex && !rc) {
                roles.put(e.getKey(), ROLE_SOURCE);
            } else if (rc && !ex) {
                roles.put(e.getKey(), ROLE_SINK);
            } else if (ex && rc) {
                if (anyPureSource) {
                    roles.put(e.getKey(), ROLE_SINK);
                } else if (anyPureSink) {
                    roles.put(e.getKey(), ROLE_SOURCE);
                } else {
                    bidirOnly.add(e.getKey());
                }
            }
        }
        if (!bidirOnly.isEmpty()) {
            bidirOnly.sort(Long::compare);
            for (int i = 0; i < bidirOnly.size(); i++) {
                // 偶数位（字典序较小）当源、奇数位当汇：与「网内有纯汇 ⇒ 双向方块当源」方向一致，
                // 电池放空变纯汇后角色不翻转，不会在两个电池之间来回搬运。
                roles.put(bidirOnly.get(i), (i % 2 == 0) ? ROLE_SOURCE : ROLE_SINK);
            }
        }
        return roles;
    }

    /** 领队执行：本网一整刻的抽 → 送（即时送，零缓存）。 */
    private static void tickNet(ServerLevel level, List<BlockPos> net, PowerConnectorTier tier) {
        net.sort(PowerConnectorLinks::compare);
        int n = net.size();
        int rated = tier.rated();
        PowerConnectorBlockEntity[] bes = new PowerConnectorBlockEntity[n];
        for (int i = 0; i < n; i++) {
            BlockEntity be = level.getBlockEntity(net.get(i));
            bes[i] = be instanceof PowerConnectorBlockEntity c ? c : null;
        }
        // ③ 供需（只模拟）：每连接器 6 邻的 FE 源 / 受电方块；先按方块位置归类角色，
        //    双向方块（电池）在同一刻只能当源或当汇 —— 有纯源时当汇（被充电），不会先抽自己再送回来。
        List<List<Slot>> slotsByConnector = new ArrayList<>(n);
        Map<Long, boolean[]> flags = new HashMap<>();
        for (int i = 0; i < n; i++) {
            List<Slot> list = new ArrayList<>();
            BlockPos p = net.get(i);
            for (Direction dir : DIRS) {
                IEnergyStorage cap = energyAt(level, p.relative(dir), dir.getOpposite());
                if (cap == null) {
                    continue;
                }
                int ex = 0;
                if (cap.canExtract()) {
                    ex = Math.max(0, cap.extractEnergy(rated, true));
                }
                int rc = 0;
                if (cap.canReceive()) {
                    rc = Math.max(0, cap.receiveEnergy(rated, true));
                }
                if (ex <= 0 && rc <= 0) {
                    continue;
                }
                BlockPos npos = p.relative(dir);
                list.add(new Slot(i, dir, npos, ex, rc));
                boolean[] f = flags.computeIfAbsent(npos.asLong(), k -> new boolean[2]);
                f[0] |= ex > 0;
                f[1] |= rc > 0;
            }
            slotsByConnector.add(list);
        }
        Map<Long, Integer> roles = assignRoles(flags);
        int[] supply = new int[n];
        int[] demand = new int[n];
        int totalSupply = 0;
        int totalDemand = 0;
        for (int i = 0; i < n; i++) {
            int s = 0;
            int d = 0;
            for (Slot slot : slotsByConnector.get(i)) {
                Integer role = roles.get(slot.pos.asLong());
                if (role != null && role == ROLE_SOURCE && slot.extract > 0) {
                    s = PowerConnectorRules.supplyCap(rated, s + slot.extract);
                }
                if (role != null && role == ROLE_SINK && slot.receive > 0) {
                    d = PowerConnectorRules.demandCap(rated, d + slot.receive);
                }
            }
            supply[i] = s;
            demand[i] = d;
            totalSupply += s;
            totalDemand += d;
        }
        int flowCap = PowerConnectorRules.totalFlow(supply, demand);
        // ④ 即时送：按确定性顺序，受电方块能收多少（≤ flowCap）→ 从本网 FE 源即时抽多少 → 立刻送进去
        TickBudget budget = budgetOf(level);
        int[] pulledBy = new int[n];
        int[] deliveredBy = new int[n];
        int totalDelivered = 0;
        if (flowCap > 0) {
            for (int ci = 0; ci < n && totalDelivered < flowCap; ci++) {
                for (Slot sinkSlot : slotsByConnector.get(ci)) {
                    if (totalDelivered >= flowCap || deliveredBy[ci] >= rated) {
                        break;
                    }
                    Integer sinkRole = roles.get(sinkSlot.pos.asLong());
                    if (sinkRole == null || sinkRole != ROLE_SINK || sinkSlot.receive <= 0) {
                        continue;
                    }
                    BlockPos npos = sinkSlot.pos;
                    Direction dir = sinkSlot.dir;
                    IEnergyStorage sink = energyAt(level, npos, dir.getOpposite());
                    if (sink == null || !sink.canReceive()) {
                        continue;
                    }
                    int room = Math.min(rated - deliveredBy[ci], flowCap - totalDelivered);
                    if (room <= 0) {
                        break;
                    }
                    int want = PowerConnectorRules.clampRequest(sink.receiveEnergy(room, true), room);
                    if (want <= 0) {
                        continue;
                    }
                    // 从本网各连接器的相邻 FE 源即时抽出 want（每连接器 ≤ 额定余量；每源方块每刻 ≤ 65,536）
                    // 只从 ROLE_SOURCE 方块抽，且跳过与受电方块同一位置（杜绝自环）。
                    int got = 0;
                    for (int cj = 0; cj < n && got < want; cj++) {
                        int pullRoom = Math.min(rated - pulledBy[cj], want - got);
                        if (pullRoom <= 0) {
                            continue;
                        }
                        BlockPos ps = net.get(cj);
                        for (Slot srcSlot : slotsByConnector.get(cj)) {
                            if (pullRoom <= 0 || got >= want) {
                                break;
                            }
                            Integer srcRole = roles.get(srcSlot.pos.asLong());
                            if (srcRole == null || srcRole != ROLE_SOURCE || srcSlot.extract <= 0) {
                                continue;
                            }
                            BlockPos spos = srcSlot.pos;
                            if (spos.equals(npos)) {
                                continue;
                            }
                            IEnergyStorage src = energyAt(level, spos, srcSlot.dir.getOpposite());
                            if (src == null || !src.canExtract()) {
                                continue;
                            }
                            int left = PowerConnectorRules.sourceBudgetLeft(
                                    PowerConnectorRules.FE_PORT_CAP, budget.pulledAt(spos.asLong()));
                            int allow = PowerConnectorRules.clampRequest(pullRoom, left);
                            if (allow <= 0) {
                                continue;
                            }
                            int g = src.extractEnergy(allow, false);
                            if (g > 0) {
                                pulledBy[cj] += g;
                                budget.add(spos.asLong(), g);
                                got += g;
                                pullRoom -= g;
                            }
                        }
                    }
                    if (got <= 0) {
                        continue;
                    }
                    int acc = sink.receiveEnergy(got, false);
                    deliveredBy[ci] += acc;
                    totalDelivered += acc;
                    int rest = got - acc;
                    // 极小概率兜底（同刻别的网络把受电端填满）：把剩余量改送本网其它受电方块，保证无损
                    for (int ck = 0; ck < n && rest > 0; ck++) {
                        for (Slot s2Slot : slotsByConnector.get(ck)) {
                            if (rest <= 0 || deliveredBy[ck] >= rated) {
                                break;
                            }
                            Integer r2Role = roles.get(s2Slot.pos.asLong());
                            if (r2Role == null || r2Role != ROLE_SINK || s2Slot.receive <= 0) {
                                continue;
                            }
                            BlockPos kpos = s2Slot.pos;
                            if (kpos.equals(npos)) {
                                continue;
                            }
                            IEnergyStorage s2 = energyAt(level, kpos, s2Slot.dir.getOpposite());
                            if (s2 == null || !s2.canReceive()) {
                                continue;
                            }
                            int r2 = s2.receiveEnergy(Math.min(rest, rated - deliveredBy[ck]), false);
                            if (r2 > 0) {
                                deliveredBy[ck] += r2;
                                totalDelivered += r2;
                                rest -= r2;
                            }
                        }
                    }
                }
            }
        }
        // ⑤ 回写读数：状态 / 每连接器送入量 / 抽出量
        boolean anySaturated = false;
        int maxFlow = 0;
        for (int i = 0; i < n; i++) {
            if (pulledBy[i] >= rated || deliveredBy[i] >= rated) {
                anySaturated = true;
            }
            maxFlow = Math.max(maxFlow, deliveredBy[i]);
        }
        PowerConnectorRules.State state = PowerConnectorRules.classify(true, totalSupply, totalDemand,
                maxFlow, rated, anySaturated);
        for (int i = 0; i < n; i++) {
            if (bes[i] != null) {
                bes[i].setRuntime(state, deliveredBy[i], pulledBy[i]);
            }
        }
    }
}
