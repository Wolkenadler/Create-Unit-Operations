/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ConcurrentHashMap;

/**
 * <b>两台多方块炉（区域熔炼炉 / 直拉单晶炉）共用的布局引擎</b> ——
 * 一个 {@code net.minecraft} 的 import 都没有的纯类
 * （工程铁律：能被离线自测验的代码必须与 MC 解耦）。
 *
 * <h2>它是什么 / 不是什么</h2>
 * 引擎与数据分离：本类只提供尺寸 / 格表访问 / 偏移 / 朝向旋转 / 校验 / 包围盒 / 反查，
 * 两张数据表在 {@link ZoneRefinerLayout#SPEC}（横躺隧道 5×3×3）与
 * {@link CrystalPullerLayout#SPEC}（竖塔 3×3×6）。控制器仍是
 * {@link ProcessStationBlock} + {@link ProcessStationBlockEntity}，
 * <b>不新起 BE 类型、不给方块加 {@code FORMED} 属性</b>（见 {@code 思路-两种竖炉多方块.md §4.3}）。
 *
 * <h2>🔴 坐标系与朝向</h2>
 * <ul>
 *   <li>authored 网格 {@code x/y/z} 各按 {@link Spec#sizeX()}/{@link Spec#sizeY()}/{@link Spec#sizeZ()}，
 *       <b>正面 = -Z</b>（{@code z=0}）；</li>
 *   <li>格号 = {@code (y*sizeZ + z)*sizeX + x}（与 {@link LithographyLayout#cellIndex} 同序）；</li>
 *   <li>所有偏移相对<b>控制器</b>（authored {@code (0,1,0)}），故控制器恒 {@code (0,0,0)}；</li>
 *   <li>朝向编号 {@code 0=north / 1=east / 2=south / 3=west}，与
 *       {@link LithographyLayout} / {@link PoolGeometry} 同一口径
 *       （{@code Direction.Plane.HORIZONTAL} 枚举序，<b>绝不</b>用 {@code get2DDataValue()}）；
 *       {@link #worldOffset} 的四条分支与 {@link LithographyLayout#worldOffset} 逐字同形，
 *       自测用同一组 {@code (cell, facing)} 交叉核对两边的旋转数学。</li>
 * </ul>
 *
 * <h2>🔴 四类格</h2>
 * <ul>
 *   <li><b>必需方块格</b>：{@code acceptedIds.length == 1} 且不是空气；</li>
 *   <li><b>必需空气格</b>：{@code acceptedIds == {minecraft:air}}，只比 id、不比朝向；</li>
 *   <li><b>自由格</b>：{@code acceptedIds.length > 1}（背面 {@code vent_panel / casing / air} 三选一）；</li>
 *   <li><b>忽略格</b>：{@code ignored == true}，{@link #validate} 直接跳过（置物台位）。</li>
 * </ul>
 *
 * <h2>⚠️ 它验不到什么</h2>
 * 「游戏里搭出来会不会亮」要进游戏看。本类保证的是<b>规则自洽</b>：表、偏移、朝向旋转、
 * 成型判定、包围盒、反查候选取自同一份 {@link Spec}。
 *
 * @see ZoneRefinerLayout 区域熔炼炉 5×3×3 横躺隧道逐格数据
 * @see CrystalPullerLayout 直拉单晶炉 3×3×6 逐格数据
 * @see StructureGate 运行期结构门（纯函数）
 */
public final class VerticalFurnaceLayout {

    private VerticalFurnaceLayout() {
    }

    // ── 命名空间 / 空气口径 ────────────────────────────────────────────────
    /** 本 mod 的命名空间（拼完整方块 id 用）。 */
    public static final String NS = "unit_operations";
    /** 空气格在数据表里的短名。 */
    public static final String AIR = "air";
    /** 空气格拼完整之后的 id（与 {@code BuiltInRegistries.BLOCK} 的 key 口径一致）。 */
    public static final String AIR_ID = "minecraft:air";

    // ── 朝向编号（与 LithographyLayout / PoolGeometry 同一口径）────────────
    /** 北（authored 正面法线，-Z）。 */
    public static final int NORTH = 0;
    /** 东。 */
    public static final int EAST = 1;
    /** 南。 */
    public static final int SOUTH = 2;
    /** 西。 */
    public static final int WEST = 3;
    /** 水平朝向个数。 */
    public static final int FACING_COUNT = 4;
    /** 「这一格不约束朝向」。 */
    public static final int NO_FACING = -1;

    // ── 数据记录 ──────────────────────────────────────────────────────────

    /**
     * 一格期望。
     *
     * @param acceptedIds  这一格接受的完整方块 id（1~3 个；{@code {minecraft:air}} = 必需空气）
     * @param authoredFacing 结构件 authored 朝向（{@link #NO_FACING} = 不约束）
     * @param ignored      忽略格（置物台位；{@link #validate} 跳过）
     */
    public record Cell(String[] acceptedIds, int authoredFacing, boolean ignored) {

        public Cell {
            if (acceptedIds == null || acceptedIds.length == 0) {
                throw new IllegalArgumentException("Cell.acceptedIds 不能为空");
            }
            if (authoredFacing != NO_FACING
                    && (authoredFacing < 0 || authoredFacing >= FACING_COUNT)) {
                throw new IllegalArgumentException("Cell.authoredFacing 越界: " + authoredFacing);
            }
            acceptedIds = acceptedIds.clone();
        }
    }

    /**
     * 一台竖炉的完整数据。
     *
     * @param id           短 id（{@code "zone_refiner"} / {@code "crystal_puller"}）
     * @param sizeX        宽（X）
     * @param sizeY        高（Y）
     * @param sizeZ        深（Z）
     * @param controllerId 控制器的短 id（authored 位置那一格期望的方块）
     * @param controllerX  控制器 authored x
     * @param controllerY  控制器 authored y
     * @param controllerZ  控制器 authored z
     * @param cells        逐格期望（下标 = {@link #cellIndex}）
     */
    public record Spec(String id, int sizeX, int sizeY, int sizeZ,
                       String controllerId, int controllerX, int controllerY, int controllerZ,
                       Cell[] cells) {

        public Spec {
            if (id == null || id.isEmpty()) {
                throw new IllegalArgumentException("Spec.id 不能为空");
            }
            if (sizeX <= 0 || sizeY <= 0 || sizeZ <= 0) {
                throw new IllegalArgumentException("Spec 尺寸必须为正");
            }
            if (controllerId == null || controllerId.isEmpty()) {
                throw new IllegalArgumentException("Spec.controllerId 不能为空");
            }
            if (controllerX < 0 || controllerX >= sizeX
                    || controllerY < 0 || controllerY >= sizeY
                    || controllerZ < 0 || controllerZ >= sizeZ) {
                throw new IllegalArgumentException("Spec 控制器坐标越界");
            }
            if (cells == null || cells.length != sizeX * sizeY * sizeZ) {
                throw new IllegalArgumentException("Spec.cells 长度必须等于 sizeX*sizeY*sizeZ");
            }
            for (Cell c : cells) {
                if (c == null) {
                    throw new IllegalArgumentException("Spec.cells 里不许有 null");
                }
            }
        }

        /** @return 格数 {@code sizeX*sizeY*sizeZ} */
        public int cellCount() {
            return sizeX * sizeY * sizeZ;
        }
    }

    /**
     * {@link #validate} 的结果。
     *
     * @param formed        是否成型（没有任何对不上的格）
     * @param mismatchCells 对不上的格号（升序）
     */
    public record Result(boolean formed, int[] mismatchCells) {

        public Result {
            if (mismatchCells == null) {
                mismatchCells = new int[0];
            } else {
                mismatchCells = mismatchCells.clone();
            }
        }

        /** @return 对不上的格子数 */
        public int mismatchCount() {
            return mismatchCells.length;
        }
    }

    // ── 数据构造小工具（两张布局表逐格写字面量时用）────────────────────────

    /** 短 id → 完整 id（{@code "air"} 特判成 {@code "minecraft:air"}）。 */
    public static String fullId(String shortId) {
        if (shortId == null || shortId.isEmpty()) {
            throw new IllegalArgumentException("shortId 不能为空");
        }
        if (AIR.equals(shortId)) {
            return AIR_ID;
        }
        return shortId.indexOf(':') >= 0 ? shortId : NS + ":" + shortId;
    }

    /** 完整 id → 短 id（只取路径部分；给报缺文案用）。 */
    public static String shortIdOf(String fullId) {
        if (fullId == null) {
            return "";
        }
        if (AIR_ID.equals(fullId)) {
            return AIR;
        }
        int i = fullId.indexOf(':');
        return i < 0 ? fullId : fullId.substring(i + 1);
    }

    /** 必需方块格（单一 id、不约束朝向）。 */
    public static Cell block(String shortId) {
        return new Cell(new String[] {fullId(shortId)}, NO_FACING, false);
    }

    /** 必需方块格（单一 id + authored 朝向；方向性结构件用）。 */
    public static Cell block(String shortId, int authoredFacing) {
        return new Cell(new String[] {fullId(shortId)}, authoredFacing, false);
    }

    /** 必需空气格（只比 id）。 */
    public static Cell air() {
        return new Cell(new String[] {AIR_ID}, NO_FACING, false);
    }

    /** 自由格（2~3 个 id 任选；第一个 = {@link #expectedId} 的默认值）。 */
    public static Cell free(String... shortIds) {
        if (shortIds == null || shortIds.length == 0) {
            throw new IllegalArgumentException("free 至少要一个 id");
        }
        String[] ids = new String[shortIds.length];
        for (int i = 0; i < shortIds.length; i++) {
            ids[i] = fullId(shortIds[i]);
        }
        return new Cell(ids, NO_FACING, false);
    }

    /** 忽略格（置物台位：空气 / {@code create:depot} / 别的方块都不判错）。 */
    public static Cell ignored() {
        return new Cell(new String[] {AIR_ID}, NO_FACING, true);
    }

    // ── 格号 ↔ 坐标 ────────────────────────────────────────────────────────

    /**
     * {@code (x,y,z)} → 格号。算法 = {@code (y*sizeZ + z)*sizeX + x}
     * （先按层、再按排、最后按列，与两张布局表的书写顺序同序）。
     *
     * @throws IllegalArgumentException 任一坐标越界
     */
    public static int cellIndex(Spec s, int x, int y, int z) {
        requireX(s, x);
        requireY(s, y);
        requireZ(s, z);
        return (y * s.sizeZ() + z) * s.sizeX() + x;
    }

    /** 格号的 x 分量。 */
    public static int cellX(Spec s, int cell) {
        requireCell(s, cell);
        return cell % s.sizeX();
    }

    /** 格号的 z 分量。 */
    public static int cellZ(Spec s, int cell) {
        requireCell(s, cell);
        return (cell / s.sizeX()) % s.sizeZ();
    }

    /** 格号的 y 分量。 */
    public static int cellY(Spec s, int cell) {
        requireCell(s, cell);
        return cell / (s.sizeX() * s.sizeZ());
    }

    /** 这一格的 {@link Cell}。 */
    public static Cell cell(Spec s, int cell) {
        requireCell(s, cell);
        return s.cells()[cell];
    }

    // ── 表查询 ─────────────────────────────────────────────────────────────

    /** 这一格接受的完整 id（副本）。 */
    public static String[] acceptedIds(Spec s, int cell) {
        return s.cells()[cell].acceptedIds().clone();
    }

    /** 这一格期望的<b>完整方块 id</b>（第一个 accepted id；报缺用）。 */
    public static String expectedId(Spec s, int cell) {
        return s.cells()[cell].acceptedIds()[0];
    }

    /** 这一格的结构件 authored 朝向（{@link #NO_FACING} = 不约束）。 */
    public static int authoredFacing(Spec s, int cell) {
        return s.cells()[cell].authoredFacing();
    }

    /** 这一格是「必需空气」吗（只比 id、不比朝向）。 */
    public static boolean isAir(Spec s, int cell) {
        String[] ids = s.cells()[cell].acceptedIds();
        return ids.length == 1 && AIR_ID.equals(ids[0]);
    }

    /** 这一格是自由格吗（{@code acceptedIds.length > 1}）。 */
    public static boolean isFree(Spec s, int cell) {
        Cell c = s.cells()[cell];
        return !c.ignored() && c.acceptedIds().length > 1;
    }

    /** 这一格是忽略格吗（置物台位）。 */
    public static boolean isIgnored(Spec s, int cell) {
        return s.cells()[cell].ignored();
    }

    /** 必需方块格数（不含空气 / 自由 / 忽略）。 */
    public static int requiredCellCount(Spec s) {
        int n = 0;
        for (Cell c : s.cells()) {
            if (!c.ignored() && c.acceptedIds().length == 1 && !isAirCell(c)) {
                n++;
            }
        }
        return n;
    }

    /** 自由格数。 */
    public static int freeCellCount(Spec s) {
        int n = 0;
        for (Cell c : s.cells()) {
            if (!c.ignored() && c.acceptedIds().length > 1) {
                n++;
            }
        }
        return n;
    }

    /** 必需空气格数。 */
    public static int airCellCount(Spec s) {
        int n = 0;
        for (Cell c : s.cells()) {
            if (!c.ignored() && isAirCell(c)) {
                n++;
            }
        }
        return n;
    }

    /** 忽略格数（置物台位）。 */
    public static int ignoredCellCount(Spec s) {
        int n = 0;
        for (Cell c : s.cells()) {
            if (c.ignored()) {
                n++;
            }
        }
        return n;
    }

    private static boolean isAirCell(Cell c) {
        return c.acceptedIds().length == 1 && AIR_ID.equals(c.acceptedIds()[0]);
    }

    // ── 偏移与朝向旋转（整台镜像的唯一算法，与 LithographyLayout 逐字同形）──

    /**
     * <b>某一格相对控制器的世界偏移</b>（把整台按 {@code machineFacing} 顺时针转到位）。
     *
     * @param cell          格号
     * @param machineFacing 整机水平朝向（0..3）
     * @return {@code {dx,dy,dz}}（相对控制器）
     * @throws IllegalArgumentException 格号 / 朝向不认识
     */
    public static int[] worldOffset(Spec s, int cell, int machineFacing) {
        requireCell(s, cell);
        requireFacing(machineFacing);
        int dx = cellX(s, cell) - s.controllerX();
        int dz = cellZ(s, cell) - s.controllerZ();
        int dy = cellY(s, cell) - s.controllerY();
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

    // ── 成型判定（纯函数：喂进「那一格实际是什么」，返回成型与否 + 错在哪）──

    /**
     * <b>成型判定</b> —— 把控制器读到的「45 / 54 格实际是什么」喂进来，逐格比对期望表。
     *
     * <p>🔴 两块数组必须<b>恰好 {@code cellCount(s)} 长</b>、且按 {@link #cellIndex} 排；
     * 长度不对<b>立刻抛</b>（静默按 0 会把「没读完」当成「全对」）。
     * <p>🔴 忽略格跳过；空气格只比 id；{@code authoredFacing != NO_FACING} 的格
     * <b>既比 id 也比朝向</b>（实际朝向必须等于 {@link #rotateFacing}(authored, machineFacing)）。
     *
     * @param actualId      每格实际的完整方块 id
     * @param actualFacing  每格实际的水平朝向下标（无 {@code FACING} 属性时用 {@link #NO_FACING}）
     * @param machineFacing 整机水平朝向（控制器 {@code FACING} 的下标）
     * @return 判定结果
     * @throws IllegalArgumentException 数组长度不对 / 朝向不认识
     */
    public static Result validate(Spec s, String[] actualId, int[] actualFacing, int machineFacing) {
        requireFacing(machineFacing);
        int count = s.cellCount();
        if (actualId == null || actualId.length != count) {
            throw new IllegalArgumentException("actualId 必须恰好 " + count + " 长");
        }
        if (actualFacing == null || actualFacing.length != count) {
            throw new IllegalArgumentException("actualFacing 必须恰好 " + count + " 长");
        }
        int[] bad = new int[count];
        int n = 0;
        Cell[] cells = s.cells();
        for (int cell = 0; cell < count; cell++) {
            Cell c = cells[cell];
            if (c.ignored() || isAir(s, cell)) {
                continue;   // 2026-12-27：强制空气去掉 —— 空气格不参与成型判定
            }
            boolean ok = false;
            for (String accepted : c.acceptedIds()) {
                if (accepted.equals(actualId[cell])) {
                    ok = true;
                    break;
                }
            }
            if (ok && c.authoredFacing() != NO_FACING) {
                ok = actualFacing[cell] == rotateFacing(c.authoredFacing(), machineFacing);
            }
            if (!ok) {
                bad[n++] = cell;
            }
        }
        int[] cells2 = new int[n];
        System.arraycopy(bad, 0, cells2, 0, n);
        return new Result(n == 0, cells2);
    }

    // ── 包围盒（渲染盒用：按整台包络算，不是 inflate 1）─────────────────────

    /**
     * <b>整台相对控制器的包围盒</b>：{@code {minDx, minDy, minDz, maxDx, maxDy, maxDz}}
     * （闭区间格坐标；渲染侧 {@code max + 1} 才是 AABB 的上界）。
     *
     * @param machineFacing 整机水平朝向（0..3）
     */
    public static int[] bounds(Spec s, int machineFacing) {
        requireFacing(machineFacing);
        int minX = Integer.MAX_VALUE;
        int minY = Integer.MAX_VALUE;
        int minZ = Integer.MAX_VALUE;
        int maxX = Integer.MIN_VALUE;
        int maxY = Integer.MIN_VALUE;
        int maxZ = Integer.MIN_VALUE;
        for (int cell = 0; cell < s.cellCount(); cell++) {
            int[] o = worldOffset(s, cell, machineFacing);
            minX = Math.min(minX, o[0]);
            minY = Math.min(minY, o[1]);
            minZ = Math.min(minZ, o[2]);
            maxX = Math.max(maxX, o[0]);
            maxY = Math.max(maxY, o[1]);
            maxZ = Math.max(maxZ, o[2]);
        }
        return new int[] {minX, minY, minZ, maxX, maxY, maxZ};
    }

    // ── 反查（护目镜代理：结构件 → 控制器）──────────────────────────────────
    //
    //   与 LithographyLayout#controllerOffsetCandidates 同一纪律：
    //   控制器世界坐标 = 结构件世界坐标 + (dx,dy,dz)，每行还带一个 machineFacing；
    //   调用方【必须】校验「落在该位置的控制器，其朝向恰好等于它」。
    //   只取「这一件会出现在哪些格」的候选 —— 贴机器的散件不会误报。

    /** 「不是这台炉的件」/「找不到」时返回的空表。 */
    private static final int[][] NO_CANDIDATES = new int[0][];

    /** 每台炉的「短 id → 候选偏移表」惰性缓存（悬停每帧调用，不重复分配）。 */
    private static final ConcurrentHashMap<Spec, ConcurrentHashMap<String, int[][]>> CANDIDATE_CACHE =
            new ConcurrentHashMap<>();

    /**
     * <b>结构件 → 控制器</b>的全部候选偏移：
     * {@code 控制器世界坐标 = 结构件世界坐标 + (dx,dy,dz)}。
     *
     * @param partId 结构件短 id（{@code StructureShapes.IDS} 里的那种）或完整 id
     * @return 每行 {@code {dx,dy,dz,machineFacing}}；不是这台炉的件 ⇒ 空表
     */
    public static int[][] controllerOffsetCandidates(Spec s, String partId) {
        if (s == null || partId == null || partId.isEmpty()) {
            return NO_CANDIDATES;
        }
        ConcurrentHashMap<String, int[][]> byId =
                CANDIDATE_CACHE.computeIfAbsent(s, k -> new ConcurrentHashMap<>());
        int[][] cached = byId.get(partId);
        if (cached != null) {
            return cached;
        }
        String full = fullId(partId);
        List<int[]> rows = new ArrayList<>();
        Cell[] cells = s.cells();
        for (int cell = 0; cell < s.cellCount(); cell++) {
            Cell c = cells[cell];
            if (c.ignored()) {
                continue;
            }
            boolean has = false;
            for (String accepted : c.acceptedIds()) {
                if (accepted.equals(full)) {
                    has = true;
                    break;
                }
            }
            if (!has) {
                continue;
            }
            for (int f = 0; f < FACING_COUNT; f++) {
                int[] o = worldOffset(s, cell, f);
                // worldOffset 是「控制器 → 格」，故控制器 = 结构件 - 偏移。
                rows.add(new int[] {-o[0], -o[1], -o[2], f});
            }
        }
        int[][] table = rows.toArray(new int[0][]);
        byId.put(partId, table);
        return table;
    }

    // ── 工位 → 数据表 ──────────────────────────────────────────────────────

    /**
     * 两台竖炉的工位 → {@link Spec}；其它 17 站返回 {@code null}。
     */
    public static Spec forStation(StationKind kind) {
        if (kind == null) {
            return null;
        }
        return switch (kind) {
            case ZONE_REFINER -> ZoneRefinerLayout.SPEC;
            case CRYSTAL_PULLER -> CrystalPullerLayout.SPEC;
            default -> null;
        };
    }

    /**
     * 两块数据表里<b>按方块 id 找格号</b>（纯函数；找不到返回 {@code -1}）。
     *
     * <p>2026-11-22 端口定案：应力端口 {@code furnace_stress_port} 成了基座结构格，
     * 控制器 BE 要按「布局表 → 格号 → {@link #worldOffset}」找到那一格并读端口的
     * 转速 / 应力，而<b>不能</b>在 Java 里再抄一份 authored 坐标。本函数就是那个
     * 唯一入口；自测也用它断言「两布局的应力端口恰好 1 格、落在指定坐标」。
     *
     * <p>匹配的是 {@link Cell#acceptedIds()} 的<b>任一</b> id（自由格也算），
     * 所以调用方若想要求「必需结构格」需自行再查 {@link #isFree}/{@link #isAir}。
     *
     * @param s         布局数据
     * @param shortOrFull 短 id（{@code "furnace_stress_port"}）或完整 id
     * @return 第一个含该 id 的格号；没有 / 入参为空 ⇒ {@code -1}
     */
    public static int findCell(Spec s, String shortOrFull) {
        if (s == null || shortOrFull == null || shortOrFull.isEmpty()) {
            return -1;
        }
        String full = shortOrFull.indexOf(':') >= 0 ? shortOrFull : fullId(shortOrFull);
        for (int cell = 0; cell < s.cellCount(); cell++) {
            for (String accepted : s.cells()[cell].acceptedIds()) {
                if (accepted.equals(full)) {
                    return cell;
                }
            }
        }
        return -1;
    }

    // ── 入参校验（拼错 / 越界一律抛，不静默给 0）────────────────────────────

    private static void requireCell(Spec s, int cell) {
        if (s == null || cell < 0 || cell >= s.cellCount()) {
            throw new IllegalArgumentException("竖炉格号越界: " + cell);
        }
    }

    private static void requireX(Spec s, int x) {
        if (s == null || x < 0 || x >= s.sizeX()) {
            throw new IllegalArgumentException("竖炉 x 越界: " + x);
        }
    }

    private static void requireY(Spec s, int y) {
        if (s == null || y < 0 || y >= s.sizeY()) {
            throw new IllegalArgumentException("竖炉 y 越界: " + y);
        }
    }

    private static void requireZ(Spec s, int z) {
        if (s == null || z < 0 || z >= s.sizeZ()) {
            throw new IllegalArgumentException("竖炉 z 越界: " + z);
        }
    }

    private static void requireFacing(int facing) {
        if (facing < 0 || facing >= FACING_COUNT) {
            throw new IllegalArgumentException("未知的水平朝向: " + facing);
        }
    }
}
