/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations;

import net.neoforged.neoforge.common.NeoForge;

import com.rog.unit_operations.research.ResearchCommands;
import com.rog.unit_operations.network.ResearchSync;

import com.rog.unit_operations.bootstrap.BatteryCapabilities;
import com.rog.unit_operations.bootstrap.ModAdvancedMaterials;
import com.rog.unit_operations.bootstrap.ModBattery;
import com.rog.unit_operations.bootstrap.ModBatteryMaterials;
import com.rog.unit_operations.bootstrap.ModBlockCapabilities;
import com.rog.unit_operations.bootstrap.ModBlocks;
import com.rog.unit_operations.bootstrap.ModCarbonatite;
import com.rog.unit_operations.bootstrap.ModCreativeTabs;
import com.rog.unit_operations.bootstrap.ModDataComponents;
import com.rog.unit_operations.bootstrap.ModFabItems;
import com.rog.unit_operations.bootstrap.ModFermentItems;
import com.rog.unit_operations.bootstrap.ModFermentMachines;
import com.rog.unit_operations.bootstrap.ModFoodItems;
import com.rog.unit_operations.bootstrap.ModFormulaItems;
import com.rog.unit_operations.bootstrap.ModMachineConsoles;
import com.rog.unit_operations.bootstrap.ModMachinePorts;
import com.rog.unit_operations.bootstrap.ModMachineReservedPorts;
import com.rog.unit_operations.bootstrap.ModMagneticPress;
import com.rog.unit_operations.bootstrap.ModLowGrade;
import com.rog.unit_operations.bootstrap.ModRareEarthItems;
import com.rog.unit_operations.bootstrap.ModGasBlocks;
import com.rog.unit_operations.bootstrap.ModGasMachines;
import com.rog.unit_operations.bootstrap.ModGasItems;
import com.rog.unit_operations.bootstrap.ModGasPipe;
import com.rog.unit_operations.bootstrap.ModGasPump;
import com.rog.unit_operations.bootstrap.ModGasSmartPipe;
import com.rog.unit_operations.bootstrap.ModGasTank;
import com.rog.unit_operations.bootstrap.ModIndustrialRocks;
import com.rog.unit_operations.bootstrap.ModItems;
import com.rog.unit_operations.bootstrap.ModLithoItems;
import com.rog.unit_operations.bootstrap.ModProcessStations;
import com.rog.unit_operations.bootstrap.ModMaterials;
import com.rog.unit_operations.bootstrap.MetalGearMaterials;
import com.rog.unit_operations.bootstrap.ModOres;
import com.rog.unit_operations.bootstrap.ModPoolBlockEntities;
import com.rog.unit_operations.bootstrap.ModPoolBlocks;
import com.rog.unit_operations.bootstrap.ModPoolItems;
import com.rog.unit_operations.bootstrap.ModPowerConnectors;
import com.rog.unit_operations.bootstrap.ModRangedGear;
import com.rog.unit_operations.network.PowerConnectorWireSync;
import com.rog.unit_operations.bootstrap.ModPortExtender;
import com.rog.unit_operations.bootstrap.ModPreciousMetals;
import com.rog.unit_operations.bootstrap.ModPurifiedMaterials;
import com.rog.unit_operations.bootstrap.ModRareEarthOres;
import com.rog.unit_operations.bootstrap.ModRefinedOres;
import com.rog.unit_operations.bootstrap.ModSmeltSlags;
import com.rog.unit_operations.bootstrap.ModThermalPower;
import com.rog.unit_operations.bootstrap.ModFuelCellPlant;
import com.rog.unit_operations.bootstrap.ModSolarPvPlant;
import com.rog.unit_operations.bootstrap.ModRocks;
import com.rog.unit_operations.bootstrap.ModStructureBlocks;
import com.rog.unit_operations.bootstrap.ModStructureItems;
import com.rog.unit_operations.bootstrap.ModV4Blocks;
import com.rog.unit_operations.bootstrap.ModTransistorBlocks;
import com.rog.unit_operations.bootstrap.ModMinicomputerBlocks;
import com.rog.unit_operations.bootstrap.ModComputerBlocks;
import com.rog.unit_operations.bootstrap.ModResearchDesk;
import com.rog.unit_operations.bootstrap.ModEarlyGame;
import com.rog.unit_operations.bootstrap.ModMetalGear;
import com.rog.unit_operations.bootstrap.ModEndgameItems;
import com.rog.unit_operations.network.ComputerWireSync;
import com.rog.unit_operations.bootstrap.ModV5Blocks;
import com.rog.unit_operations.block.IntegratedGoggles;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.menu.ModMenus;
import com.rog.unit_operations.recipe.ModRecipes;
import com.rog.unit_operations.relic.RelicRegistries;
import com.rog.unit_operations.worldgen.ModWorldgenFeatures;

import com.mojang.logging.LogUtils;
import com.simibubi.create.content.equipment.goggles.GogglesItem;
import org.slf4j.Logger;

import net.minecraft.world.entity.EquipmentSlot;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;

/**
 * 机械动力：工法 / Create: Unit Operations —— mod 入口。
 *
 * <p>🔴 这个类存在的唯一目的：**让 jar 能被游戏加载**。
 * 之前的骨架里 `compileJava` 是 `NO-SOURCE`（一个类都没有）⇒ jar 里 0 个类
 * ⇒ 装进游戏起不来。本批把第一批内容（基岩合金）注册进去。
 */
@Mod(UnitOperations.MODID)
public class UnitOperations {

    /** modId —— 与 `gradle.properties` 的 `mod_id`、`assets/` 的命名空间必须逐字一致。 */
    public static final String MODID = "unit_operations";

    /** 模组日志器（框选 / 流体贴图缺失等报障用）。 */
    public static final Logger LOGGER = LogUtils.getLogger();

    public UnitOperations(IEventBus modBus, ModContainer container) {
        ModMaterials.register(modBus);   // 护甲材质 / 工具等级（注册表对象，要先于物品）
        // R2 六档金属装备：6 个护甲材质 + 5 个工具 Tier（注册表对象，同样要先于物品注册）。
        MetalGearMaterials.register(modBus);
        ModBlocks.register(modBus);
        // 🔴 流体要排在物品之前：coolant_bucket 的工厂 lambda 里取 ModFluids.COOLANT。
        ModFluids.register(modBus);
        // 🔴 数据组件（气瓶内容物）要早于物品与物品能力：气瓶的流体能力读写它。
        ModDataComponents.register(modBus);
        // 🔴 2026-12-31 附魔书系统（旧世界遗产）：自定义 Ingredient 类型 unit_operations:relic_book
        //    + Global Loot Modifier 序列化器 unit_operations:relic_scroll_ruins。
        //    必须在数据包（配方 / 战利品修改器）加载前登记；Boss 掉落事件由 RelicEvents 的
        //    @EventBusSubscriber 自动挂载，无需额外 addListener。
        RelicRegistries.register(modBus);
        ModItems.register(modBus);
        ModCreativeTabs.register(modBus);
        // 🔴 菜单类型（漏挂的症状是「开界面直接 NPE」或「右键闪一下」）。
        ModMenus.register(modBus);
        // 🔴 池子这一支（化学反应池 / 电解池）—— 自包含的三个注册器。
        //    顺序：方块 → BE 类型（引用方块）→ 物品（方块物品引用方块）。
        ModPoolBlocks.register(modBus);
        ModPoolBlockEntities.register(modBus);
        ModPoolItems.register(modBus);
        // 🔴 本轮新增的 12 个静态方块（光刻机 12 件结构件；gas_chamber 已弃用删除）—— 自包含的一支。
        //    顺序：方块（静态块填 ModStructureBlocks.ALL）→ 物品（读 ALL 循环注册）。
        //    ⚠️ 反过来会让物品注册读到空的 ALL（症状：13 件全没有方块物品 ⇒ 拿不到）。
        ModStructureBlocks.register(modBus);
        ModStructureItems.register(modBus);
        // 🔴 2026-10-03 新增：光刻制程物品族（4 掩模版 + 4 已曝光晶圆 + 涂胶晶圆）——
        //    自包含的一个物品注册器（id 取自纯类 LithographyProcess，见 ModLithoItems）。
        //    ⚠️ 必须排在自定义配方（ModRecipes）之前：配方数据包加载时按名反查这些物品。
        ModLithoItems.register(modBus);
        // 🔴 2026-11-21 写实重制：芯片制程新增的 ~60 件物品（硅 / 化工 / 掩模 / 后道 / 用途）
        //    + 四档图案化晶圆 + 四档机器控制模块。id 取自纯类 FabProcess / LithographyProcess。
        //    ⚠️ 必须排在自定义配方（ModRecipes）之前：配方数据包加载时按名反查这些物品。
        ModFabItems.register(modBus);
        // 🔴 2026-11-22 R1 岩石底座：5 种天然岩石方块 + 5 件岩石加工产物。
        //    自包含一支（方块 → 方块物品 → 产物物品），无 BE、无 worldgen Java 代码。
        //    ⚠️ 必须排在自定义配方（ModRecipes）之前：配方数据包加载时按名反查这些物品。
        ModRocks.register(modBus);
        // 🔴 2026-11-23 碳酸岩（carbonatite）：第 6 种天然岩石，只做世界生成入口；
        //    自包含一支（方块 → 方块物品）。贴图/模型由 gen_rock_assets.py 写。
        //    与 R1 五岩分开登记：R1 的 5 岩 + 5 产物口径不被改动。
        ModCarbonatite.register(modBus);
        // 🔴 2026-11-23 30-C 工业岩石：铅玻璃 / 硼硅玻璃块 / 耐酸砖 / 铸石 / 滑石
        //    + 滑石粉 / 玄武岩纤维。自包含一支（方块 → 方块物品 → 2 件加工物），
        //    **不新增世界生成**（密度 2028 不变），不进 19 站枚举 / 计数 / 端口表。
        //    ⚠️ 必须排在自定义配方（ModRecipes）之前：配方数据包加载时按名反查。
        ModIndustrialRocks.register(modBus);
        // 🔴 2026-11-23 自定义世界生成 Feature：unit_operations:large_vein（14 条
        //    大型矿脉复用同一 Feature 类型，config 逐矿不同）。必须在世界生成
        //    数据包加载前注册；放这里即可（早于 ModRecipes / 服务端启动）。
        ModWorldgenFeatures.register(modBus);
        // 🔴 2026-11-22 O1 世界生成：12 种天然矿方块 —— 自包含一支（方块 → 方块物品）。
        //    无 BE、无 ticker、无 worldgen Java 代码（三层 JSON 由 worldgen 批次落盘）。
        //    ⚠️ 必须排在自定义配方（ModRecipes）之前：配方数据包加载时按名反查这些方块物品。
        ModOres.register(modBus);
        // 🔴 2026-11-23 30-B1 稀土矿脉：独居石 + 氟碳铈矿 2 种天然矿方块。
        //    自包含一支（方块 → 方块物品），与 O1 / R1 无 id 重叠；
        //    无 BE、无 worldgen Java 代码（三层 JSON 与本轮资源一并落盘）。
        //    ⚠️ 必须排在自定义配方（ModRecipes）之前：后续化学链按名反查方块物品。
        ModRareEarthOres.register(modBus);
        // 🔴 2026-11-23 30-B2 精制矿 / 倍矿层：12 件普通物品（无方块 / 无 BE）。
        //    配方：refine_*（加热混合）+ refined_smelt_*（鼓风 / 加热压实）；
        //    初版路线 ≈ 1.75 × 2 = 3.5×，数值细调留后续段。
        //    ⚠️ 必须排在自定义配方（ModRecipes）之前：配方数据包加载时按名反查。
        ModRefinedOres.register(modBus);
        // 🔴 2026-11-23 倍矿路线 A：5 件熔炼渣 + 1 件浸出残渣（无方块 / 无 BE）。
        //    配方：refined_smelt_*（mixing + heated，2 锭 + 1 渣）/
        //    slag_recover_a_*（mixing + heated，1 渣 + 硫酸 + 煤 → 1 锭 + 残渣）/
        //    leach_residue_disposal（compacting，残渣 + 水 → 砾石）。
        //    ⚠️ 必须排在自定义配方（ModRecipes）之前：配方数据包加载时按名反查。
        ModSmeltSlags.register(modBus);
        // 🔴 2026-11-23 稀土 3a 务实版：3a-1 的滤布 / 滤饼 + 3a-2 的 9 件链物品（ModRareEarthItems）。
        //    2026-12-28 移除现役压滤头 filter_press_head（ModFilterPressHead 已删除）；
        //    压滤改走板框压滤机 filter_press（3×2×3 正式多方块，机器配方 re_filter_press）。
        //    ⚠️ 必须排在自定义配方（ModRecipes）之前：配方数据包加载时按名反查物品 / 流体。
        ModRareEarthItems.register(modBus);
        // 🔴 2026-11-26：另外 4 台机器的中控台（分选 / 磁压 / 化学池 / 电解池）。
        //    必须在 ModMagneticPress / ModLowGrade 之前 —— 它们的 BE 类型会绑定这里的方块。
        ModMachineConsoles.register(modBus);
        // 3c-2 / 2026-11-24：磁场取向压机 <b>控制器</b>（5×3×3 多方块的中控面板）。
        //    旧 1×1 独立工作形态已删除；方块 id 仍是 magnetic_press。
        ModMagneticPress.register(modBus);
        // 🔴 2026-11-24 多方块框架试点：通用端口四件
        //    item_input_port / item_output_port / machine_fe_port / machine_stress_port。
        //    自包含：方块 → 方块物品 → BE 类型（FE 存在性 BE / 应力 KineticBlockEntity）。
        ModMachinePorts.register(modBus);
        // 🔴 2026-12-26 拓展接口（port_extender）—— 自包含一支：方块 → 方块物品 → BE 类型。
        //    能力转发登记在 ModBlockCapabilities；存在性 BE 只为连接器自动模式。
        ModPortExtender.register(modBus);
        // 🔴 2026-12-25 第四代实装第一刀：39 个「B · 1970s 搪瓷」通用件方块
        //    （v4_beam … v4_win_quartz；普通 Block + 方块物品，无 BE / 无 FACING）。
        //    资源由 工具/gen_v4_blocks_assets.py 从预览定稿生成。
        //    旧 23 核心 / 36 通用形状的 Java 注册仍保留（自测/配方不被破坏），
        //    但已从创造栏「工法：机器构造」移除 —— 第四代统一多方块取代它们。
        ModV4Blocks.register(modBus);
        // 🔴 2026-12-27 新一系 v5 方块家族 132 件（通用机件 v5k_* 35 + 各机专属特殊件 v5s_* 97；
        //    单态 / 朝向 / 连纹 / 朝向+连纹四种形态；无 BE / 无 ticker）。
        //    资源由 工具/gen_v5_blocks_assets.py 从预览设计真值（kit.py + parts.py）生成。
        ModV5Blocks.register(modBus);
        // 🔴 2026-12-26 气体机器第一批：深冷空分塔 / 合成氨塔中控台（2 方块 + 2 物品 +
        //    共用 BE 类型 gas_machine）。必须在 ModRecipes 之前（配方数据包加载按名
        //    反查物品），也在 ModBlockCapabilities 的 MOD 总线监听注册之前（方块已在）。
        ModGasMachines.register(modBus);
        // 🔴 2026-12-29 火力发电机组（thermal_power_unit）：中控台 / 燃烧室 / FE 输出端子
        //    + 独立 BE 类型 + 专用菜单（ThermalPowerBlockEntity 不共用 GasMachineBlockEntity）。
        //    必须在 ModBlockCapabilities 之前：流体口 provider 按方块注册时方块已在。
        ModThermalPower.register(modBus);
        // 🔴 2026-12-29 氢氧燃料电池发电机组（fuel_cell_plant）：中控台 + 独立 BE 类型 + 专用菜单
        //    （FuelCellPlantBlockEntity 不共用 GasMachineBlockEntity）。必须在 ModBlockCapabilities 之前：
        //    气体 / 流体 / FE 口 provider 按方块注册时方块已在。
        ModFuelCellPlant.register(modBus);
        // 🔴 2026-12-29 太阳能光伏电站（solar_pv_plant）：中控台 + 独立 BE 类型 + 专用菜单
        //    （SolarPvPlantBlockEntity 不共用其它 BE）。必须在 ModBlockCapabilities 之前：
        //    FE 口 provider 按方块注册时方块已在。
        ModSolarPvPlant.register(modBus);
        // 🔴 2026-12-29 储能电池七档（dry_battery … supercapacitor）：7 方块 + 7 方块物品
        //    + 1 个共用 BE 类型（unit_operations:battery）。自包含一支；材料链 / 配方 /
        //    研究节点留给后续波次（本波只保证创造栏可取出 + 放下即通 FE + 拆下带电）。
        //    FE 能力监听（BatteryCapabilities）在下面 mod 总线单独挂。
        ModBattery.register(modBus);
        // 🔴 2026-12-29 储能电池七档 Wave 2：材料链 19 物 + 5 电芯 + 锂辉石矿方块
        //    + 4 只新流体的桶（流体本体在 ModFluids，桶以 Supplier 被 .bucket(...) 懒引用）。
        //    必须在 ModRecipes 之前（配方数据包加载按名反查物品 / 流体）。
        ModBatteryMaterials.register(modBus);
        // 🔴 2026-12-29 高压 / 特高压电力连接器 + 两种导线（hv_connector / uhv_connector / hv_wire / uhv_wire）：
        //    2 方块 + 2 方块物品 + 2 导线物品 + 1 共用 BE 类型（四重对称 · 无 facing · 任意面可放）。
        //    必须在 ModRecipes 之前（配方数据包加载按名反查物品）。
        ModPowerConnectors.register(modBus);
        // 🔴 2026-11-26 流体 / 气体预留端口：2026-12-26 旧池 5 个专用口删除，
        //    只保留标准 machine_fluid_port / machine_gas_port 两件结构口。
        ModMachineReservedPorts.register(modBus);
        // 🔴 2026-11-23 30-B3 剩余：贵金属链 + 基岩-金复合体，6 件普通物品。
        //    anode_slime（铜电解副产）→ 贵金属精矿 → 铂/钯/铑/铱锭；
        //    6 味料 5×5 机械合成 → bedrock_gold_composite（终局材料）。
        //    不新增机器 / recipe 类型；氯气 / 氢气走现有气体管网。
        //    ⚠️ 必须排在自定义配方（ModRecipes）之前：配方数据包加载时按名反查物品。
        ModPreciousMetals.register(modBus);
        // 🔴 2026-11-23 30-C 低品位富集线：分选机（sorting_table，独立第 20 类机器）
        //    + stone_grit / 12 low_grade / tailings。自包含一支（方块 → 物品 → BE），
        //    不碰 19 站枚举 / 计数 / 端口表。⚠️ 必须排在 ModRecipes 之前。
        ModLowGrade.register(modBus);
        // 🔴 2026-11-22 30-A 第二段：钨 / 钛 / 钼深加工物 + 硼硅玻璃 +
        //    镍基高温合金，共 10 件普通物品。自包含一支，无方块 / 无 BE。
        //    ⚠️ 必须排在自定义配方（ModRecipes）之前：配方数据包加载时按名反查。
        ModAdvancedMaterials.register(modBus);
        // 🔴 2026-11-22 原版 / Create 既有矿提纯链：海绵铁 / 高纯铁锭 / 铁渣 /
        //    高纯铜锭 / 氧化锌 / 高纯锌锭，共 6 件普通物品。自包含一支，无方块 / 无 BE。
        //    ⚠️ 必须排在自定义配方（ModRecipes）之前：配方数据包加载时按名反查。
        ModPurifiedMaterials.register(modBus);
        // 🔴 老工法（craftmethod）纯物品迁移 —— 只搬物品，不搬机器 / 方块、不带配方。
        //    自包含一个 DeferredRegister，与现有物品 id 无重叠（冲突件已跳过）。
        // 🔴 2026-11-21 / 2026-11-26 芯片链 19 个固定中控台（machine_console_<station>）——
        //    自包含的一支：方块 → 方块物品 → BE 类型（顺序不能反，见 ModProcessStations）。
        ModProcessStations.register(modBus);
        // 🔴 气体管道族静态方块（2026-12-27 第 5 期起只剩气体阀门；分离器已退役）——
        //    自包含的一支。顺序：方块（静态块填 ModGasBlocks.ALL）→ 物品（读 ALL）。
        ModGasBlocks.register(modBus);
        ModGasItems.register(modBus);
        // 🔴 2026-10-03 新增：往复气泵（gas_pump）——带 BE + 手轮 BER 的另一支，
        //    自包含的三个注册器（方块 → BE 类型 → 方块物品，顺序不能反，见 ModGasPump）。
        ModGasPump.register(modBus);
        // 🔴 2026-10-03 新增：气体管道这一支（gas_pipe 管道本体）——
        //    自建 BE 类型 + 方块物品，
        //    自包含的三个注册器（方块 → BE 类型 → 方块物品，顺序不能反，见 ModGasPipe）。
        ModGasPipe.register(modBus);
        // 🔴 2026-12-27 第 2 期：智能气体管（gas_smart_pipe）—— 轴向输运件 + 过滤气种；
        //    自包含三个注册器（方块 → BE 类型 → 方块物品，顺序不能反，见 ModGasSmartPipe）。
        ModGasSmartPipe.register(modBus);
        // 🔴 2026-10-03 新增：储气罐（gas_tank，继承 Create FluidTankBlock）—— 白送
        //    「贴一起自动合并 / 容量累加 / 每格都暴露流体能力」；自建 BE 类型 + 方块物品 +
        //    覆盖 4000 mB/格；自包含的三个注册器（方块 → BE 类型 → 方块物品，顺序不能反）。
        ModGasTank.register(modBus);
        // 🔴 自定义配方类型 / 序列化器（电解精炼）—— 必须在数据包加载前完成注册，
        //    DeferredRegister 在 mod 构造期挂载，正好赶在 datapack 之前。
        // 🔴 2026-12-26 第二批：晶体管计算机（7 方块 + 2 物品 + 1 BE 类型）。
        //    必须在 ModRecipes 之前（配方数据包加载按名反查物品）。
        ModTransistorBlocks.register(modBus);
        // 🔴 2026-12-27：1980 年代小型机（7 方块 + 1 BE 类型；程序卡复用晶体管计算机的 2 张）。
        //    必须在 ModRecipes 之前（配方数据包加载按名反查物品）。
        ModMinicomputerBlocks.register(modBus);
        // 🔴 2026-12-28 计算设备新架构 v6：6 个单格机柜 + data_cable / transistor / maintenance_kit。
        //    必须在 ModRecipes 之前（配方数据包加载按名反查物品）。
        ModComputerBlocks.register(modBus);
        // 🔴 2026-12-28 木质研究桌（1 方块 + 方块物品 + BE）+ 前期生存 P1（青铜锭 / 5 工具 / 淘洗盘）。
        //    必须在 ModRecipes 之前（配方数据包加载按名反查物品）。
        ModResearchDesk.register(modBus);
        ModEarlyGame.register(modBus);
        // R2 六档金属装备：2 个新锭 + 5 档 × 9 件装备（青铜 4 甲在 ModEarlyGame）。
        // 必须在 ModRecipes 之前（配方数据包加载按名反查物品）。
        ModMetalGear.register(modBus);
        // 🔴 2026-12-28 终局材料与奇观 P1：6 件终局材料 + 5 只新液体的桶。
        //    必须在 ModRecipes 之前（配方数据包加载按名反查物品 / 流体）。
        ModEndgameItems.register(modBus);
        // 🔴 2026-12-30 弓弩 R6：23 件物品（5 复合弓 / 5 连弩 / 4 特殊箭 / 2 零件 / 7 中间件；箭镞坯已取消）
        //    + 1 个实体类型 unit_operations:special_arrow + 2 个数据组件（magazine / repeater_state）。
        //    内部先挂数据组件、再挂物品与实体；必须在 ModRecipes 之前
        //    （配方数据包加载按名反查物品；连弩默认组件也依赖组件类型已登记）。
        ModRangedGear.register(modBus);
        // 🔴 2026-12-31 发酵浸取罐（fermenter）独立一路：中控台 machine_console_fermenter + 专属 BE 类型
        //    unit_operations:fermenter_machine + 2 件中间体（wheat_protein / caffeine_extract）。
        //    必须在 ModRecipes 之前（配方数据包加载按名反查物品）。
        ModFermentMachines.register(modBus);
        ModFermentItems.register(modBus);
        // 🔴 2026-12-31 食物（10 种：基础 4 + 趣味 6）：独立 DeferredRegister，本品类不含药剂 / 中间体。
        //    必须在 ModRecipes 之前（配方数据包加载按名反查物品）。
        ModFoodItems.register(modBus);
        // 🔴 2026-12-31 药剂与药用中间体（9 FormulaDrinkItem + 水杨酸 / 海藻酸钠 2 中间体）：独立 DeferredRegister；
        //    止痛药属性修饰符与跨界清理事件由 ModFormulaItems 的 @EventBusSubscriber 自动挂载。
        //    必须在 ModRecipes 之前（配方数据包加载按名反查物品）。
        ModFormulaItems.register(modBus);
        ModRecipes.register(modBus);
        // 🔴 方块能力走 RegisterCapabilitiesEvent（mod 总线上的事件，不是 DeferredRegister）。
        modBus.addListener(ModBlockCapabilities::register);
        // 🔴 2026-12-29 储能电池 FE 能力：Capabilities.EnergyStorage.BLOCK → 7 块共用 BE
        //    类型（6 面同一 BatteryEnergyStorage，可充可放、满充满放 1:1 无损耗）。
        //    漏挂 = 连接器贴上去静默拿不到能力（见 BatteryCapabilities 类 javadoc）。
        modBus.addListener(BatteryCapabilities::register);
        // 🔴 2026-11-24：磁压机控制器的旧 FE 能力已删除 —— 外部只能从 machine_fe_port 进，
        //    物品只能从 item_input_port / item_output_port 进 / 出。全部集中在
        //    ModBlockCapabilities（上面的 ⑦/⑧ 两条）。
        // 🔴 2026-12-27：池终端本体的能力登记已删除（ModPoolBlockEntities 不再挂能力监听）——
        //    两台池子只从标准端口进出，端口 provider 在 ModBlockCapabilities 里反查控制器 BE。
        // 🔴 gas_pipe 的能力钩子（空；输运件不登记 GAS_HANDLER；旧 gas_port 已退役）。
        modBus.addListener(ModGasPipe::registerCapabilities);
        // 🔴 2026-12-27 第 2 期：智能气体管是输运件 ⇒ 能力钩子刻意留空（不交 GAS_HANDLER /
        //    不交 FluidHandler.BLOCK），挂监听只为与其余气体支同形。
        modBus.addListener(ModGasSmartPipe::registerCapabilities);
        // 🔴 储气罐的流体能力 —— 自建 BE，不登记 = 相邻 gas_pipe 静默不连（见 ModGasTank）。
        modBus.addListener(ModGasTank::registerCapabilities);
        // 🔴 2026-10-05 P7：气体阀门自建后的气体能力 —— 只登记<b>两个轴向面</b>
        //    （“阀门 = 一段可穿过的管”的几何落点），见 ModGasBlocks#registerCapabilities。
        //    漏登记 = 管道不与阀门连（静默；P1 拆掉 Create 判据之后阀门半残的收口就在这一条）。
        modBus.addListener(ModGasBlocks::registerCapabilities);
        // 🔴 2026-10-04：往复气泵（gas_pump）的两个管口能力 —— 只有模型上真做了插座的
        //    两面（authored 西进 / 东出）交能力，其余面 null；分派判据在纯类
        //    GasPumpPorts#portFor。漏登记 = 相邻 gas_pipe 静默不连、不长臂
        //    （用户实机报的「9 气体管道不会识别往复气泵」，见 ModGasPump）。
        modBus.addListener(ModGasPump::registerCapabilities);
        // 2026-12-28：气体收集室 gas_chamber 已弃用删除，其能力登记监听一并移除。
        // 🔴 2026-10-06（P8）：气瓶的<b>物品</b>流体能力（Capabilities.FluidHandler.ITEM）
        //    <b>整条撤掉、不再登记</b>（原 ModItemCapabilities 已删除）。理由 = 用户报障 #3
        //    「气瓶为啥归到分液池了」：Create 的 JEI ItemDrainCategory.consumeRecipes 会遍历
        //    JEI 里所有物品，凡带该能力且能 drain 出流体的就收进「分液」页（催化剂图标是
        //    create:item_drain）。撤掉之后气瓶不再出现在那一页。
        //    存取改走直接入口 GasBottleFluidHandler.of(ItemStack)。判据：工具/check_gas_isolation.py C10（注入即红）。
        // 🔴 2026-10-04 新增：基岩合金头盔的「集成护目镜」—— 戴上头盔 = 戴了 Create 的工程师护目镜。
        //    🔸 这是 Create 的<b>公开静态钩子</b> GogglesItem.addIsWearingPredicate(Predicate&lt;Player&gt;)，
        //    **不是 mixin、不改 Create**（已在 create-1.21.1-6.0.10 上用 javap 核过该签名：
        //    `public static synchronized void addIsWearingPredicate(java.util.function.Predicate)`）。
        //    判据本体在纯类 IntegratedGoggles（可离线自测），这里只做挂载。
        //    ⚠️ 注意事项（都与护目镜钩子的契约有关，逐条对应 IntegratedGoggles 类 javadoc 里的字节码结论）：
        //      · Create 的 IS_WEARING_PREDICATES 是「**只 add 不 remove**、取 anyMatch ⇒ 任一谓词为真即戴着」。
        //        谓词是**追加**进去的：与 Create 自带护目镜是**并列**关系，不是替换 —— 这是我们要的
        //        （戴 Create 护目镜或戴本头盔都给读数）。挂载时机是 mod 构造期，NeoForge 保证同一
        //        JVM 只跑一次构造器；若将来把它挪进会重复执行的方法，必须先自己防重。
        //      · 谓词拿到的是**玩家本人**（默认那条谓词也是自己取头槽的），
        //        所以头槽必须由我们**自己取**：`player.getItemBySlot(EquipmentSlot.HEAD)`。
        //      · 放在**最后**：谓词体要到「有人查护目镜」时才解析物品，不依赖 ModItems 的注册顺序；
        //        但仍与上面那批 mod-bus 监听器一样在构造期执行，早于任何玩家进服。
        // 🔴 2026-12-26 研究命令（/unitoperations research unlock|reset|status）——
        //    游戏总线事件（RegisterCommandsEvent），与上面的 mod 总线监听器分开挂。
        NeoForge.EVENT_BUS.addListener(ResearchCommands::register);
        // 🔴 2026-12-27 研究进度同步（服务器 → 客户端，只发位掩码 payload）：
        //    mod 总线登记 playToClient 编解码；游戏总线在登录 / 重生 / 换维度时补发全量进度。
        modBus.addListener(ResearchSync::register);
        // 🔴 2026-12-28 数据线链接表同步（服务器 → 客户端，仅本维；全局渲染青绿悬挂线用）
        modBus.addListener(ComputerWireSync::register);
        // 🔴 2026-12-29 高压 / 特高压导线链接表同步（服务器 → 客户端，仅本维；全局渲染导线用）
        modBus.addListener(PowerConnectorWireSync::register);
        NeoForge.EVENT_BUS.addListener(PowerConnectorWireSync::onPlayerLoggedIn);
        NeoForge.EVENT_BUS.addListener(PowerConnectorWireSync::onPlayerRespawn);
        NeoForge.EVENT_BUS.addListener(PowerConnectorWireSync::onPlayerChangedDimension);
        NeoForge.EVENT_BUS.addListener(ResearchSync::onPlayerLoggedIn);
        NeoForge.EVENT_BUS.addListener(ResearchSync::onPlayerRespawn);
        NeoForge.EVENT_BUS.addListener(ResearchSync::onPlayerChangedDimension);
        GogglesItem.addIsWearingPredicate(player -> IntegratedGoggles.grantsGoggles(
                EquipmentSlot.HEAD.getName(),
                player.getItemBySlot(EquipmentSlot.HEAD).is(ModItems.BEDROCK_ALLOY_HELMET.get())));
    }
}
