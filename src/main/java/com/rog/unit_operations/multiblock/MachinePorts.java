/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

/**
 * <b>端口 ↔ 控制器反查（O(1)，纯类，零 MC import）</b>。
 *
 * <h2>🔴 为什么禁止「扫一片包围盒找控制器」</h2>
 * 端口是结构格，很多台机器可能挨着放。扫描包围盒的写法在相邻机器上会
 * <b>随机连到别人的控制器</b>（谁先被扫到谁赢），而症状是「偶尔能进电、
 * 偶尔串料」，极难复现。正确做法是：
 * <ol>
 *   <li>端口知道自己是什么角色（{@link MachineRole#ITEM_IN} / {@link #FE} …）；</li>
 *   <li>布局表里该角色<b>恰好一格</b>（{@link MachineSpec} 构造期已钉死）；</li>
 *   <li>端口自己的世界 {@code FACING} + 该格 authored 朝向 ⇒ 一次减法得到
 *       {@code machineFacing}；</li>
 *   <li>用 {@link MachineSpec#worldOffset} 反向减一次 ⇒ 控制器坐标。</li>
 * </ol>
 * 全程只读布局表，不扫世界。剩下的「那一格真的是本机器的控制器吗」由
 * 调用方再做一次方块类型 + 朝向校验（见各 provider）。
 */
public final class MachinePorts {

    private MachinePorts() {
    }

    /**
     * 反查结果：控制器相对端口的位置 + 整机朝向。
     *
     * @param controllerDx 控制器 = 端口 + (dx,dy,dz)
     * @param controllerDy 同上
     * @param controllerDz 同上
     * @param machineFacing 整机世界朝向（= 控制器 FACING 的下标）
     * @param portCell 该角色在布局表里的格号（报缺 / 调试用）
     */
    public record Lookup(int controllerDx, int controllerDy, int controllerDz,
                         int machineFacing, int portCell) {
    }

    /**
     * 角色在布局里的唯一格号（能力反查用）。
     *
     * <p>已实现端口（ITEM/FE/STRESS）继续走 {@link MachineSpec#portCell(MachineRole)}
     * （校验 isImplementedPort）；2026-12-26 起标准流体 / 气体口（FLUID_IN / FLUID_OUT /
     * GAS 预留角色）也接真实能力，改走 {@link MachineSpec#uniqueRoleCell(MachineRole)}。
     * 其它角色 / 不是恰好一格 ⇒ 抛 {@link IllegalArgumentException}。
     */
    private static int uniqueCellFor(MachineSpec spec, MachineRole role) {
        if (role == null) {
            throw new IllegalArgumentException("角色不能为空");
        }
        if (role.isImplementedPort()) {
            return spec.portCell(role);
        }
        if (role.isReservedPort()) {
            int cell = spec.uniqueRoleCell(role);
            if (cell < 0) {
                throw new IllegalArgumentException("预留端口角色 " + role + " 在布局里不是恰好一格");
            }
            return cell;
        }
        throw new IllegalArgumentException("不是端口角色: " + role);
    }

    /**
     * <b>端口 → 控制器</b>（一次减法）。
     *
     * @param spec           机器布局
     * @param role           端口角色（已实现端口或 FLUID_IN / FLUID_OUT / GAS 等预留口；
     *                       且布局里恰好一格）
     * @param portWorldFacing 端口自己的世界水平朝向（0..3，由它的 {@code FACING} 映射而来）
     * @return 控制器偏移 + 整机朝向
     * @throws IllegalArgumentException 角色不是端口 / 布局里不是恰好一格 /
     *                                  该格没有 authored 朝向 / 朝向越界
     */
    public static Lookup controllerFromPort(MachineSpec spec, MachineRole role,
                                            int portWorldFacing) {
        if (spec == null) {
            throw new IllegalArgumentException("spec 不能为空");
        }
        return controllerFromCell(spec, uniqueCellFor(spec, role), portWorldFacing);
    }

    /**
     * <b>按指定格号反查控制器</b>（支持同一角色多格，如 {@code fuel_cell_plant} 的
     * 双 GAS 口 GAS_H2 / GAS_O2）。
     *
     * @param spec            机器布局
     * @param cell            端口格号（{@link MachineSpec#cellIndex(int, int, int)}）
     * @param portWorldFacing 端口自己的世界水平朝向（0..3）
     * @return 控制器偏移 + 整机朝向 + 端口格号
     * @throws IllegalArgumentException 格号越界 / 该格没有 authored 朝向 / 朝向越界
     */
    public static Lookup controllerFromCell(MachineSpec spec, int cell, int portWorldFacing) {
        if (spec == null) {
            throw new IllegalArgumentException("spec 不能为空");
        }
        if (cell < 0 || cell >= spec.cellCount()) {
            throw new IllegalArgumentException("端口格号越界: " + cell);
        }
        int authored = spec.authoredFacing(cell);
        if (authored == MachineSpec.NO_FACING) {
            // 端口必须有一个 authored 朝向，否则「世界朝向 → 整机朝向」无解。
            throw new IllegalArgumentException("端口格 " + cell + " 没有 authored 朝向");
        }
        if (portWorldFacing < 0 || portWorldFacing >= MachineSpec.FACING_COUNT) {
            throw new IllegalArgumentException("端口世界朝向越界: " + portWorldFacing);
        }
        // 世界朝向 = authored + steps ⇒ steps = 世界 - authored。
        int steps = (portWorldFacing - authored + MachineSpec.FACING_COUNT)
                % MachineSpec.FACING_COUNT;
        // steps = machineFacing - authoredMachineFacing ⇒ 反解 machineFacing。
        int machineFacing = (steps + spec.authoredMachineFacing()) % MachineSpec.FACING_COUNT;
        int[] offset = spec.worldOffset(cell, machineFacing);
        // worldOffset 是「控制器 → 端口」，控制器 = 端口 - 偏移。
        return new Lookup(-offset[0], -offset[1], -offset[2], machineFacing, cell);
    }

    /**
     * <b>整机朝向 → 端口世界朝向</b>（自测往返用；运行期端口自己带 {@code FACING}，
     * 不需要它）。
     *
     * @param spec          布局
     * @param role          端口角色
     * @param machineFacing 整机世界朝向（0..3）
     * @return 端口在世界里的水平朝向（0..3）
     */
    public static int worldPortFacing(MachineSpec spec, MachineRole role, int machineFacing) {
        int cell = uniqueCellFor(spec, role);
        int authored = spec.authoredFacing(cell);
        if (authored == MachineSpec.NO_FACING) {
            throw new IllegalArgumentException("端口格 " + cell + " 没有 authored 朝向");
        }
        return spec.rotateFacing(authored, machineFacing);
    }

    /**
     * @param role 角色
     * @return 这个角色是不是「本批已经能建出方块」的端口
     */
    public static boolean isImplementedPort(MachineRole role) {
        return role != null && role.isImplementedPort();
    }
}
