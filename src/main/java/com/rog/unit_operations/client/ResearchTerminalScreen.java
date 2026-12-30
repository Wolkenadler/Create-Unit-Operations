/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.menu.ResearchTerminalMenu;
import com.rog.unit_operations.research.ResearchNode;
import com.rog.unit_operations.research.ResearchText;
import com.rog.unit_operations.research.ResearchTree;
import com.rog.unit_operations.research.ResearchTuning;

import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.MenuAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * <b>研究终端界面（现代非像素风格 · 竖向树 · 三机主题）</b>。
 *
 * <p>设计定稿：{@code 预览/研究界面-20261230/}（终末地 / 戴森球方向）：
 * 深色磨砂面板 + 细线切角 + 冷青 / 琥珀 / 白高亮；竖向树（P0→P4 阶段分段、
 * 阶段内按前置深度分行、重心法+DP 列分配、真实物品/自绘图标）；三机分级可见性
 * （木质研究桌 T0 22 / 小型机 T1 50 / 晶体管 T2 63）；显示层传递归约
 * （T2 87 / T1 68 / T0 24 边）；正交走线（0/2/4 弯、共享端口竖干、过桥缺口）；
 * 三机主题（暖木+黄铜 / 冷青银灰 / 深海军蓝+琥珀金）。
 *
 * <h2>协议不变</h2>
 * <ul>
 *   <li>数据：{@link ResearchTerminalMenu#get(int)} 的 {@link ResearchUiLayout} 全部
 *       {@code ContainerData} 下标（{@code DATA_COUNT} 个 int）原样读取；</li>
 *   <li>动作：按钮号仍走 {@code gameMode.handleInventoryButtonClick}
 *       —— {@code 0..32} 入队（{@link ResearchUiLayout#enqueueButton(int)}）、
 *       {@code 64..96} 移出（{@link ResearchUiLayout#dequeueButton(int)}）、
 *       {@code 200} 维护（{@link ResearchUiLayout#BTN_OPEN_MAINTENANCE}）；</li>
 *   <li>节点表：{@link ResearchTree#bundled()}（双端随包 JSON）与
 *       {@link ResearchText} 文案（titleString / subString / descString）；</li>
 *   <li>三机分级可见性只是显示层过滤：隐藏节点不落位、不连线、不可点选 / 入队 / 移出；
 *       布局在 {@link ResearchTreeViewLayout} 纯类里按等级重算，服务端数据不改。</li>
 * </ul>
 * <p>字体：随包子集 TTF（思源黑体 OFL，{@code assets/unit_operations/font/research_ui.json} +
 * {@code research_ui.ttf}，见 {@code 工具/gen_research_font_subset.py}），通过
 * {@code Style.withFont(unit_operations:research_ui)} 渲染非像素中文；缺失字形回退原版字体。
 */
public class ResearchTerminalScreen extends Screen implements MenuAccess<ResearchTerminalMenu> {

    private static final String PREFIX = "gui.unit_operations.research_terminal.";
    /** 随包非像素字体（font/research_ui.json → font/research_ui.ttf，思源黑体子集）。 */
    private static final ResourceLocation FONT_ID =
            ResourceLocation.fromNamespaceAndPath("unit_operations", "research_ui");
    /** 字体 provider 的 size（font JSON 的 size=16.0）；所有字号按 size/16 缩放。 */
    private static final float FONT_BASE = 16.0f;

    /** 节点 id → 定案代表物贴图（相对 assets/unit_operations；来源 预览/研究界面-20261230/node-icons.js）。 */
    private static final Map<String, String> NODE_ICON_PATH = new LinkedHashMap<>();

    static {
        put("basic_computing", "textures/item/blank_punch_card.png");
        put("chemical_engineering", "textures/item/boric_acid.png");
        put("electrolysis", "textures/item/graphite_electrode.png");
        put("arc_smelting", "textures/item/silicon_ingot.png");
        put("zone_refiner", "textures/item/purified_silicon_ingot.png");
        put("magnetic_press", "textures/item/ndfeb_green_compact.png");
        put("sorting_table", "textures/gui/research_nodes/sorting_table.png");
        put("wafer_saw", "textures/item/diced_die.png");
        put("polisher", "textures/item/polished_wafer.png");
        put("clean_station", "textures/item/clean_wafer.png");
        put("spin_coater", "textures/item/coated_wafer.png");
        put("develop_station", "textures/item/developed_wafer_10um.png");
        put("inspect_station", "textures/item/inspected_mask.png");
        put("mask_writer", "textures/item/written_mask.png");
        put("pellicle_station", "textures/item/reticle_10um.png");
        put("die_attacher", "textures/item/die_attached.png");
        put("wire_bonder", "textures/item/bonded_die.png");
        put("package_station", "textures/item/molded_chip.png");
        put("tester", "textures/gui/research_nodes/tester.png");
        put("crystal_puller", "textures/item/monocrystal_silicon_ingot.png");
        put("furnace_station", "textures/item/oxidized_wafer.png");
        put("etch_station", "textures/item/etched_wafer_10um.png");
        put("strip_station", "textures/item/patterned_wafer_10um.png");
        put("sputter_station", "textures/item/ar_coated_substrate.png");
        put("tier_10um", "textures/item/chip_10um.png");
        put("tier_6um", "textures/item/chip_6um.png");
        put("tier_3um", "textures/item/chip_3um.png");
        put("tier_1um", "textures/item/chip_1um.png");
        put("cryo_air_tower", "textures/gui/research_nodes/cryo_air_tower.png");
        put("steam_reformer", "textures/item/methanol.png");
        put("ozone_generator", "textures/gui/research_nodes/ozone_generator.png");
        put("gas_mixer", "textures/gui/research_nodes/gas_mixer.png");
        put("ammonia_synthesis_tower", "textures/gui/research_nodes/ammonia_synthesis_tower.png");
        put("cvd_furnace", "textures/gui/research_nodes/cvd_furnace.png");
        put("atmosphere_collector", "textures/gui/research_nodes/atmosphere_collector.png");
        put("bottling_station", "textures/item/gas_bottle_b2_win.png");
        put("leaching_vat", "textures/item/refined_pyrite.png");
        put("roasting_kiln", "textures/item/titanium_sponge.png");
        put("melting_furnace", "textures/item/high_purity_copper_ingot.png");
        put("vacuum_arc_furnace", "textures/item/titanium_ingot.png");
        put("sintering_furnace", "textures/item/ndfeb_magnet.png");
        put("lathe", "textures/item/spindle_unit.png");
        put("machine_tool", "textures/item/milling_cutter.png");
        put("organic_chemicals", "textures/item/control_pcb.png");
        put("super_solid_aggregation", "textures/item/composite_sintered_billet.png");
        put("molecular_reassembly", "textures/item/iridium_ingot.png");
        put("void_distillation", "textures/block/void_star_distillate_still.png");
        put("bedrock_foundry", "textures/item/bedrock_alloy_ingot.png");
        put("spatial_compressor", "textures/block/bedrock_alloy_block.png");
        put("bedrock_forge", "textures/item/bedrock_alloy_sword.png");
        put("filter_press", "textures/item/filter_cake.png");
        put("thermal_power", "textures/gui/research_nodes/thermal_power.png");
        put("lead_acid_storage", "textures/gui/research_nodes/lead_acid_storage.png");
        put("sodium_ion_storage", "textures/item/sodium_ion_cell.png");
        put("lfp_blade_storage", "textures/item/lfp_blade_cell.png");
        put("ncm_4680_storage", "textures/item/ncm_4680_cell.png");
        put("solid_state_storage", "textures/item/solid_state_cell.png");
        put("supercapacitor_storage", "textures/item/supercap_cell.png");
        put("nimh_storage", "textures/gui/research_nodes/nimh_storage.png");
        put("lco_storage", "textures/item/lco_18650_cell.png");
        put("li_s_storage", "textures/item/li_s_cell.png");
        put("fuel_cell_power", "textures/gui/research_nodes/fuel_cell_power.png");
        put("solar_power", "textures/gui/research_nodes/solar_power.png");
    }

    private static void put(String id, String path) {
        NODE_ICON_PATH.put(id, path);
    }

    // ── 数据 ───────────────────────────────────────────────────────────────────
    /** 展示用节点表：下标 0 = 起点（root），1..62 = 研究节点（JSON 顺序）↔ 协议下标 0..61。 */
    private final List<ResearchNode> nodes;
    /** 节点 id → 展示下标。 */
    private final Map<String, Integer> indexById = new HashMap<>();
    /** 每个节点的前置里「展示下标」数组。 */
    private final int[][] prereqIdx;
    /** 节点图标贴图（相对 assets/unit_operations；取不到为 null → 兜底字符）。 */
    private final ResourceLocation[] iconRl;
    /** 图标贴图高度（绝大多数 16；动画条带图取首帧 16×16）。 */
    private final int[] iconTexH;
    /** 兜底字符（起点 ◆ / 标题首字）。 */
    private final String[] glyphs;
    private final ResearchTerminalMenu menu;
    private final ResearchTree tree;
    /** 是否木质研究桌（T0）。 */
    private final boolean deskTheme;
    /** 机器等级：0 木桌 / 1 小型机 / 2 晶体管。 */
    private final int tier;
    /** 当前主题配色。 */
    private final ResearchModernTheme.Theme theme;
    /** 当前等级的竖向树布局（纯类缓存）。 */
    private final ResearchTreeViewLayout.View view;

    // ── 视图 / 交互状态 ────────────────────────────────────────────────────────
    private ResearchModernLayout.Screen scr;
    /** 当前选中节点（展示下标）。 */
    private int sel = 1;
    /** 画布缩放 / 平移（设计坐标；相对 canvasBody 左上）。 */
    private double zoom = 0.86;
    private double offX;
    private double offY;
    /** 阶段过滤：-1 = 全部；0..4 = P0..P4。 */
    private int stageFilter = -1;
    private boolean dragging;
    private double dragStartX;
    private double dragStartY;
    private double dragOffX;
    private double dragOffY;
    private double dragMoved;
    private long lastClickMs;
    private int lastClickNode = -1;
    private int hoverNode = -1;
    private boolean firstLayout = true;

    // ── 热区（设计坐标）──────────────────────────────────────────────────────
    private final List<Integer> stageTabIds = new ArrayList<>();
    private final List<ResearchModernLayout.Rect> stageTabRects = new ArrayList<>();
    private final ResearchModernLayout.Rect[] zoomRects = new ResearchModernLayout.Rect[4];
    private final ResearchModernLayout.Rect[] queueSlotRects = new ResearchModernLayout.Rect[8];
    private final ResearchModernLayout.Rect[] queueRemoveRects = new ResearchModernLayout.Rect[8];
    private ResearchModernLayout.Rect queuePrevRect;
    private ResearchModernLayout.Rect queueNextRect;
    private int queuePage;
    private ResearchModernLayout.Rect actionRect;
    private String actionKind;

    private record PreChip(int display, ResearchModernLayout.Rect rect) {
    }

    private final List<PreChip> preChips = new ArrayList<>();
    private ResearchModernLayout.Rect recipeToggleRect;
    private ResearchModernLayout.Rect detailContentRect;
    private float detailContentH;
    private boolean recipesOpen;
    private float detailScroll;
    /** 小地图（世界→小地图）变换缓存（每帧更新）。 */
    private float mmScale = 1f;
    private float mmOffX;
    private float mmOffY;
    /** FE 波形历史（T2 网络模式，每 4 tick 采样）。 */
    private final Deque<Float> feHist = new ArrayDeque<>();
    private int feHistTick;

    // ── 字体宽度缓存 ──────────────────────────────────────────────────────────
    private final Map<String, Integer> widthCache = new HashMap<>();
    private final Map<String, Component> compCache = new HashMap<>();
    private final Map<Integer, Integer> cpWidthCache = new HashMap<>();

    public ResearchTerminalScreen(ResearchTerminalMenu menu, Inventory inventory, Component title) {
        super(title);
        this.menu = menu;
        this.deskTheme = menu != null && menu.hostKind() == 1;
        this.tree = ResearchTree.bundled();
        int t = ResearchModernTheme.TIER_T2;
        if (this.deskTheme) {
            t = ResearchModernTheme.TIER_DESK;
        } else if (menu == null || (menu.tierKind() != 1 && menu.get(ResearchUiLayout.D_HOST_TIER) != 1)) {
            t = ResearchModernTheme.TIER_T1;
        }
        this.tier = t;
        this.theme = ResearchModernTheme.forTier(t);
        this.view = ResearchTreeViewLayout.cached(t);
        // 展示表：起点固定在第 0 位，其后是全部研究节点（JSON 顺序）⇒ 展示下标 = 协议下标 + 1。
        List<ResearchNode> list = new ArrayList<>();
        list.add(this.tree.root());
        for (ResearchNode n : this.tree.nodes().values()) {
            if (!n.root()) {
                list.add(n);
            }
        }
        this.nodes = list;
        for (int i = 0; i < this.nodes.size(); i++) {
            this.indexById.put(this.nodes.get(i).id(), i);
        }
        this.prereqIdx = new int[this.nodes.size()][];
        for (int i = 0; i < this.nodes.size(); i++) {
            List<Integer> pre = new ArrayList<>();
            for (String pid : this.nodes.get(i).prereq()) {
                Integer pi = this.indexById.get(pid);
                if (pi != null) {
                    pre.add(pi);
                }
            }
            this.prereqIdx[i] = pre.stream().mapToInt(Integer::intValue).toArray();
        }
        this.iconRl = new ResourceLocation[this.nodes.size()];
        this.iconTexH = new int[this.nodes.size()];
        this.glyphs = new String[this.nodes.size()];
        for (int i = 0; i < this.nodes.size(); i++) {
            ResearchNode node = this.nodes.get(i);
            String titleText = ResearchText.titleString(node);
            this.glyphs[i] = node.root() ? "◆" : firstGlyph(titleText);
            String path = NODE_ICON_PATH.get(node.id());
            int th = 16;
            if (node.id().equals("void_distillation")) {
                th = 512;
            }
            this.iconTexH[i] = th;
            if (path != null) {
                ResourceLocation rl = ResourceLocation.tryParse("unit_operations:" + path);
                if (rl != null) {
                    this.iconRl[i] = rl;
                    continue;
                }
            }
            // 无定案贴图时退回样件物品贴图
            if (node.item() != null && !node.item().isEmpty()) {
                ResourceLocation itemRl = ResourceLocation.tryParse(node.item());
                if (itemRl != null) {
                    Item item = BuiltInRegistries.ITEM.get(itemRl);
                    if (item != null && item != Items.AIR) {
                        ResourceLocation tex = BuiltInRegistries.ITEM.getKey(item);
                        this.iconRl[i] = ResourceLocation.fromNamespaceAndPath(tex.getNamespace(),
                                "textures/item/" + tex.getPath() + ".png");
                    }
                }
            }
        }
        this.sel = 1;
    }

    @Override
    public ResearchTerminalMenu getMenu() {
        return this.menu;
    }

    private static String firstGlyph(String s) {
        if (s == null || s.isEmpty()) {
            return "·";
        }
        return s.substring(0, s.offsetByCodePoints(0, 1));
    }

    private static String tr(String key, Object... args) {
        return Component.translatable(key, args).getString();
    }

    private static String laneText(ResearchUiLayout.Lane lane) {
        return Component.translatableWithFallback(PREFIX + "lane." + lane.id(), lane.zh()).getString();
    }

    private static String stageZh(int idx) {
        return tr(PREFIX + "ui.stage.p" + idx);
    }

    private static String fmt(int n) {
        return String.format("%,d", n);
    }

    private static String fmt1(double v) {
        return String.format(Locale.ROOT, "%.1f", v);
    }

    private static String fmt2(double v) {
        return String.format(Locale.ROOT, "%.2f", v);
    }

    // ── 数据快捷读取 ────────────────────────────────────────────────────────

    private int d(int idx) {
        return this.menu == null ? 0 : this.menu.get(idx);
    }

    private long doneMask() {
        return ResearchUiLayout.joinDoneMask(
                d(ResearchUiLayout.D_DONE_MASK),
                d(ResearchUiLayout.D_DONE_MASK_HI),
                d(ResearchUiLayout.D_DONE_MASK_TOP),
                d(ResearchUiLayout.D_DONE_MASK_TOP2));
    }

    private static int protocolIndex(int display) {
        return display - 1;
    }

    private static int displayIndex(int protocol) {
        return protocol < 0 ? -1 : protocol + 1;
    }

    private boolean isDone(int display) {
        if (display == 0) {
            return true;
        }
        return ResearchUiLayout.isDone(doneMask(), protocolIndex(display));
    }

    private boolean isVisibleNode(int display) {
        if (display < 0 || display >= this.nodes.size()) {
            return false;
        }
        return this.view.isVisible(this.nodes.get(display).id());
    }

    private int feCap() {
        return (int) Math.min(Integer.MAX_VALUE, ResearchTuning.feCapacity(d(ResearchUiLayout.D_PSU_COLS)));
    }

    private int heatCap() {
        return ResearchTuning.heatCapacity(d(ResearchUiLayout.D_FAN_COLS));
    }

    private double speedMul() {
        if (this.deskTheme) {
            return ResearchTuning.DESK_SPEED;
        }
        if (d(ResearchUiLayout.D_NET_MODE) == 1) {
            return d(ResearchUiLayout.D_SPEED_X100) / 100.0;
        }
        return ResearchTuning.speedMultiplier(d(ResearchUiLayout.D_CPU_COLS));
    }

    private int slots() {
        return this.deskTheme ? ResearchTuning.DESK_QUEUE_SLOTS
                : ResearchTuning.queueSlots(d(ResearchUiLayout.D_STORAGE_COLS));
    }

    private double effSeconds(ResearchNode node) {
        double mul = speedMul();
        return mul <= 0 ? node.seconds() : node.seconds() / mul;
    }

    /** 当前活动故障码（D_FAULT，缺省时看 v6 网络状态码）。 */
    private int activeFault() {
        int f = d(ResearchUiLayout.D_FAULT);
        if (f == ResearchUiLayout.FAULT_NONE && !this.deskTheme && d(ResearchUiLayout.D_NET_MODE) == 1) {
            int ns = d(ResearchUiLayout.D_NET_STATUS);
            if (ns != 0) {
                f = ResearchUiLayout.networkFaultCode(ns, d(ResearchUiLayout.D_MISSING_MASK));
            }
        }
        return f;
    }

    /** 节点状态：done / doing / queued / ready / locked。 */
    private String stateOf(int idx) {
        if (isDone(idx)) {
            return "done";
        }
        int active = d(ResearchUiLayout.D_ACTIVE);
        if (active >= 0 && displayIndex(active) == idx) {
            return d(ResearchUiLayout.D_PHASE) == ResearchUiLayout.PHASE_IDLE ? "queued" : "doing";
        }
        for (int slot = 0; slot < ResearchUiLayout.QUEUE_SLOTS; slot++) {
            int r = ResearchUiLayout.decodeSlot(d(ResearchUiLayout.queueDataIndex(slot)));
            if (r >= 0 && displayIndex(r) == idx) {
                return "queued";
            }
        }
        for (int p : this.prereqIdx[idx]) {
            if (!isDone(p)) {
                return "locked";
            }
        }
        return "ready";
    }

    private boolean isPausedState(int idx, String st) {
        return "doing".equals(st) && d(ResearchUiLayout.D_PHASE) == ResearchUiLayout.PHASE_PAUSED
                && activeFault() != ResearchUiLayout.FAULT_NONE;
    }

    /** 队列位置（0 = 队首；-1 = 不在队列里）。 */
    private int queueIndexOf(int display) {
        int active = d(ResearchUiLayout.D_ACTIVE);
        if (active >= 0 && displayIndex(active) == display) {
            return 0;
        }
        for (int slot = 0; slot < ResearchUiLayout.QUEUE_SLOTS; slot++) {
            int r = ResearchUiLayout.decodeSlot(d(ResearchUiLayout.queueDataIndex(slot)));
            if (r >= 0 && displayIndex(r) == display) {
                return slot + 1;
            }
        }
        return -1;
    }

    /** 队列第 qpos 位（0 = 队首）的展示下标；空槽返回 -1。 */
    private int queueAt(int qpos) {
        if (qpos == 0) {
            int a = d(ResearchUiLayout.D_ACTIVE);
            return a >= 0 && a < ResearchUiLayout.NODE_COUNT ? displayIndex(a) : -1;
        }
        int slot = qpos - 1;
        if (slot >= 0 && slot < ResearchUiLayout.QUEUE_SLOTS) {
            int r = ResearchUiLayout.decodeSlot(d(ResearchUiLayout.queueDataIndex(slot)));
            return r >= 0 && r < ResearchUiLayout.NODE_COUNT ? displayIndex(r) : -1;
        }
        return -1;
    }

    /** 按当前机器分级过滤后的可见队列项（{display, actualQpos}）。 */
    private List<int[]> visibleQueue() {
        List<int[]> out = new ArrayList<>();
        int slots = slots();
        for (int qpos = 0; qpos < slots; qpos++) {
            int disp = queueAt(qpos);
            if (disp >= 0 && isVisibleNode(disp)) {
                out.add(new int[] {disp, qpos});
            }
        }
        return out;
    }

    private String faultName(int code) {
        return switch (code) {
            case ResearchUiLayout.FAULT_NO_CARD -> tr(PREFIX + "fault.no_card");
            case ResearchUiLayout.FAULT_NO_POWER -> tr(PREFIX + "fault.no_power");
            case ResearchUiLayout.FAULT_OVERHEAT -> tr(PREFIX + "fault.overheat");
            case ResearchUiLayout.FAULT_PREREQ -> tr(PREFIX + "fault.prereq");
            case ResearchUiLayout.FAULT_QUEUE_FULL -> tr(PREFIX + "fault.queue_full");
            case ResearchUiLayout.FAULT_NET_CONFLICT -> tr(PREFIX + "fault.net_conflict");
            case ResearchUiLayout.FAULT_NET_UNLOADED -> tr(PREFIX + "fault.net_unloaded");
            case ResearchUiLayout.FAULT_NO_PSU -> tr(PREFIX + "fault.no_psu");
            case ResearchUiLayout.FAULT_MISSING_CABINET -> tr(PREFIX + "fault.missing_cabinet");
            case ResearchUiLayout.FAULT_CPU_FAILED -> tr(PREFIX + "fault.cpu_failed");
            default -> "";
        };
    }

    private String stateText(int idx) {
        String st = stateOf(idx);
        if ("doing".equals(st)) {
            if (isPausedState(idx, st)) {
                return faultName(d(ResearchUiLayout.D_FAULT));
            }
            return tr(PREFIX + "state.doing", d(ResearchUiLayout.D_PROGRESS) / 10);
        }
        if ("queued".equals(st)) {
            int qpos = queueIndexOf(idx);
            if (qpos >= 0) {
                return tr(PREFIX + "state.queued_pos", qpos + 1);
            }
        }
        return tr(PREFIX + "state." + st);
    }

    private ResearchUiLayout.Lane laneOf(int display) {
        ResearchNode n = this.nodes.get(display);
        int li = ResearchUiLayout.laneIndex(n.branch());
        return ResearchUiLayout.LANES.get(li < 0 ? 0 : li);
    }

    private boolean isStageDim(int display) {
        if (this.stageFilter < 0) {
            return false;
        }
        return ResearchModernTheme.stageIndex(this.nodes.get(display).stage()) != this.stageFilter;
    }

    private String itemName(String itemId) {
        ResourceLocation rl = ResourceLocation.tryParse(itemId);
        if (rl == null) {
            return itemId;
        }
        Item item = BuiltInRegistries.ITEM.get(rl);
        if (item == null || item == Items.AIR) {
            return itemId;
        }
        return new ItemStack(item).getHoverName().getString();
    }

    private String machineName(ResearchNode node) {
        if (node.machine() == null || node.machine().isEmpty()) {
            return "—";
        }
        String id = node.machine();
        ResourceLocation rl = ResourceLocation.tryParse(id.contains(":") ? id : "unit_operations:" + id);
        if (rl != null) {
            var block = BuiltInRegistries.BLOCK.get(rl);
            if (block != null && block != net.minecraft.world.level.block.Blocks.AIR) {
                return new ItemStack(block.asItem()).getHoverName().getString();
            }
        }
        return id;
    }

    private String recipeShort(String rid) {
        return rid.startsWith("unit_operations:") ? rid.substring("unit_operations:".length()) : rid;
    }

    // ── 文字（TTF 随包字体 + 尺寸/宽度换算）────────────────────────────────────

    private Component styled(String s) {
        return this.compCache.computeIfAbsent(s,
                k -> Component.literal(k).withStyle(Style.EMPTY.withFont(FONT_ID)));
    }

    private int rawWidth(String s) {
        if (s == null || s.isEmpty()) {
            return 0;
        }
        Integer w = this.widthCache.get(s);
        if (w == null) {
            w = this.font.width(styled(s));
            this.widthCache.put(s, w);
        }
        return w;
    }

    /** 字符串在设计坐标下的宽度（size 为设计像素字号）。 */
    private float tw(String s, float size) {
        return rawWidth(s) * (size / FONT_BASE);
    }

    /** 文本视觉框（汉字字面约 0.875×size 高）在 [y, y+h) 内垂直居中时的视觉顶 Y。 */
    private float textMidY(float y, float h, float size) {
        return y + h / 2f - size * 0.42f;
    }

    /**
     * 左对齐绘制：y 为视觉顶（按 FreeType 度量，TTF 字形顶部在 drawString y 上方约 0.375×size，
     * 故内部下移 0.36×size 对齐）。
     */
    private void txt(GuiGraphics g, String s, float x, float y, int color, float size) {
        if (s == null || s.isEmpty()) {
            return;
        }
        g.pose().pushPose();
        g.pose().translate(x, y + size * 0.36f, 0f);
        g.pose().scale(size / FONT_BASE, size / FONT_BASE, 1f);
        g.drawString(this.font, styled(s), 0, 0, color, false);
        g.pose().popPose();
    }

    private void txtRight(GuiGraphics g, String s, float rightX, float y, int color, float size) {
        txt(g, s, rightX - tw(s, size), y, color, size);
    }

    private void txtCenter(GuiGraphics g, String s, float cx, float y, int color, float size) {
        txt(g, s, cx - tw(s, size) / 2f, y, color, size);
    }

    /** 按设计像素宽度截断（超出加省略号）。 */
    private String clip(String s, float maxW, float size) {
        if (s == null || s.isEmpty() || maxW <= 0) {
            return "";
        }
        if (tw(s, size) <= maxW) {
            return s;
        }
        String ell = "…";
        float ew = tw(ell, size);
        StringBuilder b = new StringBuilder();
        float w = 0;
        for (int i = 0; i < s.length(); ) {
            int cp = s.codePointAt(i);
            String ch = new String(Character.toChars(cp));
            Integer cwRaw = this.cpWidthCache.get(cp);
            if (cwRaw == null) {
                cwRaw = rawWidth(ch);
                this.cpWidthCache.put(cp, cwRaw);
            }
            float cw = cwRaw * (size / FONT_BASE);
            if (w + cw > maxW - ew) {
                break;
            }
            b.append(ch);
            w += cw;
            i += Character.charCount(cp);
        }
        if (w <= 0.01f && maxW < ew) {
            return b.toString();
        }
        return b + ell;
    }

    /** 按设计像素宽度折行（最多 maxLines 行；末行超出加省略号）。 */
    private List<String> wrapText(String text, float maxW, int maxLines, float size) {
        List<String> out = new ArrayList<>();
        String rest = text == null ? "" : text;
        for (int line = 0; line < maxLines && !rest.isEmpty(); line++) {
            String part = clipNoEll(rest, maxW, size);
            if (part.isEmpty()) {
                break;
            }
            boolean more = part.length() < rest.length();
            if (line == maxLines - 1 && more) {
                part = clip(rest, maxW, size);
                more = false;
            }
            out.add(part);
            rest = more ? rest.substring(part.length()) : "";
        }
        return out;
    }

    private String clipNoEll(String s, float maxW, float size) {
        StringBuilder b = new StringBuilder();
        float w = 0;
        for (int i = 0; i < s.length(); ) {
            int cp = s.codePointAt(i);
            String ch = new String(Character.toChars(cp));
            Integer cwRaw = this.cpWidthCache.get(cp);
            if (cwRaw == null) {
                cwRaw = rawWidth(ch);
                this.cpWidthCache.put(cp, cwRaw);
            }
            float cw = cwRaw * (size / FONT_BASE);
            if (w + cw > maxW) {
                break;
            }
            b.append(ch);
            w += cw;
            i += Character.charCount(cp);
        }
        return b.toString();
    }

    // ── 圆角 / 柔光贴图（复用 textures/gui/corner_* 与 glow_*；1:1 染色 blit）────────

    private static final int[] CORNER_RADII = {2, 3, 4, 6, 8, 10, 12};
    private static final ResourceLocation[][] CORNER_FILL = new ResourceLocation[CORNER_RADII.length][4];
    private static final ResourceLocation[][] CORNER_RING = new ResourceLocation[CORNER_RADII.length][4];
    private static final ResourceLocation GLOW_TL = uiTex("glow_corner_tl");
    private static final ResourceLocation GLOW_TR = uiTex("glow_corner_tr");
    private static final ResourceLocation GLOW_BL = uiTex("glow_corner_bl");
    private static final ResourceLocation GLOW_BR = uiTex("glow_corner_br");
    private static final ResourceLocation GLOW_TOP = uiTex("glow_edge_top");
    private static final ResourceLocation GLOW_BOTTOM = uiTex("glow_edge_bottom");
    private static final ResourceLocation GLOW_LEFT = uiTex("glow_edge_left");
    private static final ResourceLocation GLOW_RIGHT = uiTex("glow_edge_right");
    private static final int GLOW_RAD = 12;
    private static final int GLOW_PAD = 16;
    private static final int GLOW_SIZE = GLOW_RAD + GLOW_PAD;

    static {
        String[] tags = {"tl", "tr", "bl", "br"};
        for (int i = 0; i < CORNER_RADII.length; i++) {
            for (int c = 0; c < 4; c++) {
                CORNER_FILL[i][c] = uiTex("corner_fill_r" + CORNER_RADII[i] + "_" + tags[c]);
                CORNER_RING[i][c] = uiTex("corner_ring_r" + CORNER_RADII[i] + "_" + tags[c]);
            }
        }
    }

    private static ResourceLocation uiTex(String name) {
        return ResourceLocation.fromNamespaceAndPath("unit_operations", "textures/gui/" + name + ".png");
    }

    private static int pickRadiusIdx(int wanted, int limit) {
        int cap = Math.min(wanted, limit);
        int best = -1;
        for (int i = 0; i < CORNER_RADII.length; i++) {
            if (CORNER_RADII[i] <= cap) {
                best = i;
            }
        }
        return best;
    }

    private static void tint(GuiGraphics g, int argb) {
        g.setColor(((argb >> 16) & 0xFF) / 255.0F, ((argb >> 8) & 0xFF) / 255.0F,
                (argb & 0xFF) / 255.0F, ((argb >>> 24) & 0xFF) / 255.0F);
    }

    private static void untint(GuiGraphics g) {
        g.setColor(1.0F, 1.0F, 1.0F, 1.0F);
    }

    private static int lerpArgb(int a, int b, float t) {
        t = Math.max(0.0F, Math.min(1.0F, t));
        int aa = (a >>> 24) & 0xFF, ar = (a >> 16) & 0xFF, ag = (a >> 8) & 0xFF, ab = a & 0xFF;
        int ba = (b >>> 24) & 0xFF, br = (b >> 16) & 0xFF, bg = (b >> 8) & 0xFF, bb = b & 0xFF;
        int oa = Math.round(aa + (ba - aa) * t);
        int or = Math.round(ar + (br - ar) * t);
        int og = Math.round(ag + (bg - ag) * t);
        int ob = Math.round(ab + (bb - ab) * t);
        return (oa << 24) | (or << 16) | (og << 8) | ob;
    }

    private static void fillGrad(GuiGraphics g, int x0, int y0, int x1, int y1, int top, int bottom) {
        if (x1 <= x0 || y1 <= y0) {
            return;
        }
        if (top == bottom) {
            g.fill(x0, y0, x1, y1, top);
        } else {
            g.fillGradient(x0, y0, x1, y1, top, bottom);
        }
    }

    private static void fillR(GuiGraphics g, float x0, float y0, float x1, float y1, int color) {
        int ix0 = Math.round(Math.min(x0, x1));
        int iy0 = Math.round(Math.min(y0, y1));
        int ix1 = Math.round(Math.max(x0, x1));
        int iy1 = Math.round(Math.max(y0, y1));
        if (ix1 > ix0 && iy1 > iy0) {
            g.fill(ix0, iy0, ix1, iy1, color);
        }
    }

    private static void smoothBox(GuiGraphics g, int x0, int y0, int x1, int y1, int radius,
                                  int top, int bottom) {
        if (x1 <= x0 || y1 <= y0) {
            return;
        }
        int w = x1 - x0;
        int h = y1 - y0;
        int idx = pickRadiusIdx(radius, Math.min(w, h) / 2);
        if (idx < 0) {
            fillGrad(g, x0, y0, x1, y1, top, bottom);
            return;
        }
        int r = CORNER_RADII[idx];
        fillGrad(g, x0 + r, y0, x1 - r, y1, top, bottom);
        if (y1 - r > y0 + r) {
            int tTop = lerpArgb(top, bottom, (float) r / h);
            int tBot = lerpArgb(top, bottom, (float) (h - r) / h);
            fillGrad(g, x0, y0 + r, x0 + r, y1 - r, tTop, tBot);
            fillGrad(g, x1 - r, y0 + r, x1, y1 - r, tTop, tBot);
        }
        int tc = lerpArgb(top, bottom, (float) r / (2.0F * h));
        int bc = lerpArgb(top, bottom, 1.0F - (float) r / (2.0F * h));
        if (tc == bc) {
            tint(g, tc);
            g.blit(CORNER_FILL[idx][0], x0, y0, 0.0F, 0.0F, r, r, r, r);
            g.blit(CORNER_FILL[idx][1], x1 - r, y0, 0.0F, 0.0F, r, r, r, r);
            g.blit(CORNER_FILL[idx][2], x0, y1 - r, 0.0F, 0.0F, r, r, r, r);
            g.blit(CORNER_FILL[idx][3], x1 - r, y1 - r, 0.0F, 0.0F, r, r, r, r);
            untint(g);
        } else {
            tint(g, tc);
            g.blit(CORNER_FILL[idx][0], x0, y0, 0.0F, 0.0F, r, r, r, r);
            g.blit(CORNER_FILL[idx][1], x1 - r, y0, 0.0F, 0.0F, r, r, r, r);
            untint(g);
            tint(g, bc);
            g.blit(CORNER_FILL[idx][2], x0, y1 - r, 0.0F, 0.0F, r, r, r, r);
            g.blit(CORNER_FILL[idx][3], x1 - r, y1 - r, 0.0F, 0.0F, r, r, r, r);
            untint(g);
        }
    }

    private static void smoothRing(GuiGraphics g, int x0, int y0, int x1, int y1, int radius, int color) {
        if (x1 <= x0 || y1 <= y0) {
            return;
        }
        int w = x1 - x0;
        int h = y1 - y0;
        int idx = pickRadiusIdx(radius, Math.min(w, h) / 2);
        if (idx < 0) {
            g.fill(x0, y0, x1, y0 + 1, color);
            g.fill(x0, y1 - 1, x1, y1, color);
            if (h > 2) {
                g.fill(x0, y0 + 1, x0 + 1, y1 - 1, color);
                g.fill(x1 - 1, y0 + 1, x1, y1 - 1, color);
            }
            return;
        }
        int r = CORNER_RADII[idx];
        g.fill(x0 + r, y0, x1 - r, y0 + 1, color);
        g.fill(x0 + r, y1 - 1, x1 - r, y1, color);
        if (y1 - r > y0 + r) {
            g.fill(x0, y0 + r, x0 + 1, y1 - r, color);
            g.fill(x1 - 1, y0 + r, x1, y1 - r, color);
        }
        tint(g, color);
        g.blit(CORNER_RING[idx][0], x0, y0, 0.0F, 0.0F, r, r, r, r);
        g.blit(CORNER_RING[idx][1], x1 - r, y0, 0.0F, 0.0F, r, r, r, r);
        g.blit(CORNER_RING[idx][2], x0, y1 - r, 0.0F, 0.0F, r, r, r, r);
        g.blit(CORNER_RING[idx][3], x1 - r, y1 - r, 0.0F, 0.0F, r, r, r, r);
        untint(g);
    }

    private static void smoothRing2(GuiGraphics g, int x0, int y0, int x1, int y1, int radius, int color) {
        smoothRing(g, x0, y0, x1, y1, radius, color);
        if (x1 - x0 > 2 && y1 - y0 > 2) {
            smoothRing(g, x0 + 1, y0 + 1, x1 - 1, y1 - 1, Math.max(2, radius - 1), color);
        }
    }

    private static void softGlow(GuiGraphics g, int x0, int y0, int x1, int y1, int argb) {
        if (x1 - x0 < 2 * GLOW_RAD || y1 - y0 < 2 * GLOW_RAD || ((argb >>> 24) & 0xFF) == 0) {
            return;
        }
        int S = GLOW_SIZE;
        tint(g, argb);
        g.blit(GLOW_TL, x0 - GLOW_PAD, y0 - GLOW_PAD, 0.0F, 0.0F, S, S, S, S);
        g.blit(GLOW_TR, x1 - GLOW_RAD, y0 - GLOW_PAD, 0.0F, 0.0F, S, S, S, S);
        g.blit(GLOW_BL, x0 - GLOW_PAD, y1 - GLOW_RAD, 0.0F, 0.0F, S, S, S, S);
        g.blit(GLOW_BR, x1 - GLOW_RAD, y1 - GLOW_RAD, 0.0F, 0.0F, S, S, S, S);
        int ew = x1 - x0 - 2 * GLOW_RAD;
        int eh = y1 - y0 - 2 * GLOW_RAD;
        if (ew > 0) {
            g.blit(GLOW_TOP, x0 + GLOW_RAD, y0 - GLOW_PAD, ew, S, 0.0F, 0.0F, 1, S, 1, S);
            g.blit(GLOW_BOTTOM, x0 + GLOW_RAD, y1 - GLOW_RAD, ew, S, 0.0F, 0.0F, 1, S, 1, S);
        }
        if (eh > 0) {
            g.blit(GLOW_LEFT, x0 - GLOW_PAD, y0 + GLOW_RAD, S, eh, 0.0F, 0.0F, S, 1, S, 1);
            g.blit(GLOW_RIGHT, x1 - GLOW_RAD, y0 + GLOW_RAD, S, eh, 0.0F, 0.0F, S, 1, S, 1);
        }
        untint(g);
        g.fill(x0 + GLOW_RAD, y0 + GLOW_RAD, x1 - GLOW_RAD, y1 - GLOW_RAD, argb);
    }

    /** 圆角盒子（设计坐标 float 版）。 */
    private static void box(GuiGraphics g, float x0, float y0, float x1, float y1, float radius,
                            int top, int bottom) {
        smoothBox(g, Math.round(x0), Math.round(y0), Math.round(x1), Math.round(y1),
                Math.round(radius), top, bottom);
    }

    private static void ring(GuiGraphics g, float x0, float y0, float x1, float y1, float radius, int color) {
        smoothRing(g, Math.round(x0), Math.round(y0), Math.round(x1), Math.round(y1),
                Math.round(radius), color);
    }

    private static void ring2(GuiGraphics g, float x0, float y0, float x1, float y1, float radius, int color) {
        smoothRing2(g, Math.round(x0), Math.round(y0), Math.round(x1), Math.round(y1),
                Math.round(radius), color);
    }

    private static void glow(GuiGraphics g, float x0, float y0, float x1, float y1, int argb) {
        softGlow(g, Math.round(x0), Math.round(y0), Math.round(x1), Math.round(y1), argb);
    }

    /** 实心圆（逐行填充，设计坐标）。 */
    private static void disc(GuiGraphics g, float cx, float cy, float r, int color) {
        if (r <= 0.2f) {
            return;
        }
        int rows = Math.max(2, (int) Math.ceil(r * 2f));
        for (int i = 0; i < rows; i++) {
            float dy = (i + 0.5f) / rows * 2f * r - r;
            float half = (float) Math.sqrt(Math.max(0f, r * r - dy * dy));
            if (half > 0.1f) {
                fillR(g, cx - half, cy - r + (float) i * (2f * r / rows),
                        cx + half, cy - r + (float) (i + 1) * (2f * r / rows), color);
            }
        }
    }

    /** 圆环：沿圆周铺小方块（进度环 / 加载环）。 */
    private static void arc(GuiGraphics g, float cx, float cy, float r, float thick,
                            float startDeg, float sweepDeg, int color) {
        float len = (float) (Math.abs(Math.toRadians(sweepDeg)) * r);
        int steps = Math.max(1, (int) Math.ceil(len / Math.max(0.6f, thick * 0.45f)));
        for (int i = 0; i <= steps; i++) {
            float a = (float) Math.toRadians(startDeg + sweepDeg * (i / (float) steps));
            float x = cx + (float) Math.cos(a) * r;
            float y = cy + (float) Math.sin(a) * r;
            fillR(g, x - thick / 2f, y - thick / 2f, x + thick / 2f, y + thick / 2f, color);
        }
    }

    /** 线段（按步长铺方块；用于矢量小图标：对勾 / 锁 / 关闭）。 */
    private static void line(GuiGraphics g, float x1, float y1, float x2, float y2, float thick, int color) {
        float dx = x2 - x1;
        float dy = y2 - y1;
        float len = (float) Math.sqrt(dx * dx + dy * dy);
        int steps = Math.max(1, (int) Math.ceil(len));
        float t2 = Math.max(1.2f, thick);
        for (int i = 0; i <= steps; i++) {
            float t = i / (float) steps;
            float x = x1 + dx * t;
            float y = y1 + dy * t;
            fillR(g, x - t2 / 2f, y - t2 / 2f, x + t2 / 2f, y + t2 / 2f, color);
        }
    }

    private static void checkMark(GuiGraphics g, float cx, float cy, float s, int color) {
        line(g, cx - 0.42f * s, cy + 0.02f * s, cx - 0.10f * s, cy + 0.34f * s, 1.8f, color);
        line(g, cx - 0.10f * s, cy + 0.34f * s, cx + 0.46f * s, cy - 0.34f * s, 1.8f, color);
    }

    private static void crossMark(GuiGraphics g, float cx, float cy, float s, int color) {
        line(g, cx - 0.35f * s, cy - 0.35f * s, cx + 0.35f * s, cy + 0.35f * s, 1.8f, color);
        line(g, cx + 0.35f * s, cy - 0.35f * s, cx - 0.35f * s, cy + 0.35f * s, 1.8f, color);
    }

    private static void lockIcon(GuiGraphics g, float cx, float cy, float s, int color) {
        box(g, cx - 0.34f * s, cy - 0.05f * s, cx + 0.34f * s, cy + 0.42f * s, 2f, color, color);
        arc(g, cx, cy - 0.08f * s, 0.22f * s, 1.4f, 180f, 180f, color);
    }

    /** 切角按钮（左上 / 右下 9px 切角；逐行渐变填充 + 1px 描边）。 */
    private static void cutButton(GuiGraphics g, float x0, float y0, float x1, float y1, float cut,
                                  int top, int bottom, int border) {
        if (x1 <= x0 || y1 <= y0) {
            return;
        }
        int iy0 = Math.round(y0);
        int iy1 = Math.round(y1);
        int ix0 = Math.round(x0);
        int ix1 = Math.round(x1);
        int ic = Math.round(cut);
        float h = Math.max(1f, iy1 - iy0);
        for (int pass = 0; pass < 2; pass++) {
            int grow = pass == 0 ? 1 : 0;
            for (int y = iy0 - grow; y < iy1 + grow; y++) {
                float t = (y - iy0) / h;
                int col = pass == 0 ? border : lerpArgb(top, bottom, Math.max(0f, Math.min(1f, t)));
                int left = ix0 - grow;
                int right = ix1 + grow;
                int dyTop = y - (iy0 - grow);
                int dyBot = (iy1 - 1 + grow) - y;
                if (dyTop < ic + grow) {
                    left += (ic + grow) - dyTop;
                }
                if (dyBot < ic + grow) {
                    right -= (ic + grow) - dyBot;
                }
                if (right > left) {
                    g.fill(left, y, right, y + 1, col);
                }
            }
        }
    }

    private void panel(GuiGraphics g, ResearchModernLayout.Rect r, float radius, int top, int bottom, int stroke) {
        if (r.w() <= 2 || r.h() <= 2) {
            return;
        }
        int x0 = Math.round(r.x());
        int y0 = Math.round(r.y());
        int x1 = Math.round(r.right());
        int y1 = Math.round(r.bottom());
        fillR(g, x0 + 2, y0 + 4, x1 + 2, y1 + 4, 0x33000000);
        box(g, x0, y0, x1, y1, radius, top, bottom);
        ring(g, x0, y0, x1, y1, radius, stroke);
        if (r.h() > 2 * radius + 4 && r.w() > 2 * radius + 4) {
            fillR(g, x0 + radius, y0 + 1, x1 - radius, y0 + 2, 0x0CFFFFFF);
        }
    }

    // ── 布局 / 控件热区 ─────────────────────────────────────────────────────────

    private void ensureLayout() {
        if (this.scr == null || this.scr.width() != this.width || this.scr.height() != this.height) {
            this.scr = ResearchModernLayout.layout(this.width, this.height, this.tier);
        }
    }

    /** 屏幕逻辑坐标 → 设计坐标。 */
    private double dx(double mx) {
        return mx / this.scr.scale();
    }

    private double dy(double my) {
        return my / this.scr.scale();
    }

    private void scissorOn(GuiGraphics g, ResearchModernLayout.Rect r) {
        float s = this.scr.scale();
        g.enableScissor(Math.round(r.x() * s), Math.round(r.y() * s),
                Math.round(r.right() * s), Math.round(r.bottom() * s));
    }

    // ── 视口变换（设计坐标，相对 canvasBody 左上）──────────────────────────────

    private ResearchModernLayout.Rect body() {
        return this.scr.canvasBody();
    }

    private double sxn(double worldX) {
        ResearchModernLayout.Rect b = body();
        return b.x() + this.offX + worldX * this.zoom;
    }

    private double syn(double worldY) {
        ResearchModernLayout.Rect b = body();
        return b.y() + this.offY + worldY * this.zoom;
    }

    private void fitAll() {
        ResearchModernLayout.Rect b = body();
        double k = Math.max(0.06, Math.min(1.0, Math.min(b.w() / (this.view.worldW() + 30.0),
                b.h() / (this.view.worldH() + 30.0))));
        this.zoom = k;
        this.offX = (b.w() - this.view.worldW() * k) / 2.0;
        this.offY = Math.max(4.0, (b.h() - this.view.worldH() * k) / 2.0);
    }

    private void centerOn(int display, double k) {
        if (display < 0 || display >= this.nodes.size()) {
            return;
        }
        ResearchTreeViewLayout.NodePlace p = this.view.node(this.nodes.get(display).id());
        if (p == null) {
            return;
        }
        ResearchModernLayout.Rect b = body();
        double nz = Math.max(0.06, Math.min(1.8, k));
        this.zoom = nz;
        double wx = p.x() + ResearchTreeViewLayout.CARD_W / 2.0;
        double wy = p.y() + ResearchTreeViewLayout.CARD_H / 2.0;
        this.offX = b.w() / 2.0 - wx * nz;
        this.offY = Math.min(b.h() * 0.42 - wy * nz, 8.0);
    }

    private void zoomAt(double lx, double ly, double factor) {
        double nz = Math.max(0.06, Math.min(1.8, this.zoom * factor));
        double wx = (lx - this.offX) / this.zoom;
        double wy = (ly - this.offY) / this.zoom;
        this.offX = lx - wx * nz;
        this.offY = ly - wy * nz;
        this.zoom = nz;
    }

    private void focusStage(int st) {
        if (st < 0) {
            centerOn(this.sel, Math.max(0.86, this.zoom));
            return;
        }
        if (this.sel >= 0 && this.sel < this.nodes.size()
                && ResearchModernTheme.stageIndex(this.nodes.get(this.sel).stage()) == st) {
            centerOn(this.sel, Math.max(0.86, this.zoom));
            return;
        }
        ResearchTreeViewLayout.StageBand band = null;
        for (ResearchTreeViewLayout.StageBand b : this.view.stageBands()) {
            if (ResearchModernTheme.stageIndex(b.stage()) == st) {
                band = b;
                break;
            }
        }
        if (band == null) {
            return;
        }
        ResearchModernLayout.Rect b = body();
        double k = Math.max(0.3, Math.min(1.8, Math.max(this.zoom, 0.8)));
        double wx = this.view.worldW() / 2.0;
        double wy = band.headerY() + ResearchTreeViewLayout.STAGE_HEAD + 24.0;
        this.zoom = k;
        this.offX = b.w() / 2.0 - wx * k;
        this.offY = 64.0 - wy * k;
    }

    private int hitNode(double mx, double my) {
        ResearchModernLayout.Rect b = body();
        if (!b.contains(mx, my)) {
            return -1;
        }
        double wx = (mx - b.x() - this.offX) / this.zoom;
        double wy = (my - b.y() - this.offY) / this.zoom;
        for (int i = this.view.nodes().size() - 1; i >= 0; i--) {
            ResearchTreeViewLayout.NodePlace p = this.view.nodes().get(i);
            if (wx >= p.x() && wx <= p.x() + ResearchTreeViewLayout.CARD_W
                    && wy >= p.y() && wy <= p.y() + ResearchTreeViewLayout.CARD_H) {
                Integer disp = this.indexById.get(p.id());
                if (disp == null) {
                    return -1;
                }
                if (this.stageFilter >= 0
                        && ResearchModernTheme.stageIndex(this.nodes.get(disp).stage()) != this.stageFilter) {
                    return -1;
                }
                return disp;
            }
        }
        return -1;
    }

    private void sendButton(int buttonId) {
        if (this.minecraft != null && this.minecraft.gameMode != null) {
            this.minecraft.gameMode.handleInventoryButtonClick(this.menu.containerId, buttonId);
        }
    }

    /** 选中可见节点；若当前阶段过滤把目标节点淡化则自动清除过滤（不会选中隐藏节点）。 */
    private void selectNode(int display) {
        if (display < 0 || display >= this.nodes.size() || !isVisibleNode(display)) {
            return;
        }
        if (this.sel != display) {
            this.detailScroll = 0f;
            this.recipesOpen = false;
        }
        this.sel = display;
        if (this.stageFilter >= 0
                && ResearchModernTheme.stageIndex(this.nodes.get(display).stage()) != this.stageFilter) {
            this.stageFilter = -1;
        }
    }

    // ── Screen 生命周期 ─────────────────────────────────────────────────────

    @Override
    protected void init() {
        super.init();
        this.scr = ResearchModernLayout.layout(this.width, this.height, this.tier);
        if (this.sel < 0 || this.sel >= this.nodes.size() || !isVisibleNode(this.sel)) {
            int active = d(ResearchUiLayout.D_ACTIVE);
            int cand = displayIndex(active);
            if (cand > 0 && isVisibleNode(cand)) {
                this.sel = cand;
            } else {
                this.sel = 1;
                for (int i = 1; i < this.nodes.size(); i++) {
                    if (isVisibleNode(i)) {
                        this.sel = i;
                        break;
                    }
                }
            }
        }
        if (this.firstLayout) {
            this.firstLayout = false;
            centerOn(this.sel, 0.86);
        }
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    public void onClose() {
        if (this.minecraft != null && this.minecraft.player != null) {
            this.minecraft.player.closeContainer();
        }
        super.onClose();
    }

    @Override
    public void tick() {
        super.tick();
        this.feHistTick++;
        if (this.feHistTick % 4 == 0 && !this.deskTheme && d(ResearchUiLayout.D_NET_MODE) == 1) {
            int cap = feCap();
            float v = cap <= 0 ? 0f : Math.max(0f, Math.min(1f, d(ResearchUiLayout.D_FE) / (float) cap));
            this.feHist.addLast(v);
            while (this.feHist.size() > 26) {
                this.feHist.removeFirst();
            }
        }
    }

    @Override
    public void renderBackground(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        int w = Math.max(0, this.width);
        int h = Math.max(0, this.height);
        g.fill(0, 0, w, h, this.theme.bg0);
        if (w > 0 && h > 0) {
            g.fillGradient(0, 0, w, h, this.theme.bg0, this.theme.bg1);
        }
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        ensureLayout();
        super.render(g, mouseX, mouseY, partialTick);
        double mx = dx(mouseX);
        double my = dy(mouseY);
        float s = this.scr.scale();
        g.pose().pushPose();
        g.pose().scale(s, s, 1f);
        drawTopBar(g, mx, my);
        drawCanvas(g, mx, my);
        drawDetail(g, mx, my);
        drawStatus(g, mx, my);
        drawQueue(g, mx, my);
        this.hoverNode = this.dragging ? -1 : hitNode(mx, my);
        if (this.hoverNode >= 0 && !hitCanvasControls(mx, my)) {
            drawNodeTooltip(g, this.hoverNode, mx, my);
        }
        g.pose().popPose();
    }

    // ── 顶栏 ────────────────────────────────────────────────────────────────

    private void drawTopBar(GuiGraphics g, double mx, double my) {
        ResearchModernLayout.Rect t = this.scr.top();
        if (t.w() <= 4 || t.h() <= 4) {
            return;
        }
        panel(g, t, 10f, this.theme.panelHi, this.theme.panel, this.theme.stroke);
        // 品牌图标（芯片 / 终端方块）
        float lx = t.x() + 14;
        float ly = t.y() + (t.h() - 34f) / 2f;
        box(g, lx, ly, lx + 34, ly + 34, 8f, 0x14FFFFFF, 0x05FFFFFF);
        ring(g, lx, ly, lx + 34, ly + 34, 8f, this.theme.strokeHi);
        float icx = lx + 17;
        float icy = ly + 17;
        box(g, icx - 6, icy - 6, icx + 6, icy + 6, 2f, this.theme.accent, this.theme.accent);
        ring(g, icx - 6, icy - 6, icx + 6, icy + 6, 2f, this.theme.accent);
        fillR(g, icx - 2.5f, icy - 2.5f, icx + 2.5f, icy + 2.5f, this.theme.bg0);
        for (int k = -1; k <= 1; k++) {
            fillR(g, icx - 9.2f, icy + k * 4.0f - 0.8f, icx - 6.0f, icy + k * 4.0f + 0.8f, this.theme.accent);
            fillR(g, icx + 6.0f, icy + k * 4.0f - 0.8f, icx + 9.2f, icy + k * 4.0f + 0.8f, this.theme.accent);
            fillR(g, icx + k * 4.0f - 0.8f, icy - 9.2f, icx + k * 4.0f + 0.8f, icy - 6.0f, this.theme.accent);
            fillR(g, icx + k * 4.0f - 0.8f, icy + 6.0f, icx + k * 4.0f + 0.8f, icy + 9.2f, this.theme.accent);
        }
        // 标题
        float bx = lx + 44;
        String titleEn;
        String sub;
        if (this.deskTheme) {
            titleEn = tr(PREFIX + "title.desk");
            sub = tr(PREFIX + "subtitle.desk");
        } else if (this.tier == ResearchModernTheme.TIER_T1) {
            titleEn = tr(PREFIX + "ui.title.t1");
            sub = tr(PREFIX + "ui.subtitle.t1");
        } else {
            titleEn = tr(PREFIX + "title");
            sub = tr(PREFIX + "ui.subtitle.t2");
        }
        String machineName = tr(PREFIX + "ui.machine." + (this.deskTheme ? "desk" : this.tier == ResearchModernTheme.TIER_T1 ? "t1" : "t2"));
        String line2 = machineName + " · " + sub;
        float brandW = Math.min(t.w() * 0.44f, Math.max(tw(titleEn, 13.5f), tw(line2, 11f)));
        txt(g, clip(titleEn, brandW, 13.5f), bx, t.y() + 11, this.theme.text, 13.5f);
        txt(g, clip(line2, brandW, 11f), bx, t.y() + 28, this.theme.dim, 11f);

        // 右侧按钮
        ResearchModernLayout.Rect close = this.scr.closeBtn();
        ResearchModernLayout.Rect maint = this.scr.maintBtn();
        boolean closeHov = close.contains(mx, my);
        box(g, close.x(), close.y(), close.right(), close.bottom(), 7f,
                closeHov ? 0x18FFFFFF : 0x0CFFFFFF, 0x05000000);
        ring(g, close.x(), close.y(), close.right(), close.bottom(), 7f,
                closeHov ? this.theme.strokeHi : this.theme.stroke);
        float cs = 10f;
        float ccx = (close.x() + close.right()) / 2f;
        float ccy = (close.y() + close.bottom()) / 2f;
        crossMark(g, ccx, ccy, cs, closeHov ? this.theme.accent : this.theme.text2);

        int redUnits = d(ResearchUiLayout.D_RED_UNITS);
        int warnUnits = d(ResearchUiLayout.D_WARN_UNITS);
        boolean desk = this.deskTheme;
        if (!desk) {
            boolean mHov = maint.contains(mx, my);
            box(g, maint.x(), maint.y(), maint.right(), maint.bottom(), 7f,
                    0x0CFFFFFF, 0x05000000);
            ring(g, maint.x(), maint.y(), maint.right(), maint.bottom(), 7f,
                    redUnits > 0 ? this.theme.bad : (mHov ? this.theme.strokeHi : this.theme.stroke));
            txt(g, tr(PREFIX + "btn.maintenance"), maint.x() + 10, textMidY(maint.y(), maint.h(), 12f),
                    mHov ? this.theme.text : this.theme.text2, 12f);
            int badge = redUnits + warnUnits;
            if (badge > 0) {
                int bc = redUnits > 0 ? this.theme.bad : this.theme.warn;
                disc(g, maint.right() - 11f, maint.y() + 8f, 7f, ResearchModernTheme.argb(bc, 0.22));
                String bt = Integer.toString(badge);
                txtCenter(g, bt, maint.right() - 11f, textMidY(maint.y() + 1f, 14f, 9.5f), bc, 9.5f);
            }
        }
        // 状态胶囊（从右往左排，放得下才画）
        List<String[]> chips = new ArrayList<>();
        List<Integer> kinds = new ArrayList<>();
        double speed = speedMul();
        int qn = d(ResearchUiLayout.D_QUEUE_SIZE);
        int slots = slots();
        if (desk) {
            chips.add(new String[] {tr(PREFIX + "ui.mode.desk"), "2"});
            chips.add(new String[] {tr(PREFIX + "top.chip_cards", d(ResearchUiLayout.D_CARDS)), "0"});
            chips.add(new String[] {tr(PREFIX + "top.chip_desk_power"), "0"});
            chips.add(new String[] {tr(PREFIX + "top.chip_speed", fmt2(speed)), "0"});
            chips.add(new String[] {tr(PREFIX + "top.chip_queue", qn, slots), "0"});
        } else {
            boolean net = d(ResearchUiLayout.D_NET_MODE) == 1;
            int fe = d(ResearchUiLayout.D_FE);
            int cap = feCap();
            int temp = (int) Math.round(ResearchUiLayout.decodeTemp(d(ResearchUiLayout.D_TEMP)));
            int hcap = heatCap();
            int supplyW = d(ResearchUiLayout.D_SUPPLY_W);
            int drawW = d(ResearchUiLayout.D_DRAW_W);
            int ratioPct = d(ResearchUiLayout.D_POWER_RATIO_PCT);
            chips.add(new String[] {tr(PREFIX + (net ? "ui.mode.v6" : "ui.mode.fixed")), "2"});
            if (net) {
                chips.add(new String[] {tr(PREFIX + "top.chip_power", fmt(drawW), fmt(supplyW)),
                        supplyW <= 0 ? "3" : ratioPct < 100 ? "1" : "0"});
            }
            chips.add(new String[] {tr(PREFIX + "top.chip_fe", fmt(fe), fmt(cap)), "0"});
            chips.add(new String[] {tr(PREFIX + "status.temp", temp, hcap), temp > hcap ? "3" : "0"});
            chips.add(new String[] {tr(PREFIX + "top.chip_host",
                    d(ResearchUiLayout.D_CPU_COLS), d(ResearchUiLayout.D_STORAGE_COLS),
                    d(ResearchUiLayout.D_PSU_COLS), d(ResearchUiLayout.D_FAN_COLS)), "0"});
            chips.add(new String[] {tr(PREFIX + "top.chip_speed", fmt2(speed)), "0"});
            chips.add(new String[] {tr(PREFIX + "top.chip_queue", qn, slots), "0"});
        }
        float chipH = 26f;
        float chipY = t.y() + (t.h() - chipH) / 2f;
        float right = (desk ? close.x() : maint.x()) - 8f;
        float leftLimit = bx + brandW + 16f;
        float[] cxArr = new float[chips.size()];
        float[] cwArr = new float[chips.size()];
        boolean[] show = new boolean[chips.size()];
        float cur = right;
        for (int i = chips.size() - 1; i >= 0; i--) {
            String s0 = chips.get(i)[0];
            float w0 = Math.min(tw(s0, 11f) + 18f, 200f);
            float x0 = cur - w0;
            if (x0 >= leftLimit) {
                cxArr[i] = x0;
                cwArr[i] = w0;
                show[i] = true;
                cur = x0 - 6f;
            }
        }
        for (int i = 0; i < chips.size(); i++) {
            if (!show[i]) {
                continue;
            }
            int kind = Integer.parseInt(chips.get(i)[1]);
            int border = kind == 3 ? ResearchModernTheme.argb(this.theme.bad, 0.55)
                    : kind == 1 ? ResearchModernTheme.argb(this.theme.warn, 0.5)
                    : kind == 2 ? this.theme.strokeHi : this.theme.stroke;
            int textCol = kind == 3 ? this.theme.bad : kind == 1 ? this.theme.warn
                    : kind == 2 ? this.theme.accent : this.theme.text2;
            int bg = kind == 3 ? ResearchModernTheme.argb(this.theme.bad, 0.08)
                    : kind == 1 ? ResearchModernTheme.argb(this.theme.warn, 0.07) : 0x0AFFFFFF;
            box(g, cxArr[i], chipY, cxArr[i] + cwArr[i], chipY + chipH, 5f, bg, bg);
            ring(g, cxArr[i], chipY, cxArr[i] + cwArr[i], chipY + chipH, 5f, border);
            txtCenter(g, clip(chips.get(i)[0], cwArr[i] - 12f, 11f), cxArr[i] + cwArr[i] / 2f,
                    textMidY(chipY, chipH, 11f), textCol, 11f);
        }
    }

    // ── 树画布 ────────────────────────────────────────────────────────────────

    private boolean hitCanvasControls(double mx, double my) {
        for (ResearchModernLayout.Rect r : this.stageTabRects) {
            if (r != null && r.contains(mx, my)) {
                return true;
            }
        }
        for (ResearchModernLayout.Rect r : this.zoomRects) {
            if (r != null && r.contains(mx, my)) {
                return true;
            }
        }
        return false;
    }

    private void drawCanvas(GuiGraphics g, double mx, double my) {
        ResearchModernLayout.Rect c = this.scr.canvas();
        if (c.w() <= 4 || c.h() <= 4) {
            return;
        }
        panel(g, c, 10f, this.theme.panelHi, this.theme.panel, this.theme.stroke);
        ResearchModernLayout.Rect head = this.scr.canvasHead();
        ResearchModernLayout.Rect b = this.scr.canvasBody();
        // 画布标题栏
        fillR(g, head.x() + 1, head.bottom() - 1, head.right() - 1, head.bottom(), this.theme.stroke);
        drawCanvasHead(g, head, mx, my);
        // 画布体（背景 + 世界）
        if (b.w() > 4 && b.h() > 4) {
            drawCanvasBody(g, b, mx, my);
        }
    }

    private void drawCanvasHead(GuiGraphics g, ResearchModernLayout.Rect head, double mx, double my) {
        // 树图标
        float ix = head.x() + 14;
        float iy = head.y() + head.h() / 2f;
        fillR(g, ix - 1, iy - 7, ix + 2, iy + 7, this.theme.accent);
        fillR(g, ix + 2, iy - 6, ix + 8, iy - 3, this.theme.accent);
        fillR(g, ix + 2, iy - 1, ix + 8, iy + 2, this.theme.accent);
        fillR(g, ix + 2, iy + 4, ix + 8, iy + 7, this.theme.accent);
        txt(g, tr(PREFIX + "ui.tree"), ix + 14, textMidY(head.y(), head.h(), 11f), this.theme.text2, 11f);
        float x = ix + 14 + tw(tr(PREFIX + "ui.tree"), 11f) + 12f;
        // 阶段页签
        this.stageTabIds.clear();
        this.stageTabRects.clear();
        float tabH = 22f;
        float tabY = head.y() + (head.h() - tabH) / 2f;
        int visibleStages = 0;
        List<Integer> stages = new ArrayList<>();
        for (ResearchTreeViewLayout.StageBand band : this.view.stageBands()) {
            stages.add(ResearchModernTheme.stageIndex(band.stage()));
            visibleStages++;
        }
        List<int[]> tabs = new ArrayList<>();
        tabs.add(new int[] {-1, 1});
        List<String> tabLabels = new ArrayList<>();
        tabLabels.add(tr(PREFIX + "stage.all"));
        for (int st : stages) {
            tabs.add(new int[] {st, 0});
            tabLabels.add(ResearchModernTheme.STAGES[st]);
        }
        for (int i = 0; i < tabs.size(); i++) {
            int st = tabs.get(i)[0];
            String label = tabLabels.get(i);
            boolean on = this.stageFilter == st;
            boolean hov = false;
            float w = tw(label, 11f) + 16f;
            ResearchModernLayout.Rect r = new ResearchModernLayout.Rect(x, tabY, w, tabH);
            hov = r.contains(mx, my);
            if (on) {
                box(g, x, tabY, x + w, tabY + tabH, 4f, this.theme.accent, this.theme.accent);
                txtCenter(g, label, x + w / 2f, textMidY(tabY, tabH, 11f), 0xFF0A1018, 11f);
            } else {
                box(g, x, tabY, x + w, tabY + tabH, 4f, hov ? 0x14FFFFFF : 0x08000000, 0x08000000);
                ring(g, x, tabY, x + w, tabY + tabH, 4f, this.theme.stroke);
                txtCenter(g, label, x + w / 2f, textMidY(tabY, tabH, 11f),
                        hov ? this.theme.text : this.theme.dim, 11f);
            }
            this.stageTabIds.add(st);
            this.stageTabRects.add(r);
            x += w + 3f;
        }
        // 当前阶段标签（画布标题栏常驻）
        x += 6f;
        ResearchTreeViewLayout.StageBand curBand = currentBand();
        if (curBand != null) {
            int st = ResearchModernTheme.stageIndex(curBand.stage());
            int col = ResearchModernTheme.STAGE_COLOR[st];
            float tagH = 24f;
            float tagY = head.y() + (head.h() - tagH) / 2f;
            String sb = curBand.stage();
            float sbW = tw(sb, 10f) + 10f;
            String zh = stageZh(st);
            String cnt = tr(PREFIX + "lane.count", curBand.count());
            float tagW = sbW + 6f + tw(zh, 12f) + 6f + tw(cnt, 10f) + 16f;
            box(g, x, tagY, x + tagW, tagY + tagH, 5f, 0x38000000, 0x38000000);
            ring(g, x, tagY, x + tagW, tagY + tagH, 5f, this.theme.stroke);
            box(g, x + 3, tagY + 4, x + 3 + sbW, tagY + tagH - 4, 3f, col, col);
            txtCenter(g, sb, x + 3 + sbW / 2f, textMidY(tagY + 4, tagH - 8, 10f), 0xFF0A1018, 10f);
            txt(g, zh, x + 3 + sbW + 6f, textMidY(tagY, tagH, 12f), this.theme.text, 12f);
            txt(g, cnt, x + 3 + sbW + 6f + tw(zh, 12f) + 6f, textMidY(tagY, tagH, 10f), this.theme.dim, 10f);
            x += tagW + 6f;
        }
        // 分级胶囊
        String tierText = tr(PREFIX + "ui.tier_chip", ResearchModernTheme.tierLabel(this.tier),
                this.view.visibleIds().size(), this.nodes.size(), ResearchModernTheme.maxStage(this.tier));
        float tcH = 24f;
        float tcY = head.y() + (head.h() - tcH) / 2f;
        float tcW = tw(tierText, 11f) + 16f;
        if (x + tcW < head.right() - 240f) {
            box(g, x, tcY, x + tcW, tcY + tcH, 5f, 0x0CFFFFFF, 0x0AFFFFFF);
            ring(g, x, tcY, x + tcW, tcY + tcH, 5f, this.theme.strokeHi);
            txtCenter(g, tierText, x + tcW / 2f, textMidY(tcY, tcH, 11f), this.theme.accent, 11f);
        }
        // 右侧缩放组
        float zH = 24f;
        float zY = head.y() + (head.h() - zH) / 2f;
        float zRight = head.right() - 10f;
        String[] zLabels = {tr(PREFIX + "zoom.out"), fmtPct(), tr(PREFIX + "zoom.in"),
                tr(PREFIX + "zoom.fit"), tr(PREFIX + "zoom.focus")};
        float[] zW = new float[5];
        zW[0] = 24f;
        zW[1] = Math.max(40f, tw(zLabels[1], 11f) + 10f);
        zW[2] = 24f;
        zW[3] = Math.max(46f, tw(zLabels[3], 11f) + 14f);
        zW[4] = Math.max(46f, tw(zLabels[4], 11f) + 14f);
        float fx = zRight - zW[4];
        this.zoomRects[3] = new ResearchModernLayout.Rect(zRight - zW[4] - zW[3] - 4f, zY, zW[3], zH);
        this.zoomRects[2] = new ResearchModernLayout.Rect(this.zoomRects[3].x() - 4f - zW[2], zY, zW[2], zH);
        float groupX = this.zoomRects[2].x() - 4f - zW[1] - zW[0] - 2f;
        this.zoomRects[0] = new ResearchModernLayout.Rect(groupX, zY, zW[0], zH);
        // 缩放组底
        box(g, groupX, zY, this.zoomRects[2].right(), zY + zH, 5f, 0x22000000, 0x22000000);
        ring(g, groupX, zY, this.zoomRects[2].right(), zY + zH, 5f, this.theme.stroke);
        drawMiniButton(g, this.zoomRects[0], zLabels[0], mx, my, 11f, false);
        txtCenter(g, zLabels[1], (this.zoomRects[0].right() + this.zoomRects[2].x()) / 2f,
                textMidY(zY, zH, 11f), this.theme.text2, 11f);
        drawMiniButton(g, this.zoomRects[2], zLabels[2], mx, my, 11f, false);
        drawMiniButton(g, this.zoomRects[3], zLabels[3], mx, my, 11f, true);
        drawMiniButton(g, this.zoomRects[4], zLabels[4], mx, my, 11f, true);
        this.zoomRects[0] = new ResearchModernLayout.Rect(groupX, zY, zW[0], zH);
    }

    private String fmtPct() {
        return Math.round(this.zoom * 100) + "%";
    }

    private void drawMiniButton(GuiGraphics g, ResearchModernLayout.Rect r, String label,
                                double mx, double my, float size, boolean framed) {
        if (r == null) {
            return;
        }
        boolean hov = r.contains(mx, my);
        if (framed) {
            box(g, r.x(), r.y(), r.right(), r.bottom(), 5f, 0x22000000, 0x22000000);
            ring(g, r.x(), r.y(), r.right(), r.bottom(), 5f, this.theme.stroke);
        } else if (hov) {
            box(g, r.x(), r.y(), r.right(), r.bottom(), 4f, 0x14FFFFFF, 0x0AFFFFFF);
        }
        txtCenter(g, label, (r.x() + r.right()) / 2f, textMidY(r.y(), r.h(), size),
                hov ? this.theme.text : this.theme.text2, size);
    }

    private ResearchTreeViewLayout.StageBand currentBand() {
        if (this.stageFilter >= 0) {
            for (ResearchTreeViewLayout.StageBand b : this.view.stageBands()) {
                if (ResearchModernTheme.stageIndex(b.stage()) == this.stageFilter) {
                    return b;
                }
            }
        }
        ResearchModernLayout.Rect b = body();
        if (b.h() <= 0) {
            return this.view.stageBands().isEmpty() ? null : this.view.stageBands().get(0);
        }
        double wy = (-this.offY + b.h() * 0.42) / this.zoom;
        ResearchTreeViewLayout.StageBand cur = this.view.stageBands().isEmpty() ? null
                : this.view.stageBands().get(0);
        for (ResearchTreeViewLayout.StageBand band : this.view.stageBands()) {
            if (band.headerY() <= wy) {
                cur = band;
            }
        }
        return cur;
    }

    private void drawCanvasBody(GuiGraphics g, ResearchModernLayout.Rect b, double mx, double my) {
        scissorOn(g, b);
        // 背景：底渐变 + 网格 / 木纹
        g.fillGradient(Math.round(b.x()), Math.round(b.y()), Math.round(b.right()), Math.round(b.bottom()),
                ResearchModernTheme.argb(this.theme.bg0, 0.92), ResearchModernTheme.argb(this.theme.bg1, 0.92));
        if (this.deskTheme) {
            for (float gx = b.x() + 11f; gx < b.right(); gx += 27f) {
                fillR(g, gx, b.y(), gx + 2f, b.bottom(), 0x0CE6B95A);
                fillR(g, gx + 2f, b.y(), gx + 3f, b.bottom(), 0x18000000);
            }
        } else {
            float step = 30f;
            for (float gx = b.x(); gx < b.right(); gx += step) {
                fillR(g, gx, b.y(), gx + 1f, b.bottom(), 0x0A82B4E6);
            }
            for (float gy = b.y(); gy < b.bottom(); gy += step) {
                fillR(g, b.x(), gy, b.right(), gy + 1f, 0x0A82B4E6);
            }
        }
        // 阶段带底板 + 行背景（世界坐标）
        g.pose().pushPose();
        g.pose().translate(b.x() + this.offX, b.y() + this.offY, 0f);
        g.pose().scale((float) this.zoom, (float) this.zoom, 1f);
        drawWorldBands(g);
        g.pose().popPose();
        // 连线（屏幕像素恒定粗细，设计坐标）
        drawEdges(g, b);
        // 卡片（世界坐标缩放）
        g.pose().pushPose();
        g.pose().translate(b.x() + this.offX, b.y() + this.offY, 0f);
        g.pose().scale((float) this.zoom, (float) this.zoom, 1f);
        drawCards(g);
        g.pose().popPose();
        g.disableScissor();
        // 小地图
        drawMinimap(g, mx, my);
    }

    private void drawWorldBands(GuiGraphics g) {
        double w = this.view.worldW();
        for (ResearchTreeViewLayout.StageBand band : this.view.stageBands()) {
            int st = ResearchModernTheme.stageIndex(band.stage());
            int col = ResearchModernTheme.STAGE_COLOR[st];
            boolean dim = this.stageFilter >= 0 && this.stageFilter != st;
            float dimF = dim ? 0.3f : 1f;
            float x0 = 0f;
            float x1 = (float) w;
            float y0 = (float) band.headerY();
            float y1 = y0 + ResearchTreeViewLayout.STAGE_HEAD;
            fillR(g, x0, y0, x1, y1, ResearchModernTheme.argb(col, 0.12 * dimF));
            fillR(g, x0, y0, x0 + (float) w * 0.46f, y1, ResearchModernTheme.argb(col, 0.10 * dimF));
            fillR(g, x0, y0, x1, y0 + 1f, ResearchModernTheme.argb(col, 0.5 * dimF));
            fillR(g, x0, y1 - 1f, x1, y1, ResearchModernTheme.argb(col, 0.5 * dimF));
            // P 徽章
            String sb = band.stage();
            float sbW = 30f;
            fillR(g, x0 + 20f, y0 + 14f, x0 + 20f + sbW, y0 + 36f, ResearchModernTheme.argb(col, dimF));
            txtCenter(g, sb, x0 + 20f + sbW / 2f, textMidY(y0 + 14f, 22f, 13f), 0xFF0A1017,
                    ResearchModernTheme.argb(col, 1.0));
            txt(g, stageZh(st), x0 + 60f, textMidY(y0 + 10f, 30f, 16f),
                    ResearchModernTheme.argb(this.theme.text, dimF), 16f);
            txt(g, ResearchModernTheme.STAGE_EN[st], x0 + 60f + tw(stageZh(st), 16f) + 12f,
                    textMidY(y0 + 10f, 30f, 10f), ResearchModernTheme.argb(this.theme.dim, dimF), 10f);
            txtRight(g, tr(PREFIX + "lane.count", band.count()), x1 - 22f,
                    textMidY(y0 + 10f, 30f, 11f), ResearchModernTheme.argb(this.theme.dim, dimF), 11f);
        }
        // 行间细线 + 左侧深度标尺
        List<ResearchTreeViewLayout.RowInfo> rows = this.view.rows();
        for (int i = 0; i < rows.size(); i++) {
            ResearchTreeViewLayout.RowInfo r = rows.get(i);
            if (!r.first()) {
                ResearchTreeViewLayout.RowInfo prev = rows.get(i - 1);
                double ly = (prev.y() + ResearchTreeViewLayout.CARD_H + r.y()) / 2.0;
                fillR(g, 0f, (float) ly, (float) w, (float) ly + 1f, 0x0DFFFFFF);
            }
            String lab = String.format(Locale.ROOT, "%02d", r.col());
            txtRight(g, lab, 52f, (float) (r.y() + ResearchTreeViewLayout.CARD_H / 2.0 - 6.0),
                    ResearchModernTheme.argb(this.theme.dim, 0.65), 10f);
        }
    }

    private void drawEdges(GuiGraphics g, ResearchModernLayout.Rect b) {
        int selId = this.sel;
        String selNodeId = selId >= 0 && selId < this.nodes.size() ? this.nodes.get(selId).id() : "";
        // 优先级：暗/锁定 1 → 已完成 2 → 可研 3 → 研究/排队 4 → 选中 5
        List<int[]> order = new ArrayList<>(this.view.edges().size());
        String[] stateByDisplay = new String[this.nodes.size()];
        for (int i = 0; i < stateByDisplay.length; i++) {
            stateByDisplay[i] = isVisibleNode(i) ? stateOf(i) : "locked";
        }
        for (int ei = 0; ei < this.view.edges().size(); ei++) {
            ResearchTreeViewLayout.EdgeView e = this.view.edges().get(ei);
            Integer toDisp = this.indexById.get(e.to());
            Integer fromDisp = this.indexById.get(e.from());
            String st = toDisp == null ? "locked" : stateByDisplay[toDisp];
            int prio = 1;
            if (e.from().equals(selNodeId) || e.to().equals(selNodeId)) {
                prio = 5;
            } else if ("doing".equals(st) || "queued".equals(st)) {
                prio = 4;
            } else if ("ready".equals(st)) {
                prio = 3;
            } else if ("done".equals(st)) {
                prio = 2;
            }
            order.add(new int[] {prio, ei});
        }
        order.sort((x, y) -> Integer.compare(x[0], y[0]));
        for (int[] or : order) {
            int prio = or[0];
            ResearchTreeViewLayout.EdgeView e = this.view.edges().get(or[1]);
            boolean dimStage = false;
            if (this.stageFilter >= 0) {
                Integer fd = this.indexById.get(e.from());
                Integer td = this.indexById.get(e.to());
                dimStage = fd == null || td == null
                        || ResearchModernTheme.stageIndex(this.nodes.get(fd).stage()) != this.stageFilter
                        || ResearchModernTheme.stageIndex(this.nodes.get(td).stage()) != this.stageFilter;
            }
            int col;
            float w;
            boolean glowLayer = false;
            if (prio == 5) {
                col = this.theme.accent2;
                w = 2.6f;
                glowLayer = true;
            } else if (prio == 4) {
                col = this.theme.accent2;
                w = 2.0f;
                glowLayer = true;
            } else if (prio == 3) {
                col = ResearchModernTheme.argb(this.theme.accent, 0.62);
                w = 1.5f;
            } else if (prio == 2) {
                col = ResearchModernTheme.argb(this.theme.good, 0.52);
                w = 1.5f;
            } else {
                col = ResearchModernTheme.argb(this.theme.text2, 0.24);
                w = 1.3f;
            }
            if (dimStage) {
                col = ResearchModernTheme.argb(col, 0.08);
                glowLayer = false;
            }
            if (glowLayer) {
                drawEdgePass(g, b, e, w * 4.0f, ResearchModernTheme.argb(col, 0.14));
            }
            drawEdgePass(g, b, e, w, col);
        }
    }

    private void drawEdgePass(GuiGraphics g, ResearchModernLayout.Rect b, ResearchTreeViewLayout.EdgeView e,
                              float width, int color) {
        double ox = b.x() + this.offX;
        double oy = b.y() + this.offY;
        for (ResearchTreeViewLayout.Seg s : e.segs()) {
            double x1 = ox + s.x1() * this.zoom;
            double y1 = oy + s.y1() * this.zoom;
            double x2 = ox + s.x2() * this.zoom;
            double y2 = oy + s.y2() * this.zoom;
            if (s.vertical()) {
                if (x1 < b.x() - width || x1 > b.right() + width) {
                    continue;
                }
                fillR(g, (float) x1 - width / 2f, (float) Math.min(y1, y2) - width / 2f,
                        (float) x1 + width / 2f, (float) Math.max(y1, y2) + width / 2f, color);
            } else {
                if (y1 < b.y() - width || y1 > b.bottom() + width) {
                    continue;
                }
                fillR(g, (float) Math.min(x1, x2) - width / 2f, (float) y1 - width / 2f,
                        (float) Math.max(x1, x2) + width / 2f, (float) y1 + width / 2f, color);
            }
        }
    }

    private void drawCards(GuiGraphics g) {
        boolean showText = this.zoom * ResearchTreeViewLayout.CARD_W >= 90.0;
        boolean showIcon = this.zoom * ResearchTreeViewLayout.CARD_W >= 40.0;
        for (ResearchTreeViewLayout.NodePlace p : this.view.nodes()) {
            Integer dispObj = this.indexById.get(p.id());
            if (dispObj == null) {
                continue;
            }
            int i = dispObj;
            drawNodeCard(g, i, p, showIcon, showText);
        }
    }

    private void drawNodeCard(GuiGraphics g, int i, ResearchTreeViewLayout.NodePlace p, boolean showIcon,
                              boolean showText) {
        ResearchTreeViewLayout.NodePlace place = p;
        ResearchNode node = this.nodes.get(i);
        String st = stateOf(i);
        boolean paused = isPausedState(i, st);
        boolean selected = i == this.sel;
        boolean hovered = i == this.hoverNode && !selected;
        boolean dim = isStageDim(i);
        float dimF = dim ? 0.12f : 1f;
        int laneCol = laneOf(i).color();
        float x0 = (float) place.x();
        float y0 = (float) place.y();
        float x1 = x0 + ResearchTreeViewLayout.CARD_W;
        float y1 = y0 + ResearchTreeViewLayout.CARD_H;
        float lockedF = "locked".equals(st) ? 0.62f : 1f;
        float opacity = dimF * lockedF;

        int top = "done".equals(st) ? this.theme.cardDone1 : this.theme.cardBg1;
        int bot = "done".equals(st) ? this.theme.cardDone2 : this.theme.cardBg2;
        boolean tiny = this.zoom * ResearchTreeViewLayout.CARD_W < 40.0;
        if (tiny) {
            // 全览远景：只画色块 + 选中框（避免 63 张小卡的圆角/柔光开销）
            fillR(g, (float) place.x(), (float) place.y(), (float) place.x() + ResearchTreeViewLayout.CARD_W,
                    (float) place.y() + ResearchTreeViewLayout.CARD_H,
                    ResearchModernTheme.alpha(top, opacity));
            if (selected) {
                fillR(g, (float) place.x() - 4, (float) place.y() - 4,
                        (float) place.x() + ResearchTreeViewLayout.CARD_W + 4,
                        (float) place.y() + ResearchTreeViewLayout.CARD_H + 4,
                        ResearchModernTheme.alpha(this.theme.accent2, 0.8 * dimF));
            }
            return;
        }
        if (selected) {
            glow(g, x0 - 6, y0 - 6, x1 + 6, y1 + 6, ResearchModernTheme.argb(this.theme.accent2, 0.30 * dimF));
        } else if (paused) {
            glow(g, x0 - 4, y0 - 4, x1 + 4, y1 + 4, ResearchModernTheme.argb(this.theme.bad, 0.45 * dimF));
        } else if ("doing".equals(st)) {
            glow(g, x0 - 4, y0 - 4, x1 + 4, y1 + 4, ResearchModernTheme.argb(this.theme.accent2, 0.32 * dimF));
        } else if ("ready".equals(st)) {
            glow(g, x0 - 4, y0 - 4, x1 + 4, y1 + 4, ResearchModernTheme.argb(this.theme.glow, 0.8 * dimF));
        } else if (hovered) {
            glow(g, x0 - 3, y0 - 3, x1 + 3, y1 + 3, ResearchModernTheme.argb(this.theme.strokeHi, 0.4 * dimF));
        }
        box(g, x0, y0, x1, y1, 8f, ResearchModernTheme.alpha(top, opacity),
                ResearchModernTheme.alpha(bot, opacity));
        if (selected) {
            ring2(g, x0 - 2, y0 - 2, x1 + 2, y1 + 2, 10f, ResearchModernTheme.alpha(this.theme.accent2, dimF));
        } else if (paused) {
            ring(g, x0, y0, x1, y1, 8f, ResearchModernTheme.alpha(this.theme.bad, dimF));
        } else if ("doing".equals(st)) {
            ring(g, x0, y0, x1, y1, 8f, ResearchModernTheme.alpha(this.theme.accent2, dimF));
        } else if ("ready".equals(st)) {
            ring(g, x0, y0, x1, y1, 8f, ResearchModernTheme.alpha(this.theme.accent, dimF));
        } else if ("queued".equals(st)) {
            ring(g, x0, y0, x1, y1, 8f, ResearchModernTheme.argb(this.theme.accent2, 0.55 * dimF));
        } else if ("done".equals(st)) {
            ring(g, x0, y0, x1, y1, 8f, ResearchModernTheme.argb(this.theme.good, 0.38 * dimF));
        } else {
            ring(g, x0, y0, x1, y1, 8f, ResearchModernTheme.alpha(this.theme.stroke, dimF));
        }
        // 分支色条
        fillR(g, x0 + 1f, y0 + 10f, x0 + 4f, y1 - 10f, ResearchModernTheme.argb(laneCol, 0.85 * dimF));
        // 图标盒
        float iconBox = 38f;
        float ibx = x0 + 10f;
        float iby = y0 + (ResearchTreeViewLayout.CARD_H - iconBox) / 2f;
        if (showIcon) {
            box(g, ibx, iby, ibx + iconBox, iby + iconBox, 7f,
                    ResearchModernTheme.argb(0xFFD2E6FF, 0.10 * opacity),
                    ResearchModernTheme.argb(0xFF000000, 0.16 * opacity));
            ring(g, ibx, iby, ibx + iconBox, iby + iconBox, 7f, 0x24FFFFFF);
            drawNodeIcon(g, i, ibx + 3f, iby + 3f, 32f, laneCol, dimF * lockedF);
        }
        // 文本
        float textX = x0 + 10f + iconBox + 10f;
        float textRight = x1 - 46f;
        float maxW = textRight - textX;
        if (showText && maxW > 12f) {
            int titleCol = ResearchModernTheme.withAlpha("locked".equals(st) ? this.theme.dim : this.theme.text, opacity);
            txt(g, clip(ResearchText.titleString(node), maxW, 14f), textX, y0 + 17f, titleCol, 14f);
            String cost = node.root() ? tr(PREFIX + "ui.root_cost") : tr(PREFIX + "ui.card_cost", node.cards(), node.seconds());
            txt(g, clip(cost, maxW, 10.5f), textX, y0 + 38f, ResearchModernTheme.withAlpha(this.theme.dim, opacity), 10.5f);
        }
        // 状态圆
        float stCx = x1 - 26f;
        float stCy = y0 + ResearchTreeViewLayout.CARD_H / 2f + 2f;
        float stR = 13f;
        if ("done".equals(st)) {
            disc(g, stCx, stCy, stR, ResearchModernTheme.argb(this.theme.good, 0.14 * dimF));
            arc(g, stCx, stCy, stR - 0.5f, 1.2f, 0f, 360f, ResearchModernTheme.argb(this.theme.good, 0.35 * dimF));
            checkMark(g, stCx, stCy, 13f, ResearchModernTheme.withAlpha(this.theme.good, dimF));
        } else if ("ready".equals(st)) {
            float pulse = (float) (0.5 + 0.5 * Math.sin(System.currentTimeMillis() / 400.0));
            disc(g, stCx, stCy, 8f + pulse * 2f, ResearchModernTheme.argb(this.theme.accent, 0.28 * dimF * pulse));
            disc(g, stCx, stCy, 4.6f, ResearchModernTheme.withAlpha(this.theme.accent, dimF));
        } else if ("doing".equals(st) || "queued".equals(st)) {
            int sc = paused ? this.theme.bad : this.theme.accent2;
            disc(g, stCx, stCy, stR, ResearchModernTheme.argb(sc, 0.12 * dimF));
            arc(g, stCx, stCy, stR - 0.5f, 1.2f, 0f, 360f, ResearchModernTheme.argb(sc, 0.42 * dimF));
            if ("doing".equals(st)) {
                int pct = d(ResearchUiLayout.D_PROGRESS) / 10;
                txtCenter(g, pct + "%", stCx, textMidY(stCy - 8f, 16f, 9.5f),
                        ResearchModernTheme.withAlpha(sc, dimF), 9.5f);
            } else {
                int qpos = queueIndexOf(i);
                String qn = qpos >= 0 ? Integer.toString(qpos + 1) : "·";
                box(g, stCx - 8f, stCy - 8f, stCx + 8f, stCy + 8f, 4f,
                        ResearchModernTheme.argb(this.theme.accent2, 0.20 * dimF),
                        ResearchModernTheme.argb(this.theme.accent2, 0.10 * dimF));
                txtCenter(g, qn, stCx, textMidY(stCy - 8f, 16f, 10f),
                        ResearchModernTheme.withAlpha(this.theme.accent2, dimF), 10f);
            }
        } else {
            arc(g, stCx, stCy, stR - 0.5f, 1.1f, 0f, 360f, ResearchModernTheme.argb(0xFFFFFF, 0.08 * dimF));
            lockIcon(g, stCx, stCy, 14f, ResearchModernTheme.withAlpha(this.theme.dim, dimF));
        }
        // 队首进度条（doing）
        if ("doing".equals(st)) {
            int active = d(ResearchUiLayout.D_ACTIVE);
            if (active >= 0 && displayIndex(active) == i) {
                double pr = ResearchUiLayout.decodeProgress(d(ResearchUiLayout.D_PROGRESS));
                float bx0 = x0 + 8f + iconBox + 12f;
                float bx1 = x1 - 12f;
                float by = y1 - 6f;
                if (bx1 > bx0 + 8f) {
                    fillR(g, bx0, by, bx1, by + 3f, 0x14FFFFFF);
                    int fc = paused ? this.theme.bad : this.theme.accent2;
                    fillR(g, bx0, by, bx0 + (float) ((bx1 - bx0) * Math.max(0.0, Math.min(1.0, pr))), by + 3f, fc);
                }
            }
        }
    }

    private void drawNodeIcon(GuiGraphics g, int display, float x, float y, float size, int accent, float dimF) {
        ResourceLocation rl = this.iconRl[display];
        if (rl != null) {
            int th = this.iconTexH[display];
            float sc = dimF >= 0.5f ? 1f : 0.7f;
            if (sc == 1f) {
                g.pose().pushPose();
                g.pose().translate(x, y, 0f);
                g.pose().scale(size / 16f, size / 16f, 1f);
                g.blit(rl, 0, 0, 16, 16, 0f, 0f, 16, 16, 16, th);
                g.pose().popPose();
            } else {
                // 锁定 / 淡化时不渲染贴图（按设计稿降低图标透明度由背景承担）
                String gl = this.glyphs[display];
                txtCenter(g, gl, x + size / 2f, textMidY(y, size, size * 0.6f),
                        ResearchModernTheme.argb(accent, 0.6 * dimF), size * 0.6f);
            }
        } else {
            String gl = this.glyphs[display];
            txtCenter(g, gl, x + size / 2f, textMidY(y, size, size * 0.6f),
                    ResearchModernTheme.withAlpha(accent, dimF), size * 0.6f);
        }
    }

    private void drawMinimap(GuiGraphics g, double mx, double my) {
        ResearchModernLayout.Rect mm = this.scr.minimap();
        if (mm.w() <= 10 || mm.h() <= 10) {
            return;
        }
        box(g, mm.x(), mm.y(), mm.right(), mm.bottom(), 8f,
                ResearchModernTheme.argb(0xFF050B14, 0.86), ResearchModernTheme.argb(0xFF050B14, 0.86));
        ring(g, mm.x(), mm.y(), mm.right(), mm.bottom(), 8f, this.theme.stroke);
        float pad = 4f;
        float aw = mm.w() - 2 * pad;
        float ah = mm.h() - 2 * pad;
        float sc = Math.min(aw / (float) this.view.worldW(), ah / (float) this.view.worldH());
        this.mmScale = sc;
        this.mmOffX = mm.x() + pad + (aw - (float) this.view.worldW() * sc) / 2f;
        this.mmOffY = mm.y() + pad + (ah - (float) this.view.worldH() * sc) / 2f;
        scissorOn(g, mm);
        for (ResearchTreeViewLayout.StageBand band : this.view.stageBands()) {
            fillR(g, this.mmOffX, this.mmOffY + (float) band.headerY() * sc,
                    this.mmOffX + (float) this.view.worldW() * sc,
                    this.mmOffY + (float) (band.headerY() + ResearchTreeViewLayout.STAGE_HEAD) * sc,
                    0x2EFFFFFF);
        }
        for (ResearchTreeViewLayout.NodePlace p : this.view.nodes()) {
            Integer disp = this.indexById.get(p.id());
            int col = ResearchModernTheme.argb(this.theme.text2, 0.3);
            if (disp != null) {
                String st = stateOf(disp);
                if ("done".equals(st)) {
                    col = ResearchModernTheme.argb(this.theme.good, 0.8);
                } else if ("ready".equals(st)) {
                    col = this.theme.accent;
                } else if ("doing".equals(st) || "queued".equals(st)) {
                    col = this.theme.accent2;
                }
            }
            float rx = this.mmOffX + (float) p.x() * sc;
            float ry = this.mmOffY + (float) p.y() * sc;
            fillR(g, rx, ry, rx + Math.max(1.5f, ResearchTreeViewLayout.CARD_W * sc),
                    ry + Math.max(1f, ResearchTreeViewLayout.CARD_H * sc), col);
        }
        // 当前视口框
        ResearchModernLayout.Rect b = body();
        float vx = this.mmOffX + (float) ((-this.offX / this.zoom) * sc);
        float vy = this.mmOffY + (float) ((-this.offY / this.zoom) * sc);
        float vw = (float) (b.w() / this.zoom * sc);
        float vh = (float) (b.h() / this.zoom * sc);
        ring(g, vx, vy, vx + vw, vy + vh, 2f, this.theme.accent2);
        g.disableScissor();
    }

    // ── 详情面板 ────────────────────────────────────────────────────────────

    private void drawDetail(GuiGraphics g, double mx, double my) {
        ResearchModernLayout.Rect r = this.scr.detail();
        this.actionRect = null;
        this.actionKind = null;
        this.preChips.clear();
        this.recipeToggleRect = null;
        this.detailContentRect = null;
        if (r.w() <= 4 || r.h() <= 4) {
            return;
        }
        panel(g, r, 10f, this.theme.panelHi, this.theme.panel, this.theme.stroke);
        if (this.sel < 0 || this.sel >= this.nodes.size() || !isVisibleNode(this.sel)) {
            return;
        }
        ResearchNode node = this.nodes.get(this.sel);
        ResearchUiLayout.Lane lane = laneOf(this.sel);
        String st = stateOf(this.sel);
        boolean paused = isPausedState(this.sel, st);
        float padX = 14f;
        float x0 = r.x() + padX;
        float right = r.right() - padX;
        float padTop = 10f;
        float btnH = 36f;
        float btnY = r.bottom() - 12f - btnH;
        float contentTop = r.y() + padTop;
        float contentBottom = btnY - 8f;
        this.detailContentRect = new ResearchModernLayout.Rect(x0, contentTop, right - x0, contentBottom - contentTop);
        scissorOn(g, new ResearchModernLayout.Rect(r.x() + 1, contentTop, r.w() - 2, contentBottom - contentTop));

        float y = contentTop - this.detailScroll;
        // 顶行：分支点 + 分支名 + 阶段 / R 档 + #序号
        disc(g, x0 + 3.5f, y + 8f, 3.5f, lane.color());
        txt(g, laneText(lane), x0 + 12f, textMidY(y, 16f, 11f), this.theme.dim, 11f);
        float px = x0 + 12f + tw(laneText(lane), 11f) + 6f;
        String stage = node.stage();
        float pillW = tw(stage, 10f) + 12f;
        box(g, px, y + 1f, px + pillW, y + 17f, 4f,
                ResearchModernTheme.argb(this.theme.accent, 0.10), ResearchModernTheme.argb(this.theme.accent, 0.05));
        ring(g, px, y + 1f, px + pillW, y + 17f, 4f, this.theme.strokeHi);
        txtCenter(g, stage, px + pillW / 2f, textMidY(y + 1f, 16f, 10f), this.theme.accent, 10f);
        px += pillW + 5f;
        String rk = "R" + node.rank();
        float rkW = tw(rk, 10f) + 12f;
        box(g, px, y + 1f, px + rkW, y + 17f, 4f, 0x0EFFFFFF, 0x0AFFFFFF);
        ring(g, px, y + 1f, px + rkW, y + 17f, 4f, this.theme.stroke);
        txtCenter(g, rk, px + rkW / 2f, textMidY(y + 1f, 16f, 10f), this.theme.text2, 10f);
        txtRight(g, String.format(Locale.ROOT, "#%02d", this.sel + 1), right, textMidY(y, 16f, 11f),
                this.theme.dim, 11f);
        y += 22f;
        // 标题 + 状态徽章
        String badge;
        int badgeCol;
        boolean badgeSolid = false;
        if ("done".equals(st)) {
            badge = tr(PREFIX + "state.done");
            badgeCol = this.theme.good;
        } else if ("doing".equals(st) && paused) {
            badge = tr(PREFIX + "btn.paused", faultName(activeFault()));
            badgeCol = this.theme.bad;
        } else if ("doing".equals(st)) {
            badge = tr(PREFIX + "state.doing", d(ResearchUiLayout.D_PROGRESS) / 10);
            badgeCol = this.theme.accent2;
        } else if ("queued".equals(st)) {
            int qp = queueIndexOf(this.sel);
            badge = qp >= 0 ? tr(PREFIX + "state.queued_pos", qp + 1) : tr(PREFIX + "state.queued");
            badgeCol = this.theme.accent2;
        } else if ("ready".equals(st)) {
            badge = tr(PREFIX + "state.ready");
            badgeCol = 0xFF10161C;
            badgeSolid = true;
        } else {
            badge = tr(PREFIX + "state.locked");
            badgeCol = this.theme.dim;
        }
        float badgeH = 22f;
        float badgeW = tw(badge, 11f) + 16f;
        float badgeR = badgeW;
        String title = ResearchText.titleString(node);
        String titleClip = clip(title, Math.max(20f, right - x0 - badgeW - 10f), 20f);
        txt(g, titleClip.isEmpty() ? firstGlyph(title) : titleClip, x0, y, this.theme.text, 20f);
        box(g, right - badgeW, y + 2f, right, y + 2f + badgeH, 4f,
                badgeSolid ? badgeCol : ResearchModernTheme.argb(badgeCol, 0.10),
                badgeSolid ? badgeCol : ResearchModernTheme.argb(badgeCol, 0.05));
        ring(g, right - badgeW, y + 2f, right, y + 2f + badgeH, 4f,
                badgeSolid ? badgeCol : ResearchModernTheme.argb(badgeCol, 0.45));
        txtCenter(g, clip(badge, badgeW - 10f, 11f), right - badgeW / 2f, textMidY(y + 2f, badgeH, 11f),
                badgeSolid ? 0xFF10161C : badgeCol, 11f);
        y += 27f;
        // 副题
        String sub = ResearchText.subString(node);
        if (!sub.isEmpty()) {
            txt(g, clip(sub, right - x0, 12f), x0, y, this.theme.text2, 12f);
            y += 17f;
        }
        // 说明（2 行）+ 关键材料
        List<String> descLines = wrapText(ResearchText.descString(node), right - x0, 2, 12f);
        for (String dl : descLines) {
            txt(g, dl, x0, y, ResearchModernTheme.withAlpha(this.theme.text2, 0.88), 12f);
            y += 16f;
        }
        if (node.gate() != null && !node.gate().isEmpty()) {
            String key = tr(PREFIX + "ui.key_label") + " · " + node.gate();
            txt(g, clip(key, right - x0, 11f), x0, y + 2f, this.theme.dim, 11f);
            y += 18f;
        }
        y += 4f;
        // 前置 chips（真实直接前置）
        y = sectionLabel(g, tr(PREFIX + "label.pre"), x0, right, y);
        float cx = x0;
        float chipH = 20f;
        for (String pid : node.prereq()) {
            ResearchNode pn = this.tree.node(pid);
            if (pn == null) {
                continue;
            }
            Integer pDisp = this.indexById.get(pid);
            boolean ok = pDisp != null && isDone(pDisp);
            String label = ResearchText.titleString(pn);
            float w = tw(label, 11f) + 22f;
            if (cx + w > right && cx > x0) {
                cx = x0;
                y += chipH + 4f;
            }
            ResearchModernLayout.Rect cr = new ResearchModernLayout.Rect(cx, y, w, chipH);
            int cc = ok ? this.theme.good : this.theme.dim;
            box(g, cr.x(), cr.y(), cr.right(), cr.bottom(), 4f,
                    ResearchModernTheme.argb(cc, 0.06), ResearchModernTheme.argb(cc, 0.03));
            ring(g, cr.x(), cr.y(), cr.right(), cr.bottom(), 4f,
                    ok ? ResearchModernTheme.argb(this.theme.good, 0.35) : this.theme.stroke);
            if (ok) {
                checkMark(g, cr.x() + 9f, cr.y() + chipH / 2f, 8f, this.theme.good);
            } else {
                lockIcon(g, cr.x() + 9f, cr.y() + chipH / 2f, 9f, this.theme.dim);
            }
            txt(g, clip(label, w - 26f, 11f), cr.x() + 17f, textMidY(cr.y(), chipH, 11f),
                    ok ? this.theme.good : this.theme.dim, 11f);
            if (pDisp != null) {
                this.preChips.add(new PreChip(pDisp, cr));
            }
            cx += w + 4f;
        }
        if (node.prereq().isEmpty()) {
            txt(g, tr(PREFIX + "detail.pre_root"), x0, textMidY(y, chipH, 11f), this.theme.dim, 11f);
            y += chipH;
        } else {
            y += chipH;
        }
        y += 6f;
        // 成本
        y = sectionLabel(g, tr(PREFIX + "label.cost"), x0, right, y);
        int cellGap = 5;
        if (node.root()) {
            y = costCells(g, x0, y, right, 2, new String[] {
                    tr(PREFIX + "label.cost"), tr(PREFIX + "ui.unit_recipes")},
                    new String[] {"—", tr(PREFIX + "ui.recipes_count", node.recipes().size())},
                    new boolean[] {true, false});
        } else if (this.deskTheme) {
            y = costCells(g, x0, y, right, 4, new String[] {
                    tr(PREFIX + "ui.cost_cards"), tr(PREFIX + "ui.cost_energy"),
                    tr(PREFIX + "ui.cost_base"), tr(PREFIX + "ui.cost_desk_time")},
                    new String[] {node.cards() + tr(PREFIX + "ui.unit_card"), tr(PREFIX + "ui.cost_free"),
                            node.seconds() + " s", Math.round(effSeconds(node)) + " s"},
                    new boolean[] {false, true, false, true});
        } else {
            String eff = speedMul() > 0 ? fmt((int) Math.round(effSeconds(node))) + " s" : "—";
            y = costCells(g, x0, y, right, 4, new String[] {
                    tr(PREFIX + "ui.cost_cards"), tr(PREFIX + "ui.cost_fe"),
                    tr(PREFIX + "ui.cost_base"), tr(PREFIX + "ui.cost_eff")},
                    new String[] {node.cards() + tr(PREFIX + "ui.unit_card"), fmt(node.fe()),
                            node.seconds() + " s", eff},
                    new boolean[] {false, false, false, true});
        }
        y += 6f;
        // 产出
        y = sectionLabel(g, tr(PREFIX + "ui.loot"), x0, right, y);
        String sampleName = node.item() == null ? (node.root() ? tr(PREFIX + "detail.sample_root") : "—")
                : itemName(node.item());
        String machine = machineName(node);
        int rn = node.recipes().size();
        float lootY = y;
        float[] cellW = lootCells(g, x0, lootY, right, new String[] {
                        tr(PREFIX + "detail.sample_x1", sampleName),
                        tr(PREFIX + "ui.unlock_machine"),
                        tr(PREFIX + "ui.unlock_recipes")},
                new String[] {sampleName, machine, tr(PREFIX + "ui.recipes_count", rn)},
                new boolean[] {false, false, rn > 0});
        // 可点击的解锁配方格
        this.recipeToggleRect = new ResearchModernLayout.Rect(cellW[0], lootY, cellW[2], cellW[3]);
        y += 30f + 6f;
        // 解锁配方列表（展开时）
        if (this.recipesOpen && rn > 0) {
            float listX = x0;
            float listY = y;
            float listW = right - x0;
            int lines = node.recipes().size();
            float boxH = lines * 14f + 8f;
            box(g, listX, listY, listX + listW, listY + boxH, 6f, 0x2E000000, 0x2E000000);
            ring(g, listX, listY, listX + listW, listY + boxH, 6f, this.theme.stroke);
            float ly = listY + 4f;
            for (String rid : node.recipes()) {
                txt(g, clip(recipeShort(rid), listW - 12f, 10.5f), listX + 6f, ly, this.theme.text2, 10.5f);
                ly += 14f;
            }
            y += boxH + 6f;
        }
        // 缺前置提示
        if ("locked".equals(st)) {
            List<String> missing = new ArrayList<>();
            for (int p : this.prereqIdx[this.sel]) {
                if (!isDone(p)) {
                    missing.add(ResearchText.titleString(this.nodes.get(p)));
                }
            }
            if (!missing.isEmpty()) {
                txt(g, clip(tr(PREFIX + "detail.missing", String.join("、", missing)), right - x0, 11f),
                        x0, y, this.theme.dim, 11f);
                y += 16f;
            }
        }
        this.detailContentH = (y + this.detailScroll) - contentTop;
        float maxScroll = Math.max(0f, this.detailContentH - (contentBottom - contentTop));
        if (this.detailScroll > maxScroll) {
            this.detailScroll = maxScroll;
        }
        g.disableScissor();

        // 固定底部主按钮（切角）
        boolean enqueue = "ready".equals(st) && !node.root() && d(ResearchUiLayout.D_QUEUE_SIZE) < slots();
        String btn;
        int btnKind = 0; // 0 disabled, 1 primary, 2 ghost
        int btnAccent = this.theme.dim;
        String kind = null;
        if (node.root()) {
            btn = tr(PREFIX + "ui.btn_root_done");
            btnAccent = this.theme.good;
        } else if ("done".equals(st)) {
            btn = tr(PREFIX + "btn.done");
            btnAccent = this.theme.good;
        } else if ("doing".equals(st)) {
            if (paused) {
                btn = tr(PREFIX + "btn.paused", faultName(activeFault()));
                btnAccent = this.theme.bad;
            } else {
                btn = tr(PREFIX + "btn.doing", d(ResearchUiLayout.D_PROGRESS) / 10);
                btnAccent = this.theme.accent2;
            }
        } else if ("queued".equals(st)) {
            btn = tr(PREFIX + "btn.dequeue");
            btnKind = 2;
            btnAccent = this.theme.bad;
            kind = "dequeue";
        } else if ("ready".equals(st)) {
            if (enqueue) {
                btn = tr(PREFIX + "btn.enqueue");
                btnKind = 1;
                btnAccent = this.theme.accent;
                kind = "enqueue";
            } else {
                btn = tr(PREFIX + "ui.btn_queue_full");
                btnAccent = this.theme.dim;
            }
        } else {
            btn = tr(PREFIX + "btn.locked");
            btnAccent = this.theme.dim;
        }
        float btnX0 = x0;
        float btnX1 = right;
        ResearchModernLayout.Rect btnRect = new ResearchModernLayout.Rect(btnX0, btnY, btnX1 - btnX0, btnH);
        boolean hov = kind != null && btnRect.contains(mx, my);
        if (btnKind == 1) {
            glow(g, btnX0, btnY, btnX1, btnY + btnH, ResearchModernTheme.argb(this.theme.accent, hov ? 0.4 : 0.22));
            cutButton(g, btnX0, btnY, btnX1, btnY + btnH, 9f,
                    hov ? ResearchModernTheme.lerp(this.theme.accent, 0xFFFFFFFF, 0.18f) : this.theme.accent,
                    this.theme.accentLight, ResearchModernTheme.argb(this.theme.accentLight, 0.9));
            txtCenter(g, clip(btn, btnX1 - btnX0 - 28f, 13f), (btnX0 + btnX1) / 2f,
                    textMidY(btnY, btnH, 13f), 0xFF0A1017, 13f);
        } else if (btnKind == 2) {
            cutButton(g, btnX0, btnY, btnX1, btnY + btnH, 9f,
                    ResearchModernTheme.argb(this.theme.bad, hov ? 0.24 : 0.14),
                    ResearchModernTheme.argb(this.theme.bad, hov ? 0.16 : 0.08),
                    ResearchModernTheme.argb(this.theme.bad, 0.5));
            txtCenter(g, clip(btn, btnX1 - btnX0 - 24f, 13f), (btnX0 + btnX1) / 2f,
                    textMidY(btnY, btnH, 13f), this.theme.bad, 13f);
        } else {
            float t = 0.72f;
            cutButton(g, btnX0, btnY, btnX1, btnY + btnH, 9f,
                    ResearchModernTheme.argb(btnAccent, 0.13),
                    ResearchModernTheme.argb(btnAccent, 0.07),
                    ResearchModernTheme.argb(btnAccent, 0.38));
            txtCenter(g, clip(btn, btnX1 - btnX0 - 24f, 13f), (btnX0 + btnX1) / 2f,
                    textMidY(btnY, btnH, 13f), ResearchModernTheme.withAlpha(btnAccent, t), 13f);
            if ("doing".equals(st) && !paused) {
                double pr = ResearchUiLayout.decodeProgress(d(ResearchUiLayout.D_PROGRESS));
                fillR(g, btnX0 + 10f, btnY + 3f, btnX0 + 10f + (btnX1 - btnX0 - 20f) * (float) Math.max(0.0, Math.min(1.0, pr)),
                        btnY + 6f, ResearchModernTheme.argb(this.theme.accent2, 0.55));
            }
        }
        if (kind != null) {
            this.actionRect = btnRect;
            this.actionKind = kind;
        }
    }

    private float sectionLabel(GuiGraphics g, String label, float x0, float right, float y) {
        txt(g, label, x0, y, this.theme.dim, 10f);
        float w = tw(label, 10f);
        fillR(g, x0 + w + 8f, y + 5f, right, y + 6f, this.theme.stroke);
        return y + 16f;
    }

    private float costCells(GuiGraphics g, float x0, float y, float right, int n, String[] labels,
                            String[] values, boolean[] acc) {
        float gap = 5f;
        float w = (right - x0 - gap * (n - 1)) / n;
        for (int i = 0; i < n; i++) {
            float cx0 = x0 + i * (w + gap);
            box(g, cx0, y, cx0 + w, y + 36f, 6f, 0x0AFFFFFF, 0x06000000);
            ring(g, cx0, y, cx0 + w, y + 36f, 6f, this.theme.stroke);
            txt(g, clip(labels[i], w - 10f, 10f), cx0 + 7f, y + 4f, this.theme.dim, 10f);
            txt(g, clip(values[i], w - 10f, 13.5f), cx0 + 7f, y + 16f,
                    acc[i] ? this.theme.accent : this.theme.text, 13.5f);
        }
        return y + 36f;
    }

    /** 产出三格（样件 / 解锁机器 / 解锁配方）；返回 {x, y, w, h}（第三格）。 */
    private float[] lootCells(GuiGraphics g, float x0, float y, float right, String[] labels,
                              String[] values, boolean[] link) {
        float gap = 5f;
        float total = right - x0;
        float[] frac = {1.15f, 1f, 1f};
        float sum = frac[0] + frac[1] + frac[2];
        float usable = total - gap * 2f;
        float cx = x0;
        float[] third = new float[4];
        for (int i = 0; i < 3; i++) {
            float w = usable * frac[i] / sum;
            box(g, cx, y, cx + w, y + 30f, 6f, 0x0AFFFFFF, 0x06000000);
            ring(g, cx, y, cx + w, y + 30f, 6f, this.theme.stroke);
            txt(g, clip(labels[i], w - 10f, 10f), cx + 7f, y + 3f, this.theme.dim, 10f);
            txt(g, clip(values[i], w - 10f, 12.5f), cx + 7f, y + 14f,
                    link[i] ? this.theme.accent2 : this.theme.text, 12.5f);
            if (i == 2) {
                third = new float[] {cx, y, w, 30f};
            }
            cx += w + gap;
        }
        return third;
    }

    // ── 状态面板 ────────────────────────────────────────────────────────────

    private void drawStatus(GuiGraphics g, double mx, double my) {
        ResearchModernLayout.Rect r = this.scr.status();
        if (r.w() <= 4 || r.h() <= 4) {
            return;
        }
        panel(g, r, 10f, this.theme.panelHi, this.theme.panel, this.theme.stroke);
        float padX = 12f;
        float x0 = r.x() + padX;
        float right = r.right() - padX;
        float y = r.y() + 8f;
        int fault = activeFault();
        int fe = d(ResearchUiLayout.D_FE);
        int cap = feCap();
        int cards = d(ResearchUiLayout.D_CARDS);
        int spent = d(ResearchUiLayout.D_SPENT);
        int temp = (int) Math.round(ResearchUiLayout.decodeTemp(d(ResearchUiLayout.D_TEMP)));
        int hcap = heatCap();
        int load = d(ResearchUiLayout.D_LOAD);
        boolean netMode = !this.deskTheme && d(ResearchUiLayout.D_NET_MODE) == 1;
        int drawW = d(ResearchUiLayout.D_DRAW_W);
        int supplyW = d(ResearchUiLayout.D_SUPPLY_W);
        int ratioPct = d(ResearchUiLayout.D_POWER_RATIO_PCT);
        int redUnits = d(ResearchUiLayout.D_RED_UNITS);
        int warnUnits = d(ResearchUiLayout.D_WARN_UNITS);

        // 标题行
        txt(g, tr(PREFIX + "ui.status"), x0, textMidY(y, 16f, 10f), this.theme.dim, 10f);
        float bx = x0 + tw(tr(PREFIX + "ui.status"), 10f) + 8f;
        String fText = null;
        int fCol = this.theme.good;
        if (fault != ResearchUiLayout.FAULT_NONE) {
            fText = faultName(fault);
            fCol = this.theme.bad;
        } else if (netMode && ratioPct < 100 && supplyW > 0) {
            fText = tr(PREFIX + "ui.lowpower", ratioPct);
            fCol = this.theme.warn;
        } else if (this.deskTheme) {
            fText = tr(PREFIX + "ui.hand");
        } else {
            fText = tr(PREFIX + "ui.normal");
        }
        if (fText != null) {
            float fw = tw(fText, 11f) + 14f;
            box(g, bx, y, bx + fw, y + 18f, 4f, ResearchModernTheme.argb(fCol, 0.08),
                    ResearchModernTheme.argb(fCol, 0.05));
            ring(g, bx, y, bx + fw, y + 18f, 4f, ResearchModernTheme.argb(fCol, 0.4));
            txtCenter(g, clip(fText, fw - 8f, 11f), bx + fw / 2f, textMidY(y, 18f, 11f), fCol, 11f);
            bx += fw + 4f;
        }
        if (!this.deskTheme && temp > hcap) {
            String tText = temp + " °C";
            float fw = tw(tText, 11f) + 14f;
            box(g, bx, y, bx + fw, y + 18f, 4f, ResearchModernTheme.argb(this.theme.bad, 0.08),
                    ResearchModernTheme.argb(this.theme.bad, 0.05));
            ring(g, bx, y, bx + fw, y + 18f, 4f, ResearchModernTheme.argb(this.theme.bad, 0.4));
            txtCenter(g, tText, bx + fw / 2f, textMidY(y, 18f, 11f), this.theme.bad, 11f);
        }
        y += 23f;
        // 2×2 指标
        float gridH = r.bottom() - 26f - y;
        float cellH = Math.max(20f, (gridH - 5f) / 2f);
        float cellW = (right - x0 - 6f) / 2f;
        String[] labels = new String[4];
        String[] values = new String[4];
        String[] subs = new String[4];
        float[] ratios = new float[4];
        int[] barCols = new int[4];
        if (this.deskTheme) {
            double progress = d(ResearchUiLayout.D_PROGRESS) / 1000.0;
            int qn = d(ResearchUiLayout.D_QUEUE_SIZE);
            labels = new String[] {tr(PREFIX + "status.desk_cards_label"), tr(PREFIX + "status.desk_spent_label"),
                    tr(PREFIX + "status.desk_speed_label"), tr(PREFIX + "status.desk_progress_label")};
            values = new String[] {tr(PREFIX + "status.desk_cards_val", cards),
                    tr(PREFIX + "status.desk_spent_val", spent),
                    tr(PREFIX + "status.desk_speed_val", fmt2(speedMul())),
                    qn > 0 ? tr(PREFIX + "status.desk_progress_val", Math.round(progress * 100.0)) : "—"};
            subs = new String[] {"", "", "", ""};
            ratios = new float[] {cards / 64f, spent / 64f, (float) Math.min(1.0, speedMul() / 3.25),
                    qn > 0 ? (float) progress : 0f};
            barCols = new int[] {this.theme.good, this.theme.accent2, this.theme.accent, this.theme.good};
        } else if (netMode) {
            labels = new String[] {tr(PREFIX + "status.power_label"), tr(PREFIX + "status.fe_label"),
                    tr(PREFIX + "status.temp_label"), tr(PREFIX + "status.load_label")};
            values = new String[] {tr(PREFIX + "ui.supply_val", fmt(drawW), fmt(supplyW)),
                    fmt(fe) + " / " + fmt(cap), temp + " / " + hcap + " °C", load + "%"};
            subs = new String[] {tr(PREFIX + "ui.ratio", ratioPct), "", "", ""};
            ratios = new float[] {ratioPct / 100f, cap <= 0 ? 0f : (float) fe / cap,
                    hcap <= 0 ? 0f : (float) temp / hcap, load / 100f};
            barCols = new int[] {ratioPct < 100 ? this.theme.warn : this.theme.good,
                    this.theme.accent2, temp > hcap ? this.theme.bad : temp > hcap * 0.78 ? this.theme.warn : this.theme.good,
                    load > 90 ? this.theme.warn : this.theme.accent};
        } else {
            labels = new String[] {tr(PREFIX + "status.fe_label"), tr(PREFIX + "status.temp_label"),
                    tr(PREFIX + "status.load_label"), tr(PREFIX + "ui.metric_cards")};
            values = new String[] {fmt(fe) + " / " + fmt(cap), temp + " / " + hcap + " °C",
                    load + "%", tr(PREFIX + "ui.metric_cards_val", cards)};
            subs = new String[] {"", "", "", ""};
            ratios = new float[] {cap <= 0 ? 0f : (float) fe / cap,
                    hcap <= 0 ? 0f : (float) temp / hcap, load / 100f, cards / 64f};
            barCols = new int[] {this.theme.accent2,
                    temp > hcap ? this.theme.bad : this.theme.good,
                    load > 90 ? this.theme.warn : this.theme.accent, this.theme.good};
        }
        for (int i = 0; i < 4; i++) {
            float cx0 = x0 + (i % 2) * (cellW + 6f);
            float cy0 = y + (i / 2) * (cellH + 5f);
            box(g, cx0, cy0, cx0 + cellW, cy0 + cellH, 6f, 0x0AFFFFFF, 0x05000000);
            ring(g, cx0, cy0, cx0 + cellW, cy0 + cellH, 6f, this.theme.stroke);
            txt(g, clip(labels[i], cellW - 70f, 10f), cx0 + 7f, cy0 + 3f, this.theme.dim, 10f);
            if (subs[i] != null && !subs[i].isEmpty()) {
                txtRight(g, subs[i], cx0 + cellW - 7f, cy0 + 3f, this.theme.dim, 10f);
            }
            txt(g, clip(values[i], cellW - 14f, 13f), cx0 + 7f, cy0 + 13f, this.theme.text, 13f);
            float barY = cy0 + cellH - 5f;
            fillR(g, cx0 + 7f, barY, cx0 + cellW - 7f, barY + 3f, 0x14FFFFFF);
            float fw = (cellW - 14f) * Math.max(0f, Math.min(1f, ratios[i]));
            if (fw > 0.5f) {
                fillR(g, cx0 + 7f, barY, cx0 + 7f + fw, barY + 3f, barCols[i]);
            }
            // T2 FE 波形
            if (netMode && this.tier == ResearchModernTheme.TIER_T2 && i == 1 && !this.feHist.isEmpty()) {
                drawSpark(g, cx0 + cellW - 64f, cy0 + 12f, 58f, 20f);
            }
        }
        // 底部脚注
        float footY = r.bottom() - 21f;
        String footL;
        String footR;
        if (this.deskTheme) {
            footL = tr(PREFIX + "top.chip_desk_power");
            footR = tr(PREFIX + "ui.desk_queue_note");
        } else if (netMode) {
            footL = tr(PREFIX + "status.cards", cards, spent);
            footR = tr(PREFIX + "ui.maint_foot", warnUnits, redUnits);
        } else {
            footL = tr(PREFIX + "ui.foot_old", d(ResearchUiLayout.D_CPU_COLS), d(ResearchUiLayout.D_STORAGE_COLS),
                    d(ResearchUiLayout.D_PSU_COLS), d(ResearchUiLayout.D_FAN_COLS), spent);
            footR = tr(PREFIX + "ui.maint_foot", warnUnits, redUnits);
        }
        txt(g, clip(footL, (right - x0) * 0.6f, 11f), x0, footY, this.theme.dim, 11f);
        txtRight(g, clip(footR, (right - x0) * 0.38f, 11f), right, footY,
                redUnits > 0 ? this.theme.bad : warnUnits > 0 ? this.theme.warn : this.theme.dim, 11f);
    }

    private void drawSpark(GuiGraphics g, float x, float y, float w, float h) {
        List<Float> hist = new ArrayList<>(this.feHist);
        if (hist.size() < 2) {
            return;
        }
        int col = ResearchModernTheme.argb(this.theme.accent2, 0.6);
        float px = x;
        float py = y + h - hist.get(0) * h;
        for (int i = 1; i < hist.size(); i++) {
            float nx = x + w * i / (hist.size() - 1f);
            float ny = y + h - hist.get(i) * h;
            line(g, px, py, nx, ny, 1.2f, col);
            px = nx;
            py = ny;
        }
    }

    // ── 队列条 ──────────────────────────────────────────────────────────────

    private void drawQueue(GuiGraphics g, double mx, double my) {
        ResearchModernLayout.Rect r = this.scr.queue();
        if (r.w() <= 4 || r.h() <= 4) {
            return;
        }
        panel(g, r, 10f, this.theme.panelHi, this.theme.panel, this.theme.stroke);
        for (int i = 0; i < 8; i++) {
            this.queueSlotRects[i] = null;
            this.queueRemoveRects[i] = null;
        }
        this.queuePrevRect = null;
        this.queueNextRect = null;
        List<int[]> entries = visibleQueue();
        int slots = slots();
        int perPage = queuePerPage();
        int slotsShown = perPage;
        int pages = Math.max(1, (Math.max(entries.size(), slots) + perPage - 1) / perPage);
        this.queuePage = Math.max(0, Math.min(pages - 1, this.queuePage));
        float padX = 10f;
        float padY = 8f;
        // 队首（实际 qpos == 0 的可见项）
        int[] head = null;
        for (int[] en : entries) {
            if (en[1] == 0) {
                head = en;
                break;
            }
        }
        int fault = activeFault();
        int phase = d(ResearchUiLayout.D_PHASE);
        boolean paused = head != null && (fault != ResearchUiLayout.FAULT_NONE
                || phase == ResearchUiLayout.PHASE_PAUSED);
        double progress = ResearchUiLayout.decodeProgress(d(ResearchUiLayout.D_PROGRESS));
        // 左侧摘要
        float ringD = 58f;
        float ringCx = r.x() + padX + 6f + ringD / 2f;
        float ringCy = r.y() + r.h() / 2f;
        float ringR = ringD / 2f - 4f;
        int ringCol = paused ? this.theme.bad : (head != null ? this.theme.accent : this.theme.good);
        arc(g, ringCx, ringCy, ringR, 4.4f, 0f, 360f, 0x14000000);
        if (head != null) {
            arc(g, ringCx, ringCy, ringR, 4.4f, -90f, (float) (360.0 * Math.max(0.0, Math.min(1.0, progress))), ringCol);
            txtCenter(g, Math.round(progress * 100) + "%", ringCx, textMidY(ringCy - 9f, 18f, 13f),
                    this.theme.text, 13f);
        } else {
            txtCenter(g, "—", ringCx, textMidY(ringCy - 9f, 18f, 13f), this.theme.dim, 13f);
        }
        float metaX = ringCx + ringD / 2f + 10f;
        float dividerX = metaX + 132f;
        float metaW = dividerX - metaX - 10f;
        txt(g, tr(PREFIX + "ui.queue_title"), metaX, r.y() + 14f, this.theme.text, 12f);
        String qty = tr(PREFIX + "ui.queue_slots", entries.size(), slots);
        txt(g, qty, metaX, r.y() + 32f, this.theme.dim, 11f);
        String sub;
        int subCol;
        if (paused && head != null) {
            sub = tr(PREFIX + "ui.queue_paused", faultName(fault != ResearchUiLayout.FAULT_NONE ? fault
                    : ResearchUiLayout.FAULT_NO_POWER));
            subCol = this.theme.bad;
        } else if (head != null) {
            sub = tr(PREFIX + "ui.queue_running", fmt2(speedMul()));
            subCol = this.theme.good;
        } else {
            sub = tr(PREFIX + "ui.queue_idle");
            subCol = this.theme.dim;
        }
        txt(g, clip(sub, metaW, 11f), metaX, r.y() + 49f, subCol, 11f);
        if (pages > 1) {
            String pg = (this.queuePage + 1) + "/" + pages;
            txt(g, pg, metaX, r.y() + 65f, this.theme.accent, 10f);
            this.queuePrevRect = new ResearchModernLayout.Rect(metaX + 26f, r.y() + 61f, 16f, 16f);
            this.queueNextRect = new ResearchModernLayout.Rect(metaX + 46f, r.y() + 61f, 16f, 16f);
        }
        fillR(g, dividerX, r.y() + padY + 4f, dividerX + 1f, r.bottom() - padY - 4f, this.theme.stroke);
        // 槽位
        float areaX = dividerX + 10f;
        float areaW = r.right() - padX - areaX;
        float areaY = r.y() + padY;
        float areaH = r.h() - 2 * padY;
        float slotW;
        float slotGap = 6f;
        boolean desk = this.deskTheme;
        if (desk) {
            slotW = Math.min(300f, areaW);
        } else {
            slotW = (areaW - slotGap * (slotsShown - 1)) / slotsShown;
        }
        for (int i = 0; i < slotsShown; i++) {
            int visIdx = this.queuePage * perPage + i;
            float sx0 = areaX + i * (slotW + slotGap);
            float sx1 = sx0 + slotW;
            ResearchModernLayout.Rect slotRect = new ResearchModernLayout.Rect(sx0, areaY, slotW, areaH);
            this.queueSlotRects[i] = slotRect;
            int[] en = visIdx < entries.size() ? entries.get(visIdx) : null;
            boolean hov = slotRect.contains(mx, my);
            if (en == null) {
                box(g, sx0, areaY, sx1, areaY + areaH, 6f, 0x05000000, 0x03000000);
                ring(g, sx0, areaY, sx1, areaY + areaH, 6f, ResearchModernTheme.argb(this.theme.stroke, 0.6));
                txtCenter(g, tr(PREFIX + "state.empty"), (sx0 + sx1) / 2f,
                        textMidY(areaY, areaH, 10.5f), this.theme.dim, 10.5f);
                continue;
            }
            int disp = en[0];
            int qpos = en[1];
            boolean isHead = qpos == 0;
            boolean selSlot = disp == this.sel;
            ResearchNode node = this.nodes.get(disp);
            int top = 0x0BFFFFFF;
            int bot = 0x04000000;
            int border = this.theme.stroke;
            if (isHead) {
                int hc = paused ? this.theme.bad : this.theme.accent;
                top = ResearchModernTheme.argb(hc, 0.16);
                bot = ResearchModernTheme.argb(hc, 0.04);
                border = hc;
            } else if (hov) {
                border = this.theme.strokeHi;
            }
            box(g, sx0, areaY, sx1, areaY + areaH, 6f, top, bot);
            ring(g, sx0, areaY, sx1, areaY + areaH, 6f, border);
            if (selSlot) {
                ring(g, sx0 - 1f, areaY - 1f, sx1 + 1f, areaY + areaH + 1f, 7f, this.theme.accent2);
            }
            String idx = String.format(Locale.ROOT, "%02d", visIdx + 1);
            String lab = isHead ? (paused ? tr(PREFIX + "ui.slot_paused") : tr(PREFIX + "ui.slot_doing"))
                    : tr(PREFIX + "state.waiting");
            txt(g, idx, sx0 + 8f, areaY + 6f, this.theme.accent2, 9.5f);
            txt(g, lab, sx0 + 8f + tw(idx, 9.5f) + 4f, areaY + 6f, this.theme.dim, 9.5f);
            String title = clip(ResearchText.titleString(node), slotW - 16f - (isHead ? 0f : 16f), 11.5f);
            txt(g, title, sx0 + 8f, areaY + 20f, this.theme.text, 11.5f);
            // 进度条
            float barX0 = sx0 + 8f;
            float barX1 = sx1 - 8f;
            float barY = areaY + areaH - 8f;
            fillR(g, barX0, barY, barX1, barY + 3f, 0x14FFFFFF);
            if (isHead && progress > 0.005) {
                int fc = paused ? this.theme.bad : this.theme.accent;
                fillR(g, barX0, barY, barX0 + (barX1 - barX0) * (float) Math.max(0.0, Math.min(1.0, progress)),
                        barY + 3f, fc);
            }
            // 移出键（非队首）
            if (!isHead && qpos > 0) {
                float xr = slotW >= 56f ? 16f : 0f;
                if (xr > 0 && !desk) {
                    ResearchModernLayout.Rect rr = new ResearchModernLayout.Rect(sx1 - 4f - xr, areaY + 4f, xr, xr);
                    this.queueRemoveRects[i] = rr;
                    boolean xh = rr.contains(mx, my);
                    if (xh) {
                        box(g, rr.x(), rr.y(), rr.right(), rr.bottom(), 3f,
                                ResearchModernTheme.argb(this.theme.bad, 0.22),
                                ResearchModernTheme.argb(this.theme.bad, 0.12));
                    }
                    crossMark(g, rr.x() + xr / 2f, rr.y() + xr / 2f, 8f,
                            xh ? this.theme.bad : this.theme.dim);
                }
            }
        }
        if (desk && areaW > 320f) {
            float hx = areaX + slotW + 12f;
            txt(g, clip(tr(PREFIX + "queue.desk_hint"), r.right() - padX - hx, 11.5f), hx,
                    textMidY(areaY, areaH, 11.5f), this.theme.dim, 11.5f);
        }
    }

    private void drawNodeTooltip(GuiGraphics g, int idx, double mx, double my) {
        ResearchNode node = this.nodes.get(idx);
        String l1 = ResearchText.titleString(node) + " · " + node.stage() + " · " + stateText(idx);
        String l2;
        if (node.hasCost()) {
            l2 = this.deskTheme
                    ? tr(PREFIX + "tooltip.desk_cost", node.cards(), node.seconds())
                    : tr(PREFIX + "tooltip.cost", node.cards(), fmt(node.fe()), node.seconds());
        } else {
            l2 = tr(PREFIX + "tooltip.root");
        }
        float ts = 11f;
        float w = Math.max(tw(l1, ts), tw(l2, ts)) + 20f;
        float h = 34f;
        ResearchModernLayout.Rect b = body();
        float x = (float) Math.max(b.x() + 4, Math.min(b.right() - w - 4, mx + 14));
        float y = (float) Math.max(b.y() + 4, Math.min(b.bottom() - h - 4, my - h - 8));
        glow(g, x, y, x + w, y + h, 0x66000000);
        box(g, x, y, x + w, y + h, 6f, this.theme.panelHi, this.theme.panel);
        ring(g, x, y, x + w, y + h, 6f, this.theme.accent2);
        txt(g, clip(l1, w - 14f, ts), x + 8f, y + 5f, this.theme.text, ts);
        txt(g, clip(l2, w - 14f, ts), x + 8f, y + 18f, this.theme.dim, ts);
    }

    // ── 交互 ────────────────────────────────────────────────────────────────

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        ensureLayout();
        double mx = dx(mouseX);
        double my = dy(mouseY);
        if (button == 0) {
            ResearchModernLayout.Rect close = this.scr.closeBtn();
            if (close.contains(mx, my)) {
                this.onClose();
                return true;
            }
            if (!this.deskTheme && this.scr.maintBtn().contains(mx, my)) {
                sendButton(ResearchUiLayout.BTN_OPEN_MAINTENANCE);
                return true;
            }
            // 阶段页签
            for (int i = 0; i < this.stageTabRects.size(); i++) {
                ResearchModernLayout.Rect r = this.stageTabRects.get(i);
                if (r != null && r.contains(mx, my)) {
                    this.stageFilter = this.stageTabIds.get(i);
                    focusStage(this.stageFilter);
                    return true;
                }
            }
            // 缩放键
            if (this.zoomRects[0] != null && this.zoomRects[0].contains(mx, my)) {
                ResearchModernLayout.Rect b = body();
                zoomAt(b.w() / 2.0, b.h() / 2.0, 1.0 / 1.2);
                return true;
            }
            if (this.zoomRects[2] != null && this.zoomRects[2].contains(mx, my)) {
                ResearchModernLayout.Rect b = body();
                zoomAt(b.w() / 2.0, b.h() / 2.0, 1.2);
                return true;
            }
            if (this.zoomRects[3] != null && this.zoomRects[3].contains(mx, my)) {
                fitAll();
                return true;
            }
            if (this.zoomRects[4] != null && this.zoomRects[4].contains(mx, my)) {
                centerOn(this.sel, Math.max(0.86, this.zoom));
                return true;
            }
            // 小地图跳转
            ResearchModernLayout.Rect mm = this.scr.minimap();
            if (mm.contains(mx, my)) {
                jumpMinimap(mx, my);
                return true;
            }
            // 队列条
            ResearchModernLayout.Rect q = this.scr.queue();
            if (q.contains(mx, my)) {
                if (this.queuePrevRect != null && this.queuePrevRect.contains(mx, my)) {
                    this.queuePage = Math.max(0, this.queuePage - 1);
                    return true;
                }
                if (this.queueNextRect != null && this.queueNextRect.contains(mx, my)) {
                    this.queuePage = Math.min(Math.max(0, this.queuePages() - 1), this.queuePage + 1);
                    return true;
                }
                for (int row = 0; row < 8; row++) {
                    ResearchModernLayout.Rect rr = this.queueRemoveRects[row];
                    if (rr != null && rr.contains(mx, my)) {
                        List<int[]> entries = visibleQueue();
                        int idx = this.queuePage * queuePerPage() + row;
                        if (idx < entries.size()) {
                            int qpos = entries.get(idx)[1];
                            if (qpos > 0) {
                                int proto = protocolIndex(entries.get(idx)[0]);
                                if (proto >= 0) {
                                    sendButton(ResearchUiLayout.dequeueButton(proto));
                                }
                            }
                        }
                        return true;
                    }
                }
                for (int row = 0; row < 8; row++) {
                    ResearchModernLayout.Rect sr = this.queueSlotRects[row];
                    if (sr != null && sr.contains(mx, my)) {
                        List<int[]> entries = visibleQueue();
                        int idx = this.queuePage * queuePerPage() + row;
                        if (idx < entries.size()) {
                            selectNode(entries.get(idx)[0]);
                        }
                        return true;
                    }
                }
                return true;
            }
            // 详情面板
            ResearchModernLayout.Rect detail = this.scr.detail();
            if (detail.contains(mx, my)) {
                for (PreChip pc : this.preChips) {
                    if (pc.rect().contains(mx, my) && isVisibleNode(pc.display())) {
                        selectNode(pc.display());
                        return true;
                    }
                }
                if (this.recipeToggleRect != null && this.recipeToggleRect.contains(mx, my)
                        && this.sel >= 0 && this.sel < this.nodes.size()
                        && !this.nodes.get(this.sel).recipes().isEmpty()) {
                    this.recipesOpen = !this.recipesOpen;
                    return true;
                }
                if (this.actionRect != null && this.actionKind != null && this.actionRect.contains(mx, my)) {
                    int proto = protocolIndex(this.sel);
                    if (proto >= 0 && isVisibleNode(this.sel)) {
                        if (this.actionKind.equals("enqueue")) {
                            sendButton(ResearchUiLayout.enqueueButton(proto));
                        } else if (this.actionKind.equals("dequeue")) {
                            sendButton(ResearchUiLayout.dequeueButton(proto));
                        }
                    }
                    return true;
                }
                return true;
            }
            // 画布拖动平移
            ResearchModernLayout.Rect b = body();
            if (b.contains(mx, my)) {
                this.dragging = true;
                this.dragStartX = mx;
                this.dragStartY = my;
                this.dragOffX = this.offX;
                this.dragOffY = this.offY;
                this.dragMoved = 0;
                return true;
            }
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    private int queuePerPage() {
        return this.deskTheme ? 1 : Math.min(8, slots());
    }

    private int queuePages() {
        int slots = slots();
        List<int[]> entries = visibleQueue();
        int per = queuePerPage();
        return Math.max(1, (Math.max(entries.size(), slots) + per - 1) / per);
    }

    private void jumpMinimap(double mx, double my) {
        float sc = Math.max(0.0001f, this.mmScale);
        double wx = (mx - this.mmOffX) / sc;
        double wy = (my - this.mmOffY) / sc;
        ResearchModernLayout.Rect b = body();
        this.offX = b.w() / 2.0 - wx * this.zoom;
        this.offY = b.h() / 2.0 - wy * this.zoom;
    }

    @Override
    public boolean mouseDragged(double mouseX, double mouseY, int button, double dragX, double dragY) {
        if (this.dragging) {
            double mx = dx(mouseX);
            double my = dy(mouseY);
            double ddx = mx - this.dragStartX;
            double ddy = my - this.dragStartY;
            this.dragMoved = Math.max(this.dragMoved, Math.sqrt(ddx * ddx + ddy * ddy));
            if (this.dragMoved > 3) {
                this.offX = this.dragOffX + ddx;
                this.offY = this.dragOffY + ddy;
            }
            return true;
        }
        return super.mouseDragged(mouseX, mouseY, button, dragX, dragY);
    }

    @Override
    public boolean mouseReleased(double mouseX, double mouseY, int button) {
        if (this.dragging) {
            this.dragging = false;
            double mx = dx(mouseX);
            double my = dy(mouseY);
            if (this.dragMoved <= 3) {
                int hitIdx = hitNode(mx, my);
                if (hitIdx >= 0) {
                    long now = System.currentTimeMillis();
                    boolean dbl = this.lastClickNode == hitIdx && now - this.lastClickMs < 350;
                    selectNode(hitIdx);
                    if (dbl) {
                        centerOn(hitIdx, Math.max(0.86, this.zoom));
                    }
                    this.lastClickMs = now;
                    this.lastClickNode = hitIdx;
                }
            }
            return true;
        }
        return super.mouseReleased(mouseX, mouseY, button);
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        ensureLayout();
        double mx = dx(mouseX);
        double my = dy(mouseY);
        ResearchModernLayout.Rect b = body();
        if (b.contains(mx, my)) {
            double f = scrollY > 0 ? 1.15 : 1.0 / 1.15;
            zoomAt(mx - b.x(), my - b.y(), f);
            return true;
        }
        if (this.scr.detail().contains(mx, my)) {
            float viewH = this.detailContentRect == null ? 0f : this.detailContentRect.h();
            float maxScroll = Math.max(0f, this.detailContentH - viewH);
            float delta = (float) (scrollY > 0 ? -32 : 32);
            this.detailScroll = Math.max(0f, Math.min(maxScroll, this.detailScroll + delta));
            return true;
        }
        if (this.scr.queue().contains(mx, my)) {
            int pages = queuePages();
            if (pages > 1) {
                int delta = scrollY > 0 ? -1 : 1;
                this.queuePage = Math.max(0, Math.min(pages - 1, this.queuePage + delta));
                return true;
            }
        }
        return super.mouseScrolled(mouseX, mouseY, scrollX, scrollY);
    }
}
