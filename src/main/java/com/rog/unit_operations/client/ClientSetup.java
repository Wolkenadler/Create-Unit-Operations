/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ProcessStationBlockEntity;
import com.rog.unit_operations.bootstrap.ModGasPump;
import com.rog.unit_operations.bootstrap.ModProcessStations;
import com.rog.unit_operations.bootstrap.ModGasTank;
import com.rog.unit_operations.bootstrap.ModLowGrade;
import com.rog.unit_operations.bootstrap.ModItems;
import com.rog.unit_operations.bootstrap.ModRangedGear;
import com.rog.unit_operations.bootstrap.ModThermalPower;
import com.rog.unit_operations.bootstrap.ModFuelCellPlant;
import com.rog.unit_operations.bootstrap.ModSolarPvPlant;
import com.rog.unit_operations.client.ponder.UnitOperationsPonderPlugin;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.menu.ModMenus;

import com.rog.unit_operations.blockentity.GasTankBlockEntity;

import net.createmod.ponder.foundation.PonderIndex;

import net.minecraft.client.Minecraft;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.fml.event.lifecycle.FMLClientSetupEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
import net.neoforged.neoforge.client.extensions.common.RegisterClientExtensionsEvent;
import com.rog.unit_operations.bootstrap.ModDataComponents;
import net.neoforged.neoforge.client.event.RegisterColorHandlersEvent;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.SimpleFluidContent;

/**
 * <b>本模组唯一的客户端挂载点</b> —— 挂四件事：方块实体渲染器、附加模型、
 * 流体贴图扩展、菜单屏幕。
 *
 * <h2>🔴🔴 这一个类就是专服安全的全部</h2>
 * <pre>
 *   &#64;EventBusSubscriber(modid = UnitOperations.MODID, value = Dist.CLIENT)
 * </pre>
 * 🔴 <b>少了 {@code value = Dist.CLIENT}</b> 的后果：NeoForge 是先读 ASM 扫出来的注解、
 * 再决定加不加载那个类的 ⇒ 漏写会让专服也去加载它 ⇒ 常量池里
 * {@link MachineShaftRenderer} 引用的 {@code net.minecraft.client.*} 解析不了 ⇒
 * {@code NoClassDefFoundError}，而栈顶指着一个看起来与客户端毫无关系的地方。
 *
 * <h2>为什么不写 {@code bus = ...}</h2>
 * {@code EntityRenderersEvent} 实现了 {@code IModBusEvent} ⇒ NeoForge 按监听方法的
 * 事件参数类型自动把它挂到 mod 总线上。{@code EventBusSubscriber.bus()} 在 21.1 已过时。
 */
@EventBusSubscriber(modid = UnitOperations.MODID, value = Dist.CLIENT)
public final class ClientSetup {

    /** 工具类，不许实例化。 */
    private ClientSetup() {
    }

    /**
     * <b>把「右键开书」那一句装进 common 侧的 hook</b>（{@link ModItems#OPEN_MANUAL}）。
     *
     * <h2>🔴 为什么这里才是那一句该住的地方</h2>
     * {@code ModItems.MANUAL} 是 common 类（专服也加载它）⇒ <b>它自己一个字都不许提
     * {@code net.minecraft.client.*}</b>，否则专服上会去解析客户端类（{@code NoClassDefFoundError}，
     * 而栈顶指着看起来无关的地方）。所以物品只留一个 {@code Runnable}，
     * 真正调 {@code Minecraft.getInstance().setScreen(...)} 的那句放在本类 ——
     * 本类带 {@code value = Dist.CLIENT}，专服根本不加载它。
     *
     * <p>⚠️ 用 {@link FMLClientSetupEvent}（mod 总线，客户端加载期必发）而不是静态初始化块：
     * 静态块何时跑取决于类何时被初始化，本事件则是有保证的时点 ——
     * 早于任何玩家输入，晚不影响任何注册。
     *
     * @param event 客户端加载事件（mod 总线）
     */
    /**
     * <b>断线 / 退出世界清理</b>（2026-12-29）：清掉客户端静态缓存与世界引用，
     * 避免跨会话残留（旧数据线链接 / 旧研究进度 / 旧 RecipeManager 反查表 / 旧 ClientLevel）。
     */
    @SubscribeEvent
    public static void onLoggingOut(net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent.LoggingOut event) {
        ClientComputerWireCache.clear();
        ClientResearchCache.clear();
        com.rog.unit_operations.client.jei.ResearchLockDecorator.clear();
        MachineGhostClient.resetOnDisconnect();
    }

    @SubscribeEvent
    public static void onClientSetup(FMLClientSetupEvent event) {
        ModItems.OPEN_MANUAL = () -> Minecraft.getInstance().setScreen(new ManualScreen());
        // 🔴 思索（Ponder）插件登记 —— 逐字照抄 Create 自己的姿态
        //    （com.simibubi.create.CreateClient#clientInit 就是在 FMLClientSetupEvent 里
        //      PonderIndex.addPlugin(new CreatePonderPlugin())）。
        //    时点必须在这里：ponder 稍后会在 FMLLoadCompleteEvent 里跑
        //    PonderIndex.registerAll() 统一登记，插件必须在那之前进列表。
        //    场景本体见 client/ponder/UnitOperationsPonderScenes。
        PonderIndex.addPlugin(new UnitOperationsPonderPlugin());
        // 🔴 2026-12-30 弓弩 R6：物品模型 predicate（5 弓 pulling/pull + 5 弩 reloading/loaded，共 20 条）——
        //    按 Item 实例逐个注册（原版 pull/pulling/charged 只认原版物品）；enqueueWork 保证在主线程写
        //    ItemProperties 的静态表。
        event.enqueueWork(RangedItemProperties::register);
    }

    /**
     * 把仍有 BER 的机器（机床/车床、工位传动轴、气泵、分选摇床等）挂上去
     * （机床两台共用一个 BE 类型 ⇒ 只注册一次）。
     *
     * <h2>🔴 两台池终端都不再注册 BER</h2>
     * 化学反应池终端（{@code ChemistryPoolBlock}）早就不再注册；2026-12-30 起电解池终端
     * 也改成普通方块（{@code ElectrolysisPoolBlock}），旧的 {@code ElectrolysisCellRenderer}
     * （继承 {@link PoolFluidRenderer}，画盆内液面 + 电极）随旧 {@code ElectrolysisCellBlock}
     * 一并退役 ⇒ 这里不再挂 {@code ELECTROLYSIS_POOL} 的渲染器。两池的液体 / 气体 / 物品
     * 账仍在各自 BE 与 GUI 读数里，只是不再由 BER 画在方块内。
     *
     * @param event 注册渲染器的事件（mod 总线）
     */
    @SubscribeEvent
    public static void onRegisterRenderers(EntityRenderersEvent.RegisterRenderers event) {
        // 芯片链四个通用工位：应力站（显影/封装）的传动轴由 BER 单独旋转；
        // FE 站由渲染器内部直接跳过。
        event.registerBlockEntityRenderer(ModProcessStations.BE.get(),
                StationShaftRenderer::new);
        // 🔴 2026-12-28：压滤头 filter_press_head 整块移除（BER 随之删除；压滤暂用
        //    压滤改走板框压滤机 filter_press 正式多方块）。
        // 🔴 2026-11-24：磁压机改成多方块控制器 —— 旧的「压头 / 背面轴」BER 已删除。
        //    控制器现在只由静态模型渲染；应力轴画在 machine_stress_port 上（见下方）。
        // 🔴 2026-12-30：电解池终端改成普通方块（ElectrolysisPoolBlock，整块 cube + RenderShape.MODEL），
        //    旧电解池 BER（ElectrolysisCellRenderer，继承 PoolFluidRenderer）注册已删除，不再画液面/电极。
        //    化学池终端（2026-12-26 起）也一直不注册 BER。
        // 往复气泵：手轮从主模型拆出来、由 BER 单独旋转（开关态读 BE 的 NBT）。
        event.registerBlockEntityRenderer(ModGasPump.GAS_PUMP_BE.get(),
                GasPumpRenderer::new);
        // 2026-12-27 第 5 期：分气池（gas_drain）/ 方块气瓶（gas_bottle_block）/
        // 分离器（gas_separator）均已退役，其 BER 注册随类一并删除。
        // 🔴 2026-11-23 30-C：分选摇床（sorting_table）—— 背面传动轴 + 摇动筛床。
        event.registerBlockEntityRenderer(ModLowGrade.BE.get(), SortingTableRenderer::new);
        // 2026-12-30：9 档储能电池一律普通全方块（顶面平齐、无顶凸起），不注册 BER。
        // 2026-12-30 弓弩 R6：特殊箭实体（unit_operations:special_arrow）——按同步的 kind 取
        //    textures/entity/<四箭 itemId>.png（32×32）；ClientSetup 本身 @EventBusSubscriber(Dist.CLIENT)。
        event.registerEntityRenderer(ModRangedGear.SPECIAL_ARROW.get(), SpecialArrowRenderer::new);
    }

    /**
     * <b>气瓶物品态（3D 模型）的「窗」按所装气体上色</b>。
     *
     * <h2>🔴 为什么必须有这一条</h2>
     * 物品态从 {@code neoforge:fluid_container} 换成了真 3D 模型
     * （{@code models/item/gas_bottle.json} → 方块模型 + display 变换），
     * 而 {@code fluid_container} 正是原来<b>唯一</b>的「按所装流体自动 tint」来源
     * ⇒ 换掉就丢。丢不起：用户明确要求「物品也要看得出装的是什么气」
     * （原话：气瓶要能看出气种）。
     *
     * <h2>🔴 颜色只有一个来源</h2>
     * 窗片色走 {@link #windowTint(FluidStack)}：混合气 = {@link ModFluids#tintColorFor(FluidStack)}，
     * 纯气 = {@link ModFluids#windowTintFor(FluidStack)}（与方块 BER
     * {@link GasBottleRenderer} 走 {@code IClientFluidTypeExtensions.getTintColor} 以及护目镜
     * 读的是同一套代表色，<b>不写第二份算法</b>）。
     *
     * <h2>🔴 它为什么能生效 —— 靠模型里的 {@code tintindex}</h2>
     * 只有<b>带 {@code "tintindex": 0} 的面</b>才会被这里染色。窗那层是
     * {@code window_patches()} 加的四块薄片（贴图 {@code #1} =
     * {@code item/gas_bottle_b2_win.png} 白色遮罩），面朝外那面带 tintindex。
     * ⇒ 把那个 tintindex 去掉，"3D 但不显气种"就会静默发生
     * （判据 {@code 工具/check_bottle_tint.py} 钉住这条，注入即红）。
     *
     * @see ModDataComponents#FLUID_CONTENT 栈上的流体组件（唯一真值源）
     */
    @SubscribeEvent
    public static void onRegisterItemColors(RegisterColorHandlersEvent.Item event) {
        event.register((stack, tintIndex) -> {
            if (tintIndex != 0) {
                return 0xFFFFFFFF;                 // 只有窗那一层标了 tintindex=0
            }
            SimpleFluidContent content = stack.get(ModDataComponents.FLUID_CONTENT.get());
            if (content == null || content.isEmpty()) {
                return 0xFFFFFFFF;                 // 空瓶：不染色（窗保持遮罩本色）
            }
            FluidStack gas = content.copy();
            if (gas.isEmpty()) {
                return 0xFFFFFFFF;
            }
            return windowTint(gas);
        }, ModItems.GAS_BOTTLE.get());
    }

    /**
     * <b>窗片色（物品窗 / 储罐观察窗共用）</b>：窗片贴图是中性遮罩，必须按气种上色。
     * <ul>
     *   <li>混合气 ⇒ {@link ModFluids#tintColorFor(FluidStack)} 按成分现算（唯一真值源）；</li>
     *   <li>纯气 ⇒ {@link ModFluids#windowTintFor(FluidStack)} 给物种代表色
     *       （{@code tintColorFor} 对纯气按既定语义返回白，因为纯气 PNG 已烤色）；</li>
     *   <li>空 / 未知 ⇒ 白（不染色）。</li>
     * </ul>
     * ⚠️ 只用于<b>窗遮罩</b>；BER 画流体贴图仍走 {@code getTintColor}（{@code tintColorFor}），
     * 绝不能用本方法给纯气流体贴图再染一遍（会二次乘色变暗）。
     */
    private static int windowTint(FluidStack gas) {
        int mixedTint = ModFluids.tintColorFor(gas);
        return mixedTint != ModFluids.TINT_NONE ? mixedTint : ModFluids.windowTintFor(gas);
    }

    /**
     * <b>储气罐的观察窗按罐里气体的 tint 上色</b>（方块态，2026-10-04 改型追加）。
     *
     * <h2>🔴 为什么储气罐走 {@code BlockColors} 而不是 BER（与气瓶不同）</h2>
     * 用户对储气罐的裁定是「逐段一根静态几何、<b>不许上 BER / 动态模型</b>」，
     * 所以气瓶那条 {@link GasBottleRenderer} 的路子在这件上不能用。方块态的静态模型
     * 想显气色，原版唯一的口子就是 <b>{@code tintindex} + 方块色处理器</b>：
     * <ul>
     *   <li>生成器（{@code 工具/gen_gas_tank_block.py} → {@code tank2v_lib.put_windows}）
     *       给观察窗玻璃 {@code win.<wall>.<i>} 的每个面打上 {@code "tintindex": 0}；</li>
     *   <li>只有带 {@code tintindex} 的面会被这里染色 ⇒ 外壳 / 铆钉箍 / 顶面法兰一个像素都不动。</li>
     * </ul>
     * 🔸 2026-10-04 第四轮：**本方法原先是给液位计立柱上色的**。用户裁定
     * 「那个绿色竖杠，那个不要了」⇒ 液位计（{@code level.fill} 那一族 + {@code instr} 组）
     * 已从生成器整条删除；本方法<b>本体一行没动</b>（用户明确要求留着），
     * 唯一被染色的面从「液位计柱」换成「观察窗玻璃」。
     * 判据 {@code 工具/gen_gas_tank_vertical.py gates} 的 {@code [tint]} 一节钉住它
     * （把 tintindex 去掉、或模型里又冒出 {@code level.*} 都即红）。
     *
     * <h2>🔴 数据从哪来 —— 只读 BE，绝不自建同步</h2>
     * 🔸 2026-10-06（P6）：储气罐 BE 已自建（{@link GasTankBlockEntity}），推包由它自己做 ——
     * 与旧实现（Create 的 {@code SmartBlockEntity} 族）<b>同一条形状</b>，只是换成了我们的：
     * <ol>
     *   <li>{@code GasTankBlockEntity#getUpdateTag(HolderLookup.Provider)} —— 首同步 / 区块重载；</li>
     *   <li>{@code GasTankBlockEntity#getUpdatePacket()} —— 脏 BE 差分包；</li>
     *   <li>🔴 罐的 {@code onContentsChanged} → 标脏 → {@code serverTick} 里节流
     *       {@code level.sendBlockUpdated(...)}（{@code SYNC_INTERVAL_TICKS = 8}）——
     *       <b>内容一变就广播给所有看得见这格的人</b>，客户端才收得到第 2 条。
     *       这正是工程里记过的那个坑（{@code ContainerData} 只发给开着界面的人）的
     *       <b>反面</b>：走的是方块广播路，不是菜单数据槽。</li>
     * </ol>
     * 且 BE 的 {@code saveAdditional} 在控制器那一格写 {@code TankContent}
     * （{@code tank.writeToNBT}）、在成员格写 {@code Controller}，读档 / 读包对称
     * ⇒ 客户端那本罐**不是空的**。本方法每帧只读，不 tick、不推包。
     *
     * <h2>🔴 合并时读控制器那一格</h2>
     * 2×2 / 3×3 只有控制器那格持有流体，其它格的罐是空的 ⇒ 必须走
     * {@code getControllerBE()}（我们自己的 public API，与 {@code ModGasTank} 的能力 provider 同源）。
     * 它在客户端也成立：非控制器格的 {@code Controller} 位置随 **{@code getUpdateTag} /
     * {@code getUpdatePacket}** 到客户端，{@code getControllerBE()} 再用
     * {@code level.getBlockEntity(controller)} 把控制器的 BE 取回来。控制器格不在视距内时
     * 返回 {@code null}，那时回落到本格（空罐 ⇒ 纯白 ⇒ 不染色），是**有意的降级**，不是漏同步。
     *
     * @see GasBottleRenderer 气瓶那条（BER）路子，口径同源：
     *      {@link #windowTint(FluidStack)}（混合气 {@link ModFluids#tintColorFor(FluidStack)} /
     *      纯气 {@link ModFluids#windowTintFor(FluidStack)}）
     */
    @SubscribeEvent
    public static void onRegisterBlockColors(RegisterColorHandlersEvent.Block event) {
        event.register((state, level, pos, tintIndex) -> {
            if (tintIndex != 0 || level == null || pos == null) {
                return 0xFFFFFFFF;                 // 只有观察窗那一层标了 tintindex=0
            }
            BlockEntity be = level.getBlockEntity(pos);
            if (!(be instanceof GasTankBlockEntity tank)) {
                return 0xFFFFFFFF;
            }
            GasTankBlockEntity controller = tank.getControllerBE();
            FluidTank inventory =
                    (controller == null ? tank : controller).getTankInventory();
            if (inventory == null || inventory.getFluid().isEmpty()) {
                return 0xFFFFFFFF;                 // 空罐：窗玻璃保持贴图原色（既定口径）
            }
            return windowTint(inventory.getFluid());
        }, ModGasTank.GAS_TANK.get());
    }

    /**
     * <b>两台竖炉运动件的 block tint</b>（F11c-2）。
     *
     * <p>区域炉的熔区环 / 直拉炉的坩埚熔体与籽晶尖在模型里标了
     * {@code tintindex=1/2}；真正取色逻辑在
     * {@link StationShaftRenderer#furnaceTint}（读 ringPos / purity / meltUnits /
     * crystalQuality，见 {@code 思路-两种竖炉-物理化重做.md §4.2}）。
     * 这里只负责把 19 个通用工位都挂上同一个回调 —— 其它 17 站的模型没有
     * tintindex 面，原版根本不会调用它。
     *
     * <p>🔴 该回调也会被 {@code tesselateWithoutAO} 的 {@code FullBrightLevel}
     * 包装调用；包装不是 {@link Level}，所以世界刻回落到客户端主世界。
     */
    @SubscribeEvent
    public static void onRegisterStationTints(RegisterColorHandlersEvent.Block event) {
        for (var block : ModProcessStations.ALL_CONSOLE_BLOCKS) {
            event.register((state, level, pos, tintIndex) -> {
                if (tintIndex < 0 || tintIndex > 2 || level == null || pos == null) {
                    return 0xFFFFFFFF;
                }
                if (!(level.getBlockEntity(pos) instanceof ProcessStationBlockEntity be)) {
                    return 0xFFFFFFFF;
                }
                long gameTime = 0L;
                Level clientLevel = Minecraft.getInstance().level;
                if (level instanceof Level world) {
                    gameTime = world.getGameTime();
                } else if (clientLevel != null) {
                    gameTime = clientLevel.getGameTime();
                }
                return StationShaftRenderer.furnaceTint(be, tintIndex, gameTime);
            }, block.get());
        }
    }

    /**
     * <b>把「没挂在任何方块上」的模型登记进顶层烘焙表</b> —— 两份「只有轴」的
     * （{@code _shaft}，给方块实体渲染器用）。
     *
     * <p>🔴 21.1 的顶层烘焙表只装两类东西：被 blockstate 引用的、以及模组在这里报上去的。
     * {@code models/block/<machine>_shaft.json} 不属于前一类的任何一个（它没被 blockstate 引用）
     * ⇒ <b>不登记就会取到 missing model（洋红/黑格子），而日志里一个字都没有</b>。
     *
     * @param event 登记附加模型的事件（mod 总线）
     */
    @SubscribeEvent
    public static void onRegisterAdditionalModels(ModelEvent.RegisterAdditional event) {
        // 通用工位的传动轴（没有被 blockstate 引用 ⇒ 不登记就是 missing model）。
        event.register(StationShaftRenderer.SHAFT);
        // 2026-11-21 F10：19 个 <blockId>_motion —— F9 重画的 17 站 + zone_refiner /
        // crystal_puller 两台旧炉的占位 motion。旧 4 站的 6 个分件
        // （develop_chuck / develop_flywheel / package_head / package_flywheel /
        //  etch_plasma / mask_beam）已随 F9 删除，不许再登记，否则启动报 missing model。
        for (var motion : StationShaftRenderer.additionalMotionModels()) {
            event.register(motion);
        }
        // 往复气泵的手轮（没被任何 blockstate 引用 ⇒ 不登记就会取到 missing model）。
        event.register(GasPumpRenderer.WHEEL_MODEL);
        // 往复气泵【竖起来】形态的手轮（同上；绕 Z 烘转 90° 的那一份）。
        event.register(GasPumpRenderer.WHEEL_MODEL_VERT);
        // 往复气泵的传动座（同上）。
        event.register(GasPumpRenderer.DRIVE_MODEL);
        // 2026-12-28：压滤头 filter_press_head 已整块移除（其压头 / 背面轴运动件不再登记）；
        // 退役的 1×1×2 压滤机模型也不登记。
        // 🔴 2026-11-24：磁压机的压头 / 背面轴运动件随旧 BER 一起退役，不再登记。
        // 2026-11-23 30-C：分选摇床的摇动筛床（不被 blockstate 引用 ⇒ 必须登记）。
        event.register(SortingTableRenderer.DECK);
    }

    /**
     * <b>把自建流体的贴图挂上去</b> —— 没有这一步，世界里铺一格
     * {@code unit_operations:coolant} 会让区块重建抛 NPE 崩溃。
     *
     * <p>清单在 {@link ModFluids#CLIENT_TYPES}（FluidType 登记项），本方法不再抄一份名字。
     *
     * @param event 登记客户端扩展的事件（mod 总线，仅客户端）
     */
    @SubscribeEvent
    public static void onRegisterClientExtensions(RegisterClientExtensionsEvent event) {
        for (var type : ModFluids.CLIENT_TYPES) {
            // 🔴 只有 mixed_gas 挂「按成分 tint」的子类；其余（纯气 / 溶液）用基类
            //    —— 它们的颜色烤在 PNG 里，必须保持默认白（不染色）。
            //    用户口径：「只给 mixed_gas 的 FluidType；单气体不 tint」。
            if (type.getId().equals(ModFluids.MIXED_GAS_TYPE.getId())) {
                event.registerFluidType(new MixedGasFluidExtensions(type), type);
            } else {
                event.registerFluidType(new UnitOperationsFluidExtensions(type), type);
            }
        }
    }

    /**
     * <b>把机床面板挂到菜单类型上</b> —— 没有这一步，客户端找不到屏幕。
     *
     * <h2>🔴 漏了这一行的症状（最像「另一个 bug」的一种）</h2>
     * 服务端那半完全正常（包发了、容器开了、数据槽真的在同步），而客户端
     * {@code MenuScreens.getScreenFactory} 查不到工厂 ⇒ 原版回一条关包
     * ⇒ 「右键闪一下、什么都没打开」，<b>日志一条 WARN 都没有</b>。
     *
     * @param event 登记菜单屏幕的事件（mod 总线，仅客户端）
     */
    @SubscribeEvent
    public static void onRegisterMenuScreens(RegisterMenuScreensEvent event) {
        // 🔴 2026-10-03 新增：光刻机曝光面板 —— 漏了这一行的症状与机床完全一样
        //    （「右键闪一下、什么都没打开」，日志一条 WARN 都没有）。
        event.register(ModMenus.LITHOGRAPHY.get(), LithographyScreen::new);
        // 🔴 2026-10-06 新增：智能流体管道的「过滤哪种液体」面板 —— 与分离器共用
        //    同一套外壳（FluidChoiceScreen / FluidChoiceTrack / FluidChoiceTarget），
        //    只换调色板（铜色候选 C）与清单（4 种有桶的液体）。
        //    漏了这一行的症状与上面三块逐字相同（右键闪一下、什么都没打开、零 WARN）。
        event.register(ModMenus.SMART_PIPE_FILTER.get(), SmartPipeFilterScreen::new);
        // 🔴 2026-12-29：智能气体管的「气体过滤」选气网格屏（GasSmartPipeFilterGridScreen，
        //    几何/分页取纯类 GasChoiceGrid；v2.1 19 档 = 全部 + 18 纯气，无混合气档）——
        //    漏注册同样是「右键闪一下、零 WARN」。
        event.register(ModMenus.GAS_SMART_PIPE_FILTER.get(), GasSmartPipeFilterGridScreen::new);
        // 🔴 2026-11-21 新增：通用工位面板（19 站共用一套 MenuType / Screen）——
        //    漏了这一行的症状与上面四块逐字相同（右键闪一下、什么都没打开、零 WARN）。
        event.register(ModMenus.PROCESS_STATION.get(), ProcessStationScreen::new);
        // 🔴 2026-12-26 第二批：研究终端界面（晶体管计算机控制器右键）——
        //    漏了这一行的症状与上面五块逐字相同（右键闪一下、什么都没打开、零 WARN）。
        event.register(ModMenus.RESEARCH_TERMINAL.get(), ResearchTerminalScreen::new);
        // 2026-12-28 v6：计算柜维护 / 更换界面（漏注册 = 右键 / 按钮闪一下、零 WARN）。
        event.register(ModMenus.COMPUTER_MAINTENANCE.get(), ComputerMaintenanceScreen::new);
        // 🔴 2026-12-27：5 类机器面板（气体机 / 化学池 / 电解池 / 磁压机 / 分选摇床）——
        //    漏注册的症状与上面六块逐字相同（右键闪一下、什么都没打开、零 WARN）。
        event.register(ModMenus.GAS_MACHINE.get(), GasMachineScreen::new);
        // 2026-12-28 WP-D：6 台终局奇观定制面板（208×134 搪瓷面板 + 原版物品栏 + 8fps 动画）。
        event.register(ModMenus.ENDGAME_MACHINE.get(), EndgameMachineScreen::new);
        // 🔴 2026-12-28：车床 / 卧式铣床专用面板（4 入 + 4 出 + 刀头槽 + 冷却液/转速/刀头耐久）。
        //    漏这一行 ⇒ 右键闪一下、什么都没打开、零 WARN。
        event.register(ModMenus.MACHINING.get(), MachiningScreen::new);
        event.register(ModMenus.CHEMISTRY_POOL.get(), ChemistryPoolScreen::new);
        event.register(ModMenus.ELECTROLYSIS_POOL.get(), ElectrolysisPoolScreen::new);
        event.register(ModMenus.MAGNETIC_PRESS.get(), MagneticPressScreen::new);
        event.register(ModMenus.SORTING_TABLE.get(), SortingTableScreen::new);
        // 2026-12-29：火力发电机组专用面板（196×190 暖色仪表盘 + 燃料槽 + 水/液燃/发电/燃烧读数）。
        //    漏这一行同样是「右键闪一下、什么都没打开、零 WARN」。
        event.register(ModThermalPower.THERMAL_POWER_MENU.get(), ThermalPowerScreen::new);
        // 2026-12-29：氢氧燃料电池发电机组专用面板（196×190 暗色蓝青面板 + 6 条读数条 + 8 态状态灯）。
        event.register(ModFuelCellPlant.FUEL_CELL_PLANT_MENU.get(), FuelCellPlantScreen::new);
        // 2026-12-29：太阳能光伏电站专用面板（180×108 简化单面板 · 无物品栏）。
        //    漏这一行同样是「右键闪一下、什么都没打开、零 WARN」。
        event.register(ModSolarPvPlant.SOLAR_PV_PLANT_MENU.get(), SolarPvPlantScreen::new);
    }
}
