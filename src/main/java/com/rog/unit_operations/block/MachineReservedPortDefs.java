/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.LinkedHashMap;
import java.util.Map;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>流体 / 气体预留端口方块的盒表</b>（2026-11-26）—— 2 个标准结构口：
 * {@code machine_fluid_port} / {@code machine_gas_port}。
 * （2026-12-26 旧化学池 / 电解池的 5 个专用口已整体删除。）
 * 由 {@code 工具/gen_machine_reserved_ports.py} 从通用件总览生成，<b>不要手改</b>。
 *
 * <p>目前只做结构件（4 向、无能力）；流体 / 气体仍走现有机器自己的控制器。
 */
public final class MachineReservedPortDefs {

    public record Box(double x0, double y0, double z0,
                      double x1, double y1, double z1, String tex) {
    }

    public record Def(String id, String name, String role, String machine, Box[] boxes) {
        public Def {
            if (id == null || id.isEmpty()) {
                throw new IllegalArgumentException("ReservedPortDef.id 不能为空");
            }
            if (boxes == null || boxes.length == 0) {
                throw new IllegalArgumentException("ReservedPortDef.boxes 不能为空: " + id);
            }
            boxes = boxes.clone();
        }
    }

    public static final int COUNT = 2;
    public static final int MAX_BOXES = 16;

    public static final Def[] ALL = {
        new Def("machine_fluid_port", "水口", "FLUID_IN", "polisher", new Box[]{new Box(0.0200,0.0000,0.0200,0.9000,0.9800,0.9800,"pgasket"), new Box(0.9000,0.0600,0.0200,1.0000,0.1000,0.9800,"pstainless_dark"), new Box(0.9000,0.9000,0.0200,1.0000,0.9400,0.9800,"pstainless_dark"), new Box(0.9000,0.1000,0.0600,1.0000,0.9000,0.1000,"pstainless_dark"), new Box(0.9000,0.1000,0.9000,1.0000,0.9000,0.9400,"pstainless_dark"), new Box(0.9150,0.1200,0.1200,0.9400,0.8800,0.8800,"port_fluid"), new Box(0.9380,0.1000,0.1000,0.9460,0.1200,0.9000,"pstainless_dark"), new Box(0.9380,0.8800,0.1000,0.9460,0.9000,0.9000,"pstainless_dark"), new Box(0.9380,0.1200,0.1000,0.9460,0.8800,0.1200,"pstainless_dark"), new Box(0.9380,0.1200,0.8800,0.9460,0.8800,0.9000,"pstainless_dark"), new Box(0.0400,0.9800,0.0400,0.9600,1.0000,0.9600,"pstainless_dark"), new Box(0.9360,0.3000,0.3000,0.9420,0.7000,0.7000,"port_fluid"), new Box(0.9420,0.4200,0.4200,0.9490,0.5800,0.5800,"port_fluid"), new Box(0.9490,0.4600,0.4600,0.9530,0.5400,0.5400,"pgasket"), new Box(0.9510,0.1400,0.1000,0.9560,0.8600,0.1400,"pstainless_dark")}),
        new Def("machine_gas_port", "气体口", "GAS", "furnace_station", new Box[]{new Box(0.0200,0.0000,0.0200,0.9000,0.9800,0.9800,"fgasket"), new Box(0.9000,0.0600,0.0200,1.0000,0.1000,0.9800,"fsteel_dark"), new Box(0.9000,0.9000,0.0200,1.0000,0.9400,0.9800,"fsteel_dark"), new Box(0.9000,0.1000,0.0600,1.0000,0.9000,0.1000,"fsteel_dark"), new Box(0.9000,0.1000,0.9000,1.0000,0.9000,0.9400,"fsteel_dark"), new Box(0.9150,0.1200,0.1200,0.9400,0.8800,0.8800,"port_gas"), new Box(0.9380,0.1000,0.1000,0.9460,0.1200,0.9000,"fsteel_dark"), new Box(0.9380,0.8800,0.1000,0.9460,0.9000,0.9000,"fsteel_dark"), new Box(0.9380,0.1200,0.1000,0.9460,0.8800,0.1200,"fsteel_dark"), new Box(0.9380,0.1200,0.8800,0.9460,0.8800,0.9000,"fsteel_dark"), new Box(0.0400,0.9800,0.0400,0.9600,1.0000,0.9600,"fsteel_dark"), new Box(0.9300,0.3000,0.5200,0.9380,0.7000,0.9800,"fbrass"), new Box(0.9360,0.3000,0.3000,0.9420,0.7000,0.7000,"port_gas"), new Box(0.9430,0.3600,0.3600,0.9490,0.6400,0.6400,"port_gas"), new Box(0.9490,0.4400,0.4400,0.9540,0.5600,0.5600,"fgasket"), new Box(0.9540,0.4600,0.4600,0.9580,0.5400,0.5400,"fbrass")}),
    };

    private static final Map<String, Integer> INDEX = new LinkedHashMap<>();
    private static final VoxelShape[][] CACHE = new VoxelShape[COUNT][4];

    static {
        for (int i = 0; i < ALL.length; i++) {
            INDEX.put(ALL[i].id(), i);
        }
    }

    private MachineReservedPortDefs() {
    }

    public static int size() {
        return ALL.length;
    }

    public static int indexOf(String id) {
        Integer i = id == null ? null : INDEX.get(id);
        if (i == null) {
            throw new IllegalArgumentException("未知的预留端口 id: " + id);
        }
        return i;
    }

    public static double[][] boxesPx(int index, int facing) {
        if (index < 0 || index >= ALL.length) {
            throw new IllegalArgumentException("预留端口下标越界: " + index);
        }
        if (facing < 0 || facing >= 4) {
            throw new IllegalArgumentException("未知水平朝向: " + facing);
        }
        Box[] src = ALL[index].boxes();
        double[][] out = new double[src.length][];
        for (int i = 0; i < src.length; i++) {
            Box b = src[i];
            double loX = Double.POSITIVE_INFINITY;
            double hiX = Double.NEGATIVE_INFINITY;
            double loZ = Double.POSITIVE_INFINITY;
            double hiZ = Double.NEGATIVE_INFINITY;
            for (double x : new double[]{b.x0() * 16, b.x1() * 16}) {
                for (double z : new double[]{b.z0() * 16, b.z1() * 16}) {
                    double[] r = StructureShapes.rotateXZ(x, z, facing);
                    loX = Math.min(loX, r[0]);
                    hiX = Math.max(hiX, r[0]);
                    loZ = Math.min(loZ, r[1]);
                    hiZ = Math.max(hiZ, r[1]);
                }
            }
            out[i] = new double[]{loX, b.y0() * 16, loZ, hiX, b.y1() * 16, hiZ};
        }
        return out;
    }

    public static VoxelShape shape(int index, int facing) {
        VoxelShape cached = CACHE[index][facing];
        if (cached != null) {
            return cached;
        }
        VoxelShape shape = Shapes.empty();
        for (double[] b : boxesPx(index, facing)) {
            shape = Shapes.or(shape, Block.box(b[0], b[1], b[2], b[3], b[4], b[5]));
        }
        CACHE[index][facing] = shape;
        return shape;
    }
}
