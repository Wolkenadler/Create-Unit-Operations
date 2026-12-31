/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.rog.unit_operations.block.BatteryBlock;
import com.rog.unit_operations.block.BatteryStructure;
import com.rog.unit_operations.block.BatteryTier;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>储能电池多方块（方形截面 1×1 / 2×2 / 3×3 × 竖向任意高度）的结构管理器</b>
 * —— 设计定稿 {@code 预览/储能电池-20261229/设计.md} §5 / §6。
 *
 * <h2>🔴 事件驱动（无 ticker / 无 scheduleTick）</h2>
 * <ul>
 *   <li>放置（物品 {@code setPlacedBy} / 方块加载 {@code onLoad}）→ {@link #recomputeAt}；</li>
 *   <li>破坏（玩家 / 爆炸 / 命令 / 创造）→ {@link #onRemoved}（在 BE 被移除前由
 *       {@code BatteryBlock.onRemove} 调）；</li>
 *   <li>邻格变化时的视觉状态由 {@code BatteryBlock.updateShape} 只读调用
 *       {@link #shapeStateFor} 立即算出；涉及能量重排 / 对角块状态的变化由上面两条
 *       事件统一更新全连通块；</li>
 *   <li>全部静态方法都包在 {@link #enter()} / {@link #exit()} 重入闸里；能力被查询时
 *       若发现 controller 断链，也只补跑一次 {@link #recomputeAt}，不排 tick。</li>
 * </ul>
 *
 * <h2>🔴 能量池 vs 单块</h2>
 * <ul>
 *   <li>合法柱体（{@link BatteryStructure#analyze} 通过）⇒ 一个单元：选一个 controller
 *       BE 持有 {@code BatteryEnergyStorage}（{@link BatteryStructure#poolCapacity} ×N、
 *       maxIn/maxOut ×N，全部 long 不再 int 饱和）；其余块 {@code controllerPos} 指向它，
 *       {@code getEnergyStorage()} 交出同一个实例；</li>
 *   <li>非法连通块 ⇒ 每个方块都是独立单块（{@code controllerPos} = 自己、单块容量 /
 *       速率）；</li>
 *   <li>外观一律普通全方块（满立方，顶面平齐）：合并结构没有任何顶面凸起，也没有 BER；</li>
 *   <li>拆块份额 / 拆后分裂分配 / 放置溢出 clamp 的纯算术全在 {@link BatteryStructure}，
 *       这里只负责读写世界与 BE。</li>
 * </ul>
 *
 * <h2>🔴 守恒算法（world 层）</h2>
 * <ol>
 *   <li><b>拆一块</b>：{@code getDrops} 调 {@link #takeDropShare} 只记录份额
 *       {@code floor(S / N)}（不扣池；玩家生存路径原版先 onRemove 后 getDrops，爆炸先
 *       getDrops 后移除）；{@code onRemove} 统一从池里扣一次该份额（剩余 {@code S'}），再把
 *       剩余块按新形状分单元、按块数比例 {@link BatteryStructure#allocate} 分配（余数给原
 *       controller 所在单元；原 controller 被拆则给最小坐标单元）。</li>
 *   <li><b>放一块</b>：先把新块组件电量灌进它自己的 storage，再 {@link #recomputeAt}：
 *       合法 ⇒ 把连通块所有 BE 的 ownStored 求和灌进池（long 求和，超过池容量才夹取）；
 *       非法 ⇒ 相邻旧合法结构溶解按块数分配成单块、新块保留自己的电量。</li>
 *   <li><b>加载</b>：controller 的 NBT 带 {@code PoolBlocks} / {@code Members} / {@code Energy}
 *       （long；旧存档 int 也兼容读取），恢复池容量与全部成员坐标；{@code onLoad} 再按当前
 *       世界校验一次（旧存档单块各自带电、无 PoolBlocks ⇒ 合并成合法柱体时自动求和进池）。</li>
 * </ol>
 */
public final class BatteryStructureManager {

    /** 6 个面邻（BFS 顺序固定；本类确定性）。 */
    private static final Direction[] DIRS = Direction.values();

    /** 位置比较器：低 y → 低 x → 低 z（controller 选举 / 分裂主单元 / 组排序共用）。 */
    static final Comparator<BlockPos> POS_ORDER = Comparator.<BlockPos>comparingInt(BlockPos::getY)
            .thenComparingInt(BlockPos::getX)
            .thenComparingInt(BlockPos::getZ);

    /** 重入闸：防止能力查询 / 方块状态回调在结构重算中被递归触发。 */
    private static boolean running;

    private BatteryStructureManager() {
    }

    /** 尝试进入结构重算临界区（已在内部则返回 false）。 */
    static boolean enter() {
        if (running) {
            return false;
        }
        running = true;
        return true;
    }

    /** 退出结构重算临界区。 */
    static void exit() {
        running = false;
    }

    /** @return 当前是否正在结构重算中（供能力查询防递归）。 */
    public static boolean isRunning() {
        return running;
    }

    // ── 只读扫描（形状判定）────────────────────────────────────────────────

    /** 连通块扫描结果（合法时 members 是全部块；非法时可能提前终止，members 为空）。 */
    static final class Scan {
        final boolean valid;
        final List<BlockPos> members;
        final int side;
        final int height;

        Scan(boolean valid, List<BlockPos> members, int side, int height) {
            this.valid = valid;
            this.members = members;
            this.side = side;
            this.height = height;
        }
    }

    private static final Scan INVALID_SCAN = new Scan(false, List.of(), 0, 0);

    /**
     * 从 start 做同档 6 邻接 BFS；水平跨度一超过 3 立刻判非法并终止（大墙 / 长条不扫全图）。
     * 合法柱体的水平跨度必然 ≤3，BFS 会走完整个连通块并得到全部成员。
     *
     * @param level       世界
     * @param start       起点
     * @param block       本档方块（同 block id 才连通）
     * @param virtualStart true = 把 start 当作「已经是本档方块」（放置预览 / updateShape）
     */
    static Scan scan(LevelAccessor level, BlockPos start, BatteryBlock block, boolean virtualStart) {
        if (!virtualStart && !level.getBlockState(start).is(block)) {
            return INVALID_SCAN;
        }
        ArrayDeque<BlockPos> queue = new ArrayDeque<>();
        HashSet<BlockPos> seen = new HashSet<>();
        List<BlockPos> found = new ArrayList<>();
        BlockPos s = start.immutable();
        queue.add(s);
        seen.add(s);
        found.add(s);
        int minX = s.getX();
        int maxX = s.getX();
        int minZ = s.getZ();
        int maxZ = s.getZ();
        while (!queue.isEmpty()) {
            BlockPos p = queue.poll();
            for (Direction d : DIRS) {
                BlockPos n = p.relative(d);
                if (seen.contains(n)) {
                    continue;
                }
                if (!level.getBlockState(n).is(block)) {
                    continue;
                }
                BlockPos ni = n.immutable();
                seen.add(ni);
                found.add(ni);
                queue.add(ni);
                minX = Math.min(minX, ni.getX());
                maxX = Math.max(maxX, ni.getX());
                minZ = Math.min(minZ, ni.getZ());
                maxZ = Math.max(maxZ, ni.getZ());
                if (maxX - minX + 1 > BatteryStructure.MAX_SIDE
                        || maxZ - minZ + 1 > BatteryStructure.MAX_SIDE) {
                    return INVALID_SCAN;
                }
            }
        }
        int[][] arr = new int[found.size()][3];
        for (int i = 0; i < found.size(); i++) {
            BlockPos p = found.get(i);
            arr[i] = new int[] {p.getX(), p.getY(), p.getZ()};
        }
        BatteryStructure.Shape shape = BatteryStructure.analyze(arr);
        if (!shape.valid || shape.blocks != found.size()) {
            return INVALID_SCAN;
        }
        return new Scan(true, found, shape.side, shape.height);
    }

    /**
     * 放置预览（{@code getStateForPlacement} 用，只读）：把当前格虚拟当作本档方块，
     * 若（放置后）连通块是合法柱体 ⇒ 六位 = 该方向邻格是否同档；否则六位全 false。
     *
     * @param level 世界（客户端也可调用）
     * @param pos   将要放置的位置
     * @param block 本档方块
     * @param base  默认状态（六位 false）
     * @return 放置后的预测状态
     */
    public static BlockState previewPlacementState(Level level, BlockPos pos, BatteryBlock block, BlockState base) {
        Scan scan = scan(level, pos, block, true);
        BlockState out = base;
        for (Direction d : DIRS) {
            boolean conn = scan.valid && level.getBlockState(pos.relative(d)).is(block);
            out = out.setValue(BatteryBlock.property(d), conn);
        }
        return out;
    }

    /**
     * 只读算出某格应显示的连纹状态（{@code updateShape} 用）：
     * 该格所在连通块是合法柱体 ⇒ 六位 = 邻格同档；否则六位全 false。
     *
     * @param level 世界访问器（只读）
     * @param pos   本格
     * @param block 本档方块
     * @param state 当前状态
     * @return 目标状态（可能等于 state）
     */
    public static BlockState shapeStateFor(LevelAccessor level, BlockPos pos,
                                           BatteryBlock block, BlockState state) {
        Scan scan = scan(level, pos, block, true);
        BlockState out = state;
        for (Direction d : DIRS) {
            boolean conn = scan.valid && level.getBlockState(pos.relative(d)).is(block);
            if (out.getValue(BatteryBlock.property(d)) != conn) {
                out = out.setValue(BatteryBlock.property(d), conn);
            }
        }
        return out;
    }

    // ── 物品份额（拆下带电 / 创造中键）──────────────────────────────────────

    /**
     * 取出拆下块的应得份额（从 controller 池里扣掉），返回应写入物品组件的 FE。
     *
     * @param battery 被拆方块的 BE（服务端）
     * @return 份额（0 = 不写组件）
     */
    public static long takeDropShare(BatteryBlockEntity battery) {
        if (battery == null) {
            return 0L;
        }
        // 已预留（onRemove 先跑，玩家生存路径；或 getDrops 重复调用）→ 直接返回，不重复扣池。
        if (battery.dropReserved >= 0L) {
            return battery.dropReserved;
        }
        if (battery.getLevel() == null || battery.getLevel().isClientSide) {
            return 0L;
        }
        BatteryBlockEntity ctrl = battery.controllerBE();
        if (ctrl == null) {
            ctrl = battery;
        }
        int n = ctrl.structureSize();
        if (n < 1 || !ctrl.controllerPos().equals(ctrl.getBlockPos())) {
            n = 1;
        }
        long stored = ctrl.ownStored();
        long share = Math.min(BatteryStructure.removedShare(stored, n), (long) battery.tier().capacity());
        // 🔴 这里只记录份额、不扣池：实际扣除统一在 onRemoved 里做一次（见 dropReserved 注释）。
        battery.dropReserved = share;
        return share;
    }

    /**
     * 创造中键复制份额（不扣池）：独立块 = 全部存量；合并块 = floor(S / N)。
     *
     * @param battery BE
     * @return 应写入物品组件的 FE（0 = 不写）
     */
    public static long shareForClone(BatteryBlockEntity battery) {
        if (battery == null) {
            return 0L;
        }
        BatteryBlockEntity ctrl = battery.controllerBE();
        if (ctrl == null) {
            ctrl = battery;
        }
        int n = ctrl.controllerPos().equals(ctrl.getBlockPos()) ? ctrl.structureSize() : 1;
        if (n < 1) {
            n = 1;
        }
        return Math.min((long) battery.tier().capacity(),
                BatteryStructure.removedShare(ctrl.ownStored(), n));
    }

    // ── 放置 / 加载重算 ────────────────────────────────────────────────────

    /**
     * 以 {@code pos} 为起点重算连通块：合法 ⇒ 合并 / 重排成共享池；非法 ⇒ 相邻旧合法
     * 结构溶解成独立单块（新块保留自身组件电量）。幂等；由 setPlacedBy / onLoad /
     * controller 断链兜底调用。
     *
     * @param level 服务端世界
     * @param pos   发生变化的方块位置（必须是本档电池）
     */
    public static void recomputeAt(Level level, BlockPos pos) {
        if (level == null || level.isClientSide) {
            return;
        }
        if (!enter()) {
            return;
        }
        try {
            BlockState state = level.getBlockState(pos);
            if (!(state.getBlock() instanceof BatteryBlock block)) {
                return;
            }
            BatteryTier tier = block.tier();
            // 合法柱体水平半径 ≤2；若附近 5×5 里有区块尚未加载，形状无法确定（跨区块加载中）→
            // 先不动，等该区块加载后它的 BE onLoad 再统一重算（避免把合法柱体误判成局部非法）。
            for (int dx = -2; dx <= 2; dx++) {
                for (int dz = -2; dz <= 2; dz++) {
                    if (!level.hasChunkAt(pos.offset(dx, 0, dz))) {
                        return;
                    }
                }
            }
            BatteryBlockEntity selfBe = level.getBlockEntity(pos) instanceof BatteryBlockEntity b ? b : null;
            // 成员所在区块先加载、controller 所在区块尚未加载：保留 controller 链接，等 controller 的
            // onLoad（或下次事件）再一起校验，避免把成员误判成孤立单块。
            if (selfBe != null) {
                BlockPos cp = selfBe.controllerPos();
                if (cp != null && !cp.equals(pos) && selfBe.controllerBE() == null
                        && level.getBlockState(cp).is(block)) {
                    return;
                }
            }
            LinkedHashMap<BlockPos, BatteryBlockEntity> oldUnits =
                    collectOldUnits(level, pos, block, selfBe);
            Scan scan = scan(level, pos, block, false);
            if (scan.valid) {
                List<BatteryBlockEntity> bes = new ArrayList<>(scan.members.size());
                for (BlockPos m : scan.members) {
                    if (!(level.getBlockEntity(m) instanceof BatteryBlockEntity b) || b.tier() != tier) {
                        return; // 成员 BE 尚未就绪（区块加载中）→ 保持原状，下次事件 / onLoad 再算
                    }
                    bes.add(b);
                }
                long total = 0L;
                for (BatteryBlockEntity b : bes) {
                    total += b.ownStored();
                }
                long cap = BatteryStructure.poolCapacity(tier.capacity(), scan.members.size());
                long stored = Math.min(total, cap);
                BlockPos preferred = pickPreferredController(oldUnits, new HashSet<>(scan.members));
                applyGroup(level, block, tier, scan.members, true, stored, preferred);
                return;
            }
            // ── 非法分支：相邻（含自身旧单元）的合法柱体全部溶解为独立单块 ──────
            Set<BlockPos> handled = new HashSet<>();
            for (BatteryBlockEntity ctrl : oldUnits.values()) {
                int oldSize = ctrl.structureSize();
                List<BlockPos> members = new ArrayList<>(ctrl.poolMembers());
                if (oldSize <= 1 || members.size() != oldSize) {
                    continue;
                }
                // 校验成员当前仍是同档方块且 BE 就绪
                List<BatteryBlockEntity> bes = new ArrayList<>();
                boolean ok = true;
                for (BlockPos m : members) {
                    if (!level.getBlockState(m).is(block)
                            || !(level.getBlockEntity(m) instanceof BatteryBlockEntity b)
                            || b.tier() != tier) {
                        ok = false;
                        break;
                    }
                    bes.add(b);
                }
                if (!ok) {
                    continue;
                }
                long totalLong = 0L;
                for (BatteryBlockEntity b : bes) {
                    totalLong += b.ownStored();
                    b.clearOwnStored();
                }
                int n = members.size();
                int[] sizes = new int[n];
                java.util.Arrays.fill(sizes, 1);
                int primary = Math.max(0, members.indexOf(ctrl.getBlockPos()));
                long[] alloc = BatteryStructure.allocate(totalLong,
                        tier.capacity(), sizes, primary);
                for (int i = 0; i < n; i++) {
                    BlockPos m = members.get(i);
                    applyGroup(level, block, tier, List.of(m), false, alloc[i], m);
                    handled.add(m);
                }
            }
            // 新放置（或未被上面处理的自身）保持独立单块：保留自己 storage 里的组件电量
            if (!handled.contains(pos) && selfBe != null) {
                long own = tier.clampCharge(selfBe.ownStored());
                selfBe.clearOwnStored();
                applyGroup(level, block, tier, List.of(pos), false, own, pos);
            }
        } finally {
            exit();
        }
    }

    // ── 拆除重算（在 BE 被 super.onRemove 移除前调用）───────────────────────

    /**
     * 方块被移除（变成非本档方块 / 空气）时的能量守恒与结构重算。
     *
     * <p>🔴 此时 {@code level.getBlockState(pos)} 已经是新状态（空气等），但旧 BE
     * 仍在 chunk 的 blockEntities 表里（{@code super.onRemove} 才 removeBlockEntity）。
     *
     * @param level     服务端世界
     * @param pos       被拆位置
     * @param oldBlock  旧方块（本档 BatteryBlock）
     * @param oldBe     旧 BE（尚未移除）
     */
    public static void onRemoved(Level level, BlockPos pos, BatteryBlock oldBlock, BatteryBlockEntity oldBe) {
        if (level == null || level.isClientSide || oldBlock == null || oldBe == null) {
            return;
        }
        if (!enter()) {
            return;
        }
        try {
            BatteryTier tier = oldBlock.tier();
            BlockPos oldCtrlPos = oldBe.controllerPos() == null ? pos : oldBe.controllerPos();
            boolean selfCtrl = oldCtrlPos.equals(pos);
            BatteryBlockEntity oldCtrl = oldBe;
            if (!selfCtrl) {
                BlockEntity c = level.getBlockEntity(oldCtrlPos);
                oldCtrl = (c instanceof BatteryBlockEntity b && b.tier() == tier) ? b : null;
            }
            int oldSize = oldCtrl != null ? oldCtrl.structureSize() : 1;
            List<BlockPos> oldMembers = new ArrayList<>();
            if (oldCtrl != null) {
                oldMembers.addAll(oldCtrl.poolMembers());
            }
            if (oldMembers.isEmpty()) {
                oldMembers.add(oldCtrlPos);
            }
            boolean oldPrism = oldSize > 1 && oldMembers.size() == oldSize;
            // ── 预留被拆块份额并从池里扣一次（玩家生存：onRemove 先跑 → 这里算；爆炸：getDrops 先跑 → 已记录）──
            long share;
            if (oldBe.dropReserved >= 0L) {
                share = oldBe.dropReserved;
            } else {
                BatteryBlockEntity holderForShare = oldCtrl != null ? oldCtrl : oldBe;
                int n = oldPrism ? oldSize : 1;
                share = Math.min(BatteryStructure.removedShare(holderForShare.ownStored(), Math.max(1, n)),
                        (long) tier.capacity());
                oldBe.dropReserved = share;
            }
            BatteryBlockEntity holder = oldCtrl != null ? oldCtrl : oldBe;
            if (share > 0L) {
                holder.setOwnStoredRaw(Math.max(0L, holder.ownStored() - share));
            }
            long carried = oldBe.ownStored();
            oldBe.clearOwnStored();
            if (oldPrism) {
                redistributeAfterRemoval(level, pos, oldBlock, tier, oldCtrlPos, oldMembers, carried);
            } else {
                // 旧块独立（或合法单块）：能量已由 getDrops 的 share 全部写进物品（N=1），
                // 创造不掉落时随拆除消失。只需重算同档邻居的连通块 —— 若移除“多余块”后
                // 剩下的是合法柱体，就合并它们的存量。
                Set<BlockPos> visited = new HashSet<>();
                for (Direction d : DIRS) {
                    BlockPos n = pos.relative(d);
                    if (visited.contains(n) || !level.getBlockState(n).is(oldBlock)) {
                        continue;
                    }
                    Scan scan = scan(level, n, oldBlock, false);
                    if (!scan.valid) {
                        visited.add(n);
                        continue;
                    }
                    visited.addAll(scan.members);
                    List<BatteryBlockEntity> bes = new ArrayList<>();
                    boolean ok = true;
                    for (BlockPos m : scan.members) {
                        if (level.getBlockEntity(m) instanceof BatteryBlockEntity b && b.tier() == tier) {
                            bes.add(b);
                        } else {
                            ok = false;
                            break;
                        }
                    }
                    if (!ok) {
                        continue;
                    }
                    long total = 0L;
                    for (BatteryBlockEntity b : bes) {
                        total += b.ownStored();
                    }
                    long cap = BatteryStructure.poolCapacity(tier.capacity(), scan.members.size());
                    long stored = Math.min(total, cap);
                    BlockPos preferred = null;
                    for (BatteryBlockEntity b : bes) {
                        if (b.structureSize() > 1 && b.controllerPos().equals(b.getBlockPos())
                                && scan.members.contains(b.getBlockPos())) {
                            if (preferred == null || POS_ORDER.compare(b.getBlockPos(), preferred) < 0) {
                                preferred = b.getBlockPos().immutable();
                            }
                        }
                    }
                    applyGroup(level, oldBlock, tier, scan.members, true, stored, preferred);
                }
            }
            oldBe.clearOwnStored();
        } finally {
            exit();
        }
    }

    /**
     * 旧合法柱体拆掉一块后：剩余块按新形状分单元（合法柱体一个单元 / 非法连通块每块独立），
     * 剩余总存量（carried + 剩余 BE 的 ownStored）按块数比例分配，余数按主单元优先。
     */
    private static void redistributeAfterRemoval(Level level, BlockPos removedPos, BatteryBlock oldBlock,
                                                 BatteryTier tier, BlockPos oldCtrlPos,
                                                 List<BlockPos> oldMembers, long carried) {
        List<BlockPos> remaining = new ArrayList<>();
        for (BlockPos p : oldMembers) {
            if (p.equals(removedPos)) {
                continue;
            }
            if (level.getBlockState(p).is(oldBlock)
                    && level.getBlockEntity(p) instanceof BatteryBlockEntity b && b.tier() == tier) {
                remaining.add(p);
            }
        }
        if (remaining.isEmpty()) {
            return;
        }
        long totalLong = carried;
        List<BatteryBlockEntity> remBes = new ArrayList<>(remaining.size());
        for (BlockPos p : remaining) {
            BatteryBlockEntity b = (BatteryBlockEntity) level.getBlockEntity(p);
            remBes.add(b);
            totalLong += b.ownStored();
            b.clearOwnStored();
        }
        // 在 remaining 集合内做 6 邻接连通分量（不跨过已消失的 removedPos）
        List<List<BlockPos>> comps = connectedComponentsWithin(remaining);
        List<Group> groups = new ArrayList<>();
        for (List<BlockPos> comp : comps) {
            BatteryStructure.Shape shape = analyzePositions(comp);
            if (shape.valid) {
                groups.add(new Group(new ArrayList<>(comp), true));
            } else {
                for (BlockPos p : comp) {
                    groups.add(new Group(new ArrayList<>(List.of(p)), false));
                }
            }
        }
        groups.sort((a, b) -> POS_ORDER.compare(a.minPos(), b.minPos()));
        int[] sizes = new int[groups.size()];
        int primary = 0;
        boolean foundCtrl = false;
        for (int i = 0; i < groups.size(); i++) {
            sizes[i] = groups.get(i).members.size();
            if (groups.get(i).members.contains(oldCtrlPos)) {
                primary = i;
                foundCtrl = true;
            }
        }
        long[] alloc = BatteryStructure.allocate(totalLong,
                tier.capacity(), sizes, foundCtrl ? primary : 0);
        for (int i = 0; i < groups.size(); i++) {
            Group g = groups.get(i);
            BlockPos pref = g.members.contains(oldCtrlPos) ? oldCtrlPos : null;
            applyGroup(level, oldBlock, tier, g.members, g.valid, alloc[i], pref);
        }
    }

    /** 拆后剩余单元（成员 + 是否合法柱体）。 */
    private static final class Group {
        final List<BlockPos> members;
        final boolean valid;

        Group(List<BlockPos> members, boolean valid) {
            this.members = members;
            this.valid = valid;
        }

        BlockPos minPos() {
            BlockPos min = members.get(0);
            for (BlockPos p : members) {
                if (POS_ORDER.compare(p, min) < 0) {
                    min = p;
                }
            }
            return min;
        }
    }

    private static List<List<BlockPos>> connectedComponentsWithin(List<BlockPos> positions) {
        HashSet<BlockPos> set = new HashSet<>(positions);
        HashSet<BlockPos> seen = new HashSet<>();
        List<List<BlockPos>> out = new ArrayList<>();
        for (BlockPos start : positions) {
            if (!seen.add(start)) {
                continue;
            }
            List<BlockPos> comp = new ArrayList<>();
            ArrayDeque<BlockPos> q = new ArrayDeque<>();
            q.add(start);
            while (!q.isEmpty()) {
                BlockPos p = q.poll();
                comp.add(p);
                for (Direction d : DIRS) {
                    BlockPos n = p.relative(d);
                    if (set.contains(n) && seen.add(n)) {
                        q.add(n);
                    }
                }
            }
            out.add(comp);
        }
        return out;
    }

    private static BatteryStructure.Shape analyzePositions(List<BlockPos> positions) {
        int[][] arr = new int[positions.size()][3];
        for (int i = 0; i < positions.size(); i++) {
            BlockPos p = positions.get(i);
            arr[i] = new int[] {p.getX(), p.getY(), p.getZ()};
        }
        return BatteryStructure.analyze(arr);
    }

    // ── 旧单元收集 / 应用 ──────────────────────────────────────────────────

    private static LinkedHashMap<BlockPos, BatteryBlockEntity> collectOldUnits(Level level, BlockPos pos,
                                                                              BatteryBlock block,
                                                                              BatteryBlockEntity selfBe) {
        LinkedHashMap<BlockPos, BatteryBlockEntity> out = new LinkedHashMap<>();
        collectOne(out, selfBe);
        for (Direction d : DIRS) {
            BlockPos n = pos.relative(d);
            if (level.getBlockState(n).is(block)) {
                if (level.getBlockEntity(n) instanceof BatteryBlockEntity b) {
                    collectOne(out, b);
                }
            }
        }
        return out;
    }

    private static void collectOne(Map<BlockPos, BatteryBlockEntity> out, BatteryBlockEntity be) {
        if (be == null) {
            return;
        }
        BatteryBlockEntity ctrl = be.controllerBE();
        if (ctrl == null) {
            ctrl = be;
        }
        out.putIfAbsent(ctrl.getBlockPos().immutable(), ctrl);
    }

    private static BlockPos pickPreferredController(Map<BlockPos, BatteryBlockEntity> oldUnits,
                                                    Set<BlockPos> memberSet) {
        BlockPos pref = null;
        for (BatteryBlockEntity ctrl : oldUnits.values()) {
            if (ctrl.structureSize() > 1 && ctrl.poolMembers().size() == ctrl.structureSize()
                    && memberSet.contains(ctrl.getBlockPos())) {
                if (pref == null || POS_ORDER.compare(ctrl.getBlockPos(), pref) < 0) {
                    pref = ctrl.getBlockPos().immutable();
                }
            }
        }
        return pref;
    }

    /**
     * 把一个单元写进世界：选 controller（优先 preferred，否则最小坐标），配置控制器 / 成员
     * 的 storage（容量 / 速率 ×N 饱和）、controllerPos、成员坐标表；再更新视觉连通位、
     * 失效能力缓存、同步客户端、刷新比较器。
     *
     * @return 全部成员 BE 就绪并写入成功
     */
    private static boolean applyGroup(Level level, BatteryBlock block, BatteryTier tier,
                                      List<BlockPos> rawMembers, boolean validPrism,
                                      long stored, BlockPos preferredCtrl) {
        List<BlockPos> members = new ArrayList<>(rawMembers.size());
        for (BlockPos p : rawMembers) {
            members.add(p.immutable());
        }
        members.sort(POS_ORDER);
        int n = members.size();
        if (n == 0) {
            return false;
        }
        BlockPos ctrlPos = (preferredCtrl != null && members.contains(preferredCtrl))
                ? preferredCtrl.immutable() : members.get(0);
        List<BatteryBlockEntity> bes = new ArrayList<>(n);
        for (BlockPos p : members) {
            if (!(level.getBlockEntity(p) instanceof BatteryBlockEntity be) || be.tier() != tier) {
                return false;
            }
            bes.add(be);
        }
        long cap = BatteryStructure.poolCapacity(tier.capacity(), n);
        long maxIn = BatteryStructure.poolRate(tier.maxIn(), n);
        long maxOut = BatteryStructure.poolRate(tier.maxOut(), n);
        long clamped = Math.max(0L, Math.min(cap, stored));
        BatteryBlockEntity ctrl = null;
        for (int i = 0; i < n; i++) {
            if (members.get(i).equals(ctrlPos)) {
                ctrl = bes.get(i);
            }
        }
        if (ctrl == null) {
            return false;
        }
        if (n == 1) {
            ctrl.configureAsSingle(clamped);
        } else {
            ctrl.configureAsController(n, cap, maxIn, maxOut, clamped, members);
            for (int i = 0; i < n; i++) {
                if (bes.get(i) != ctrl) {
                    bes.get(i).configureAsMember(ctrlPos, n);
                }
            }
        }
        // 视觉连通位：合法柱体 = 同档邻格才连；非法单元（单块）全 false
        for (int i = 0; i < n; i++) {
            updateVisual(level, members.get(i), block, validPrism);
        }
        // 能力缓存失效 + 同步 + 比较器 / 落盘标记
        for (int i = 0; i < n; i++) {
            BlockPos p = members.get(i);
            BatteryBlockEntity be = bes.get(i);
            level.invalidateCapabilities(p);
            BlockState st = be.getBlockState();
            level.sendBlockUpdated(p, st, st, Block.UPDATE_CLIENTS);
            be.setChanged();
        }
        return true;
    }

    /**
     * 把某格的六个连纹位改成目标值（只在本档方块上操作；用 UPDATE_CLIENTS |
     * UPDATE_KNOWN_SHAPE，避免触发邻居 updateShape 级联）。
     */
    private static void updateVisual(Level level, BlockPos pos, BatteryBlock block, boolean valid) {
        BlockState cur = level.getBlockState(pos);
        if (!cur.is(block)) {
            return;
        }
        BlockState next = cur;
        for (Direction d : DIRS) {
            boolean conn = valid && level.getBlockState(pos.relative(d)).is(block);
            if (next.getValue(BatteryBlock.property(d)) != conn) {
                next = next.setValue(BatteryBlock.property(d), conn);
            }
        }
        if (!next.equals(cur)) {
            level.setBlock(pos, next, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
        }
    }
}
