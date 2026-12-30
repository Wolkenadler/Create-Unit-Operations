/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * <b>一台多方块机器的完整布局数据 + 校验引擎</b> —— 纯 record，零 MC import。
 *
 * <h2>🔴 坐标口径（与工程现有布局同一套）</h2>
 * <ul>
 *   <li>{@code sizeX} = 宽、{@code sizeZ} = 深、{@code sizeY} = 高
 *       （任务书原话「宽×深×高 = X×Z×Y」）；</li>
 *   <li>authored 网格 {@code x∈[0,sizeX)}、{@code y∈[0,sizeY)}、{@code z∈[0,sizeZ)}；</li>
 *   <li>格号 = {@code (y*sizeZ + z)*sizeX + x}（先层、再排、最后列）；</li>
 *   <li>所有世界偏移都<b>相对控制器</b> ⇒ 控制器恒 {@code (0,0,0)}；</li>
 *   <li>水平朝向编号 {@code 0=north / 1=east / 2=south / 3=west}，与
 *       {@code VerticalFurnaceLayout} / {@code PoolGeometry} 同一口径
 *       （<b>绝不</b>用 {@code Direction#get2DDataValue()}）。</li>
 * </ul>
 *
 * <h2>🔴 {@code authoredMachineFacing}：这张表写的时候「正面朝哪」</h2>
 * {@code VerticalFurnaceLayout} 的两张表 authored 正面恒为 north，故旋转步数 = 整机朝向。
 * 磁压机试点按用户布局把<b>中控面板放在南面、正面朝南</b> —— 如果仍按「authored 正面 =
 * north」解释，玩家按图搭出来会整体转 180°。所以本框架把「authored 正面」显式写进
 * {@link #authoredMachineFacing()}：
 * <pre>
 *   旋转步数 steps = (machineFacing - authoredMachineFacing + 4) % 4
 *   世界朝向    = (authoredFacing  + steps) % 4
 * </pre>
 * 这样「玩家把控制器朝南放」时 {@code machineFacing = SOUTH}、{@code steps = 0}，
 * authored 表就是玩家眼前的布局，不用心算 180°。
 *
 * <h2>🔴 它验得到 / 验不到什么</h2>
 * 验得到：表长、格号、偏移旋转、成型判定、包围盒、端口唯一性、表面位置。
 * 验不到：游戏里实际能不能放 / 会不会亮 —— 那要进游戏。本类保证的是<b>规则自洽</b>。
 */
public record MachineSpec(
        String id,
        int sizeX,
        int sizeY,
        int sizeZ,
        int controllerX,
        int controllerY,
        int controllerZ,
        int authoredMachineFacing,
        MachineCell[] cells) {

    // ── 命名空间 / 朝向 / 空气口径 ────────────────────────────────────────
    /** 本 mod 命名空间。 */
    public static final String NS = "unit_operations";
    /** 空气的短名。 */
    public static final String AIR = "air";
    /** 空气的完整 id。 */
    public static final String AIR_ID = "minecraft:air";
    /** 「这一格不约束朝向」。 */
    public static final int NO_FACING = -1;
    /** 北（authored 角度 0°）。 */
    public static final int NORTH = 0;
    /** 东。 */
    public static final int EAST = 1;
    /** 南。 */
    public static final int SOUTH = 2;
    /** 西。 */
    public static final int WEST = 3;
    /** 水平朝向个数。 */
    public static final int FACING_COUNT = 4;

    /** 构造校验：尺寸 / 控制器坐标 / 表长 / 控制器角色 / 端口唯一性。 */
    public MachineSpec {
        if (id == null || id.isEmpty()) {
            throw new IllegalArgumentException("MachineSpec.id 不能为空");
        }
        if (sizeX <= 0 || sizeY <= 0 || sizeZ <= 0) {
            throw new IllegalArgumentException("MachineSpec 尺寸必须为正");
        }
        if (controllerX < 0 || controllerX >= sizeX
                || controllerY < 0 || controllerY >= sizeY
                || controllerZ < 0 || controllerZ >= sizeZ) {
            throw new IllegalArgumentException("MachineSpec 控制器坐标越界");
        }
        if (authoredMachineFacing < 0 || authoredMachineFacing >= FACING_COUNT) {
            throw new IllegalArgumentException("MachineSpec.authoredMachineFacing 越界: "
                    + authoredMachineFacing);
        }
        if (cells == null || cells.length != sizeX * sizeY * sizeZ) {
            throw new IllegalArgumentException("MachineSpec.cells 长度必须等于 sizeX*sizeY*sizeZ");
        }
        for (MachineCell c : cells) {
            if (c == null) {
                throw new IllegalArgumentException("MachineSpec.cells 里不许有 null");
            }
        }
        // 控制器那一格必须真的是 CONTROLLER：否则成型后「谁是入口」没有答案。
        int controllerCell = (controllerY * sizeZ + controllerZ) * sizeX + controllerX;
        if (cells[controllerCell].role() != MachineRole.CONTROLLER) {
            throw new IllegalArgumentException("MachineSpec 控制器坐标那一格角色必须是 CONTROLLER");
        }
        // 控制器必须<b>唯一</b>：反查 / 能力 provider 都假设一台机器只有一个入口。
        int controllerCount = 0;
        for (MachineCell c : cells) {
            if (c.role() == MachineRole.CONTROLLER) {
                controllerCount++;
            }
        }
        if (controllerCount != 1) {
            throw new IllegalArgumentException("MachineSpec 必须恰好一格 CONTROLLER，实际 "
                    + controllerCount + " 格");
        }
        // 🔴 已实现的端口角色<b>至多一格</b>：反查算法是「按角色找唯一格 → 一次减法」。
        //    多格就有歧义（端口自己无法知道是哪一格），必须在构造期炸掉。
        //    允许 0 格：不是每台机器都有 FE / 应力 / 物品口（以后 22 台会各有取舍）；
        //    运行期反查先 {@code findCellByRole < 0} 跳过，不会误连。
        for (MachineRole role : MachineRole.values()) {
            if (!role.isImplementedPort()) {
                continue;
            }
            int found = 0;
            for (MachineCell c : cells) {
                if (c.role() == role) {
                    found++;
                }
            }
            if (found > 1) {
                throw new IllegalArgumentException("MachineSpec 端口角色 " + role
                        + " 至多一格，实际 " + found + " 格");
            }
        }
        cells = cells.clone();
    }

    // ── 尺寸 / 格号 ────────────────────────────────────────────────────────

    /** @return 格数 {@code sizeX*sizeY*sizeZ} */
    public int cellCount() {
        return this.sizeX * this.sizeY * this.sizeZ;
    }

    /**
     * {@code (x,y,z)} → 格号。
     *
     * @throws IllegalArgumentException 任一坐标越界
     */
    public int cellIndex(int x, int y, int z) {
        requireX(x);
        requireY(y);
        requireZ(z);
        return (y * this.sizeZ + z) * this.sizeX + x;
    }

    /** @return 格号的 x 分量 */
    public int cellX(int cell) {
        requireCell(cell);
        return cell % this.sizeX;
    }

    /** @return 格号的 z 分量 */
    public int cellZ(int cell) {
        requireCell(cell);
        return (cell / this.sizeX) % this.sizeZ;
    }

    /** @return 格号的 y 分量 */
    public int cellY(int cell) {
        requireCell(cell);
        return cell / (this.sizeX * this.sizeZ);
    }

    /** @return 这一格的 {@link MachineCell} */
    public MachineCell cell(int cell) {
        requireCell(cell);
        return this.cells[cell];
    }

    /** @return 这一格的角色 */
    public MachineRole role(int cell) {
        return cell(cell).role();
    }

    /** @return 这一格期望的默认完整 id */
    public String expectedId(int cell) {
        return cell(cell).expectedId();
    }

    /** @return 这一格的 authored 朝向下标（{@link #NO_FACING} = 不约束） */
    public int authoredFacing(int cell) {
        return cell(cell).authoredFacing();
    }

    /** @return 这一格的可接受 authored 朝向位掩码（0 = 严格比对） */
    public int acceptedFacingMask(int cell) {
        return cell(cell).acceptedFacingMask();
    }

    /** @return 这一格是否忽略 */
    public boolean isIgnored(int cell) {
        return cell(cell).ignored();
    }

    /** @return 这一格是否「必需空气」（角色 AIR） */
    public boolean isAir(int cell) {
        return cell(cell).role() == MachineRole.AIR;
    }

    /** @return 这一格是否端口角色（已实现或预留） */
    public boolean isPort(int cell) {
        return cell(cell).role().isImplementedPort() || cell(cell).role().isReservedPort();
    }

    /**
     * <b>按角色找唯一一格</b>（端口反查 / 自测用）。
     *
     * @param role 角色
     * @return 格号
     * @throws IllegalArgumentException 角色不是「恰好一格」的已实现端口 / 找不到
     */
    public int portCell(MachineRole role) {
        if (role == null || !role.isImplementedPort()) {
            throw new IllegalArgumentException("不是已实现的端口角色: " + role);
        }
        int found = -1;
        for (int cell = 0; cell < this.cells.length; cell++) {
            if (this.cells[cell].role() == role) {
                if (found >= 0) {
                    throw new IllegalArgumentException("端口角色 " + role + " 出现在多格");
                }
                found = cell;
            }
        }
        if (found < 0) {
            throw new IllegalArgumentException("端口角色 " + role + " 不在本布局里");
        }
        return found;
    }

    /**
     * @param role 任意角色
     * @return 第一个该角色的格号；没有 ⇒ {@code -1}（不抛，供通用遍历用）
     */
    public int findCellByRole(MachineRole role) {
        if (role == null) {
            return -1;
        }
        for (int cell = 0; cell < this.cells.length; cell++) {
            if (this.cells[cell].role() == role) {
                return cell;
            }
        }
        return -1;
    }

    /**
     * <b>工艺中心格（运动件 / 粒子 / 低频声的锚点格）</b>。
     *
     * <p>沿革：2026-11-26 三代布局里每台机器都有 1~N 格 {@link MachineRole#CORE}
     * （坩埚 / 卡盘 / 熔池 / 核心腔），渲染与粒子直接按 {@code findCellByRole(CORE)}
     * 锚定。2026-12-25 第四代拍板「旧 23 核心全部抛弃」，此后布局里不再有 CORE 角色，
     * 原核心位由功能件 / 专属件承担。所以这里：有 CORE 的旧布局仍返回第一格 CORE；
     * 无 CORE 的新一系 v5 布局按机器 id 返回 authored 工艺中心格：
     * <ul>
     *   <li>{@code zone_refiner} → {@code (4,2,1)}：石英横管 {@code zt} 那一行
     *       （y=2 / z=1）正中的熔区加热环 {@code v5s_zone_ring}（{@code zr}）；</li>
     *   <li>{@code crystal_puller} → {@code (2,1,3)}：炉体正面中央的坩埚炉膛
     *       {@code v5s_crucible_hearth}（{@code mc}）；籽晶杆 / 晶棒自此向上生长。</li>
     *   <li>{@code lathe} → {@code (1,2,1)}：三爪卡盘 {@code v5s_lathe_chuck} 格；</li>
     *   <li>{@code machine_tool} → {@code (2,2,2)}：卧式主轴头（刀杆 + 圆盘铣刀）格。</li>
     * </ul>
     *
     * <p>其它机器不靠本方法做运动件锚点（17 站走 {@code StationShaftRenderer}
     * 的枢轴表；池子 / 分选 / 磁压各有自己的渲染），返回 {@code -1}，调用方自行兜底。
     *
     * @return 工艺中心格号；本布局没有可用的中心格 ⇒ {@code -1}
     */
    public int processCenterCell() {
        int core = findCellByRole(MachineRole.CORE);
        if (core >= 0) {
            return core;
        }
        return switch (this.id) {
            case "zone_refiner" -> cellIndex(4, 2, 1);
            case "crystal_puller" -> cellIndex(2, 1, 3);
            case "lathe" -> cellIndex(1, 2, 1);
            case "machine_tool" -> cellIndex(2, 2, 2);
            default -> -1;
        };
    }

    /**
     * <b>某个「端口类角色」的唯一格号（含预留角色 FLUID_IN / FLUID_OUT / GAS / HEAT）</b>。
     *
     * <p>2026-12-26：标准端口 {@code machine_fluid_port} / {@code machine_gas_port} 接真实
     * 流体 / 气体能力后，能力 provider 需要按 {@link MachineRole#FLUID_IN} /
     * {@link MachineRole#FLUID_OUT} / {@link MachineRole#GAS} 反查控制器。
     * {@link #portCell(MachineRole)} 只接受「已实现端口」（ITEM/FE/STRESS），
     * 这里不要求 isImplementedPort —— 但仍只在<b>恰好一格</b>时给格号，
     * 没有或多于 1 格 ⇒ {@code -1}。
     *
     * @param role 任意端口类角色（可为 null）
     * @return 唯一格号；没有 / 多于 1 格 ⇒ {@code -1}
     */
    public int uniqueRoleCell(MachineRole role) {
        if (role == null) {
            return -1;
        }
        int found = -1;
        for (int cell = 0; cell < this.cells.length; cell++) {
            if (this.cells[cell].role() == role) {
                if (found >= 0) {
                    return -1;
                }
                found = cell;
            }
        }
        return found;
    }

    /**
     * @param shortOrFull 短 id 或完整 id
     * @return 第一个接受该 id 的格号；没有 ⇒ {@code -1}
     */
    public int findCellById(String shortOrFull) {
        if (shortOrFull == null || shortOrFull.isEmpty()) {
            return -1;
        }
        String full = fullId(shortOrFull);
        for (int cell = 0; cell < this.cells.length; cell++) {
            if (this.cells[cell].accepts(full)) {
                return cell;
            }
        }
        return -1;
    }

    /** @return 本布局里所有已实现端口角色（按格号升序）。 */
    public List<MachineRole> portRoles() {
        List<MachineRole> out = new ArrayList<>();
        for (MachineCell c : this.cells) {
            if (c.role().isImplementedPort()) {
                out.add(c.role());
            }
        }
        return out;
    }

    // ── 偏移与旋转 ────────────────────────────────────────────────────────

    /**
     * @param machineFacing 控制器世界朝向（0..3）
     * @return 从 authored「整机正面」转到 {@code machineFacing} 需要的顺时针 90° 步数
     */
    public int rotationSteps(int machineFacing) {
        requireFacing(machineFacing);
        return (machineFacing - this.authoredMachineFacing + FACING_COUNT) % FACING_COUNT;
    }

    /**
     * <b>某一格相对控制器的世界偏移</b>（整台按 {@code machineFacing} 旋转到位）。
     *
     * @param cell          格号
     * @param machineFacing 控制器世界朝向（0..3）
     * @return {@code {dx,dy,dz}}（相对控制器）
     */
    public int[] worldOffset(int cell, int machineFacing) {
        requireCell(cell);
        int steps = rotationSteps(machineFacing);
        int dx = cellX(cell) - this.controllerX;
        int dz = cellZ(cell) - this.controllerZ;
        int dy = cellY(cell) - this.controllerY;
        int ox;
        int oz;
        switch (steps) {
            case EAST -> {          // 顺时针 90°：+X 方向从 north 转到 east
                ox = -dz;
                oz = dx;
            }
            case SOUTH -> {         // 180°
                ox = -dx;
                oz = -dz;
            }
            case WEST -> {          // 顺时针 270°
                ox = dz;
                oz = -dx;
            }
            default -> {            // north：authored = world
                ox = dx;
                oz = dz;
            }
        }
        return new int[] {ox, dy, oz};
    }

    /**
     * <b>authored 朝向 → 世界朝向</b>（整台顺时针转 {@code steps} × 90°）。
     *
     * @param authoredFacing authored 朝向下标（0..3）
     * @param machineFacing  控制器世界朝向（0..3）
     * @return 世界朝向下标
     */
    public int rotateFacing(int authoredFacing, int machineFacing) {
        requireFacing(authoredFacing);
        return (authoredFacing + rotationSteps(machineFacing)) % FACING_COUNT;
    }

    /**
     * <b>这一格是否接受给定的世界实际朝向</b>（成型判定用）。
     *
     * <p>不约束朝向的格恒接受；约束朝向的格：
     * <ul>
     *   <li>{@code acceptedFacingMask == 0}（默认）：实际朝向必须严格等于
     *       {@code rotateFacing(authoredFacing, machineFacing)}；</li>
     *   <li>{@code acceptedFacingMask != 0}（容差格，如 {@code v4_screen}）：
     *       把实际世界朝向反旋转回 authored 坐标系，命中掩码里任一位即接受
     *       （{@link MachineCell#ALL_FACINGS} = 四向都接受，兼容旧存档默认朝向）。</li>
     * </ul>
     * 无 FACING 属性传 {@link #NO_FACING}（-1）：约束朝向的格直接判不接受。
     *
     * @param cell          格号
     * @param actualFacing  实际世界水平朝向下标（0..3；{@link #NO_FACING} = 无朝向属性）
     * @param machineFacing 整机世界朝向（0..3）
     * @return 朝向是否命中
     */
    public boolean acceptsFacing(int cell, int actualFacing, int machineFacing) {
        requireFacing(machineFacing);
        MachineCell c = cell(cell);
        if (!c.constrainsFacing()) {
            return true;
        }
        if (actualFacing < 0 || actualFacing >= FACING_COUNT) {
            return false;
        }
        int steps = rotationSteps(machineFacing);
        int mask = c.acceptedFacingMask();
        if (mask == 0) {
            return actualFacing == (c.authoredFacing() + steps) % FACING_COUNT;
        }
        int authoredActual = ((actualFacing - steps) % FACING_COUNT + FACING_COUNT) % FACING_COUNT;
        return (mask & (1 << authoredActual)) != 0;
    }

    // ── 成型判定 ──────────────────────────────────────────────────────────

    /**
     * {@link #validate} 的结果。
     *
     * @param formed        是否成型（没有任何对不上的格）
     * @param mismatchCells 对不上的格号（升序）
     */
    public record Result(boolean formed, int[] mismatchCells) {

        public Result {
            mismatchCells = mismatchCells == null ? new int[0] : mismatchCells.clone();
        }

        /** @return 对不上的格子数 */
        public int mismatchCount() {
            return this.mismatchCells.length;
        }

        /** @return 格号副本 */
        @Override
        public int[] mismatchCells() {
            return this.mismatchCells.clone();
        }
    }

    /**
     * <b>成型判定</b> —— 喂进「每格实际是什么 / 实际朝向」，逐格比期望。
     *
     * <p>🔴 两个数组必须<b>恰好 {@link #cellCount()} 长</b>；长度不对立刻抛
     * （静默按 0 会把「没读完」当成「全对」）。
     * <p>🔴 忽略格跳过；{@link MachineRole#AIR} 格不参与判定（不要求是空气）；有 authored 朝向的格
     * <b>既比 id 也比朝向</b>（实际朝向必须等于 {@link #rotateFacing}；带
     * {@code acceptedFacingMask} 容差的格按掩码比对，见 {@link #acceptsFacing}）。
     *
     * @param actualId      每格实际完整方块 id
     * @param actualFacing  每格实际水平朝向下标（无 FACING 属性给 {@link #NO_FACING}）
     * @param machineFacing 控制器世界朝向（0..3）
     * @return 判定结果
     */
    public Result validate(String[] actualId, int[] actualFacing, int machineFacing) {
        requireFacing(machineFacing);
        int count = cellCount();
        if (actualId == null || actualId.length != count) {
            throw new IllegalArgumentException("actualId 必须恰好 " + count + " 长");
        }
        if (actualFacing == null || actualFacing.length != count) {
            throw new IllegalArgumentException("actualFacing 必须恰好 " + count + " 长");
        }
        int[] bad = new int[count];
        int n = 0;
        for (int cell = 0; cell < count; cell++) {
            MachineCell c = this.cells[cell];
            if (c.ignored() || c.role() == MachineRole.AIR) {
                // 2026-12-27 用户口径：结构判断的强制空气去掉 —— AIR 格不参与成型判定
                // （那一格放什么都行：空气 / 装饰 / 管线都不算缺格）。
                continue;
            }
            boolean ok = c.accepts(actualId[cell]);
            if (ok && c.constrainsFacing()) {
                ok = acceptsFacing(cell, actualFacing[cell], machineFacing);
            }
            if (!ok) {
                bad[n++] = cell;
            }
        }
        int[] answer = Arrays.copyOf(bad, n);
        return new Result(n == 0, answer);
    }

    // ── 包围盒 / 表面判定 ─────────────────────────────────────────────────

    /**
     * <b>整台相对控制器的包围盒</b> {@code {minDx,minDy,minDz,maxDx,maxDy,maxDz}}。
     *
     * @param machineFacing 控制器世界朝向（0..3）
     */
    public int[] bounds(int machineFacing) {
        int minX = Integer.MAX_VALUE;
        int minY = Integer.MAX_VALUE;
        int minZ = Integer.MAX_VALUE;
        int maxX = Integer.MIN_VALUE;
        int maxY = Integer.MIN_VALUE;
        int maxZ = Integer.MIN_VALUE;
        for (int cell = 0; cell < cellCount(); cell++) {
            int[] o = worldOffset(cell, machineFacing);
            minX = Math.min(minX, o[0]);
            minY = Math.min(minY, o[1]);
            minZ = Math.min(minZ, o[2]);
            maxX = Math.max(maxX, o[0]);
            maxY = Math.max(maxY, o[1]);
            maxZ = Math.max(maxZ, o[2]);
        }
        return new int[] {minX, minY, minZ, maxX, maxY, maxZ};
    }

    /**
     * <b>这一格是不是表面格</b>（authored 包围盒六个面之一）。
     * 端口必须在表面才「看得见、够得着」；自测按这条钉住。
     *
     * @param cell 格号
     */
    public boolean isSurfaceCell(int cell) {
        requireCell(cell);
        int x = cellX(cell);
        int y = cellY(cell);
        int z = cellZ(cell);
        return x == 0 || x == this.sizeX - 1
                || y == 0 || y == this.sizeY - 1
                || z == 0 || z == this.sizeZ - 1;
    }

    // ── id 工具 ────────────────────────────────────────────────────────────

    /**
     * 短 id → 完整 id（{@code "air"} 特判成 {@code "minecraft:air"}）。
     * 布局表写字面量时只写短名，避免同一命名空间抄 45 遍。
     */
    public static String fullId(String shortId) {
        if (shortId == null || shortId.isEmpty()) {
            throw new IllegalArgumentException("shortId 不能为空");
        }
        if (AIR.equals(shortId)) {
            return AIR_ID;
        }
        return shortId.indexOf(':') >= 0 ? shortId : NS + ":" + shortId;
    }

    // ── 入参校验 ──────────────────────────────────────────────────────────

    private void requireCell(int cell) {
        if (cell < 0 || cell >= this.cells.length) {
            throw new IllegalArgumentException("机器格号越界: " + cell);
        }
    }

    private void requireX(int x) {
        if (x < 0 || x >= this.sizeX) {
            throw new IllegalArgumentException("机器 x 越界: " + x);
        }
    }

    private void requireY(int y) {
        if (y < 0 || y >= this.sizeY) {
            throw new IllegalArgumentException("机器 y 越界: " + y);
        }
    }

    private void requireZ(int z) {
        if (z < 0 || z >= this.sizeZ) {
            throw new IllegalArgumentException("机器 z 越界: " + z);
        }
    }

    private static void requireFacing(int facing) {
        if (facing < 0 || facing >= FACING_COUNT) {
            throw new IllegalArgumentException("未知的水平朝向: " + facing);
        }
    }

    /** 防御性拷贝：布局表是全局唯一真值，外部拿到副本也改不动。 */
    @Override
    public MachineCell[] cells() {
        return this.cells.clone();
    }
}
