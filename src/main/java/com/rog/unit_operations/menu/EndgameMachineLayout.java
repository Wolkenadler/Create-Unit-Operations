/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

/**
 * <b>6 台终局奇观定制面板的坐标/动态区元数据</b> —— 零 MC import。
 *
 * <p>坐标全部是「面板局部坐标」（0..208 × 0..134，= 预览 panel.json 的 ui 区）。
 * 菜单建槽（{@link EndgameMachineMenu}）与屏幕绘制动态控件（{@code EndgameMachineScreen}）
 * 必须共用这一份常量，否则槽位与槽井错位。
 *
 * <p>槽位井设计坐标 = 18×18 槽井左上角；菜单 {@code Slot} 坐标取井 + (1,1)（物品 16×16 落在槽井内）。
 *
 * <p><b>按钮面只用图标（{@link Icon}），不用汉字</b>：每颗按钮的命中矩形就是这里的
 * {@link Button#x}/{@link Button#y}/{@link Button#w}/{@link Button#h}（渲染与点击共用同一份），
 * 服务端协议见 {@code EndgameMachineControl}。悬停时屏幕按 {@link Button#tipKey} 显示 lang 文案。
 */
public final class EndgameMachineLayout {

    private EndgameMachineLayout() {
    }

    public static final int PANEL_W = 208;
    public static final int PANEL_H = 134;
    /** 整屏逻辑尺寸：面板 134 + 缝 10 + 物品栏 96 = 240。 */
    public static final int SCREEN_H = 240;
    /** 原版物品栏框左上（面板局部坐标）。 */
    public static final int INV_X = 16;
    public static final int INV_Y = 144;
    /** 物品栏槽位（相对物品栏框左上）：与预览 build_inventory 的 7/17/75 同口径。 */
    public static final int INV_COL_X = 7;
    public static final int INV_ROW_Y = 17;
    public static final int INV_HOTBAR_Y = 75;

    /** 槽位井分组：每口井覆盖 {@code span} 个 BE 库存槽（span &gt; 1 = 合并视图）。 */
    public static final class Wells {
        public final int[] inX, inY, inSpan;
        public final int[] outX, outY, outSpan;

        Wells(int[] inX, int[] inY, int[] inSpan, int[] outX, int[] outY, int[] outSpan) {
            this.inX = inX;
            this.inY = inY;
            this.inSpan = inSpan;
            this.outX = outX;
            this.outY = outY;
            this.outSpan = outSpan;
        }
    }

    /** 读数条：kind 0 = FE / 1 = 应力(转速) / 2 = 进度 / 3 = 高温。 */
    public static final class Bar {
        public final int x, y, w, h, kind;

        Bar(int x, int y, int w, int h, int kind) {
            this.x = x;
            this.y = y;
            this.w = w;
            this.h = h;
            this.kind = kind;
        }
    }

    /** 罐：src 0 = 进液 0 / 1 = 进液 1 / 2 = 出液 0 / 3 = 进气 0 / 4 = 进气 1。 */
    public static final class Tank {
        public final int x, y, w, h, src, cap, color, hi, frame;
        public final float labelX, valX;
        public final int labelY, valY, labelMaxW, valMaxW;
        public final boolean twoLineVal;

        Tank(int x, int y, int w, int h, int src, int cap, int color, int hi, int frame,
             float labelX, int labelY, int labelMaxW, float valX, int valY, int valMaxW,
             boolean twoLineVal) {
            this.x = x;
            this.y = y;
            this.w = w;
            this.h = h;
            this.src = src;
            this.cap = cap;
            this.color = color;
            this.hi = hi;
            this.frame = frame;
            this.labelX = labelX;
            this.labelY = labelY;
            this.labelMaxW = labelMaxW;
            this.valX = valX;
            this.valY = valY;
            this.valMaxW = valMaxW;
            this.twoLineVal = twoLineVal;
        }
    }

    /** 按钮图标语义（像素图案在 client/gui/PanelIcons 绘制；本枚举零 MC import）。 */
    public enum Icon {
        PLAY, PAUSE, RESET, AUTO, PREV, NEXT, EXTRACT, RECIPE,
        STAR, GOLD, IRIDIUM,
        FLAME_HIGH, FLAME_LOW, EMERGENCY,
        INGOT, MOLTEN,
        BLOCK_BEDROCK, BLOCK_GOLD, BLOCK_IRON, COMPRESS, DECOMPRESS,
        HELMET, CHESTPLATE, LEGGINGS, BOOTS, SWORD, PICKAXE, AXE, SHOVEL, HOE
    }

    /** 按钮动作语义（屏幕换算成 EndgameMachineControl 的按钮 id）。 */
    public enum Action {
        /** 运行 / 恢复（id 0）。 */
        RUN,
        /** 暂停（id 1）。 */
        PAUSE,
        /** 复位（id 2）。 */
        RESET,
        /** 自动切换（id 3）。 */
        AUTO,
        /** 上一档（id 4）。 */
        PREV,
        /** 下一档（id 5）。 */
        NEXT,
        /** 取出成品（id 6）。 */
        EXTRACT,
        /** 直接选中配方组 arg（id 10 + arg）。 */
        SELECT,
        /** 空间压缩工厂：选材料模式 arg（0..2），按当前方向换算成 10 + arg*2 + dir。 */
        SELECT_MODE,
        /** 空间压缩工厂：选方向 arg（0 压缩 / 1 解压），按当前模式换算成 10 + mode*2 + arg。 */
        SELECT_DIR
    }

    /** 一颗按钮：坐标 / 图标 / 动作 / 悬停 lang 键。 */
    public static final class Button {
        public final int x, y, w, h;
        public final Icon icon;
        public final Action action;
        public final int arg;
        public final String tipKey;

        Button(int x, int y, int w, int h, Icon icon, Action action, int arg, String tipKey) {
            this.x = x;
            this.y = y;
            this.w = w;
            this.h = h;
            this.icon = icon;
            this.action = action;
            this.arg = arg;
            this.tipKey = tipKey;
        }

        public boolean contains(double lx, double ly) {
            return lx >= this.x && lx < this.x + this.w
                    && ly >= this.y && ly < this.y + this.h;
        }
    }

    private static final String TIP = "gui.unit_operations.endgame.btn.";

    private static Button b(int x, int y, int w, int h, Icon icon, Action action, int arg,
                            String tip) {
        return new Button(x, y, w, h, icon, action, arg, TIP + tip);
    }

    /** 一台机器的面板动态区规格。 */
    public static final class Spec {
        public final Wells wells;
        public final Bar[] bars;
        public final Tank[] tanks;
        /** 状态 LED 5×5 框左上 / 状态文字左 x,y / 右侧提示右对齐 x,y（-1 = 无）。 */
        public final int ledX, ledY, statusX, statusY, hintRightX, hintY, statusMaxW;
        public final int[] decoWells;
        public final String[] chips;
        public final int chipsX, chipsY;
        /** 底部图标按钮（面板局部坐标；渲染与命中共用）。 */
        public final Button[] buttons;
        /** 配方格（仅基岩合金锻造台：3×3 九格；可为 null）。 */
        public final Button[] recipeCells;
        public final int recipeGridX, recipeGridY, recipeCellsPerRow;
        public final boolean lightFin;

        Spec(Wells wells, Bar[] bars, Tank[] tanks,
             int ledX, int ledY, int statusX, int statusY, int hintRightX, int hintY,
             int statusMaxW, int[] decoWells, String[] chips, int chipsX, int chipsY,
             Button[] buttons, Button[] recipeCells, int recipeGridX, int recipeGridY,
             int recipeCellsPerRow, boolean lightFin) {
            this.wells = wells;
            this.bars = bars;
            this.tanks = tanks;
            this.ledX = ledX;
            this.ledY = ledY;
            this.statusX = statusX;
            this.statusY = statusY;
            this.hintRightX = hintRightX;
            this.hintY = hintY;
            this.statusMaxW = statusMaxW;
            this.decoWells = decoWells;
            this.chips = chips;
            this.chipsX = chipsX;
            this.chipsY = chipsY;
            this.buttons = buttons;
            this.recipeCells = recipeCells;
            this.recipeGridX = recipeGridX;
            this.recipeGridY = recipeGridY;
            this.recipeCellsPerRow = recipeCellsPerRow;
            this.lightFin = lightFin;
        }
    }

    // ── 调色板（与 工具/gen_machine_gui_preview.py 同源）────────────────────
    private static final int BRASS_D = 0xFF75511E;
    private static final int BRASS_L = 0xFFD6A75C;
    private static final int BRASS_H = 0xFFECC883;
    private static final int COPPER_D = 0xFF733D1E;
    private static final int COPPER_M = 0xFFA75F38;
    private static final int COPPER_L = 0xFFCF8353;
    private static final int COPPER_H = 0xFFE6A87A;
    private static final int GBLUE_M = 0xFF417A98;
    private static final int GBLUE_L = 0xFFA8D2E2;
    private static final int HOT3 = 0xFFE8853F;
    private static final int HOT4 = 0xFFEEA055;

    private static final String[] CHIPS_AGG = {
        "缺电", "缺应力", "缺热", "缺料", "缺液", "缺气", "输出满", "结构未成型"};
    private static final String[] CHIPS_MOL = {
        "缺电", "缺应力", "缺热", "缺料", "缺气", "输出满", "结构未成型"};
    private static final String[] CHIPS_VOID = {
        "缺电", "缺应力", "缺热", "缺料", "缺液", "输出满", "结构未成型"};
    private static final String[] CHIPS_FOUNDRY = {
        "缺电", "缺应力", "缺热", "缺料", "缺液", "输出满", "结构未成型", "缺配方"};
    private static final String[] CHIPS_SPATIAL = {
        "缺电", "缺应力", "缺料", "缺液", "输出满", "缺配方", "结构未成型"};
    private static final String[] CHIPS_FORGE = {
        "缺电", "缺应力", "缺热", "缺料", "输出满", "结构未成型", "缺配方"};

    /** 基岩合金锻造台 3×3 配方格（顺序 = EndgameMachineControl 的 9 个配方组）。 */
    private static final Icon[] FORGE_ICONS = {
        Icon.HELMET, Icon.CHESTPLATE, Icon.LEGGINGS,
        Icon.BOOTS, Icon.SWORD, Icon.PICKAXE,
        Icon.AXE, Icon.SHOVEL, Icon.HOE};
    private static final String[] FORGE_TIPS = {
        "forge_helmet", "forge_chestplate", "forge_leggings",
        "forge_boots", "forge_sword", "forge_pickaxe",
        "forge_axe", "forge_shovel", "forge_hoe"};

    private static Button[] forgeGrid() {
        Button[] out = new Button[9];
        for (int i = 0; i < 9; i++) {
            int x = 7 + (i % 3) * 18;
            int y = 30 + (i / 3) * 18;
            out[i] = b(x, y, 18, 18, FORGE_ICONS[i], Action.SELECT, i, FORGE_TIPS[i]);
        }
        return out;
    }

    private static final Spec AGG = new Spec(
            new Wells(
                    new int[] {7, 25, 7, 25}, new int[] {30, 30, 48, 48}, new int[] {1, 1, 1, 1},
                    new int[] {47, 65, 47, 65}, new int[] {30, 30, 48, 48}, new int[] {1, 1, 1, 1}),
            new Bar[] {new Bar(7, 73, 114, 6, 0), new Bar(7, 80, 114, 6, 1),
                    new Bar(7, 87, 114, 6, 2)},
            new Tank[] {
                    new Tank(89, 30, 14, 27, 0, 4000, COPPER_M, COPPER_L, BRASS_D,
                            96.0F, 23, 18, 96.0F, 60, 18, false),
                    new Tank(109, 30, 14, 27, 3, 4000, GBLUE_M, GBLUE_L, BRASS_D,
                            116.0F, 23, 18, 116.0F, 60, 18, false)},
            7, 96, 16, 95, -1, 0, 56,
            new int[0], CHIPS_AGG, 7, 106,
            new Button[] {
                    b(7, 116, 28, 13, Icon.PLAY, Action.RUN, 0, "run"),
                    b(38, 116, 22, 13, Icon.PAUSE, Action.PAUSE, 0, "pause"),
                    b(63, 116, 34, 13, Icon.RECIPE, Action.NEXT, 0, "recipe"),
                    b(100, 116, 22, 13, Icon.AUTO, Action.AUTO, 0, "auto"),
                    b(125, 116, 22, 13, Icon.RESET, Action.RESET, 0, "reset")},
            null, 0, 0, 0, true);

    private static final Spec MOL = new Spec(
            new Wells(
                    new int[] {7, 25, 7, 25}, new int[] {30, 30, 48, 48}, new int[] {1, 1, 1, 1},
                    new int[] {53, 71, 53, 71}, new int[] {30, 30, 48, 48}, new int[] {1, 1, 1, 1}),
            new Bar[] {new Bar(7, 66, 114, 6, 0), new Bar(7, 73, 114, 6, 1),
                    new Bar(7, 80, 114, 6, 2)},
            new Tank[] {
                    new Tank(87, 31, 12, 28, 3, 4000, 0xFFBAC3C4, 0xFFE4EBEC, BRASS_D,
                            93.0F, 23, 20, 93.0F, 61, 20, false),
                    new Tank(107, 31, 12, 28, 4, 4000, 0xFFB69CFF, 0xFFDFD2FF, BRASS_D,
                            113.0F, 23, 20, 113.0F, 61, 20, false)},
            7, 96, 16, 96, 201, 97, 84,
            new int[0], CHIPS_MOL, 7, 106,
            new Button[] {
                    b(7, 116, 46, 13, Icon.STAR, Action.SELECT, 0, "star"),
                    b(56, 116, 42, 13, Icon.GOLD, Action.SELECT, 1, "gold"),
                    b(101, 116, 36, 13, Icon.IRIDIUM, Action.SELECT, 2, "iridium"),
                    b(140, 116, 28, 13, Icon.PLAY, Action.RUN, 0, "run"),
                    b(171, 116, 28, 13, Icon.RESET, Action.RESET, 0, "reset")},
            null, 0, 0, 0, true);

    private static final Spec VOID = new Spec(
            new Wells(
                    new int[] {7, 25, 7, 25}, new int[] {30, 30, 48, 48}, new int[] {1, 1, 1, 1},
                    new int[] {49, 67, 49, 67}, new int[] {30, 30, 48, 48}, new int[] {1, 1, 1, 1}),
            new Bar[] {new Bar(7, 68, 95, 7, 0), new Bar(7, 76, 95, 7, 1),
                    new Bar(7, 84, 95, 7, 2)},
            new Tank[] {
                    new Tank(92, 31, 7, 22, 0, 4000, 0xFFBD9CEE, 0xFFD8C4EE, BRASS_D,
                            95.0F, 23, 18, 95.0F, 55, 18, true)},
            7, 95, 16, 95, 201, 96, 96,
            new int[0], CHIPS_VOID, 7, 104,
            new Button[] {
                    b(7, 112, 66, 13, Icon.FLAME_HIGH, Action.SELECT, 0, "void_high"),
                    b(76, 112, 70, 13, Icon.FLAME_LOW, Action.SELECT, 1, "void_heat"),
                    b(149, 112, 52, 13, Icon.EMERGENCY, Action.SELECT, 2, "void_emergency")},
            null, 0, 0, 0, true);

    private static final Spec FOUNDRY = new Spec(
            new Wells(
                    new int[] {7, 25, 43}, new int[] {30, 30, 30}, new int[] {1, 1, 2},
                    new int[] {67, 85}, new int[] {30, 30}, new int[] {1, 3}),
            new Bar[] {new Bar(59, 50, 64, 7, 0), new Bar(59, 58, 64, 7, 1),
                    new Bar(59, 66, 64, 7, 2), new Bar(59, 74, 64, 7, 3)},
            new Tank[] {
                    new Tank(9, 57, 10, 30, 0, 4000, 0xFFB48CE6, 0xFFBD9CEE, BRASS_D,
                            14.0F, 49, 18, 14.0F, 88, 18, false),
                    new Tank(27, 57, 10, 30, 1, 4000, 0xFF4FC4B0, 0xFF5FB3B8, BRASS_D,
                            32.0F, 49, 18, 32.0F, 88, 18, false),
                    new Tank(45, 57, 10, 30, 2, 4000, HOT3, HOT4, BRASS_D,
                            50.0F, 49, 18, 50.0F, 88, 18, false)},
            7, 96, 16, 96, 201, 97, 84,
            new int[0], CHIPS_FOUNDRY, 7, 106,
            new Button[] {
                    b(7, 116, 46, 13, Icon.INGOT, Action.SELECT, 0, "foundry_ingot"),
                    b(56, 116, 46, 13, Icon.MOLTEN, Action.SELECT, 1, "foundry_molten")},
            null, 0, 0, 0, true);

    private static final Spec SPATIAL = new Spec(
            new Wells(
                    new int[] {7, 25, 43, 7}, new int[] {30, 30, 30, 48}, new int[] {1, 1, 1, 1},
                    new int[] {67}, new int[] {30}, new int[] {4}),
            new Bar[] {new Bar(67, 68, 52, 7, 0), new Bar(67, 76, 52, 7, 1),
                    new Bar(67, 84, 52, 7, 2)},
            new Tank[] {
                    new Tank(96, 31, 9, 33, 0, 4000, 0xFF8F4FD8, 0xFFC58FE8, COPPER_M,
                            100.5F, 23, 18, 114.0F, 32, 18, true)},
            7, 95, 16, 94, 201, 95, 90,
            new int[] {25, 48, 43, 48, 7, 66, 25, 66, 43, 66}, CHIPS_SPATIAL, 7, 109,
            new Button[] {
                    b(7, 118, 44, 13, Icon.BLOCK_BEDROCK, Action.SELECT_MODE, 0, "spatial_bedrock"),
                    b(53, 118, 32, 13, Icon.BLOCK_GOLD, Action.SELECT_MODE, 1, "spatial_gold"),
                    b(87, 118, 32, 13, Icon.BLOCK_IRON, Action.SELECT_MODE, 2, "spatial_iron"),
                    b(121, 118, 20, 13, Icon.COMPRESS, Action.SELECT_DIR, 0, "spatial_compress"),
                    b(143, 118, 20, 13, Icon.DECOMPRESS, Action.SELECT_DIR, 1, "spatial_decompress"),
                    b(165, 118, 20, 13, Icon.RESET, Action.RESET, 0, "reset")},
            null, 0, 0, 0, true);

    private static final Spec FORGE = new Spec(
            new Wells(
                    new int[] {65, 83, 65, 83}, new int[] {30, 30, 48, 48}, new int[] {1, 1, 1, 1},
                    new int[] {103}, new int[] {30}, new int[] {4}),
            new Bar[] {new Bar(65, 68, 56, 7, 0), new Bar(65, 76, 56, 7, 1),
                    new Bar(65, 84, 56, 7, 2)},
            new Tank[0],
            7, 96, 16, 96, -1, 0, 86,
            new int[0], CHIPS_FORGE, 7, 106,
            new Button[] {
                    b(7, 116, 34, 13, Icon.PREV, Action.PREV, 0, "prev"),
                    b(44, 116, 34, 13, Icon.NEXT, Action.NEXT, 0, "next"),
                    b(81, 116, 42, 13, Icon.AUTO, Action.AUTO, 0, "auto"),
                    b(126, 116, 44, 13, Icon.EXTRACT, Action.EXTRACT, 0, "extract"),
                    b(173, 116, 28, 13, Icon.RESET, Action.RESET, 0, "reset")},
            forgeGrid(), 7, 30, 3, false);

    // 状态行/LED 颜色（与预览 SCR / HOT / LASER 同源）
    public static final int COL_INK = 0xFF0D1013;
    public static final int COL_SCR_T = 0xFF1C2630;
    public static final int COL_SCR_S = 0xFF0D1013;
    public static final int COL_SCR_G = 0xFF4E9A5A;
    public static final int COL_SCR_A = 0xFFD9A441;
    public static final int COL_LASER_G = 0xFF63C06C;
    public static final int COL_HOT4 = 0xFFEEA055;
    public static final int COL_HOT2 = 0xFFCF6230;
    public static final int COL_ALARM = 0xFFB24A26;
    public static final int COL_CREAM_HI = 0xFFEEE7C9;
    public static final int COL_GRAPHITE_D = 0xFF545F6C;
    public static final int COL_GRAPHITE_E = 0xFF333B46;
    public static final int COL_GRAPHITE_L = 0xFF798695;
    public static final int COL_COPPER_L = COPPER_L;
    public static final int COL_COPPER_H = COPPER_H;
    public static final int COL_BRASS_L = BRASS_L;
    public static final int COL_BRASS_H = BRASS_H;
    public static final int COL_COPPER_D = COPPER_D;

    /** @return 该机器 id 的动态区规格；非 6 台终局奇观 ⇒ null */
    public static Spec of(String machineId) {
        if (machineId == null) {
            return null;
        }
        return switch (machineId) {
            case "aggregation_field" -> AGG;
            case "molecular_reassembler" -> MOL;
            case "void_distillation_tower" -> VOID;
            case "bedrock_foundry" -> FOUNDRY;
            case "spatial_compressor" -> SPATIAL;
            case "bedrock_forge" -> FORGE;
            default -> null;
        };
    }

    /** @return 是否 6 台终局奇观之一 */
    public static boolean isEndgame(String machineId) {
        return of(machineId) != null;
    }
}
