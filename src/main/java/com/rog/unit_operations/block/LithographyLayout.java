/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * <b>光刻机 5(X) × 3(Z) × 4(Y) = 60 格「结构检测式」多方块的唯一权威</b> ——
 * 一个 {@code net.minecraft} 的 import 都没有的纯类
 * （工程铁律：能被离线自测验的代码必须与 MC 解耦）。
 *
 * <h2>它是什么 / 不是什么</h2>
 * 光刻机走的是<b>「结构检测」</b>装配模型（方案 {@code 思路-光刻机.md §二 乙-b}、
 * 用户 2026-10-03 拍板）：玩家用本 mod 的 12 件专用结构件<b>逐格亲手搭</b>，
 * 控制器 {@code control_panel} 在放置 / 邻居变化 / 载入时<b>核对已知的 60 个相对位置</b>，
 * 全对 ⇒ 成型（{@code FORMING} 灯亮）。
 * <p>🔴 <b>它不是「放置铺满」</b>（那是 {@link MachineMultiblock} 那套 3×2×2 的语义，
 * 本类一个字都没复用它的定长 12 格表 / {@code PART} 属性 / 级联拆）。
 * <p>🔴 <b>它也不「扫一片包围盒去找」</b>（{@link MachineMultiblock} 类 javadoc 论证过
 * 扫描会误伤相邻机器）：控制器读的是<b>自己算出来的 60 个已知世界坐标</b>，
 * 读到的方块与「这一格期望什么」逐个比 —— 两台机器各核各自的表，<b>不误判</b>。
 *
 * <h2>坐标系与朝向（🔴 整台镜像在这里算，不在方块层散着写）</h2>
 * <ul>
 *   <li><b>authored 网格</b>：{@code (x, y, z)}，{@code x∈0..4 / y∈0..3 / z∈0..2}。
 *       <b>正面 = -Z</b>（{@code z=0} 那一排是正面），背面 = +Z。光轴 = 中央竖列
 *       {@code (x=2, z=1)} 竖直贯通（Y0 晶圆台 → Y1 投影物镜 → Y2 掩模台 → Y3 汞灯室）。</li>
 *   <li><b>控制器</b>（{@code control_panel} / 主机柜）在 authored {@code (2,1,0)}
 *       = <b>正面中央、从下往上第 2 层</b>。全机只有它<b>存机器状态</b>
 *       （成型态 / 蓄电罐 / 曝光进度）与能力。
 *       🔸 更正（2026-10-04）：原文写「全机<b>只有它</b>有方块实体与能力」——
 *       现在 {@code fe_port} 也有一个<b>「存在性 BE」</b>（不存状态、不 tick、不同步，
 *       只为让创想附加连接器的自动模式认得那一格）；控制器仍是唯一有<b>状态</b>的。</li>
 *   <li><b>电气接口</b>（{@code fe_port}）在 authored {@code (1,2,2)}
 *       = <b>背面、从下往上第 3 层</b>（z=2 是背面）。</li>
 *   <li>本类的 {@code (dx,dy,dz)} 偏移一律相对<b>控制器</b>，故控制器恒为 {@code (0,0,0)}。</li>
 * </ul>
 * 🔴 <b>朝向编号</b> {@code 0=north / 1=east / 2=south / 3=west}，与
 * {@link PoolGeometry} / {@link MachineLayout} <b>同一口径</b>
 * （{@code Direction.Plane.HORIZONTAL} 枚举序，<b>绝不</b>用 {@code get2DDataValue()}）。
 * {@link #worldOffset} 的四条分支与 {@link PoolGeometry#rotateOffset} 逐字相同。
 * <p>🔴 <b>整台镜像</b>：{@code machineFacing} = 控制器 {@code FACING} 的下标
 * （= 正面法线方向，正面朝北时 {@code machineFacing=NORTH}）。
 * 把整台绕 Y 顺时针转 {@code machineFacing} × 90° 即可：
 * 格子偏移走 {@link #worldOffset}，结构件朝向走 {@link #rotateFacing}。
 * 那条「结构件朝向与整机朝向的关系」<b>只住在这里</b>。
 *
 * <h2>60 格里有什么</h2>
 * <b>53 格有方块、7 格是空气</b>（用户拍板）。7 个空气格是「自由格」——
 * 正面的晶圆装卸口 + {@code z=1} 中列两侧贴着光轴的竖直透气通道，
 * <b>必须保持空气</b>（填了就不成型）。
 * <p>表格与美术侧的整台装配图 {@code 工具/gen_lithography.py#layout()} 是<b>同一份布局</b>
 * （53/7 与它逐格一致）；模型改了要两边一起改，自测第 27 组会把这张表钉死。
 *
 * <h2>⚠️ 本类验不到什么</h2>
 * 「游戏里玩家搭出来到底会不会亮」「旋转后 60 个世界坐标是不是真落在该落的地方」
 * —— 要进游戏看（本工程没有客户端）。本类保证的是<b>规则自洽</b>：
 * 表、偏移、朝向旋转、成型判定四处同源。
 *
 * @see MachineMultiblock 「放置铺满」那一套（本类刻意不复用它的定长表）
 * @see PoolGeometry 朝向编号与旋转数学的同源先例
 */
public final class LithographyLayout {

    private LithographyLayout() {
    }

    // ── 尺寸（🔴 格数全部从这三个数派生，不写死 60）────────────────────────
    /** 宽（X）。 */
    public static final int SIZE_X = 5;
    /** 深（Z）。 */
    public static final int SIZE_Z = 3;
    /** 高（Y）。 */
    public static final int SIZE_Y = 4;
    /** 总格数 = {@code SIZE_X × SIZE_Y × SIZE_Z}。 */
    public static final int CELL_COUNT = SIZE_X * SIZE_Y * SIZE_Z;

    /** 本 mod 的命名空间（拼完整方块 id 用）。 */
    public static final String NS = "unit_operations";
    /** 空气格在表里的短名。 */
    public static final String AIR = "air";
    /** 空气格拼完整之后的 id（与 {@code BuiltInRegistries.BLOCK} 的 key 口径一致）。 */
    public static final String AIR_ID = "minecraft:air";

    // ── 朝向编号（与 PoolGeometry / MachineLayout 同一口径）────────────────
    /** 北（正面法线，-Z）。 */
    public static final int NORTH = 0;
    /** 东。 */
    public static final int EAST = 1;
    /** 南。 */
    public static final int SOUTH = 2;
    /** 西。 */
    public static final int WEST = 3;
    /** 水平朝向个数。 */
    public static final int FACING_COUNT = 4;
    /** 「这一格不约束朝向」—— {@link #expectedAuthoredFacing} 的返回值。 */
    public static final int NO_FACING = -1;

    // ── 控制器的 authored 位置（相对偏移的原点）──────────────────────────────
    /** 控制器 authored x（正面中央）。 */
    public static final int CONTROLLER_X = 2;
    /** 控制器 authored y（从下往上第 2 层）。 */
    public static final int CONTROLLER_Y = 1;
    /** 控制器 authored z（正面那一排）。 */
    public static final int CONTROLLER_Z = 0;

    // ══════════════════════════════════════════════════════════════════════
    //  60 格期望表 —— [y][z][x]，与美术侧 gen_lithography.py 的整台装配逐格一致
    // ══════════════════════════════════════════════════════════════════════
    //  🔴 改这张表 = 改整机的形态。自测第 27 组会逐格比对（写死的独立副本），改一行即红。
    //  ⚠️ 顺序是 [y][z][x]（不是直觉的 [x][y][z]）—— 与 cellIndex 的算法对齐，见 cellIndex()。
    private static final String[][][] ID = {
            {   // Y0 —— 基座 + 晶圆台
                    {"plinth", "plinth", AIR, "plinth", "plinth"},          // z=0 正面（中间是晶圆装卸口）
                    {"plinth", "plinth", "wafer_stage", "plinth", "plinth"}, // z=1 光轴：晶圆台
                    {"plinth", "plinth", "plinth", "plinth", "plinth"},      // z=2 背面
            },
            {   // Y1 —— 投影物镜 + 主机柜
                    {"frame_post", "casing", "control_panel", "casing", "frame_post"}, // z=0 正面：控制器居中
                    {"casing", AIR, "lens_barrel", AIR, "casing"},                     // z=1 光轴：镜筒，两侧透气
                    {"frame_post", "casing", "casing", "casing", "frame_post"},        // z=2 背面
            },
            {   // Y2 —— 掩模台
                    {"frame_post", "casing", "viewport", "casing", "frame_post"},  // z=0 正面：掩模插入口
                    {"vent_panel", AIR, "reticle_stage", AIR, "vent_panel"},       // z=1 光轴：掩模台，两侧透气
                    {"frame_post", "fe_port", "viewport", "casing", "frame_post"},  // z=2 背面：电气接口
            },
            {   // Y3 —— 汞灯室（光源腔）
                    {"frame_post", "frame_beam", "viewport", "frame_beam", "frame_post"},
                    {"vent_panel", AIR, "source_chamber", AIR, "vent_panel"},        // z=1 光轴：汞灯室，两侧透气
                    {"frame_post", "frame_beam", "casing", "frame_beam", "frame_post"},
            },
    };

    /** 控制器那一格（从表里现找，不写死下标）。 */
    private static final int CONTROLLER_CELL = findCell("control_panel");
    /** 电气接口那一格（从表里现找，不写死下标）。 */
    private static final int FE_PORT_CELL = findCell("fe_port");

    /** 从 {@link #ID} 里现找某一短名第一次出现的格子号（找不到立刻炸，别静默给 0）。 */
    private static int findCell(String shortId) {
        for (int c = 0; c < CELL_COUNT; c++) {
            if (shortId.equals(shortIdAt(c))) {
                return c;
            }
        }
        throw new IllegalStateException("光刻机布局里找不到方块: " + shortId);
    }

    private static String shortIdAt(int cell) {
        return ID[cellY(cell)][cellZ(cell)][cellX(cell)];
    }

    // ── 格号 ↔ 坐标 ────────────────────────────────────────────────────────

    /**
     * {@code (x,y,z)} → 格号。算法 = {@code (y*SIZE_Z + z)*SIZE_X + x}
     * （先按层、再按排、最后按列，与 {@link #ID} 的 {@code [y][z][x]} 同序）。
     *
     * @throws IllegalArgumentException 任一坐标越界
     */
    public static int cellIndex(int x, int y, int z) {
        requireX(x);
        requireY(y);
        requireZ(z);
        return (y * SIZE_Z + z) * SIZE_X + x;
    }

    /** 格号的 x 分量。 */
    public static int cellX(int cell) {
        requireCell(cell);
        return cell % SIZE_X;
    }

    /** 格号的 z 分量。 */
    public static int cellZ(int cell) {
        requireCell(cell);
        return (cell / SIZE_X) % SIZE_Z;
    }

    /** 格号的 y 分量。 */
    public static int cellY(int cell) {
        requireCell(cell);
        return cell / (SIZE_X * SIZE_Z);
    }

    // ── 表查询 ─────────────────────────────────────────────────────────────

    /** 方块格数（53）—— 从表数出来，不写死。 */
    public static int blockCellCount() {
        int n = 0;
        for (int c = 0; c < CELL_COUNT; c++) {
            if (!isAir(c)) {
                n++;
            }
        }
        return n;
    }

    /** 空气格数（7）—— 从表数出来，不写死。 */
    public static int airCellCount() {
        return CELL_COUNT - blockCellCount();
    }

    /** 这一格期望是空气吗。 */
    public static boolean isAir(int cell) {
        return AIR.equals(shortIdAt(cell));
    }

    /**
     * 这一格期望的<b>完整方块 id</b>（与 {@code BuiltInRegistries.BLOCK.getKey(...).toString()} 同口径）。
     * 空气格返回 {@code "minecraft:air"}。
     */
    public static String expectedId(int cell) {
        String s = shortIdAt(cell);
        return AIR.equals(s) ? AIR_ID : NS + ":" + s;
    }

    /**
     * 这一格期望的<b>结构件朝向</b>（authored，整机朝北时的朝向下标；不约束则
     * {@link #NO_FACING}）。只对 3 件方向性结构件（{@code control_panel / viewport / fe_port}）
     * 有值，其余格恒 {@link #NO_FACING}。
     * <p>规则：<b>特征面朝外</b>——正面（z=0）的件特征面朝 -Z ＝ {@link #NORTH}，
     * 背面（z=2）的件特征面朝 +Z ＝ {@link #SOUTH}。
     */
    public static int expectedAuthoredFacing(int cell) {
        int x = cellX(cell);
        int y = cellY(cell);
        int z = cellZ(cell);
        if (x == 2 && z == 0 && (y == 1 || y == 2 || y == 3)) {
            return NORTH;   // 正面：控制器 / 掩模插入口 / 顶部观察窗，特征面朝 -Z
        }
        if (x == 2 && y == 2 && z == 2) {
            return SOUTH;   // 背面观察窗，特征面朝 +Z
        }
        if (x == 1 && y == 2 && z == 2) {
            return SOUTH;   // fe_port，警示面朝 +Z（朝外那一面）
        }
        return NO_FACING;
    }

    /** 控制器那一格。 */
    public static int controllerCell() {
        return CONTROLLER_CELL;
    }

    /** 电气接口（{@code fe_port}）那一格。 */
    public static int fePortCell() {
        return FE_PORT_CELL;
    }

    // ── 偏移与朝向旋转（整台镜像的唯一算法）────────────────────────────────

    /**
     * <b>某一格相对控制器的世界偏移</b>（把整台按 {@code machineFacing} 顺时针转到位）。
     * <p>{@code dy} 不受水平旋转影响；{@code (dx,dz)} 走四条与
     * {@link PoolGeometry#rotateOffset} 逐字相同的分支。
     *
     * @param cell          格号
     * @param machineFacing 整机水平朝向（0..3）
     * @return {@code {dx,dy,dz}}（相对控制器的偏移）
     * @throws IllegalArgumentException 格号 / 朝向不认识
     */
    public static int[] worldOffset(int cell, int machineFacing) {
        requireCell(cell);
        requireFacing(machineFacing);
        int dx = cellX(cell) - CONTROLLER_X;
        int dz = cellZ(cell) - CONTROLLER_Z;
        int dy = cellY(cell) - CONTROLLER_Y;
        int ox;
        int oz;
        switch (machineFacing) {
            case EAST -> {
                ox = -dz;
                oz = dx;
            }
            case SOUTH -> {
                ox = -dx;
                oz = -dz;
            }
            case WEST -> {
                ox = dz;
                oz = -dx;
            }
            default -> {
                ox = dx;
                oz = dz;
            }
        }
        return new int[] {ox, dy, oz};
    }

    /**
     * 结构件 authored 朝向 → 世界朝向（整机顺时针转 {@code machineFacing} × 90°）。
     *
     * @param authoredFacing authored 朝向下标（0..3）
     * @param machineFacing  整机朝向下标（0..3）
     * @return 世界朝向下标
     */
    public static int rotateFacing(int authoredFacing, int machineFacing) {
        requireFacing(authoredFacing);
        requireFacing(machineFacing);
        return (authoredFacing + machineFacing) % FACING_COUNT;
    }

    /** 反向水平朝向（{@code north↔south / east↔west}）。 */
    public static int oppositeFacing(int facing) {
        requireFacing(facing);
        return (facing + 2) % FACING_COUNT;
    }

    /**
     * <b>从 fe_port 自己的朝向反推整机朝向</b> —— fe_port 的特征面朝外（＝背面法线），
     * 故整机正面法线 = 它的反向。
     * <p>块级能力 provider 用它从「被问的那一格」O(1) 推回控制器位置（见
     * {@code ModBlockCapabilities}），不必扫描。
     *
     * @param fePortFacing fe_port 的世界朝向下标（0..3）
     * @return 整机朝向下标（0..3）
     */
    public static int machineFacingFromFePortFacing(int fePortFacing) {
        return oppositeFacing(fePortFacing);
    }

    // ── 成型判定（纯函数：喂进「那一格实际是什么」，返回成型与否 + 错在哪）──

    /**
     * <b>成型判定</b> —— 把控制器读到的「60 格实际是什么」喂进来，逐格比对期望表。
     *
     * <p>🔴 两块数组必须<b>恰好 60 长</b>、且按 {@link #cellIndex} 排
     * （长度不对立刻抛 —— 静默按 0 处理会把「没读完」当成「全对」）。
     * <p>🔴 空气格只比 id（必须空气），不比朝向。方向性结构件<b>既比 id 也比朝向</b>
     * （{@code actualFacing[cell]} 要等于 {@link #rotateFacing}(authored, machineFacing)）——
     * 这是「整台镜像」在判定侧的落点：机器转 90°，件也必须跟着转 90°。
     *
     * @param actualId      每格实际的完整方块 id（{@code "unit_operations:casing"} 之类）
     * @param actualFacing  每格实际的水平朝向下标（0..3；{@code hasProperty(FACING)} 为假时用
     *                      {@link #NO_FACING}）
     * @param machineFacing 整机水平朝向（控制器 FACING 的下标）
     * @return 判定结果（{@link Result#formed()} 为真 = 整台成型）
     * @throws IllegalArgumentException 数组长度不对 / 朝向不认识
     */
    public static Result validate(String[] actualId, int[] actualFacing, int machineFacing) {
        requireFacing(machineFacing);
        if (actualId == null || actualId.length != CELL_COUNT) {
            throw new IllegalArgumentException("actualId 必须恰好 " + CELL_COUNT + " 长");
        }
        if (actualFacing == null || actualFacing.length != CELL_COUNT) {
            throw new IllegalArgumentException("actualFacing 必须恰好 " + CELL_COUNT + " 长");
        }
        int[] bad = new int[CELL_COUNT];
        int n = 0;
        for (int c = 0; c < CELL_COUNT; c++) {
            if (isAir(c)) {
                continue;   // 2026-12-27：强制空气去掉 —— 空白格放什么都行
            }
            boolean ok = expectedId(c).equals(actualId[c]);
            if (ok) {
                int authored = expectedAuthoredFacing(c);
                if (authored != NO_FACING) {
                    ok = actualFacing[c] == rotateFacing(authored, machineFacing);
                }
            }
            if (!ok) {
                bad[n++] = c;
            }
        }
        int[] cells = new int[n];
        System.arraycopy(bad, 0, cells, 0, n);
        return new Result(cells);
    }

    /** {@link #validate} 的结果：错了几格、错在哪几格。 */
    public static final class Result {

        private final int[] mismatchCells;

        Result(int[] mismatchCells) {
            this.mismatchCells = mismatchCells;
        }

        /** 成型了吗。 */
        public boolean formed() {
            return mismatchCells.length == 0;
        }

        /** 对不上的格子数。 */
        public int mismatchCount() {
            return mismatchCells.length;
        }

        /** 对不上的格子号（副本，调用方改不动）。 */
        public int[] mismatchCells() {
            return mismatchCells.clone();
        }
    }

    // ── 反查（护目镜代理：结构件 → 控制器）──────────────────────────────────
    //
    //   🔴 为什么需要这一段（2026-10-03 本轮）：Create 的护目镜只认「被悬停坐标处的 BE」
    //      （GoggleOverlayRenderer.proxiedOverlayPosition → getBlockEntity → instanceof
    //      IHaveGoggleInformation，javap 已核），结构件本身没有能报数的 BE
    //      （🔸 2026-10-04：fe_port 有了一个「存在性 BE」，但它【不】实现
    //       IHaveGoggleInformation ⇒ 读数仍靠代理到控制器）
    //      ⇒ 其余 11 件的护目镜是哑的。Create 自己留了第二条路
    //      （IProxyHoveringInformation，**方块层**钩子）：悬停的方块可以把读数「代理」
    //      到另一格的 BE 上（先例 = WaterWheelStructuralBlock）。
    //      本节提供代理要用的**纯几何反查**；对世界的探测在 StructurePartBlock 里。

    /** 反查候选的步长：每行 {@code {dx, dy, dz, machineFacing}}。 */
    public static final int CANDIDATE_STRIDE = 4;

    /** 「不是光刻机的件」/「找不到」时返回的空表（调用方不必判 null）。 */
    private static final int[][] NO_CANDIDATES = new int[0][];

    /** 空格号表。 */
    private static final int[] EMPTY_CELLS = new int[0];

    /** shortId → 该件在整机里的全部格号（升序）。 */
    private static final Map<String, int[]> CELLS_BY_ID = buildCellsById();

    /** shortId → 该件 → 控制器的全部候选偏移（每行 {@code {dx,dy,dz,machineFacing}}）。 */
    private static final Map<String, int[][]> OFFSETS_BY_ID = buildOffsetsById();

    /**
     * <b>结构件 → 控制器</b> 的全部候选偏移：
     * {@code 控制器世界坐标 = 结构件世界坐标 + (dx,dy,dz)}。
     *
     * <p>每一行还带一个 {@code machineFacing}（{@code 0..3}）——那个偏移是<b>按这个整机
     * 朝向</b>算出来的 ⇒ 调用方<b>必须</b>校验「落在该位置的控制器，其朝向恰好等于它」，
     * 否则会把相邻机器的件认错。
     *
     * <p>🔴 <b>只取「这一件的短 id 会出现在哪些格」的候选</b>（不是 60 格全取）——
     * 这是精确性的来源：候选偏移 + 控制器朝向校验 ⇒ 悬停的那一格<b>必然</b>是那台机器的
     * 第 c 格（因为 {@link #worldOffset} 铺满的正是那 60 格）。60 格全取会让
     * 「贴着机器的散件」误报 —— 误报比不报更糟（玩家会被引到别人家的机器上）。
     *
     * <p>🔴 对称件与方向件<b>一视同仁</b>（都列 4 个朝向）：方向件自身的 {@code FACING}
     * 只是「能少试几个」的剪枝，对正确性不必要，故不引入（少一处能写错的映射）。
     *
     * <p>🔴 <b>返回的是缓存的只读表，禁止改写。</b>
     *
     * @param shortId 结构件短 id（{@link StructureShapes#IDS} 里的那种）
     * @return 每行 {@code {dx,dy,dz,machineFacing}}；不是光刻机的件 ⇒ 空表
     */
    public static int[][] controllerOffsetCandidates(String shortId) {
        int[][] table = OFFSETS_BY_ID.get(shortId);
        return table == null ? NO_CANDIDATES : table;
    }

    /**
     * 期望是 {@code shortId} 这件方块的全部格号（升序）。
     * <p>不是光刻机的件（如 {@code gas_chamber}）⇒ 空数组，<b>不抛</b>
     * （收集室不在本机的 60 格里，它有自己的 BE 与读数）。
     * <p>🔴 <b>返回缓存的只读数组，禁止改写。</b>
     */
    public static int[] cellsOf(String shortId) {
        int[] cells = CELLS_BY_ID.get(shortId);
        return cells == null ? EMPTY_CELLS : cells;
    }

    private static Map<String, int[]> buildCellsById() {
        Map<String, List<Integer>> acc = new HashMap<>();
        for (int c = 0; c < CELL_COUNT; c++) {
            if (isAir(c)) {
                continue;
            }
            acc.computeIfAbsent(shortIdAt(c), k -> new ArrayList<>()).add(c);
        }
        Map<String, int[]> out = new HashMap<>();
        for (Map.Entry<String, List<Integer>> e : acc.entrySet()) {
            List<Integer> list = e.getValue();
            int[] arr = new int[list.size()];
            for (int i = 0; i < arr.length; i++) {
                arr[i] = list.get(i);
            }
            out.put(e.getKey(), arr);
        }
        return Map.copyOf(out);
    }

    private static Map<String, int[][]> buildOffsetsById() {
        Map<String, int[][]> out = new HashMap<>();
        for (Map.Entry<String, int[]> e : CELLS_BY_ID.entrySet()) {
            int[] cells = e.getValue();
            int[][] rows = new int[cells.length * FACING_COUNT][];
            int n = 0;
            for (int cell : cells) {
                for (int f = 0; f < FACING_COUNT; f++) {
                    int[] o = worldOffset(cell, f);
                    // worldOffset 是「控制器 → 格」，故控制器 = 结构件 - 偏移。
                    rows[n++] = new int[] {-o[0], -o[1], -o[2], f};
                }
            }
            out.put(e.getKey(), rows);
        }
        return Map.copyOf(out);
    }

    // ── 入参校验（拼错 / 越界一律抛，不静默给 0）────────────────────────────

    private static void requireCell(int cell) {
        if (cell < 0 || cell >= CELL_COUNT) {
            throw new IllegalArgumentException("光刻机格号越界: " + cell);
        }
    }

    private static void requireX(int x) {
        if (x < 0 || x >= SIZE_X) {
            throw new IllegalArgumentException("光刻机 x 越界: " + x);
        }
    }

    private static void requireY(int y) {
        if (y < 0 || y >= SIZE_Y) {
            throw new IllegalArgumentException("光刻机 y 越界: " + y);
        }
    }

    private static void requireZ(int z) {
        if (z < 0 || z >= SIZE_Z) {
            throw new IllegalArgumentException("光刻机 z 越界: " + z);
        }
    }

    private static void requireFacing(int facing) {
        if (facing < 0 || facing >= FACING_COUNT) {
            throw new IllegalArgumentException("未知的水平朝向: " + facing);
        }
    }
}
