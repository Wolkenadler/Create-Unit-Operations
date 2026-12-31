/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.research.ResearchRecipes;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import com.rog.unit_operations.block.ElectrolysisBalance;
import com.rog.unit_operations.block.ElectrolysisGasBalance;
import com.rog.unit_operations.block.GasSource;
import com.rog.unit_operations.block.MachineEnergyStorage;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.bootstrap.ModPoolBlockEntities;
import com.rog.unit_operations.bootstrap.ModPoolItems;
import com.rog.unit_operations.menu.MachinePanelFluid;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.recipe.ElectrolysisGasRecipe;
import com.rog.unit_operations.recipe.ElectrolysisRefiningRecipe;
import com.rog.unit_operations.recipe.ModRecipes;

import com.simibubi.create.content.processing.basin.BasinBlockEntity;
import com.simibubi.create.content.processing.burner.BlazeBurnerBlock;
import com.simibubi.create.foundation.item.SmartInventory;
import com.simibubi.create.foundation.utility.CreateLang;

import net.createmod.catnip.lang.LangBuilder;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.Containers;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;

/**
 * <b>电解池的方块实体</b> —— 在化学反应池（容量已加大）之上再加三样：
 * <b>FE 蓄能罐</b>、<b>阳极/阴极实物</b>、<b>护目镜读数</b>。
 *
 * <h2>🔴 继承链</h2>
 * 本类 {@code extends ChemicalReactionPoolBlockEntity extends BasinBlockEntity}
 * —— 任务书原文写的是「{@code ElectrolysisCellBlockEntity extends BasinBlockEntity} ＋ FE 能力」。
 * 容量那一整套（输入 18 / 输出 9 / 液体 1×4000 = 4000 mB）是<b>逐字相同</b>的，
 * 复制一份就是给「两台池子容量悄悄漂移」留位置 ⇒ 直接复用父类，容量只有一处真相。
 *
 * <h2>🔴 FE 能力的写法</h2>
 * 用户指的是「创想附加的电力」。但 javap 核过：
 * createaddition 的充电基类是 {@code AbstractElectricBlockEntity}，
 * 而我们的根是 {@link BasinBlockEntity}，<b>继承不到它</b> ⇒ 只能抄它的形状。
 * 抄到的关键一句：接外部电力靠的是 NeoForge 标准能力
 * {@code Capabilities.EnergyStorage.BLOCK}（不是 createaddition 的私有接口），
 * 兼容在<b>同一个标准接口</b>上达成，不需要编译期耦合它的类。
 * ⇒ 这里用 {@link MachineEnergyStorage}（本模组机床那份<b>纯汇</b>储能，
 * 构造即 {@code maxExtract = 0}）。<b>2026-12-27 起</b>终端本体不再登记任何 BE 级能力，
 * FE 由标准 FE 端口 provider（{@code ModBlockCapabilities#energyOfMachineFePort} →
 * {@code controller.energyStorage()}）交出；旧 {@code ModPoolBlockEntities#registerCapabilities} 已删。
 *
 * <h2>🔴 为什么必须是纯汇（{@code maxExtract = 0}）—— 血泪教训</h2>
 * 【2026-10-03】用户报「拿创想附加的电力连接器去接电解池，接不上」。
 * 真因不在能力注册（那条一直在），而在储能的 {@code maxExtract}：
 * 曾经这里是 {@code MAX_EXTRACT = 1_024} ⇒ {@code canExtract() == true}。
 * 创想附加的连接器放置时按 {@code ConnectorMode.test} 自动定模式，
 * 它<b>先看 {@code canExtract()}、再看 {@code canReceive()}</b>：
 * 池子自称「能抽」，于是被定成 <b>Pull</b>（从池子往外抽电），
 * 而不是 <b>Push</b>（往池子里灌电）⇒ 池子永远充不上电、<b>不崩溃、不报错</b>。
 * <p>⇒ 本池与机床一样，是<b>只进不出的汇</b>；{@code maxExtract} 必须为 0。
 * 判据 = {@code python 工具/check_energy_sink.py}（扫全工程的源码级窄检查）。
 *
 * <h2>🔴 阳极/阴极是「实物物品」，且是<b>一整叠</b></h2>
 * 阳极铜板就是阳极，<b>是消耗品</b>；阴极（{@code #unit_operations:cathode} 标签里的
 * 铜种板或石墨电极）<b>只作条件、永不消耗</b>。加工逻辑见下节。
 * 两极各自存一个 {@link ItemStack}，<b>最多 {@link #ELECTRODE_STACK_LIMIT} 个（一组）</b>，
 * 随 NBT 存档；拆池子会把整叠吐出来。
 * <p>🔸 插入是「同物品累加、不同物品先退还」；退还/拆机吐出的都是<b>整叠</b>，不是单件。
 *
 * <h2>🔴 2026-10-06：<b>两条产气配方也要电极</b>（两极都要，且都不消耗）</h2>
 * 用户原话「氯碱工业和电解水<b>必须要有电极才能进行</b>」+「是需要（在）电解池的阴极
 * 和阳极插<b>对应</b>的电极」+「石墨电极……本身既可以阳极，又可以阴极，这是<b>中性电极</b>」。
 * ⇒ <b>产气配方</b>（氯碱 / 电解水）也过同一对槽：
 * <ul>
 *   <li><b>阳极槽</b>：{@code #unit_operations:anode} 标签（当前只有石墨电极）；</li>
 *   <li><b>阴极槽</b>：{@code #unit_operations:cathode} 标签（铜种板 / 石墨电极）；</li>
 *   <li>🔴 石墨<b>同时属于两个标签</b>（中性电极）⇒ 一块石墨<b>插哪一极都算数</b>。
 *       门槛由配方自己说（{@link ElectrolysisGasRecipe.Electrodes}），本类只负责喂槽。</li>
 * </ul>
 * 🔴 <b>两个电极都不消耗</b>：用户口径是「必须<b>要有</b>」＝<b>存在性门槛</b>，
 * 不是耗材 ⇒ 产气支路<b>一行也不 shrink</b> 电极栈。
 * ⚠️ 别把这条推广到精炼：精炼的<b>阳极</b>（铜阳极板）仍是耗材，
 * 那是另一条线的口径（见 {@link #finishOperation}）。
 *
 * <h2>🔴 加工逻辑（2026-10-03 电解精炼这一轮补上）</h2>
 * 每 tick 在 {@link #tickElectrolysis()} 里：<b>短路检查 → 查配方（带缓存/退避）
 * → 抽 FE → 推进进度 → 完成时消耗阳极与电解液、把产物放进输出库存</b>。
 * <ul>
 *   <li><b>阳极</b>：{@code unit_operations:copper_anode}，每循环消耗
 *       {@link ElectrolysisBalance#ANODE_PER_OPERATION} 块，吃完的语义见残极模型；</li>
 *   <li><b>阴极</b>：{@code #unit_operations:cathode} 任一（铜种板 / 石墨电极），<b>不消耗</b>；</li>
 *   <li><b>电解液</b>：输入罐里的 {@code copper_sulfate_solution}，每循环消耗
 *       {@link ElectrolysisBalance#ELECTROLYTE_PER_OPERATION} mB；</li>
 *   <li><b>产物</b>：进<b>池子输出库存</b>（不是 spoutputBuffer）—— 见 {@link #deliverInto}。</li>
 * </ul>
 * 🔴 <b>数值全部在 {@link ElectrolysisBalance}（纯类，唯一真值点）</b>，
 * 本类<b>没有</b>任何写死的刻数/FE/mB/个数。
 *
 * <h2>🔴 别每 tick 干重活（用户明确要求）</h2>
 * 稳态（没插电极）在最前面两条 {@code isEmpty}/{@code getCount} 短路里结束；
 * 插了电极但配方对不上时，配方表<b>每秒才查一次</b>（{@link ElectrolysisBalance#RECIPE_RECHECK_TICKS} 退避），
 * 且命中后的每一 tick 只做 O(1) 的身份复核，不重复扫配方表。
 *
 * <h2>🔴 2026-10-03 改案：气不再「两路从侧面出」，改成【池内积一路混合气】</h2>
 * 用户裁定：
 * <ol>
 *   <li>气体从池子<b>顶面</b>出，但<b>顶面不许挂任何 {@code FluidHandler} 能力</b>
 *       —— 挂了能力，Create 的管道就按能力直接接上池子，收集室被绕过、白做；</li>
 *   <li><b>侧面不再出气</b>（腾出来当输入面）；</li>
 *   <li>出来的是<b>一路混合气</b>（{@code unit_operations:mixed_gas}），
 *       成分（谁占多少）挂在 {@code FluidStack} 的数据组件上，靠分离器分。</li>
 * </ol>
 * ⇒ 本类不再有「阳极产气罐 / 阴极产气罐」两只侧面罐；气全部进父类的
 * {@link #gasTank}（{@link GasSource} 的唯一出口），顶面在
 * {@link #getFluidCapability(Direction)} 里对 {@code UP} 返回 {@code null}。
 * <p>⚠️ 旧版这里有两处「两路分开出」的注释与字段（{@code anodeGasTank} /
 * {@code cathodeGasTank}），随改案删除 —— <b>留沿革</b>：旧口径是
 * 「阳极气 = 阳极侧那一面、阴极气 = 阴极侧那一面」（因为氯气与氢气混合会爆炸，
 * 真实氯碱厂用隔膜从一开始就隔开）；新口径按用户 2026-10-03 的改案改为混合气。
 *
 * <h2>🔴 2026-10-06：手册 {@code manual.electrolysis_pool.l5}「底面出碱液」的措辞更正
 * （管道行、桶不行）</h2>
 * 用户拍板「改」。<b>原文（更正前逐字留档）</b>：
 * <pre>
 *   中（{@code manual.electrolysis_pool.l5}）：
 *     氯化钠溶液或水电解出的气积在池子里：顶面、侧面都不出气，只有气体收集室取得走；
 *     氢氧化钠溶液从底面出。
 *   英（同键）：
 *     Sodium chloride solution or water gives off gas that piles up inside: the top and
 *     the sides let nothing out, so only a Gas Collection Chamber can take it.
 *     Sodium hydroxide solution leaves through the bottom.
 * </pre>
 * <b>更正原因</b>：旧句「氢氧化钠溶液从底面出」<b>字面不算错</b> ——
 * {@link #getFluidCapability(Direction)} 对 {@code DOWN} 方向确实把 {@link #byproductTank}
 * 交给正下方的邻居（见那里 2026-10-03 改案的六面分工）。<b>但玩家会默认
 * 「从底面出 = 桶能接」</b>，而<b>本方块没有 {@code use()}、也没有任何桶抽取路径</b>
 * ⇒ 拿桶对着底面右键<b>一滴碱液也接不到</b>；只有 <b>Create 管道接到正下方</b>
 * 才抽得走（管道走的正是上面那道流体能力口子）。⇒ 本次两句各补一句限定：中
 * 「（管道接正下方抽出；桶不行）」/ 英
 * {@code "(pipe it off from directly underneath; a bucket will not work)"}。
 * <p>🔴 {@code lang} 的 JSON <b>不支持注释</b> ⇒ 旧句按「更正 + 逐字留沿革」的规矩
 * <b>留在这里</b>（javadoc），不在 {@code .json} 里加说明性字段。
 *
 * <h2>🔴 2026-11-23：NaOH 改从<b>侧面</b>出，底面留给烈焰人热源（第三次更正）</h2>
 * 协调者口径：碱液从<b>侧面</b>出（{@link #getCombinedCapability()} 的 {@code drain} →
 * {@link #byproductTank}），<b>底面留给烈焰人燃烧室当热源</b>（此前 {@code DOWN} 返回
 * 碱液罐，现已改为 {@code null}；{@link #hasHeatBelow()} 只查正下方方块状态，照旧生效）。
 * ⇒ {@code manual.electrolysis_pool.l5} 由「从底面出（管道接正下方）」改为
 * 「从侧面出（管道接侧面；底面留给烈焰人燃烧室加热）」。上一版（2026-10-06）的
 * 「底面 + 桶不行」措辞作为沿革保留在上面那一节里。
 */
public class ElectrolysisCellBlockEntity extends ChemicalReactionPoolBlockEntity
        implements GasSource, ContainerData {

    /** 电极槽的堆叠上限（一组）。 */
    public static final int ELECTRODE_STACK_LIMIT = 64;

    // ── 面板数据槽（ElectrolysisPoolMenu / Screen 共用）──────────────────────
    public static final int DATA_PROGRESS = 0;
    public static final int DATA_PROCESSING_TIME = 1;
    public static final int DATA_ENERGY = 2;
    /** 面板状态码：0 核对中 / 1 未成型 / 2 电解中 / 3 缺电 / 4 待料（缺电解液或电极）/ 5 待机。 */
    public static final int DATA_STATUS = 3;
    public static final int DATA_STRUCTURE = 4;
    public static final int DATA_MISMATCH = 5;
    /** 电解液输入罐 0：量、流体编码。 */
    public static final int DATA_ELECTROLYTE0_AMOUNT = 6;
    public static final int DATA_ELECTROLYTE0_ID = 7;
    /** 电解液输入罐 1：量、流体编码。 */
    public static final int DATA_ELECTROLYTE1_AMOUNT = 8;
    public static final int DATA_ELECTROLYTE1_ID = 9;
    /** 副产液罐：量、流体编码。 */
    public static final int DATA_BYPRODUCT_AMOUNT = 10;
    public static final int DATA_BYPRODUCT_ID = 11;
    /** 池内积气罐：量、流体编码。 */
    public static final int DATA_GAS_AMOUNT = 12;
    public static final int DATA_GAS_ID = 13;
    /** 手动运行开关（2026-12-30）：1 = 已开始 / 可推进；0 = 已停止 / 默认待机（再按恢复）。 */
    public static final int DATA_MANUAL_RUN = 14;
    /** 面板数据槽总数。 */
    public static final int DATA_COUNT = 15;

    /** 客户端数据槽镜像（ContainerData.set 只写这里）。 */
    private final int[] syncedMirror = new int[DATA_COUNT];

    private static final TagKey<Item> ANODE_TAG = TagKey.create(Registries.ITEM,
            ResourceLocation.fromNamespaceAndPath("unit_operations", "anode"));
    private static final TagKey<Item> CATHODE_TAG = TagKey.create(Registries.ITEM,
            ResourceLocation.fromNamespaceAndPath("unit_operations", "cathode"));

    /**
     * 电解精炼配方里声明的阳极物品（数据驱动，含铜阳极板 / 氧化铝 / 氧化钕等）。
     * <p>🔴 {@link #isAnodeItem(ItemStack)} 是静态门（面板槽 / 右键 / 物品端口共用），
     * 不能依赖 Level；这里按 {@code RecipeManager.getRecipes()} 视图对象缓存并集，
     * 配方重载换新对象后自动重建。
     */
    private static final List<Object> ANODE_RECIPE_VERSIONS = new ArrayList<>();
    private static volatile Set<Item> KNOWN_ANODE_ITEMS = Set.of();

    /** 蓄能罐容量 FE。 */
    public static final int ENERGY_CAPACITY = 20_000;
    /** 最大受电功率 FE/t。 */
    public static final int MAX_RECEIVE = 1_024;
    // 🔴 没有 "MAX_EXTRACT" 这个常量，是故意的（= 0）。本池是纯汇，只进不出。
    //    【2026-10-03 留沿革】这里曾是 `public static final int MAX_EXTRACT = 1_024;`，
    //    正是「连接器接不上电」的病根：maxExtract>0 ⇒ canExtract()==true ⇒
    //    创想附加的连接器被自动设成 Pull（往外抽）而不是 Push（往里灌）。
    //    ⚠️ 不要把它加回来；要证明也没用 —— 改 maxExtract 必须同时换 consume，见 tickElectrolysis()。
    //    判据：python 工具/check_energy_sink.py

    /**
     * 蓄电罐在存档里的键。
     * <p>🔴 <b>public</b> 是给客户端「思索（Ponder）」用的：思索场景用
     * {@code modifyBlockEntityNBT} 往这个键写值来演示「接上电」那一步。
     * 键只有这一处定义 ⇒ 改名时思索场景跟着改，不会静默漂移。
     */
    public static final String NBT_ENERGY = "Energy";
    /** 阳极那一叠在存档里的键。public 的理由同 {@link #NBT_ENERGY}（思索演示「插阳极」）。 */
    public static final String NBT_ANODE = "Anode";
    /** 阴极那一叠在存档里的键。public 的理由同 {@link #NBT_ENERGY}（思索演示「插阴极」）。 */
    public static final String NBT_CATHODE = "Cathode";
    private static final String NBT_PROGRESS = "ElectrolysisProgress";
    // 🔴 【2026-10-03 留沿革】这里曾有两个键："AnodeGas" / "CathodeGas"，
    //    对应「两路气体各一只侧面罐」的旧口径。改案后只有一路混合气，
    //    存在父类的 NBT_GAS（"Gas"）里 —— 键与读写都在 ChemicalReactionPoolBlockEntity。
    /** 副产碱液罐在存档里的键。 */
    private static final String NBT_BYPRODUCT = "Byproduct";

    // 🔴 纯汇储能：maxExtract = 0（MachineEnergyStorage 构造器里写死）。
    //    内部烧电走 consume()（见 tickElectrolysis()），不经过 extractEnergy 的 canExtract() 闸。
    private final MachineEnergyStorage energy = new MachineEnergyStorage(ENERGY_CAPACITY, MAX_RECEIVE);

    private ItemStack anodeStack = ItemStack.EMPTY;
    private ItemStack cathodeStack = ItemStack.EMPTY;

    /** 当前循环已累计的游戏刻数（0 .. {@link ElectrolysisBalance#TICKS_PER_OPERATION}）。 */
    private int progress;
    /** 缓存的命中配方；null = 尚未命中。内容变了就作废重查（见 {@link #tickElectrolysis()}）。 */
    private ElectrolysisRefiningRecipe activeRecipe;
    /**
     * 缓存的命中<b>产气</b>配方（第二条配方：氯碱 / 电解水）；null = 尚未命中。
     * <p>与 {@link #activeRecipe} 互斥：同一时刻只有一条在跑（先查精炼，查不中再查产气）。
     */
    private ElectrolysisGasRecipe activeGasRecipe;
    /** 配方未命中时的重查退避计时（刻）；避免每 tick 扫配方表。 */
    private int recipeRecheckCooldown;

    // ── 产气 + 碱液（2026-10-03 改案：两侧产气罐 → 池内一路混合气）──────────
    //   🔴 气体：进**父类**的 gasTank（single source of truth），顶面不挂能力，
    //      只有气体收集室经 GasSource 抽走（见 ChemicalReactionPoolBlockEntity）。
    //   🔴 碱液：仍是「对外只出不进」的罐（见 OutputTank），从**底面**出
    //      —— 液体往下沉，与气走顶面互不打架。
    //      ⚠️ 底面那道口子只给**管道**（能力），**不给桶**：本方块没有 use() / 桶抽取路径
    //         —— 手册措辞与沿革见类 javadoc「底面出碱液」那一节。
    /** 副产碱液罐（氢氧化钠溶液，从底面出；管道抽得走、桶接不到）。 */
    private final OutputTank byproductTank = new OutputTank(ElectrolysisGasBalance.BYPRODUCT_TANK_CAPACITY);

    // ── 副产碱液罐的客户端同步（2026-10-06 补节流）────────────────────────
    //
    //   🔴 这是给上一轮「护目镜加副产行」那处补丁（OutputTank.onContentsChanged）
    //      **补上节流**：上一版那里是**裸调 notifyUpdate()**，如实报备过「没做按游戏刻
    //      去重」（气罐那边有一层）。本轮照**积气罐那套既有做法**补一份 ——
    //      同款的出处有两处，本类取后者（同一族、同为「罐内容 → 护目镜读数」）：
    //        · 气体收集室：GasChamberBlockEntity.SYNC_INTERVAL_TICKS / syncIfDirty()
    //          （「每 N 刻推一次」那版）；
    //        · 池子积气罐：ChemicalReactionPoolBlockEntity.gasClientDirty /
    //          syncGasToClient()（「按游戏刻去重」那版）。
    //   🔴 口径 = **按游戏刻去重**（同一刻只推一次），不是「每 N 刻推一次」。
    //      理由（与气罐同款论证）：真正的打包发生在**本刻末的区块广播**
    //      —— notifyUpdate() → SyncedBlockEntity.sendData() →
    //      ServerChunkCache.blockChanged(pos) 把这一格记进「本刻变过的方块」集合，
    //      刻末广播时才现取 getUpdatePacket()/getUpdateTag() 打包 ⇒ 同一刻内重复标脏
    //      是**免费的**、且**不丢终值**（打包读到的是那一刻的最终内容）。
    //      ⇒ 也不需要额外挂一个每刻的 tick 钩子（**零每 tick 开销**）。
    //   🔴 代价（如实记）：
    //      · 产碱液本身是**一循环一次**（TICKS_PER_OPERATION = 100 刻）⇒ 稳态最多
    //        每 ~5 秒一包，与气罐同量级，远谈不上刷屏；
    //      · 底面被管道**连续**抽走时，罐每刻都在变 ⇒ 去重只压到**最多一刻一包**
    //        （这正是本类上一版就有的上限，节流不改变它，只是把「同一刻重复标脏」
    //        这件事从「靠 vanilla 的集合顺带吸收」变成**我们自己显式保证**）。

    /** 副产碱液罐内容变过、还没推给客户端（仅服务端有意义）。 */
    private boolean byproductClientDirty;

    /** 上次推副产罐同步的游戏刻（同刻去重用）。 */
    private long lastByproductSyncTick = Long.MIN_VALUE;

    public ElectrolysisCellBlockEntity(BlockPos pos, BlockState state) {
        super(ModPoolBlockEntities.ELECTROLYSIS_POOL.get(), pos, state);
    }

    /**
     * <b>每刻</b>：先让父类跑（工作盆那套 + {@code lazyTick} 夺朝向），
     * 再跑电解加工。客户端<b>不加工</b>（产物/消耗只在服务端发生）。
     */
    @Override
    public void tick() {
        refreshAnodeItems(level);
        super.tick();
        if (level == null || level.isClientSide) {
            return;
        }
        // 未成型：父类已做结构校验并跳过 basin 加工；电解这边也不推进。
        if (!isStructureFormed()) {
            return;
        }
        if (!isManualRunEnabled()) {
            // 手动停止 / 默认待机（2026-12-30）：冻结电极搬运与电解推进（保留 progress / 配方缓存 /
            // 电极 / 电解液 / 积气；再按开始从原进度续跑）。
            return;
        }
        // 🔴 2026-12-30 物品端口链路：item_input_port 转发的是父类的 18 格 inputInventory，
        //    而电解两条配方（精炼 / 产气）只认阳极 / 阴极槽（anodeStack / cathodeStack）。
        //    不把输入格里的电极搬进电极槽，经物品输入口进料的铜阳极板等会永远躺在输入格
        //    里不被消耗（「进去就消失」）。这里每 tick 自动搬运能插进对应极的电极。
        pullElectrodesFromInput();
        tickElectrolysis();
    }

    /**
     * 把输入库存（物品输入口 / 面板 18 格）里的电极物品搬进阳极 / 阴极槽，
     * 让自动化经 {@code item_input_port} 塞入的铜阳极板 / 阴极板真正参与电解配方。
     *
     * <p>规则与手动槽位一致：同物品可累加到 {@link #ELECTRODE_STACK_LIMIT}，
     * 不同物品不覆盖（留在输入格由玩家处理）；阳极优先，进不去再试阴极
     * （石墨电极同时属于两极标签）。搬运成功才写回输入格并标脏。
     */
    private void pullElectrodesFromInput() {
        SmartInventory inv = getInputInventory();
        if (inv == null) {
            return;
        }
        boolean changed = false;
        for (int i = 0; i < inv.getSlots(); i++) {
            ItemStack stack = inv.getStackInSlot(i);
            if (stack.isEmpty()) {
                continue;
            }
            int moved = 0;
            if (isAnodeItem(stack)) {
                moved = feedElectrode(true, stack);
            }
            if (moved == 0 && isCathodeItem(stack)) {
                moved = feedElectrode(false, stack);
            }
            if (moved > 0) {
                ItemStack left = stack.copy();
                left.shrink(moved);
                inv.setStackInSlot(i, left.isEmpty() ? ItemStack.EMPTY : left);
                changed = true;
            }
        }
        if (changed) {
            setChanged();
            notifyUpdate();
        }
    }

    /**
     * 往某一极并入 {@code stack}（不改 {@code stack} 本身）。
     *
     * @return 真正并入的件数（0 = 该极已有别种物品 / 已满 / 物品不合法）
     */
    private int feedElectrode(boolean anode, ItemStack stack) {
        ItemStack current = anode ? anodeStack : cathodeStack;
        if (!current.isEmpty() && !ItemStack.isSameItemSameComponents(current, stack)) {
            return 0;
        }
        int room = ELECTRODE_STACK_LIMIT - current.getCount();
        if (room <= 0) {
            return 0;
        }
        int moved = Math.min(room, stack.getCount());
        if (moved <= 0) {
            return 0;
        }
        ItemStack merged = current.isEmpty()
                ? stack.copyWithCount(moved)
                : current.copyWithCount(current.getCount() + moved);
        if (anode) {
            anodeStack = merged;
        } else {
            cathodeStack = merged;
        }
        return moved;
    }

    // ── 存档 ────────────────────────────────────────────────────────────

    @Override
    protected void read(CompoundTag tag, HolderLookup.Provider registries, boolean clientPacket) {
        super.read(tag, registries, clientPacket);
        if (tag.contains(NBT_ENERGY)) {
            energy.deserializeNBT(registries, tag.get(NBT_ENERGY));
        }
        anodeStack = ItemStack.parseOptional(registries, tag.getCompound(NBT_ANODE));
        cathodeStack = ItemStack.parseOptional(registries, tag.getCompound(NBT_CATHODE));
        progress = tag.getInt(NBT_PROGRESS);
        // 🔸 池内积气罐由父类（ChemicalReactionPoolBlockEntity）在 super.read 里读。
        if (tag.contains(NBT_BYPRODUCT)) {
            byproductTank.readFromNBT(registries, tag.getCompound(NBT_BYPRODUCT));
        }
        // activeRecipe / activeGasRecipe 是运行期缓存、不入档：读档后由 tick 重新查表命中。
        activeRecipe = null;
        activeGasRecipe = null;
        recipeRecheckCooldown = 0;
    }

    @Override
    public void write(CompoundTag tag, HolderLookup.Provider registries, boolean clientPacket) {
        super.write(tag, registries, clientPacket);
        tag.put(NBT_ENERGY, energy.serializeNBT(registries));
        tag.put(NBT_ANODE, anodeStack.saveOptional(registries));
        tag.put(NBT_CATHODE, cathodeStack.saveOptional(registries));
        tag.putInt(NBT_PROGRESS, progress);
        // 🔸 池内积气罐由父类（ChemicalReactionPoolBlockEntity）在 super.write 里写。
        CompoundTag byproduct = new CompoundTag();
        byproductTank.writeToNBT(registries, byproduct);
        tag.put(NBT_BYPRODUCT, byproduct);
    }

    // ── 电极插座（方案 ② 的服务端一半）──────────────────────────────────

    /** @return 阳极槽里那一叠（没插则空）；渲染/读数只关心物品与数量 */
    public ItemStack getAnodeStack() {
        return anodeStack;
    }

    /** @return 阴极槽里那一叠（没插则空） */
    public ItemStack getCathodeStack() {
        return cathodeStack;
    }

    /**
     * 往某一极插入，<b>最多补到一组（{@link #ELECTRODE_STACK_LIMIT}）</b>。
     *
     * <h2>语义（🔴 与旧的「单件换单件」不同）</h2>
     * <ul>
     *   <li>手里空 ⇒ 等价于 {@link #removeElectrode}（把那一极整叠还回去）；</li>
     *   <li>那一极已有<b>别的</b>物品 ⇒ 先把旧的<b>整叠</b>还给玩家，再从手里重新装；</li>
     *   <li>那一极是<b>同一种</b>物品 ⇒ 从手里<b>累加</b>，补到上限为止（满则不动）；</li>
     *   <li>无论哪条，从手里拿走的数量 = 真正放进槽的数量（创造模式不扣）。</li>
     * </ul>
     * 🔴 旧语义是「换新时把旧的还回去」——这一条保留（不保留 = 静默吞一叠）。
     *
     * @param anode  true = 阳极，false = 阴极
     * @param player 操作的玩家
     * @param hand   拿着东西的那只手
     */
    public void insertElectrode(boolean anode, Player player, InteractionHand hand) {
        ItemStack held = player.getItemInHand(hand);
        if (held.isEmpty()) {
            removeElectrode(anode, player);
            return;
        }
        ItemStack current = anode ? anodeStack : cathodeStack;
        if (!current.isEmpty() && !ItemStack.isSameItemSameComponents(current, held)) {
            // 换料：先把旧的整叠退回去，再从手里重新装。
            player.getInventory().placeItemBackInInventory(current.copy());
            current = ItemStack.EMPTY;
        }
        int room = ELECTRODE_STACK_LIMIT - current.getCount();
        if (room <= 0) {
            return;   // 已经满一组，手里的一点也不拿
        }
        int move = Math.min(room, held.getCount());
        ItemStack merged = current.isEmpty()
                ? held.copyWithCount(move)
                : current.copyWithCount(current.getCount() + move);
        if (anode) {
            anodeStack = merged;
        } else {
            cathodeStack = merged;
        }
        if (!player.getAbilities().instabuild) {
            held.shrink(move);
        }
        setChanged();
        notifyUpdate();
    }

    /**
     * 把某一极插着的<b>整叠</b>还给玩家。
     *
     * @param anode  true = 阳极，false = 阴极
     * @param player 操作的玩家
     */
    public void removeElectrode(boolean anode, Player player) {
        ItemStack current = anode ? anodeStack : cathodeStack;
        if (current.isEmpty()) {
            return;
        }
        player.getInventory().placeItemBackInInventory(current.copy());
        if (anode) {
            anodeStack = ItemStack.EMPTY;
        } else {
            cathodeStack = ItemStack.EMPTY;
        }
        setChanged();
        notifyUpdate();
    }

    /**
     * @param stack 物品栈
     * @return 能不能插进阳极槽：{@code #unit_operations:anode}（石墨电极）或铜阳极板
     */
    public static boolean isAnodeItem(ItemStack stack) {
        return stack != null && !stack.isEmpty()
                && (stack.is(ANODE_TAG) || stack.is(ModPoolItems.COPPER_ANODE.get())
                        || KNOWN_ANODE_ITEMS.contains(stack.getItem()));
    }

    /**
     * 按当前配方表刷新「哪些物品可作电解精炼阳极」（供静态 {@link #isAnodeItem} 用）。
     * <p>数据驱动：扫描全部 {@code unit_operations:electrolysis_refining} 配方的
     * {@code anode} 字段，把氧化铝 / 氧化钕等消耗型阳极一并纳入；
     * 按 {@code RecipeManager.getRecipes()} 视图对象缓存，/reload 或换世界自动更新。
     */
    private static void refreshAnodeItems(Level level) {
        if (level == null) {
            return;
        }
        RecipeManager manager = level.getRecipeManager();
        Object version = manager.getRecipes();
        for (Object seen : ANODE_RECIPE_VERSIONS) {
            if (seen == version) {
                return;
            }
        }
        Set<Item> items = new HashSet<>();
        for (RecipeHolder<ElectrolysisRefiningRecipe> holder
                : manager.getAllRecipesFor(ModRecipes.ELECTROLYSIS_REFINING.get())) {
            for (ItemStack stack : holder.value().anode().getItems()) {
                if (!stack.isEmpty()) {
                    items.add(stack.getItem());
                }
            }
        }
        ANODE_RECIPE_VERSIONS.add(version);
        if (ANODE_RECIPE_VERSIONS.size() > 8) {
            ANODE_RECIPE_VERSIONS.remove(0);
        }
        Set<Item> union = new HashSet<>(KNOWN_ANODE_ITEMS);
        union.addAll(items);
        KNOWN_ANODE_ITEMS = Set.copyOf(union);
    }

    /**
     * @param stack 物品栈
     * @return 能不能插进阴极槽：{@code #unit_operations:cathode}（铜种板 / 石墨电极）
     */
    public static boolean isCathodeItem(ItemStack stack) {
        return stack != null && !stack.isEmpty() && stack.is(CATHODE_TAG);
    }

    /**
     * <b>面板槽位写回电极</b>（GUI 拖放 / Shift 转移用）—— 与 {@link #insertElectrode}
     * 同一套校验与上限（一组的整数倍），不合法就清空该极。
     *
     * @param anode true = 阳极，false = 阴极
     * @param stack 槽里的新内容
     */
    public void setElectrodeSlot(boolean anode, ItemStack stack) {
        ItemStack next = stack;
        if (next == null || next.isEmpty()) {
            next = ItemStack.EMPTY;
        } else if (anode ? !isAnodeItem(next) : !isCathodeItem(next)) {
            next = ItemStack.EMPTY;
        } else if (next.getCount() > ELECTRODE_STACK_LIMIT) {
            next = next.copyWithCount(ELECTRODE_STACK_LIMIT);
        }
        if (anode) {
            anodeStack = next;
        } else {
            cathodeStack = next;
        }
        setChanged();
        notifyUpdate();
    }

    /** 拆池子时把两极<b>整叠</b>吐到世界里（由方块 {@code onRemove} 调）。 */
    public void dropElectrodes() {
        if (level == null) {
            return;
        }
        for (ItemStack stack : new ItemStack[] {anodeStack, cathodeStack}) {
            if (!stack.isEmpty()) {
                Containers.dropItemStack(level,
                        worldPosition.getX() + 0.5, worldPosition.getY() + 1.5, worldPosition.getZ() + 0.5,
                        stack);
            }
        }
        anodeStack = ItemStack.EMPTY;
        cathodeStack = ItemStack.EMPTY;
    }

    // ── FE 能力（供标准 FE 端口 provider / 护目镜读）──────────────────────

    /** @return 本 BE 的蓄能罐（不是副本；纯汇，{@code maxExtract = 0}） */
    public MachineEnergyStorage getEnergyStorage() {
        return energy;
    }

    /** 通用 FE 端口接电解池自己的蓄能罐。 */
    @Override
    public IEnergyStorage energyStorage() {
        return this.energy;
    }

    // ── 流体能力：按面区分（顶面 / 底面【不挂】+ 侧面组合口）────────────────
    //
    //   🔴 2026-11-23 侧面组合口（协调者口径）：
    //       顶面（UP）      → **{@code null}**（积气专用，管道接不上 —— 只能用收集室）
    //       底面（DOWN）    → **{@code null}**（底面留给烈焰人燃烧室当热源；
    //                          {@link #hasHeatBelow()} 仍查正下方方块状态，不受影响）
    //       四个侧面        → **组合口**：{@code fill} → 电解液输入罐、
    //                         {@code drain} → 副产碱液罐（NaOH 从侧面出）
    //     气体不经任何面暴露：它进父类的 gasTank，只对 GasSource 的用户可见。
    //
    //   🔸 沿革（逐字留）：2026-10-03 版是「底面 → 副产碱液罐、其余面 → 电解液」。
    //      2026-11-23 用户指出「底面要留给烈焰人热源、碱液也从侧面出」，改成本版。
    //      ⚠️ 碱液罐是「对外只出不进」（见 OutputTank）：组合口只让管道从侧面
    //      <b>抽</b>走碱液，灌料一律进电解液输入罐 —— 不会把电解液灌进碱液罐。

    /**
     * <b>标准流体端口视图（按角色窄化 + 电解液配方过滤）</b>。
     * <p>2026-12-30：父类 {@code getFluidPortCapability(FLUID_IN)} 直接把输入罐交出去，
     * 任何流体都能灌。电解池侧覆盖为只收电解配方 {@code electrolyte} 字段声明的液体
     * （水 / 硫酸铜溶液 / 氯化钠溶液 / 熔盐），其余仍沿用父类（FLUID_OUT = 副产碱液罐）。
     */
    @Override
    public IFluidHandler getFluidPortCapability(MachineRole role) {
        if (role == MachineRole.FLUID_IN) {
            if (this.filteredFluidInPort == null) {
                this.filteredFluidInPort = new ElectrolyteInputPort();
            }
            return this.filteredFluidInPort;
        }
        return super.getFluidPortCapability(role);
    }

    /** 电解液输入端口视图（只进不出 + 配方过滤；同一本账 = 输入罐）。 */
    private IFluidHandler filteredFluidInPort;

    private final class ElectrolyteInputPort implements IFluidHandler {

        private IFluidHandler tank() {
            return inputTank == null ? null : inputTank.getCapability();
        }

        @Override
        public int getTanks() {
            IFluidHandler t = tank();
            return t == null ? 0 : t.getTanks();
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            IFluidHandler t = tank();
            return t == null ? FluidStack.EMPTY : t.getFluidInTank(tank);
        }

        @Override
        public int getTankCapacity(int tank) {
            IFluidHandler t = tank();
            return t == null ? 0 : t.getTankCapacity(tank);
        }

        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            return acceptsElectrolyte(stack);
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            if (resource == null || resource.isEmpty() || !acceptsElectrolyte(resource)) {
                return 0;
            }
            IFluidHandler t = tank();
            return t == null ? 0 : t.fill(resource, action);
        }

        @Override
        public FluidStack drain(FluidStack resource, FluidAction action) {
            return FluidStack.EMPTY;
        }

        @Override
        public FluidStack drain(int maxDrain, FluidAction action) {
            return FluidStack.EMPTY;
        }
    }

    /** 液体是不是某条电解精炼 / 产气配方 {@code electrolyte} 认的电解液（数据驱动）。 */
    private boolean acceptsElectrolyte(FluidStack stack) {
        if (stack == null || stack.isEmpty() || this.level == null) {
            return false;
        }
        RecipeManager manager = this.level.getRecipeManager();
        for (RecipeHolder<ElectrolysisRefiningRecipe> holder
                : manager.getAllRecipesFor(ModRecipes.ELECTROLYSIS_REFINING.get())) {
            if (holder.value().electrolyte().test(stack)) {
                return true;
            }
        }
        for (RecipeHolder<ElectrolysisGasRecipe> holder
                : manager.getAllRecipesFor(ModRecipes.ELECTROLYSIS_GAS.get())) {
            if (holder.value().electrolyte().test(stack)) {
                return true;
            }
        }
        return false;
    }

    /**
     * <b>按面取流体能力</b>（能力 provider 的落点）。
     *
     * <p>🔴 <b>顶面 / 底面返回 {@code null}</b>：
     * <ul>
     *   <li>顶面 = 「气体只能用收集室收」的落点（Create 管道按能力找对象，顶面没能力
     *       ⇒ 管道不会接到池子顶上）；</li>
     *   <li>底面 = 留给烈焰人燃烧室当热源（{@code getHeatLevelOf} 查正下方方块状态，
     *       不依赖流体能力），NaOH 改从侧面出。</li>
     * </ul>
     * <p>🔸 侧面返回父类的 {@link #getCombinedCapability()}：{@code fill} → 电解液输入罐、
     * {@code drain} → 副产碱液罐（{@link #sideOutputHandler()} 覆盖为 {@code byproductTank}）。
     *
     * @param side 被问的那一面；{@code null}（不带面）返回输入罐
     * @return 该面应暴露的处理器；<b>顶面与底面返回 {@code null}</b>，侧面返回组合口
     */
    @Override
    public IFluidHandler getFluidCapability(Direction side) {
        if (side == null) {
            return getFluidCapability();
        }
        if (side == Direction.UP) {
            return null;   // 顶面：积气专用，只能经气体收集室抽走
        }
        if (side == Direction.DOWN) {
            return null;   // 底面：留给烈焰人燃烧室当热源（hasHeatBelow 照查下方）
        }
        return getCombinedCapability();
    }

    /**
     * 组合口里「出」的那一半：电解池是<b>副产碱液罐</b>（NaOH），不是父类默认的输出罐。
     * <p>🔴 只被 {@code CombinedPort.drain} 使用 ⇒ 侧面管道抽的是碱液，
     * 电解液输入罐在 {@code drain} 那一侧碰不到。
     */
    @Override
    protected IFluidHandler sideOutputHandler() {
        return byproductTank;
    }

    // ── 标准气体口（machine_gas_port）用的气体端口视图 ──────────────────────
    //
    //   🔴 2026-12-28：气体收集室 gas_chamber 已弃用删除，电解池不再需要池顶收集室——
    //      产的气存在父类 gasTank（同一本账），经标准气体口 machine_gas_port 接自建气体管网。
    //      本视图只交出 gasTank，不碰输入罐 / 副产碱液罐。

    /** 气体端口视图缓存（首次查询时建，转发的是同一个 {@link #gasTank}，不另存账）。 */
    private IFluidHandler gasPortCapability;

    /**
     * <b>气体端口能力视图</b>（{@code machine_gas_port} 的 GAS 格用）：
     * <ul>
     *   <li>{@link #fill} 恒拒绝（恒返回 0）—— 电解产气只能本机产生，不接受外部反向供气；
     *   <li>{@link #drain} 只从 {@link #gasTank} 抽，按 {@link IFluidHandler} 语义支持
     *       按流体栈过滤（混合气按成分/组件匹配，{@code FluidStack#isSameFluidSameComponents}）；
     *   <li>读取面（量 / 容量 / 流体栈）实时读 {@link #gasTank}，与护目镜 / 面板同一本账。</li>
     * </ul>
     *
     * @return 气体端口视图（恒非 null）
     */
    public IFluidHandler getGasPortCapability() {
        if (gasPortCapability == null) {
            gasPortCapability = new GasOutputPort();
        }
        return gasPortCapability;
    }

    /**
     * <b>电解池气体端口视图</b>（只出不进）—— 只包住父类的 {@link #gasTank}。
     * <p>🔴 同一本账：不复制罐、不另存；{@code fill} 恒 0，{@code drain} 只走 gasTank。
     */
    private final class GasOutputPort implements IFluidHandler {

        @Override
        public int getTanks() {
            return 1;
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            return tank == 0 ? gasTank.getFluid() : FluidStack.EMPTY;
        }

        @Override
        public int getTankCapacity(int tank) {
            return tank == 0 ? gasTank.getCapacity() : 0;
        }

        /** 只出不进：不接受任何外部注入。 */
        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            return false;
        }

        /** 只出不进：电解产气只能本机产生，拒绝外部供气。 */
        @Override
        public int fill(FluidStack resource, FluidAction action) {
            return 0;
        }

        /** 按流体栈（含混合气成分/组件）过滤，只从 gasTank 抽。 */
        @Override
        public FluidStack drain(FluidStack resource, FluidAction action) {
            if (resource == null || resource.isEmpty()) {
                return FluidStack.EMPTY;
            }
            FluidStack in = gasTank.getFluid();
            if (in.isEmpty()
                    || !FluidStack.isSameFluidSameComponents(in, resource)) {
                return FluidStack.EMPTY;
            }
            return gasTank.drain(resource.getAmount(), action);
        }

        /** 不限气种，从 gasTank 抽最多 maxDrain mB。 */
        @Override
        public FluidStack drain(int maxDrain, FluidAction action) {
            if (maxDrain <= 0) {
                return FluidStack.EMPTY;
            }
            return gasTank.drain(maxDrain, action);
        }
    }

    // ── 配方加工（每 tick）──────────────────────────────────────────────

    /**
     * <b>每个游戏刻的电解推进</b> —— 挂在 {@link #tick()} 里。
     *
     * <h2>🔴 两条配方共用一条 tick</h2>
     * 池子有两条配方：铜电解精炼（{@link ElectrolysisRefiningRecipe}）与
     * <b>电解产气</b>（{@link ElectrolysisGasRecipe}，氯碱 / 电解水）。本方法按
     * 「<b>先查精炼、查不中再查产气</b>」选中一条，两条各自结算：
     * <ul>
     *   <li><b>精炼</b>：要求「阳极够 + 阴极在」，产物进<b>物品</b>输出库存；</li>
     *   <li><b>产气</b>：要求「电解液 + 两极都插着电极」，产物进<b>池内积气罐</b>
     *       （一路混合气）+ 底面碱液罐。</li>
     * </ul>
     * 🔴 电极检查只写在<b>各自命中的那一支</b>里（不放到最前面）：两条线对电极的
     * <b>语义不同</b> —— 精炼的阳极是耗材（量门槛
     * {@link ElectrolysisBalance#ANODE_PER_OPERATION}），产气的两极只作存在性条件、
     * 永不消耗。合成一个前置会把两套语义搅在一起。
     * <p>🔸 沿革（逐字留旧文）：「🔴 因此电极那两条检查<b>不能</b>再放在最前面
     * （否则会把不需要电极的产气配方一并挡掉），它们挪到「精炼命中之后」那一支里。」
     * —— 2026-10-06 用户裁定「氯碱工业和电解水必须要有电极才能进行」，
     * 「不需要电极的产气配方」这个前提已不存在；但「检查写在各自那一支里」的落法照旧，
     * 只是理由换成了上一条（两条线的电极语义不同）。
     *
     * <h2>🔴 顺序即性能</h2>
     * 从最便宜、最容易不满足的条件开始短路，越往后越贵：
     * <ol>
     *   <li>电解液空 / 不够 —— 一次 {@code getFluidInTank}（两条配方共用同一门槛）；</li>
     *   <li>查配方 —— <b>只在两条缓存都空时</b>查表，且未命中时按
     *       {@link ElectrolysisBalance#RECIPE_RECHECK_TICKS} 退避（≠ 每 tick 扫）；</li>
     *   <li>命中后每 tick 只做 O(1) 的身份复核（{@code matches}）；精炼再多两条电极检查；</li>
     *   <li>FE 不够 —— 直接 return，<b>进度保留</b>，来电后接着跑；</li>
     *   <li>够电 ⇒ 抽 1 tick 的电、进度 +1、满了就结算。</li>
     * </ol>
     */
    private void tickElectrolysis() {
        // ① 电解液空（最便宜短路）。够不够由命中配方各自的 electrolyte_amount 判（见 ③）。
        IFluidHandler tank = inputTank == null ? null : inputTank.getCapability();
        FluidStack electrolyte = tank == null ? FluidStack.EMPTY : tank.getFluidInTank(0);
        if (electrolyte.isEmpty()) {
            // 🔴 停机保留进度：缺电解液 ⇒ 冻结（不清 progress、不弃配方缓存），补液后续跑。
            return;
        }
        // ② 配方（缓存 + 未命中退避）—— 先精炼，查不中再产气。
        if (activeRecipe == null && activeGasRecipe == null) {
            if (recipeRecheckCooldown > 0) {
                recipeRecheckCooldown--;
                return;
            }
            activeRecipe = findRecipe(electrolyte);
            if (activeRecipe == null) {
                activeGasRecipe = findGasRecipe(electrolyte);
            }
            if (activeRecipe == null && activeGasRecipe == null) {
                recipeRecheckCooldown = ElectrolysisBalance.RECIPE_RECHECK_TICKS;
                if (progress > 0 && (anodeStack.isEmpty() || cathodeStack.isEmpty())) {
                    // 🔴 缺电极（缺料）⇒ 冻结进度等补回，不当作「换配方」清零。
                    return;
                }
                halt();
                return;
            }
        }
        boolean refining = activeRecipe != null;
        // ③ 身份复核 + 该配方的「够不够」（电解液量已在上一步查过）。
        //    🔴 口径拆分：电极 / 电解液「种类」变了（matches 假）⇒ 换配方、清进度；
        //    量不足 / 缺热 / 缺电极 ⇒ 停机冻结、保留进度（恢复后从原进度续跑）。
        if (refining) {
            // 精炼：阳极/阴极/电解液种类一变就作废重查；电极也要够。
            ElectrolysisRefiningRecipe.Input input =
                    new ElectrolysisRefiningRecipe.Input(anodeStack, cathodeStack, electrolyte);
            if (anodeStack.isEmpty() || cathodeStack.isEmpty()) {
                return;   // 缺电极（缺料）⇒ 冻结
            }
            if (!activeRecipe.matches(input, level)) {
                activeRecipe = null;
                recipeRecheckCooldown = ElectrolysisBalance.RECIPE_RECHECK_TICKS;
                halt();   // 换配方
                return;
            }
            if (electrolyte.getAmount() < activeRecipe.electrolyteAmount()
                    || anodeStack.getCount() < activeRecipe.anodeCount()) {
                return;   // 缺电解液 / 缺阳极 ⇒ 冻结
            }
            // 🔴 2026-11-23：真实熔盐电解必须高温 —— 配方可选 heat_requirement。
            //    铜电解 JSON 不写该字段 ⇒ requiresHeat() == false，行为与旧版一致；
            //    钕电解写 "heated" ⇒ 池子正下方要有 Create 加热源（烈焰人燃烧室 KINDLED+）。
            if (activeRecipe.requiresHeat() && !hasHeatBelow()) {
                return;   // 缺热 ⇒ 冻结
            }
        } else {
            // 产气：电解液种类 / 任一侧电极一变就作废重查；**两极都要插着电极**
            // （用户 2026-10-06：「氯碱工业和电解水必须要有电极才能进行」）。
            ElectrolysisGasRecipe.Input input =
                    new ElectrolysisGasRecipe.Input(anodeStack, cathodeStack, electrolyte);
            // 🔴 两条 `isEmpty` 写在 `matches` **左边**是故意的：`||` 从左到右短路，
            //    字段读比 Ingredient.test（内含标签查找）便宜得多。
            //    ⚠️ 语义上它们是**冗余**的（空槽不会命中任何 Ingredient ⇒ matches 也会假），
            //    留着是为了让「两极都要插」这条用户口径在 BE 里**看得见**，与精炼那一支同形。
            //    ⚠️ 只看「有没有」——**没有数量门槛**：插 1 个和插 64 个完全等价。
            if (anodeStack.isEmpty() || cathodeStack.isEmpty()) {
                return;   // 缺电极（缺料）⇒ 冻结
            }
            if (!activeGasRecipe.matches(input, level)) {
                activeGasRecipe = null;
                recipeRecheckCooldown = ElectrolysisBalance.RECIPE_RECHECK_TICKS;
                halt();   // 换配方
                return;
            }
            if (electrolyte.getAmount() < activeGasRecipe.electrolyteAmount()) {
                return;   // 缺电解液 ⇒ 冻结
            }
        }
        // ④-⑥ 时长 / 每刻耗电都读命中配方的字段（不再读 Java 常量）。
        int fePerTick = refining ? activeRecipe.fePerTick() : activeGasRecipe.fePerTick();
        int processingTime = refining ? activeRecipe.processingTime() : activeGasRecipe.processingTime();
        // ④ 电不够：停在原地等电，进度不清零。
        if (energy.getEnergyStored() < fePerTick) {
            return;
        }
        // ⑤ 上一 tick 已跑满但结算不成功（输出满）：**不重复抽电**，只重试结算。
        //    否则会在产物堵住时「一直耗电、进度不动」。
        if (ElectrolysisBalance.isComplete(progress, processingTime)) {
            if (refining ? finishOperation(activeRecipe) : finishGasOperation(activeGasRecipe)) {
                progress = 0;
                setChanged();
            }
            return;
        }
        // ⑥ 正常推进一刻：烧这一刻的电、进度 +1、跑满就结算。
        //    🔴 必须走 consume，不许走 extractEnergy —— 后者第一句是
        //       `if (!canExtract()) return 0`，而本池 maxExtract=0 ⇒ canExtract()=false
        //       ⇒ extractEnergy 会**静默返回 0、一 FE 不扣**，而电解照跑（免费干活）。
        //       consume() 直接动父类字段，绕开那道闸。改 maxExtract 必须同时换这一行。
        energy.consume(fePerTick);
        progress = ElectrolysisBalance.advance(progress, processingTime);
        // 结算成功才归零；输出满则停在"差一拍完成"，下一 tick 再试。
        if (ElectrolysisBalance.isComplete(progress, processingTime)
                && (refining ? finishOperation(activeRecipe) : finishGasOperation(activeGasRecipe))) {
            progress = 0;
        }
        setChanged();
        // ⑦ 读数同步：运行时每秒同步一次（护目镜看进度），不刷屏。
        if (progress > 0 && progress % ElectrolysisBalance.RECIPE_RECHECK_TICKS == 0) {
            notifyUpdate();
        }
    }

    /**
     * <b>换配方 / 无匹配配方</b> ⇒ 清进度、弃两条缓存（进度本来为 0 时不写盘、不发包）。
     * <p>🔴 只给「电极 / 电解液种类不匹配任何配方」用；缺液 / 缺电极 / 缺热 / 缺电一律
     * <b>冻结</b>（直接 return，不清 progress、不清缓存），恢复后从原进度续跑。
     */
    private void halt() {
        if (progress != 0) {
            progress = 0;
            setChanged();
            notifyUpdate();
        }
        activeRecipe = null;
        activeGasRecipe = null;
    }

    /**
     * <b>池子正下方有没有可用的加热源</b>（Create 口径，与工作盆一致）。
     *
     * <p>用 {@link BasinBlockEntity#getHeatLevelOf(BlockState)} 读正下方那一格的方块状态：
     * 烈焰人燃烧室 KINDLED / SEETHING 都算「已加热」；普通火/岩浆不算（Create 也不认）。
     * 这样「熔盐电解要高温」与 Create 既有的「加热搅拌」是同一套判定，不另造热系统。
     *
     * @return {@code true} = 正下方加热源至少 KINDLED
     */
    private boolean hasHeatBelow() {
        if (level == null) {
            return false;
        }
        // 新多方块布局把加热源放在核心下方（设计图 Y0 (2,0,2)），不再紧贴控制器下方；
        // 从 spec 里找 blaze_burner 那一格，按整机朝向旋转后读热值。
        com.rog.unit_operations.multiblock.MachineSpec spec = spec();
        int facing = machineFacingIndex();
        for (int cell = 0; cell < spec.cellCount(); cell++) {
            if (!"create:blaze_burner".equals(spec.expectedId(cell))) {
                continue;
            }
            int[] o = spec.worldOffset(cell, facing);
            BlockPos p = worldPosition.offset(o[0], o[1], o[2]);
            return BasinBlockEntity.getHeatLevelOf(level.getBlockState(p))
                    .isAtLeast(BlazeBurnerBlock.HeatLevel.KINDLED);
        }
        return false;
    }

    /** 当前输入对应的配方（查配方表；只在 {@link #activeRecipe} 失效时调用）。 */
    private ElectrolysisRefiningRecipe findRecipe(FluidStack electrolyte) {
        if (level == null) {
            return null;
        }
        ElectrolysisRefiningRecipe.Input input =
                new ElectrolysisRefiningRecipe.Input(anodeStack, cathodeStack, electrolyte);
        // 🔴 科研门禁（ResearchGate）：未解锁的配方视作不存在。
        return ResearchRecipes.find(level, ModRecipes.ELECTROLYSIS_REFINING.get(), input)
                .map(RecipeHolder::value)
                .orElse(null);
    }

    /**
     * 当前电解液 + 两极电极对应的<b>产气</b>配方（查第二条配方表；只在
     * {@link #activeGasRecipe} 失效时调用）。
     *
     * <p>🔴 2026-10-06 起入参除了电解液，还带上<b>阳极槽与阴极槽那两叠</b>
     * （配方要「两极都插着电极」才命中，见 {@link ElectrolysisGasRecipe.Electrodes}）。
     * <p>⚠️ 查表时<b>不</b>在这里再判一次 {@code isEmpty}——没插电极时
     * {@code matches()} 自然不命中，返回 {@code null} 即可（调用方会退避 20 刻再查）。
     * <p>🔸 沿革：本方法曾经「入参只有电解液（产气配方没有物品输入）」，
     * 随电极门槛一起改。
     */
    private ElectrolysisGasRecipe findGasRecipe(FluidStack electrolyte) {
        if (level == null) {
            return null;
        }
        ElectrolysisGasRecipe.Input input =
                new ElectrolysisGasRecipe.Input(anodeStack, cathodeStack, electrolyte);
        // 🔴 科研门禁（ResearchGate）：未解锁的配方视作不存在。
        return ResearchRecipes.find(level, ModRecipes.ELECTROLYSIS_GAS.get(), input)
                .map(RecipeHolder::value)
                .orElse(null);
    }

    /**
     * <b>结算一次产气循环</b>：两路气并成<b>一路混合气</b>进池内积气罐、
     * 副产碱液进底面罐，然后消耗电解液（<b>两个电极只作条件、一行都不碰</b>）。
     *
     * <p>🔴 <b>2026-10-06 口径改了：气「收得下多少收多少，剩下的直接漏掉消失」</b>
     * 用户原话：「<b>只有气体接口和气体管道的末端还有两个池子生成的未收集的气会直接
     * 漏掉消失</b>，其他的不会，默认有封装气体的能力」。
     * <ul>
     *   <li><b>改前</b>：先干跑（SIMULATE），气罐装不下 ⇒ {@code return false} ⇒
     *       <b>整轮不结算、电解停在「差一拍」</b>（池子会憋停）；</li>
     *   <li><b>改后</b>：<b>不干跑</b>，直接走父类的
     *       {@link ChemicalReactionPoolBlockEntity#collectGasOrVent(FluidStack)}
     *       —— 收多少算多少，多出来的那部分<b>不另存、直接丢掉</b>，本轮照常结算。</li>
     * </ul>
     * ⚠️ <b>副作用（如实记，用户已拍板接受）</b>：池子从「罐满即停产」变成
     * 「<b>一直烧电、一直烧电解液</b>」—— 气罐满之后每轮照样吃
     * {@link ElectrolysisBalance#ELECTROLYTE_PER_OPERATION} mB 电解液与
     * {@link ElectrolysisBalance#fePerOperation()} FE，产出的气全漏掉。
     * 这正是用户要的字面口径；<b>没有</b>加「附近有没有收集室」的周期扫描
     * —— 那会引入每 tick / 周期扫描，撞性能口径。
     * <p>🔸 <b>备选口径（用户尚未拍板，本次不做）</b>：只在该池子<b>完全没接收集室</b>时
     * 才漏气，接上了就仍然憋停。要判这个得问"附近有没有收集室" ⇒ 周期扫描，
     * 在用户明确之前不实现（本次按上面那条字面口径做）。
     *
     * <p>🔴 <b>副产碱液不跟着「漏掉」</b>：用户那一句只说了「气」。
     * 碱液罐仍是「先干跑、放不下就不结算」（{@code return false}）——
     * 它对外有底面能力、管道抽得走，属于「有封装能力」的那一类。
     *
     * <p>🔴 <b>混合气怎么拼</b>：身份来自配方（{@code anode_gas} / {@code cathode_gas}）
     * × 数量来自纯类（{@link ElectrolysisGasBalance}），归一成千分比成分表挂在
     * {@code FluidStack} 上。本方法<b>不写死任何一种气的名字或数量</b>。
     *
     * @param recipe 命中的产气配方（提供产物身份）
     * @return 结算是否成功（<b>气收不下也算成功</b>；只有碱液罐放不下才 false）
     */
    private boolean finishGasOperation(ElectrolysisGasRecipe recipe) {
        // 🔴 2026-12-26：成分与总量全部读配方 JSON 字段（阳极产量 / 阴极产量 / 副产量）。
        ModFluids.GasComposition composition = ElectrolysisGasBalance.compositionOf(
                recipe.anodeGas(), recipe.anodeGasAmount(),
                recipe.cathodeGas(), recipe.cathodeGasAmount());
        int gasAmount = recipe.totalGasAmount();
        FluidStack mixedGas = ModFluids.withComposition(
                new FluidStack(ModFluids.MIXED_GAS.get(), gasAmount), composition);
        // 副产碱液（氯碱有、电解水没有 —— 由配方 JSON 是否写 byproduct 决定）。
        // 🔸 直接读 {@code recipe.byproduct()}，不再按下标去猜 resultFluids() 的第 3 项：
        //    配方产物的顺序不是本类的契约，按字段读才不会被上游改动误伤。
        FluidStack byproduct = recipe.byproduct()
                .filter(fluid -> recipe.byproductAmount() > 0)
                .map(fluid -> new FluidStack(fluid, recipe.byproductAmount()))
                .orElse(FluidStack.EMPTY);

        // ① 副产碱液**先**干跑（顺序要紧！）：放不下 ⇒ 本轮整体不结算
        //    （不产气、不消耗、不推进）。⚠️ 必须排在放气**之前** —— 反过来先放了气
        //    再 return false，这批气就白得一份（下一 tick 还会再产一次）。
        if (!byproduct.isEmpty()
                && byproductTank.forceFill(byproduct, IFluidHandler.FluidAction.SIMULATE)
                        < byproduct.getAmount()) {
            return false;
        }
        // ② 气：能收多少收多少，**剩下的直接漏掉消失**（2026-10-06 用户口径，见方法 javadoc）。
        //    🔴 这里**没有** SIMULATE 干跑、也**不**因罐满而 return false —— 那就是旧口径。
        //    🔴 走父类的 collectGasOrVent(...)：**两台池子共用**同一条 fill/spill 口径
        //       （化学反应池将来接上产气配方即自动生效），本类不另写一份。
        //    ⚠️ 罐里若已经是**别的成分**的混合气，成分校验会让收进去 0 mB ⇒ 这一批**全漏掉**
        //       （旧版是憋停）。要换成分得先让收集室把旧气抽走 —— 与用户"未收集的气漏掉"一致。
        collectGasOrVent(mixedGas);
        // ③ 副产碱液真放。
        if (!byproduct.isEmpty()) {
            byproductTank.forceFill(byproduct, IFluidHandler.FluidAction.EXECUTE);
        }
        // ④ 消耗电解液。🔴 **电极不消耗**：两个电极栈在本方法里一行都没碰
        //    （用户口径「必须要有电极」＝存在性门槛，不是耗材）。
        if (inputTank != null && inputTank.getCapability() != null) {
            inputTank.getCapability().drain(recipe.electrolyteAmount(),
                    IFluidHandler.FluidAction.EXECUTE);
        }
        notifyChangeOfContents();
        return true;
    }

    /**
     * <b>结算一次循环</b>：产物进输出库存 → 消耗阳极与电解液。阴极<b>不碰</b>。
     *
     * <p>🔴 <b>先干跑、再真放</b>：输出库存放不下时<b>不消耗、不推进</b>
     * （返回 false，BE 把进度停在"差一拍"，下一 tick 再试）—— 否则会「产物没进、
     * 阳极却没了」的静默吞料。
     *
     * @param recipe 命中的配方（提供产物身份）
     * @return 结算是否成功
     */
    private boolean finishOperation(ElectrolysisRefiningRecipe recipe) {
        List<ItemStack> results = recipe.resultStacks();
        if (!deliverInto(snapshotOutput(), results)) {
            return false;   // 装不下 ⇒ 本轮不结算
        }
        deliver(results);

        // 消耗阳极（残极模型：整块板走完一个循环 ⇒ 消耗配方 anode_count 块）。
        anodeStack.shrink(recipe.anodeCount());
        if (anodeStack.isEmpty()) {
            anodeStack = ItemStack.EMPTY;
        }
        // 消耗电解液（阴极不消耗，故这里只 drain 输入罐）。
        if (inputTank != null && inputTank.getCapability() != null) {
            inputTank.getCapability().drain(recipe.electrolyteAmount(),
                    IFluidHandler.FluidAction.EXECUTE);
        }
        notifyChangeOfContents();
        return true;
    }

    /** 输出库存当前内容的快照（干跑与真放都以它为工作台）。 */
    private ItemStack[] snapshotOutput() {
        SmartInventory out = getOutputInventory();
        if (out == null) {
            return new ItemStack[0];
        }
        ItemStack[] slots = new ItemStack[out.getSlots()];
        for (int i = 0; i < slots.length; i++) {
            slots[i] = out.getStackInSlot(i).copy();
        }
        return slots;
    }

    /**
     * <b>干跑</b>：在快照上把 {@code results} 全部塞进去，能全放下才返回 true。
     * <p>不碰真实库存 ⇒ {@link #finishOperation} 可以「先试后做」，绝不半途写坏。
     */
    private boolean deliverInto(ItemStack[] slots, List<ItemStack> results) {
        SmartInventory out = getOutputInventory();
        if (out == null) {
            return false;
        }
        for (ItemStack result : results) {
            ItemStack remaining = result.copy();
            for (int i = 0; i < slots.length && !remaining.isEmpty(); i++) {
                int limit = out.getSlotLimit(i);
                if (slots[i].isEmpty()) {
                    int move = Math.min(remaining.getCount(), limit);
                    slots[i] = remaining.copyWithCount(move);
                    remaining.shrink(move);
                } else if (ItemStack.isSameItemSameComponents(slots[i], remaining)) {
                    int space = limit - slots[i].getCount();
                    if (space <= 0) {
                        continue;
                    }
                    int move = Math.min(space, remaining.getCount());
                    slots[i].grow(move);
                    remaining.shrink(move);
                }
            }
            if (!remaining.isEmpty()) {
                return false;
            }
        }
        return true;
    }

    /** <b>真放</b>：把 {@code results} 写进输出库存（调用前必须已通过 {@link #deliverInto}）。 */
    private void deliver(List<ItemStack> results) {
        SmartInventory out = getOutputInventory();
        if (out == null) {
            return;
        }
        ItemStack[] slots = snapshotOutput();
        deliverInto(slots, results);
        for (int i = 0; i < slots.length; i++) {
            out.setStackInSlot(i, slots[i]);
        }
    }

    /** @return 当前循环进度（0 .. 命中配方的 processing_time 刻），供护目镜读数 */
    public int getProgress() {
        return progress;
    }

    /** @return 当前命中配方的单循环刻数（无命中配方时 0），供护目镜进度分母 */
    private int activeProcessingTime() {
        if (activeRecipe != null) {
            return activeRecipe.processingTime();
        }
        if (activeGasRecipe != null) {
            return activeGasRecipe.processingTime();
        }
        return 0;
    }

    // ── 护目镜读数（Create 既有语言）────────────────────────────────────

    /**
     * <b>电解池自己的护目镜</b>：标题（电解池）+ 电解液行 + 副产行 + 积气行 + 阳极/阴极/电流/进度。
     *
     * <p>🔴 <b>不调</b> {@code super.addToGoggleTooltip(...)}：父类给的是化学反应池的
     * 「反应液 / 反应物 / 生成物」那套，措辞对不上电解池（用户要求两池各有自己的名字）。
     * 液位那一行改由父类的 {@link #addPoolFluidLine} 以「电解液」重新输出，信息不丢。
     *
     * <h2>🔴 2026-10-06 新增「副产」行 —— 与手册那句的更正沿革</h2>
     * 起因：用户原话「<b>氯碱工业氢氧化钠溶液还是没的</b>」。查实<b>它没丢</b> ——
     * 一直积在池子自己的副产罐里（{@link #byproductTank}，4000 mB 满），
     * 只是<b>玩家看不见</b>。用户看完 (a)/(b)/(c) 三个方案后<b>只选了 (a)「护目镜加一行」</b>
     * ⇒ 本方法补 {@link #addByproductLine}。
     * <p>🔴 <b>旧手册句子逐字留档</b>（{@code manual.electrolysis_pool.l8}，更正前原文）：
     * <pre>
     *   中：护目镜能看电解液 / 阳极 / 阴极 / 电流 / 进度。
     *   英：Goggles show electrolyte / anode / cathode / current / progress.
     * </pre>
     * <b>更正原因</b>：那两句列的是「护目镜能看什么」，而本次起多了一行「副产」
     * ⇒ 旧句已成<b>漏项</b>（读的人会以为护目镜上看不到碱液，正是用户报的那件事）。
     * 故 l8 两句各补一项「副产 / byproduct」；此处按「更正 + 逐字留沿革」的规矩保留旧句。
     */
    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        addPoolTitle(tooltip, "tooltip.unit_operations.electrolysis_pool.title");
        addPoolFluidLine(tooltip, "tooltip.unit_operations.electrolysis_pool.fluid");
        // 副产行：紧挨电解液那一行（「液体」这一组连在一起，见 addByproductLine 的说明）。
        addByproductLine(tooltip);
        // 积气行 + 混合气成分明细（用户点名：护目镜要能看出里面有什么气、各多少）。
        addPoolGasLine(tooltip);
        addElectrodeLine(tooltip, "tooltip.unit_operations.electrolysis.anode", anodeStack,
                ChatFormatting.GOLD);
        addElectrodeLine(tooltip, "tooltip.unit_operations.electrolysis.cathode", cathodeStack,
                ChatFormatting.AQUA);
        // 🔴 自己的键必须直接 Component.translatable：CreateLang 会拼上 "create." 命名空间前缀
        //    （LangBuilder 配方 = namespace + "." + key）⇒ 变成不存在的键 ⇒ 回落显示原始键名。
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.electrolysis.current"))
                .text(": ")
                .add(CreateLang.number(energy.getEnergyStored()))
                .text(" / ")
                .add(CreateLang.number(energy.getMaxEnergyStored()))
                .text(" FE")
                .style(ChatFormatting.YELLOW)
                .forGoggles(tooltip, 1);
        // 进度行：只在跑着（progress > 0）时出现，读数 = 已累计刻 / 命中配方的 processing_time。
        int processingTime = activeProcessingTime();
        if (progress > 0 && processingTime > 0) {
            CreateLang.text(" ")
                    .add(Component.translatable("tooltip.unit_operations.electrolysis.progress"))
                    .text(": ")
                    .add(CreateLang.number(progress))
                    .text(" / ")
                    .add(CreateLang.number(processingTime))
                    .style(ChatFormatting.GREEN)
                    .forGoggles(tooltip, 1);
        }
        return true;
    }

    /**
     * <b>护目镜的「副产」行</b>（indent 1）：{@code 副产: 氢氧化钠溶液 250 / 4000 mB}。
     *
     * <h2>🔴 这一行的来由（2026-10-06 用户裁定）</h2>
     * 用户原话「<b>氯碱工业氢氧化钠溶液还是没的</b>」—— 查实<b>碱液没丢</b>：
     * 一直积在 {@link #byproductTank} 里（每循环 {@link ElectrolysisGasBalance#BYPRODUCT_PER_OPERATION}
     * mB，罐容量 {@link ElectrolysisGasBalance#BYPRODUCT_TANK_CAPACITY}），玩家看不见而已。
     * 用户看完 (a)/(b)/(c) 三案后<b>只选了 (a)</b>「护目镜加一行」⇒ <b>只做这一行</b>：
     * (b) 把碱液画进池子液面、(c) 让桶能从底面抽，两案<b>本次刻意不做</b>。
     *
     * <h2>🔴 为什么排在这一行（而不是别处）</h2>
     * 排在<b>电解液那一行正下方</b>、积气行<b>之前</b>：
     * <ul>
     *   <li>「液体」这一组连在一起 —— 进料（电解液）→ 出料（副产），一眼看得出
     *       池子里的液体收支；</li>
     *   <li>不把副产夹进<b>阳极 / 阴极 / 电流</b>那几行中间 —— 那几行是「设备/电学」，
     *       与流体不是一类；用户原话就嫌护目镜「不用看的那么详细」，分块清楚更重要。</li>
     * </ul>
     *
     * <h2>🔴 显示条件：罐空则整行不出现</h2>
     * 判据在纯类 {@link ElectrolysisGasBalance#showsByproductLine(int)}（唯一真值点，
     * 且离线自测跑得动）—— 那里逐条写了为什么<b>不能</b>按「配方有副产」判
     * （护目镜在客户端现算，而"命中哪条配方"从不同步到客户端）也<b>不能</b>恒显示
     * （电解水 / 化学反应池会多出一行 {@code 0 / 4000 mB} 的噪声）。
     * <p>🔸 颜色<b>不另设</b>：与父类 {@code addPoolFluidLine} 的电解液行同款
     * ——不带 {@code .style(...)}（阳极金 / 阴极青 / 电流黄 / 进度绿各有所指，
     * 流体行一律默认色）。
     */
    private void addByproductLine(List<Component> tooltip) {
        int amount = byproductTank.getFluidAmount();
        // 🔴 口径在纯类里（唯一真值点；离线自测能真的调它，见 ElectrolysisGasBalance）。
        if (!ElectrolysisGasBalance.showsByproductLine(amount)) {
            return;
        }
        // 🔴 自己的键直接 Component.translatable，绝不走 CreateLang（会被拼上 create. 前缀，
        //    见本方法上方 addToGoggleTooltip 里的说明）。
        LangBuilder line = CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.electrolysis_pool.byproduct"))
                .text(": ")
                // 流体名取自罐里那份栈（身份由配方 JSON 的 byproduct 给）——
                // 本类**不写死**「氢氧化钠溶液」，换配方/多副产时这一行自动对。
                .add(CreateLang.fluidName(byproductTank.getFluid()))
                .text(" ")
                .add(CreateLang.number(amount))
                .text(" / ")
                .add(CreateLang.number(byproductTank.getCapacity()))
                .add(CreateLang.translate("generic.unit.millibuckets"));
        line.forGoggles(tooltip, 1);
    }

    /**
     * <b>副产碱液罐内容变过 ⇒ 推一次方块更新给客户端</b>
     * （护目镜在客户端读的就是这一份罐）。
     *
     * <p>🔴 <b>节流口径：按游戏刻去重</b>（同一刻只推一次），不是「每 N 刻推一次」。
     * 理由见 {@link #byproductClientDirty} 那段注释：真正的打包发生在<b>本刻末的
     * 区块广播</b>（{@code notifyUpdate()} → {@code sendData()} →
     * {@code ServerChunkCache.blockChanged(pos)} 把这一格记进「本刻变过」的集合，
     * 刻末才现取 {@code getUpdatePacket()} 打包）⇒ 同刻去重<b>既不丢终值</b>、
     * 又不需要额外挂 tick 钩子（<b>零每 tick 开销</b>）。
     * <p>🔸 出处（本类的对照件）：{@code ChemicalReactionPoolBlockEntity.syncGasToClient()}
     * / {@code gasClientDirty}（同款「按刻去重」）
     * 与 {@code GasChamberBlockEntity.syncIfDirty()}（「每 N 刻」那版）。
     * <p>只读、不改账：本方法<b>不碰</b>副产罐的内容（产碱 / 抽碱结算是别人的事）。
     */
    private void syncByproductToClient() {
        if (!byproductClientDirty || level == null || level.isClientSide) {
            return;
        }
        long now = level.getGameTime();
        if (now == lastByproductSyncTick) {
            return;                 // 本刻已经标过脏 ⇒ 广播那一刻会取到终值，不必再标
        }
        lastByproductSyncTick = now;
        byproductClientDirty = false;
        // 🔴 用既有的 notifyUpdate()（= setChanged() + sendData()）—— 与上一版同一句，
        //    只是现在**先过一层同刻去重**才走到它。本条调用链的证明见方法 javadoc。
        notifyUpdate();
    }

    /**
     * <b>「对外只出不进」的输出罐</b>（现在只有副产碱液罐用它）。
     *
     * <h2>🔴 为什么覆写 {@code fill} 让它恒返回 0</h2>
     * 本罐作为能力交给相邻管道时，管道会问它「能不能灌」。产气罐<b>不该</b>接受外部灌入
     * （否则把电解液从阳极面灌进去 = 静默污染产气罐）。所以对外 {@code fill} 恒 0；
     * 池子自己要往里放产物时走 {@link #forceFill}（直接调父类 {@code FluidTank.fill}）。
     *
     * <h2>🔴 为什么是<b>内部类</b>而不是静态嵌套类</h2>
     * 内容变化时要叫外层 BE 的 {@code setChanged()}（写盘 / 同步）——内部类能直接调它。
     */
    private final class OutputTank extends FluidTank {

        OutputTank(int capacity) {
            super(capacity);
        }

        /** 对外只出不进：任何方向的 {@code fill} 都拒绝。 */
        @Override
        public int fill(FluidStack resource, IFluidHandler.FluidAction action) {
            return 0;
        }

        /** 池子内部放产物用的口子（绕开上面那道「只出不进」的闸）。 */
        int forceFill(FluidStack resource, IFluidHandler.FluidAction action) {
            return super.fill(resource, action);
        }

        @Override
        protected void onContentsChanged() {
            setChanged();
            // 🔴 2026-10-06（护目镜加「副产」行那一轮）：光 setChanged() 只把区块标脏
            //    （写盘用）**不发包** —— 而护目镜是在**客户端**现读这只罐的
            //    （Create 的 GoggleOverlayRenderer 走 ClientLevel.getBlockEntity，
            //    再调本 BE 的 addToGoggleTooltip）⇒ 不补这一句，客户端那份罐会停在
            //    「区块加载那一刻」，刚产出的碱液在护目镜上**看不见**（正是用户报的那件事）。
            //    🔸 与积气罐当初那处补丁（ChemicalReactionPoolBlockEntity 的
            //    GasTank.onContentsChanged / syncGasToClient）同一形态、同一病根。
            // 🔴 2026-10-06（本轮）：上一版这里**裸调 notifyUpdate()**，如实报备过
            //    「没做按游戏刻去重」。本轮照积气罐那套补上节流 —— 改成
            //    「标脏 byproductClientDirty，再交给 syncByproductToClient() 去重」。
            //    逐字留沿革（更正前的旧写法）：
            //        setChanged();
            //        notifyUpdate();
            //    更正原因：与气罐（ChemicalReactionPoolBlockEntity.GasTank）不该两套口径；
            //    节流语义与代价见 byproductClientDirty / syncByproductToClient() 的注释。
            byproductClientDirty = true;
            syncByproductToClient();
        }
    }

    // ── ContainerData（ElectrolysisPoolMenu 的数据槽）────────────────────────

    @Override
    public int getCount() {
        return DATA_COUNT;
    }

    @Override
    public int get(int index) {
        if (index < 0 || index >= DATA_COUNT) {
            return 0;
        }
        if (this.level != null && this.level.isClientSide) {
            return this.syncedMirror[index];
        }
        return switch (index) {
            case DATA_PROGRESS -> this.progress;
            case DATA_PROCESSING_TIME -> activeProcessingTime();
            case DATA_ENERGY -> this.energy.getEnergyStored();
            case DATA_STATUS -> panelStatusCode();
            case DATA_STRUCTURE -> !structureValidated() ? 0
                    : (isStructureFormed() ? 1 : 2);
            case DATA_MISMATCH -> structureMismatchCount();
            case DATA_ELECTROLYTE0_AMOUNT -> panelTankFluid(0).getAmount();
            case DATA_ELECTROLYTE0_ID -> MachinePanelFluid.encode(panelTankFluid(0));
            case DATA_ELECTROLYTE1_AMOUNT -> panelTankFluid(1).getAmount();
            case DATA_ELECTROLYTE1_ID -> MachinePanelFluid.encode(panelTankFluid(1));
            case DATA_BYPRODUCT_AMOUNT -> this.byproductTank.getFluidAmount();
            case DATA_BYPRODUCT_ID -> MachinePanelFluid.encode(this.byproductTank.getFluid());
            case DATA_GAS_AMOUNT -> this.gasTank.getFluidAmount();
            case DATA_GAS_ID -> MachinePanelFluid.encode(this.gasTank.getFluid());
            case DATA_MANUAL_RUN -> isManualRunEnabled() ? 1 : 0;
            default -> 0;
        };
    }

    /** 电解液输入罐（父类 inputTank，2×4000）第 i 只的流体栈。 */
    private FluidStack panelTankFluid(int i) {
        IFluidHandler handler = inputTank == null ? null : inputTank.getCapability();
        if (handler == null || i < 0 || i >= handler.getTanks()) {
            return FluidStack.EMPTY;
        }
        return handler.getFluidInTank(i);
    }

    /** 面板状态码（只读，不改账）：与 {@link #tickElectrolysis()} 同一判定顺序。 */
    private int panelStatusCode() {
        if (!structureValidated()) {
            return 0;
        }
        if (!isStructureFormed()) {
            return 1;
        }
        if (this.progress > 0) {
            return 2;
        }
        if (panelTankFluid(0).isEmpty()) {
            return 4;
        }
        if (this.anodeStack.isEmpty() || this.cathodeStack.isEmpty()) {
            return 4;
        }
        int feNeed = 64;
        if (this.activeRecipe != null) {
            feNeed = Math.max(1, this.activeRecipe.fePerTick());
        } else if (this.activeGasRecipe != null) {
            feNeed = Math.max(1, this.activeGasRecipe.fePerTick());
        }
        if (this.energy.getEnergyStored() < feNeed) {
            return 3;
        }
        return 5;
    }

    @Override
    public void set(int index, int value) {
        if (index >= 0 && index < DATA_COUNT) {
            this.syncedMirror[index] = value;
        }
    }
}
