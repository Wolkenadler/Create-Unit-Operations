/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.multiblock.MachineCell;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MachineSpecs;
import com.rog.unit_operations.multiblock.MultiblockController;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import net.neoforged.neoforge.event.level.PistonEvent;

import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.Set;

/**
 * <b>多方块机器的全局「结构件被放 / 拆」通知</b>（2026-11-24 试点）。
 *
 * <h2>🔴 为什么需要它（而不是只靠端口 / 控制器自己的钩子）</h2>
 * 磁压机试点<b>复用</b> Create / 原版的方块当结构件（{@code industrial_iron_block} /
 * {@code andesite_casing} / {@code glass}）。这些方块不是我们的类，
 * <b>没有</b> {@code onPlace} / {@code onRemove} 可以挂 —— 玩家在离控制器 1~2 格远
 * 的地方拆掉一格，控制器的 {@code neighborChanged} 也收不到。没有这条全局事件，
 * 机器要等 BE 的低频兜底（5 秒）才会停机，违反「拆任意结构格 ⇒ 停机」。
 *
 * <h2>🔴 为什么只扫一个小盒子，不扫全图</h2>
 * 本批布局 5×3×3、控制器在机体内，任一结构格到控制器的最大水平距离 ≤ 2、
 * 垂直 ≤ 2。⇒ 以被放 / 拆的那一格为中心扫 {@code 5×5×5} 就能覆盖所有可能归属的
 * 控制器。每次方块事件最多 125 次 {@code getBlockEntity}，<b>只在玩家放 / 拆时发生</b>，
 * 不是每 tick 扫描。
 *
 * <p>🔴 找到控制器就<b>只置一个 boolean</b>（{@code scheduleStructureValidation}），
 * 不在这里判归属 / 不在这里读布局。真正核对在 BE 的下一个 tick 里做；
 * 相邻两台机器都会被通知，但各自按自己的布局表核对，错的自然核不过。
 *
 * <h2>🔴 它覆盖什么 / 覆盖不到什么</h2>
 * <ul>
 *   <li><b>玩家 / 实体放拆</b>：{@code BreakEvent} / {@code EntityPlaceEvent}；</li>
 *   <li><b>爆炸</b>：{@link ExplosionEvent.Detonate} 批量去重；</li>
 *   <li><b>活塞推 / 拉</b>：{@link PistonEvent.Post} 只查活塞正前方那一格；</li>
 *   <li><b>其它模组直接改方块</b>：没有通用事件，靠各控制器每
 *       {@link MultiblockController#WATCHDOG_TICKS}（1 秒）的兜底重验。</li>
 * </ul>
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public final class MachineStructureEvents {

    private MachineStructureEvents() {
    }

    /**
     * 结构格到控制器的最大水平距离。
     * <p>2026-12-27 晶体管计算机改 32×5×15 异形单柜阵（控制器 authored (15,1,14)）：
     * 最远结构格 dx = max(15, 31−15) = 16、dz = max(14, 14−14) = 14 ⇒ 取 16
     * （覆盖其它机器原 9×5×4 / 7×5 等布局）。
     */
    private static final int RADIUS_XZ = 16;
    /**
     * 结构格到控制器的最大垂直距离。
     * <p>直拉单晶炉 5×5×8：控制器在 y=0，最高结构格 y=7 ⇒ 取 7。
     */
    private static final int RADIUS_Y = 7;

    /**
     * <b>所有机器布局里出现过的方块 id</b>（端口 / 控制器 / 结构件；<b>不含空气</b>）。
     * <p>🔴 先做这个字符串预筛再扫附近控制器：玩家在世界里挖泥土 / 放石头时，
     * 根本不该为多方块花 16,335 次 {@code getBlockEntity}。只有「动的是机器的结构件」
     * 才值得扫。表来自同一份 {@link MachineSpecs#ALL}，不会与布局漂移。
     * <p>🔴 2026-12-28：{@code minecraft:air} 从触发集合剔除。布局里的「必需空气」格
     * 会让空气进入 acceptedIds ⇒ 活塞收回 / 爆炸把结构格的空气变回来时也会触发
     * 16,335 格扫描，但空气根本不是结构件，触发毫无意义。
     */
    private static final Set<String> STRUCTURE_IDS = buildStructureIds();

    private static Set<String> buildStructureIds() {
        Set<String> ids = new LinkedHashSet<>();
        for (MachineSpec spec : MachineSpecs.ALL) {
            for (MachineCell cell : spec.cells()) {
                for (String id : cell.acceptedIds()) {
                    if (MachineSpec.AIR_ID.equals(id)) {
                        continue;
                    }
                    ids.add(id);
                }
            }
        }
        return Set.copyOf(ids);
    }

    /** 玩家 / 实体<b>拆</b>方块 ⇒ 附近控制器排一次结构核对。 */
    @SubscribeEvent
    public static void onBlockBreak(BlockEvent.BreakEvent event) {
        if (event.getLevel() instanceof Level level) {
            // 🔴 用 event.getState()，不要在 level 里再读一次：BreakEvent 可能在
            //    方块真正移除前 / 后被别的事件链处理，读世界不如直接读事件携带的状态。
            notifyNearbyControllers(level, event.getPos(), event.getState());
        }
    }

    /** 玩家 / 实体<b>放</b>方块 ⇒ 附近控制器排一次结构核对（补全机器）。 */
    @SubscribeEvent
    public static void onBlockPlace(BlockEvent.EntityPlaceEvent event) {
        if (event.getLevel() instanceof Level level) {
            // 同理：EntityPlaceEvent 的 getPlacedBlock() 是「即将/已经放下的状态」，
            // 不依赖 level 此刻是否已经写入。
            notifyNearbyControllers(level, event.getPos(), event.getPlacedBlock());
        }
    }

    /**
     * <b>爆炸</b>：一次收集所有受影响的结构格，去重后只给每个控制器排一次核对。
     * <p>不逐格扫 5×5×5 再扫下一格 —— 先把受影响位置去重，再收集控制器位置，
     * 最后统一 schedule；开销只在爆炸发生的那一瞬，不在每 tick。
     */
    @SubscribeEvent
    public static void onExplosion(ExplosionEvent.Detonate event) {
        if (!(event.getLevel() instanceof Level level) || level.isClientSide) {
            return;
        }
        Set<BlockPos> structurePositions = new HashSet<>();
        for (BlockPos pos : event.getAffectedBlocks()) {
            if (!level.isLoaded(pos)) {
                continue;
            }
            BlockState state = level.getBlockState(pos);
            if (STRUCTURE_IDS.contains(idOf(state))) {
                structurePositions.add(pos.immutable());
            }
        }
        notifyNearbyControllers(level, structurePositions);
    }

    /**
     * <b>活塞</b>：只检查活塞正前方那一格（推 / 拉实际作用的方块）。
     * 那一格是结构件才扫附近控制器；不是就立即返回。活塞事件可能很频繁，
     * 所以不做无条件的 5×5×5 扫描。
     */
    @SubscribeEvent
    public static void onPiston(PistonEvent.Post event) {
        if (!(event.getLevel() instanceof Level level) || level.isClientSide) {
            return;
        }
        BlockPos front = event.getFaceOffsetPos();
        if (!level.isLoaded(front)) {
            return;
        }
        BlockState state = level.getBlockState(front);
        if (STRUCTURE_IDS.contains(idOf(state))) {
            notifyNearbyControllers(level, front, state);
        }
    }

    /**
     * 以 {@code pos} 为中心扫 {@code 5×5×5}，给每个 {@link MultiblockController}
     * 排一次核对。只置 boolean，不做任何布局读取。
     */
    private static void notifyNearbyControllers(Level level, BlockPos pos, BlockState state) {
        if (level == null || level.isClientSide || pos == null || state == null) {
            return;
        }
        // 🔴 预筛：动的不是任何布局表里的方块 ⇒ 与多方块无关，直接返回。
        if (!STRUCTURE_IDS.contains(idOf(state))) {
            return;
        }
        Set<BlockPos> controllers = new HashSet<>();
        collectNearbyControllers(level, pos, controllers);
        schedule(level, controllers);
    }

    /**
     * <b>批量版</b>：爆炸一次可能影响很多格；先去重受影响位置，再统一收集控制器，
     * 最后每个控制器只 schedule 一次。没有这一步，一场大爆炸会把同一条扫描盒
     * 扫几十遍。
     * <p>🔴 2026-12-28：跨位置共享 {@code visited} 坐标集合，同一候选控制器格
     * 一场爆炸只 {@code getBlockEntity} 一次（受影响结构格很多时避免乘法级重复）。
     */
    private static void notifyNearbyControllers(Level level, Set<BlockPos> positions) {
        if (level == null || level.isClientSide || positions == null || positions.isEmpty()) {
            return;
        }
        Set<BlockPos> controllers = new HashSet<>();
        Set<Long> visited = new HashSet<>();
        for (BlockPos pos : positions) {
            collectNearbyControllers(level, pos, controllers, visited);
        }
        schedule(level, controllers);
    }

    private static void collectNearbyControllers(Level level, BlockPos pos,
                                                 Set<BlockPos> out) {
        collectNearbyControllers(level, pos, out, null);
    }

    /**
     * 扫描以 {@code pos} 为中心、半径 {@link #RADIUS_XZ}/{@link #RADIUS_Y} 的盒子里的
     * {@link MultiblockController}。
     *
     * <p>🔴 2026-12-28 性能修复：1.21.1 的 {@code Level.getBlockEntity} 对未加载区块会
     * 走 {@code getChunkAt} 同步加载 / 生成区块（冷区块可达百毫秒级）。这里：
     * <ol>
     *   <li>先把扫描范围覆盖到的区块列（最多 3×3）查一次 {@code level.hasChunk}，
     *       未加载的整列直接跳过；</li>
     *   <li>Y 裁到世界可建高度内；</li>
     *   <li>批量（爆炸）时用 {@code visited} 去重已测过的坐标。</li>
     * </ol>
     * 找到控制器后置的标记语义与之前完全一致（只 scheduleStructuralValidation）。
     *
     * @param visited 非 null 时记录已测坐标（{@link BlockPos#asLong()}），跨位置去重
     */
    private static void collectNearbyControllers(Level level, BlockPos pos,
                                                 Set<BlockPos> out,
                                                 Set<Long> visited) {
        int baseX = pos.getX();
        int baseY = pos.getY();
        int baseZ = pos.getZ();
        int minCx = (baseX - RADIUS_XZ) >> 4;
        int maxCx = (baseX + RADIUS_XZ) >> 4;
        int minCz = (baseZ - RADIUS_XZ) >> 4;
        int maxCz = (baseZ + RADIUS_XZ) >> 4;
        int nx = maxCx - minCx + 1;
        int nz = maxCz - minCz + 1;
        boolean[] chunkLoaded = new boolean[nx * nz];
        boolean anyLoaded = false;
        for (int cx = 0; cx < nx; cx++) {
            for (int cz = 0; cz < nz; cz++) {
                boolean loaded = level.hasChunk(minCx + cx, minCz + cz);
                chunkLoaded[cx * nz + cz] = loaded;
                anyLoaded |= loaded;
            }
        }
        if (!anyLoaded) {
            return;
        }
        int minY = Math.max(level.getMinBuildHeight(), baseY - RADIUS_Y);
        int maxY = Math.min(level.getMaxBuildHeight() - 1, baseY + RADIUS_Y);
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        for (int dx = -RADIUS_XZ; dx <= RADIUS_XZ; dx++) {
            int x = baseX + dx;
            int cx = (x >> 4) - minCx;
            for (int dz = -RADIUS_XZ; dz <= RADIUS_XZ; dz++) {
                int z = baseZ + dz;
                int cz = (z >> 4) - minCz;
                if (!chunkLoaded[cx * nz + cz]) {
                    continue;
                }
                for (int dy = -RADIUS_Y; dy <= RADIUS_Y; dy++) {
                    int y = baseY + dy;
                    if (y < minY || y > maxY) {
                        continue;
                    }
                    cursor.set(x, y, z);
                    if (visited != null && !visited.add(cursor.asLong())) {
                        continue;
                    }
                    if (level.getBlockEntity(cursor) instanceof MultiblockController) {
                        out.add(cursor.immutable());
                    }
                }
            }
        }
    }

    private static void schedule(Level level, Set<BlockPos> controllerPositions) {
        for (BlockPos pos : controllerPositions) {
            if (level.getBlockEntity(pos) instanceof MultiblockController controller) {
                controller.scheduleStructureValidation();
            }
        }
    }

    private static String idOf(BlockState state) {
        return BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString();
    }
}
