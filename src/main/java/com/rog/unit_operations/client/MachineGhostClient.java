/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.ByteBufferBuilder;
import com.mojang.blaze3d.vertex.PoseStack;
import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.MachineGhostRequests;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.multiblock.MachineGhostPlan;
import com.rog.unit_operations.multiblock.MachineGhostPlan.GhostCell;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MachineSpecs;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.BlockRenderDispatcher;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;
import net.neoforged.neoforge.client.model.data.ModelData;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/**
 * <b>中控台放下后的「多方块虚影预览」—— 纯客户端视觉</b>。
 *
 * <h2>🔴 它做什么 / 不做什么</h2>
 * 玩家放下任意一台机器的中控台后，在周围用<b>半透明方块</b>显示这台机器
 * {@code MachineSpec} 里还缺的方块，15 秒后自动消失。
 * <ul>
 *   <li>不做服务端逻辑、不发网络包、不生成真方块；</li>
 *   <li>不显示方块名字 / tooltip / 实体名 —— 虚影不是 {@code BlockEntity}，
 *       Jade 之类也不会认领它；</li>
 *   <li>不保证虚影位置与最终成型完全一致（它只是「缺什么」的视觉提示）。</li>
 * </ul>
 *
 * <h2>🔴 为什么触发要靠「客户端扫描」而不是只靠 onPlace</h2>
 * 原版 {@code Block.onPlace} 只在<b>服务端</b>调用
 * （{@code LevelChunk#setBlockState} 里 {@code if (!this.level.isClientSide ...)}）。
 * 四个中控台方块里的 {@link MachineGhostRequests#request} 因此属于「公共路径」，
 * 保留它不代表客户端会收到。真正可靠的触发是本类每 10 tick 扫一次
 * 玩家周围 9×9×9：<b>新出现</b>的中控台（不在 {@link #KNOWN_CONSOLE_POSITIONS} 里）
 * 就激活。第一次扫描只做种子、不触发 —— 避免进世界时把脚边已有的中控台
 * 全部弹一遍虚影。
 *
 * <h2>🔴 性能口径</h2>
 * <ul>
 *   <li>扫描：每 10 tick 一次，9×9×9 = 729 次 {@code getBlockState}，可忽略；</li>
 *   <li>重算缺格：激活后每 10 tick 一次，只查客户端已加载的格；</li>
 *   <li>渲染：每帧只遍历缓存好的缺格表，不扫世界；只画相机 32 格内、
 *       已加载的格，最多 200 格。</li>
 * </ul>
 *
 * <h2>🔴 为什么整个类带 {@code value = Dist.CLIENT}</h2>
 * 本类常量池里全是 {@code net.minecraft.client.*}。少了 {@code Dist.CLIENT}，
 * 专服也会加载它 ⇒ {@code NoClassDefFoundError}（详见 {@link ClientSetup} 的类 javadoc）。
 */
@EventBusSubscriber(modid = UnitOperations.MODID, value = Dist.CLIENT)
public final class MachineGhostClient {

    /** 放下后自动显示多久：300 tick = 15 秒。 */
    private static final int SHOW_TICKS = 300;
    /** 缺格重算间隔（tick）。 */
    private static final int RECOMPUTE_TICKS = 10;
    /** 兜底扫描间隔（tick）。 */
    private static final int SCAN_INTERVAL_TICKS = 10;
    /** 兜底扫描半径（9×9×9 ⇒ 4）。 */
    private static final int SCAN_RADIUS = 4;
    /** 激活距离上限（格）。 */
    private static final int ACTIVATE_RADIUS = 8;
    /** 渲染距离上限（格）。 */
    private static final int RENDER_RADIUS = 32;
    /** 单帧最多画多少格虚影。 */
    private static final int MAX_RENDER_CELLS = 200;
    /** 虚影透明度：0.35 足够看清、又不至于把真世界糊住。 */
    private static final float GHOST_ALPHA = 0.35F;

    /**
     * 专用缓冲区：不复用 {@code Minecraft#renderBuffers().bufferSource()}。
     * <p>🔴 原因：{@link RenderSystem#setShaderColor} 是<b>整批</b>生效的。
     * 如果借主缓冲，0.35 的 alpha 会连带把别的模组 / BE 残留的半透明几何一起染淡。
     * 自己的 BufferSource 在 {@code endBatch} 前设色、之后恢复，影响面只有虚影。
     */
    private static final ByteBufferBuilder GHOST_BUFFER = new ByteBufferBuilder(262144);
    private static final MultiBufferSource.BufferSource GHOST_BUFFERS =
            MultiBufferSource.immediate(GHOST_BUFFER);

    /** 中控台 id → (spec, 中控台格号)。23 台中控台在类加载时建一次。 */
    private static final Map<String, ConsoleBinding> CONSOLE_INDEX = buildConsoleIndex();

    /** 方块 id → 默认状态（朝向在每格上再套 FACING）。 */
    private static final Map<String, BlockState> BASE_STATES = new HashMap<>();

    /** 兜底扫描已经见过的中控台位置（避免同一个中控台反复触发）。 */
    private static final Set<BlockPos> KNOWN_CONSOLE_POSITIONS = new HashSet<>();

    /** 上一次扫描的世界；换世界（进出存档 / 切维度）时清空已知集合。 */
    private static ClientLevel LAST_LEVEL;

    /**
     * 客户端自增 tick 计数（只在 {@code level.getGameTime()} 真的推进时 +1）。
     * <p>🔴 2026-12-28：不能直接用 {@code level.getGameTime()} 做节流 —— 单人 ESC 暂停时
     * 客户端 {@code level.getGameTime()} 冻结而 {@code ClientTickEvent.Post} 每帧仍触发，
     * 若冻结值恰好满足 {@code gameTime % 10 == 0}，暂停期间会每帧跑一次 9×9×9 扫描。
     */
    private static long clientTicks;
    /** 上一帧看到的客户端世界 gameTime（用于判断本帧是否真的推进了一刻）。 */
    private static long lastGameTime = Long.MIN_VALUE;
    /** 方块 → 中控台绑定（按 Block 比较，避免 scan 里逐格 getKey+toString 分配）。惰性构建。 */
    private static Map<Block, ConsoleBinding> consoleBlocks;

    /** 第一次扫描只种子、不触发。 */
    private static boolean scanSeeded;

    /** 当前激活的控制台（null = 没东西要画）。 */
    private static Active active;

    private MachineGhostClient() {
    }

    /** 中控台 id 与它在 spec 里的格号。 */
    private record ConsoleBinding(MachineSpec spec, int consoleCell) {
    }

    /** 当前激活状态（客户端主线程 / 渲染线程同一线程，无需 volatile）。 */
    private static final class Active {

        final BlockPos consolePos;
        final String consoleId;
        final Block consoleBlock;
        final MachineSpec spec;
        final int consoleCell;
        final int machineFacing;

        long expireTick;
        long nextComputeTick;
        List<GhostCell> ghosts = List.of();

        Active(BlockPos consolePos, String consoleId, Block consoleBlock,
               MachineSpec spec, int consoleCell, int machineFacing) {
            this.consolePos = consolePos;
            this.consoleId = consoleId;
            this.consoleBlock = consoleBlock;
            this.spec = spec;
            this.consoleCell = consoleCell;
            this.machineFacing = machineFacing;
        }
    }

    // ── 初始化索引 ─────────────────────────────────────────────────────────

    /**
     * 遍历 {@link MachineSpecs#ALL}，把每个「入口 id」映射到它所属的 spec 与格号。
     *
     * <p>第四代（2026-12-25 / 12-26）：每台机器的入口 = spec 的 {@code CONTROLLER} 格。
     * 19 工位 / 分选 / 磁压是 {@code machine_console_<station>}；两台池子的控制器是
     * 重做的新终端 {@code chemistry_pool_terminal} / {@code electrolysis_pool_terminal}
     * （不再是独立的 {@code machine_console_chemistry_pool} 结构格）。以 CONTROLLER 格接受的 id 为准，
     * 与 {@link MachineGhostPlan#findConsoleCell} 同一套判断。
     */
    private static Map<String, ConsoleBinding> buildConsoleIndex() {
        Map<String, ConsoleBinding> index = new HashMap<>();
        for (MachineSpec spec : MachineSpecs.ALL) {
            int ctrl = MachineGhostPlan.controllerCell(spec);
            if (ctrl < 0) {
                continue;
            }
            for (String accepted : spec.cell(ctrl).acceptedIds()) {
                index.putIfAbsent(accepted, new ConsoleBinding(spec, ctrl));
            }
        }
        return index;
    }

    // ── tick：请求 / 扫描 / 重算 / 过期 ──────────────────────────────────

    /**
     * <b>客户端 tick</b>：抽请求队列 → 兜底扫描 → 维护激活状态。
     *
     * @param event 客户端 tick（Post）
     */
    @SubscribeEvent
    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft minecraft = Minecraft.getInstance();
        ClientLevel level = minecraft.level;
        Player player = minecraft.player;
        if (level == null || player == null) {
            // 🔴 2026-12-29：退出世界（主菜单 / 断线）时也清掉静态 LAST_LEVEL 与已知位置集，
            //    否则旧 ClientLevel 被静态强引用拖住无法 GC（KNOWN_CONSOLE_POSITIONS 也残留）。
            if (LAST_LEVEL != null) {
                resetWorldState();
            }
            clearActive();
            return;
        }
        if (level != LAST_LEVEL) {
            // 换世界：旧位置全部作废，第一次扫描重新种子。
            resetWorldState();
            LAST_LEVEL = level;
        }

        // ① 公共侧 onPlace（若某条路径真的在客户端触发）排进来的请求。
        BlockPos requested;
        while ((requested = MachineGhostRequests.poll(level.dimension())) != null) {
            activate(level, requested);
        }

        // 🔴 只在世界真推进了一刻时计时：ESC 暂停时 gameTime 冻结、事件仍每帧触发，
        //    不能把帧当 tick 用（否则会每帧扫描 / 每帧重算）。
        long gameTime = level.getGameTime();
        boolean advanced = gameTime != lastGameTime;
        if (advanced) {
            lastGameTime = gameTime;
            clientTicks++;
        }
        if (!advanced) {
            return;
        }

        // ② 兜底扫描：每 10 tick 一次，只扫玩家周围 9×9×9。
        if (clientTicks % SCAN_INTERVAL_TICKS == 0L) {
            scanForNewConsoles(level, player);
        }

        // ③ 维护当前激活：过期 / 中控台被拆 / 每 10 tick 重算缺格。
        if (active != null) {
            if (clientTicks >= active.expireTick) {
                clearActive();
            } else if (!level.isLoaded(active.consolePos)
                    || level.getBlockState(active.consolePos).getBlock() != active.consoleBlock) {
                clearActive();
            } else if (clientTicks >= active.nextComputeTick) {
                recompute(level);
            }
        }
    }

    /**
     * <b>潜行 + 空手右键中控台 ⇒ 重新显示 15 秒</b>（不用记快捷键）。
     *
     * <p>只在客户端读事件、只在客户端激活；不取消事件，中控台自己的
     * 右键行为（例如池子的护目镜读数）照常走。
     */
    @SubscribeEvent
    public static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        Level level = event.getLevel();
        if (!level.isClientSide || !(event.getEntity() instanceof Player player)) {
            return;
        }
        if (!player.isShiftKeyDown() || !player.getMainHandItem().isEmpty()) {
            return;
        }
        BlockPos pos = event.getPos();
        if (player.blockPosition().distSqr(pos) > (double) ACTIVATE_RADIUS * ACTIVATE_RADIUS) {
            return;
        }
        activate(level, pos);
    }

    /**
     * 每 10 tick 扫玩家周围 9×9×9，发现「新出现」的中控台就激活。
     *
     * <p>第一次扫描只把看到的中控台记进 {@link #KNOWN_CONSOLE_POSITIONS}，
     * 不触发 —— 进世界 / 传送到基地时脚边已有的中控台不该集体弹虚影。
     * 之后看到已知位置之外的中控台才算「新放下」。
     */
    private static void scanForNewConsoles(Level level, Player player) {
        BlockPos center = player.blockPosition();
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        List<BlockPos> fresh = new ArrayList<>();
        Map<Block, ConsoleBinding> consoles = consoleBlocks();
        for (int dx = -SCAN_RADIUS; dx <= SCAN_RADIUS; dx++) {
            for (int dy = -SCAN_RADIUS; dy <= SCAN_RADIUS; dy++) {
                for (int dz = -SCAN_RADIUS; dz <= SCAN_RADIUS; dz++) {
                    cursor.set(center.getX() + dx, center.getY() + dy, center.getZ() + dz);
                    if (!level.isLoaded(cursor)) {
                        continue;
                    }
                    // 🔴 按 Block 查表：绝大多数格是空气 / 普通方块，直接命中失败返回，
                    //    不再对每格做 BuiltInRegistries.BLOCK.getKey(...).toString() 分配。
                    Block block = level.getBlockState(cursor).getBlock();
                    if (!consoles.containsKey(block)) {
                        // 已知位置被拆掉了 ⇒ 忘掉它，下次同一格再放会重新触发。
                        // （MutableBlockPos 与 BlockPos 同坐标即相等，不必新建对象。）
                        if (!KNOWN_CONSOLE_POSITIONS.isEmpty()) {
                            KNOWN_CONSOLE_POSITIONS.remove(cursor);
                        }
                        continue;
                    }
                    BlockPos key = cursor.immutable();
                    if (scanSeeded && !KNOWN_CONSOLE_POSITIONS.contains(key)
                            && key.distSqr(center) <= (double) ACTIVATE_RADIUS * ACTIVATE_RADIUS) {
                        fresh.add(key);
                    }
                    KNOWN_CONSOLE_POSITIONS.add(key);
                }
            }
        }
        scanSeeded = true;
        for (BlockPos pos : fresh) {
            activate(level, pos);
        }
    }

    /** 方块 → 中控台绑定（惰性构建：注册表在客户端 tick 时必然已就绪）。 */
    private static Map<Block, ConsoleBinding> consoleBlocks() {
        Map<Block, ConsoleBinding> index = consoleBlocks;
        if (index == null) {
            index = new HashMap<>();
            for (Map.Entry<String, ConsoleBinding> e : CONSOLE_INDEX.entrySet()) {
                ResourceLocation id = ResourceLocation.tryParse(e.getKey());
                if (id == null) {
                    continue;
                }
                Block block = BuiltInRegistries.BLOCK.get(id);
                if (block != Blocks.AIR) {
                    index.put(block, e.getValue());
                }
            }
            consoleBlocks = index;
        }
        return index;
    }

    /**
     * 激活 / 刷新一个中控台的虚影。
     *
     * <p>只认 {@link #CONSOLE_INDEX} 里的 id；整机已经齐了（缺格为空）就清掉，
     * 不显示空内容。
     */
    private static void activate(Level level, BlockPos pos) {
        if (level == null || pos == null || !level.isLoaded(pos)) {
            return;
        }
        BlockState state = level.getBlockState(pos);
        String consoleId = blockId(state.getBlock());
        ConsoleBinding binding = CONSOLE_INDEX.get(consoleId);
        if (binding == null) {
            return;
        }
        Direction facing = horizontalFacingOf(state);
        int machineFacing = PoolGeometry.facingIndexFrom2D(facing.get2DDataValue());

        MachineGhostPlan.Plan plan = MachineGhostPlan.plan(binding.spec, machineFacing,
                consoleId, pos.getX(), pos.getY(), pos.getZ(), MachineGhostClient::lookupBlock);
        if (plan.empty()) {
            // 中控台放下时整台已经齐了（或者周围区块没加载 ⇒ 没有可提示的格）。
            return;
        }

        Active next = new Active(pos.immutable(), consoleId, state.getBlock(),
                binding.spec, binding.consoleCell, machineFacing);
        next.ghosts = plan.cells();
        next.expireTick = clientTicks + SHOW_TICKS;
        next.nextComputeTick = clientTicks + RECOMPUTE_TICKS;
        active = next;
    }

    /**
     * <b>入口方块状态 → 水平朝向</b>。
     *
     * <p>中控台方块 / 磁压中控台带 {@link HorizontalDirectionalBlock#FACING}（水平四向）；
     * 第四代两台池子的入口是终端方块（{@code ChemistryPoolBlock} / {@code ElectrolysisPoolBlock}，
     * 两者都是普通方块），它们的朝向属性是 {@code BlockStateProperties.FACING_HOPPER}
     * （down/north/east/south/west）—— 与 {@code BasinBlock.FACING} <b>是同一个属性实例</b>，
     * 但<b>不是</b> {@code HorizontalDirectionalBlock.FACING} ⇒ 不走第一条分支，
     * 必须单独认，否则朝向永远退回 NORTH、池子东/西/南放置时虚影会整体转 180°/90°。
     * {@code facing=down} 不是水平四向，按 NORTH 兜底（与 {@code PoolGeometry} 同口径）。
     */
    private static Direction horizontalFacingOf(BlockState state) {
        if (state.hasProperty(HorizontalDirectionalBlock.FACING)) {
            return state.getValue(HorizontalDirectionalBlock.FACING);
        }
        if (state.hasProperty(com.simibubi.create.content.processing.basin.BasinBlock.FACING)) {
            Direction facing =
                    state.getValue(com.simibubi.create.content.processing.basin.BasinBlock.FACING);
            if (facing.getAxis().isHorizontal()) {
                return facing;
            }
        }
        return Direction.NORTH;
    }

    /** 重算缺格；机器已齐 / 查不到任何格就清掉。 */
    private static void recompute(Level level) {
        Active current = active;
        if (current == null) {
            return;
        }
        MachineGhostPlan.Plan plan = MachineGhostPlan.plan(current.spec, current.machineFacing,
                current.consoleId, current.consolePos.getX(), current.consolePos.getY(),
                current.consolePos.getZ(), MachineGhostClient::lookupBlock);
        if (plan.empty()) {
            clearActive();
            return;
        }
        current.ghosts = plan.cells();
        current.nextComputeTick = clientTicks + RECOMPUTE_TICKS;
    }

    private static void clearActive() {
        active = null;
    }

    /**
     * 清掉所有与「当前客户端世界」绑定的静态状态（换世界 / 断线时调用）。
     * <p>只清引用与计数，不碰注册表常量（{@code BASE_STATES} / {@code CONSOLE_INDEX} 等）。
     */
    private static void resetWorldState() {
        LAST_LEVEL = null;
        KNOWN_CONSOLE_POSITIONS.clear();
        scanSeeded = false;
        clearActive();
        clientTicks = 0L;
        lastGameTime = Long.MIN_VALUE;
    }

    /** 断线 / 退出世界清理入口（由客户端断线事件调用；确保主菜单期间不拖住旧世界）。 */
    public static void resetOnDisconnect() {
        resetWorldState();
    }

    // ── 世界查询 ───────────────────────────────────────────────────────────

    /**
     * 客户端世界查询：未加载 ⇒ {@code null}（{@link MachineGhostPlan} 会当未知格跳过），
     * 已加载 ⇒ 方块完整 id。
     */
    private static String lookupBlock(int x, int y, int z) {
        ClientLevel level = Minecraft.getInstance().level;
        if (level == null) {
            return null;
        }
        BlockPos pos = new BlockPos(x, y, z);
        if (!level.isLoaded(pos)) {
            return null;
        }
        return blockId(level.getBlockState(pos).getBlock());
    }

    private static String blockId(Block block) {
        return BuiltInRegistries.BLOCK.getKey(block).toString();
    }

    // ── 渲染 ───────────────────────────────────────────────────────────────

    /**
     * <b>画半透明虚影</b>（{@code AFTER_TRANSLUCENT_BLOCKS}，即真实半透明方块之后）。
     *
     * <p>每格走 {@code BlockRenderDispatcher#renderSingleBlock}，强制
     * {@code RenderType.translucent()}；整批在设成 alpha = {@link #GHOST_ALPHA}
     * 后一次 {@code endBatch}，再把 shader color 恢复。
     *
     * <p>⚠️ 已知限制：NeoForge 对 {@code AFTER_TRANSLUCENT_BLOCKS} 的提示是
     * 「半透明排序可能不理想」。虚影是均匀淡色的提示层，通常肉眼看不出问题；
     * 若实机发现某些角度闪烁，再换 {@code AFTER_TRIPWIRE_BLOCKS}。
     */
    @SubscribeEvent
    public static void onRenderLevelStage(RenderLevelStageEvent event) {
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_TRANSLUCENT_BLOCKS) {
            return;
        }
        Active current = active;
        if (current == null || current.ghosts.isEmpty()) {
            return;
        }
        Minecraft minecraft = Minecraft.getInstance();
        ClientLevel level = minecraft.level;
        if (level == null) {
            return;
        }

        Vec3 camera = event.getCamera().getPosition();
        double maxDistanceSq = (double) RENDER_RADIUS * RENDER_RADIUS;
        PoseStack poseStack = event.getPoseStack();
        BlockRenderDispatcher dispatcher = minecraft.getBlockRenderer();

        RenderSystem.setShaderColor(1.0F, 1.0F, 1.0F, GHOST_ALPHA);
        try {
            int drawn = 0;
            for (GhostCell ghost : current.ghosts) {
                if (drawn >= MAX_RENDER_CELLS) {
                    break;
                }
                double dx = ghost.x() + 0.5 - camera.x;
                double dy = ghost.y() + 0.5 - camera.y;
                double dz = ghost.z() + 0.5 - camera.z;
                if (dx * dx + dy * dy + dz * dz > maxDistanceSq) {
                    continue;
                }
                BlockPos pos = new BlockPos(ghost.x(), ghost.y(), ghost.z());
                if (!level.isLoaded(pos)) {
                    continue;
                }
                BlockState state = ghostState(ghost.blockId(), ghost.facing());
                if (state == null || state.isAir()) {
                    continue;
                }

                poseStack.pushPose();
                // 相机空间：世界坐标 - 相机坐标。格子中心对齐（+0.5）留给方块模型自己。
                poseStack.translate(ghost.x() - camera.x, ghost.y() - camera.y,
                        ghost.z() - camera.z);
                dispatcher.renderSingleBlock(state, poseStack, GHOST_BUFFERS,
                        LevelRenderer.getLightColor(level, pos), OverlayTexture.NO_OVERLAY,
                        ModelData.EMPTY, RenderType.translucent());
                poseStack.popPose();
                drawn++;
            }
            GHOST_BUFFERS.endBatch();
        } finally {
            // 🔴 无论中途发生什么都要恢复：shader color 是全局状态，漏恢复会把
            //    之后所有渲染（包括别的模组的 GUI / 世界）都染成半透明。
            RenderSystem.setShaderColor(1.0F, 1.0F, 1.0F, 1.0F);
        }
    }

    /**
     * 方块 id + 世界朝向 → 要画的 {@link BlockState}。
     *
     * <p>基础状态按 id 缓存（方块注册表查询不在每帧重复）；有朝向约束的格再套
     * {@code FACING}。朝向口径换算：本工程 {@code north=0/east=1/south=2/west=3}，
     * 而 {@link Direction#from2DDataValue} 的 2D 值是 {@code south=0/west=1/north=2/east=3}
     * ⇒ {@code (facing + 2) % 4}。
     */
    private static BlockState ghostState(String blockId, int facing) {
        BlockState base = BASE_STATES.get(blockId);
        if (base == null) {
            ResourceLocation id = ResourceLocation.tryParse(blockId);
            if (id == null) {
                return null;
            }
            base = BuiltInRegistries.BLOCK.get(id).defaultBlockState();
            BASE_STATES.put(blockId, base);
        }
        if (facing >= 0 && facing < MachineSpec.FACING_COUNT
                && base.hasProperty(HorizontalDirectionalBlock.FACING)) {
            Direction direction = Direction.from2DDataValue((facing + 2) % MachineSpec.FACING_COUNT);
            return base.setValue(HorizontalDirectionalBlock.FACING, direction);
        }
        return base;
    }
}
