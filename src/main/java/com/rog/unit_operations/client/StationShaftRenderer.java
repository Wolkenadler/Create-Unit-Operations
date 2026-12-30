/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.ArrayList;
import java.util.List;

import com.mojang.blaze3d.vertex.PoseStack;
import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.block.ProcessStationBlock;
import com.rog.unit_operations.block.ProcessStationBlockEntity;
import com.rog.unit_operations.block.StationKind;
import com.rog.unit_operations.block.StationPorts;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.simibubi.create.content.kinetics.base.IRotate;
import com.simibubi.create.content.kinetics.base.KineticBlockEntity;
import com.simibubi.create.content.kinetics.base.KineticBlockEntityRenderer;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.renderer.debug.DebugRenderer;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockAndTintGetter;
import net.minecraft.world.level.ColorResolver;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.lighting.LevelLightEngine;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.client.model.data.ModelData;

import org.joml.Quaternionf;

/**
 * <b>通用工位的加工动画渲染器</b> —— 19 个工位共用：Create 传动轴 + 工作部件。
 *
 * <h2>🔴 为什么一个 BER 包办全部</h2>
 * 一个 BE 类型只能挂一个 {@link BlockEntityRenderer}；所以轴、飞轮和 19 站的工作部件
 * 全部由本类按 {@link StationKind} 分派，不能拆成多个渲染器。
 *
 * <h2>🔴 F10：17 站统一改用 F9 的 {@code <blockId>_motion} 模型</h2>
 * F9 把上游 5 / 前道 6 / 掩膜 2 / 后道 4 共 17 站重画成「静态机体 + 一个运动件模型」，
 * 运动件统一落在 {@code models/block/<blockId>_motion.json}。旧 4 站的 6 个分件
 * （{@code develop_chuck} / {@code develop_flywheel} / {@code package_head} /
 * {@code package_flywheel} / {@code etch_plasma} / {@code mask_beam}）已被 F9 删除，
 * 本类不再引用它们。
 *
 * <p>🔸 {@code zone_refiner} / {@code crystal_puller} 是<b>控制器柜</b>：
 * 模型仍是 {@code <blockId>_motion}（注册不变），内容分别是“熔区方环” / “籽晶杆+晶棒”。
 * BER 按 {@link VerticalFurnaceLayout} 的格偏移画在结构内部，不再画在控制器方块里；
 * 2026-11-22 物理化重做后进度只读 BE getter（{@code getRingPos / getCrystalLength /
 * getMeltUnits / isZoneReady / isBouleReady …}），不再用时间循环。
 *
 * <h2>🔴 运动由枢轴表驱动（{@code 工具/station_motion_pivots.json}）</h2>
 * 该 JSON 是生成器与渲染器的共同契约（17 项：{@code pivot / axis / motion}）。
 * 运行时无法从 {@code 工具/} 读文件（它不进 jar），所以 {@link #specOf(StationKind)}
 * 以同一份数值内嵌成本类的唯一真值表；自测第 48 组会把两边逐项对齐。
 * <ul>
 *   <li>{@code rotate}：绕 axis 用 {@link KineticBlockEntityRenderer#getAngleForBe}
 *       的 Create 相位（应力站在轴转时就转，与是否加工无关）；</li>
 *   <li>{@code roll}：绕 X 的滚轮转动（应力走相位，FE 走时间）；</li>
 *   <li>{@code pulse}：加工中缩放 / 亮度脉动（停机回静止姿态）；</li>
 *   <li>{@code scan}：沿 X 平移往返（加工中）；</li>
 *   <li>{@code pick} / {@code probe} / {@code press}：按
 *       {@link ProcessStationBlockEntity#getProgressFraction()} 下压 / 回程；</li>
 *   <li>{@code slide}：沿 axis 平移（当前表内未使用，保留给 F11 多方块炉）。</li>
 * </ul>
 *
 * <h2>🔴 传动轴 = Create 的轴 + 机器自己的齿轮箱壳体</h2>
 * 用户 2026-11-22 原话「传动轴不用只局限于机器的侧面，而且不要有那个粗的圈」
 * 「轴的入体处由机器自己的齿轮箱壳体包住」⇒
 * <ul>
 *   <li>{@code station_shaft.json} <b>只剩轴本体</b>（{@code x=-3..4}、4×4，
 *       {@code create:block/axis} 贴图），粗轴承圈 / 螺栓全部删除；</li>
 *   <li>轴按该站 {@link StationKind#side()} 摆在 LEFT / RIGHT / BACK 那一面，
 *       由 {@link #portSideAngle} 做模型局部旋转；</li>
 *   <li>轴的入体处由<b>静态模型</b>里的 {@code port_boss}（与机体同材质的实心
 *       齿轮箱壳体）包住，不由本类画。</li>
 * </ul>
 * motion 模型只剩工作件，因此本类<b>不再做飞轮 / 轴承拆分</b>——
 * 整件 motion 直接绕枢轴表里的工作枢轴运动即可。
 *
 * <h2>🔴 专服安全</h2>
 * 本类 import 了 {@code net.minecraft.client.*} ⇒ 只许被 {@code ClientSetup} 直接引用。
 */
@SuppressWarnings("deprecation")   // BakedModel#useAmbientOcclusion()/getParticleIcon() 的委托
public class StationShaftRenderer implements BlockEntityRenderer<ProcessStationBlockEntity> {

    /** Create 本体轴（BER 画的旋转轴）。 */
    public static final ModelResourceLocation SHAFT = loc("station_shaft");

    private static ModelResourceLocation loc(String name) {
        return ModelResourceLocation.standalone(
                ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "block/" + name));
    }

    /**
     * 该站运动件模型的位置：{@code block/<blockId>_motion}。
     *
     * @param kind 工位
     * @return 该站运动件模型的独立模型位置
     */
    public static ModelResourceLocation motionModel(StationKind kind) {
        return loc(kind.blockId() + "_motion");
    }

    /**
     * <b>需要登记进顶层烘焙表的运动件</b>。
     *
     * <p>🔴 这些 JSON 没有被任何 blockstate 引用；21.1 的顶层烘焙表只装
     * 「被 blockstate 引用的」与「模组在这里报上去的」两类 ⇒ 不登记就是
     * missing model（洋红/黑格子），日志里一个字都没有。登记点见
     * {@code ClientSetup#onRegisterAdditionalModels}。
     *
     * <p>共 19 个：F9 重画的 17 站 + {@code zone_refiner} / {@code crystal_puller}
     * 两台竖炉的运动件（F11c-2：环形加热带 / 籽晶杆段）。
     *
     * @return 19 个 {@link ModelResourceLocation}
     */
    public static List<ModelResourceLocation> additionalMotionModels() {
        List<ModelResourceLocation> out = new ArrayList<>(StationKind.values().length);
        for (StationKind kind : StationKind.values()) {
            out.add(motionModel(kind));
        }
        return out;
    }

    // ── 枢轴表（与 工具/station_motion_pivots.json 逐项对齐）─────────────────

    /** 运动类型。 */
    private enum Motion {
        /** 绕 axis 连续旋转（应力相位）。 */
        ROTATE,
        /** 绕 X 滚动（滚轮）。 */
        ROLL,
        /** 加工中缩放 / 亮度脉动。 */
        PULSE,
        /** 沿 X 平移往返。 */
        SCAN,
        /** 进度驱动：下压 / 回程（取放臂）。 */
        PICK,
        /** 进度驱动：下压 / 回程（探针 / 劈刀）。 */
        PROBE,
        /** 进度驱动：下压 / 回程（压头）。 */
        PRESS,
        /** 沿 axis 平移。 */
        SLIDE
    }

    /**
     * 一站的运动参数。
     *
     * @param px     枢轴 x（模型像素，1 格 = 16）
     * @param py     枢轴 y
     * @param pz     枢轴 z
     * @param axis   旋转 / 平移轴
     * @param motion 运动类型
     */
    private record MotionSpec(float px, float py, float pz,
                              Direction.Axis axis, Motion motion) {
    }

    /**
     * 枢轴表 —— <b>{@code 工具/station_motion_pivots.json} 的 Java 副本</b>。
     *
     * <p>⚠️ 改这里必须同步改 JSON（自测第 48 组逐项比对），反之亦然。
     * {@code ZONE_REFINER} / {@code CRYSTAL_PULLER} 不在 F9 的 17 站表内
     * （F11 改多方块控制器）⇒ 返回 {@code null}，走旧 motion 占位分支。
     *
     * <p>switch 覆盖全部 19 个枚举值（编译期穷尽），新增工位不写分支会直接编译失败。
     */
    private static MotionSpec specOf(StationKind kind) {
        return switch (kind) {
            case ARC_FURNACE   -> new MotionSpec(8F, 3.45F, 8F, Direction.Axis.Y, Motion.PULSE);
            case WAFER_SAW     -> new MotionSpec(8F, 5.80F, 5.2F, Direction.Axis.X, Motion.ROTATE);
            case POLISHER      -> new MotionSpec(8F, 3.90F, 8F, Direction.Axis.Y, Motion.ROTATE);
            case CLEAN         -> new MotionSpec(8F, 3.95F, 8F, Direction.Axis.Y, Motion.ROTATE);
            case FURNACE       -> new MotionSpec(8F, 8.50F, 1.72F, Direction.Axis.Y, Motion.PULSE);
            case SPIN_COATER   -> new MotionSpec(8F, 3.65F, 8F, Direction.Axis.Y, Motion.ROTATE);
            case DEVELOP       -> new MotionSpec(8F, 3.65F, 8F, Direction.Axis.Y, Motion.ROTATE);
            case ETCH          -> new MotionSpec(8F, 3.45F, 8F, Direction.Axis.Y, Motion.PULSE);
            case STRIP         -> new MotionSpec(8F, 3.45F, 8F, Direction.Axis.Y, Motion.PULSE);
            case INSPECT       -> new MotionSpec(8F, 6.30F, 8F, Direction.Axis.X, Motion.SCAN);
            case EBEAM         -> new MotionSpec(8F, 3.50F, 8F, Direction.Axis.Y, Motion.PULSE);
            case SPUTTER       -> new MotionSpec(8F, 7.70F, 8F, Direction.Axis.Y, Motion.PULSE);
            case PELLICLE      -> new MotionSpec(8F, 5.00F, 8F, Direction.Axis.X, Motion.ROLL);
            case DIE_ATTACH    -> new MotionSpec(7F, 5.00F, 8F, Direction.Axis.Y, Motion.PICK);
            case WIRE_BOND     -> new MotionSpec(8F, 4.60F, 8F, Direction.Axis.Y, Motion.PROBE);
            case MOLD          -> new MotionSpec(8F, 7.30F, 8F, Direction.Axis.Y, Motion.PRESS);
            case TEST          -> new MotionSpec(8F, 5.30F, 8F, Direction.Axis.Y, Motion.PROBE);
            // F11 才重画：先走旧 motion 占位，不参与 F9 的 17 站枢轴表。
            case ZONE_REFINER, CRYSTAL_PULLER -> null;
        };
    }

    private static final int[] BLOCKSTATE_Y_BY_2D = blockstateYOf();

    private static int[] blockstateYOf() {
        int[] table = new int[4];
        int y = 0;
        for (Direction dir : Direction.Plane.HORIZONTAL) {
            table[dir.get2DDataValue()] = y;
            y += 90;
        }
        if (y != 360) {
            throw new IllegalStateException("Direction.Plane.HORIZONTAL 不是 4 个朝向");
        }
        return table;
    }

    public StationShaftRenderer(BlockEntityRendererProvider.Context context) {
        // 有意为空
    }

    @Override
    public AABB getRenderBoundingBox(ProcessStationBlockEntity be) {
        // 🔴 两台竖炉：控制器只占一格，机身向 +X/+Z/+Y 展开、基座向 -Y 展开。
        //    统一 inflate 2 对 3×3×6 的直拉炉不够（上方要到 +4 格）⇒ 用纯类的
        //    bounds(spec, facing) 覆盖整台 45 / 54 格；旋转后也不会漏。
        //    其它 17 站保持原口径（inflate 2）。
        MachineSpec spec = be.spec();
        if (spec != null) {
            BlockState state = be.getBlockState();
            if (state.hasProperty(ProcessStationBlock.FACING)) {
                int facing = PoolGeometry.facingIndexFrom2D(
                        state.getValue(ProcessStationBlock.FACING).get2DDataValue());
                int[] b = spec.bounds(facing);
                BlockPos pos = be.getBlockPos();
                return new AABB(
                        pos.getX() + b[0], pos.getY() + b[1], pos.getZ() + b[2],
                        pos.getX() + b[3] + 1, pos.getY() + b[4] + 1, pos.getZ() + b[5] + 1)
                        .inflate(0.5D);
            }
        }
        // F9 里最高的是 wire_bonder / mask_writer 的 16.9 px（≈1.06 格），
        // 外加飞轮 / 籽晶杆可能伸出机体；inflate 2 把整个模型盒包到 y=3，
        // 远超 16.9 px，且不会被区块剔除（旧渲染盒只有 ±2，F10 确认够用）。
        return new AABB(be.getBlockPos()).inflate(2.0D);
    }

    @Override
    public void render(ProcessStationBlockEntity be, float partialTick, PoseStack pose,
                       MultiBufferSource buffer, int packedLight, int packedOverlay) {
        Level level = be.getLevel();
        StationKind kind = be.stationKind();
        if (level == null || kind == null) {
            return;
        }
        BlockState state = be.getBlockState();
        if (!(state.getBlock() instanceof IRotate rotate)
                || !state.hasProperty(ProcessStationBlock.FACING)) {
            return;
        }
        Direction facing = state.getValue(ProcessStationBlock.FACING);
        float yRot = -BLOCKSTATE_Y_BY_2D[facing.get2DDataValue()] * Mth.DEG_TO_RAD;
        float time = level.getGameTime() + partialTick;
        boolean running = be.isRunning();
        float progress = be.getProgressFraction();

        // ── 应力站：整根轴按该站端口侧别摆放，并绕自己的轴转 ─────────────────
        // 🔴 2026-11-22：station_shaft 现在只有轴本体（粗轴承圈已删除），
        //    轴入体处由静态模型里的 port_boss（齿轮箱壳体）包住。
        //    侧别：LEFT = 0°、RIGHT = 180°、BACK = +90°（绕 Y，先转侧别再叠 FACING）。
        // 🔴 2026-11-22 第二次定案：两台竖炉（HYBRID）的应力口也移到基座
        //    furnace_stress_port，控制器本身不再有轴口 ⇒ 本分支只服务纯应力站；
        //    端口的转轴由 FurnaceStressPortRenderer 单独画。
        if (kind.acceptsKinetic() && !kind.isHybrid()) {
            Direction.Axis axis = rotate.getRotationAxis(state);
            float angle = KineticBlockEntityRenderer.getAngleForBe(be, be.getBlockPos(), axis);
            Direction positive = Direction.get(Direction.AxisDirection.POSITIVE, axis);
            BakedModel shaftModel = Minecraft.getInstance().getModelManager().getModel(SHAFT);
            float sideAngle = portSideAngle(kind.side());

            // PoseStack 后乘 ⇒ 顶点先吃 sideAngle（模型局部），再 yRot（朝向），
            // 最后是世界轴相位；三步都绕方块中心 (0.5, 0.5, 0.5)。
            pose.pushPose();
            pose.translate(0.5D, 0.5D, 0.5D);
            pose.mulPose(new Quaternionf().rotationAxis(angle,
                    positive.getStepX(), positive.getStepY(), positive.getStepZ()));
            pose.mulPose(new Quaternionf().rotationY(yRot));
            pose.mulPose(new Quaternionf().rotationY(sideAngle));
            pose.translate(-0.5D, -0.5D, -0.5D);
            drawModel(pose, buffer, state, shaftModel, packedLight, packedOverlay, 1.0F);
            pose.popPose();
        }

        // ── 两台竖炉 = 控制器柜 + 画在结构中心柱上的运动件 ────────────────
        //    控制器 authored (0,1,0)，中心柱恒为 authored (1, y, 1)；
        //    偏移由 VerticalFurnaceLayout.worldOffset 按 machineFacing 旋转，
        //    绝不写死世界坐标。运动件模型仍是 <blockId>_motion（注册不变）。
        //    🔴 2026-11-22 物理化重做：进度只读 BE getter（ringPos / crystalLength /
        //    meltUnits / zoneReady / bouleReady），不再用时间循环。
        if (kind == StationKind.ZONE_REFINER) {
            renderZoneRefiner(be, pose, buffer, state, packedOverlay, yRot, time);
            return;
        }
        if (kind == StationKind.CRYSTAL_PULLER) {
            renderCrystalPuller(be, pose, buffer, state, packedOverlay, yRot, time);
            return;
        }

        // ── 17 站：按枢轴表驱动工作部件 ─────────────────────────────────────
        MotionSpec spec = specOf(kind);
        if (spec == null) {
            // 理论上不可达（上面两条已处理 19 个枚举里的两个 null）；防御性兜底。
            drawMotion(pose, buffer, state, kind, packedLight, packedOverlay, 1.0F);
            return;
        }
        renderWorkingPart(be, kind, spec, pose, buffer, state, packedLight, packedOverlay,
                yRot, time, running, progress);
    }

    // ── 两台竖炉：控制器柜状态灯 + 中心柱运动件 ─────────────────────────────

    /**
     * <b>区域熔炼炉：熔区环沿横躺的石英管 x=2..6 按 {@code getRingPos()} 走</b>。
     *
     * <p>新一系 v5 定案（8×3×3 横躺隧道）：熔区环不再是竖塔上的水平环。
     * 环模型（{@code zone_refiner_motion}）本身是绕 Y 的方环（局部 y=0.25..1.25，
     * 环面在 XZ 平面）；这里先把它绕 <b>Z 轴 +90°</b> 转到环面 YZ、环孔沿 X，
     * 再放到 {@code (x=2..6, y=2, z=1)} 的横管轴上（工艺中心格 v5s_zone_ring）。
     *
     * <p>粒子和声音仍由 {@code ProcessStationBlock#animateTick} 按同一
     * {@code ringPos} 发，本类不重复。
     */
    private static void renderZoneRefiner(ProcessStationBlockEntity be, PoseStack pose,
                                          MultiBufferSource buffer, BlockState state,
                                          int packedOverlay, float yRot, float time) {
        renderStatusLamp(be, pose, buffer, yRot, time, true);
        if (!be.isStructureFormed()) {
            return;
        }
        MachineSpec spec = be.spec();
        if (spec == null || !state.hasProperty(ProcessStationBlock.FACING)) {
            return;
        }
        int machineFacing = PoolGeometry.facingIndexFrom2D(
                state.getValue(ProcessStationBlock.FACING).get2DDataValue());
        // 新一系 v5 布局（8×3×3）：熔区环沿 y=2 / z=1 的横管隧道（v5s_zone_tube）走；
        // 工艺中心格 = v5s_zone_ring (4,2,1)，前后各 2 格落在管段 x=2..6 内。
        // 旧布局走 CORE，兜底仍是 v5 区域炉中心 (4,2,1)。
        int coreCell = spec.processCenterCell();
        int coreX = coreCell < 0 ? 4 : spec.cellX(coreCell);
        int coreY = coreCell < 0 ? 2 : spec.cellY(coreCell);
        int coreZ = coreCell < 0 ? 1 : spec.cellZ(coreCell);
        int nearCell = spec.cellIndex(Math.max(0, coreX - 2), coreY, coreZ);
        int farCell = spec.cellIndex(Math.min(spec.sizeX() - 1, coreX + 2), coreY, coreZ);
        int[] near = spec.worldOffset(nearCell, machineFacing);
        int[] far = spec.worldOffset(farCell, machineFacing);

        float ringPos = be.isZoneReady()
                ? 0.0F
                : Mth.clamp(be.getRingPos(), 0.0F, 1.0F);
        // 两端格的格角 + ringPos 插值；y 恒为工艺中心所在层（v5 横管 y=2）。
        double x = near[0] + (far[0] - near[0]) * (double) ringPos;
        double y = near[1];
        double z = near[2] + (far[2] - near[2]) * (double) ringPos;

        BakedModel ring = model(StationKind.ZONE_REFINER);
        pose.pushPose();
        pose.translate(x, y, z);
        // 绕方块中心把环从「绕 Y」转到「绕 X」：Z 轴 +90°。
        pose.translate(0.5D, 0.5D, 0.5D);
        pose.mulPose(new Quaternionf().rotationZ(Mth.PI / 2.0F));
        pose.translate(-0.5D, -0.5D, -0.5D);
        drawTinted(pose, buffer, state, be, ring, packedOverlay);
        pose.popPose();
    }

    /**
     * <b>直拉单晶炉：籽晶杆按 {@code getCrystalLength()} 上提 / 晶体变长</b>。
     *
     * <p>模型（{@code crystal_puller_motion}）局部高约 1 格、相对坩埚格
     * （{@code processCenterCell} = v5s_crucible_hearth (2,1,3)）；y 缩放 =
     * {@code crystalLength / 100 * 3}（满 100 时约 3 格，顶到提拉腔 y=3..4）。
     * 籽晶杆自转用 Create 的应力相位（轴转就转，不是时间循环）。
     * 坩埚暖光复用区域炉的方环并缩到 0.5，亮度由 {@code getMeltUnits()} 经
     * {@link #furnaceTint} 给出；{@code bouleReady} 时籽晶尖染成 END_ROD 白。
     */
    private static void renderCrystalPuller(ProcessStationBlockEntity be, PoseStack pose,
                                            MultiBufferSource buffer, BlockState state,
                                            int packedOverlay, float yRot, float time) {
        renderStatusLamp(be, pose, buffer, yRot, time, false);
        if (!be.isStructureFormed()) {
            return;
        }
        float length = Mth.clamp(be.getCrystalLength(), 0, 100) / 100.0F;
        float height = 3.0F * length;
        boolean seed = be.hasSeedLoaded();
        int[] base = centerOffset(be, state, 1);

        // 籽晶杆 / 晶棒：局部 ~1 格高，y 缩放 = 长度比例 * 3。
        if (seed || height > 0.001F) {
            // 🔴 转速在基座应力端口的 BE 上（控制器自己不联网），所以相位必须
            //    用 kineticSource() 那一份 BE + 它自己的坐标算。
            float spin = be.stationKind().acceptsKinetic()
                    ? KineticBlockEntityRenderer.getAngleForBe(
                            be.kineticSource(), be.kineticSource().getBlockPos(),
                            Direction.Axis.Y)
                    : 0.0F;
            pose.pushPose();
            pose.translate(base[0], base[1], base[2]);
            pose.scale(1.0F, Math.max(0.04F, height), 1.0F);
            rotateAbout(pose, spin, 0.0F, 1.0F, 0.0F, 8.0F, 0.0F, 8.0F);
            drawTinted(pose, buffer, state, be, model(StationKind.CRYSTAL_PULLER),
                    packedOverlay);
            pose.popPose();
        }

        // 坩埚熔体暖光：区域炉的 12×12 方环缩到 6×6，放在坩埚口。
        if (be.getMeltUnits() > 0) {
            pose.pushPose();
            pose.translate(base[0], base[1] + 0.55D, base[2]);
            scaleAbout(pose, 0.5F, 0.5F, 8.0F, 0.0F, 8.0F);
            drawTinted(pose, buffer, state, be, model(StationKind.ZONE_REFINER),
                    packedOverlay);
            pose.popPose();
        }
    }

    /**
     * <b>控制器正面的成型状态灯</b>（不新增 blockstate 属性，也不新建模型文件）。
     *
     * <p>模型只烘了一个暗色灯座；这一颗 1.2×0.7×0.02 的小立方体由 BER 每帧画：
     * 成型 = 绿、未成型 = 橙红（未得出结论时更暗），加工中轻微呼吸。
     * 用 {@link DebugRenderer#renderFilledBox} 的 POSITION_COLOR 层，不受方块光照 /
     * tint 缓存影响 —— 结构成型只发 {@code sendData()}，不会触发区块重烘。
     */
    private static void renderStatusLamp(ProcessStationBlockEntity be, PoseStack pose,
                                         MultiBufferSource buffer, float yRot,
                                         float time, boolean zone) {
        boolean formed = be.isStructureFormed();
        boolean validated = be.structureValidated();
        float pulse = be.isRunning() ? 0.80F + 0.20F * Mth.sin(time * 0.4F) : 1.0F;
        float r;
        float g;
        float b;
        if (formed) {
            r = 0.25F;
            g = 1.00F;
            b = 0.35F;
        } else {
            r = validated ? 1.00F : 0.62F;
            g = validated ? 0.24F : 0.15F;
            b = validated ? 0.08F : 0.05F;
        }
        // 2026-11-22：两台控制器改了轮廓 ⇒ 状态灯 AABB 跟着 lamp_red 座走。
        // 区域炉：宽矮柜，红灯在正面右侧 (11.65..12.35, 6.45..7.15)；
        // 直拉炉：高窄柜，红灯在正面中上 (7.85..8.55, 11.45..12.15)。
        // 只比模型灯座凸出 0.015px，避免与 lamp_red 共面闪烁。
        AABB led = zone
                ? new AABB(11.66D / 16.0D, 6.46D / 16.0D, 0.720D / 16.0D,
                           12.34D / 16.0D, 7.14D / 16.0D, 0.738D / 16.0D)
                : new AABB(7.86D / 16.0D, 11.46D / 16.0D, 0.720D / 16.0D,
                           8.54D / 16.0D, 12.14D / 16.0D, 0.738D / 16.0D);
        pose.pushPose();
        beginFacing(pose, yRot);
        DebugRenderer.renderFilledBox(pose, buffer, led,
                r * pulse, g * pulse, b * pulse, 1.0F);
        pose.popPose();
    }

    /**
     * 直拉炉：控制器 → 中央柱某一格（authored {@code (1, y, 1)}）的相对偏移。
     * 朝向旋转完全交给 {@link VerticalFurnaceLayout#worldOffset}。
     */
    private static int[] centerOffset(ProcessStationBlockEntity be, BlockState state,
                                      int authoredY) {
        MachineSpec spec = be.spec();
        if (spec == null || !state.hasProperty(ProcessStationBlock.FACING)) {
            return new int[] {0, 0, 0};
        }
        int machineFacing = PoolGeometry.facingIndexFrom2D(
                state.getValue(ProcessStationBlock.FACING).get2DDataValue());
        // 无 CORE 角色：工艺中心格由功能件承担（新一系 v5：crystal_puller =
        // (2,1,3) 的坩埚炉膛 v5s_crucible_hearth；旧布局仍取 CORE 格）——
        // 见 MachineSpec#processCenterCell。
        int cell = spec.processCenterCell();
        if (cell < 0) {
            return new int[] {0, 0, 0};
        }
        return spec.worldOffset(cell, machineFacing);
    }

    /**
     * 画一个<b>带 block tint</b> 的运动件模型（tintindex 由
     * {@link #furnaceTint} 填色）。
     *
     * <p>🔴 为什么不用 {@link #drawModel}：{@code renderModel} 不查 block color；
     * 且它按世界光照着色，发光环在暗处会灰掉。这里走
     * {@code tesselateWithoutAO} + {@link FullBrightLevel}（两路光照都返回 15），
     * 既保留 tintindex 又能把加热带/熔体画成自发光。
     */
    private static void drawTinted(PoseStack pose, MultiBufferSource buffer,
                                   BlockState state, ProcessStationBlockEntity be,
                                   BakedModel model, int packedOverlay) {
        Level level = be.getLevel();
        if (level == null || model == null) {
            return;
        }
        RenderType layer = RenderType.cutout();
        Minecraft.getInstance().getBlockRenderer().getModelRenderer().tesselateWithoutAO(
                new FullBrightLevel(level), model, state, be.getBlockPos(), pose,
                buffer.getBuffer(layer), false, RandomSource.create(0L), 42L,
                packedOverlay, ModelData.EMPTY, layer);
    }

    /**
     * <b>两台竖炉运动件的 tint 真值</b>（由 {@code ClientSetup} 的 block color 回调转发）。
     *
     * <ul>
     *   <li>{@code tintIndex == 1}：区域炉熔区环 / 直拉炉坩埚熔体；</li>
     *   <li>{@code tintIndex == 2}：直拉炉籽晶尖。</li>
     * </ul>
     * 口径全部来自施工图 §4.2 的 getter：区域炉用 {@code getPurity()} +
     * {@code isZoneReady()}（待切时环停底部并压暗）；直拉炉熔体用
     * {@code getMeltUnits()} 给亮度，籽晶尖用 {@code getCrystalQuality()}，
     * {@code isBouleReady()} 时染成 END_ROD 白。
     *
     * @param be        控制器 BE（客户端那一份）
     * @param tintIndex 模型面的 tintindex
     * @param gameTime  客户端世界刻（呼吸用）
     * @return 0xRRGGBB（block tint 不使用 alpha）
     */
    public static int furnaceTint(ProcessStationBlockEntity be, int tintIndex, long gameTime) {
        if (be == null) {
            return 0xFFFFFFFF;
        }
        StationKind kind = be.stationKind();
        if (kind != StationKind.ZONE_REFINER && kind != StationKind.CRYSTAL_PULLER) {
            return 0xFFFFFFFF;
        }
        boolean running = be.isRunning();
        float pulse = (running ? 0.86F : 0.62F) + 0.14F * Mth.sin(gameTime * 0.35F);

        if (kind == StationKind.ZONE_REFINER && tintIndex == 1) {
            if (be.isZoneReady()) {
                // 环停在控制器端待切端头：压暗，不再呼吸发亮。
                return rgb(0.30F, 0.09F, 0.04F);
            }
            float purity = (float) Mth.clamp(be.getPurity(), 0.0D, 1.0D);
            float warmth = 0.55F + 0.35F * purity;           // 纯度越高越橙白
            return rgb(1.00F, warmth * pulse, 0.12F * pulse);
        }
        if (kind == StationKind.CRYSTAL_PULLER && tintIndex == 1) {
            // 坩埚暖光：meltUnits 0..8 线性给亮度（2 个锭 = 满；单锭半亮）。
            float glow = Mth.clamp(be.getMeltUnits() / 8.0F, 0.0F, 1.0F);
            if (glow <= 0.001F) {
                return rgb(0.18F, 0.05F, 0.02F);
            }
            float warmth = 0.25F + 0.55F * glow;
            return rgb(1.00F * pulse, warmth * pulse, 0.12F * pulse);
        }
        if (kind == StationKind.CRYSTAL_PULLER && tintIndex == 2) {
            if (be.isBouleReady()) {
                // 待收获：籽晶尖白热（END_ROD 观感）。
                return rgb(0.92F * pulse, 0.98F * pulse, 1.00F);
            }
            float quality = (float) Mth.clamp(be.getCrystalQuality(), 0.0D, 1.0D);
            float warmth = 0.45F + 0.45F * quality;
            return rgb(1.00F, warmth * pulse, 0.55F * pulse);
        }
        return 0xFFFFFFFF;
    }

    private static int rgb(float r, float g, float b) {
        int ri = Mth.clamp((int) (r * 255.0F), 0, 255);
        int gi = Mth.clamp((int) (g * 255.0F), 0, 255);
        int bi = Mth.clamp((int) (b * 255.0F), 0, 255);
        return (ri << 16) | (gi << 8) | bi;
    }

    /**
     * <b>两路光照恒为 15 的 BlockAndTintGetter 包装</b>：
     * 只给 {@link #drawTinted} 用，让发光环/籽晶尖不受环境光影响；
     * block tint 仍然通过 {@code BlockColors.getColor(state, this, pos, index)} 读到真 BE。
     */
    private static final class FullBrightLevel implements BlockAndTintGetter {

        private final Level delegate;

        FullBrightLevel(Level delegate) {
            this.delegate = delegate;
        }

        @Override
        public float getShade(Direction direction, boolean shade) {
            return this.delegate.getShade(direction, shade);
        }

        @Override
        public LevelLightEngine getLightEngine() {
            return this.delegate.getLightEngine();
        }

        @Override
        public int getBlockTint(BlockPos pos, ColorResolver resolver) {
            return this.delegate.getBlockTint(pos, resolver);
        }

        @Override
        public int getBrightness(LightLayer layer, BlockPos pos) {
            return 15;
        }

        @Override
        public int getRawBrightness(BlockPos pos, int amount) {
            return 15;
        }

        @Override
        public boolean canSeeSky(BlockPos pos) {
            return true;
        }

        @Override
        public BlockEntity getBlockEntity(BlockPos pos) {
            return this.delegate.getBlockEntity(pos);
        }

        @Override
        public BlockState getBlockState(BlockPos pos) {
            return this.delegate.getBlockState(pos);
        }

        @Override
        public FluidState getFluidState(BlockPos pos) {
            return this.delegate.getFluidState(pos);
        }

        @Override
        public int getHeight() {
            return this.delegate.getHeight();
        }

        @Override
        public int getMinBuildHeight() {
            return this.delegate.getMinBuildHeight();
        }
    }

    /**
     * 按 {@link MotionSpec} 画一个站的工作部件。
     *
     * <p>2026-11-22：motion 模型里不再含应力飞轮（动力口由 {@link #SHAFT} 单独画），
     * 所以这里对动力学 / FE 站一视同仁 —— 整件 motion 绕枢轴表给出的工作枢轴运动。
     */
    private static void renderWorkingPart(ProcessStationBlockEntity be, StationKind kind,
                                          MotionSpec spec, PoseStack pose,
                                          MultiBufferSource buffer, BlockState state,
                                          int packedLight, int packedOverlay,
                                          float yRot, float time, boolean running,
                                          float progress) {
        float[] step = axisStep(spec.axis());
        float brightness = 1.0F;
        float rotateAngle = 0.0F;

        pose.pushPose();
        beginFacing(pose, yRot);
        switch (spec.motion()) {
            case ROTATE -> {
                // 应力站在轴转时就转（Create 相位）；没有轴的站退回时间驱动。
                rotateAngle = kind.acceptsKinetic()
                        ? KineticBlockEntityRenderer.getAngleForBe(
                                be, be.getBlockPos(), spec.axis())
                        : (running ? time * 0.25F : 0.0F);
            }
            case ROLL -> {
                // 滚轮绕 X：应力走 Create 相位，FE 站退回到时间驱动。
                rotateAngle = kind.acceptsKinetic()
                        ? KineticBlockEntityRenderer.getAngleForBe(
                                be, be.getBlockPos(), spec.axis())
                        : (running ? time * 0.3F : 0.0F);
            }
            case PULSE -> {
                // 加工中才脉动；停机回静止姿态（旧 4 站同口径）。
                if (running) {
                    float pulse = 1.0F + 0.08F * Mth.sin(time * 0.5F);
                    scaleAbout(pose, pulse, 1.0F, spec.px(), spec.py(), spec.pz());
                    brightness = 1.0F + 0.10F * Mth.sin(time * 0.5F);
                }
            }
            case SCAN -> {
                float dx = running ? 0.18F * Mth.sin(time * 0.12F) : 0.0F;
                pose.translate(dx, 0.0D, 0.0D);
            }
            case PICK -> {
                float dy = running ? -0.14F * Mth.sin(progress * Mth.PI) : 0.0F;
                pose.translate(0.0D, dy, 0.0D);
            }
            case PROBE -> {
                float dy = running ? -0.10F * Mth.sin(progress * Mth.PI) : 0.0F;
                pose.translate(0.0D, dy, 0.0D);
            }
            case PRESS -> {
                float dy = running ? -0.12F * Mth.sin(progress * Mth.PI) : 0.0F;
                pose.translate(0.0D, dy, 0.0D);
            }
            case SLIDE -> {
                float d = running ? 0.15F * Mth.sin(progress * Mth.TWO_PI) : 0.0F;
                pose.translate(step[0] * d, step[1] * d, step[2] * d);
            }
        }
        if (rotateAngle != 0.0F) {
            rotateAbout(pose, rotateAngle, step[0], step[1], step[2],
                    spec.px(), spec.py(), spec.pz());
        }

        drawMotion(pose, buffer, state, kind, packedLight, packedOverlay, brightness);
        pose.popPose();
    }

    // ── 姿态小工具 ──────────────────────────────────────────────────────────

    /** 进入「方块朝向」坐标系：原点回到方块角，模型局部轴随 FACING 旋转。 */
    private static void beginFacing(PoseStack pose, float yRot) {
        pose.translate(0.5D, 0.5D, 0.5D);
        pose.mulPose(new Quaternionf().rotationY(yRot));
        pose.translate(-0.5D, -0.5D, -0.5D);
    }

    /** 轴 → 单位向量（正方向）。 */
    private static float[] axisStep(Direction.Axis axis) {
        return switch (axis) {
            case X -> new float[] {1.0F, 0.0F, 0.0F};
            case Y -> new float[] {0.0F, 1.0F, 0.0F};
            case Z -> new float[] {0.0F, 0.0F, 1.0F};
        };
    }

    /**
     * 绕模型空间里的某个枢轴旋转（枢轴单位 = 模型像素，1 格 = 16）。
     *
     * @param angle 弧度
     * @param ax    轴 x
     * @param ay    轴 y
     * @param az    轴 z
     * @param px    枢轴 x（模型像素）
     * @param py    枢轴 y
     * @param pz    枢轴 z
     */
    private static void rotateAbout(PoseStack pose, float angle,
                                    float ax, float ay, float az,
                                    float px, float py, float pz) {
        pose.translate(px / 16.0D, py / 16.0D, pz / 16.0D);
        pose.mulPose(new Quaternionf().rotationAxis(angle, ax, ay, az));
        pose.translate(-px / 16.0D, -py / 16.0D, -pz / 16.0D);
    }

    /** 以模型空间枢轴为中心缩放。 */
    private static void scaleAbout(PoseStack pose, float sx, float sy,
                                   float px, float py, float pz) {
        pose.translate(px / 16.0D, py / 16.0D, pz / 16.0D);
        pose.scale(sx, sy, sx);
        pose.translate(-px / 16.0D, -py / 16.0D, -pz / 16.0D);
    }

    // ── 运动件绘制 ──────────────────────────────────────────────────────────

    /** 画该站整件运动模型（飞轮已不再烘进 motion；动力口见 {@link #SHAFT}）。 */
    private static void drawMotion(PoseStack pose, MultiBufferSource buffer, BlockState state,
                                   StationKind kind, int packedLight, int packedOverlay,
                                   float brightness) {
        draw(pose, buffer, state, motionModel(kind), packedLight, packedOverlay, brightness);
    }

    private static BakedModel model(StationKind kind) {
        return Minecraft.getInstance().getModelManager().getModel(motionModel(kind));
    }

    private static void draw(PoseStack pose, MultiBufferSource buffer, BlockState state,
                             ModelResourceLocation location, int packedLight, int packedOverlay) {
        draw(pose, buffer, state, location, packedLight, packedOverlay, 1.0F);
    }

    private static void draw(PoseStack pose, MultiBufferSource buffer, BlockState state,
                             ModelResourceLocation location, int packedLight, int packedOverlay,
                             float brightness) {
        BakedModel model = Minecraft.getInstance().getModelManager().getModel(location);
        drawModel(pose, buffer, state, model, packedLight, packedOverlay, brightness);
    }

    private static void drawModel(PoseStack pose, MultiBufferSource buffer, BlockState state,
                                  BakedModel model, int packedLight, int packedOverlay,
                                  float brightness) {
        RenderType layer = RenderType.cutout();
        Minecraft.getInstance().getBlockRenderer().getModelRenderer()
                .renderModel(pose.last(), buffer.getBuffer(layer), state, model,
                        brightness, brightness, brightness, packedLight, packedOverlay,
                        ModelData.EMPTY, layer);
    }

    /**
     * 侧别 → 绕 Y 的模型局部旋转角（弧度）。
     *
     * <p>轴模型按 LEFT（西面）authoring：外露端在 {@code x=-3}。要把这段外露端
     * 转到目标侧别，绕方块中心 Y 轴旋转：
     * <ul>
     *   <li>{@code LEFT} = 0°；</li>
     *   <li>{@code RIGHT} = 180°（西 → 东）；</li>
     *   <li>{@code BACK} = +90°（西 → 南）。</li>
     * </ul>
     * 与 {@link StationPorts#worldFace} 及生成器的 {@code PORT_SIDE} 表同口径。
     *
     * @param side 端口侧别；null 退化为 LEFT（防御）
     * @return 弧度
     */
    private static float portSideAngle(StationKind.PortSide side) {
        if (side == null) {
            return 0.0F;
        }
        return switch (side) {
            case LEFT -> 0.0F;
            case RIGHT -> Mth.PI;
            case BACK -> Mth.PI / 2.0F;
        };
    }
}
