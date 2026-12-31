/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.block.MachineFluidPortRefresh;
import com.rog.unit_operations.block.MachinePalette;
import java.util.Arrays;
import java.util.List;

import com.rog.unit_operations.block.ElectrolysisGasBalance;
import com.rog.unit_operations.block.GasSource;
import com.rog.unit_operations.block.MachineEnergyStorage;
import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.block.ManualRunnable;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.bootstrap.ModPoolBlockEntities;
import com.rog.unit_operations.bootstrap.ModPoolBlocks;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.gas.network.GasPortRefresh;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MachineSpecs;
import com.rog.unit_operations.multiblock.MultiblockController;

import com.simibubi.create.content.processing.basin.BasinBlock;
import com.simibubi.create.content.processing.basin.BasinBlockEntity;
import com.simibubi.create.content.processing.basin.BasinInventory;
import com.simibubi.create.foundation.blockEntity.behaviour.BlockEntityBehaviour;
import com.simibubi.create.foundation.blockEntity.behaviour.fluid.SmartFluidTankBehaviour;
import com.simibubi.create.foundation.item.SmartInventory;
import com.simibubi.create.foundation.utility.CreateLang;

import net.createmod.catnip.data.Couple;
import net.createmod.catnip.lang.LangBuilder;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.core.HolderLookup;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.Fluid;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.IItemHandlerModifiable;
import net.neoforged.neoforge.items.wrapper.CombinedInvWrapper;

/**
 * <b>化学反应池的方块实体</b> —— 工作盆 BE 的子类，把容量放大到用户要的口径。
 *
 * <h2>🔴 用户口径（2026-10-03 修订；2026-11-23 双流体修订）</h2>
 * 输入 <b>9 → 18</b> 格 · 输出 <b>9 格不变</b> · 液体输入 <b>2×4000 mB</b>
 * （气体 / 液体各占一罐，合计 8000），输出罐 <b>2×4000 mB</b> 从底面取走产物。
 *
 * <h2>🔴 2026-11-23 双流体这一版的三条关键改动</h2>
 * <ul>
 *   <li><b>输入侧 1×4000 → 2×4000</b>（{@code INPUT_TANK_COUNT=2}）：双流体
 *       {@code create:mixing} 配方（如 SO₂ + O₂ → SO₃）要求两种流体同时在场，
 *       单罐只能装一种 ⇒ 永远匹配不上。两罐各装一种，<b>不是</b>单罐混液。</li>
 *   <li><b>顶面仍返回 {@code null}</b>（收集室专用）；<b>底面改为产物出口</b>
 *       （{@code getFluidCapability(DOWN)} → {@link #getOutputFluidCapability()}）。</li>
 *   <li><b>不带面的 {@code fluidCapability} 仍只包输入侧</b>（电解池 override 依赖它），
 *       输出侧另经 {@link #getOutputFluidCapability()} 按底面 / 自建气体能力交出。</li>
 * </ul>
 * <p>🔸 沿革（逐字留）：上一版把输入做成 <b>1×4000</b>（{@code INPUT_TANK_COUNT=1}），
 * 理由是「总量与可进液量同数、避开多罐填充分配」。该版<b>解不开双流体配方</b> ——
 * 这正是本次审计发现的硬缺口；两罐版本按 2026-11-23 用户要求落地。
 *
 * <h2>🔴 为什么必须自己重建，而不是找个 setter</h2>
 * javap 核过 {@code BasinBlockEntity}：容量<b>没有任何钩子</b>
 * （无 {@code getInventorySize} / {@code createInventory} / {@code setCapacity}），
 * 两个 <b>private</b> 的缓存 {@code Couple invs / tanks} 也改不动。
 * ⇒ 只能在子类里把公开/受保护的那几个字段<b>整个换掉</b>，再把缓存那两处
 * <b>用覆盖的 getter 绕开</b>。
 *
 * <h2>三个坑逐条（都是 javap 核过的）</h2>
 * <ol>
 *   <li><b>private 缓存 Couple</b>：构造器里 {@code invs = Couple(inputInventory, outputInventory)}、
 *       {@code tanks = Couple(inputTank, outputTank)} 各建一次就再没人写。
 *       我们换了字段却不换这两个缓存 ⇒ 覆盖 {@link #getInvs()} / {@link #getTanks()}
 *       各自<b>现造一个</b> Couple 返回（字段此时非空，见坑 2 的注）。</li>
 *   <li><b>{@code getTotalFluidUnits()} 读的是 {@code getTanks()}</b>：
 *       它是 {@code public} 可覆盖 ⇒ 覆盖后走我们的新罐，液面渲染才对。
 *       ⚠️ 实测：基类那对 {@code tanks} 在构造器里创建时 {@code inputTank/outputTank}
 *       <b>还是 null</b>（它们要到 {@code addBehaviours} 才赋值）⇒ 基类自己返回的是
 *       {@code Couple(null,null)}。所以我们覆盖 {@code getTanks()} <b>不只是为了新容量</b>，
 *       也是让液面渲染<b>第一次真的读得到罐</b>。</li>
 *   <li><b>能力字段 {@code itemCapability / fluidCapability}</b>：
 *       {@code registerCapabilities} 的 provider 读的就是这两个字段 ⇒
 *       换库存/换罐后必须<b>一起重建</b>，否则管道接到的是旧的 9 格 / 1000 mB。
 *       两者都是 {@code protected}，子类可写。</li>
 * </ol>
 *
 * <p>🔴 <b>2026-12-27 沿革</b>：旧版在 {@code ModPoolBlockEntities#registerCapabilities}
 * 里为我们的 BE 类型重登物品 / 液体（电解池再加能量 / 化学池再加气体）。新一系 V5 起
 * 池子是多方块机器，所有进出只走标准端口（{@code machine_item_port / machine_fluid_port /
 * machine_gas_port / machine_fe_port}），由 {@code ModBlockCapabilities} 的端口 provider
 * 反查控制器 BE 调这些能力字段 ⇒ <b>BE 级重登已删除</b>（控制器本体不挂能力，
 * 否则漏斗 / 管道会绕过端口，玉也会把终端显示成容器）。
 * 下面这些字段仍保留给端口 provider / 护目镜 / 菜单读。
 */
public class ChemicalReactionPoolBlockEntity extends BasinBlockEntity
        implements GasSource, MultiblockController, ManualRunnable {

    /**
     * <b>池内积气罐在存档里的键</b>（两台池子共用；电解池的混合气也写在这里）。
     * <p>🔴 <b>public</b>：外部（思索场景 / 调试）要能按名字找到它，
     * 且键只有这一处定义 ⇒ 改名不会静默漂移。
     */
    public static final String NBT_GAS = "Gas";
    /** 手动运行开关（2026-12-30；默认待机，见 {@link ManualRunControl}）。 */
    private static final String NBT_MANUAL_RUN = ManualRunControl.NBT_KEY;

    /** 输入格数（用户口径：9 → 18）。 */
    public static final int INPUT_SLOTS = 18;
    /** 输出格数（保持 9）。 */
    public static final int OUTPUT_SLOTS = 9;
    /**
     * 输入侧罐数。
     * <p>🔴 <b>2 只</b>（2026-11-23 双流体缺口）：每罐各装<b>一种</b>流体，
     * 气体（O₂ / Cl₂ / SO₂ …）与液体（水 / 硫酸 / NaOH …）各占一罐。
     * {@code create:mixing} 的双流体配方（如 SO₂ + O₂ → SO₃）要求两个
     * {@code SizedFluidIngredient} 同时在场；单罐只能装一种流体 ⇒ 永远匹配不上。
     * <p>🔴 <b>不是</b>「单罐多流体」：两个罐各自仍只装一种流体（不同流体灌不进
     * 同一只 {@code FluidTank}），不会出现静默混液。
     * <p>⚠️ 第 5 参数 {@code enforceVariety}=false（见 {@link #addBehaviours}）：
     * 允许两只罐各装不同流体，正是双流体配方需要的行为。
     */
    public static final int INPUT_TANK_COUNT = 2;
    /** 输入侧<b>每罐</b>容量 mB（用户口径：4 桶 = 4000；2 罐合计 8000）。 */
    public static final int INPUT_CAPACITY = 4000;
    /**
     * 输出侧罐数（与 Create 工作盆同形，2 只）。
     * <p>🔴 2026-11-23 起输出侧<b>对外可见</b>：{@link #getFluidCapability(Direction)}
     * 的<b>底面</b>交出 {@link #getOutputFluidCapability()}，产物取得出。
     */
    public static final int OUTPUT_TANK_COUNT = 2;
    /** 输出侧每罐容量 mB（2 × 4000，流体产物从这里经底面取走）。 */
    public static final int OUTPUT_TANK_CAPACITY = 4000;

    // ── 池内积气（2026-10-03 池子积气 + 混合气这一轮）──────────────────────
    //
    //   🔴 用户裁定：
    //     · 气体从池子【顶面】出，但【顶面不许挂 FluidHandler 能力】——
    //       挂了能力，Create 的管道就按能力直接接上池子，收集室被绕过、白做；
    //     · 侧面不再出气（腾出来当输入面）；顶面出来的是一路【混合气】。
    //   ⇒ 落法：池子把气**积在自己肚子里**（本罐），顶面只对 {@link GasSource}
    //     的使用者（气体收集室）可见 —— 那是一个接口，不是能力。

    /**
     * <b>池内积气罐</b> —— <b>两台池子共用</b>的「肚子里的气瓶」。
     *
     * <p>🔴 <b>它对外不是能力</b>：{@link #getFluidCapability(Direction)} 对顶面返回
     * {@code null}、也从不在任何 provider 里交出本罐 ⇒ 管道够不着它。
     * 只有气体收集室经 {@link #peekGas()} / {@link #drainGas(int)}（{@link GasSource}）
     * 才拿得到。
     * <p>🔴 <b>容量与规格只有一处</b>（{@link ElectrolysisGasBalance#GAS_TANK_CAPACITY}）——
     * 化学反应池当前没有产气配方（永远空罐），但用同一个规格，
     * 将来配方一到就通，不会出现「两台池子气罐不一样大」。
     */
    protected final GasTank gasTank = new GasTank(ElectrolysisGasBalance.GAS_TANK_CAPACITY);

    /**
     * <b>侧面组合口缓存</b>（{@code fill}→输入罐 / {@code drain}→输出罐）。
     * <p>在 {@link #addBehaviours} 里建一次；转发的是两只罐<b>现成的能力</b>，
     * 不复制任何账。电解池经 {@link #sideOutputHandler()} 把「出」那半换成副产碱液罐。
     */
    private IFluidHandler combinedCapability;

    // ── 多方块（2026-11-26 全机实装）───────────────────────────────────────
    private static final String KEY_FORMED = "Formed";
    private static final String KEY_VALIDATED = "Validated";
    private static final String KEY_MISMATCH = "Mismatch";
    private boolean structureFormed;
    private boolean structureValidated;
    private boolean validateQueued = true;
    /** 结构兜底重验倒计时（爆炸 / 活塞 / 其它模组改方块收不到事件时用）。 */
    private int structureWatchdog;
    /** 手动运行开关（2026-12-30；默认 {@link ManualRunControl#DEFAULT_ENABLED} = false 待机）。 */
    private boolean manualRunEnabled = ManualRunControl.DEFAULT_ENABLED;
    private int[] mismatch = new int[0];
    /** 化学池没有 FE；电解池有自己的 energy，会覆盖 energyStorage()。 */
    private final IEnergyStorage emptyEnergy = new MachineEnergyStorage(0, 0);
    private final IItemHandler inputPortView;
    private final IItemHandler outputPortView;

    // ── 积气罐 → 客户端 的同步（2026-10-06 补：修「抽气: 无来源」假读数）────────
    //
    //   🔴 病根：积气罐的内容一变只走到 GasTank.onContentsChanged() 的 setChanged()
    //      —— 那是**只把区块标脏**（写盘用），**不发任何包**。而收集室的护目镜
    //      在**客户端**现算「上下邻格有没有气可抽」（GasChamberBlockEntity 读
    //      peekGas()）⇒ 客户端那份池子停在**区块加载那一刻**（那时还没气）
    //      ⇒ 护目镜恒报「抽气: 无来源」。
    //
    //   🔴 「发什么」这件事**不用我们做**（javap 现核，别多写一遍）：
    //      本类的父链是 BasinBlockEntity → SmartBlockEntity → CachedRenderBBBlockEntity
    //      → **SyncedBlockEntity**，而 SyncedBlockEntity 已经覆盖了全三件：
    //        · getUpdateTag(registries)  = writeClient(new CompoundTag(), registries)
    //          ⇒ 走我们的 write(...) ⇒ **天然带上 NBT_GAS**；
    //        · getUpdatePacket()         = ClientboundBlockEntityDataPacket.create(this)；
    //        · handleUpdateTag(tag, reg) = readClient(tag, reg) ⇒ 我们的 read(...)。
    //      🔸 顺带更正一条容易读错的常识：MC 的 BlockEntity#getUpdateTag 默认实现确实是
    //         `return new CompoundTag();`（空标签，javap 现核）—— 但那只对**直挂 BlockEntity**
    //         的件（如收集室 GasChamberBlockEntity）成立；本类踩不到那一条。
    //      ⇒ 缺的**只有「什么时候发」**：没有任何人因为积气罐变了而调 sendBlockUpdated。
    //
    //   🔴 已核实（javap -c 现核，**旁路排除**）：
    //      ElectrolysisCellBlockEntity.finishGasOperation 结尾调的
    //      BasinBlockEntity.notifyChangeOfContents() —— 它**只做一件事**：
    //      `this.contentsChanged = true;`（无任何发包）。而 `contentsChanged` 的
    //      消费者是 BasinBlockEntity.tick() 里的水龙头出液逻辑
    //      （getOperator / 水平邻居），**与积气罐无关**。
    //      ⇒ 「Create 会顺带把整份 NBT 广播出去」这条假设**不成立**，
    //      「什么时候发」必须我们自己补。
    //
    //   🔴 代价（如实记）：
    //      · 每轮结算最多少一次 sendBlockUpdated —— 包本身要到**区块广播那一刻**
    //        （本刻末）才现取 getUpdatePacket()/getUpdateTag() 打包，所以同一刻内
    //        重复标脏是**免费的**；
    //      · 节流按**游戏刻**去重（同一刻只推一次），不是「每 N 刻推一次」——
    //        这样不会把「本刻的最终内容」丢掉（打包发生在广播时刻，读到的就是终值），
    //        也就不需要额外挂一个每刻的 tick 钩子（**零每 tick 开销**）。

    /** 积气罐内容变过、还没推给客户端（仅服务端有意义）。 */
    private boolean gasClientDirty;

    /** 上次推积气罐同步的游戏刻（同刻去重用）。 */
    private long lastGasSyncTick = Long.MIN_VALUE;

    /**
     * 供子类（电解池）传入<b>自己的</b> BE 类型。
     */
    protected ChemicalReactionPoolBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);

        // ① 换大输入库存（18 格）。基类构造器给的是 9 格 BasinInventory。
        //    ⚠️ 重建后要自己把「内容变化 → 同步」的回调接上（基类接在旧那份上）。
        this.inputInventory = new BasinInventory(INPUT_SLOTS, this);
        // 🔴 2026-12-30 物品输入口连续投料修复：Create 的 BasinInventory.insertItem 默认按
        //    「工作盆配方匹配」口径 —— 同种物品只能占一格（别的槽已有同物品 / 想落到非首个
        //    空槽时直接拒收）。这会让物品输入口/漏斗/溜槽在首件之后把同种叠到一格上限就再也
        //    进不来（不可堆叠物甚至全机只能进 1 件），18 格缓冲形同虚设。
        //    packagerMode=true 让 BasinInventory.insertItem 顶部直接委托内部 SyncedStackHandler
        //    （标准 ItemStackHandler 语义：同种合并、满了落下一个空槽、透传 simulate；真实写入仍
        //    走 onContentsChanged → whenContentsChanged → notifyChangeOfContents）。
        //    只改自动化 / 输入口的插入路径；输出库存仍 forbidInsertion，GUI 槽位与电解池的
        //    电极自动搬运（getInputInventory() / setStackInSlot）不受影响。
        this.inputInventory.packagerMode = true;
        this.inputInventory.whenContentsChanged(slot -> notifyChangeOfContents());

        // ② 输出库存与基类同形（9 格、禁入、单格 64）。
        this.outputInventory = new BasinInventory(OUTPUT_SLOTS, this)
                .forbidInsertion()
                .withMaxStackSize(64);

        // ③ 物品能力字段（坑 3）：重建，否则管道拿到旧 9 格那份。
        this.itemCapability = new CombinedInvWrapper(this.inputInventory, this.outputInventory);

        // ④ 通用多方块端口视图：输入只插 / 输出只抽（全部格）。
        this.inputPortView = new PortView(this.inputInventory, true);
        this.outputPortView = new PortView(this.outputInventory, false);
    }

    /**
     * 方块实体工厂签名是 {@code (BlockPos, BlockState)}（NeoForge 1.21 是这样）。
     * 类型由这里显式给回，避免子类被创建成化学反应池的 BE 类型。
     */
    public ChemicalReactionPoolBlockEntity(BlockPos pos, BlockState state) {
        this(ModPoolBlockEntities.CHEMICAL_POOL.get(), pos, state);
    }

    // ── MultiblockController（2026-11-26 全机实装）──────────────────────────

    /**
     * 本池子的机器 id（{@code chemistry_pool} / {@code electrolysis_pool}，按方块注册名取）。
     *
     * <p>2026-12-26 第四代：正式控制器方块是 {@code chemistry_pool_terminal} /
     * {@code electrolysis_pool_terminal}（旧 {@code chemistry_pool} / {@code electrolysis_pool}
     * 仍注册兼容）—— 这里经 {@link ModPoolBlocks#machineIdForBlockPath(String)} 映射回
     * machine spec id，四种方块都能拿到正确 spec。
     */
    private String machineId() {
        String path = BuiltInRegistries.BLOCK.getKey(getBlockState().getBlock()).getPath();
        return ModPoolBlocks.machineIdForBlockPath(path);
    }

    @Override
    public MachineSpec spec() {
        MachineSpec spec = MachineSpecs.byId(machineId());
        if (spec == null) {
            throw new IllegalStateException("池子没有 MachineSpec: " + machineId());
        }
        return spec;
    }

    @Override
    public boolean isStructureFormed() {
        return this.structureFormed;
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
        if (state.hasProperty(BasinBlock.FACING)) {
            Direction d = state.getValue(BasinBlock.FACING);
            return d.getAxis().isHorizontal() ? d : Direction.NORTH;
        }
        return Direction.NORTH;
    }

    @Override
    public IEnergyStorage energyStorage() {
        return this.emptyEnergy;
    }

    @Override
    public IItemHandler inputItems() {
        return this.inputPortView;
    }

    @Override
    public IItemHandler outputItems() {
        return this.outputPortView;
    }

    @Override
    public float kineticSpeed() {
        return 0.0F;
    }

    @Override
    public float stressApplied() {
        return 0.0F;
    }

    /**
     * 2026-12-29 GAP-3：化学反应池终端（含电解池）不吃 Create 应力
     * （{@link #kineticSpeed()} / {@link #stressApplied()} 恒 0）⇒ 应力口不接轴、0 SU。
     */
    @Override
    public boolean usesStress() {
        return false;
    }

    /** @return 整机水平朝向（0..3；池子的 BasinBlock.FACING 六向，只取水平） */
    protected int machineFacingIndex() {
        BlockState state = getBlockState();
        if (state.hasProperty(BasinBlock.FACING)) {
            Direction d = state.getValue(BasinBlock.FACING);
            if (d.getAxis().isHorizontal()) {
                return PoolGeometry.facingIndexFrom2D(d.get2DDataValue());
            }
        }
        return MachineSpec.NORTH;
    }

    /**
     * <b>池子的 MachineSpec 核对</b>（化学池 / 电解池共用）。
     *
     * @return 判定结果；{@code null} = 客户端 / 没有世界 / 本次因未加载不下结论
     */
    public MachineSpec.Result runStructureValidation() {
        if (this.level == null || this.level.isClientSide) {
            return null;
        }
        MachineSpec spec = spec();
        BlockState state = getBlockState();
        if (state.hasProperty(BasinBlock.FACING)
                && !state.getValue(BasinBlock.FACING).getAxis().isHorizontal()) {
            // Create 的 lazyTick 可能把 FACING 写回 DOWN；先等它恢复水平朝向，
            // 否则会拿 north 去比整台布局，误判未成型。
            this.validateQueued = true;
            return null;
        }
        int machineFacing = machineFacingIndex();
        int count = spec.cellCount();
        String[] ids = new String[count];
        int[] facings = new int[count];
        Arrays.fill(facings, MachineSpec.NO_FACING);
        for (int cell = 0; cell < count; cell++) {
            int[] o = spec.worldOffset(cell, machineFacing);
            BlockPos p = this.worldPosition.offset(o[0], o[1], o[2]);
            if (!this.level.isLoaded(p)) {
                this.validateQueued = true;
                if (this.structureValidated) {
                    this.structureValidated = false;
                    setChanged();
                    sendData();
                }
                return null;
            }
            BlockState there = this.level.getBlockState(p);
            ids[cell] = BuiltInRegistries.BLOCK.getKey(there.getBlock()).toString();
            // 池子控制器用的是 Create BasinBlock.FACING（FACING_HOPPER，六向）；
            // 其余形状 / 端口用原版 HORIZONTAL_FACING。
            if (there.hasProperty(BasinBlock.FACING)) {
                Direction d = there.getValue(BasinBlock.FACING);
                if (d.getAxis().isHorizontal()) {
                    facings[cell] = PoolGeometry.facingIndexFrom2D(d.get2DDataValue());
                }
            } else if (there.hasProperty(net.minecraft.world.level.block.state.properties
                    .BlockStateProperties.HORIZONTAL_FACING)) {
                facings[cell] = PoolGeometry.facingIndexFrom2D(
                        there.getValue(net.minecraft.world.level.block.state.properties
                                .BlockStateProperties.HORIZONTAL_FACING).get2DDataValue());
            }
        }
        MachineSpec.Result result = spec.validate(ids, facings, machineFacing);
        int[] newMismatch = result.mismatchCells();
        boolean changed = !Arrays.equals(this.mismatch, newMismatch);
        this.mismatch = newMismatch;
        this.structureValidated = true;
        applyFormed(result.formed());
        applyPalette(result.formed());
        if (changed) {
            setChanged();
            sendData();
        }
        return result;
    }

    private void applyFormed(boolean value) {
        if (this.structureFormed == value) {
            return;
        }
        this.structureFormed = value;
        setChanged();
        sendData();
        // 成型 / 拆解翻转：让贴着本机标准气体口（含拓展接口级联）的气管重算连接臂。
        GasPortRefresh.refreshAroundMachine(this.level, this);
        // 成型 / 拆解翻转：让贴着本机标准流体口（含拓展接口级联）的 Create 流体管重算连接。
        MachineFluidPortRefresh.refreshAroundMachine(this.level, this);
    }

    /** 成型只变色：化学池 STEEL / 电解池 CLEAN；拆解恢复 NEUTRAL。 */
    private void applyPalette(boolean formed) {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        MachineSpec spec = spec();
        int machineFacing = machineFacingIndex();
        MachinePalette.Palette palette = formed
                ? ("chemistry_pool".equals(machineId())
                        ? MachinePalette.Palette.STEEL
                        : MachinePalette.Palette.CLEAN)
                : MachinePalette.Palette.NEUTRAL;
        for (int cell = 0; cell < spec.cellCount(); cell++) {
            int[] o = spec.worldOffset(cell, machineFacing);
            BlockPos p = this.worldPosition.offset(o[0], o[1], o[2]);
            if (!this.level.isLoaded(p)) {
                continue;
            }
            BlockState there = this.level.getBlockState(p);
            // 中控台 / 通用件用同一个 palette 属性；池体中控台是 spec 里的 SHELL 格。
            if (there.hasProperty(MachinePalette.PALETTE)) {
                if (there.getValue(MachinePalette.PALETTE) != palette) {
                    this.level.setBlock(p, there.setValue(MachinePalette.PALETTE, palette),
                            Block.UPDATE_CLIENTS);
                }
                continue;
            }
        }
    }

    @Override
    public void tick() {
        if (this.level == null) {
            return;
        }
        if (!this.level.isClientSide && this.validateQueued) {
            this.validateQueued = false;
            runStructureValidation();
        } else if (!this.level.isClientSide
                && ++this.structureWatchdog >= MultiblockController.WATCHDOG_TICKS) {
            // 兜底：爆炸 / 活塞 / 其它模组直接改方块不一定发得到放拆事件。
            this.structureWatchdog = 0;
            this.validateQueued = true;
        }
        // 未成型：不跑 Create basin 的加工（水龙头出液 / 配方推进都停）。
        if (!isStructureFormed()) {
            return;
        }
        if (!this.manualRunEnabled) {
            // 手动停止 / 默认待机（2026-12-30）：冻结 Create 工作盆加工（保留进度 / 输入；再按开始恢复）。
            return;
        }
        super.tick();
    }

    // ── 手动运行开关（2026-12-30；服务端校验入口）──────────────────────────────

    /** @return 手动运行开关是否已打开（true = 已开始 / 可推进；false = 已停止 / 待机）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.manualRunEnabled;
    }

    /**
     * 设置手动运行开关（服务端校验入口：客户端调用返回 false）。
     * <p>停止只冻结推进与空闲启动（保留进度 / 电极 / 电解液 / 积气），再按开始从原进度续跑。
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
        notifyUpdate();
        return true;
    }

    /** 通用端口视图：把一组库存按一个方向暴露。 */
    private static final class PortView implements IItemHandler {
        private final IItemHandler handler;
        private final boolean insertAllowed;

        PortView(IItemHandler handler, boolean insertAllowed) {
            this.handler = handler;
            this.insertAllowed = insertAllowed;
        }

        @Override
        public int getSlots() {
            return this.handler.getSlots();
        }

        @Override
        public ItemStack getStackInSlot(int slot) {
            return this.handler.getStackInSlot(slot);
        }

        @Override
        public ItemStack insertItem(int slot, ItemStack stack, boolean simulate) {
            return this.insertAllowed ? this.handler.insertItem(slot, stack, simulate) : stack;
        }

        @Override
        public ItemStack extractItem(int slot, int amount, boolean simulate) {
            return this.insertAllowed ? ItemStack.EMPTY
                    : this.handler.extractItem(slot, amount, simulate);
        }

        @Override
        public int getSlotLimit(int slot) {
            return this.handler.getSlotLimit(slot);
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return this.insertAllowed && this.handler.isItemValid(slot, stack);
        }
    }

    // ── 池内积气的读写 / GasSource ──────────────────────────────────────

    @Override
    protected void read(CompoundTag tag, HolderLookup.Provider registries, boolean clientPacket) {
        super.read(tag, registries, clientPacket);
        if (tag.contains(NBT_GAS)) {
            // 🔴 FluidTank 的 NBT 走 FluidStack.save/parse（带组件）⇒ 混合气的成分表一并往返。
            gasTank.readFromNBT(registries, tag.getCompound(NBT_GAS));
        }
        this.structureFormed = tag.getBoolean(KEY_FORMED);
        this.structureValidated = tag.getBoolean(KEY_VALIDATED);
        this.mismatch = tag.getIntArray(KEY_MISMATCH);
        this.manualRunEnabled = tag.contains(NBT_MANUAL_RUN)
                ? tag.getBoolean(NBT_MANUAL_RUN) : ManualRunControl.DEFAULT_ENABLED;
        if (!clientPacket) {
            this.validateQueued = true;
        }
    }

    @Override
    public void write(CompoundTag tag, HolderLookup.Provider registries, boolean clientPacket) {
        super.write(tag, registries, clientPacket);
        CompoundTag gas = new CompoundTag();
        gasTank.writeToNBT(registries, gas);
        tag.put(NBT_GAS, gas);
        tag.putBoolean(KEY_FORMED, this.structureFormed);
        tag.putBoolean(KEY_VALIDATED, this.structureValidated);
        tag.putIntArray(KEY_MISMATCH, this.mismatch);
        tag.putBoolean(NBT_MANUAL_RUN, this.manualRunEnabled);
    }

    // ── 积气罐的客户端同步（2026-10-06；见 gasClientDirty 那段注释）────────────
    //
    //   🔴 这里**只**做「什么时候发」，**不**重写「发什么」：
    //      父链上的 SyncedBlockEntity 已经覆盖了 getUpdateTag / getUpdatePacket /
    //      handleUpdateTag 三件（javap 现核，内容见 gasClientDirty 那段注释），
    //      重写它们等于抄第二份 —— 而且我们这边的返回类型还得跟着父类协变
    //      （父类返回的是 ClientboundBlockEntityDataPacket，不是 Packet<ClientGamePacketListener>）。

    /**
     * <b>积气罐变过 ⇒ 推一次方块更新给客户端</b>（护目镜读的就是客户端那一份罐）。
     *
     * <p>🔴 <b>节流口径：按游戏刻去重</b>（同一刻只标脏一次），不是「每 N 刻推一次」。
     * 理由见 {@code gasClientDirty} 那段注释：真正的打包发生在<b>本刻末的区块广播</b>
     * （{@code javap -c} 现核 {@code ChunkHolder.broadcastBlockEntity} →
     * {@code be.getUpdatePacket()}），所以「同刻去重」既不会丢终值、
     * 又不需要额外挂 tick 钩子（<b>零每 tick 开销</b>）。
     * <p>只读、不改账：本方法<b>不碰</b>积气罐的内容（产气 / 抽气结算是别人的事）。
     */
    private void syncGasToClient() {
        if (!gasClientDirty || level == null || level.isClientSide) {
            return;
        }
        long now = level.getGameTime();
        if (now == lastGasSyncTick) {
            return;                 // 本刻已经标过脏 ⇒ 广播那一刻会取到终值，不必再标
        }
        lastGasSyncTick = now;
        gasClientDirty = false;
        level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_ALL);
    }

    /**
     * {@inheritDoc}
     * <p>🔸 返回<b>快照</b>（{@code copy()}）：调用方拿到的是只读的一份，
     * 改它不会动池子的账。
     */
    @Override
    public FluidStack peekGas() {
        FluidStack gas = gasTank.getFluid();
        return gas.isEmpty() ? FluidStack.EMPTY : gas.copy();
    }

    /** {@inheritDoc} */
    @Override
    public FluidStack drainGas(int maxAmount) {
        if (maxAmount <= 0) {
            return FluidStack.EMPTY;
        }
        return gasTank.drain(maxAmount, IFluidHandler.FluidAction.EXECUTE);
    }

    /**
     * <b>往池内积气罐里收一批气：能收多少收多少，收不下的那部分「直接漏掉消失」。</b>
     *
     * <h2>🔴 这条口径是哪来的（用户 2026-10-06）</h2>
     * 用户原话：「<b>只有气体接口和气体管道的末端还有两个池子生成的未收集的气会直接
     * 漏掉消失</b>，其他的不会，默认有封装气体的能力」。
     * ⇒ 「未收集的气」＝ 罐里放不下的那一部分：<b>不另存、不憋停、直接丢掉</b>。
     * 与液体两条罐（输入罐 / 副产碱液罐）相反 —— 那两只有能力、管道抽得走，
     * 所以照旧「放不下就不结算」（见各调用方）。
     *
     * <h2>🔴 为什么口径写在父类（本类）</h2>
     * 这台池子<b>两台共用</b>：{@code electrolysis_pool}（电解池，当前唯一在产气的）与
     * {@code chemistry_pool}（化学反应池，当前没有产气配方 ⇒ 恒空罐）。
     * 口径落在父类 ⇒ 化学反应池将来接上产气配方时<b>自动</b>是同一套，
     * 结构上不会出现「两台池子对漏气的态度不一样」。
     *
     * <h2>🔴 它<b>不</b>干跑、也<b>不</b>回答「够不够」</h2>
     * 返回值是「<b>真正收进去多少 mB</b>」（{@code 批次 − 收进去的} 就是漏掉的那一份）。
     * ⚠️ 调用方<b>不许</b>因为「没收全」而回退结算 —— 那正是被改掉的旧口径
     * （旧版在电解池里先 SIMULATE 干跑，罐满即 {@code return false} ⇒ 电解憋停）。
     * <p>🔴 <b>成分校验一条没少</b>：罐里已是<b>别的成分</b>的混合气时，
     * {@link GasTank#forceFill} 的 {@code isSameFluidSameComponents} 会让它收进去 0 mB
     * ⇒ 这一批<b>整批</b>漏掉（绝不把两种成分静默混成一罐）。要换成分，
     * 得先让收集室把旧气抽走 —— 与「未收集的气漏掉」是同一句话。
     *
     * @param gas 要收的一批气（mB 已定）；空栈 ⇒ 返回 0
     * @return 真正收进罐里的量（mB）；剩下的部分<b>没有去处</b>，即「漏掉消失」
     */
    protected int collectGasOrVent(FluidStack gas) {
        if (gas.isEmpty()) {
            return 0;
        }
        // 能收多少：容量角度 = 罐内空余（算式在纯类里，唯一真值点）；
        // 成分角度（罐里是不是同一种混合气）由 forceFill 自己兜底。
        int free = Math.max(0, gasTank.getCapacity() - gasTank.getFluidAmount());
        int keep = ElectrolysisGasBalance.collectedAmount(gas.getAmount(), free);
        if (keep <= 0) {
            return 0;   // 罐满（或装着别的成分）⇒ 这一批整批漏掉，一个 mB 也不留
        }
        // 只把「收得下的那一份」交给罐：剩下的是**故意不要**的（漏掉消失），不是「没搬完」。
        return gasTank.forceFill(gas.copyWithAmount(keep), IFluidHandler.FluidAction.EXECUTE);
    }

    /**
     * <b>按面取流体能力</b>（2026-11-23 侧面组合口）：
     * <ul>
     *   <li><b>顶面（UP）</b> → {@code null}（保持<b>收集室专用</b>：气体只能经
     *       {@link GasSource} 由气体收集室抽走，管道接不上顶面）；</li>
     *   <li><b>其余侧面 / 底面</b> → {@link #getCombinedCapability()}：<b>组合口</b>
     *       —— {@code fill} 只进输入罐、{@code drain} 只出输出罐。这样侧面管道
     *       既能灌料、也能抽产物，与工作盆原生行为一致；</li>
     *   <li><b>不带面（{@code side == null}）</b> → 输入罐（{@link #getFluidCapability()}），
     *       供 Create {@code BasinRecipe.apply} 匹配双流体输入，且电解池 override 依赖它。</li>
     * </ul>
     *
     * <h2>🔴 为什么顶面仍返回 {@code null}</h2>
     * Create 的管道<b>按能力找对象</b>：邻居 {@code hasFluidCapability} 为真才长臂接上。
     * 顶面没有能力 ⇒ 管道接不到池子顶面；气只能积在 {@link #gasTank} 里，
     * 由气体收集室经 {@link GasSource} 抽走。
     *
     * @param side 被问的那一面；{@code null}（不带面）返回输入罐
     * @return 该面应暴露的处理器；<b>顶面返回 {@code null}</b>，其余侧面返回组合口
     */
    public IFluidHandler getFluidCapability(Direction side) {
        if (side == Direction.UP) {
            return null;
        }
        if (side == null) {
            return getFluidCapability();   // 不带面：输入罐（配方匹配 / 电解池依赖）
        }
        return getCombinedCapability();
    }

    /**
     * <b>侧面组合口</b>（{@code fill} 只进输入罐、{@code drain} 只出输出罐）。
     * <p>🔴 <b>同一本账</b>：{@link CombinedPort} 只是把两个<b>现成的</b>能力转发出去，
     * 不复制罐、不另算账。{@code drain} <b>绝不</b>碰输入罐，反应物不会被侧面管道抽走。
     * <p>🔸 延迟构建：{@code addBehaviours} 之后罐才存在；首次查询前若还没建，
     * 就在 {@link #addBehaviours} 里重建，保证拿到的永远是最新的两只罐。
     *
     * @return 组合口（输入罐在前、输出罐在后）
     */
    public IFluidHandler getCombinedCapability() {
        if (combinedCapability == null) {
            IFluidHandler in = inputTank == null ? null : inputTank.getCapability();
            combinedCapability = new CombinedPort(in, sideOutputHandler());
        }
        return combinedCapability;
    }

    /**
     * <b>标准液体端口视图（按角色窄化，2026-12-29 GAP-2）</b>：复用 {@link CombinedPort}
     * 的同一本账转发，按端口角色只交出其中一半：
     * <ul>
     *   <li>{@link MachineRole#FLUID_IN} → 只暴露输入罐（只能灌，{@code drain} 恒空）；</li>
     *   <li>{@link MachineRole#FLUID_OUT} → 只暴露产物罐（化学池 = 输出罐；电解池 =
     *       副产碱液罐，经 {@link #sideOutputHandler()} 虚分派）；只能抽，{@code fill} 恒 0；</li>
     *   <li>其它角色 → 组合口（既有行为）。</li>
     * </ul>
     *
     * @param role 端口角色（来自布局表反查）
     * @return 按角色窄化的端口视图
     */
    public IFluidHandler getFluidPortCapability(MachineRole role) {
        if (role == MachineRole.FLUID_IN) {
            IFluidHandler in = inputTank == null ? null : inputTank.getCapability();
            return new CombinedPort(in, null);
        }
        if (role == MachineRole.FLUID_OUT) {
            return new CombinedPort(null, sideOutputHandler());
        }
        return getCombinedCapability();
    }

    /**
     * <b>组合口里「出」的那一半</b> —— 化学池是输出罐；电解池覆盖为副产碱液罐
     * （{@code sideOutputHandler()} 的虚调用 ⇒ 两个池子各自交给自己的产物罐）。
     *
     * @return 只被 {@link CombinedPort#drain} 使用的处理器（可为 {@code null}）
     */
    protected IFluidHandler sideOutputHandler() {
        return outputTank == null ? null : outputTank.getCapability();
    }

    /**
     * <b>输出罐对外能力</b>（护目镜产物行 / 直接读输出罐用）。
     * <p>🔴 返回的是<b>工作盆自己那只</b> {@code outputTank}（Create 的 mixing 配方
     * 由 {@code BasinBlockEntity.acceptOutputs} 把流体产物放进它），不是副本。
     *
     * @return 输出罐处理器（{@code addBehaviours} 之后非 {@code null}）
     */
    public IFluidHandler getOutputFluidCapability() {
        return outputTank == null ? null : outputTank.getCapability();
    }

    /**
     * <b>「只进输入、只出输出」的组合口</b>（2026-11-23 侧面组合口）。
     *
     * <h2>🔴 语义</h2>
     * <ul>
     *   <li>{@link #fill} → <b>只转发给输入罐</b>（管道从任意非顶面灌料）；</li>
     *   <li>{@link #drain} → <b>只转发给输出罐</b>（管道从任意非顶面抽产物），
     *       <b>绝不</b>抽走输入罐里的反应物；</li>
     *   <li>读取面（{@code getTanks / getFluidInTank / getTankCapacity}）按
     *       输入罐在前、输出罐在后拼接，便于读数 / 气体管网看总量。</li>
     * </ul>
     * <p>🔴 <b>同一本账</b>：本类只持有两个<b>现成的</b> {@link IFluidHandler} 引用并原样转发，
     * 不复制罐、不另存内容 —— 改它就是在改池子的账。
     * <p>⚠️ 之所以不用 Create 的 {@code CombinedTankWrapper}：那个包装器的 {@code drain}
     * 会把<b>所有</b>成员罐都抽（包括输入罐），不符合本池「反应物不能被侧面抽走」的口径。
     */
    protected static final class CombinedPort implements IFluidHandler {

        /** 进料那一半（{@code fill} 只走它）。 */
        private final IFluidHandler input;
        /** 产物那一半（{@code drain} 只走它）。 */
        private final IFluidHandler output;

        CombinedPort(IFluidHandler input, IFluidHandler output) {
            this.input = input;
            this.output = output;
        }

        private int inputTanks() {
            return input == null ? 0 : input.getTanks();
        }

        @Override
        public int getTanks() {
            return inputTanks() + (output == null ? 0 : output.getTanks());
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            int n = inputTanks();
            if (tank < n) {
                return input.getFluidInTank(tank);
            }
            if (output == null) {
                return FluidStack.EMPTY;
            }
            int j = tank - n;
            return j < output.getTanks() ? output.getFluidInTank(j) : FluidStack.EMPTY;
        }

        @Override
        public int getTankCapacity(int tank) {
            int n = inputTanks();
            if (tank < n) {
                return input.getTankCapacity(tank);
            }
            if (output == null) {
                return 0;
            }
            int j = tank - n;
            return j < output.getTanks() ? output.getTankCapacity(j) : 0;
        }

        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            int n = inputTanks();
            if (tank < n) {
                return input.isFluidValid(tank, stack);
            }
            if (output == null) {
                return false;
            }
            int j = tank - n;
            return j < output.getTanks() && output.isFluidValid(j, stack);
        }

        /** 🔴 只进输入罐。 */
        @Override
        public int fill(FluidStack resource, FluidAction action) {
            return input == null ? 0 : input.fill(resource, action);
        }

        /** 🔴 只出输出罐（不碰输入罐）。 */
        @Override
        public FluidStack drain(FluidStack resource, FluidAction action) {
            return output == null ? FluidStack.EMPTY : output.drain(resource, action);
        }

        /** 🔴 只出输出罐（不碰输入罐）。 */
        @Override
        public FluidStack drain(int maxDrain, FluidAction action) {
            return output == null ? FluidStack.EMPTY : output.drain(maxDrain, action);
        }
    }

    /**
     * <b>池内积气罐</b>（两台池子共用）。
     *
     * <p>🔴 它是<b>内部类</b>（非 static）：内容一变要叫外层 BE 的 {@code setChanged()}
     * （写盘 / 同步），内部类能直接调。
     * <p>🔴 它<b>只被 {@link GasSource} 的两个方法与池子自己的产气逻辑碰</b>，
     * 不作为能力交给任何邻居。
     * <p>🔴 <b>往里放气一律走
     * {@link ChemicalReactionPoolBlockEntity#collectGasOrVent(FluidStack)}</b>
     * （不是各处直接 {@code forceFill}）：那条口径是「收得下多少收多少，
     * 收不下的<b>漏掉消失</b>」（用户 2026-10-06），池子的每个产气支路都从它进门。
     */
    protected final class GasTank extends FluidTank {

        GasTank(int capacity) {
            super(capacity);
        }

        /**
         * 往里放气（子类产气用）。
         * <p>🔸 只是给 {@code super.fill} 一个<b>带名字的口子</b>，方便阅读；
         * 语义与 {@link FluidTank#fill} 完全一致（含
         * {@code isSameFluidSameComponents} 的组件校验 —— 成分不同的混合气灌不进同一只罐，
         * 这正是「不许静默混成第三种成分」的保证）。
         */
        int forceFill(FluidStack resource, IFluidHandler.FluidAction action) {
            return super.fill(resource, action);
        }

        @Override
        protected void onContentsChanged() {
            setChanged();
            // 🔴 2026-10-06：光 setChanged() 只把区块标脏（写盘用）**不发包** ——
            //    收集室的护目镜在客户端读的是**这一份罐**，不补这一句它恒为空
            //    ⇒ 护目镜恒报「抽气: 无来源」（本次要修的那个假读数）。
            //    节流与代价见 syncGasToClient / gasClientDirty 的注释。
            gasClientDirty = true;
            syncGasToClient();
        }
    }

    /**
     * 换液体罐（坑 1/3 的落点）。
     * <p>做法：先让基类把它的行为装好（直接带输入/过滤/皮带那几个），
     * 再把它的两只 1000 mB 罐<b>从表里摘掉</b>、换成我们的口径，
     * 最后重建 {@code fluidCapability}。
     * <p>🔴 <b>输入侧 2×4000</b>（每罐 4000，合计 8000，双流体各占一罐）；
     * <b>输出侧 2×4000</b> 经 {@link #getOutputFluidCapability()} 从<b>底面</b>交出。
     * 不带面的 {@code fluidCapability} 仍只包输入侧（电解池 override 依赖它）。
     * <p>⚠️ {@code whenFluidUpdates} 的回调基类用的是「把 contentsChanged 置 true」——
     * 那正是 {@link BasinBlockEntity#notifyChangeOfContents()} 做的事，等价。
     */
    @Override
    public void addBehaviours(List<BlockEntityBehaviour> behaviours) {
        super.addBehaviours(behaviours);

        behaviours.remove(inputTank);
        behaviours.remove(outputTank);

        // 第 5 参数 = enforceVariety：
        //   输入侧 false ⇒ 两只罐可以各装一种流体（气体一罐、液体一罐），
        //   这是双流体 create:mixing 配方能匹配的前提；每只罐内部仍只装一种流体。
        inputTank = new SmartFluidTankBehaviour(
                SmartFluidTankBehaviour.INPUT, this, INPUT_TANK_COUNT, INPUT_CAPACITY, false)
                .whenFluidUpdates(this::notifyChangeOfContents);
        outputTank = new SmartFluidTankBehaviour(
                SmartFluidTankBehaviour.OUTPUT, this, OUTPUT_TANK_COUNT, OUTPUT_TANK_CAPACITY, true)
                .whenFluidUpdates(this::notifyChangeOfContents)
                .forbidInsertion();

        behaviours.add(inputTank);
        behaviours.add(outputTank);

        // 🔴 不带面的 {@link #getFluidCapability()} 仍只暴露输入侧
        //    （电解池的 override 依赖它 = 电解液）。
        //    侧面/底面经 {@link #getCombinedCapability()} 的组合口交出（2026-11-23）：
        //    fill → 输入罐、drain → 输出罐（电解池 drain → 副产碱液罐），同一本账。
        this.fluidCapability = inputTank.getCapability();
        this.combinedCapability = new CombinedPort(inputTank.getCapability(), sideOutputHandler());
    }

    /** 坑 2：覆盖缓存 getter，返回<b>当前字段</b>这一对罐（液面渲染走它）。 */
    @Override
    public Couple<SmartFluidTankBehaviour> getTanks() {
        return Couple.create(inputTank, outputTank);
    }

    /** 坑 1：覆盖缓存 getter，返回<b>当前字段</b>这一对库存。 */
    @Override
    public Couple<SmartInventory> getInvs() {
        return Couple.create(inputInventory, outputInventory);
    }

    /**
     * 🔴 <b>夺回朝向</b> —— 病根：Create 的 {@link BasinBlockEntity#lazyTick()} 里调了
     * {@code private void updateSpoutput()}（{@code javap} 核过：它<b>是 private、
     * 覆盖不掉</b>），后者把 {@code BasinBlock.FACING} 当成「水龙头输出方向」：
     * 先默认 {@code result = Direction.DOWN}，再在四个水平邻居里找
     * {@code BasinBlock.canOutputTo(...)} 的；<b>一个都没有</b>（普通池子旁边没漏斗/水渠/传动带）
     * ⇒ {@code result} 停在 {@code DOWN} ⇒ {@code level.setBlockAndUpdate(pos, state.setValue(FACING, DOWN))}。
     * <p>⇒ 用户看到的两个症状是同一个病根：池子放下后<b>过一秒（lazyTick）</b>，
     * 本体回默认朝向；电极渲染器那一拍读到的是<b>另一份</b>状态（见
     * {@code ElectrolysisCellRenderer#renderSafe}）⇒ 看起来「电极晚一拍才转正」。
     *
     * <h2>拦法</h2>
     * {@code lazyTick} 是 {@code public}、可覆盖 ⇒ 在<b>它前后各读一次关卡状态</b>：
     * <ul>
     *   <li>进 {@code super.lazyTick()} <b>之前</b>记下当时的水平朝向（此时还没被改）；</li>
     *   <li>出来之后，<b>只有当</b>它被写成了 {@code DOWN}</li>
     *   <li>（且我们记下的是个真水平朝向）<b>才</b>写回去。</li>
     * </ul>
     * 🔴 <b>为什么两条都要能成立</b>：{@code updateSpoutput} 写回 {@code DOWN}
     * ⇔ 「没有任何可输出的水平邻居」⇔ 「没接水龙头」；一旦<b>真接了</b>
     * （{@code canOutputTo} 为真），它会写一个水平方向、我们<b>原样放行</b>
     * ⇒ 水龙头那条语义仍然活着，只有「没有水龙头」时才把玩家/扳手选的朝向还回来。
     * <p>⚠️ 代价：没接水龙头时每个 lazyTick 会多一次 {@code setBlockAndUpdate}
     * （Create 先写 DOWN、我们再写回）。两次都在<b>同一个 tick 内</b>，区块变更表只留最后一个
     * ⇒ 客户端看不到中间态、不会闪。
     */
    @Override
    public void lazyTick() {
        if (level == null || level.isClientSide) {
            super.lazyTick();
            return;
        }
        BlockState before = level.getBlockState(worldPosition);
        // 2026-12-30：判「有没有 FACING 属性」而不是「是不是 BasinBlock」——
        //   电解池终端已改成普通方块（ElectrolysisPoolBlock，FACING 仍是 FACING_HOPPER =
        //   BasinBlock.FACING 同一实例），但它的 BE 仍继承 BasinBlockEntity ⇒ Create 的
        //   updateSpoutput() 照跑，这里必须继续「夺回朝向」。后面的 before.getValue /
        //   after.getValue 只在属性存在且仍是同一种方块时执行，对新方块安全。
        if (!before.hasProperty(BasinBlock.FACING)) {
            super.lazyTick();   // 方块没有 FACING 属性（理论上到不了），保险起见不碰状态
            return;
        }
        Direction wanted = before.getValue(BasinBlock.FACING);
        super.lazyTick();   // ← Create 在这里可能把 FACING 写回 DOWN
        BlockState after = level.getBlockState(worldPosition);
        if (after.getBlock() != before.getBlock()) {
            return;         // 方块已被换掉/拆掉，别碰
        }
        if (wanted.getAxis().isHorizontal() && !after.getValue(BasinBlock.FACING).getAxis().isHorizontal()) {
            // 2026-12-29 性能：恢复朝向只更新客户端（UPDATE_CLIENTS）——
            //   不再对六邻（气管 / 控制器 / 端口）发第二轮 neighborChanged，
            //   避免每个 lazyTick 触发邻格 HIGH tick + 半径 16 整网 BFS。
            //   方块态在服务端照常写回（校验 / 渲染 / 护目镜读到的是水平朝向）。
            level.setBlock(worldPosition, after.setValue(BasinBlock.FACING, wanted), Block.UPDATE_CLIENTS);
            // 朝向恢复后重新核对一次（校验会跳过 DOWN 态，见 runStructureValidation）。
            this.validateQueued = true;
        }
    }

    /** 能力登记处要用（{@code protected} 字段的公开读数）。 */
    public IItemHandlerModifiable getItemCapability() {
        return itemCapability;
    }

    /** 能力登记处要用（{@code protected} 字段的公开读数）。 */
    public IFluidHandler getFluidCapability() {
        return fluidCapability;
    }

    // ── 护目镜：池子自己的措辞（不套工作盆那套）─────────────────────────
    //
    // 🔴 设计：不调 super.addToGoggleTooltip(...)。基类那句给的是
    //    gui.goggles.basin_contents「工作盆内容物」+ 通用流体行，与用户要的
    //    「反应液 / 电解液」措辞冲突。这里改成：
    //      · 标题 = 池子自己的名字；
    //      · 液体行 = 池子自己的标签 + 「量 / 容量 mB」（容量恒为 4000，始终可见）；
    //      · 固体行 = 池子自己的标签 + 物品 ×N。
    //    信息量不减（流体多少 mB、里面有什么都在），只是措辞换成池子自己的。
    //
    // 🔴 为什么用 LangBuilder.forGoggles：基类就是这么缩进的，沿用同一套
    //    才能与 Create 其它护目镜观感一致（indent 0 = 标题，1 = 条目）。

    /**
     * 护目镜标题行（indent 0）。
     * <p>🔴 <b>自己的键必须直接走 {@link Component#translatable}，绝不能走 CreateLang</b>：
     * {@code CreateLang.translate(...)} 内部是 {@code new LangBuilder("create")} 再
     * {@code translate(key)}，而 {@code LangBuilder.translate} 的拼接配方是
     * {@code namespace + "." + key} ⇒ 我们的键会被拼成
     * {@code create.tooltip.unit_operations.chemistry_pool.title}（不存在的键）
     * ⇒ MC 回落显示<b>原始键名</b>（用户实测现象）。
     * <p>这里只用 {@code CreateLang.builder()} 取 {@code forGoggles} 的缩进排版，
     * <b>不经它翻译任何键</b>。
     */
    protected void addPoolTitle(List<Component> tooltip, String titleKey) {
        CreateLang.builder().add(Component.translatable(titleKey)).forGoggles(tooltip);
    }

    /**
     * 护目镜液体行（indent 1）：{@code 标签: 流体 量 / 容量 mB}（读输入罐）。
     * <p>🔴 容量取对外 {@code fluidCapability} 的总容量（输入侧 = 2 × {@link #INPUT_CAPACITY}
     * = 8000 mB），所以这一行读出来的数就是能装进去的数。
     * <p>罐空时只显示 {@code 标签: 0 / 8000 mB}，让容量始终可见。
     */
    protected void addPoolFluidLine(List<Component> tooltip, String labelKey) {
        addPoolFluidLine(tooltip, labelKey, fluidCapability);
    }

    /**
     * 护目镜液体行（indent 1）—— <b>可指定读哪一只能力</b>。
     * <p>2026-11-23：输入罐（2×4000）与输出罐（2×4000）用同一个排版方法，
     * 只是标签键不同（反应液 / 产物），输出罐不再藏起来。
     *
     * @param handler 要读的流体能力（{@code null} ⇒ 只显示 {@code 0 / 0 mB}）
     */
    protected void addPoolFluidLine(List<Component> tooltip, String labelKey, IFluidHandler handler) {
        IFluidHandler in = handler;
        int amount = 0;
        int capacity = 0;
        FluidStack shown = FluidStack.EMPTY;
        if (in != null) {
            for (int i = 0; i < in.getTanks(); i++) {
                capacity += in.getTankCapacity(i);
                FluidStack fluid = in.getFluidInTank(i);
                if (!fluid.isEmpty()) {
                    amount += fluid.getAmount();
                    if (shown.isEmpty()) {
                        shown = fluid;
                    }
                }
            }
        }
        // 🔴 labelKey 是我们自己的键 ⇒ 直接 Component.translatable，不走 CreateLang（见 addPoolTitle）。
        LangBuilder line = CreateLang.text(" ")
                .add(Component.translatable(labelKey))
                .text(": ");
        if (!shown.isEmpty()) {
            line.add(CreateLang.fluidName(shown)).text(" ");
        }
        line.add(CreateLang.number(amount))
                .text(" / ")
                .add(CreateLang.number(capacity))
                .add(CreateLang.translate("generic.unit.millibuckets"))
                .forGoggles(tooltip, 1);
    }

    /**
     * <b>护目镜的积气行</b>（indent 1）+ <b>混合气成分明细</b>。
     *
     * <h2>🔴 用户点名的功能</h2>
     * 用户原话「<b>护目镜去看气体那一套管道和混合气能看出来里面有什么气体</b>」。
     * 混合气只有一种流体，光看名字（「混合气」）看不出成分 ⇒ 这一行必须把
     * <b>里面有什么气、各多少 mB</b> 逐条列出来。
     *
     * <p>🔴 <b>成分的唯一真值源 = {@code FluidStack} 上的数据组件</b>
     * （{@link ModFluids.GasComposition}，千分比）；这里只是<b>现算 mB</b>
     * （{@link ModFluids.GasComposition#mbOf(ResourceLocation, int)}），
     * 不在 BE 里另存一份「里面有多少氯气」。
     * <p>🔸 罐空时只显示一个「空」，不列成分（没有成分可列）。
     *
     * @param tooltip 护目镜行表
     */
    protected void addPoolGasLine(List<Component> tooltip) {
        FluidStack gas = gasTank.getFluid();
        // 🔴 自己的键直接 Component.translatable（走 CreateLang 会被拼上 create. 前缀）。
        LangBuilder line = CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas.line"))
                .text(": ");
        if (gas.isEmpty()) {
            line.add(Component.translatable("tooltip.unit_operations.gas.none"));
        } else {
            line.add(CreateLang.fluidName(gas)).text(" ")
                    .add(CreateLang.number(gas.getAmount()))
                    .add(CreateLang.translate("generic.unit.millibuckets"));
        }
        line.forGoggles(tooltip, 1);

        ModFluids.GasComposition composition = ModFluids.compositionOf(gas);
        if (composition.isEmpty()) {
            return;
        }
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas.components"))
                .forGoggles(tooltip, 1);
        int total = gas.getAmount();
        for (ResourceLocation id : composition.gases()) {
            LangBuilder component = CreateLang.text("  ");
            Fluid fluid = BuiltInRegistries.FLUID.get(id);
            if (fluid == null) {
                component.add(Component.literal(id.toString()));
            } else {
                component.add(CreateLang.fluidName(new FluidStack(fluid, 1)));
            }
            component.text(" ")
                    .add(CreateLang.number(composition.mbOf(id, total)))
                    .add(CreateLang.translate("generic.unit.millibuckets"))
                    .forGoggles(tooltip, 1);
        }
    }

    /**
     * 护目镜固体行（indent 1）：{@code 标签: 物品 ×N}，只列非空格。
     * <p>数量口径与电解池的「阳极 ×N」一致（半角乘号前带空格）。
     */
    protected void addItemLines(List<Component> tooltip, String labelKey, IItemHandler handler) {
        if (handler == null) {
            return;
        }
        for (int i = 0; i < handler.getSlots(); i++) {
            ItemStack stack = handler.getStackInSlot(i);
            if (stack.isEmpty()) {
                continue;
            }
            // 🔴 labelKey 是我们自己的键 ⇒ 直接 Component.translatable，不走 CreateLang（见 addPoolTitle）。
            CreateLang.text(" ")
                    .add(Component.translatable(labelKey))
                    .text(": ")
                    .add(CreateLang.itemName(stack))
                    .text(" ×" + stack.getCount())
                    .forGoggles(tooltip, 1);
        }
    }

    /**
     * 化学反应池的护目镜：<b>反应液 / 反应物 / 生成物</b>。
     * <p>🔴 不再套基类的「工作盆内容物」措辞（见上）。
     */
    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        addPoolTitle(tooltip, "tooltip.unit_operations.chemistry_pool.title");
        addPoolFluidLine(tooltip, "tooltip.unit_operations.chemistry_pool.fluid");
        // 🔴 2026-11-23：产物罐不再藏起来 —— 紧挨反应液那一行显示输出罐（2×4000），
        //    玩家能看见流体产物积了多少、从底面取得出（getFluidCapability(DOWN)）。
        addPoolFluidLine(tooltip, "tooltip.unit_operations.chemistry_pool.output_fluid",
                getOutputFluidCapability());
        // 积气行：化学反应池当前没有产气配方（恒空），但接口与罐都已就位，
        // 将来配方一到就通（用户裁定 ④）。
        addPoolGasLine(tooltip);
        addItemLines(tooltip, "tooltip.unit_operations.chemistry_pool.input", getInputInventory());
        addItemLines(tooltip, "tooltip.unit_operations.chemistry_pool.output", getOutputInventory());
        return true;
    }

    /** 供电解池复用的电极行（indent 1）：{@code 标签: 物品 ×N}（空则 {@code -}）。 */
    protected void addElectrodeLine(List<Component> tooltip, String labelKey, ItemStack stack,
                                    ChatFormatting color) {
        // 🔴 labelKey 是我们自己的键 ⇒ 直接 Component.translatable，不走 CreateLang（见 addPoolTitle）。
        LangBuilder line = CreateLang.text(" ")
                .add(Component.translatable(labelKey))
                .text(": ");
        if (stack.isEmpty()) {
            line.text("-");
        } else {
            line.add(CreateLang.itemName(stack)).text(" ×" + stack.getCount());
        }
        line.style(color).forGoggles(tooltip, 1);
    }
}
