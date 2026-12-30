/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

/**
 * <b>晶体管计算机（transistor_computer）32×5×15 露天半开放异形单柜阵布局</b> —— 纯类，零 MC import。
 *
 * <h2>这是唯一真值表</h2>
 * 成型判定（{@link MachineSpec#validate}）、端口反查（{@code MachinePortPlacement}）、
 * 蓝图（{@code schematics/晶体管计算机蓝图.nbt}）与本表的逐层字面量逐格一致。
 * 改布局只能改 {@link #ROWS}；蓝图由 {@code 工具/gen_blueprint_transistor.py} 从本表解析生成。
 *
 * <h2>坐标口径（authored）</h2>
 * <pre>
 *   x 0..31（西→东）· y 0..4（下→上）· z 0..14（北/背→南/前）；整机正面朝南（+Z）。
 *   控制器 = 终端控制器 @ (15,1,14) 朝南（正面中轴主控塔中层）；
 *   FE 口 @ (0,1,7) 朝西；物品输入口 @ (15,0,14) 朝南（控制器正下方）；
 *   物品输出口 @ (0,1,14) 朝西（西翼屏墙最西格中层）。
 * </pre>
 *
 * <h2>形态（露天半开放异形单柜阵 + 正面中轴主控塔 · 统一 4 层 + 砖色填充 + 走廊整列留空）</h2>
 * 无地板、无屋顶、无围墙；过道全部 ≥ 2 格（主过道 A1 z=5..6、副过道 A2 z=11..12、
 * 中央纵向过道 x=15..16）；所有非结构格 = <b>自由格</b>（{@code ignored=true}：
 * 成型校验直接跳过、可放任意方块，不再有必需空气）。包围盒 32×5×15 = 2,400 格
 * = 1,288 结构格 + 1,112 自由格：
 * <ul>
 *   <li><b>统一 4 层</b>：所有 3 高机柜（CPU 凹形柜 / 存储 L 形柜 / 磁带 I 形柜 / 电源 I 形柜 /
 *       读卡机 I 形柜）y=0..2 模块 + y=3 {@code v4_cabinet_brick} 砖色耐酸砖顶盖（按各自俯视形状补满）；
 *       屏墙侧翼 4 高不变（3 层 v4_screen + y=3 v4_grille 顶帽）；主控塔 5 高不变；
 *       空白部分用砖色耐酸砖柜体填充：非走廊列 y=0..3 全部填实（顶盖 + 背板 / 东端板 + 单柜占地）</li>
 *   <li>后排 z=0..4：CPU 凹形柜 5×5×4 ×4（x=0..19，凹口朝南对 A1）+ 存储 L 形柜 5×4×4 ×2
 *       （x=20..29，z=1..4，切口朝南）+ 背后 z=0 v4_cabinet_brick 背板 + 东端板 x=30..31（y=0..3）</li>
 *   <li>中排 z=7..10：北半 z=7..8 朝北 电源 I 形柜 5×2×4 ×3（x=0..14）+ 磁带 I 形柜 ×3（x=17..31）；
 *       南半 z=9..10 朝南 读卡机 I 形柜 5×2×4 ×6（x=0..14 / 17..31）</li>
 *   <li>前排 z=13..14：主控塔 ★ 10×2×5（x=11..20，y=0..4；v4_cabinet_brick 两侧立柱 +
 *       v4_grille 散热底座 + y=1..3 v4_screen 整面屏墙 + y=4 顶冠 2 组风扇）+
 *       两侧对称屏墙侧翼（5 宽 / 4 宽 × 2 深 × 4 高）</li>
 *   <li><b>走廊 / 走道 188 列整列留空</b>（A1 z=5..6 64 + A2 z=11..12 64 + 中央纵向过道
 *       x=15..16 z=7..10 8 + 南门洞 x=5..6 / 25..26 z=13..14 8 + CPU 凹口 36 + 存储 L 切口 8）
 *       在 y=0..4 全为空自由格（ignored=true）：不放任何方块、不架风扇、不搭桥 / 顶楣</li>
 *   <li><b>风扇挪到 y=4</b>：12 组 = 120 格（柜顶 10 组：CPU 4 + 电源 3 + 磁带 3；
 *       主控塔顶冠 2 组），全部压在非走廊列 y=3 结构之上；原 y=3 的桥架 / 门楣 V 取消。
 *       逐层：y=0..3 每层 292 结构 / 188 自由；y=3 = V 240 + G 36 + X 16 + 自由 188；
 *       y=4 = F 120 + 自由 360</li>
 * </ul>
 *
 * <h2>符号表（{@link #ROWS} 的字符）</h2>
 * <ul>
 *   <li>{@code Q} 终端控制器（CONTROLLER，朝南）</li>
 *   <li>{@code C} CPU 凹形柜 / {@code S} 存储 L 形柜 / {@code R} 读卡机 I 形柜 /
 *       {@code F} 冷却风扇（SHELL，朝南）；{@code T} 磁带 I 形柜 / {@code P} 电源 I 形柜
 *       （SHELL，朝北）</li>
 *   <li>{@code V} 砖色耐酸砖柜体（复用 v4_cabinet_brick）与 {@code G} 通风栅（复用 v4_grille）
 *       —— SHELL，不约束朝向；{@code X} 控制屏面板（复用 v4_screen）—— SHELL，要求朝南
 *       （整机旋转后屏面随整机转向；2026-12-28 起带 {@code acceptedFacingMask=ALL_FACINGS}
 *       容差，兼容旧存档默认态）</li>
 *   <li>{@code E} 机器电力口（FE，朝西）/ {@code I} 物品输入口（ITEM_IN，朝南）/
 *       {@code O} 物品输出口（ITEM_OUT，朝西）</li>
 *   <li>{@code .} 自由格（AIR 角色 + ignored=true，不参与成型校验）</li>
 * </ul>
 * <p>合计：1,288 结构格（1 控制器 + 3 端口 + 1,284 SHELL）+ 1,112 自由格 = 2,400 包围盒。
 * 没有扩展机柜：固定主机规格 = CPU {@link #HOST_CPU} / 存储 {@link #HOST_STORAGE} /
 * 电源 {@link #HOST_PSU} / 风扇 {@link #HOST_FANS} / 磁带 {@link #HOST_TAPE}，
 * 由阵内单柜格数按「1 标准列 = 24 格」列口径直接得出（{@link #build()} 内断言）。
 */
public final class TransistorComputerLayout {

    private TransistorComputerLayout() {
    }

    /** 机器短 id（{@code MachineSpecs.byId} / 蓝图 / 语言键共用）。 */
    public static final String ID = "transistor_computer";

    /** 包围盒：宽（X）。 */
    public static final int SIZE_X = 32;
    /** 包围盒：高（Y）。 */
    public static final int SIZE_Y = 5;
    /** 包围盒：深（Z）。 */
    public static final int SIZE_Z = 15;

    /** 控制器 authored 坐标。 */
    public static final int CONTROLLER_X = 15;
    /** 控制器 authored 坐标。 */
    public static final int CONTROLLER_Y = 1;
    /** 控制器 authored 坐标。 */
    public static final int CONTROLLER_Z = 14;

    /** 结构格数（非自由格）。 */
    public static final int STRUCT_CELLS = 1288;
    /** 自由格数（AIR 角色 + ignored=true，成型校验跳过）：188 走廊列 ×5 层 + y=4 顶部空域 172。 */
    public static final int FREE_CELLS = 1112;

    // ── 固定主机规格（取消扩展机柜；由单柜列数直接得出，build() 断言）──────
    /** CPU 列数：4 台 CPU 凹形柜 × (48 格 ÷ 24 = 2 列) = 8；速度 = 0.5 + 0.25 × 8 = ×2.50。 */
    public static final int HOST_CPU = 8;
    /** 存储列数：2 台存储 L 形柜 × (48 格 ÷ 24 = 2 列) = 4；队列 = 2 × 4 = 8 槽。 */
    public static final int HOST_STORAGE = 4;
    /** 电源列数：3 台电源 I 形柜 × (18 格 ÷ 24 → 1 列) = 3；FE 上限 = 8,000 × 3 = 24,000。 */
    public static final int HOST_PSU = 3;
    /** 冷却风扇组数：12 组 × 10 格 = 120 格；散热上限 = 55 + 10 × 12 = 175 °C。 */
    public static final int HOST_FANS = 12;
    /** 磁带列数：3 台磁带 I 形柜 × (18 格 ÷ 24 → 1 列) = 3；程序带预读 ×1.30。 */
    public static final int HOST_TAPE = 3;

    // ── 新方块短 id（{@code MachineSpec.fullId} 会补 unit_operations:）────────
    /** 终端控制器（CONTROLLER）。 */
    public static final String TERMINAL_ID = "transistor_computer_terminal";
    /** CPU 凹形柜。 */
    public static final String CPU_ID = "transistor_cpu_cabinet";
    /** 存储 L 形柜。 */
    public static final String STORAGE_ID = "transistor_storage_cabinet";
    /** 磁带 I 形柜。 */
    public static final String TAPE_ID = "transistor_tape_drive";
    /** 电源 I 形柜。 */
    public static final String PSU_ID = "transistor_psu_cabinet";
    /** 读卡机 I 形柜。 */
    public static final String READER_ID = "transistor_card_reader";
    /** 冷却风扇。 */
    public static final String FAN_ID = "transistor_cooling_fan";
    // ── 复用件短 id ────────────────────────────────────────────────────────
    /** 砖色耐酸砖柜体（第四代连纹通用件，无氧配方）。 */
    public static final String CABINET_ID = "v4_cabinet_brick";
    /** 控制屏面板（第四代通用件）。 */
    public static final String SCREEN_ID = "v4_screen";
    /** 通风栅（第四代连纹通用件）。 */
    public static final String GRILLE_ID = "v4_grille";
    /** 机器电力口（第四代标准端口）。 */
    public static final String FE_PORT_ID = "machine_fe_port";
    /** 物品输入口（第四代标准端口）。 */
    public static final String ITEM_IN_ID = "item_input_port";
    /** 物品输出口（第四代标准端口）。 */
    public static final String ITEM_OUT_ID = "item_output_port";

    /**
     * 逐层字面量表：下标 = y（0..4），每层 15 行 = z（0..14），每行 32 字符 = x（0..31）。
     * 与 {@code 预览/晶体管-巨构与UI-20261227/gen_preview.py} 的最终 A 版逐格一致。
     */
    private static final String[] ROWS = {
            // y=0 底座（机柜第 1 层）
            "CCCCCCCCCCCCCCCCCCCCVVVVVVVVVVVV",  // z=0
            "CCCCCCCCCCCCCCCCCCCCSSSSSSSSSSVV",  // z=1
            "C...CC...CC...CC...CSSSSSSSSSSVV",  // z=2
            "C...CC...CC...CC...CSSS..SSS..VV",  // z=3
            "C...CC...CC...CC...CSSS..SSS..VV",  // z=4
            "................................",  // z=5
            "................................",  // z=6
            "GPPPGGPPPGGPPPG..VTTTVVTTTVVTTTV",  // z=7
            "GPPPGGPPPGGPPPG..VTTTVVTTTVVTTTV",  // z=8
            "RRRRRRRRRRRRRRR..RRRRRRRRRRRRRRR",  // z=9
            "RRRRRRRRRRRRRRR..RRRRRRRRRRRRRRR",  // z=10
            "................................",  // z=11
            "................................",  // z=12
            "XXXXX..XXXXVGGGGGGGGVXXXX..XXXXX",  // z=13
            "XXXXX..XXXXVGGGIGGGGVXXXX..XXXXX",  // z=14
            // y=1（机柜第 2 层；正面 Q / O）
            "CCCCCCCCCCCCCCCCCCCCVVVVVVVVVVVV",  // z=0
            "CCCCCCCCCCCCCCCCCCCCSSSSSSSSSSVV",  // z=1
            "C...CC...CC...CC...CSSSSSSSSSSVV",  // z=2
            "C...CC...CC...CC...CSSS..SSS..VV",  // z=3
            "C...CC...CC...CC...CSSS..SSS..VV",  // z=4
            "................................",  // z=5
            "................................",  // z=6
            "EPPPGGPPPGGPPPG..VTTTVVTTTVVTTTV",  // z=7
            "GPPPGGPPPGGPPPG..VTTTVVTTTVVTTTV",  // z=8
            "RRRRRRRRRRRRRRR..RRRRRRRRRRRRRRR",  // z=9
            "RRRRRRRRRRRRRRR..RRRRRRRRRRRRRRR",  // z=10
            "................................",  // z=11
            "................................",  // z=12
            "XXXXX..XXXXVXXXXXXXXVXXXX..XXXXX",  // z=13
            "OXXXX..XXXXVXXXQXXXXVXXXX..XXXXX",  // z=14
            // y=2（机柜第 3 层）
            "CCCCCCCCCCCCCCCCCCCCVVVVVVVVVVVV",  // z=0
            "CCCCCCCCCCCCCCCCCCCCSSSSSSSSSSVV",  // z=1
            "C...CC...CC...CC...CSSSSSSSSSSVV",  // z=2
            "C...CC...CC...CC...CSSS..SSS..VV",  // z=3
            "C...CC...CC...CC...CSSS..SSS..VV",  // z=4
            "................................",  // z=5
            "................................",  // z=6
            "GPPPGGPPPGGPPPG..VTTTVVTTTVVTTTV",  // z=7
            "GPPPGGPPPGGPPPG..VTTTVVTTTVVTTTV",  // z=8
            "RRRRRRRRRRRRRRR..RRRRRRRRRRRRRRR",  // z=9
            "RRRRRRRRRRRRRRR..RRRRRRRRRRRRRRR",  // z=10
            "................................",  // z=11
            "................................",  // z=12
            "XXXXX..XXXXVXXXXXXXXVXXXX..XXXXX",  // z=13
            "XXXXX..XXXXVXXXXXXXXVXXXX..XXXXX",  // z=14
            // y=3 统一 4 层：砖色耐酸砖柜体顶盖 / 填充（V 240）+ 侧翼顶帽（G 36）+ 主控塔屏面（X 16）+ 走廊 188 自由
            "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV",  // z=0
            "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV",  // z=1
            "V...VV...VV...VV...VVVVVVVVVVVVV",  // z=2
            "V...VV...VV...VV...VVVV..VVV..VV",  // z=3
            "V...VV...VV...VV...VVVV..VVV..VV",  // z=4
            "................................",  // z=5
            "................................",  // z=6
            "VVVVVVVVVVVVVVV..VVVVVVVVVVVVVVV",  // z=7
            "VVVVVVVVVVVVVVV..VVVVVVVVVVVVVVV",  // z=8
            "VVVVVVVVVVVVVVV..VVVVVVVVVVVVVVV",  // z=9
            "VVVVVVVVVVVVVVV..VVVVVVVVVVVVVVV",  // z=10
            "................................",  // z=11
            "................................",  // z=12
            "GGGGG..GGGGVXXXXXXXXVGGGG..GGGGG",  // z=13
            "GGGGG..GGGGVXXXXXXXXVGGGG..GGGGG",  // z=14
            // y=4 风扇层：柜顶 10 组 + 主控塔顶冠 2 组（全部压在非走廊列 y=3 结构之上；其余 360 格自由）
            "FFFFFFFFFFFFFFFFFFFF............",  // z=0
            "FFFFFFFFFFFFFFFFFFFF............",  // z=1
            "................................",  // z=2
            "................................",  // z=3
            "................................",  // z=4
            "................................",  // z=5
            "................................",  // z=6
            "FFFFFFFFFFFFFFF..FFFFFFFFFFFFFFF",  // z=7
            "FFFFFFFFFFFFFFF..FFFFFFFFFFFFFFF",  // z=8
            "................................",  // z=9
            "................................",  // z=10
            "................................",  // z=11
            "................................",  // z=12
            "...........FFFFFFFFFF...........",  // z=13
            "...........FFFFFFFFFF...........",  // z=14
    };

    /** 唯一的布局实例（端口反查按实例相等判断归属，必须全局同一引用）。 */
    public static final MachineSpec SPEC = build();

    /** 某层某行的 32 字符（只读自测 / 蓝图用）。 */
    public static String row(int y, int z) {
        return ROWS[y * SIZE_Z + z];
    }

    /** 字面量里的符号（{@code '.'} = 自由格，ignored=true 不校验）。 */
    public static char symbolAt(int x, int y, int z) {
        return ROWS[y * SIZE_Z + z].charAt(x);
    }

    private static MachineSpec build() {
        MachineCell[] cells = new MachineCell[SIZE_X * SIZE_Y * SIZE_Z];
        int struct = 0;
        int free = 0;
        int[] sym = new int[128];
        for (int y = 0; y < SIZE_Y; y++) {
            for (int z = 0; z < SIZE_Z; z++) {
                String row = ROWS[y * SIZE_Z + z];
                if (row.length() != SIZE_X) {
                    throw new IllegalStateException("TransistorComputerLayout y=" + y + " z=" + z
                            + " 行宽 != " + SIZE_X);
                }
                for (int x = 0; x < SIZE_X; x++) {
                    char ch = row.charAt(x);
                    sym[ch]++;
                    MachineCell c = cellFor(ch);
                    cells[(y * SIZE_Z + z) * SIZE_X + x] = c;
                    if (c.ignored()) {
                        free++;
                    } else if (c.role() == MachineRole.AIR) {
                        throw new IllegalStateException("TransistorComputerLayout 结构格不得是 AIR："
                                + ch);
                    } else {
                        struct++;
                    }
                }
            }
        }
        if (struct != STRUCT_CELLS || free != FREE_CELLS) {
            throw new IllegalStateException("TransistorComputerLayout 格数漂移：结构 " + struct
                    + "（应 " + STRUCT_CELLS + "）自由 " + free + "（应 " + FREE_CELLS + "）");
        }
        // 符号计数（预览 gen_preview.py EXPECT 同口径）
        checkCount(sym, 'Q', 1);
        checkCount(sym, 'I', 1);
        checkCount(sym, 'E', 1);
        checkCount(sym, 'O', 1);
        checkCount(sym, 'C', 192);
        checkCount(sym, 'S', 96);
        checkCount(sym, 'T', 54);
        checkCount(sym, 'P', 54);
        checkCount(sym, 'R', 180);
        checkCount(sym, 'F', 120);
        checkCount(sym, 'V', 348);
        checkCount(sym, 'G', 86);
        checkCount(sym, 'X', 154);
        checkCount(sym, '.', FREE_CELLS);
        // 主机列数 ↔ 单柜格数（1 标准列 = 24 格；I 形柜按每台 18 格 round(18/24)=1 列）
        int cpuCols = sym['C'] / 24;                    // 4 台 × 48 格 = 2 列/台 → 8
        int storageCols = sym['S'] / 24;                // 2 台 × 48 格 = 2 列/台 → 4
        int psuCols = (sym['P'] / 18);                  // 3 台 × 18 格 → 1 列/台 → 3
        int fanCols = sym['F'] / 10;                    // 12 组 × 10 格 → 12
        int tapeCols = (sym['T'] / 18);                 // 3 台 × 18 格 → 1 列/台 → 3
        if (cpuCols != HOST_CPU || storageCols != HOST_STORAGE || psuCols != HOST_PSU
                || fanCols != HOST_FANS || tapeCols != HOST_TAPE) {
            throw new IllegalStateException("TransistorComputerLayout 主机列数漂移："
                    + cpuCols + "/" + storageCols + "/" + psuCols + "/" + fanCols + "/" + tapeCols
                    + "（应 " + HOST_CPU + "/" + HOST_STORAGE + "/" + HOST_PSU + "/" + HOST_FANS
                    + "/" + HOST_TAPE + "）");
        }
        return new MachineSpec(ID, SIZE_X, SIZE_Y, SIZE_Z,
                CONTROLLER_X, CONTROLLER_Y, CONTROLLER_Z, MachineSpec.SOUTH, cells);
    }

    private static void checkCount(int[] sym, char ch, int expect) {
        if (sym[ch] != expect) {
            throw new IllegalStateException("TransistorComputerLayout 符号 " + ch + " 计数 " + sym[ch]
                    + "（应 " + expect + "）");
        }
    }

    private static MachineCell cellFor(char ch) {
        return switch (ch) {
            case '.' -> new MachineCell(new String[] {MachineSpec.AIR_ID},
                    MachineSpec.NO_FACING, MachineRole.AIR, true);
            case 'Q' -> block(TERMINAL_ID, MachineRole.CONTROLLER, MachineSpec.SOUTH);
            case 'C' -> block(CPU_ID, MachineRole.SHELL, MachineSpec.SOUTH);
            case 'S' -> block(STORAGE_ID, MachineRole.SHELL, MachineSpec.SOUTH);
            case 'T' -> block(TAPE_ID, MachineRole.SHELL, MachineSpec.NORTH);
            case 'P' -> block(PSU_ID, MachineRole.SHELL, MachineSpec.NORTH);
            case 'R' -> block(READER_ID, MachineRole.SHELL, MachineSpec.SOUTH);
            case 'F' -> block(FAN_ID, MachineRole.SHELL, MachineSpec.SOUTH);
            case 'V' -> block(CABINET_ID, MachineRole.SHELL);
            case 'X' -> tolerantBlock(SCREEN_ID, MachineRole.SHELL, MachineSpec.SOUTH,
                    MachineCell.ALL_FACINGS);
            case 'G' -> block(GRILLE_ID, MachineRole.SHELL);
            case 'E' -> block(FE_PORT_ID, MachineRole.FE, MachineSpec.WEST);
            case 'I' -> block(ITEM_IN_ID, MachineRole.ITEM_IN, MachineSpec.SOUTH);
            case 'O' -> block(ITEM_OUT_ID, MachineRole.ITEM_OUT, MachineSpec.WEST);
            default -> throw new IllegalStateException("TransistorComputerLayout 未知符号：" + ch);
        };
    }

    private static MachineCell block(String shortId, MachineRole role) {
        return new MachineCell(new String[] {MachineSpec.fullId(shortId)},
                MachineSpec.NO_FACING, role, false);
    }

    private static MachineCell block(String shortId, MachineRole role, int authoredFacing) {
        return new MachineCell(new String[] {MachineSpec.fullId(shortId)},
                authoredFacing, role, false);
    }

    /** 带朝向容差的格子（authoredFacing + acceptedFacingMask；v4_screen 兼容旧存档用）。 */
    private static MachineCell tolerantBlock(String shortId, MachineRole role, int authoredFacing,
                                             int acceptedFacingMask) {
        return new MachineCell(new String[] {MachineSpec.fullId(shortId)},
                authoredFacing, role, false, acceptedFacingMask);
    }
}
