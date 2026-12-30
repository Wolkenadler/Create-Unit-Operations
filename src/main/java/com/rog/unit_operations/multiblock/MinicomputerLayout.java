/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

/**
 * <b>1980 年代小型机（minicomputer）5×5×4 核心布局</b> —— 纯类，零 MC import。
 *
 * <h2>这是唯一真值表</h2>
 * 成型判定（{@link MachineSpec#validate}）、端口反查（{@code MachinePortPlacement}）、
 * 蓝图（{@code schematics/小型机蓝图.nbt}）与本表的逐层字面量逐格一致。改布局只能改 {@link #ROWS}。
 *
 * <h2>坐标口径（authored）</h2>
 * <pre>
 *   x 0..4（西→东）· y 0..3（下→上）· z 0..4（北/背→南/前）；整机正面朝南（+Z）。
 *   控制器 = 终端控制器 @ (2,1,4) 朝南；FE 口 @ (0,1,0) 朝西；
 *   物品输入口 @ (2,0,4) 朝南；物品输出口 @ (1,0,4) 朝西。
 * </pre>
 *
 * <h2>符号表（{@link #ROWS} 的字符）</h2>
 * <ul>
 *   <li>{@code Q} 小型机终端控制器（CONTROLLER，朝南）</li>
 *   <li>{@code C} 处理器板 / {@code S} 内存柜 / {@code M} 磁带机 / {@code P} 电源 /
 *       {@code F} 冷却风扇 / {@code R} 读卡机（SHELL，水平朝向都要求朝南）</li>
 *   <li>{@code V} 砖色耐酸砖柜体（复用 v4_cabinet_brick）—— SHELL，不约束朝向；
 *       {@code X} 控制屏面板（复用 v4_screen）—— SHELL，要求朝南（整机旋转后随整机转向；
 *       2026-12-28 起带 {@code acceptedFacingMask=ALL_FACINGS} 容差，兼容旧存档默认态）</li>
 *   <li>{@code E} 机器电力口（FE，朝西）/ {@code I} 物品输入口（ITEM_IN，朝南）/
 *       {@code O} 物品输出口（ITEM_OUT，朝西）</li>
 *   <li>{@code .} 必需空气（AIR）</li>
 * </ul>
 * <p>合计：52 结构格（1 控制器 + 3 端口 + 48 SHELL）+ 48 必需空气 = 100 包围盒。
 * 没有扩展机柜；固定主机规格见 {@link #HOST_CPU} 等常量（比晶体管主机默认强）。
 *
 * <p>🔴 2026-12-28 重置：<b>结构里的模块格数 == 固定主机列数，一一对应</b> ——
 * 处理器板 8 = CPU 8 列、内存柜 4 = 存储 4 列、电源 4 = 电源 4 列、冷却风扇 8 = 冷却 8 列、
 * 磁带机 2 = 磁带 2 列；其余机位由砖柜 {@code V}（18 格）补齐。FE 口 {@code (0,1,0)} 替换的是
 * 一格砖柜（不再替换电源格），电源 4 格完整保留在 z=1 的 x0 列。
 * <p>🔴 2026-12-28 二次修正：<b>一体连通、不分家</b> —— 不再有 z=2 整层空气把前后切成两块：
 * 底层 z=2 是一整排 5 格砖柜 {@code V}（x=0..4，y=0）把后排机柜（z=0..1）与前排终端台（z=3..4）
 * 连成同一座整体（52 个非空气格 6 邻接全连通）；z=2 的 y=1..3 仍是必需空气。
 * 后排 z=0 顶层 y=3 只保留处理器 / 风扇两列（x0/x1/x3 留空成阶梯背板），z=1 的 x3 下两格
 * （y=0..1）留空；腾出的 5 格挪给底层 z=2 的砖柜桥，总数仍是 52 结构 + 48 必需空气 = 100 格。
 */
public final class MinicomputerLayout {

    private MinicomputerLayout() {
    }

    /** 机器短 id（{@code MachineSpecs.byId} / 蓝图 / 语言键共用）。 */
    public static final String ID = "minicomputer";

    /** 包围盒：宽（X）。 */
    public static final int SIZE_X = 5;
    /** 包围盒：高（Y）。 */
    public static final int SIZE_Y = 4;
    /** 包围盒：深（Z）。 */
    public static final int SIZE_Z = 5;

    /** 控制器 authored 坐标。 */
    public static final int CONTROLLER_X = 2;
    /** 控制器 authored 坐标。 */
    public static final int CONTROLLER_Y = 1;
    /** 控制器 authored 坐标。 */
    public static final int CONTROLLER_Z = 4;

    /** 结构格数（非空气）。 */
    public static final int NON_AIR_CELLS = 52;
    /** 必需空气格数。 */
    public static final int AIR_CELLS = 48;

    // ── 固定主机规格（无扩展机柜；进 ResearchMachine#configureForHost）────────
    /** 固定 CPU 列数：速度 = 0.5 + 0.25 × 8 = ×2.5。 */
    public static final int HOST_CPU = 8;
    /** 固定存储列数：队列 = 2 × 4 = 8 槽。 */
    public static final int HOST_STORAGE = 4;
    /** 固定电源列数：FE 上限 = 8,000 × 4 = 32,000。 */
    public static final int HOST_PSU = 4;
    /** 固定冷却风扇列数：散热上限 = 55 + 10 × 8 = 135 °C。 */
    public static final int HOST_FANS = 8;
    /** 固定磁带列数：程序带预读 ×1.20（总速度 ×3.0）。 */
    public static final int HOST_TAPE = 2;

    // ── 新方块短 id（{@code MachineSpec.fullId} 会补 unit_operations:）──────
    /** 终端控制器（CONTROLLER）。 */
    public static final String TERMINAL_ID = "minicomputer_terminal";
    /** 处理器板。 */
    public static final String PROCESSOR_ID = "minicomputer_processor";
    /** 内存柜。 */
    public static final String MEMORY_ID = "minicomputer_memory";
    /** 磁带机。 */
    public static final String TAPE_ID = "minicomputer_tape_drive";
    /** 电源。 */
    public static final String PSU_ID = "minicomputer_psu";
    /** 冷却风扇。 */
    public static final String FAN_ID = "minicomputer_fan";
    /** 读卡机。 */
    public static final String READER_ID = "minicomputer_card_reader";
    // ── 复用件短 id ────────────────────────────────────────────────────────
    /** 砖色耐酸砖柜体（第四代通用件）。 */
    public static final String CABINET_ID = "v4_cabinet_brick";
    /** 控制屏面板（第四代通用件）。 */
    public static final String SCREEN_ID = "v4_screen";
    /** 机器电力口（第四代标准端口）。 */
    public static final String FE_PORT_ID = "machine_fe_port";
    /** 物品输入口（第四代标准端口）。 */
    public static final String ITEM_IN_ID = "item_input_port";
    /** 物品输出口（第四代标准端口）。 */
    public static final String ITEM_OUT_ID = "item_output_port";

    /**
     * 逐层字面量表：下标 = y（0..3），每层 5 行 = z（0..4），每行 5 字符 = x（0..4）。
     * <p>模块格数与 {@link #HOST_CPU} 等固定列数一一对应：C=8 / S=4 / P=4 / F=8 / M=2。
     */
    private static final String[] ROWS = {
            // y=0 底（z=2 整排砖柜桥 VVVVV，把后排机柜与前排终端台连成整体）
            "VVCVF",
            "PSC.F",
            "VVVVV",
            ".RRV.",
            ".OIV.",
            // y=1（(0,1,0) = FE 口，替换一格砖柜 V；z=2 以上为必需空气）
            "EVCVF",
            "PSC.F",
            ".....",
            ".VVV.",
            ".XQX.",
            // y=2
            "VVCVF",
            "PSCMF",
            ".....",
            ".....",
            ".....",
            // y=3 顶（z=0 阶梯背板只留处理器 / 风扇两列）
            "..C.F",
            "PSCMF",
            ".....",
            ".....",
            ".....",
    };

    /** 唯一的布局实例（端口反查按实例相等判断归属，必须全局同一引用）。 */
    public static final MachineSpec SPEC = build();

    /** 某层某行的 5 字符（只读自测 / 蓝图用）。 */
    public static String row(int y, int z) {
        return ROWS[y * SIZE_Z + z];
    }

    /** 字面量里的符号（{@code '.'} = 空气）。 */
    public static char symbolAt(int x, int y, int z) {
        return ROWS[y * SIZE_Z + z].charAt(x);
    }

    private static MachineSpec build() {
        MachineCell[] cells = new MachineCell[SIZE_X * SIZE_Y * SIZE_Z];
        int nonAir = 0;
        int air = 0;
        for (int y = 0; y < SIZE_Y; y++) {
            for (int z = 0; z < SIZE_Z; z++) {
                String row = ROWS[y * SIZE_Z + z];
                if (row.length() != SIZE_X) {
                    throw new IllegalStateException("MinicomputerLayout y=" + y + " z=" + z
                            + " 行宽 != " + SIZE_X);
                }
                for (int x = 0; x < SIZE_X; x++) {
                    MachineCell c = cellFor(row.charAt(x));
                    cells[(y * SIZE_Z + z) * SIZE_X + x] = c;
                    if (c.role() == MachineRole.AIR) {
                        air++;
                    } else {
                        nonAir++;
                    }
                }
            }
        }
        if (nonAir != NON_AIR_CELLS || air != AIR_CELLS) {
            throw new IllegalStateException("MinicomputerLayout 格数漂移：非空气 " + nonAir
                    + "（应 " + NON_AIR_CELLS + "）空气 " + air + "（应 " + AIR_CELLS + "）");
        }
        return new MachineSpec(ID, SIZE_X, SIZE_Y, SIZE_Z,
                CONTROLLER_X, CONTROLLER_Y, CONTROLLER_Z, MachineSpec.SOUTH, cells);
    }

    private static MachineCell cellFor(char ch) {
        return switch (ch) {
            case '.' -> new MachineCell(new String[] {MachineSpec.AIR_ID},
                    MachineSpec.NO_FACING, MachineRole.AIR, false);
            case 'Q' -> block(TERMINAL_ID, MachineRole.CONTROLLER, MachineSpec.SOUTH);
            case 'C' -> block(PROCESSOR_ID, MachineRole.SHELL, MachineSpec.SOUTH);
            case 'S' -> block(MEMORY_ID, MachineRole.SHELL, MachineSpec.SOUTH);
            case 'M' -> block(TAPE_ID, MachineRole.SHELL, MachineSpec.SOUTH);
            case 'P' -> block(PSU_ID, MachineRole.SHELL, MachineSpec.SOUTH);
            case 'F' -> block(FAN_ID, MachineRole.SHELL, MachineSpec.SOUTH);
            case 'R' -> block(READER_ID, MachineRole.SHELL, MachineSpec.SOUTH);
            case 'V' -> block(CABINET_ID, MachineRole.SHELL);
            case 'X' -> tolerantBlock(SCREEN_ID, MachineRole.SHELL, MachineSpec.SOUTH,
                    MachineCell.ALL_FACINGS);
            case 'E' -> block(FE_PORT_ID, MachineRole.FE, MachineSpec.WEST);
            case 'I' -> block(ITEM_IN_ID, MachineRole.ITEM_IN, MachineSpec.SOUTH);
            case 'O' -> block(ITEM_OUT_ID, MachineRole.ITEM_OUT, MachineSpec.WEST);
            default -> throw new IllegalStateException("MinicomputerLayout 未知符号：" + ch);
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
