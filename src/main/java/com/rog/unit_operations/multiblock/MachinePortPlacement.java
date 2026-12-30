/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

import com.rog.unit_operations.block.PoolGeometry;

import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;

/**
 * <b>端口 → 控制器 的运行期桥</b>（含 MC 类型；纯数学部分在 {@link MachinePorts}）。
 *
 * <h2>🔴 它只做三件事</h2>
 * <ol>
 *   <li><b>放置时自动朝向</b>：端口放下去时，若附近已经有一台布局匹配的控制器，
 *       就抄它算出来的世界朝向（玩家不用心算「西面朝西」）；</li>
 *   <li><b>放 / 拆通知</b>：让控制器排一次结构核对（端口是必需结构格）；</li>
 *   <li><b>能力反查</b>：provider 用它拿到控制器 BE，零世界扫描。</li>
 * </ol>
 *
 * <h2>🔴 为什么遍历「所有布局 × 4 朝向」而不是只看一个</h2>
 * 端口方块自己不知道「我属于哪台机器」——{@code item_input_port} 在磁压机上用，
 * 以后在别的机器上也可能用。遍历 {@link MachineSpecs#ALL} × 4 个整机朝向，
 * 用 {@code 控制器 = 端口 - worldOffset} 精确反推，最多 4×N 次
 * {@code getBlockEntity}（本批 N=1 ⇒ 4 次）。这<b>不是</b>扫描包围盒：
 * 每次候选都由布局表算出唯一坐标，不会「谁先扫到谁赢」。
 *
 * <h2>🔴 归属校验不能省</h2>
 * 反推出的那一格必须：① 有 {@link MultiblockController} BE；② 它的
 * {@link MultiblockController#spec()} 正好是当前遍历的布局（同一实例）；
 * ③ 它的 {@code FACING} 下标正好等于反推的 {@code machineFacing}。
 * 三条缺一条都可能把端口接到相邻的反向机器上。
 */
public final class MachinePortPlacement {

    private MachinePortPlacement() {
    }

    /** 反查命中：控制器 + 布局 + 整机朝向 + 端口格号。 */
    public record Found(MultiblockController controller, MachineSpec spec,
                        int machineFacing, int portCell) {
    }

    /** 朝向下标（0=north / 1=east / 2=south / 3=west）→ 原版方向。 */
    private static final Direction[] HORIZONTAL = {
            Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST
    };

    /** 某个角色在某台布局里的预计算绑定（一次减法反查所需的全部布局信息）。 */
    private record PortBinding(MachineSpec spec, int portCell, int[][] offsets,
                               MachinePorts.Lookup[] lookups) {
    }

    /**
     * <b>角色 → 布局绑定索引</b>（惰性 holder：首次能力查询时才读 {@link MachineSpecs#ALL}，
     * 避开类初始化顺序 / 死循环）。
     * <p>🔴 2026-12-28：能力 provider 每次查询原本要遍历全部 layout × 线性扫 cells
     * （晶体管 2,400 格）再 {@code worldOffset}；这里一次性预建，运行期按角色直取。
     * 顺序与遍历 {@link MachineSpecs#ALL} 完全一致，「谁先命中谁赢」的语义不变。
     */
    private static final class RoleIndex {
        static final Map<MachineRole, List<PortBinding>> BY_ROLE = build();

        private RoleIndex() {
        }

        private static Map<MachineRole, List<PortBinding>> build() {
            Map<MachineRole, List<PortBinding>> map = new EnumMap<>(MachineRole.class);
            for (MachineSpec spec : MachineSpecs.ALL) {
                for (MachineRole role : MachineRole.values()) {
                    if (!(role.isImplementedPort() || role.isReservedPort())) {
                        continue;
                    }
                    // 2026-12-29：同一预留角色可多格（fuel_cell_plant 双 GAS 口 GAS_H2 / GAS_O2）。
                    // 逐格建绑定；单格角色行为与旧实现完全一致。
                    for (int cell = 0; cell < spec.cellCount(); cell++) {
                        if (spec.role(cell) != role) {
                            continue;
                        }
                        int[][] offsets = new int[MachineSpec.FACING_COUNT][];
                        for (int mf = 0; mf < MachineSpec.FACING_COUNT; mf++) {
                            offsets[mf] = spec.worldOffset(cell, mf);
                        }
                        MachinePorts.Lookup[] lookups =
                                new MachinePorts.Lookup[MachineSpec.FACING_COUNT];
                        for (int portFacing = 0; portFacing < MachineSpec.FACING_COUNT; portFacing++) {
                            try {
                                lookups[portFacing] =
                                        MachinePorts.controllerFromCell(spec, cell, portFacing);
                            } catch (IllegalArgumentException ex) {
                                lookups[portFacing] = null;
                            }
                        }
                        map.computeIfAbsent(role, key -> new ArrayList<>())
                                .add(new PortBinding(spec, cell, offsets, lookups));
                    }
                }
            }
            return map;
        }
    }

    /**
     * @param direction 原版水平方向
     * @return 工程口径的朝向下标（走 {@link PoolGeometry}，不另抄映射）
     */
    public static int facingIndex(Direction direction) {
        return PoolGeometry.facingIndexFrom2D(direction.get2DDataValue());
    }

    /**
     * @param index 工程口径的朝向下标（0..3）
     * @return 原版水平方向
     */
    public static Direction facing(int index) {
        if (index < 0 || index >= MachineSpec.FACING_COUNT) {
            throw new IllegalArgumentException("朝向越界: " + index);
        }
        return HORIZONTAL[index];
    }

    /**
     * <b>在 {@code pos} 放一个 {@code role} 端口时，附近是否已有一台匹配的控制器。</b>
     *
     * @param level 世界（客户端也可以调，只读）
     * @param pos   端口位置
     * @param role  端口角色（必须是已实现端口）
     * @return 命中；没有 ⇒ {@code null}
     */
    public static Found findController(Level level, BlockPos pos, MachineRole role) {
        if (level == null || pos == null || role == null
                || !(role.isImplementedPort() || role.isReservedPort())) {
            return null;
        }
        List<PortBinding> bindings = RoleIndex.BY_ROLE.get(role);
        if (bindings == null) {
            return null;
        }
        for (PortBinding binding : bindings) {
            MachineSpec spec = binding.spec;
            for (int mf = 0; mf < MachineSpec.FACING_COUNT; mf++) {
                int[] offset = binding.offsets[mf];
                BlockPos controllerPos = pos.offset(-offset[0], -offset[1], -offset[2]);
                // 🔴 未加载区块直接跳过：getBlockEntity 在 1.21.1 会同步加载 / 生成区块。
                if (!level.isLoaded(controllerPos)) {
                    continue;
                }
                BlockEntity be = level.getBlockEntity(controllerPos);
                if (be instanceof MultiblockController controller
                        // 同一实例才认：防止两台不同布局的机器共享同一坐标偏移。
                        && controller.spec() == spec
                        && facingIndex(controller.controllerFacing()) == mf) {
                    return new Found(controller, spec, mf, binding.portCell);
                }
            }
        }
        return null;
    }

    /**
     * <b>按端口自己的 {@code FACING} 做一次减法反查控制器</b>（能力 provider 用）。
     *
     * <p>与 {@link #findController} 的区别：本方法<b>不遍历 4 个整机朝向</b>，
     * 而是用端口自己的世界朝向 + 布局里的 authored 朝向，经
     * {@link MachinePorts#controllerFromPort} 一次算出 {@code machineFacing} 与控制器偏移。
     * 这正是任务书要求的「端口 FACING + 角色 + authored 偏移做一次减法」。
     * <p>🔴 朝向放反的端口 ⇒ 反查到的位置不是控制器 ⇒ 返回 {@code null}。
     * 这是<b>正确</b>的：放反的端口不成型，能力也不该接通。
     *
     * @param level       世界
     * @param pos         端口位置
     * @param role        端口角色
     * @param portFacing  端口自己的世界水平朝向（来自它的 {@code FACING}）
     * @return 命中；没有 ⇒ {@code null}
     */
    public static Found findControllerByFacing(Level level, BlockPos pos, MachineRole role,
                                               Direction portFacing) {
        if (level == null || pos == null || role == null || portFacing == null
                || !(role.isImplementedPort() || role.isReservedPort())) {
            return null;
        }
        int worldFacing = facingIndex(portFacing);
        List<PortBinding> bindings = RoleIndex.BY_ROLE.get(role);
        if (bindings == null) {
            return null;
        }
        for (PortBinding binding : bindings) {
            MachinePorts.Lookup lookup = binding.lookups[worldFacing];
            if (lookup == null) {
                continue;
            }
            BlockPos controllerPos = pos.offset(
                    lookup.controllerDx(), lookup.controllerDy(), lookup.controllerDz());
            // 🔴 未加载区块直接跳过：getBlockEntity 在 1.21.1 会同步加载 / 生成区块。
            if (!level.isLoaded(controllerPos)) {
                continue;
            }
            BlockEntity be = level.getBlockEntity(controllerPos);
            if (be instanceof MultiblockController controller
                    && controller.spec() == binding.spec
                    && facingIndex(controller.controllerFacing()) == lookup.machineFacing()) {
                return new Found(controller, binding.spec, lookup.machineFacing(), lookup.portCell());
            }
        }
        return null;
    }

    /**
     * <b>放置时的端口朝向</b>：命中控制器就抄布局算出的世界朝向；否则 {@code null}
     * （调用方回退到玩家朝向）。
     *
     * @param level 世界
     * @param pos   端口位置
     * @param role  端口角色
     * @return 建议朝向；附近没有匹配控制器 ⇒ {@code null}
     */
    public static Direction autoFacing(Level level, BlockPos pos, MachineRole role) {
        Found found = findController(level, pos, role);
        if (found == null) {
            return null;
        }
        // 2026-12-29：用命中的端口格号算朝向（支持同一角色多格，如双 GAS 口）。
        int authored = found.spec().authoredFacing(found.portCell());
        if (authored == MachineSpec.NO_FACING) {
            // 布局里这个端口没有 authored 朝向（理论上构造期就不允许）⇒ 不猜。
            return null;
        }
        return facing(found.spec().rotateFacing(authored, found.machineFacing()));
    }

    /**
     * 端口被放 / 拆 ⇒ 让反查到的控制器排一次结构核对。
     *
     * @param level       世界
     * @param pos         端口位置
     * @param role        端口角色
     * @param portFacing  端口自己的世界水平朝向（来自它的 {@code FACING}）
     */
    public static void notifyController(Level level, BlockPos pos, MachineRole role,
                                        Direction portFacing) {
        if (level == null || level.isClientSide) {
            return;
        }
        // 先走精确的一次减法；放反的端口查不到，再退回遍历 4 朝向 ——
        // 目的只是「让控制器重新核对」，即使端口放反也要让它看到错误并报缺。
        Found found = portFacing == null
                ? null
                : findControllerByFacing(level, pos, role, portFacing);
        if (found == null) {
            found = findController(level, pos, role);
        }
        if (found != null) {
            found.controller().scheduleStructureValidation();
        }
    }

    /**
     * 兼容重载（没有端口朝向时用）：直接遍历 4 个整机朝向反查。
     * <p>🔴 运行期的能力 provider <b>不要</b>用这个重载 —— 它会把放反的端口也认成
     * 本机的一部分。只给「通知控制器重验」这种不判归属的场景用。
     */
    public static void notifyController(Level level, BlockPos pos, MachineRole role) {
        notifyController(level, pos, role, null);
    }
}
