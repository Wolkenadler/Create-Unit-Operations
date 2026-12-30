/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ElectrolysisGasBalance;
import com.rog.unit_operations.block.StructureShapes;
import com.rog.unit_operations.fluid.GasBottleFluidHandler;
import com.rog.unit_operations.fluid.ModFluids;

import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.material.Fluid;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.SimpleFluidContent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.List;

/**
 * 创造栏。
 *
 * <p>🔴 标题走 <b>lang</b>（{@code itemGroup.unit_operations}），那是<b>可本地化</b>的一处 ——
 * 而 {@code neoforge.mods.toml} 的 {@code displayName} 不是。
 * 所以 mod 列表和创造栏可以各说各的。
 *
 * <p>🔸 图标用<b>合金锭</b> —— 它是"这个材料"最直接的形象，且与创造栏 16×16 同尺寸。
 *
 * <p>🔴 2026-11-23：原单开的「芯片制程」栏（{@code fab}）已<b>并入主栏</b>。
 * 当初单开是因为主栏 100+ 件再加 ~60 件会撑三屏；用户实机后要求只留一个页签，
 * 因此合并成<b>唯一一个</b>「机械动力：工法」页。合并策略：
 * <ul>
 *   <li>主栏原有条目<b>原样</b>接受 —— 同一 item 的多个组件变体（{@code filledBottleEntries()}
 *       的九只装满气的气瓶）<b>全部保留</b>；</li>
 *   <li>原 FAB 页内容追加在主栏末尾，用 {@link DedupOutput} 跳过「主栏已经出现过的
 *       Item」，避免同一物品出现两次；FAB 内部若出现同一 item 的不同组件变体，
 *       按 {@code ItemStack} 组件区分、各留一条。</li>
 * </ul>
 * {@code itemGroup.unit_operations.fab} 的 lang 键保留（已不再使用，删了也只影响旧版本）。
 */
public final class ModCreativeTabs {

    private ModCreativeTabs() {
    }

    public static final DeferredRegister<CreativeModeTab> TABS =
            DeferredRegister.create(Registries.CREATIVE_MODE_TAB, UnitOperations.MODID);

    /**
     * <b>光刻机的 12 个专用结构件</b>（2026-11-26 从主栏迁到「工法：机器构造」）。
     *
     * <p>顺序 = {@link StructureShapes#IDS} 的 1..12：
     * casing / plinth / frame_post / frame_beam / wafer_stage / lens_barrel /
     * control_panel / reticle_stage / source_chamber / viewport / vent_panel / fe_port。
     * （2026-12-28：气体收集室 {@code gas_chamber} 已弃用删除；结构件只剩光刻机 12 件。）
     *
     * <p>🔴 只迁创造栏，不动蓝图与运行时：{@code LithographyLayout} 仍按这些 id 判定。
     */
    private static final String[] LITHOGRAPHY_PARTS = {
            "casing", "plinth", "frame_post", "frame_beam", "wafer_stage",
            "lens_barrel", "control_panel", "reticle_stage", "source_chamber",
            "viewport", "vent_panel", "fe_port",
    };

    /** @return 这件结构件是不是光刻机 12 件之一（主栏据此跳过，构造页据此收录）。 */
    private static boolean isLithographyPart(String id) {
        for (String part : LITHOGRAPHY_PARTS) {
            if (part.equals(id)) {
                return true;
            }
        }
        return false;
    }

    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> MAIN =
            TABS.register("main", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.unit_operations"))
                    .icon(() -> new ItemStack(ModItems.BEDROCK_ALLOY_INGOT.get()))
                    .displayItems((params, rawOut) -> {
                        // 🔴 合并包装器：主栏正文原样接受并记录 Item；
                        //    out.beginAppend() 之后 = 原 FAB 页内容，跳过已见 Item。
                        DedupOutput out = new DedupOutput(rawOut);
                        out.accept(ModItems.BEDROCK_ALLOY_INGOT.get());
                        out.accept(ModBlocks.BEDROCK_ALLOY_BLOCK_ITEM.get());
                        out.accept(ModItems.BEDROCK_ALLOY_HELMET.get());
                        out.accept(ModItems.BEDROCK_ALLOY_CHESTPLATE.get());
                        out.accept(ModItems.BEDROCK_ALLOY_LEGGINGS.get());
                        out.accept(ModItems.BEDROCK_ALLOY_BOOTS.get());
                        out.accept(ModItems.BEDROCK_ALLOY_SWORD.get());
                        out.accept(ModItems.BEDROCK_ALLOY_PICKAXE.get());
                        out.accept(ModItems.BEDROCK_ALLOY_AXE.get());
                        out.accept(ModItems.BEDROCK_ALLOY_SHOVEL.get());
                        out.accept(ModItems.BEDROCK_ALLOY_HOE.get());
                        // ── 刀具（五把）────────────────────────────────────
                        out.accept(ModItems.DRILL_BIT.get());
                        out.accept(ModItems.MILLING_CUTTER.get());
                        out.accept(ModItems.BENDING_DIE.get());
                        out.accept(ModItems.GRINDING_WHEEL.get());
                        out.accept(ModItems.TURNING_TOOL.get());
                        out.accept(ModItems.TAP.get());           // 补迁的第 6 把刀（2026-10-03）
                        // ── 机床零件（8 件）＋ 耗材 ────────────────────────
                        for (var part : ModItems.MACHINE_PARTS) {
                            out.accept(part.get());
                        }
                        out.accept(ModItems.COOLANT_BUCKET.get());
                        // 电解液桶（2026-10-03）—— 没它灌不进电解液，电解池就测不了。
                        out.accept(ModItems.COPPER_SULFATE_BUCKET.get());
                        // 氯碱工业线的桶（2026-10-03）—— 只有氯化钠溶液（进料）有桶；
                        // 🔸 气体不做桶：氯气 / 氢气那两个桶已整条撤除。
                        out.accept(ModItems.SODIUM_CHLORIDE_SOLUTION_BUCKET.get());
                        // 氢氧化钠溶液桶（2026-10-03 氯碱线）—— 电解食盐水的溶液产物，有桶。
                        out.accept(ModItems.SODIUM_HYDROXIDE_SOLUTION_BUCKET.get());
                        // 30-A 化学桥（2026-11-22）：硫酸 / 氢氟酸 / 磷酸 三种酸桶。
                        out.accept(ModItems.SULFURIC_ACID_BUCKET.get());
                        out.accept(ModItems.HYDROFLUORIC_ACID_BUCKET.get());
                        out.accept(ModItems.PHOSPHORIC_ACID_BUCKET.get());
                        // 2026-12-26 气体线第二批：硝酸桶（液体酸，照既有酸桶进主栏）。
                        out.accept(ModItems.NITRIC_ACID_BUCKET.get());
                        // 气瓶（2026-10-03）—— 「气体的桶」的便携物品形态。
                        out.accept(ModItems.GAS_BOTTLE.get());
                        // 🔴 装了气的气瓶（2026-10-04 用户：「创造物品栏我就想拿到对应的
                        //    不同气瓶」）—— 每个气种一条，省得测试前还要先灌一遍。
                        //    混合气给<b>两条真实配比</b>（氯碱 1:1 / 电解水 2:1）。
                        //    🔴 配比不在这里写死：走电解产气的唯一真值点
                        //       ElectrolysisGasBalance.compositionOf(...)（见下面的 helper）。
                        for (ItemStack filled : filledBottleEntries()) {
                            out.accept(filled);
                        }
                        // ── 池子这一支（2026-10-03）──────────────────────
                        out.accept(ModPoolItems.COPPER_ANODE.get());
                        out.accept(ModPoolItems.GRAPHITE_ELECTRODE.get());
                        // 电解精炼这一轮补的四件（2026-10-03）—— 铜种板 / 电解铜 /
                        // 残极 / 阳极泥。加进来才「拿得到」。
                        out.accept(ModPoolItems.COPPER_CATHODE.get());
                        out.accept(ModPoolItems.ELECTROLYTIC_COPPER.get());
                        out.accept(ModPoolItems.SPENT_ANODE.get());
                        out.accept(ModPoolItems.ANODE_SLIME.get());
                        // ── 工法手册（2026-10-03）────────────────────────────
                        // 教程书。本轮只在创造栏给 —— 合成配方未定（见交付报告"怎么获得"）。
                        out.accept(ModItems.MANUAL.get());
                        // ── 前期生存 P1（2026-12-28）：青铜锭 / 5 件青铜工具 / 淘洗盘 ──
                        for (var item : ModEarlyGame.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // ── 终局材料与奇观 P1（2026-12-28）：6 件终局材料 + 5 只新液体的桶 ──
                        for (var item : ModEndgameItems.ALL) {
                            out.accept(item.get());
                        }
                        // ── 储能电池七档 Wave 2（2026-12-29）：材料 19 + 电芯 5 + 4 只桶 ──
                        //    （锂辉石矿方块在地质构造页，不在这里重复。）
                        for (var item : ModBatteryMaterials.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // ── 气瓶的方块形态（2026-10-03）────────────────────────
                        // 🔴 2026-12-27 第 5 期：方块气瓶 gas_bottle_block 已退役，气瓶只剩
                        //    物品形态（上面那条 gas_bottle）。
                        // ── 光刻制程物品族（2026-10-03）────────────────────────
                        // 4 掩模版（循环件）+ 4 已曝光晶圆（曝光产物）+ 涂胶晶圆（输入）。
                        // 循环取 RETICLES / EXPOSED_WAFERS：逐档 accept 是抄 8 遍，
                        // 漏一件就是「某一档拿不到」。顺序 = LithographyProcess 档位。
                        for (var reticle : ModLithoItems.RETICLES) {
                            out.accept(reticle.get());
                        }
                        for (var wafer : ModLithoItems.EXPOSED_WAFERS) {
                            out.accept(wafer.get());
                        }
                        out.accept(ModLithoItems.COATED_WAFER.get());
                        // ── 上游三件（2026-11-21）：硅锭 → 硅片 → 涂胶 ─────────
                        out.accept(ModLithoItems.SILICON_INGOT.get());
                        out.accept(ModLithoItems.SILICON_WAFER.get());
                        out.accept(ModLithoItems.PHOTORESIST.get());
                        out.accept(ModLithoItems.MASK_BLANK.get());
                        // 后道封装组件（新链自己的部件）
                        out.accept(ModLithoItems.LEAD_FRAME.get());
                        out.accept(ModLithoItems.BOND_WIRE.get());
                        out.accept(ModLithoItems.DIE_ATTACH.get());
                        // ── 芯片链（2026-11-21）────────────────────────────────
                        // 显影晶圆 / 刻蚀晶圆 / 芯片，各四档；顺序 = LithographyProcess 档位。
                        for (var wafer : ModLithoItems.DEVELOPED_WAFERS) {
                            out.accept(wafer.get());
                        }
                        for (var wafer : ModLithoItems.ETCHED_WAFERS) {
                            out.accept(wafer.get());
                        }
                        for (var chip : ModLithoItems.CHIPS) {
                            out.accept(chip.get());
                        }
                        // 2026-11-26：19 个旧工位控制器已由「中控台」替代；
                        // 旧方块保留注册（旧存档），但不再进创造栏。
                        // ── 稀土 3a 务实版：消耗品 / 桶（2026-11-23）──────────────
                        // 退役的 1×1×2 压滤机不再进创造栏；现役压滤头 filter_press_head
                        // 已于 2026-12-28 整块移除（压滤改走板框压滤机 filter_press 正式多方块）。
                        // 顺序 = 玩家搭建顺序：滤布 → 滤饼 → 浸出液桶 → 滤液桶 → 净化液桶。
                        out.accept(ModRareEarthItems.FILTER_CLOTH_ITEM.get());
                        out.accept(ModRareEarthItems.FILTER_CAKE_ITEM.get());
                        // 2026-11-23 真实两级 SX：PCl3 前驱体 + 负载萃取剂中间相。
                        out.accept(ModRareEarthItems.PHOSPHORUS_TRICHLORIDE_ITEM.get());
                        out.accept(ModRareEarthItems.LOADED_EXTRACTANT_ITEM.get());
                        out.accept(ModRareEarthItems.LOADED_EXTRACTANT_PHOSPHOR_ITEM.get());
                        out.accept(ModItems.RARE_EARTH_LEACHATE_BUCKET.get());
                        out.accept(ModItems.RARE_EARTH_FILTRATE_BUCKET.get());
                        out.accept(ModItems.RARE_EARTH_PURIFIED_BUCKET.get());
                        // 3c-1：熔盐电解液桶（现有电解池的 Nd 电解液）。
                        out.accept(ModItems.MOLTEN_SALT_BUCKET.get());

                        // ══ 原「芯片制程」FAB 栏已于 2026-11-23 并入主栏 ══════════
                        //    以下条目 = 原 FAB 页内容，顺序不变。out.beginAppend()
                        //    打开去重模式：主栏已经出现过的 Item 会在这里被跳过
                        //    （如 4 个工位、硅锭/硅片等两栏都有的物品），因此同一
                        //    物品不会出现两次；主栏气瓶的多组件变体在 append 之前
                        //    接受，全部保留。
                        out.beginAppend();
                        // 🔴 2026-11-26：天然矿 / 岩石方块已迁到「工法：地质构造」页。
                        //    主栏只保留加工产物，不再重复放 12 O1 矿 + 2 稀土矿 +
                        //    R1 五岩 + 碳酸岩（见 ModCreativeTabs.GEOLOGY）。
                        //    O1 加工产物从下面 PRODUCT_ITEMS 开始。
                        // 🔸 2026-11-23 稀土 3a-2：9 件化学链产物（粗矿 → 精矿 →
                        //    氢氧化物 / 硫酸盐 → 氧化物 / 荧光粉）。
                        //    紧跟稀土矿方块，形成「稀土矿 → 稀土链产物」一组。
                        for (var item : ModRareEarthItems.PRODUCT_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔸 2026-11-22 O1 第二阶段：29 件矿石加工产物
                        //    （粗矿 / 粒 / 锭 / 粉 / 精矿）。紧跟矿方块：
                        //    O1 方块 → O1 产物 → R1 方块/产物 → 芯片链。
                        for (var item : ModOres.PRODUCT_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔸 2026-11-23 30-B2 精制矿 / 倍矿层：12 件精制矿。
                        //    紧接 O1 的 29 件产物（矿方块 → O1 产物 → 精制矿
                        //    → 深加工物 → 提纯物 → 岩石 → 芯片链）。
                        for (var item : ModRefinedOres.PRODUCT_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔸 2026-11-23 倍矿路线 A：5 件熔炼渣 + 1 件浸出残渣。
                        //    紧接精制矿，形成「精制矿 → 熔炼 → 渣 → 尾矿」一组。
                        for (var item : ModSmeltSlags.PRODUCT_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔸 2026-11-23 30-C 低品位富集线：石屑 → 12 低品位矿 → 尾矿
                        //    + 分选摇床（独立第 20 类机器）。紧跟精制矿之后，
                        //    形成「矿 → 精制矿 → 低品位富集」一组。
                        for (var item : ModLowGrade.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔸 2026-11-22 30-A 第二段：难熔金属 / 硼硅玻璃 /
                        //    镍基高温合金 10 件深加工物。紧接 O1 加工产物：
                        //    矿方块 → O1 产物 → 深加工物 → R1 岩石/产物 → 芯片链。
                        for (var item : ModAdvancedMaterials.PRODUCT_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔸 2026-11-23 30-B3 剩余：贵金属链 + 基岩-金复合体 6 件。
                        //    紧接 30-A 深加工物：阳极泥 → 贵金属精矿 → 铂/钯/铑/铱
                        //    → 终局复合体。不新增机器 / 配方类型。
                        for (var item : ModPreciousMetals.PRODUCT_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔸 2026-11-22 原版 / Create 既有矿提纯链：6 件产物
                        //    （海绵铁 / 高纯铁锭 / 铁渣 / 高纯铜锭 / 氧化锌 / 高纯锌锭）。
                        //    紧接 30-A 深加工物之后：矿方块 → O1 产物 → 深加工物
                        //    → 提纯物 → R1 岩石/产物 → 芯片链。
                        for (var item : ModPurifiedMaterials.PRODUCT_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔸 2026-11-22 R1 岩石底座：5 件加工产物留在主栏；
                        //    5 种天然岩石方块 + 碳酸岩已迁到「工法：地质构造」页。
                        for (var item : ModRocks.PRODUCT_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔸 2026-11-23 30-C 工业岩石：铅玻璃 / 硼硅玻璃块 / 耐酸砖 /
                        //    铸石 / 滑石 5 个方块 + 滑石粉 / 玄武岩纤维 2 件加工物。
                        //    紧跟天然岩石（加工件 → 芯片链），不占 19 站顺序。
                        for (var item : ModIndustrialRocks.BLOCK_ITEMS) {
                            out.accept(item.get());
                        }
                        for (var item : ModIndustrialRocks.ITEM_ITEMS) {
                            out.accept(item.get());
                        }
                        // 顺序 = FabProcess 的声明顺序（= 施工图 §二 的顺序）。
                        for (var item : ModFabItems.ALL) {
                            out.accept(item.get());
                        }
                        // 30-A 化学桥（2026-11-22）：HF / 磷酸副产石膏、硼酸。
                        out.accept(ModItems.GYPSUM.get());
                        out.accept(ModItems.BORIC_ACID.get());
                        // 19 个旧工位控制器不再进主栏（由中控台替代）。
                    })
                    .build());

    /**
     * <b>2026-11-26 新创造页「工法：机器构造」</b> —— 通用件的独立入口。
     *
     * <p>口径（用户 2026-11-26）：36 个通用形状 + 23 个核心 + 光刻机 12 个专用结构件
     * + 4 个端口 + 7 个预留口。控制器仍在主栏（它们是各台机器的方块，不是通用件）。
     *
     * <p>🔴 2026-12-25 第四代取代：用户拍板「旧 23 核心全部抛弃、方块不再使用，统一多方块」，
     * 旧 36 通用形状也被第四代「B · 1970s 搪瓷」取代 ⇒ 本页改为收录
     * {@link ModV4Blocks#ALL_ITEMS} 的 39 个 v4 通用件；旧核心 / 旧形状不再进创造栏
     * （Java 注册与资源保留，旧自测 / 配方引用不断链）。
     *
     * <p>🔴 2026-11-26：光刻机 12 件从主栏<b>迁移</b>到这里（主栏跳过它们）；
     * 蓝图与运行时都不动，{@code LithographyLayout} 仍按这些 id 判定。
     * 同一物品仍可能出现在两页（构造页与主栏各自独立），但光刻机 12 件现在只在这一页。
     *
     * <p>标题走 lang：{@code itemGroup.unit_operations.machine_construction}
     * （zh {@code 工法：机器构造} / en {@code Create: Unit Operations: Machine Construction}）。
     */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> MACHINE_CONSTRUCTION =
            TABS.register("machine_construction", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.unit_operations.machine_construction"))
                    .icon(() -> new ItemStack(ModV4Blocks.item("v4_plinth").get()))
                    .displayItems((params, out) -> {
                        // 🔴 2026-12-26 第四代：旧基座 machine_plinth（v3 通用件 pilot）已由
                        //    v4_plinth 取代 ⇒ 不再进创造栏（Java 注册 / 物品 / 旧存档保留）。
                        // 2026-11-26：23 台机器各一个固定中控台（一台一个 id / item）。
                        // 19 个 ProcessStation 在 ModProcessStations；其余 4 台在 ModMachineConsoles。
                        // 🔴 2026-12-25 第四代：两台池子的入口改为池体本身（见下方 ModPoolItems），
                        //    旧池中控台 machine_console_chemistry_pool / _electrolysis_pool
                        //    不再参与任何 spec ⇒ 不进创造页（注册保留）。
                        for (var item : ModProcessStations.ALL_CONSOLE_ITEMS) {
                            out.accept(item.get());
                        }
                        for (var item : ModMachineConsoles.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔴 2026-12-26 气体机器第一批：深冷空分塔 / 合成氨塔中控台。
                        for (var item : ModGasMachines.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔴 2026-12-29 火力发电机组：中控台 + 燃烧室 + FE 输出端子。
                        for (var item : ModThermalPower.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔴 2026-12-29 氢氧燃料电池发电机组：中控台（machine_console_fuel_cell_plant）。
                        for (var item : ModFuelCellPlant.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔴 2026-12-29 太阳能光伏电站：中控台（machine_console_solar_pv_plant）。
                        for (var item : ModSolarPvPlant.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔴 2026-12-29 储能电池七档（T0 干电池 → T6 超级电容）：
                        //    本波无配方，先进「机器构造」页保证创造模式可取出。
                        for (var item : ModBattery.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔴 2026-12-29 高压 / 特高压电力连接器 + 两种导线（hv_connector / uhv_connector / hv_wire / uhv_wire）。
                        for (var item : ModPowerConnectors.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // ── 机器类方块（2026-11-26 从主栏迁入）────────────────
                        // 2026-12-28 机床 / 车床重置：旧 machine_tool / lathe 方块退役，
                        // 新中控台 machine_console_lathe / machine_console_machine_tool
                        // 已在上面 ModGasMachines.ALL_ITEMS 循环里收录。
                        // 2026-12-26 第四代池子终端 = spec 的 CONTROLLER 格（入口 / 流体容器）；
                        // 旧池方块 chemistry_pool / electrolysis_pool 已退役、不进创造栏（注册保留）。
                        out.accept(ModPoolItems.CHEMISTRY_POOL_TERMINAL_ITEM.get());
                        out.accept(ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM.get());
                        // 旧分选机 / 磁压机控制器不在创造栏（由中控台替代）。
                        for (var item : ModGasItems.ALL) {
                            out.accept(item.get());
                        }
                        out.accept(ModGasPump.GAS_PUMP_ITEM.get());
                        out.accept(ModGasPipe.GAS_PIPE_ITEM.get());
                        // 🔴 2026-12-27 第 2 期：智能气体管（带过滤气种的直管）紧挨普通管道。
                        out.accept(ModGasSmartPipe.GAS_SMART_PIPE_ITEM.get());
                        out.accept(ModGasTank.GAS_TANK_ITEM.get());
                        // 2026-12-28：气体收集室 gas_chamber 已弃用删除；结构件只剩
                        // 光刻机 12 件（在下面单独收录），这里不重复收录。
                        for (int i = 0; i < ModStructureItems.ALL.size(); i++) {
                            if (isLithographyPart(StructureShapes.IDS[i])) {
                                continue;
                            }
                            out.accept(ModStructureItems.ALL.get(i).get());
                        }
                        // 🔴 2026-12-25 第四代「B · 1970s 搪瓷」39 个通用件方块
                        //    （按 ModV4Blocks.IDS 顺序：结构件/饰面变体 + 8 功能头 + 三窗 + 功能件）。
                        //    用户拍板：旧 23 核心全部抛弃、方块不再使用，统一多方块；
                        //    旧 36 通用形状也被第四代取代。两者的 Java 注册保留不动
                        //    （避免破坏旧引用 / 自测 / 配方），只是不再进创造栏。
                        for (var item : ModV4Blocks.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔴 2026-12-27 新一系 v5 方块家族 132 件（按 ModV5Blocks.IDS 顺序：
                        //    通用机件 v5k_* 35 块 + 各机专属特殊件 v5s_* 97 块）。
                        for (var item : ModV5Blocks.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // 旧 23 台机器的核心方块（B 核心）：2026-12-26 已整体删除。
                        // for (var item : ModMachineCores.ALL_ITEMS) { out.accept(item.get()); }
                        // 旧 36 件通用形状 g01..g36：2026-12-26 已整体删除。
                        // for (var item : ModMachineShapes.ALL_ITEMS) { out.accept(item.get()); }
                        // 光刻机 12 个专用结构件（2026-11-26 从主栏迁入；蓝图/运行时不动）。
                        for (String id : LITHOGRAPHY_PARTS) {
                            out.accept(ModStructureItems.ALL.get(StructureShapes.indexOf(id)).get());
                        }
                        // 现有 4 个通用端口：物品进 → 物品出 → FE → 应力（玩家搭建顺序）。
                        out.accept(ModMachinePorts.ITEM_IN_ITEM.get());
                        out.accept(ModMachinePorts.ITEM_OUT_ITEM.get());
                        out.accept(ModMachinePorts.FE_ITEM.get());
                        out.accept(ModMachinePorts.STRESS_ITEM.get());
                        // 拓展接口（port_extender，2026-12-26）：紧跟标准端口区，
                        // 能力转发件（贴在端口朝外面外侧，四类能力转给宿主）。
                        out.accept(ModPortExtender.ITEM.get());
                        // 7 个流体 / 气体预留结构口（2026-11-26；暂无能力）。
                        // 🔴 2026-12-25 第四代：5 个旧池专用口不再参与任何 spec ⇒ 不进创造页；
                        //    保留标准 machine_fluid_port / machine_gas_port（v4 两池与炉系正在用）。
                        for (var item : ModMachineReservedPorts.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                    })
                    .build());

    /**
     * <b>2026-11-26 新创造页「工法：地质构造」</b> —— 天然岩石 / 矿石的独立入口。
     *
     * <p>收录：
     * <ul>
     *   <li>R1 五岩：石英岩 / 高岭土 / 石墨片岩 / 岩盐 / 铝土矿；</li>
     *   <li>O1 十二矿：锡石 / 方铅矿 / 萤石 / 硫铁矿 / 硼砂 / 磷灰石 / 镍 / 钨 /
     *       钛 / 锰 / 钴 / 辉钼；</li>
     *   <li>稀土两矿：独居石 / 氟碳铈矿；</li>
     *   <li>碳酸岩。</li>
     * </ul>
     * 工业岩石（铅玻璃 / 硼硅玻璃块 / 耐酸砖 / 铸石 / 滑石）是加工建材，不进本页。
     *
     * <p>标题走 lang：{@code itemGroup.unit_operations.geology}
     * （zh {@code 工法：地质构造} / en {@code Create: Unit Operations: Geological Structures}）。
     * 图标 = 石英岩（2026-11-26 用户定）。
     */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> GEOLOGY =
            TABS.register("geology", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.unit_operations.geology"))
                    // 2026-11-26 用户定：地质构造页图标用石英岩。
                    .icon(() -> new ItemStack(ModRocks.ROCK_ITEMS.get("quartzite").get()))
                    .displayItems((params, out) -> {
                        // 天然岩石（5）→ 矿石（12）→ 稀土（2）→ 碳酸岩（1）。
                        for (var item : ModRocks.BLOCK_ITEMS) {
                            out.accept(item.get());
                        }
                        for (var item : ModOres.BLOCK_ITEMS) {
                            out.accept(item.get());
                        }
                        for (var item : ModRareEarthOres.BLOCK_ITEMS) {
                            out.accept(item.get());
                        }
                        out.accept(ModCarbonatite.ITEM.get());
                        // 2026-12-29 储能电池七档：新锂矿锂辉石（同既有矿脉矿，进地质构造页）。
                        out.accept(ModBatteryMaterials.SPODUMENE_ITEM.get());
                    })
                    .build());

    /**
     * <b>2026-12-26 新创造页「工法：计算设备」</b> —— 晶体管计算机（第二批）的独立入口。
     *
     * <p>收录：7 个新方块（终端控制器 + CPU 柜 / 存储柜 / 磁带机 / 电源柜 / 读卡机 /
     * 冷却风扇）+ 2 张程序卡（空白打孔卡 / 废打孔卡）。终端台体里的
     * {@code v4_cabinet} / {@code v4_screen} 与三个标准端口仍在「机器构造」页（它们是
     * 第四代通用件，不重复进本页）。1980 年代小型机后续更新时同进本页。
     *
     * <p>标题走 lang：{@code itemGroup.unit_operations.computing}
     * （zh {@code 工法：计算设备} / en {@code Create: Unit Operations: Computing Equipment}）。
     * 图标 = 晶体管计算机终端。
     */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> COMPUTING =
            TABS.register("computing", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.unit_operations.computing"))
                    .icon(() -> new ItemStack(ModTransistorBlocks.TERMINAL.get()))
                    .displayItems((params, out) -> {
                        // 2026-12-28：木质研究桌（前期单方块研究入口）放计算设备页最前。
                        out.accept(ModResearchDesk.RESEARCH_DESK_ITEM.get());
                        // 顺序 = 搭建顺序：终端控制器 → 6 种机柜模块 → 两张程序卡。
                        for (var item : ModTransistorBlocks.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔴 2026-12-27：1980 年代小型机（终端控制器 + 6 种模块）同进本页。
                        for (var item : ModMinicomputerBlocks.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                        // 🔴 2026-12-28 计算设备新架构 v6：6 个单格机柜 + 数据线 / 晶体管 / 保养套件。
                        for (var item : ModComputerBlocks.ALL_ITEMS) {
                            out.accept(item.get());
                        }
                    })
                    .build());

    /**
     * <b>合并主栏 + 原 FAB 栏的去重包装器</b>（2026-11-23）。
     *
     * <h2>🔴 两条不同的去重规则</h2>
     * <ul>
     *   <li><b>主栏正文</b>（{@code beginAppend()} 之前）：<b>原样接受</b>，
     *       只把 Item 记进 {@code mainItems}。这里<b>不</b>按 Item 去重 ——
     *       {@link #filledBottleEntries()} 的二十只气瓶是同一个 {@code gas_bottle}
     *       的不同数据组件变体，必须全部保留。</li>
     *   <li><b>原 FAB 追加段</b>（{@code beginAppend()} 之后）：跳过
     *       {@code mainItems} 里已出现过的 Item（主栏已有芯片/工位/硅片等），
     *       因此同一物品不会出现两次；同一 Item 的不同组件变体用
     *       {@link ItemStack#isSameItemSameComponents(ItemStack, ItemStack)}
     *       区分，各留一条。</li>
     * </ul>
     *
     * <p>为什么不用「主栏也按 Item 去重」：那会把二十只气瓶压成一只，正好丢掉
     * 用户 2026-10-04 明确要的「创造栏直接拿到不同气瓶」。
     */
    private static final class DedupOutput implements CreativeModeTab.Output {

        private final CreativeModeTab.Output delegate;
        private final java.util.Set<Item> mainItems = new java.util.HashSet<>();
        private final java.util.List<ItemStack> appended = new java.util.ArrayList<>();
        private boolean appendMode;

        DedupOutput(CreativeModeTab.Output delegate) {
            this.delegate = delegate;
        }

        /** 打开追加段：之后的条目都走「跳过主栏已见 Item」的去重。 */
        void beginAppend() {
            this.appendMode = true;
        }

        @Override
        public void accept(ItemStack stack, CreativeModeTab.TabVisibility visibility) {
            if (!appendMode) {
                mainItems.add(stack.getItem());
                delegate.accept(stack, visibility);
                return;
            }
            if (mainItems.contains(stack.getItem())) {
                return;
            }
            for (ItemStack seen : appended) {
                if (ItemStack.isSameItemSameComponents(seen, stack)) {
                    return;
                }
            }
            appended.add(stack.copy());
            delegate.accept(stack, visibility);
        }

        @Override
        public void accept(ItemStack stack) {
            accept(stack, CreativeModeTab.TabVisibility.PARENT_AND_SEARCH_TABS);
        }
    }

    // ── 创造栏的「装了气的气瓶」条目（2026-10-04 用户要求）──────────────────

    /**
     * <b>二十个装了气的气瓶</b>（18 个纯气 + 两个真实配比的混合气），按顺序：
     * 氯气 / 氢气 / 氧气 / 氮气 / 氩气 / 二氧化碳 / 氨 / 二氧化硫 / 三氧化硫 /
     * CO / 水蒸气 / NO / NO₂ / HCl / 三氯氢硅 / 硅烷 / 臭氧 / 硫化氢 /
     * 混合气（氯碱 1:1）/ 混合气（电解水 2:1）。
     * <p>🔸 2026-12-26 气体线第一批：补氮 / 氩 / 二氧化碳 / 氨四个纯气瓶
     * （空分线 / 合成氨线的气体在创造栏里能直接拿来测试；玩家自己灌的与这四瓶
     * 数据上完全等价 —— 同一个 {@code gas_bottle} + {@code FLUID_CONTENT} 组件）。
     *
     * <h2>🔴 为什么混合气的配比不写死在这里</h2>
     * 配比的<b>唯一真值点</b>是两条电解产气配方 JSON 的产量字段
     * （{@code anode_gas_amount} / {@code cathode_gas_amount}），经
     * {@link ElectrolysisGasBalance#compositionOf(Fluid, int, Fluid, int)} 归一成千分比。
     * 这里只是<b>创造栏演示用的两只测试瓶</b>（无 Level / RecipeManager 可查），
     * 给的两组产量与盘上配方逐字一致（自测第 62 组⑪守这条）：
     * <pre>
     * chlor_alkali.json   : anode=chlorine 500 mB, cathode=hydrogen 500 mB
     * electrolysis_water  : anode=oxygen   250 mB, cathode=hydrogen 500 mB
     * </pre>
     *
     * <h2>🔴 组件怎么挂（都是现成 API，不自己造）</h2>
     * 内容落在 {@link ModDataComponents#FLUID_CONTENT}（{@code SimpleFluidContent}）——
     * 与 {@link com.rog.unit_operations.fluid.GasBottleFluidHandler} 读的<b>同一个键</b>；
     * 混合气的成分表走 {@link ModFluids#withComposition(FluidStack, ModFluids.GasComposition)}。
     * ⇒ 创造栏里拿到的瓶子与「玩家自己灌满的」在数据上<b>完全等价</b>（不是另一种物品）。
     *
     * @return 二十个带气的气瓶栈（18 纯气 = 7 + SO₂/SO₃ + 第二批 9，另加 2 混合气；新造的，互不共享实例）
     */
    private static List<ItemStack> filledBottleEntries() {
        return List.of(
                gasBottle(ModFluids.CHLORINE.get()),
                gasBottle(ModFluids.HYDROGEN.get()),
                gasBottle(ModFluids.OXYGEN.get()),
                // 2026-12-26 气体线第一批：空气配比三气 + 氨。
                gasBottle(ModFluids.NITROGEN.get()),
                gasBottle(ModFluids.ARGON.get()),
                gasBottle(ModFluids.CARBON_DIOXIDE.get()),
                gasBottle(ModFluids.AMMONIA.get()),
                // 2026-12-27 补：SO₂ / SO₃ 纯气瓶（早已进分离器档位与气体管网，创造栏漏了）。
                gasBottle(ModFluids.SULFUR_DIOXIDE.get()),
                gasBottle(ModFluids.SULFUR_TRIOXIDE.get()),
                // 2026-12-26 气体线第二批：9 种新气体纯气瓶（CO / 水蒸气 / NO / NO₂ /
                // HCl / 三氯氢硅 / 硅烷 / 臭氧 / 硫化氢）—— 方便测试（硝酸是液体，走桶）。
                gasBottle(ModFluids.CARBON_MONOXIDE.get()),
                gasBottle(ModFluids.STEAM.get()),
                gasBottle(ModFluids.NITRIC_OXIDE.get()),
                gasBottle(ModFluids.NITROGEN_DIOXIDE.get()),
                gasBottle(ModFluids.HYDROGEN_CHLORIDE.get()),
                gasBottle(ModFluids.TRICHLOROSILANE.get()),
                gasBottle(ModFluids.SILANE.get()),
                gasBottle(ModFluids.OZONE.get()),
                gasBottle(ModFluids.HYDROGEN_SULFIDE.get()),
                // 氯碱：阳极氯气 500 mB + 阴极氢气 500 mB ⇒ 1:1
                mixedGasBottle(ModFluids.CHLORINE.get(), 500, ModFluids.HYDROGEN.get(), 500),
                // 电解水：阳极氧气 250 mB + 阴极氢气 500 mB ⇒ H₂ 是 O₂ 的两倍
                mixedGasBottle(ModFluids.OXYGEN.get(), 250, ModFluids.HYDROGEN.get(), 500));
    }

    /** 造一只「装满了某一种纯气」的气瓶（1000 mB，容量取物品形态的权威常量）。 */
    private static ItemStack gasBottle(Fluid gas) {
        ItemStack stack = new ItemStack(ModItems.GAS_BOTTLE.get());
        stack.set(ModDataComponents.FLUID_CONTENT.get(),
                SimpleFluidContent.copyOf(
                        new FluidStack(gas, GasBottleFluidHandler.CAPACITY)));
        return stack;
    }

    /**
     * 造一只「装满了混合气」的气瓶（1000 mB + 成分表）。
     *
     * @param anodeGas         阳极组分气体（氯气 / 氧气）
     * @param anodeGasAmount   阳极组分产量（mB，与配方 JSON 对齐）
     * @param cathodeGas       阴极组分气体（氢气）
     * @param cathodeGasAmount 阴极组分产量（mB，与配方 JSON 对齐）
     */
    private static ItemStack mixedGasBottle(Fluid anodeGas, int anodeGasAmount,
                                            Fluid cathodeGas, int cathodeGasAmount) {
        FluidStack mixed = ModFluids.withComposition(
                new FluidStack(ModFluids.MIXED_GAS.get(), GasBottleFluidHandler.CAPACITY),
                ElectrolysisGasBalance.compositionOf(anodeGas, anodeGasAmount,
                        cathodeGas, cathodeGasAmount));
        ItemStack stack = new ItemStack(ModItems.GAS_BOTTLE.get());
        stack.set(ModDataComponents.FLUID_CONTENT.get(), SimpleFluidContent.copyOf(mixed));
        return stack;
    }

    public static void register(IEventBus bus) {
        TABS.register(bus);
    }
}
