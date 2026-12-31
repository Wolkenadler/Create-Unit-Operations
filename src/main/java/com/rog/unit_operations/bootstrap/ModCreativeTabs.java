/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ElectrolysisGasBalance;
import com.rog.unit_operations.block.StationKind;
import com.rog.unit_operations.block.StructureShapes;
import com.rog.unit_operations.fluid.GasBottleFluidHandler;
import com.rog.unit_operations.fluid.ModFluids;

import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.material.Fluid;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.SimpleFluidContent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

/**
 * 创造栏。
 *
 * <p>🔴 标题走 <b>lang</b>（{@code itemGroup.unit_operations*}），那是<b>可本地化</b>的一处 ——
 * 而 {@code neoforge.mods.toml} 的 {@code displayName} 不是。
 * 所以 mod 列表和创造栏可以各说各的。
 *
 * <h2>2026-12-30 · 用户确认的 8 页重组（原 4 页 + 4 新页）</h2>
 * <p>旧的 4 个 tab id 全部保留（{@code main} / {@code machine_construction} /
 * {@code geology} / {@code computing}）；新增 {@code materials} / {@code power} /
 * {@code chemistry} / {@code structures} 四个 id。新顺序 = 玩家认知/科技路径：
 * <pre>
 *   1 main                 机械动力：工法            总览与起步（手册 + 钛 / 镍基高温合金 / 特种钢 + 复合弓 / 连弩 / 特殊箭 + 基岩装备 + 遗物 + 食物与药剂）
 *   2 geology              工法：地质构造            天然岩矿
 *   3 materials            工法：冶金与材料          矿加工、富集、金属、稀土、终局材料
 *   4 power                工法：电力与储能          发电、输电、储能电池与电池材料
 *   5 chemistry            工法：化工与气体          通用试剂 + 有机化学试剂(15) + 气瓶(21) + 气体管网(5)
 *   6 machine_construction 工法：机器构造            中控台、两池终端、刀具、零件、端口
 *   7 structures           工法：建筑方块            v4 / v5 结构件 + 光刻机专用 12 件
 *   8 computing            工法：芯片与计算          计算设备 + 芯片制造链 + 碳材料/电子基材(11)
 * </pre>
 * <p>🔸 2026-12-30 第二轮用户调整：气体管网 5 件（泵/管道/智能管道/阀门/储气罐）自
 * machine_construction 迁到 chemistry；光刻胶与有机化学试剂 13 件自 computing 迁到 chemistry；
 * chemistry 页首图标改为气体管道；两池终端与 8 个气体机器中控台保持原位。R2 金属装备
 * 与喷气背包集成后各页条数为 71 / 21 / 149 / 50 / 48 / 67 / 342 / 112，
 * 合计 860 条 / 840 个物品 ID（气瓶 20 条数据组件变体另计）。</p>
 * <p>🔸 2026-12-30 R2 六档金属装备实装：主栏按手册 → 青铜 → 钢 → 不锈钢 → 钛 → 镍基高温合金 →
 * 特种钢 → 基岩合金排序，新增 5 个分区（{@code main.steel} / {@code main.stainless_steel} /
 * {@code main.titanium} / {@code main.nickel_superalloy} / {@code main.special_steel}），
 * 青铜段补 4 甲、基岩段在靴与剑之间插入集成式喷气背包，主栏共 71 条 / 8 分区
 * （+52 件新物品：49 新装备 + 2 新锭 + 喷气背包）。</p>
 * <p>🔸 2026-12-30 弓弩 R6 实装：在 {@code main.special_steel} 之后、{@code main.bedrock} 之前新增 2 个分区
 * （{@code main.ranged} 16 件成品：5 复合弓 / 5 连弩 / 4 特殊箭 / 2 零件；{@code main.ranged_parts}
 * 7 件中间件，箭镞坯取消），主栏共 <b>95 条 / 10 分区</b>（唐刀仍留在基岩段，基岩列表不变）。</p>
 * <p>🔸 2026-12-31 R3 实装：主栏 {@code main.bedrock} 在四件护甲之后新增人工鞘翅、集成鞘翅与四件细节材料
 * （强化握柄 / 防滑缠带 / 星锻镶边 / 星锻铆钉），基岩段 <b>13 → 19 条</b>，主栏共 <b>101 条 / 10 分区</b>。</p>
 * <p>🔸 2026-12-31 口径 A 移除基岩合金锻造台：中控台 22 → 21、v5 方块 291 → 275（终局奇观 6 → 5 台，
 * 移除 16 个 {@code v5s_bfg_*} 结构件）；machine_construction 67 → 66、structures 342 → 326，
 * 各页现为 101 / 21 / 149 / 50 / 48 / 66 / 326 / 112，合计 <b>873 条 / 853 个物品 ID</b>。</p>
 * <p>🔸 2026-12-31 附魔书系统（旧世界遗产）实装：主栏末尾新增分区 {@code main.relic}
 * （残卷 {@code relic_scroll}、装订书 {@code binding_book} 共 2 条），
 * 主栏 <b>101 → 103 条 / 10 → 11 分区</b>；全 8 页 <b>875 条 / 855 个物品 ID</b>。</p>
 * <p>🔸 2026-12-31 金属链优化 P1（方案 §3.3）删除熔铸炉整机：中控台 21 → 20
 * （移除 {@code machine_console_melting_furnace}）、v5 方块 275 → 271（移除
 * {@code v5s_mold_tray / v5s_power_cab / v5s_crucible / v5s_launder} 4 个专属结构件）；
 * machine_construction 66 → 65、structures 326 → 322，各页现为
 * 103 / 21 / 149 / 50 / 48 / 65 / 322 / 112，合计 <b>870 条 / 850 个物品 ID</b>。</p>
 * <p>🔸 2026-12-31 发酵浸取罐（fermenter）独立一路实装：中控台 20 → 21（新增
 * {@code machine_console_fermenter}，独立 BE 类型 {@code fermenter_machine}）、
 * 2 件中间体（{@code wheat_protein} / {@code caffeine_extract}）进
 * {@code chemistry.organic_reagents}（13 → 15）；machine_construction 65 → 66
 * （新增分区 {@code machine.consoles_fermenter}，10 → 11 分区）、chemistry 48 → 50；
 * 各页现为 103 / 21 / 149 / 50 / 50 / 66 / 322 / 112，合计 <b>873 条 / 853 个物品 ID</b>。</p>
 * <p>🔸 2026-12-31 食物实装（10 种，仅食物）：chemistry 末尾新增 2 个分区
 * {@code chemistry.formulations}（基础食物 4：压缩营养棒 / 蜜渍浆果罐头 / 咖啡因能量胶 / 植物蛋白排）与
 * {@code chemistry.flavor}（趣味食物 6：跳跳糖 / 气泡水 / 冰淇淋 / 幸运饼干 / 香辣蛋白条 / 蜂蜜蛋糕）；
 * chemistry <b>50 → 60 条 / 4 → 6 分区</b>，各页现为 103 / 21 / 149 / 50 / 60 / 66 / 322 / 112，
 * 合计 <b>883 条 / 863 个物品 ID</b>。</p>
 * <p>🔸 2026-12-31 药剂与药用中间体实装：{@code chemistry.formulations} 并入基础 4 药剂
 * （携氧剂 / 御热血清 / 神经兴奋剂 / 广谱解毒剂；基础食物 4 + 基础药剂 4 = 8）；
 * 新增 {@code chemistry.medical} 7 件（止痛药 / 止血凝胶 / 抗蛇毒血清 / 抗生素 / 肾上腺素 +
 * 水杨酸 / 海藻酸钠 2 中间体）；{@code chemistry.flavor} 6 件（趣味食物）不变。
 * chemistry <b>60 → 71 条 / 6 → 7 分区</b>，各页现为 103 / 21 / 149 / 50 / 71 / 66 / 322 / 112，
 * 合计 <b>894 条 / 874 个物品 ID</b>。</p>
 * <p>🔸 2026-12-31 专属发酵罐槽体 {@code fermenter_vat} 实装：{@code machine.consoles_fermenter}
 * 由 1 条变 2 条（中控台 → 槽体方块物品，直接来自 {@code ModFermentMachines.ALL_ITEMS} 的 console → vat 顺序）；
 * machine_construction <b>66 → 67</b>，各页现为 103 / 21 / 149 / 50 / 71 / 67 / 322 / 112，
 * 合计 <b>895 条 / 875 个物品 ID</b>。</p>
 * <p>🔸 2026-12-31 用户要求食物与药剂归入主栏「机械动力：工法」：原 chemistry 末尾三个分区整体迁到
 * main 末尾（基础食物 + 基础药剂 8、医疗 7、趣味食物 6，共 21 条；含水杨酸/海藻酸钠 2 个药用中间体），
 * 分区 id 改为 {@code main.formulations} / {@code main.medical} / {@code main.flavor}；
 * 主栏 <b>103 → 124 条 / 11 → 14 分区</b>，chemistry <b>71 → 50 条 / 7 → 4 分区</b>，
 * 各页现为 124 / 21 / 149 / 50 / 50 / 67 / 322 / 112，合计仍 <b>895 条 / 875 个物品 ID</b>。</p>
 * <p>🔸 2026-12-31 用户要求青铜、钢、不锈钢归入「工法：冶金与材料」：原 {@code main.bronze} /
 * {@code main.steel} / {@code main.stainless_steel} 三个分区（11 + 10 + 10 = 31 条）整体迁到 materials 末尾，
 * 改名 {@code materials.bronze} / {@code materials.steel} / {@code materials.stainless_steel}；
 * 主栏 <b>124 → 93 条 / 14 → 11 分区</b>，冶金与材料 <b>149 → 180 条 / 12 → 15 分区</b>，
 * 各页现为 93 / 21 / 180 / 50 / 50 / 67 / 322 / 112，合计仍 <b>895 条 / 875 个物品 ID</b>。</p>
 * <p>🔸 2026-12-31 旧机床孤品清理（task-140）：{@code ModItems.MACHINE_PARTS} 8 → 3
 * （删除 machine_bed / machine_column / work_table / spindle_headstock / ball_screw；保留
 * spindle_blank / spindle_unit / machine_base_assembly），{@code machine.parts} 8 → 3、
 * machine_construction <b>67 → 62</b>；各页现为 93 / 21 / 180 / 50 / 50 / 62 / 322 / 112，
 * 合计 <b>890 条 / 870 个物品 ID</b>。</p>
 * <p>🔸 2026-12-31 导线 / 数据线线轴化（task-147）：{@code power.transmission} 加入
 * {@code HV_WIRE_SPOOL}（HV_WIRE 旁）与 {@code UHV_WIRE_SPOOL}（UHV_WIRE 旁）→ 该区 4 → 6、
 * power <b>50 → 52</b>；{@code computing.v6} 直接吃 {@code ModComputerBlocks.ALL_ITEMS}，自动加入
 * {@code DATA_CABLE_SPOOL}（数据线轴）→ computing <b>112 → 113</b>；各页现为
 * 93 / 21 / 180 / 50 / 52 / 62 / 322 / 113，合计 <b>893 条 / 873 个物品 ID</b>。</p>
 *
 * <h2>🔴 排序结构（只排显示，不动注册）</h2>
 * <ul>
 *   <li><b>不改</b>任何物品/方块的注册 id、注册器、配方 JSON、标签、模型/贴图与存档字段；
 *       本类只决定“哪件物品在哪个创造页的第几位显示”。</li>
 *   <li>每个页签的 <b>分区</b> 在下面的 {@code xxxSections()} 方法里按顺序写死；
 *       {@link Section} 只装有序 {@link Entry}，{@link #emit} 顺序逐条 {@code accept}。
 *       这样 {@link UnitOperationsSelfTest} 可直接读取排序表做 873 条覆盖/去重校验，
 *       不用启动客户端或装配渲染器。</li>
 *   <li>条目以 {@link DeferredItem} 为源；{@link Entry#stack()} 是懒求值 supplier ——
 *       排序表本身不调用 {@code .get()}，只有创造栏真正展开时才碰注册表。</li>
 *   <li>已删除 2026-11-23 为合并 FAB 而留的 {@code DedupOutput/beginAppend}（它在本轮
 *       基线里已实际跳过 0 条，继续留着只会让“唯一显示路径”变得难读）。</li>
 * </ul>
 *
 * <h2>🔴 保持不变的硬约束（自测第 176 组钉住）</h2>
 * <ul>
 *   <li>基线 <b>808 条显示条目 / 788 个不同物品 ID</b> 全部保留，0 重复、0 漏项。</li>
 *   <li>{@code gas_bottle} 是 <b>21 栈</b>：空瓶 1 + 纯气 18 + 配比混合 2。
 *       它们共用同一个 Item，靠 {@code FLUID_CONTENT} 数据组件区分；绝不可按 Item 去重。</li>
 *   <li>纯气瓶顺序跟 {@code GasSpeciesRegistry.SPECIES} 的追加式注册顺序走
 *       （氢/氧/氮/氩/二氧化碳/二氧化硫/三氧化硫/氨/…，见 {@link #filledBottleEntries()}），
 *       空瓶置前、两只混合瓶置后。</li>
 *   <li>旧工位控制器、旧池方块/中控台、旧 23 核心/36 通用形状等隐藏/退役项继续不进创造栏；
 *       {@code itemGroup.unit_operations.fab} 旧 lang 键保留但不再使用，也不新增 {@code fab} 页签。</li>
 * </ul>
 */
public final class ModCreativeTabs {

    private ModCreativeTabs() {
    }

    public static final DeferredRegister<CreativeModeTab> TABS =
            DeferredRegister.create(Registries.CREATIVE_MODE_TAB, UnitOperations.MODID);

    /**
     * 推荐页签顺序（= 源码里 8 次 {@code TABS.register} 的顺序）。
     * <p>自测与文档共用这一份顺序；旧 4 个 id 都在其中。
     */
    public static final List<String> TAB_ORDER = List.of(
            "main", "geology", "materials", "power", "chemistry",
            "machine_construction", "structures", "computing");

    /**
     * <b>光刻机的 12 个专用结构件</b>（顺序 = {@link StructureShapes#IDS} 的 0..11）：
     * casing / plinth / frame_post / frame_beam / wafer_stage / lens_barrel /
     * control_panel / reticle_stage / source_chamber / viewport / vent_panel / fe_port。
     *
     * <p>2026-12-30 重组：这 12 件随 v4/v5 结构方块一起留在「工法：建筑方块」页，
     * 只迁创造栏显示位置，不改蓝图 / 运行时（{@code LithographyLayout} 仍按这些 id 判定）。
     */
    private static final String[] LITHOGRAPHY_PARTS = {
            "casing", "plinth", "frame_post", "frame_beam", "wafer_stage",
            "lens_barrel", "control_panel", "reticle_stage", "source_chamber",
            "viewport", "vent_panel", "fe_port",
    };

    /**
     * <b>20 个装气气瓶的变体键</b>（顺序 = {@link #filledBottleEntries()} 的 20 条栈）。
     * <p>这里只存“元数据标签”，不造物品栈；作用是让自测能按
     * {@code (itemId, variant)} 识别 21 栈气瓶并检查去重。空瓶用空串，由
     * {@link #gasBottlesSection()} 单独补在首位。
     */
    private static final String[] FILLED_BOTTLE_VARIANTS = {
            "bottle-chlorine", "bottle-hydrogen", "bottle-oxygen", "bottle-nitrogen",
            "bottle-argon", "bottle-carbon_dioxide", "bottle-sulfur_dioxide",
            "bottle-sulfur_trioxide", "bottle-ammonia", "bottle-carbon_monoxide",
            "bottle-steam", "bottle-nitric_oxide", "bottle-nitrogen_dioxide",
            "bottle-hydrogen_chloride", "bottle-trichlorosilane", "bottle-silane",
            "bottle-ozone", "bottle-hydrogen_sulfide",
            "bottle-mixed-chlorine+hydrogen", "bottle-mixed-hydrogen+oxygen",
    };

    // ══════════════════════════════════════════════════════════════════════
    //  排序表模型（可离线检查；不持有注册表对象）
    // ══════════════════════════════════════════════════════════════════════

    /**
     * 创造栏里的一条显示条目。
     *
     * @param itemId  物品注册 id 的路径（不带 {@code unit_operations:}）
     * @param variant 组件变体键；普通物品为空串，只有气瓶的装气栈需要区分
     * @param stack   真到显示时才求值的 ItemStack（离线自测不会调用）
     */
    public record Entry(String itemId, String variant, Supplier<ItemStack> stack) {

        public Entry {
            if (itemId == null || itemId.isEmpty()) {
                throw new IllegalArgumentException("Entry.itemId 不能为空");
            }
            if (variant == null) {
                variant = "";
            }
            if (stack == null) {
                throw new IllegalArgumentException("Entry.stack 不能为空: " + itemId);
            }
        }
    }

    /**
     * 页内分区：只决定显示顺序与分组，不产生任何游戏内标题。
     *
     * @param id      分区 id（测试/注释定位用，形如 {@code materials.rare_earth}）
     * @param entries 有序条目
     */
    public record Section(String id, List<Entry> entries) {

        public Section {
            if (id == null || id.isEmpty()) {
                throw new IllegalArgumentException("Section.id 不能为空");
            }
            entries = List.copyOf(entries);
        }
    }

    /** 普通单件 → 条目。{@code DeferredItem.getId()} 在注册表 bootstrap 前也可读，供自测离线识别。 */
    private static Entry entry(DeferredItem<?> item) {
        return new Entry(item.getId().getPath(), "", () -> new ItemStack(item.get()));
    }

    /** 单件分区（1 条）。 */
    private static Section section(String id, DeferredItem<?> item) {
        return new Section(id, List.of(entry(item)));
    }

    /** 单件分区重载（与 List 版并存，调用处按可读性选择）。 */
    private static Section section(String id, List<? extends DeferredItem<?>> items) {
        List<Entry> entries = new ArrayList<>(items.size());
        for (DeferredItem<?> item : items) {
            entries.add(entry(item));
        }
        return new Section(id, entries);
    }

    /** 用显式物品构造不可变列表（避免 List.of 在混合泛型上的推断噪音）。 */
    private static List<DeferredItem<?>> items(DeferredItem<?>... items) {
        return List.of(items);
    }

    /** 拼接若干已有来源列表（矿种表、产物表、IDS 等），顺序 = 参数顺序。 */
    @SafeVarargs
    private static List<DeferredItem<?>> seq(List<? extends DeferredItem<?>>... parts) {
        List<DeferredItem<?>> all = new ArrayList<>();
        for (List<? extends DeferredItem<?>> part : parts) {
            all.addAll(part);
        }
        return List.copyOf(all);
    }

    /**
     * 在来源表里按注册 id 取一件（仅用于“表里没有单独字段”的循环注册物品，
     * 例如稀土 PRODUCT_ITEMS 里的中间物、光刻四档件）。
     */
    private static DeferredItem<?> in(List<? extends DeferredItem<?>> pool, String path) {
        for (DeferredItem<?> item : pool) {
            if (path.equals(item.getId().getPath())) {
                return item;
            }
        }
        throw new IllegalStateException("来源清单中找不到物品: " + path);
    }

    /** 顺序发射整个页签（所有分区拍平后逐条 accept）。 */
    private static void emit(CreativeModeTab.Output out, List<Section> sections) {
        for (Section section : sections) {
            for (Entry entry : section.entries()) {
                out.accept(entry.stack().get());
            }
        }
    }

    /**
     * 供自测/文档按 tab id 取排序表。运行时 {@code displayItems} 走各自方法，
     * 这里只是同一份数据的一处只读入口。
     */
    public static List<Section> sections(String tabId) {
        return switch (tabId) {
            case "main" -> mainSections();
            case "geology" -> geologySections();
            case "materials" -> materialsSections();
            case "power" -> powerSections();
            case "chemistry" -> chemistrySections();
            case "machine_construction" -> machineConstructionSections();
            case "structures" -> structuresSections();
            case "computing" -> computingSections();
            default -> throw new IllegalArgumentException("未知创造页签: " + tabId);
        };
    }

    // ══════════════════════════════════════════════════════════════════════
    //  8 个创造页签（注册顺序 = TAB_ORDER）
    // ══════════════════════════════════════════════════════════════════════

    /** 1 · 主栏「机械动力：工法」：103 条 / 11 分区（手册 → 青铜 → 5 新档 → 弓弩成品 / 中间件 → 基岩合金 19 条 → 旧世界遗产 2 条）。 */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> MAIN =
            TABS.register("main", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.unit_operations"))
                    .icon(() -> new ItemStack(ModItems.BEDROCK_ALLOY_INGOT.get()))
                    .displayItems((params, out) -> emit(out, mainSections()))
                    .build());

    /** 2 · 地质构造：21 条天然岩矿方块（母岩 → 常规矿 → 稀土矿）。 */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> GEOLOGY =
            TABS.register("geology", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.unit_operations.geology"))
                    // 图标仍用石英岩（2026-11-26 用户定，保持不变）。
                    .icon(() -> new ItemStack(ModRocks.ROCK_ITEMS.get("quartzite").get()))
                    .displayItems((params, out) -> emit(out, geologySections()))
                    .build());

    /** 3 · 冶金与材料：149 条，全模组的固体材料/冶金链。 */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> MATERIALS =
            TABS.register("materials", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.unit_operations.materials"))
                    // 图标 = 钨锭（ModAdvancedMaterials.PRODUCT_ITEMS 第 3 件，脚本/自测钉住 id 顺序）。
                    .icon(() -> new ItemStack(ModAdvancedMaterials.PRODUCT_ITEMS.get(2).get()))
                    .displayItems((params, out) -> emit(out, materialsSections()))
                    .build());

    /** 4 · 电力与储能：50 条，发电中控台 + 输电 + 电池 + 电芯 + 电池材料。 */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> POWER =
            TABS.register("power", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.unit_operations.power"))
                    .icon(() -> new ItemStack(ModBattery.SUPERCAPACITOR_ITEM.get()))
                    .displayItems((params, out) -> emit(out, powerSections()))
                    .build());

    /** 5 · 化工与气体：48 条，通用试剂 9 + 有机化学试剂 13 + 气瓶 21 + 气体管网 5。 */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> CHEMISTRY =
            TABS.register("chemistry", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.unit_operations.chemistry"))
                    // 图标 = 气体管道（2026-12-30 第二轮用户确认；原为空便携气瓶）。
                    .icon(() -> new ItemStack(ModGasPipe.GAS_PIPE_ITEM.get()))
                    .displayItems((params, out) -> emit(out, chemistrySections()))
                    .build());

    /** 6 · 机器构造：62 条，中控台/两池终端/工法刀具/机床零件/端口（气体管网已迁至 chemistry）。 */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> MACHINE_CONSTRUCTION =
            TABS.register("machine_construction", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.unit_operations.machine_construction"))
                    // 图标改为电弧炉中控台（v4_plinth 已随结构件迁去「建筑方块」页，不能再当机器页门面）。
                    .icon(() -> new ItemStack(
                            ModProcessStations.CONSOLE_ITEMS.get(StationKind.ARC_FURNACE).get()))
                    .displayItems((params, out) -> emit(out, machineConstructionSections()))
                    .build());

    /** 7 · 建筑方块：326 条，v4 通用件 + v5 全量 + 光刻机专用 12 件。 */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> STRUCTURES =
            TABS.register("structures", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.unit_operations.structures"))
                    // 图标 = 第四代暖瓷基座（v4_plinth）。
                    .icon(() -> new ItemStack(ModV4Blocks.item("v4_plinth").get()))
                    .displayItems((params, out) -> emit(out, structuresSections()))
                    .build());

    /** 8 · 芯片与计算：112 条，四代计算设备在前 + 芯片制造链 + 下游碳材料/电子基材（11）。 */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> COMPUTING =
            TABS.register("computing", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.unit_operations.computing"))
                    // 图标 = 晶体管计算机终端（保持不变）。
                    .icon(() -> new ItemStack(ModTransistorBlocks.TERMINAL.get()))
                    .displayItems((params, out) -> emit(out, computingSections()))
                    .build());

    // ══════════════════════════════════════════════════════════════════════
    //  页内排序表（逐分区；顺序 = 游戏内显示顺序）
    // ══════════════════════════════════════════════════════════════════════

    /**
     * 主栏（103 条 / 11 分区：R2 六档装备 + 集成式喷气背包 + 基岩合金唐刀之后，2026-12-30 弓弩 R6 新增
     * {@code main.ranged} 16 条与 {@code main.ranged_parts} 7 条；箭镞坯取消）：
     * 手册 → 青铜 → 钢 → 不锈钢 → 钛 → 镍基高温合金 → 特种钢 → 弓弩成品(16) → 弓弩中间件(7) → 基岩合金装备(19)
     * → 旧世界遗产(2)。
     * <p>同档规则：锭 →（方块）→ 护甲（头/胸/腿/靴）→ 工具（剑/镐/斧/锹/锄）；
     * 钛 / 镍基高温合金 / 特种钢的锭是既有物品，不重复列入对应新档分区。
     * <p>基岩合金段共 19 条（2026-12-31 R3）：锭 →（方块）→ 四件护甲 → 人工鞘翅 → 集成式喷气背包 →
     * 集成鞘翅 → 四件细节材料（强化握柄 / 防滑缠带 / 星锻镶边 / 星锻铆钉）→ 五件工具。
     * 人工鞘翅是可独立穿戴的胸槽滑翔件（护甲值 0、不参与全套）；集成式喷气背包 / 集成鞘翅 / 四件细节材料
     * 都是胸甲或装备配方的实体部件（不是独立护甲）；唐刀是基岩合金剑的外观变体，
     * 紧随剑之后（剑/唐刀/镐/斧/锹/锄）；基岩合金段末项仍是 {@code bedrock_alloy_hoe}。
     * <p>🔸 2026-12-31 附魔书系统（旧世界遗产）：在最末尾新增分区 {@code main.relic}，
     * 顺序 = 残卷 {@code relic_scroll} → 装订书（未开封）{@code binding_book}（2 条）；
     * 主栏末项因此变为 {@code binding_book}，主栏共 103 条 / 11 分区。
     * <p>🔸 2026-12-31 用户要求青铜、钢、不锈钢归入冶金与材料：原 {@code main.bronze} / {@code main.steel} /
     * {@code main.stainless_steel} 三区（11 + 10 + 10 = 31 条）整体迁到 materials 末尾；主栏现为 93 条 / 11 分区。
     * <p>🔸 2026-12-31 用户要求食物与药剂归主栏：在 {@code main.relic} 之后追加
     * {@code main.formulations}（基础食物 4 + 基础药剂 4 = 8）、{@code main.medical}（5 药剂 + 2 中间体 = 7）、
     * {@code main.flavor}（趣味食物 6）；主栏共 <b>124 条 / 14 分区</b>，末项为蜂蜜蛋糕 {@code honey_cake}；
     * 青铜/钢/不锈钢迁往材料页后为 <b>93 条 / 11 分区</b>。
     */
    public static List<Section> mainSections() {
        return List.of(
                section("main.handbook", ModItems.MANUAL),
                // 2026-12-31 用户要求：青铜、钢、不锈钢已迁到 materials 末尾；
                // 主栏从钛开始：钛 / 镍基高温合金 / 特种钢（仅 4 甲 + 5 工具，各 9 条；锭为既有物品，不在列表）。
                section("main.titanium", ModMetalGear.TITANIUM_ITEMS),
                section("main.nickel_superalloy", ModMetalGear.NICKEL_SUPERALLOY_ITEMS),
                section("main.special_steel", ModMetalGear.SPECIAL_STEEL_ITEMS),
                // 弓弩 R6：成品 16（5 弓 → 5 弩 → 4 箭 → 2 零件）与 7 件中间件分两区（无箭镞坯），顺序 =
                // ModRangedGear.RANGED_ITEMS / INTERMEDIATE_ITEMS；唐刀仍留在下面的基岩段。
                section("main.ranged", ModRangedGear.RANGED_ITEMS),
                section("main.ranged_parts", ModRangedGear.INTERMEDIATE_ITEMS),
                section("main.bedrock", items(
                        ModItems.BEDROCK_ALLOY_INGOT, ModBlocks.BEDROCK_ALLOY_BLOCK_ITEM,
                        ModItems.BEDROCK_ALLOY_HELMET, ModItems.BEDROCK_ALLOY_CHESTPLATE,
                        ModItems.BEDROCK_ALLOY_LEGGINGS, ModItems.BEDROCK_ALLOY_BOOTS,
                        ModItems.ARTIFICIAL_ELYTRA,
                        ModItems.INTEGRATED_JETPACK,
                        ModItems.INTEGRATED_ELYTRA,
                        ModItems.REINFORCED_GRIP, ModItems.LEATHER_WRAP,
                        ModItems.ALLOY_TRIM, ModItems.STAR_RIVET,
                        ModItems.BEDROCK_ALLOY_SWORD, ModItems.BEDROCK_ALLOY_TANG_DAO,
                        ModItems.BEDROCK_ALLOY_PICKAXE,
                        ModItems.BEDROCK_ALLOY_AXE, ModItems.BEDROCK_ALLOY_SHOVEL,
                        ModItems.BEDROCK_ALLOY_HOE)),
                // 附魔书系统（旧世界遗产）：残卷 → 装订书（未开封）；分区标题不走 lang。
                section("main.relic", items(ModItems.RELIC_SCROLL, ModItems.BINDING_BOOK)),
                // 2026-12-31 用户要求：食物/药剂（含 2 个药用中间体）从化学页整体迁入主栏末尾，顺序不变。
                section("main.formulations", seq(
                        ModFoodItems.BASE_FOODS, ModFormulaItems.BASIC_FORMULAS)),
                section("main.medical", ModFormulaItems.MEDICAL_ITEMS),
                section("main.flavor", ModFoodItems.FLAVOR_FOODS));
    }

    /**
     * 地质构造（21 条）：母岩与围岩 → 常规矿 → 稀土矿。
     * <p>碳酸岩从旧版末尾提前到母岩组末尾；锂辉石并入常规矿组末尾。
     */
    public static List<Section> geologySections() {
        return List.of(
                section("geology.host", seq(
                        ModRocks.BLOCK_ITEMS, items(ModCarbonatite.ITEM))),
                section("geology.regular", seq(
                        ModOres.BLOCK_ITEMS, items(ModBatteryMaterials.SPODUMENE_ITEM))),
                section("geology.rare_earth", ModRareEarthOres.BLOCK_ITEMS));
    }

    /**
     * 冶金与材料（180 条）：天然岩石加工 → O1 产物 → 富集/精制/熔渣 → 先进材料 →
     * 铜电解 → 贵金属 → 原版矿提纯 → 工业岩石 → 稀土湿法冶金 → 终局材料与奇观 →
     * 青铜 / 钢 / 不锈钢装备（2026-12-31 用户要求自 main 末尾迁入）。
     */
    public static List<Section> materialsSections() {
        return List.of(
                section("materials.rock_products", ModRocks.PRODUCT_ITEMS),
                section("materials.o1_products", ModOres.PRODUCT_ITEMS),
                section("materials.low_grade", ModLowGrade.ALL_ITEMS),
                section("materials.refined", ModRefinedOres.PRODUCT_ITEMS),
                section("materials.slags", ModSmeltSlags.PRODUCT_ITEMS),
                section("materials.advanced", ModAdvancedMaterials.PRODUCT_ITEMS),
                section("materials.electrolysis", items(
                        ModPoolItems.COPPER_ANODE, ModPoolItems.GRAPHITE_ELECTRODE,
                        ModPoolItems.COPPER_CATHODE, ModPoolItems.ELECTROLYTIC_COPPER,
                        ModPoolItems.SPENT_ANODE, ModPoolItems.ANODE_SLIME)),
                section("materials.precious", ModPreciousMetals.PRODUCT_ITEMS),
                section("materials.purified", ModPurifiedMaterials.PRODUCT_ITEMS),
                section("materials.industrial_rocks", seq(
                        ModIndustrialRocks.BLOCK_ITEMS, ModIndustrialRocks.ITEM_ITEMS)),
                // 稀土一条链从辅料到磁体（顺序与原表不同：萃取剂/前驱提前到链首，见 2026-12-30 方案）。
                section("materials.rare_earth", items(
                        ModRareEarthItems.FILTER_CLOTH_ITEM,
                        ModRareEarthItems.FILTER_CAKE_ITEM,
                        ModRareEarthItems.PHOSPHORUS_TRICHLORIDE_ITEM,
                        in(ModRareEarthItems.PRODUCT_ITEMS, "p507_extractant"),
                        ModRareEarthItems.LOADED_EXTRACTANT_ITEM,
                        ModRareEarthItems.LOADED_EXTRACTANT_PHOSPHOR_ITEM,
                        in(ModRareEarthItems.PRODUCT_ITEMS, "spent_extractant"),
                        ModItems.RARE_EARTH_LEACHATE_BUCKET,
                        ModItems.RARE_EARTH_FILTRATE_BUCKET,
                        ModItems.RARE_EARTH_PURIFIED_BUCKET,
                        ModItems.MOLTEN_SALT_BUCKET,
                        in(ModRareEarthItems.PRODUCT_ITEMS, "crushed_monazite"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "crushed_bastnasite"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "roasted_bastnasite"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "rare_earth_hydroxide"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "rare_earth_sulfate"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "cerium_oxide"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "neodymium_oxide"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "lanthanum_oxide"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "rare_earth_phosphor"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "neodymium_metal"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "ndfeb_alloy"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "ndfeb_powder"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "ndfeb_green_compact"),
                        in(ModRareEarthItems.PRODUCT_ITEMS, "ndfeb_magnet"))),
                section("materials.endgame", ModEndgameItems.ALL),
                // 2026-12-31 用户要求：青铜/钢/不锈钢（各档：锭 → 甲 → 工具等，原 main 分区）迁入冶金与材料末尾。
                section("materials.bronze", ModEarlyGame.ALL_ITEMS),
                section("materials.steel", ModMetalGear.STEEL_ITEMS),
                section("materials.stainless_steel", ModMetalGear.STAINLESS_STEEL_ITEMS));
    }

    /**
     * 电力与储能（52 条）：发电中控台 → 输电（连接器 / 已装导线轴 / 导线中间件）→ 储能电池 T0–T8 →
     * 干电池/电芯（按对应档位）→ 电池材料（锂→基础→正极→负极/电解质）→ 电解液桶。
     */
    public static List<Section> powerSections() {
        return List.of(
                // 三台发电机中控台各用本族 ALL_ITEMS（每族恰好 1 件），顺序=火电→氢氧燃料电池→光伏。
                section("power.generators", seq(
                        ModThermalPower.ALL_ITEMS,
                        ModFuelCellPlant.ALL_ITEMS,
                        ModSolarPvPlant.ALL_ITEMS)),
                // 2026-12-31 线轴化：HV_WIRE_SPOOL / UHV_WIRE_SPOOL 插在同级导线旁（旧导线保留为中间件）。
                section("power.transmission", items(
                        ModPowerConnectors.HV_CONNECTOR_ITEM, ModPowerConnectors.HV_WIRE_SPOOL,
                        ModPowerConnectors.HV_WIRE,
                        ModPowerConnectors.UHV_CONNECTOR_ITEM, ModPowerConnectors.UHV_WIRE_SPOOL,
                        ModPowerConnectors.UHV_WIRE)),
                section("power.batteries", ModBattery.ALL_ITEMS),
                section("power.cells", items(
                        ModBatteryMaterials.DRY_BATTERY,
                        ModBatteryMaterials.SODIUM_ION_CELL,
                        ModBatteryMaterials.LCO_18650_CELL,
                        ModBatteryMaterials.LFP_BLADE_CELL,
                        ModBatteryMaterials.NCM_4680_CELL,
                        ModBatteryMaterials.SOLID_STATE_CELL,
                        ModBatteryMaterials.LI_S_CELL,
                        ModBatteryMaterials.SUPERCAP_CELL)),
                section("power.materials_lithium", items(
                        ModBatteryMaterials.CRUSHED_SPODUMENE,
                        ModBatteryMaterials.REFINED_SPODUMENE,
                        ModBatteryMaterials.ROASTED_SPODUMENE,
                        ModBatteryMaterials.LITHIUM_CARBONATE,
                        ModBatteryMaterials.LITHIUM_HYDROXIDE)),
                section("power.materials_base", items(
                        ModBatteryMaterials.MANGANESE_DIOXIDE,
                        ModBatteryMaterials.LEAD_OXIDE,
                        ModBatteryMaterials.SODIUM_CARBONATE,
                        ModBatteryMaterials.ALUMINUM_INGOT,
                        ModBatteryMaterials.ALUMINUM_FOIL,
                        ModBatteryMaterials.IRON_PHOSPHATE)),
                section("power.materials_cathode", items(
                        ModBatteryMaterials.SODIUM_CATHODE,
                        ModBatteryMaterials.LFP_CATHODE,
                        ModBatteryMaterials.NCM_PRECURSOR,
                        ModBatteryMaterials.NCM_CATHODE,
                        ModBatteryMaterials.LCO_CATHODE,
                        ModBatteryMaterials.SULFUR_CARBON_CATHODE)),
                section("power.materials_anode", items(
                        ModBatteryMaterials.HARD_CARBON,
                        ModBatteryMaterials.SILICON_CARBON_ANODE,
                        ModBatteryMaterials.LITHIUM_FOIL,
                        ModBatteryMaterials.ACTIVATED_CARBON,
                        ModBatteryMaterials.LATP_ELECTROLYTE,
                        ModBatteryMaterials.HYDROGEN_STORAGE_ALLOY)),
                section("power.electrolyte_buckets", items(
                        ModBatteryMaterials.LITHIUM_SULFATE_SOLUTION_BUCKET,
                        ModBatteryMaterials.DIMETHYL_CARBONATE_BUCKET,
                        ModBatteryMaterials.BATTERY_ELECTROLYTE_BUCKET)));
    }

    /**
     * 化工与气体（71 条，7 个分区）：
     * 通用试剂 9 → 有机化学试剂 15 → 气瓶 21 → 气体管网 5 →
     * <p>🔸 2026-12-31 用户要求：食物/药剂三个分区（21 条）整体迁入主栏；
     * chemistry 现为 50 条 / 4 分区（通用试剂 9 + 有机化学试剂 15 + 气瓶 21 + 气体管网 5），
     * 不再包含 {@code formulations/medical/flavor}。
     * <p>2026-12-30 第二轮用户确认：
     * <ul>
     *   <li>光刻胶/有机化学试剂 13 件从 computing 迁入本页（顺序沿用旧分区前 13 件）；
     *       下游 11 件碳材料与电子基材留在 computing。</li>
     *   <li>气体管网 5 件从 machine_construction 迁入本页：泵 → 管道 → 智能管道 →
     *       阀门（{@code ModGasItems.ALL}）→ 储气罐；两池终端与气体机器中控台不迁移。</li>
     *   <li>气瓶 21 栈顺序仍跟 {@code GasSpeciesRegistry.SPECIES}；分区 id 保持
     *       {@code chemistry.gas_bottles}（自测第 176 组读取）。</li>
     *   <li>🔸 2026-12-31 食物实装：末尾追加 {@code chemistry.formulations}（{@code ModFoodItems.BASE_FOODS} 4 件）
     *       与 {@code chemistry.flavor}（{@code ModFoodItems.FLAVOR_FOODS} 6 件）；既有 4 个分区顺序/下标不变。</li>
     *   <li>🔸 2026-12-31 药剂实装：{@code chemistry.formulations} 追加 {@code ModFormulaItems.BASIC_FORMULAS}
     *       4 件（合计 8：基础食物 4 + 基础药剂 4）；新增 {@code chemistry.medical}
     *       （{@code ModFormulaItems.MEDICAL_ITEMS} 7 件：5 药剂 + 2 中间体）；
     *       既有 4 个分区顺序/下标仍不变，药剂相关分区在末尾。</li>
     * </ul>
     */
    public static List<Section> chemistrySections() {
        return List.of(
                section("chemistry.reagents", items(
                        ModItems.COPPER_SULFATE_BUCKET,
                        ModItems.SODIUM_CHLORIDE_SOLUTION_BUCKET,
                        ModItems.SODIUM_HYDROXIDE_SOLUTION_BUCKET,
                        ModItems.SULFURIC_ACID_BUCKET,
                        ModItems.HYDROFLUORIC_ACID_BUCKET,
                        ModItems.PHOSPHORIC_ACID_BUCKET,
                        ModItems.NITRIC_ACID_BUCKET,
                        ModItems.GYPSUM, ModItems.BORIC_ACID)),
                // 有机化学试剂 15：光刻胶原料链（煤焦油 → … → 2-乙基己醇）→ 发酵中间体 → 光刻胶成品。
                section("chemistry.organic_reagents", items(
                        ModFabItems.COAL_TAR, ModFabItems.BENZENE, ModFabItems.PHENOL,
                        ModFabItems.METHANOL, ModFabItems.FORMALDEHYDE,
                        ModFabItems.NAPHTHALENE, ModFabItems.NAPHTHOQUINONE,
                        ModFabItems.NOVOLAK_RESIN, ModFabItems.ETHANOL,
                        ModFabItems.TOLUENE, ModFabItems.E_BEAM_RESIST,
                        ModFabItems.TWO_ETHYLHEXANOL,
                        ModFermentItems.WHEAT_PROTEIN, ModFermentItems.CAFFEINE_EXTRACT,
                        ModLithoItems.PHOTORESIST)),
                gasBottlesSection(),
                // 气体管网 5：泵 → 管道 → 智能管道 → 阀门（整段 ModGasItems.ALL）→ 储气罐。
                section("chemistry.gas_network", seq(
                        items(ModGasPump.GAS_PUMP_ITEM,
                                ModGasPipe.GAS_PIPE_ITEM,
                                ModGasSmartPipe.GAS_SMART_PIPE_ITEM),
                        ModGasItems.ALL,
                        items(ModGasTank.GAS_TANK_ITEM))));
    }

    /**
     * 机器构造（62 条，11 个分区）：中控台（19 工位表序 → 分选/磁压 → 气体线 →
     * 冶金/压滤/机床 → 终局 → 发酵浸取罐；2026-12-31 熔铸炉中控台删除后共 20 台，
     * 加发酵浸取罐中控台后 21 台）+ 发酵罐专属槽体 1 件（{@code machine.consoles_fermenter}
     * 分区 2 条 = 中控台 + {@code fermenter_vat} 方块物品）→ 两池终端 → 六把刀具 → 三件机床零件 → 冷却液 →
     * 端口/拓展/预留口。
     * <p>第二轮调整后气体管网 5 件归 chemistry；这里只留两池终端（各一台，顺序不变），
     * 气体机器中控台（前 8 个 gas 段）与标准端口/拓展接口保持原位。
     */
    public static List<Section> machineConstructionSections() {
        return List.of(
                section("machine.consoles_stations", ModProcessStations.ALL_CONSOLE_ITEMS),
                section("machine.consoles_other", ModMachineConsoles.ALL_ITEMS),
                section("machine.consoles_gas", ModGasMachines.ALL_ITEMS.subList(0, 8)),
                // 金属/压滤/机床 8..15（7 条：焙烧回转窑 / 真空电弧炉 / 真空烧结炉 / 浸出槽 / 压滤机 / 车床 / 卧式铣床）；
                // 终局 15..20（5 条）。熔铸炉中控台已删，不再占 9 号位。
                section("machine.consoles_metal_machining",
                        ModGasMachines.ALL_ITEMS.subList(8, 15)),
                section("machine.consoles_endgame", ModGasMachines.ALL_ITEMS.subList(15, 20)),
                // 发酵浸取罐（独立注册类 ModFermentMachines，不占 ModGasMachines 下标）：
                // ALL_ITEMS = console → vat（中控台 + 专属槽体 fermenter_vat，共 2 条）。
                section("machine.consoles_fermenter", ModFermentMachines.ALL_ITEMS),
                // 两池终端留在机器页（气体管网 5 件自第二轮起迁到 chemistry.gas_network）。
                section("machine.pools", items(
                        ModPoolItems.CHEMISTRY_POOL_TERMINAL_ITEM,
                        ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM)),
                section("machine.tools", items(
                        ModItems.DRILL_BIT, ModItems.MILLING_CUTTER,
                        ModItems.BENDING_DIE, ModItems.GRINDING_WHEEL,
                        ModItems.TURNING_TOOL, ModItems.TAP)),
                section("machine.parts", ModItems.MACHINE_PARTS),
                section("machine.coolant", ModItems.COOLANT_BUCKET),
                section("machine.ports", seq(
                        items(ModMachinePorts.ITEM_IN_ITEM, ModMachinePorts.ITEM_OUT_ITEM,
                                ModMachinePorts.FE_ITEM, ModMachinePorts.STRESS_ITEM,
                                ModPortExtender.ITEM),
                        ModMachineReservedPorts.ALL_ITEMS)));
    }

    /**
     * 建筑方块（322 条）：v4 通用 39 → v5 全量 271（v5k 35 + v5s 236，沿用 IDS；2026-12-31 熔铸炉 4 专属件已删）
     * → 光刻机专用 12 件。
     * <p>v4/v5 的顺序真源分别是 {@code ModV4Blocks.IDS} 与 {@code ModV5Blocks.IDS}
     * （与资产生成器一一对应），这里不再手排第二套；光刻 12 件沿用
     * {@code LITHOGRAPHY_PARTS} / {@code StructureShapes.IDS} 的 0..11 序。
     */
    public static List<Section> structuresSections() {
        return List.of(
                section("structures.v4", ModV4Blocks.ALL_ITEMS),
                section("structures.v5", ModV5Blocks.ALL_ITEMS),
                section("structures.lithography", lithographyPartItems()));
    }

    /**
 * 芯片与计算（113 条，10 个分区）：先四代计算设备/数据网络（27，含 2026-12-31 新增
 * {@code data_cable_spool} 数据线轴）→ 上游硅料（9）→
     * 碳材料与电子基材（11）→ 掩模基板/铬/掩模制程（21）→ 光刻循环与图形化（23）→
     * 后道封装与芯片（14）→ 控制模块/芯片用途（8）。
     * <p>2026-12-30 第二轮：原“光刻胶与有机化工”24 件的前 13 件（煤焦油 … 2-乙基己醇、光刻胶）
     * 迁至 chemistry.organic_reagents；本页只留下游 11 件碳材料/电子基材（煤沥青 → 碳纤维/复材 →
     * 层压板/覆铜板/蚀刻 PCB/石英谐振器），一件不丢。
     */
    public static List<Section> computingSections() {
        return List.of(
                section("computing.research_desk", ModResearchDesk.RESEARCH_DESK_ITEM),
                section("computing.transistor", ModTransistorBlocks.ALL_ITEMS),
                section("computing.minicomputer", ModMinicomputerBlocks.ALL_ITEMS),
                section("computing.v6", ModComputerBlocks.ALL_ITEMS),
                // ── 上游硅料与晶圆（9）────────────────────────────────────────
                section("computing.silicon", items(
                        ModFabItems.QUARTZ_DUST,
                        ModLithoItems.SILICON_INGOT,
                        ModFabItems.PURIFIED_SILICON_INGOT,
                        ModFabItems.MONOCRYSTAL_SILICON_INGOT,
                        ModFabItems.SEED_CRYSTAL,
                        ModLithoItems.SILICON_WAFER,
                        ModFabItems.POLISHED_WAFER,
                        ModFabItems.CLEAN_WAFER,
                        ModFabItems.OXIDIZED_WAFER)),
                // ── 碳材料与电子基材（11；有机化学试剂 13 件已迁到 chemistry）────
                section("computing.carbon_substrates", items(
                        ModFabItems.COAL_TAR_PITCH, ModFabItems.PITCH_FIBER,
                        ModFabItems.STABILIZED_FIBER, ModFabItems.CARBON_FIBER,
                        ModFabItems.CARBON_FIBER_PREPREG, ModFabItems.CURED_PREPREG,
                        ModFabItems.CARBON_CARBON, ModFabItems.PHENOLIC_LAMINATE,
                        ModFabItems.COPPER_CLAD_LAMINATE, ModFabItems.ETCHED_PCB,
                        ModFabItems.QUARTZ_RESONATOR)),
                // ── 掩模基板、铬与掩模制程（21）──────────────────────────────
                section("computing.mask", items(
                        ModFabItems.FUSED_SILICA, ModFabItems.FUSED_SILICA_SUBSTRATE,
                        ModFabItems.CLEANED_SUBSTRATE, ModFabItems.HIGH_PURITY_QUARTZ,
                        ModFabItems.HAND_POLISHED_SUBSTRATE, ModFabItems.HAND_COATED_BLANK,
                        ModFabItems.CHROMITE_CHUNK, ModFabItems.CHROMIUM_INGOT,
                        ModFabItems.CHROMIUM_OXIDE, ModFabItems.CHROMIUM_TARGET,
                        ModFabItems.CHROMIUM_OXIDE_TARGET, ModFabItems.CHROMED_SUBSTRATE,
                        ModFabItems.AR_COATED_SUBSTRATE, ModLithoItems.MASK_BLANK,
                        ModFabItems.WRITTEN_MASK, ModFabItems.DEVELOPED_MASK,
                        ModFabItems.ETCHED_MASK, ModFabItems.STRIPPED_MASK,
                        ModFabItems.INSPECTED_MASK, ModFabItems.PELLICLE,
                        ModFabItems.DEFECTIVE_MASK)),
                // ── 光刻循环与晶圆图形化（23）────────────────────────────────
                // 掩模版 4 档在前；然后按 涂胶 → 曝光 → 显影 → 刻蚀 → 图形化，
                // 每道工序内统一 10 → 6 → 3 → 1 μm；钝化与缺陷晶圆收尾。
                section("computing.lithography_loop", items(
                        in(ModLithoItems.RETICLES, "reticle_10um"),
                        in(ModLithoItems.RETICLES, "reticle_6um"),
                        in(ModLithoItems.RETICLES, "reticle_3um"),
                        in(ModLithoItems.RETICLES, "reticle_1um"),
                        ModLithoItems.COATED_WAFER,
                        in(ModLithoItems.EXPOSED_WAFERS, "exposed_wafer_10um"),
                        in(ModLithoItems.EXPOSED_WAFERS, "exposed_wafer_6um"),
                        in(ModLithoItems.EXPOSED_WAFERS, "exposed_wafer_3um"),
                        in(ModLithoItems.EXPOSED_WAFERS, "exposed_wafer_1um"),
                        in(ModLithoItems.DEVELOPED_WAFERS, "developed_wafer_10um"),
                        in(ModLithoItems.DEVELOPED_WAFERS, "developed_wafer_6um"),
                        in(ModLithoItems.DEVELOPED_WAFERS, "developed_wafer_3um"),
                        in(ModLithoItems.DEVELOPED_WAFERS, "developed_wafer_1um"),
                        in(ModLithoItems.ETCHED_WAFERS, "etched_wafer_10um"),
                        in(ModLithoItems.ETCHED_WAFERS, "etched_wafer_6um"),
                        in(ModLithoItems.ETCHED_WAFERS, "etched_wafer_3um"),
                        in(ModLithoItems.ETCHED_WAFERS, "etched_wafer_1um"),
                        in(ModFabItems.PATTERNED_WAFERS, "patterned_wafer_10um"),
                        in(ModFabItems.PATTERNED_WAFERS, "patterned_wafer_6um"),
                        in(ModFabItems.PATTERNED_WAFERS, "patterned_wafer_3um"),
                        in(ModFabItems.PATTERNED_WAFERS, "patterned_wafer_1um"),
                        ModFabItems.PASSIVATED_WAFER, ModFabItems.DEFECTIVE_WAFER)),
                // ── 后道封装与芯片（14）──────────────────────────────────────
                section("computing.backend", items(
                        ModLithoItems.LEAD_FRAME, ModLithoItems.BOND_WIRE,
                        ModLithoItems.DIE_ATTACH, ModFabItems.DICING_TAPE,
                        ModFabItems.MOLDING_COMPOUND, ModFabItems.DICED_DIE,
                        ModFabItems.DIE_ATTACHED, ModFabItems.BONDED_DIE,
                        ModFabItems.MOLDED_CHIP,
                        in(ModLithoItems.CHIPS, "chip_10um"),
                        in(ModLithoItems.CHIPS, "chip_6um"),
                        in(ModLithoItems.CHIPS, "chip_3um"),
                        in(ModLithoItems.CHIPS, "chip_1um"),
                        ModFabItems.DEFECTIVE_CHIP)),
                // ── 控制模块与芯片用途（8）──────────────────────────────────
                section("computing.uses", items(
                        in(ModFabItems.CONTROL_MODULES, "machine_control_module_10um"),
                        in(ModFabItems.CONTROL_MODULES, "machine_control_module_6um"),
                        in(ModFabItems.CONTROL_MODULES, "machine_control_module_3um"),
                        in(ModFabItems.CONTROL_MODULES, "machine_control_module_1um"),
                        ModFabItems.CONTROL_PCB, ModFabItems.QUANTUM_CONTROL_CORE,
                        ModFabItems.SELF_CHECK_SHIELD_MODULE,
                        ModFabItems.QUEST_COMMAND_CORE)));
    }

    // ══════════════════════════════════════════════════════════════════════
    //  排序表的小工具
    // ══════════════════════════════════════════════════════════════════════

    /** 光刻机 12 个专用结构件（按 {@link #LITHOGRAPHY_PARTS} 顺序从结构件物品表取）。 */
    private static List<DeferredItem<?>> lithographyPartItems() {
        List<DeferredItem<?>> parts = new ArrayList<>(LITHOGRAPHY_PARTS.length);
        for (String id : LITHOGRAPHY_PARTS) {
            parts.add(ModStructureItems.ALL.get(StructureShapes.indexOf(id)));
        }
        return List.copyOf(parts);
    }

    /**
     * 气瓶分区（21 条）：空瓶 1 + 装气 20（18 纯气 + 2 配比混合）。
     * <p>空瓶与装气栈的构造全留给懒 supplier；排序表只记录 21 个不同的
     * {@code variant} 标签，方便自测逐栈去重。
     */
    private static Section gasBottlesSection() {
        List<Entry> entries = new ArrayList<>(FILLED_BOTTLE_VARIANTS.length + 1);
        entries.add(new Entry("gas_bottle", "", () -> new ItemStack(ModItems.GAS_BOTTLE.get())));
        for (int i = 0; i < FILLED_BOTTLE_VARIANTS.length; i++) {
            final int index = i;
            entries.add(new Entry("gas_bottle", FILLED_BOTTLE_VARIANTS[i],
                    () -> filledBottleEntries().get(index)));
        }
        return new Section("chemistry.gas_bottles", entries);
    }

    // ══════════════════════════════════════════════════════════════════════
    //  气瓶的 20 个装气栈（空瓶在 gasBottlesSection 里另加）
    // ══════════════════════════════════════════════════════════════════════

    /**
     * <b>二十个装了气的气瓶</b>（18 个纯气 + 两个真实配比的混合气），按顺序：
     * 氯气 / 氢气 / 氧气 / 氮气 / 氩气 / 二氧化碳 / 二氧化硫 / 三氧化硫 / 氨 /
     * 一氧化碳 / 水蒸气 / 一氧化氮 / 二氧化氮 / 氯化氢 / 三氯氢硅 / 硅烷 / 臭氧 / 硫化氢 /
     * 混合气（氯碱 1:1）/ 混合气（电解水 2:1）。
     *
     * <p>🔴 2026-12-30 重排：18 种纯气的顺序改与 {@code GasSpeciesRegistry.SPECIES}
     * 的追加式注册顺序一致（唯一真源；旧创造栏把氨提前到 SO₂ 之前，现归位）。
     * {@link #FILLED_BOTTLE_VARIANTS} 与下面的 List.of 必须逐项同序 —— 自测第 176 组钉住
     * 纯气与物种表顺序、21 栈总数与变体去重；添加新气体时先追加注册物种，再在末尾加
     * 对应 {@code gasBottle(...)} 与 variant。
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
     * @return 二十个带气的气瓶栈（18 纯气 + 2 混合；新造，互不共享实例）
     */
    private static List<ItemStack> filledBottleEntries() {
        return List.of(
                gasBottle(ModFluids.CHLORINE.get()),
                gasBottle(ModFluids.HYDROGEN.get()),
                gasBottle(ModFluids.OXYGEN.get()),
                gasBottle(ModFluids.NITROGEN.get()),
                gasBottle(ModFluids.ARGON.get()),
                gasBottle(ModFluids.CARBON_DIOXIDE.get()),
                // 硫酸桥两种含硫气体在物种表里先于氨（2026-11-22 追加；氨在 2026-12-26 追加）。
                gasBottle(ModFluids.SULFUR_DIOXIDE.get()),
                gasBottle(ModFluids.SULFUR_TRIOXIDE.get()),
                gasBottle(ModFluids.AMMONIA.get()),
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
