/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.widget;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.rog.unit_operations.block.CryoFractionation;
import com.rog.unit_operations.block.SeparationTargets;
import com.rog.unit_operations.gas.thermo.GasSpeciesRegistry;

/**
 * <b>深冷空分塔「分离控制」面板的纯几何 / 纯显示工具</b>（零 MC import）。
 *
 * <p>所有常量与 {@code 预览/深冷空分塔GUI-20261229/gen_preview.py} / 设计.md §3.2 同值：
 * 176×312 单列 18 行 + 滚轮（scroll 0..10）+ 3px 细滚动条 + 结果框行高自适应。
 * 点击命中、滚动条、结果折行、成分槽编解码都在这里，屏幕只负责画。
 */
public final class CryoSepLayout {

    private CryoSepLayout() {
    }

    // ── 面板几何（面板局部坐标）───────────────────────────────────────────
    public static final int PANEL_W = 176;
    public static final int PANEL_H = 312;
    public static final int EDGE = 2;
    public static final int TITLE_H = 18;
    public static final int TITLE_X = 12;
    public static final int TITLE_Y = 5;

    // ① 进气 header + 堆叠成分条
    public static final double IN_HDR_Y = 29.0;
    public static final int IN_HDR_X = 14;
    public static final int BAR_X = 14;
    public static final int BAR_Y = 34;
    public static final int BAR_W = 148;
    public static final int BAR_H = 9;
    public static final int BAR_SEG_GAP = 1;
    public static final int BAR_MIN_SEG = 3;
    public static final double COLHDR_Y = 46.5;

    // ② 单列 18 行列表（视口 8 行 + 滚轮）
    public static final int GROOVE_X = 14;
    public static final int GROOVE_Y = 50;
    public static final int GROOVE_W = 148;
    public static final int GROOVE_H = 164;
    public static final int ROW_Y0 = 53;
    public static final int ROW_H = 18;
    public static final int ROW_PITCH = 20;
    public static final int VISIBLE_ROWS = 8;
    public static final int MAX_SCROLL = SeparationTargets.ALL_SPECIES_COUNT - VISIBLE_ROWS;
    public static final int PLATE_X = 17;
    public static final int PLATE_W = 66;
    public static final int SEP_TILE_X = 85;
    public static final int VENT_TILE_X = 121;
    public static final int TILE_W = 34;
    public static final int TILE_H = 18;
    public static final int BAR_TINT_X = 21;
    public static final int FORMULA_X = 26;
    public static final int AMT_RX = 81;

    public static final int SB_X = 156;
    public static final int SB_W = 3;
    public static final int SB_Y0 = 53;
    public static final int SB_H = 158;
    public static final int SB_THUMB_H = 70;

    // ③ 本批结果框（行数自适应：4 行基准 60 高，每多 1 行 +11）
    public static final int RES_X = 14;
    public static final int RES_Y = 218;
    public static final int RES_W = 148;
    public static final double RES_LABEL_DY = 6.5;
    public static final double RES_LINE_DY0 = 18.0;
    public static final double RES_LINE_PITCH = 11.0;
    public static final double RES_PAD_BOTTOM = 5.0;
    public static final int RES_BASE_SLOTS = 4;
    public static final int RES_MAX_LINES = 8;

    // ④ 提示 / 关闭
    public static final int HINT_X = 14;
    public static final int HINT_W = 92;
    public static final int HINT_H = 16;
    public static final int CLOSE_X = 110;
    public static final int CLOSE_W = 52;
    public static final int CLOSE_H = 16;
    public static final int BOTTOM_GAP = 4;
    public static final int BOTTOM_MARGIN = 14;

    // 字体逻辑高度（px；屏幕按 px/9 换算 MC 字体 scale）
    public static final double FONT_TITLE = 8.6;
    public static final double FONT_HDR = 7.4;
    public static final double FONT_ROW_FORMULA = 8.2;
    public static final double FONT_ROW_AMT = 7.4;
    public static final double FONT_TILE = 7.8;
    public static final double FONT_RES = 7.6;
    public static final double FONT_RES_LABEL = 6.8;
    public static final double FONT_SMALL = 6.8;
    public static final double FONT_HINT = 7.6;
    public static final double FONT_CLOSE = 8.5;
    public static final double FONT_COMP = 6.2;

    // 塔主面板（仅分离塔 196×218）
    public static final int PANEL_H_TOWER = 218;
    public static final int TANK_STEP_GAS = 21;
    public static final int TANK_STEP_FLUID = 12;
    public static final int COMP_SLOT_H = 9;
    public static final int TOWER_COMP_DX = 4;
    public static final int TOWER_COMP_AVAIL = 170;
    public static final int ENTRY_X = 8;
    public static final int ENTRY_Y = 187;
    public static final int ENTRY_W = 180;
    public static final int ENTRY_H = 16;

    // 数据槽（= 设计.md §3.6）
    public static final int DATA_SEP_TARGET = 16;
    public static final int DATA_SEP_DISCARD = 25;
    public static final int DATA_SEP_TANK = 26;
    public static final int DATA_COMP_BASE = 27;
    public static final int COMP_STRIDE = 18;
    public static final int DATA_COUNT = DATA_COMP_BASE + 4 * COMP_STRIDE;
    public static final int BTN_DISCARD_BASE = SeparationTargets.BTN_DISCARD_BASE;

    // 配色（与 FluidChoiceTrack.PALETTE_GAS 同值；本类零 MC import，常量供屏幕与本类共用）
    public static final int COL_PANEL_FACE = 0xFFE6E1D3;
    public static final int COL_PANEL_HI = 0xFFF2EEE3;
    public static final int COL_PANEL_EDGE = 0xFF26231F;
    public static final int COL_TITLE_BG = 0xFF3A3631;
    public static final int COL_TITLE_TEXT = 0xFFF2EEE3;
    public static final int COL_LABEL = 0xFF26231F;
    public static final int COL_HINT = 0xFF4A453E;
    public static final int COL_GROOVE = 0xFFBDB6A3;
    public static final int COL_GROOVE_SHADOW = 0xFFA29A86;
    public static final int COL_SLOT = 0xFFD5CFBE;
    public static final int COL_SLOT_EDGE = 0xFF7C7768;
    public static final int COL_SELECT = 0xFFC4602A;
    public static final int COL_SELECT_EDGE = 0xFF96481E;
    public static final int COL_SELECT_TEXT = 0xFFF2EEE3;
    public static final int COL_BTN = 0xFFD5CFBE;
    public static final int COL_BTN_EDGE = 0xFF26231F;
    public static final int COL_BTN_TEXT = 0xFF26231F;
    public static final int COL_CURRENT_BG = 0xFFF2EEE3;
    public static final int COL_CURRENT_EDGE = 0xFF4A453E;
    public static final int COL_DISCARD = 0xFF4A453E;
    public static final int COL_DISCARD_EDGE = 0xFF26231F;
    public static final int COL_DISCARD_TEXT = 0xFFF2EEE3;
    public static final int COL_LOCKED = COL_GROOVE;
    public static final int COL_DIM = 0xFF847E71;

    // 结果 / 文案键
    public static final String KEY_PREFIX = "gui.unit_operations.cryo_sep.";
    public static final String K_TITLE = KEY_PREFIX + "title";
    public static final String K_IN_LABEL = KEY_PREFIX + "in_label";
    public static final String K_TANK_FMT = KEY_PREFIX + "tank_fmt";
    public static final String K_MIXED_FMT = KEY_PREFIX + "mixed_fmt";
    public static final String K_IN_EMPTY = KEY_PREFIX + "in_empty";
    public static final String K_COL_AMOUNT = KEY_PREFIX + "col_amount";
    public static final String K_TILE_SEP = KEY_PREFIX + "tile_sep";
    public static final String K_TILE_VENT = KEY_PREFIX + "tile_vent";
    public static final String K_RES_LABEL = KEY_PREFIX + "res_label";
    public static final String K_PURE_FMT = KEY_PREFIX + "pure_fmt";
    public static final String K_REST_ONE_FMT = KEY_PREFIX + "rest_one_fmt";
    public static final String K_REST_MULTI_PREFIX = KEY_PREFIX + "rest_multi_prefix";
    public static final String K_REST_EMPTY = KEY_PREFIX + "rest_empty";
    public static final String K_VENT_PREFIX = KEY_PREFIX + "vent_prefix";
    public static final String K_MB_SUFFIX = KEY_PREFIX + "mb_suffix";
    public static final String K_VENT_NONE = KEY_PREFIX + "vent_none";
    public static final String K_WAIT1 = KEY_PREFIX + "wait1";
    public static final String K_WAIT2 = KEY_PREFIX + "wait2";
    public static final String K_ABSENT_FMT = KEY_PREFIX + "absent_fmt";
    public static final String K_ABSENT2 = KEY_PREFIX + "absent2";
    public static final String K_DILUTE1 = KEY_PREFIX + "dilute1";
    public static final String K_DILUTE2 = KEY_PREFIX + "dilute2";
    public static final String K_FULL1 = KEY_PREFIX + "full1";
    public static final String K_FULL2 = KEY_PREFIX + "full2";
    public static final String K_HINT = KEY_PREFIX + "hint";
    public static final String K_CLOSE = KEY_PREFIX + "close";
    public static final String K_ENTRY_FMT = KEY_PREFIX + "entry_fmt";
    public static final String K_ENTRY_NONE = KEY_PREFIX + "entry_none";

    /** 小矩形（面板局部坐标）。 */
    public record Rect(int x, int y, int w, int h) {
        public boolean contains(double px, double py) {
            return px >= this.x && px < this.x + this.w
                    && py >= this.y && py < this.y + this.h;
        }
    }

    /** 折算后的一股气体（成分显示 mB）。 */
    public record Amount(String gasId, int mb) {
    }

    /** 成分槽解出的一条（空槽 ⇒ gasId = "", permille = 0）。 */
    public record CompEntry(String gasId, int permille) {
        public boolean isEmpty() {
            return this.gasId == null || this.gasId.isEmpty() || this.permille <= 0;
        }
    }

    /** 结果行类型（决定字色 / 粗体 / 行首色条）。 */
    public enum ResultKind {
        PURE,
        LINE,
        VENT,
        WARN,
        HINT
    }

    /** 结果行（文本 + 类型）。 */
    public record ResultLine(String text, ResultKind kind) {
    }

    /** 本地化回调（屏幕传 Component.translatable；离线自测传字符串表）。 */
    @FunctionalInterface
    public interface Localizer {
        String tr(String key, Object... args);
    }

    // ── 几何 ──────────────────────────────────────────────────────────────

    /** 结果框高：nslots ≥ 4 → 4 行 60、5 行 71、7 行 93、8 行 104。 */
    public static int resHFor(int nslots) {
        int n = Math.max(RES_BASE_SLOTS, nslots);
        return (int) Math.round(RES_LINE_DY0 - RES_LINE_PITCH + 4 + RES_PAD_BOTTOM
                + RES_LINE_PITCH * n);
    }

    /** 结果框槽数 = max(4, 行数)。 */
    public static int resultSlots(int lineCount) {
        return Math.max(RES_BASE_SLOTS, lineCount);
    }

    /** 提示 / 关闭行 y = RES_Y + RES_H + 4。 */
    public static int bottomYFor(int nslots) {
        return RES_Y + resHFor(nslots) + BOTTOM_GAP;
    }

    /** 整块模态高度：4 槽 → 312、7 槽 → 345、8 槽 → 356。 */
    public static int panelHFor(int nslots) {
        return bottomYFor(nslots) + HINT_H + BOTTOM_MARGIN;
    }

    /** 滚动行号夹到 0..MAX_SCROLL。 */
    public static int clampScroll(int s) {
        return Math.max(0, Math.min(MAX_SCROLL, s));
    }

    /** 视口内第 vis 行的行序 k = scroll + vis；越界 ⇒ -1。 */
    public static int rowIndexOf(int vis, int scroll) {
        if (vis < 0 || vis >= VISIBLE_ROWS) {
            return -1;
        }
        int k = clampScroll(scroll) + vis;
        return k >= 0 && k < SeparationTargets.ALL_SPECIES_COUNT ? k : -1;
    }

    /** 面板局部坐标 (lx, ly) 落在视口第几行（0..7）；不在列表区 ⇒ -1。 */
    public static int rowVisAt(double lx, double ly) {
        if (lx < GROOVE_X || lx >= GROOVE_X + GROOVE_W) {
            return -1;
        }
        if (ly < ROW_Y0 || ly >= ROW_Y0 + (VISIBLE_ROWS - 1) * ROW_PITCH + ROW_H) {
            return -1;
        }
        double rel = ly - ROW_Y0;
        int vis = (int) Math.floor(rel / ROW_PITCH);
        if (vis < 0 || vis >= VISIBLE_ROWS || rel - vis * (double) ROW_PITCH >= ROW_H) {
            return -1;   // 行间 2px 缝不命中
        }
        return vis;
    }

    public static Rect plateRect(int vis) {
        return new Rect(PLATE_X, ROW_Y0 + vis * ROW_PITCH, PLATE_W, ROW_H);
    }

    public static Rect sepTileRect(int vis) {
        return new Rect(SEP_TILE_X, ROW_Y0 + vis * ROW_PITCH, TILE_W, TILE_H);
    }

    public static Rect ventTileRect(int vis) {
        return new Rect(VENT_TILE_X, ROW_Y0 + vis * ROW_PITCH, TILE_W, TILE_H);
    }

    public static Rect closeRect(int nslots) {
        return new Rect(CLOSE_X, bottomYFor(nslots), CLOSE_W, CLOSE_H);
    }

    public static Rect hintRect(int nslots) {
        return new Rect(HINT_X, bottomYFor(nslots), HINT_W, HINT_H);
    }

    public static Rect entryRect() {
        return new Rect(ENTRY_X, ENTRY_Y, ENTRY_W, ENTRY_H);
    }

    public static Rect scrollTrackRect() {
        return new Rect(SB_X, SB_Y0, SB_W, SB_H);
    }

    /** 滚动条滑块顶 y（scroll 0..MAX_SCROLL）。 */
    public static int scrollThumbY(int scroll) {
        int s = clampScroll(scroll);
        return SB_Y0 + (int) Math.round((SB_H - SB_THUMB_H) * (s / (double) MAX_SCROLL));
    }

    /** 鼠标在滚动条轨道上的 y → 对应 scroll（拖动 / 点轨道用）。 */
    public static int scrollFromThumbY(double thumbTop) {
        double top = Math.max(SB_Y0, Math.min(SB_Y0 + SB_H - SB_THUMB_H, thumbTop));
        int span = SB_H - SB_THUMB_H;
        if (span <= 0) {
            return 0;
        }
        return clampScroll((int) Math.round((top - SB_Y0) * MAX_SCROLL / (double) span));
    }

    /** 面板局部坐标是否落在模态矩形内（nslots 决定高度）。 */
    public static boolean inModal(double lx, double ly, int nslots) {
        return lx >= 0 && lx < PANEL_W && ly >= 0 && ly < panelHFor(nslots);
    }

    /** 面板左侧入口按钮（塔主面板局部坐标）点击命中。 */
    public static boolean hitEntry(double lx, double ly) {
        return entryRect().contains(lx, ly);
    }

    // ── 成分槽编解码（(speciesIndex << 10) | permille；0 = 空槽）────────────

    /** 编一个槽值（speciesIndex 注册序 0..17；permille 1..1000）。 */
    public static int encodeComp(int speciesIndex, int permille) {
        if (speciesIndex < 0 || speciesIndex >= GasSpeciesRegistry.COUNT || permille <= 0) {
            return 0;
        }
        return (speciesIndex << 10) | Math.min(1000, permille);
    }

    /** 解槽值里的物种注册序；空槽 ⇒ -1。 */
    public static int speciesIndexOf(int entry) {
        return entry == 0 ? -1 : (entry >>> 10) & 0x1F;
    }

    /** 解槽值里的千分比；空槽 ⇒ 0。 */
    public static int permilleOf(int entry) {
        return entry == 0 ? 0 : entry & 0x3FF;
    }

    /** 解一个槽值 → (完整物种 id, permille)；空槽 ⇒ ("", 0)。 */
    public static CompEntry decodeComp(int entry) {
        int idx = speciesIndexOf(entry);
        int p = permilleOf(entry);
        if (idx < 0 || idx >= GasSpeciesRegistry.COUNT || p <= 0) {
            return new CompEntry("", 0);
        }
        return new CompEntry(GasSpeciesRegistry.byIndex(idx).id(), p);
    }

    /**
     * 把一只罐的成分表编成 18 个槽：按 permille 降序（并列按注册序）写非零条目，
     * 其余 0。18 槽 ≥ 18 种 ⇒ 永不截断。
     */
    public static int[] encodeTankComp(Map<String, Integer> comp) {
        int[] out = new int[COMP_STRIDE];
        if (comp == null || comp.isEmpty()) {
            return out;
        }
        List<int[]> rows = new ArrayList<>();
        for (Map.Entry<String, Integer> e : comp.entrySet()) {
            if (e.getKey() == null || e.getValue() == null || e.getValue() <= 0) {
                continue;
            }
            String id = CryoFractionation.normalizeGasId(e.getKey());
            int idx = GasSpeciesRegistry.indexOf(id);
            if (idx < 0) {
                continue;
            }
            rows.add(new int[]{idx, Math.min(1000, e.getValue())});
        }
        rows.sort(Comparator.<int[]>comparingInt(r -> -r[1]).thenComparingInt(r -> r[0]));
        for (int k = 0; k < COMP_STRIDE && k < rows.size(); k++) {
            out[k] = encodeComp(rows.get(k)[0], rows.get(k)[1]);
        }
        return out;
    }

    /** 18 个槽 → 18 条解码结果（空槽也保留一条 ("", 0)）。 */
    public static List<CompEntry> decodeTankComp(int[] slots) {
        List<CompEntry> out = new ArrayList<>(COMP_STRIDE);
        for (int k = 0; k < COMP_STRIDE; k++) {
            out.add(decodeComp(slots == null || k >= slots.length ? 0 : slots[k]));
        }
        return out;
    }

    /** 解码出的 18 条 → 按 18 行行序排列的 comp（只留 permille > 0）。 */
    public static Map<String, Integer> orderedComp(List<CompEntry> entries) {
        LinkedHashMap<String, Integer> byId = new LinkedHashMap<>();
        if (entries != null) {
            for (CompEntry e : entries) {
                if (e != null && !e.isEmpty()) {
                    byId.put(e.gasId(), e.permille());
                }
            }
        }
        LinkedHashMap<String, Integer> out = new LinkedHashMap<>();
        for (String gas : SeparationTargets.ALL_GAS_IDS) {
            Integer v = byId.get(gas);
            if (v != null && v > 0) {
                out.put(gas, v);
            }
        }
        for (Map.Entry<String, Integer> e : byId.entrySet()) {
            if (!out.containsKey(e.getKey()) && e.getValue() > 0) {
                out.put(e.getKey(), e.getValue());
            }
        }
        return out;
    }

    // ── 显示数学 ──────────────────────────────────────────────────────────

    /**
     * 把 comp（千分比）按最大余数法折算成 mB（和恒等于 amount），
     * 返回原 comp 顺序里 mB &gt; 0 的条目。
     */
    public static List<Amount> allocMb(int amount, Map<String, Integer> comp) {
        if (amount <= 0 || comp == null || comp.isEmpty()) {
            return List.of();
        }
        LinkedHashMap<String, Integer> floors = new LinkedHashMap<>();
        LinkedHashMap<String, Integer> rems = new LinkedHashMap<>();
        List<String> order = new ArrayList<>();
        long assigned = 0;
        for (Map.Entry<String, Integer> e : comp.entrySet()) {
            if (e.getKey() == null || e.getValue() == null || e.getValue() <= 0) {
                continue;
            }
            long q = (long) amount * e.getValue();
            int fl = (int) (q / 1000L);
            floors.put(e.getKey(), fl);
            rems.put(e.getKey(), (int) (q % 1000L));
            assigned += fl;
            order.add(e.getKey());
        }
        long deficit = amount - assigned;
        List<String> byRem = new ArrayList<>(order);
        final List<String> baseOrder = order;
        byRem.sort((a, b) -> {
            int c = Integer.compare(rems.get(b), rems.get(a));
            return c != 0 ? c : Integer.compare(baseOrder.indexOf(a), baseOrder.indexOf(b));
        });
        for (int i = 0; deficit > 0 && !byRem.isEmpty(); i++, deficit--) {
            String key = byRem.get(i % byRem.size());
            floors.put(key, floors.get(key) + 1);
        }
        List<Amount> out = new ArrayList<>();
        for (String key : order) {
            int v = floors.get(key);
            if (v > 0) {
                out.add(new Amount(key, v));
            }
        }
        return out;
    }

    /** 估算一串文本在逻辑字号 px 下的宽度（无字体依赖；折行 / fit 判据用）。 */
    public static double textWidth(String s, double px) {
        if (s == null || s.isEmpty()) {
            return 0.0;
        }
        double w = 0.0;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == ' ') {
                w += px * 0.30;
            } else if (c == '.' || c == ',' || c == ':' || c == '\'' || c == '/') {
                w += px * 0.30;
            } else if (c == '·') {
                w += px * 0.40;
            } else if (c > 127) {
                w += px;
            } else {
                w += px * 0.56;
            }
        }
        return w;
    }

    /** fit 比例（≤1.0；与预览 fit_for 同口径，下限 0.6）。 */
    public static double fitFor(String text, double availPx, double px) {
        double w = textWidth(text, px);
        if (w <= 0 || availPx <= 0 || w <= availPx) {
            return 1.0;
        }
        return Math.max(0.6, availPx / w);
    }

    /**
     * 主面板成分副行：1 种「O2 840 mB」；≤3 种「O2 840 · Ar 36 · CO2 4 mB」；
     * 更多/放不下 → 紧凑「N2 1200 O2 600 … mB」。纯气 / 空 ⇒ ""。
     */
    public static String compLine(Map<String, Integer> comp, int amount, double availPx) {
        return compLine(comp, amount, availPx, FONT_COMP);
    }

    public static String compLine(Map<String, Integer> comp, int amount, double availPx, double px) {
        List<Amount> items = allocMb(amount, comp);
        if (items.isEmpty()) {
            return "";
        }
        if (items.size() == 1) {
            Amount a = items.get(0);
            return SeparationTargets.shortName(a.gasId()) + " " + a.mb() + " mB";
        }
        StringBuilder full = new StringBuilder();
        StringBuilder compact = new StringBuilder();
        for (int i = 0; i < items.size(); i++) {
            Amount a = items.get(i);
            String tok = SeparationTargets.shortName(a.gasId()) + " " + a.mb();
            if (i > 0) {
                full.append(" · ");
                compact.append(' ');
            }
            full.append(tok);
            compact.append(tok);
        }
        full.append(" mB");
        compact.append(" mB");
        if (fitFor(full.toString(), availPx, px) >= 0.92) {
            return full.toString();
        }
        return compact.toString();
    }

    /** 「prefix + tokens（sep 连接）」贪心折行；续行缩进 2 格 + sep.lstrip（= 预览同款）。 */
    public static List<String> wrapTokens(String prefix, List<String> tokens, double px,
                                          double availPx, String sep) {
        List<String> lines = new ArrayList<>();
        String cur = prefix == null ? "" : prefix;
        String head = cur;
        boolean first = true;
        String lsep = sep == null ? " " : sep;
        String contPrefix = "  " + lsep.stripLeading();
        for (String t : tokens) {
            String cand = cur + (first ? t : lsep + t);
            if (textWidth(cand, px) > availPx && !cur.equals(head)) {
                lines.add(cur);
                cur = contPrefix + t;
            } else {
                cur = cand;
            }
            first = false;
        }
        if (!cur.isEmpty()) {
            lines.add(cur);
        }
        return lines;
    }

    /** 本批结果行（拒绝态 2 行；有效批：纯气 + 余气（折行）+ 放空（折行）；总 ≤ 8 行）。 */
    public static List<ResultLine> resultLines(CryoFractionation.Plan plan, Localizer loc,
                                               double availPx) {
        List<ResultLine> out = new ArrayList<>();
        if (plan == null || plan.reject() == CryoFractionation.Reject.NO_MIXED_GAS) {
            out.add(new ResultLine(loc.tr(K_WAIT1), ResultKind.HINT));
            out.add(new ResultLine(loc.tr(K_WAIT2), ResultKind.HINT));
            return out;
        }
        CryoFractionation.Reject rj = plan.reject();
        String targetShort = SeparationTargets.shortName(plan.target());
        if (rj == CryoFractionation.Reject.TARGET_ABSENT) {
            out.add(new ResultLine(loc.tr(K_ABSENT_FMT, targetShort), ResultKind.WARN));
            out.add(new ResultLine(loc.tr(K_ABSENT2, targetShort), ResultKind.HINT));
            return out;
        }
        if (rj == CryoFractionation.Reject.TOO_DILUTE) {
            out.add(new ResultLine(loc.tr(K_DILUTE1), ResultKind.WARN));
            out.add(new ResultLine(loc.tr(K_DILUTE2), ResultKind.HINT));
            return out;
        }
        if (rj == CryoFractionation.Reject.OUTPUT_FULL) {
            out.add(new ResultLine(loc.tr(K_FULL1), ResultKind.WARN));
            out.add(new ResultLine(loc.tr(K_FULL2), ResultKind.HINT));
            return out;
        }

        out.add(new ResultLine(loc.tr(K_PURE_FMT, targetShort, plan.targetAmount()),
                ResultKind.PURE));

        List<String> restLines = new ArrayList<>();
        if (plan.remainderAmount() > 0) {
            Map<String, Integer> rc = plan.remainderComp();
            if (rc.size() == 1) {
                Map.Entry<String, Integer> only = rc.entrySet().iterator().next();
                restLines.add(loc.tr(K_REST_ONE_FMT,
                        SeparationTargets.shortName(only.getKey()), plan.remainderAmount()));
            } else {
                List<Amount> amts = allocMb(plan.remainderAmount(), rc);
                List<String> tokens = new ArrayList<>();
                for (Amount a : amts) {
                    tokens.add(SeparationTargets.shortName(a.gasId()) + " " + a.mb());
                }
                String prefix = loc.tr(K_REST_MULTI_PREFIX, plan.remainderAmount());
                restLines = wrapTokens(prefix, tokens, FONT_RES, availPx, " · ");
                if (restLines.size() > 3) {
                    restLines = wrapTokens(prefix, tokens, FONT_RES, availPx, " ");
                }
                if (restLines.size() > 4) {
                    restLines = List.of(prefix + String.join(" ", tokens));
                }
            }
        } else {
            restLines.add(loc.tr(K_REST_EMPTY));
        }

        List<String> ventLines = new ArrayList<>();
        if (!plan.vents().isEmpty()) {
            List<String> tokens = new ArrayList<>();
            for (Map.Entry<String, Integer> e : plan.vents().entrySet()) {
                tokens.add(SeparationTargets.shortName(e.getKey()) + " " + e.getValue());
            }
            String prefix = loc.tr(K_VENT_PREFIX);
            ventLines = wrapTokens(prefix, tokens, FONT_RES, availPx, " · ");
            if (ventLines.size() > 2) {
                ventLines = List.of(prefix + String.join(" ", tokens));
            }
            int last = ventLines.size() - 1;
            ventLines.set(last, ventLines.get(last) + loc.tr(K_MB_SUFFIX));
        } else {
            ventLines.add(loc.tr(K_VENT_NONE));
        }

        while (1 + restLines.size() + ventLines.size() > RES_MAX_LINES) {
            if (ventLines.size() > 1) {
                List<String> tokens = new ArrayList<>();
                for (Map.Entry<String, Integer> e : plan.vents().entrySet()) {
                    tokens.add(SeparationTargets.shortName(e.getKey()) + " " + e.getValue());
                }
                ventLines = List.of(loc.tr(K_VENT_PREFIX) + String.join(" ", tokens)
                        + loc.tr(K_MB_SUFFIX));
            } else if (restLines.size() > 1) {
                List<Amount> amts = allocMb(plan.remainderAmount(), plan.remainderComp());
                List<String> tokens = new ArrayList<>();
                for (Amount a : amts) {
                    tokens.add(SeparationTargets.shortName(a.gasId()) + " " + a.mb());
                }
                restLines = List.of(loc.tr(K_REST_MULTI_PREFIX, plan.remainderAmount())
                        + String.join(" ", tokens));
            } else {
                break;
            }
        }
        for (String s : restLines) {
            out.add(new ResultLine(s, ResultKind.LINE));
        }
        for (String s : ventLines) {
            out.add(new ResultLine(s, ResultKind.VENT));
        }
        return out.size() > RES_MAX_LINES ? out.subList(0, RES_MAX_LINES) : out;
    }

    /** 入口按钮文案：「分离控制：分出 N2 ｜ 放掉 Ar CO2」（未放掉 ⇒ —）。 */
    public static String entryText(int targetIndex, int discardMask, Localizer loc) {
        String target = SeparationTargets.shortName(SeparationTargets.clamp(targetIndex));
        StringBuilder sb = new StringBuilder();
        for (int k = 0; k < SeparationTargets.ALL_SPECIES_COUNT; k++) {
            if (k == targetIndex || (discardMask & (1 << k)) == 0) {
                continue;
            }
            if (sb.length() > 0) {
                sb.append(' ');
            }
            sb.append(SeparationTargets.shortName(k));
        }
        String disc = sb.length() == 0 ? loc.tr(K_ENTRY_NONE) : sb.toString();
        return loc.tr(K_ENTRY_FMT, target, disc);
    }

    /** 当前批次里某物种能分出的 mB = floor(A × permille / 1000)。 */
    public static int batchMb(int amount, int permille) {
        return amount <= 0 || permille <= 0 ? 0 : (int) ((long) amount * permille / 1000L);
    }

    /** 两色线性混合（t=0 → a，t=1 → b；各通道）。 */
    public static int mixColor(int a, int b, float t) {
        float u = Math.max(0.0F, Math.min(1.0F, t));
        int aa = (a >>> 24) & 0xFF;
        int ar = (a >>> 16) & 0xFF;
        int ag = (a >>> 8) & 0xFF;
        int ab = a & 0xFF;
        int ba = (b >>> 24) & 0xFF;
        int br = (b >>> 16) & 0xFF;
        int bg = (b >>> 8) & 0xFF;
        int bb = b & 0xFF;
        int ra = Math.round(aa + (ba - aa) * u);
        int rr = Math.round(ar + (br - ar) * u);
        int rg = Math.round(ag + (bg - ag) * u);
        int rb = Math.round(ab + (bb - ab) * u);
        return (ra << 24) | (rr << 16) | (rg << 8) | rb;
    }
}
