/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.research.ResearchRecipes;

import java.util.Arrays;
import java.util.List;

import com.rog.unit_operations.block.DirectionalStructurePartBlock;
import com.rog.unit_operations.block.LithographyBalance;
import com.rog.unit_operations.block.LithographyControllerBlock;
import com.rog.unit_operations.block.LithographyLayout;
import com.rog.unit_operations.block.LithographyProcess;
import com.rog.unit_operations.block.MachineEnergyStorage;
import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.block.ManualRunnable;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.bootstrap.ModFabItems;
import com.rog.unit_operations.bootstrap.ModLithoItems;
import com.rog.unit_operations.bootstrap.ModStructureBlocks;
import com.rog.unit_operations.recipe.LithographyExposureRecipe;
import com.rog.unit_operations.recipe.ModRecipes;

import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;
import com.simibubi.create.foundation.utility.CreateLang;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.Containers;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.neoforge.energy.IEnergyStorage;

/**
 * <b>光刻机控制器（主机柜）的方块实体</b> —— 整台 5×3×4 结构检测式多方块里
 * <b>唯一存机器状态</b>的 BE：成型判定、成型状态、FE 蓄电罐全挂在这一格上。
 * <p>🔸 更正（2026-10-04）：原文写「<b>唯一</b>的 BE」。现在 {@code fe_port} 也有一个
 * <b>「存在性 BE」</b>（{@link FePortBlockEntity}）—— 它不存状态、不 tick、不同步，
 * 只为让创想附加连接器的自动模式认得那一格。控制器仍是唯一有状态的。
 *
 * <h2>🔴 它怎么知道「搭好了」—— 事件驱动，绝不每 tick 全扫</h2>
 * 判定<b>不是</b>每 tick 跑：{@link #serverTick()} 只在
 * {@link #validateQueued} 被置位时才做一次工作。置位的四个触发点：
 * <ol>
 *   <li><b>控制器放下</b> / 结构被改写 —— {@link LithographyControllerBlock#onPlace}；</li>
 *   <li><b>邻居变化</b> —— {@link LithographyControllerBlock#neighborChanged}；</li>
 *   <li><b>任一结构件被放 / 拆</b> —— {@code StructurePartBlock#onPlace/#onRemove} 扫一个
 *       <b>5×5×5</b> 的小范围（恰好覆盖「任一格到控制器的最大距离」）找到控制器后
 *       {@link #scheduleValidation()}。🔸 那个小范围扫描<b>只为通知</b>，不是拿来判归属的
 *       （与 {@code MachineMultiblock} 忌惮的"扫一片包围盒找 master"不是一回事）；</li>
 *   <li><b>存档载入</b> —— 构造时 {@code validateQueued} 初值 {@code true}，
 *       载入后首个 tick 重识别一次。</li>
 * </ol>
 * 一次判定读的是 {@link LithographyLayout#CELL_COUNT} 个<b>已知相对坐标</b>，
 * 且 {@link #applyFormed} 里<b>先判等</b>——状态没变就不刷 blockstate
 * （学 {@code MachineToolBlockEntity#syncPartsPowered} 的先判等）。
 *
 * <h2>🔴 存档重载后怎么恢复成型状态 —— 结论：不存 NBT，靠 blockstate + 首个 tick 重识别</h2>
 * <ul>
 *   <li>成型状态活在<b>方块的 {@code formed} 属性</b>里（那就已经随区块存了，
 *       也是方块光 {@code lightLevel} 的唯一来源）⇒ BE <b>不</b>重复存一份
 *       {@code formed}，避免「BE 说成型、blockstate 说没成型」两本账；</li>
 *   <li>构造时从传入的 {@code state} 读一次 {@code formed}（灯立刻是对的，不闪）；</li>
 *   <li><b>载入后首个 tick 无条件重识别一次</b>：万一区块边界/邻块存盘有出入，
 *       以世界里真实摆着的东西为准。这条<b>不</b>因为"某格在未加载区块"就当未成型
 *       （见 {@link #runValidation} 的 inconclusive 分支）。</li>
 * </ul>
 *
 * <h2>🔴 FE 是纯汇（只进不出）—— 复用工程的标准蓄电罐</h2>
 * 蓄电罐 = {@link MachineEnergyStorage}（工程里 {@code maxExtract = 0} + {@code consume()}
 * 旁路的<b>标准做法</b>，与机床同一只）。{@code maxExtract > 0} 会让创想附加的连接器
 * 自动切成 Pull、永远充不进电且<b>不崩不报错</b>（本工程 2026-10-03 踩过），
 * 判据脚本 {@code 工具/check_energy_sink.py} 专门扫这一条。
 * <p>⚠️ 本轮控制器<b>自己不</b>对外暴露 FE 能力 —— 电<b>只从 {@code fe_port} 那一面进</b>
 * （见 {@code ModBlockCapabilities#energyOfFePort}）。
 *
 * <h2>🔴 曝光功能（2026-10-03 第二轮）—— 三槽 + 进度 + FE</h2>
 * 在成型判定之上，本 BE 还挂着曝光这一环（用户已拍板的口径「换掩模版 = 换制程、
 * 掩模版是循环件、产出是已曝光的 Xμm 晶圆、制程写进名字」）：
 * <ul>
 *   <li><b>三个物品槽</b>（{@link #SLOT_RETICLE 掩模版} / {@link #SLOT_WAFER 涂胶晶圆} /
 *       {@link #SLOT_OUTPUT 产物}）；</li>
 *   <li><b>曝光 tick</b>：{@link #tickExposure()}，只有<b>成型</b>时才跑，
 *       查配方（缓存 + 未命中退避）→ 抽 FE → 推进进度 → 完成时消耗涂胶晶圆、
 *       把已曝光晶圆放进产物槽。🔴 <b>掩模版永不消耗</b>；</li>
 *   <li><b>面板数据</b>（{@link ContainerData}）：进度 / FE / 成型态 / 制程档位，
 *       走原版数据槽同步给客户端屏幕（见 {@code menu/LithographyMenu}）。</li>
 * </ul>
 * 🔴 <b>数值全部在纯类 {@link LithographyBalance}</b>（唯一真值点），
 * 档位与物品 id 全部在纯类 {@link LithographyProcess}。本类<b>没有</b>任何写死的刻数/FE/个数。
 *
 * <h2>🔴 物品库存为什么不让 BE 直接 implements Container</h2>
 * 照机床/电解池那一套（{@code MachineMenu.MachineContainer}）：BE 只在
 * {@code menu/} 里通过一个<b>最小适配器</b>暴露给 {@link net.minecraft.world.inventory.Slot}。
 * 让 BE 自己 {@code implements Container} 会打开一条谁都没要的自动化入口
 * （漏斗的判据就是 {@code instanceof Container}），而那条路完全不经过
 * {@code Slot#mayPlace}。故本类只暴露 {@link #getItem}/{@link #setItem} 等方法。
 *
 * <h2>⚠️ 渲染器（一个 BE 类型只能挂一个 —— 现在还没挂）</h2>
 * 本轮光刻机<b>不注册任何 BER</b>（机身美术是逐格静态模型，第一轮已完成；本轮的
 * 竖镜筒 / 光源发光件也不跨格，无 BER 需求）。🔴 将来若要给本 BE 加渲染器：
 * {@code ModStructureBlocks.LITHO_CONTROLLER} 这一个 BE 类型<b>只能挂一个</b>，
 * 池子那侧踩过「一个类型挂两个渲染器 ⇒ 后一个静默覆盖前一个」的坑 ⇒
 * 必须做成<b>一条 {@code extends} 链</b>（照 {@code ElectrolysisCellRenderer extends PoolFluidRenderer}），
 * 而不是并列注册两个。
 *
 * @see LithographyLayout 60 格布局 / 偏移 / 朝向 / 成型判定的唯一权威（纯类）
 * @see LithographyBalance 曝光数值口径的唯一真值点（纯类）
 * @see LithographyProcess 四档制程与物品 id 的唯一真值点（纯类）
 * @see LithographyControllerBlock 控制器方块（{@code formed} 属性、方块光、扳手、开界面）
 */
public class LithographyControllerBlockEntity extends BlockEntity
        implements ContainerData, IHaveGoggleInformation, ManualRunnable {

    /**
     * 满罐容量（FE）。
     * <p>🔸 第一轮取 200 000；<b>2026-10-03 第二轮提到 400 000</b> ——
     * 曝光一次循环耗能 {@link LithographyBalance#fePerOperation()} = 204 800 FE，
     * 200 000 装不下「一轮跑完」，会卡在最后几刻等电。400 000 ⇒ 一次循环约占半罐，
     * 一个连接器充一次电就能完整看到好几轮。
     * <p>🔴 沿革：原值 {@code 200_000}（第一轮，只有成型判定、无耗能工序时的占位容量）。
     */
    public static final int CAPACITY = 400_000;
    /** 最大输入速率（FE/t）—— 需 > 0，连接器才认「这是能灌电的方块」。 */
    public static final int MAX_RECEIVE = 4_096;

    // ── 曝光：三个物品槽 ─────────────────────────────────────────────────

    /** 掩模版槽（循环件：插入后一直用、曝光不消耗）。 */
    public static final int SLOT_RETICLE = 0;
    /** 涂胶晶圆槽（曝光的输入，会被消耗）。 */
    public static final int SLOT_WAFER = 1;
    /** 产物槽（已曝光的 Xμm 晶圆；界面不许往里放东西）。 */
    public static final int SLOT_OUTPUT = 2;
    /** 机器槽位数。 */
    public static final int SLOT_COUNT = 3;

    // ── 曝光：面板数据槽（ContainerData 的通道）──────────────────────────
    /** 数据槽：已跑刻数。 */
    public static final int DATA_PROGRESS = 0;
    /** 数据槽：一次循环所需刻数（分母）。 */
    public static final int DATA_REQUIRED = 1;
    /** 数据槽：蓄电罐现有 FE。 */
    public static final int DATA_ENERGY = 2;
    /** 数据槽：蓄电罐容量 FE。 */
    public static final int DATA_ENERGY_MAX = 3;
    /** 数据槽：成型态的标志位（{@link #FLAG_FORMED}）。 */
    public static final int DATA_FLAGS = 4;
    /** 数据槽：掩模版槽那一档的微米数；没插掩模版 = 0。 */
    public static final int DATA_PROCESS_MICRON = 5;
    /** 数据槽：手动运行开关（2026-12-30）：1 = 已开始 / 可推进；0 = 已停止 / 默认待机。 */
    public static final int DATA_MANUAL_RUN = 6;
    /** 数据槽个数。 */
    public static final int DATA_COUNT = 7;

    /** {@link #DATA_FLAGS} 的第 0 位：整台已成型。 */
    public static final int FLAG_FORMED = 1;

    private static final String KEY_ENERGY = "StoredEnergy";
    /** 三个物品槽在存档里的键。 */
    private static final String KEY_ITEMS = "Items";
    /** 曝光进度在存档里的键。 */
    private static final String KEY_PROGRESS = "ExposureProgress";
    /**
     * 未成型时「对不上的格子号」在存档 / 同步包里的键。
     * <p>🔴 它必须进 {@link #saveAdditional} —— {@link #getUpdateTag()} 走
     * {@code saveWithoutMetadata}，护目镜读的是<b>客户端那份 BE</b>；不进这里，
     * 客户端就永远不知道缺哪几格。
     */
    private static final String KEY_MISMATCH = "MismatchCells";
    /** 手动运行开关（2026-12-30；默认待机，见 {@link ManualRunControl}）。 */
    private static final String KEY_MANUAL_RUN = ManualRunControl.NBT_KEY;

    /** 护目镜里最多列几行「缺哪格」（再多折叠成「…还有 N 格」—— 提示框别糊满屏）。 */
    private static final int GOGGLE_MISSING_LINES = 6;

    /** FE 蓄电罐（纯汇：{@code maxExtract = 0}）。 */
    private final MachineEnergyStorage energy = new MachineEnergyStorage(CAPACITY, MAX_RECEIVE);

    /** 成型状态（= blockstate 的 {@code formed} 的镜像；blockstate 是持久的那一份）。 */
    private boolean formed;

    /** 有没有排着一次待判定的验证（合并同一 tick 里的多次邻居变化）。 */
    private boolean validateQueued = true;

    /** 上一次完整判定的结果（扳手报缺用）；{@code null} = 还没跑过或上次 inconclusive。 */
    private LithographyLayout.Result lastResult;

    /**
     * 未成型时「对不上的格子号」—— {@link #lastResult} 里那一份的<b>可同步副本</b>。
     * <p>服务端由 {@link #runValidation} 写；客户端从 {@link #loadAdditional} 读
     * （护目镜是客户端渲染的）。空数组 = 成型 / 还没判过。
     */
    private int[] mismatchCells = new int[0];

    // ── 曝光：状态 ───────────────────────────────────────────────────────

    /** 三个物品槽。 */
    private final NonNullList<ItemStack> items =
            NonNullList.withSize(SLOT_COUNT, ItemStack.EMPTY);

    /** 当前曝光循环已累计的游戏刻数（0 .. {@link LithographyBalance#TICKS_PER_OPERATION}）。 */
    private int exposureProgress;
    /** 手动运行开关（2026-12-30；默认 {@link ManualRunControl#DEFAULT_ENABLED} = false 待机）。 */
    private boolean manualRunEnabled = ManualRunControl.DEFAULT_ENABLED;

    /** 缓存的命中配方；{@code null} = 尚未命中 / 已作废。内容变了就作废重查。 */
    private LithographyExposureRecipe activeRecipe;

    /** 配方未命中时的重查退避计时（刻）；避免每 tick 扫配方表。 */
    private int recipeRecheckCooldown;

    /** 客户端读到的数据槽镜像（服务端不读它，见 {@link #set(int, int)}）。 */
    private final int[] syncedMirror = new int[DATA_COUNT];

    // ── 护目镜客户端同步的「签名」（见 syncIfChanged）────────────────────
    /** 上一次推给客户端的电量 / 进度 / 掩模版哈希 / 成型态。 */
    private int lastSyncedEnergy = Integer.MIN_VALUE;
    private int lastSyncedProgress = Integer.MIN_VALUE;
    private int lastSyncedReticle = Integer.MIN_VALUE;
    private boolean lastSyncedFormed;
    /** 上一次推给客户端的「缺格签名」（{@link java.util.Arrays#hashCode(int[])}）。 */
    private int lastSyncedMismatch = Integer.MIN_VALUE;
    /** 上一次推包的游戏刻（电量/进度这类小变化最多每秒推一次）。 */
    private long lastSyncTick = Long.MIN_VALUE;

    public LithographyControllerBlockEntity(BlockPos pos, BlockState state) {
        this(ModStructureBlocks.LITHO_CONTROLLER.get(), pos, state);
    }

    public LithographyControllerBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
        // 从方块状态读一次成型态：灯在载入那一帧就是对的，不用等第一个 tick。
        this.formed = state.hasProperty(LithographyControllerBlock.FORMED)
                && state.getValue(LithographyControllerBlock.FORMED);
    }

    // ── 每 tick（只在有待办时才做事）────────────────────────────────────────

    /** @return 手动运行开关是否已打开（true = 已开始 / 可推进；false = 已停止 / 待机）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.manualRunEnabled;
    }

    /**
     * 设置手动运行开关（服务端校验入口：客户端调用返回 false）。
     * <p>停止只冻结曝光推进（保留曝光进度 / 掩模版 / 晶圆 / 缓存），再按开始从原进度续跑。
     *
     * @return 是否被接受（客户端调用返回 false；值未变化也返回 true）
     */
    @Override
    public boolean setManualRunEnabled(boolean enabled) {
        if (this.level != null && this.level.isClientSide) {
            return false;
        }
        if (this.manualRunEnabled == enabled) {
            return true;
        }
        this.manualRunEnabled = enabled;
        setChanged();
        if (this.level != null) {
            this.level.sendBlockUpdated(this.worldPosition, getBlockState(), getBlockState(),
                    Block.UPDATE_ALL);
        }
        return true;
    }

    /**
     * 服务端每 tick —— 有排队的验证才跑一次，否则<b>立刻返回</b>。
     * <p>2026-10-03 第二轮起，验证之后接一次曝光推进（{@link #tickExposure()}）；
     * 它同样在没料 / 未成型时<b>最便宜地短路</b>，不是每 tick 干重活。
     */
    public void serverTick() {
        if (validateQueued) {
            validateQueued = false;
            runValidation();
        }
        tickExposure();
        // 🔴 护目镜在客户端渲染：三格物品 / 进度 / 电量 / 成型态都得靠更新包送过去
        //    （ContainerData 只在界面打开时经菜单轮询；戴着护目镜看方块时界面是关的）。
        syncIfChanged();
    }

    /** 排一次验证（同一 tick 里被叫多次只算一次）。 */
    public void scheduleValidation() {
        validateQueued = true;
    }

    /**
     * <b>真做一次 60 格核对</b> —— 读已知的相对坐标、逐个比期望表，按结果刷 {@code formed}。
     *
     * @return 判定结果；<b>{@code null} = 这次读不全</b>（有格子在未加载区块里，
     *         本次不改变成型态、也不下结论，留到下个 tick 重试）
     */
    public LithographyLayout.Result runValidation() {
        Level level = this.level;
        if (level == null || level.isClientSide) {
            return null;
        }
        BlockState state = getBlockState();
        if (!(state.getBlock() instanceof LithographyControllerBlock)
                || !state.hasProperty(DirectionalStructurePartBlock.FACING)) {
            return null;
        }
        int machineFacing = PoolGeometry.facingIndexFrom2D(
                state.getValue(DirectionalStructurePartBlock.FACING).get2DDataValue());

        String[] ids = new String[LithographyLayout.CELL_COUNT];
        int[] facings = new int[LithographyLayout.CELL_COUNT];
        Arrays.fill(facings, LithographyLayout.NO_FACING);

        for (int cell = 0; cell < LithographyLayout.CELL_COUNT; cell++) {
            int[] o = LithographyLayout.worldOffset(cell, machineFacing);
            BlockPos p = worldPosition.offset(o[0], o[1], o[2]);
            // 🔴 未加载的区块：这一轮不下结论（别把"没加载"误判成"未成型"），
            //    排到下一个 tick 再看。机器最多跨 2×2 区块列，正常情况不会走到这里。
            if (!level.isLoaded(p)) {
                validateQueued = true;
                return null;
            }
            BlockState there = level.getBlockState(p);
            ids[cell] = BuiltInRegistries.BLOCK.getKey(there.getBlock()).toString();
            if (there.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) {
                facings[cell] = PoolGeometry.facingIndexFrom2D(
                        there.getValue(BlockStateProperties.HORIZONTAL_FACING).get2DDataValue());
            }
        }

        LithographyLayout.Result result =
                LithographyLayout.validate(ids, facings, machineFacing);
        lastResult = result;
        // 🔴 判定的同时把「缺哪几格」抄一份到可同步字段：护目镜在客户端渲染，
        //    不抄这一份，玩家就只能看到「未成型」三个字，看不到缺什么。
        mismatchCells = result.mismatchCells();
        applyFormed(result.formed());
        return result;
    }

    /**
     * <b>把成型态写下去</b>（先判等：没变就不碰 blockstate，避免无谓的邻居更新刷屏）。
     * <p>写的是 blockstate 的 {@code formed}（方块光与持久化的唯一来源），本类的字段只是镜像。
     */
    public void applyFormed(boolean value) {
        Level level = this.level;
        if (level == null || level.isClientSide) {
            return;
        }
        if (this.formed == value) {
            return;
        }
        BlockState cur = getBlockState();
        if (!(cur.getBlock() instanceof LithographyControllerBlock)
                || cur.getValue(LithographyControllerBlock.FORMED) == value) {
            this.formed = value;
            return;
        }
        this.formed = value;
        level.setBlock(worldPosition, cur.setValue(LithographyControllerBlock.FORMED, value),
                Block.UPDATE_ALL);
        setChanged();
    }

    /** 现在成型了吗（读镜像字段；与 blockstate 同源）。 */
    public boolean isFormed() {
        return formed;
    }

    /** 上一次判定的结果（可能为 {@code null}）。 */
    public LithographyLayout.Result lastResult() {
        return lastResult;
    }

    // ── 扳手：报缺 / 拆解（文案是给玩家看的，故用中文）─────────────────────

    /**
     * <b>扳手右键的动作</b>（只在服务端调）。
     * <ul>
     *   <li><b>已成型</b> ⇒ <b>拆解</b>：退回未成型，结构件<b>保留</b>、控制器不掉；</li>
     *   <li><b>未成型</b> ⇒ <b>立即验一次并报缺</b>（哪几格相对控制器差在哪）。</li>
     * </ul>
     * 🔴 <b>不转向</b>（与机床/车床/池子一致：换朝向 = 拆了重放）。
     */
    public void onWrenched(Player player) {
        if (formed) {
            applyFormed(false);
            player.displayClientMessage(Component.literal("光刻机已拆解：退回未成型，机身保留")
                    .withStyle(ChatFormatting.GOLD), false);
            return;
        }
        LithographyLayout.Result r = runValidation();
        if (r == null) {
            player.displayClientMessage(Component.literal("光刻机：附近区块未加载，暂时读不全")
                    .withStyle(ChatFormatting.GRAY), false);
            return;
        }
        if (r.formed()) {
            player.displayClientMessage(Component.literal("光刻机已成型：结构齐了")
                    .withStyle(ChatFormatting.GREEN), false);
            return;
        }
        int[] bad = r.mismatchCells();
        StringBuilder sb = new StringBuilder();
        sb.append("光刻机未成型：还有 ").append(bad.length).append(" 格不对");
        int shown = Math.min(bad.length, 8);
        for (int i = 0; i < shown; i++) {
            int cell = bad[i];
            int[] o = LithographyLayout.worldOffset(cell, lastMachineFacing());
            sb.append('\n').append("  相对(控制器) ")
                    .append(o[0]).append(',').append(o[1]).append(',').append(o[2])
                    .append(" 需要 ").append(LithographyLayout.expectedId(cell));
        }
        if (bad.length > shown) {
            sb.append('\n').append("  …还有 ").append(bad.length - shown).append(" 格");
        }
        player.displayClientMessage(Component.literal(sb.toString())
                .withStyle(ChatFormatting.RED), false);
    }

    private int lastMachineFacing() {
        BlockState s = getBlockState();
        if (s.hasProperty(DirectionalStructurePartBlock.FACING)) {
            return PoolGeometry.facingIndexFrom2D(
                    s.getValue(DirectionalStructurePartBlock.FACING).get2DDataValue());
        }
        return LithographyLayout.NORTH;
    }

    // ── 曝光这一环（每 tick；只在有料且成型时才干活）────────────────────────

    /**
     * <b>每个游戏刻的曝光推进</b> —— 挂在 {@link #serverTick()} 里。
     *
     * <h2>🔴 顺序即性能</h2>
     * 从最便宜、最容易不满足的条件开始短路，越往后越贵：
     * <ol>
     *   <li>未成型 ⇒ 清进度、弃缓存，结束（未成型时一 tick 只判一个 boolean）；</li>
     *   <li>涂胶晶圆不够 / 没插掩模版 ⇒ 短路；</li>
     *   <li>查配方 —— 只在缓存失效时查表，未命中按 {@link LithographyBalance#RECIPE_RECHECK_TICKS} 退避；</li>
     *   <li>命中后每 tick 只做 O(1) 的身份复核（{@code matches}）；</li>
     *   <li>FE 不够 ⇒ 直接 return，<b>进度保留</b>，来电后接着跑；</li>
     *   <li>够电 ⇒ 抽 1 tick 的电、进度 +1、满了就结算。</li>
     * </ol>
     */
    private void tickExposure() {
        if (!this.manualRunEnabled) {
            // 手动停止 / 默认待机（2026-12-30）：冻结曝光推进（保留 exposureProgress / activeRecipe /
            // 掩模版 / 晶圆；再按开始从原进度续跑）。
            return;
        }
        // ① 未成型：不干活；🔴 停机保留进度（不清 exposureProgress / 不清 activeRecipe）。
        if (!formed) {
            return;
        }
        ItemStack reticle = items.get(SLOT_RETICLE);
        ItemStack wafer = items.get(SLOT_WAFER);
        // ② 没插掩模版或没放涂胶晶圆 ⇒ 停机冻结（保留进度与缓存），补料后续跑。
        if (reticle.isEmpty() || wafer.getCount() < LithographyBalance.WAFER_PER_OPERATION) {
            return;
        }
        // ③ 配方（缓存 + 未命中退避）。
        if (activeRecipe == null) {
            if (recipeRecheckCooldown > 0) {
                recipeRecheckCooldown--;
                return;
            }
            activeRecipe = findRecipe(reticle, wafer);
            if (activeRecipe == null) {
                recipeRecheckCooldown = LithographyBalance.RECIPE_RECHECK_TICKS;
                if (exposureProgress != 0) {
                    exposureProgress = 0;   // 当前掩模版 / 晶圆不匹配任何配方 ⇒ 换配方重来
                    setChanged();
                }
                return;
            }
        }
        // ④ 身份复核（掩模版 / 晶圆一换就作废重查）。换配方才清进度。
        LithographyExposureRecipe.Input input =
                new LithographyExposureRecipe.Input(reticle, wafer);
        if (!activeRecipe.matches(input, level)) {
            activeRecipe = null;
            recipeRecheckCooldown = LithographyBalance.RECIPE_RECHECK_TICKS;
            haltExposure();
            return;
        }
        // ⑤ 电不够：停在原地等电，进度不清零。
        if (energy.getEnergyStored() < LithographyBalance.FE_PER_TICK) {
            return;
        }
        // ⑥ 上一 tick 已跑满但结算不成功（产物槽满）：不重复抽电，只重试结算。
        if (LithographyBalance.isComplete(exposureProgress)) {
            if (finishExposure(activeRecipe)) {
                exposureProgress = 0;
                setChanged();
            }
            return;
        }
        // ⑦ 正常推进一刻：烧这一刻的电、进度 +1、跑满就结算。
        //    🔴 必须走 consume，不许走 extractEnergy —— 后者第一句是
        //       `if (!canExtract()) return 0`，而本罐 maxExtract=0 ⇒ 静默返回 0、一 FE 不扣。
        energy.consume(LithographyBalance.FE_PER_TICK);
        exposureProgress = LithographyBalance.advance(exposureProgress);
        if (LithographyBalance.isComplete(exposureProgress) && finishExposure(activeRecipe)) {
            exposureProgress = 0;   // 结算成功才归零；产物满则停在「差一拍」，下一 tick 再试
        }
        setChanged();
        // ⑧ 读数同步：运行时每秒同步一次（护目镜 / 面板看进度），不刷屏。
        if (exposureProgress > 0 && exposureProgress % LithographyBalance.RECIPE_RECHECK_TICKS == 0) {
            // 数据槽由原版按需要轮询；这里只在周期点标记一次内容变化，减少开销。
            setChanged();
        }
    }

    /**
     * <b>换配方</b>（掩模版 / 晶圆换成了不匹配的另一组）⇒ 清进度、弃缓存（进度本来为 0 时不写盘）。
     * <p>🔴 未成型 / 缺掩模版 / 缺晶圆 / 缺电 / 输出满一律<b>冻结</b>（直接 return，不清进度），
     * 条件恢复后从原进度续跑。
     */
    private void haltExposure() {
        if (exposureProgress != 0) {
            exposureProgress = 0;
            setChanged();
        }
        activeRecipe = null;
    }

    /** 当前输入对应的曝光配方（查配方表；只在 {@link #activeRecipe} 失效时调用）。 */
    private LithographyExposureRecipe findRecipe(ItemStack reticle, ItemStack wafer) {
        if (level == null) {
            return null;
        }
        LithographyExposureRecipe.Input input =
                new LithographyExposureRecipe.Input(reticle, wafer);
        // 🔴 科研门禁（ResearchGate）：未解锁的配方视作不存在。
        return ResearchRecipes.find(level, ModRecipes.LITHOGRAPHY_EXPOSURE.get(), input)
                .map(RecipeHolder::value)
                .orElse(null);
    }

    /**
     * <b>结算一次曝光</b>：产物进产物槽 → 消耗涂胶晶圆。掩模版<b>不碰</b>（循环件）。
     *
     * <p>🔴 <b>先干跑、再真放</b>：产物槽放不下时<b>不消耗、不推进</b>（返回 false，
     * BE 把进度停在「差一拍」，下一 tick 再试）—— 否则会「产物没进、晶圆却没了」的静默吞料。
     * <p>🔴 <b>跨档保护</b>：涂胶晶圆的 {@code tech_tier} 与掩模版档位不符时同样返回
     * false（不扣料、不产出），换错掩模版不会产出跨档坏片。
     *
     * @param recipe 命中的配方（提供产物身份）
     * @return 结算是否成功
     */
    private boolean finishExposure(LithographyExposureRecipe recipe) {
        List<ItemStack> results = recipe.resultStacks();
        // 🔴 2026-11-21 写实重制：层号必须从涂胶晶圆带到已曝光晶圆上。
        //    曝光不改数量、只改「这一片被曝过」，层号是同一片晶圆的属性，丢了就无法继续循环。
        // 🔴 tech_tier 必须按【掩模版档位】写进已曝光晶圆：
        //    F3 的后道配方（钝化 / 划片 / 测试）用 tier_op: COPY + tier: T 约束，
        //    没有 tech_tier 后道会在划片处断链。档位从产出物品 id 反查
        //    （exposed_wafer_<tier>），与 LithographyProcess 的同一份表对齐。
        ItemStack waferSource = items.get(SLOT_WAFER);
        int tier = LithographyProcess.tierOfWaferId(
                BuiltInRegistries.ITEM.getKey(recipe.result()).getPath());
        // 🔴 跨档保护（F7）：涂胶晶圆若已带 tech_tier（第 2 层起），它的档位必须与
        //    掩模版 / 产出档位一致。换错掩模版时拒绝结算 —— 不扣料、不产出，
        //    玩家把晶圆取走换对的即可（否则会产出「10μm 掩模版曝光 6μm 晶圆」的跨档坏片）。
        int coatedTier = ModFabItems.tierOf(waferSource);
        if (coatedTier >= 0 && tier != LithographyProcess.NO_TIER && coatedTier != tier) {
            return false;
        }
        for (ItemStack result : results) {
            ModFabItems.copyLayerFrom(result, waferSource);
            if (tier != LithographyProcess.NO_TIER) {
                ModFabItems.withTier(result, tier);
            }
        }
        if (!canInsertOutput(results)) {
            return false;   // 装不下 ⇒ 本轮不结算
        }
        insertOutput(results);
        // 消耗涂胶晶圆（掩模版是循环件，一个字节都不碰）。
        ItemStack wafer = items.get(SLOT_WAFER);
        wafer.shrink(LithographyBalance.WAFER_PER_OPERATION);
        if (wafer.isEmpty()) {
            items.set(SLOT_WAFER, ItemStack.EMPTY);
        }
        setChanged();
        return true;
    }

    /** <b>干跑</b>：产物槽能不能全放下 {@code results}（不碰真实库存）。 */
    private boolean canInsertOutput(List<ItemStack> results) {
        ItemStack slot = items.get(SLOT_OUTPUT);
        int limit = Math.min(64, results.isEmpty() ? 64 : results.get(0).getMaxStackSize());
        int total = 0;
        for (ItemStack r : results) {
            if (!slot.isEmpty() && !ItemStack.isSameItemSameComponents(slot, r)) {
                return false;
            }
            total += r.getCount();
        }
        return slot.isEmpty() ? total <= limit : slot.getCount() + total <= limit;
    }

    /** <b>真放</b>：把 {@code results} 写进产物槽（调用前必须已通过 {@link #canInsertOutput}）。 */
    private void insertOutput(List<ItemStack> results) {
        ItemStack slot = items.get(SLOT_OUTPUT);
        if (slot.isEmpty()) {
            items.set(SLOT_OUTPUT, results.get(0).copy());
            return;
        }
        slot.grow(results.get(0).getCount());
    }

    /**
     * <b>掩模版槽里那一档的档位</b>（护目镜 / 面板显示制程用）。
     *
     * @return 档位（0..3）；没插掩模版 / 插了不认识的物品时 {@link LithographyProcess#NO_TIER}
     */
    public int reticleTier() {
        ItemStack reticle = items.get(SLOT_RETICLE);
        if (reticle.isEmpty()) {
            return LithographyProcess.NO_TIER;
        }
        String path = BuiltInRegistries.ITEM.getKey(reticle.getItem()).getPath();
        return LithographyProcess.tierOfReticleId(path);
    }

    /** @return 当前曝光进度（0 .. {@link LithographyBalance#TICKS_PER_OPERATION} 刻）。 */
    public int getExposureProgress() {
        return exposureProgress;
    }

    // ── 只读窗口（界面用；BE 不 implements Container，见类 javadoc）─────────

    /** 读一格物品（只读）。 */
    public ItemStack getItem(int slot) {
        if (slot < 0 || slot >= SLOT_COUNT) {
            return ItemStack.EMPTY;
        }
        return items.get(slot);
    }

    /** 写一格物品（界面专用；不判「该不该放」，那在 {@code Slot#mayPlace}）。 */
    public void setItem(int slot, ItemStack stack) {
        if (slot < 0 || slot >= SLOT_COUNT) {
            return;
        }
        items.set(slot, stack);
        setChanged();
    }

    /** 从一格拿走若干个（界面专用）。 */
    public ItemStack removeItem(int slot, int amount) {
        ItemStack inSlot = getItem(slot);
        if (inSlot.isEmpty() || amount <= 0) {
            return ItemStack.EMPTY;
        }
        ItemStack taken = inSlot.split(amount);
        setChanged();
        return taken;
    }

    /** 把一格整个拿走（界面专用）。 */
    public ItemStack removeItemNoUpdate(int slot) {
        ItemStack inSlot = getItem(slot);
        if (inSlot.isEmpty()) {
            return ItemStack.EMPTY;
        }
        ItemStack taken = inSlot.copy();
        items.set(slot, ItemStack.EMPTY);
        setChanged();
        return taken;
    }

    /** @return 三格全空吗。 */
    public boolean isMachineEmpty() {
        for (int slot = 0; slot < SLOT_COUNT; slot++) {
            if (!items.get(slot).isEmpty()) {
                return false;
            }
        }
        return true;
    }

    /** 清空三格（界面适配器的 {@code clearContent}）。 */
    public void clearMachineContent() {
        for (int slot = 0; slot < SLOT_COUNT; slot++) {
            items.set(slot, ItemStack.EMPTY);
        }
        setChanged();
    }

    /** 玩家还够得着这台机器吗（界面每 tick 靠它关门）。 */
    public boolean stillValid(Player player) {
        if (this.level == null) {
            return false;
        }
        if (this.level.getBlockEntity(this.worldPosition) != this) {
            return false;
        }
        return player.distanceToSqr(this.worldPosition.getX() + 0.5D,
                this.worldPosition.getY() + 0.5D,
                this.worldPosition.getZ() + 0.5D) <= 64.0D;
    }

    /** 控制器被拆时把三格里的东西吐到世界里（由方块 {@code onRemove} 调）。 */
    public void dropContents() {
        if (level == null) {
            return;
        }
        for (int slot = 0; slot < SLOT_COUNT; slot++) {
            ItemStack stack = items.get(slot);
            if (!stack.isEmpty()) {
                Containers.dropItemStack(level,
                        worldPosition.getX() + 0.5, worldPosition.getY() + 0.5, worldPosition.getZ() + 0.5,
                        stack);
                items.set(slot, ItemStack.EMPTY);
            }
        }
    }

    // ── ContainerData（面板数据同步通道，照 MachineToolBlockEntity）──────────

    @Override
    public int getCount() {
        return DATA_COUNT;
    }

    /** 读一个数据槽：服务端现算、客户端读镜像；越界一律返回 0。 */
    @Override
    public int get(int index) {
        if (index < 0 || index >= DATA_COUNT) {
            return 0;
        }
        if (this.level == null || this.level.isClientSide) {
            return this.syncedMirror[index];
        }
        switch (index) {
            case DATA_PROGRESS:
                return exposureProgress;
            case DATA_REQUIRED:
                return LithographyBalance.TICKS_PER_OPERATION;
            case DATA_ENERGY:
                return energy.getEnergyStored();
            case DATA_ENERGY_MAX:
                return energy.getMaxEnergyStored();
            case DATA_FLAGS:
                return formed ? FLAG_FORMED : 0;
            case DATA_PROCESS_MICRON:
                int tier = reticleTier();
                return tier == LithographyProcess.NO_TIER ? 0 : LithographyProcess.micronOf(tier);
            case DATA_MANUAL_RUN:
                return this.manualRunEnabled ? 1 : 0;
            default:
                return 0;
        }
    }

    /** 写一个数据槽：<b>只有客户端会真的写进去</b>（服务端这一支恒只写镜像）。 */
    @Override
    public void set(int index, int value) {
        if (index < 0 || index >= DATA_COUNT) {
            return;
        }
        this.syncedMirror[index] = value;
    }

    // ── 护目镜读数（用户定为底层设计语言：能看状态）─────────────────────────

    /**
     * <b>光刻机自己的护目镜</b>：标题 + 成型态 + 掩模版制程 + 曝光进度 + 电力
     * + <b>未成型时「缺哪几格 / 该放什么」</b>。
     *
     * <p>🔴 缺格行是<b>整台机器唯一的「缺件」信息源</b>：10 件结构件（12 件里除控制器与
     * {@code fe_port}）靠 {@code IProxyHoveringInformation} 把悬停代理到本 BE（见
     * {@code StructurePartBlock#getInformationSource}）⇒ 玩家盯着任意一格结构件，
     * 看到的就是这一份读数（含缺格表）。
     * <p>🔸 2026-10-04：从「11 件」改成「10 件」—— {@code fe_port} 有了存在性 BE，
     * 但它<b>不</b>实现 {@code IHaveGoggleInformation} ⇒ 它的读数<b>仍然</b>走代理，
     * 所以对「代理覆盖面」而言它除外。
     *
     * <p>🔴 自己的键必须直接 {@code Component.translatable}：{@code CreateLang} 会拼上
     * {@code "create."} 命名空间前缀 ⇒ 变成不存在的键 ⇒ 回落显示原始键名。
     */
    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.lithography.title")
                        .withStyle(ChatFormatting.WHITE))
                .forGoggles(tooltip);
        // ① 成型态
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.lithography.status")
                        .withStyle(ChatFormatting.GRAY))
                .text(": ")
                .add(Component.translatable(formed
                                ? "tooltip.unit_operations.lithography.formed"
                                : "tooltip.unit_operations.lithography.unformed")
                        .withStyle(formed ? ChatFormatting.GREEN : ChatFormatting.RED))
                .forGoggles(tooltip, 1);
        // ② 掩模版制程（换掩模版 = 换制程）
        int tier = reticleTier();
        Component process = tier == LithographyProcess.NO_TIER
                ? Component.translatable("tooltip.unit_operations.lithography.process.none")
                : Component.literal(LithographyProcess.micronLabel(tier));
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.lithography.process")
                        .withStyle(ChatFormatting.GRAY))
                .text(": ")
                .add(process.copy().withStyle(ChatFormatting.AQUA))
                .forGoggles(tooltip, 1);
        // ③ 曝光进度（只在跑着时出现）
        if (exposureProgress > 0) {
            CreateLang.text(" ")
                    .add(Component.translatable("tooltip.unit_operations.lithography.progress")
                            .withStyle(ChatFormatting.GRAY))
                    .text(": ")
                    .add(CreateLang.number(exposureProgress))
                    .text(" / ")
                    .add(CreateLang.number(LithographyBalance.TICKS_PER_OPERATION))
                    .style(ChatFormatting.YELLOW)
                    .forGoggles(tooltip, 1);
        }
        // ④ 电力（与电解池同款一行）
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.lithography.current")
                        .withStyle(ChatFormatting.GRAY))
                .text(": ")
                .add(CreateLang.number(energy.getEnergyStored()))
                .text(" / ")
                .add(CreateLang.number(energy.getMaxEnergyStored()))
                .text(" FE")
                .style(ChatFormatting.GOLD)
                .forGoggles(tooltip, 1);
        // ⑤ 未成型 ⇒ 报缺（哪几格 + 该放什么）。
        //    🔴 数据不是在这里算的：来自 runValidation() 的判定结果（事件驱动 ——
        //       放置 / 拆 / 邻居变化 / 载入时各排一次队），本方法只负责显示。
        //    坐标是「相对控制器」的偏移，与扳手报缺同口径（同一次判定、同一份表）。
        if (!formed && mismatchCells.length > 0) {
            CreateLang.text(" ")
                    .add(Component.translatable("tooltip.unit_operations.lithography.missing")
                            .withStyle(ChatFormatting.GRAY))
                    .text(": ")
                    .add(CreateLang.number(mismatchCells.length))
                    .style(ChatFormatting.RED)
                    .forGoggles(tooltip, 1);
            int shown = Math.min(mismatchCells.length, GOGGLE_MISSING_LINES);
            int machineFacing = lastMachineFacing();
            for (int i = 0; i < shown; i++) {
                int cell = mismatchCells[i];
                int[] o = LithographyLayout.worldOffset(cell, machineFacing);
                CreateLang.text("   ")
                        .add(Component.literal("(" + o[0] + "," + o[1] + "," + o[2] + ") ")
                                .withStyle(ChatFormatting.DARK_GRAY))
                        .add(expectedName(cell).copy().withStyle(ChatFormatting.YELLOW))
                        .forGoggles(tooltip, 1);
            }
            if (mismatchCells.length > shown) {
                CreateLang.text("   ")
                        .add(Component.translatable("tooltip.unit_operations.lithography.missing_more",
                                        mismatchCells.length - shown)
                                .withStyle(ChatFormatting.DARK_GRAY))
                        .forGoggles(tooltip, 1);
            }
        }
        return true;
    }

    /**
     * 某一格「应该放什么」的显示名。
     * <p>空气格 ⇒ 「应为空气」（那格被别的方块占了）；其余走方块的本地化名。
     * 名字查不到时回落显示原始 id（宁可难看也别空 —— 护目镜是唯一通道）。
     */
    private static Component expectedName(int cell) {
        if (LithographyLayout.isAir(cell)) {
            return Component.translatable("tooltip.unit_operations.lithography.need_air");
        }
        ResourceLocation id = ResourceLocation.tryParse(LithographyLayout.expectedId(cell));
        if (id != null) {
            Block block = BuiltInRegistries.BLOCK.getOptional(id).orElse(null);
            if (block != null) {
                return block.getName();
            }
        }
        return Component.literal(LithographyLayout.expectedId(cell));
    }

    // ── 客户端同步（护目镜读数的送达通道）─────────────────────────────────
    //   口径照抄 GasPumpBlockEntity：getUpdateTag 首同步 + getUpdatePacket 脏 BE 包 +
    //   level.sendBlockUpdated(...) 推。🔴 没有这一段，客户端 BE 的物品/进度/电量恒为
    //   默认值，护目镜会显示「制程: 未插掩模版 / 电力: 0」——一个看起来正常、其实全错的假读数。

    /**
     * <b>四项签名任一变化就推一次更新包</b>（每 tick 只比几个字段，几乎零开销）。
     * <ul>
     *   <li><b>大变化</b>（成型态 / 掩模版）⇒ 立刻推；</li>
     *   <li><b>小变化</b>（电量 / 进度，曝光时每 tick 都在动）⇒ 最多每秒推一次
     *       （口径同电解池的「运行时每秒同步一次，不刷屏」）。</li>
     * </ul>
     */
    private void syncIfChanged() {
        int reticleHash = items.get(SLOT_RETICLE).hashCode();
        // 🔴 「缺哪几格」也算大变化：机器没成型时玩家在照护目镜补格子，
        //    每补对一格 mismatch 就变 —— 不推的话客户端永远停在第一次的缺格表上。
        int mismatchSig = Arrays.hashCode(mismatchCells);
        boolean bigChange = formed != lastSyncedFormed
                || reticleHash != lastSyncedReticle
                || mismatchSig != lastSyncedMismatch;
        boolean smallChange = energy.getEnergyStored() != lastSyncedEnergy
                || exposureProgress != lastSyncedProgress;
        if (!bigChange && !smallChange) {
            return;
        }
        long now = level == null ? 0L : level.getGameTime();
        if (!bigChange && now - lastSyncTick < LithographyBalance.RECIPE_RECHECK_TICKS) {
            return;   // 小变化节流：等下一次「每秒一次」的窗口
        }
        lastSyncedFormed = formed;
        lastSyncedReticle = reticleHash;
        lastSyncedMismatch = mismatchSig;
        lastSyncedEnergy = energy.getEnergyStored();
        lastSyncedProgress = exposureProgress;
        lastSyncTick = now;
        setChanged();
        if (level != null && !level.isClientSide) {
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_ALL);
        }
    }

    /**
     * <b>首次同步给客户端的数据</b>（进服 / 区块重载）。
     * <p>整份状态（三格物品 + 电量 + 进度）—— 护目镜要读掩模版档位与进度，缺一不可。
     */
    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        return saveWithoutMetadata(registries);
    }

    /** <b>方块更新时发给客户端的那一包</b>（{@code sendBlockUpdated} 的落点）。 */
    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    // ── 能力 / 存档 ────────────────────────────────────────────────────────

    /** FE 蓄电罐（由 {@code fe_port} 的块级 provider 转交出去）。 */
    public IEnergyStorage getEnergyStorage() {
        return energy;
    }

    /** 现在存了多少 FE。 */
    public int getStoredEnergy() {
        return energy.stored();
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.putInt(KEY_ENERGY, energy.stored());
        // 🔴 三格物品正规模板（ContainerHelper 写出的键名是 "Items"，与读端一致）。
        ContainerHelper.saveAllItems(tag, items, registries);
        tag.putInt(KEY_PROGRESS, exposureProgress);
        // 🔴 缺格表进存档 = 也进 getUpdateTag（= saveWithoutMetadata）⇒ 护目镜在客户端读得到。
        tag.putIntArray(KEY_MISMATCH, mismatchCells);
        tag.putBoolean(KEY_MANUAL_RUN, this.manualRunEnabled);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        energy.setStored(tag.getInt(KEY_ENERGY));
        ContainerHelper.loadAllItems(tag, items, registries);
        exposureProgress = tag.getInt(KEY_PROGRESS);
        // 🔴 缺格表（客户端由此拿到「缺哪几格」；服务端随后会由 runValidation 覆盖）。
        int[] loadedMismatch = tag.getIntArray(KEY_MISMATCH);
        mismatchCells = loadedMismatch == null ? new int[0] : loadedMismatch;
        this.manualRunEnabled = tag.contains(KEY_MANUAL_RUN)
                ? tag.getBoolean(KEY_MANUAL_RUN) : ManualRunControl.DEFAULT_ENABLED;
        // 🔴 成型态以方块状态为准（方块光是持久化的真值源）：客户端增量改状态时构造器
        //    不会重跑，只读一次字段会停在旧值 ⇒ 护目镜的「状态」行就是假的。
        BlockState live = getBlockState();
        if (live.hasProperty(LithographyControllerBlock.FORMED)) {
            this.formed = live.getValue(LithographyControllerBlock.FORMED);
        }
        // activeRecipe 是运行期缓存、不入档：读档后由 tick 重新查表命中。
        activeRecipe = null;
        recipeRecheckCooldown = 0;
    }
}
