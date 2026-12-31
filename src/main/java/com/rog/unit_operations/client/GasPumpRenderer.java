/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasPumpBlock;
import com.rog.unit_operations.blockentity.GasPumpBlockEntity;
import com.simibubi.create.content.kinetics.base.KineticBlockEntityRenderer;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.client.model.data.ModelData;

import org.joml.Quaternionf;

import java.util.Map;
import java.util.WeakHashMap;

/**
 * <b>把往复气泵顶部的手轮画出来并让它转</b> —— 画的是
 * {@code models/block/gas_pump_wheel.json}（从主模型里<b>拆出来</b>的那 7 个 element）。
 *
 * <h2>🔴 手轮是怎么拆出来、怎么转的</h2>
 * <ul>
 *   <li><b>拆</b>：主模型 {@code pump_r.json}（93 element）里名字以 {@code wheel.}
 *       开头的 7 个（{@code wheel.rim.c/.n/.s/.w/.e} + {@code wheel.hub} + {@code wheel.stud}）
 *       单独成 {@code gas_pump_wheel.json}；其余 86 个是 {@code gas_pump_body.json}
 *       （blockstate 指的静态机身）。全量 {@code gas_pump.json} 只给物品模型当 icon。
 *       拆件脚本 {@code 工具/gen_gas_pump_assets.py}。</li>
 *   <li><b>转</b>：姿态逐字照抄 {@link MachineShaftRenderer}
 *       （{@code pushPose → translate(.5,.5,.5) → 绕竖直轴旋转 → translate(-.5,-.5,-.5)}），
 *       只把轴向换成 <b>Y</b>（{@code (0,1,0)}）。那个 {@code ±.5} 让旋转轴恰好落在
 *       方块中心竖直线 {@code x=z=0.5}（= 像素 8,8）—— 正是美术侧手轮组的
 *       {@code origin [8,8,8]} 所在的那条轴。</li>
 *   <li><b>朝向</b>：再叠一道与 blockstate {@code y} 同值的 Y 旋转
 *       （下标表与 {@link MachineShaftRenderer} 同源现推）—— 手轮与机身一起转，
 *       贴图朝向与「手轮本来就在主模型里」时逐字一致。
 *       （手轮组对竖直轴恰好四向全等，所以这一道<b>不加</b>也不穿模；加上只是为了让
 *       贴图朝向也完全一致，见自测第 28 组的对称性断言。）</li>
 *   <li><b>缓动</b>：{@link #chase} 指数逼近（口径照抄
 *       {@code MachineCoolantRenderer#chase}），不是瞬移。</li>
 * </ul>
 *
 * <h2>🔴 不穿模怎么保证</h2>
 * 本类<b>只画</b>手轮那一族、<b>不新增任何静态件</b>；手轮绕的就是美术侧证明过
 * 「扫掠半径 4.99 px、{@code clearance_violations()} 对 R 版输出 NONE」的那条轴
 * ⇒ 转任何角度都碰不到机身。碰撞盒（{@code GasPumpShapes}）也按全量模型取，
 * 任何转角都被同一个静态盒罩住。
 *
 * <h2>🔴 一个 BE 类型只能挂一个渲染器 ⇒ 本类刻意不 final，留给 extends 链</h2>
 * 目前泵只需要「转手轮」这一件事，所以本类独自完整。但若以后泵还要画别的
 * （气流指示 / 表针 / 活塞往复…），<b>不要</b>另注册一个渲染器 —— 那会顶掉本类、
 * 手轮就不转了（本工程池子那侧踩过这个坑）。做法照 {@link ElectrolysisCellRenderer}
 * extends {@link PoolFluidRenderer}：新类 {@code extends GasPumpRenderer}，
 * 重写 {@link #render} 时<b>先调 {@code super.render(...)}</b>（画手轮）再画自己的。
 *
 * <h2>🔴 专服安全</h2>
 * 本类 import 了 {@code net.minecraft.client.*} ⇒ 只许被 {@code Dist.CLIENT} 的
 * {@link ClientSetup} 引用（NeoForge 先扫注解再决定加载哪些类 ⇒ 专服上不会加载本类）。
 *
 * @see MachineShaftRenderer 姿态与「拆件给 BER 画」的样板
 * @see GasPumpBlockEntity 开关状态（NBT）
 */
public class GasPumpRenderer implements BlockEntityRenderer<GasPumpBlockEntity> {

    /**
     * 手轮那一份「只有手轮」的模型在模型注册表里的位置。
     * <p>🔴 它<b>不</b>被任何 blockstate 引用 ⇒ 必须先在 {@code ModelEvent.RegisterAdditional}
     * 登记（见 {@link ClientSetup}），否则取到 missing model（洋红/黑格子，日志里一个字都没有）。
     */
    public static final ModelResourceLocation WHEEL_MODEL = ModelResourceLocation.standalone(
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "block/gas_pump_wheel"));

    /**
     * <b>竖泵的手轮</b>（{@code gas_pump_wheel_vert}）—— authored 手轮被生成器绕 Z 烘转 90°
     * （{@code gas_pump_assets} 的同一变换），于是手轮跑到<b>西侧</b>、轮轴由 Y 变成 <b>X</b>。
     * <p>🔴 与 {@link #WHEEL_MODEL} 一样必须先登记进顶层烘焙表（见 {@link ClientSetup}）。
     */
    public static final ModelResourceLocation WHEEL_MODEL_VERT = ModelResourceLocation.standalone(
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "block/gas_pump_wheel_vert"));

    /**
     * <b>传动座那一族</b>（{@code drive.flange/end/bore/4 颗螺栓}）的模型 —— 2026-10-04
     * 「接应力」之后由本类按转速画（轴 = {@link GasPumpBlock#getRotationAxis}，
     * 轴心 authored (x=8.000, y=8.000)）。同样必须先登记进顶层烘焙表。
     */
    public static final ModelResourceLocation DRIVE_MODEL = ModelResourceLocation.standalone(
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "block/gas_pump_drive"));

    /** 渲染包围盒外扩（方块）—— 传动座探出本格（authored z 到 17.7）。 */
    private static final double INFLATE = 2.0D;

    /** 每帧逼近的速率（每刻，指数逼近的系数）—— 与 {@code MachineCoolantRenderer} 同值。 */
    private static final float CHASE_PER_TICK = 0.5F;

    /** 收尾阈值（度）：差值小于它就直接吸附到目标，免得无限逼近。 */
    private static final float SNAP_DEGREES = 1.0e-3F;

    /** 每台泵上一次画出来的手轮角（缓动用）：{已显示角度(度), 上一帧的世界时刻}。 */
    private static final Map<GasPumpBlockEntity, float[]> SHOWN = new WeakHashMap<>();

    /**
     * blockstate 的 {@code y} 值表 —— 下标 = {@code get2DDataValue()}。
     * <p>🔴 与 {@code MachineShaftRenderer#blockstateYOf}（private，同一份推导）逐字同源
     * （按 {@code Direction.Plane.HORIZONTAL} 的枚举顺序现推 0/90/180/270）。
     */
    private static final int[] BLOCKSTATE_Y_BY_2D = blockstateYOf();

    private static int[] blockstateYOf() {
        int[] table = new int[4];
        int y = 0;
        for (Direction dir : Direction.Plane.HORIZONTAL) {
            table[dir.get2DDataValue()] = y;
            y += 90;
        }
        if (y != 360) {
            throw new IllegalStateException(
                    "Direction.Plane.HORIZONTAL 不是 4 个朝向（步长 90 推出来 " + y + "）");
        }
        return table;
    }

    /**
     * 构造器（本渲染器不从 context 取任何东西）。
     *
     * @param context 渲染器上下文（本类不使用）
     */
    public GasPumpRenderer(BlockEntityRendererProvider.Context context) {
        // 有意为空
    }

    /** @return 覆盖整族（含探出本格的传动座）的轴对齐盒子。 */
    @Override
    public AABB getRenderBoundingBox(GasPumpBlockEntity be) {
        return new AABB(be.getBlockPos()).inflate(INFLATE);
    }

    /**
     * 画这一格的手轮（开关状态由 BE 读，转角由 {@link #chase} 缓动）。
     *
     * @param be            泵的方块实体
     * @param partialTick   这一帧的插值比例
     * @param pose          位姿栈
     * @param buffer        顶点缓冲
     * @param packedLight   光照
     * @param packedOverlay 叠加层
     */
    @Override
    public void render(GasPumpBlockEntity be, float partialTick, PoseStack pose,
                       MultiBufferSource buffer, int packedLight, int packedOverlay) {
        Level level = be.getLevel();

        // 🔴 守卫不许删（与电解池 / 机床渲染器同一条根因，2026-10-03 那边实测崩过）：
        // BE 活得比方块久是常态（挖掉那一帧 / 存档里 BE 与方块不一致）⇒ 读 BE 的
        // 【缓存字段】会拿到 minecraft:air ⇒ 既不是 GasPumpBlock、也没有 FACING
        // ⇒ 无守卫则 getValue 抛 IllegalArgumentException ⇒ 直接崩客户端。
        // 兜底口径同 ElectrolysisCellRenderer：优先读【关卡里的真状态】，
        // 某些渲染路径 level 可能为 null 才退回 BE 缓存，绝不 NPE。
        BlockState state = level != null
                ? level.getBlockState(be.getBlockPos())
                : be.getBlockState();
        if (!(state.getBlock() instanceof GasPumpBlock) || !state.hasProperty(GasPumpBlock.FACING)) {
            // 方块没了 ⇒ 手轮没有可依附的那一格，整帧什么都不画。
            return;
        }
        Direction facing = state.getValue(GasPumpBlock.FACING);
        boolean vertical = GasPumpBlock.isVertical(state);

        // 缓动到目标角（开=90° / 关=0°）—— 目标角是 BE 的纯函数。
        float angle = chase(be, be.targetAngleDegrees(), partialTick);

        // 世界朝向的 Y 分量（blockstate y，越到世界）。置在最外层，两种形态共用。
        float worldY = -BLOCKSTATE_Y_BY_2D[facing.get2DDataValue()] * Mth.DEG_TO_RAD;

        pose.pushPose();
        pose.translate(0.5D, 0.5D, 0.5D);
        pose.mulPose(new Quaternionf().rotationY(worldY));
        // 🔴 手轮绕【自己的轴】转：水平形态的轴是 Y（authored）；竖泵的模型被烘成
        //    Rz(90) ⇒ 轮轴变成 X（手轮跑到西侧）⇒ 这一支必须换轴。
        //    （水平那一支与旧写法等价：Ry(angle)·Ry(worldY) == Ry(worldY)·Ry(angle)。）
        if (vertical) {
            pose.mulPose(new Quaternionf().rotationX(angle * Mth.DEG_TO_RAD));
        } else {
            pose.mulPose(new Quaternionf().rotationY(angle * Mth.DEG_TO_RAD));
        }
        pose.translate(-0.5D, -0.5D, -0.5D);

        RenderType layer = RenderType.cutout();
        BakedModel model = Minecraft.getInstance().getModelManager().getModel(
                vertical ? WHEEL_MODEL_VERT : WHEEL_MODEL);
        Minecraft.getInstance().getBlockRenderer().getModelRenderer()
                .renderModel(pose.last(), buffer.getBuffer(layer), state, model,
                        1.0F, 1.0F, 1.0F, packedLight, packedOverlay,
                        ModelData.EMPTY, layer);
        pose.popPose();

        // ── 第二件事：南面传动座按转速转（2026-10-04「接应力」）──────────────
        //   🔴 手轮是开关、不跟着转；转的是 drive.*（轴 = FACING 那条水平轴，
        //      轴心 authored (x=8.000, y=8.000) ⇒ 过方块中心两条中线）。
        //      姿态与相位逐字照 MachineShaftRenderer。
        Direction.Axis axis = be.getBlockState().getBlock() instanceof GasPumpBlock pump
                ? pump.getRotationAxis(state) : Direction.Axis.Z;
        float spin = KineticBlockEntityRenderer.getAngleForBe(be, be.getBlockPos(), axis);
        Direction positive = Direction.get(Direction.AxisDirection.POSITIVE, axis);

        pose.pushPose();
        pose.translate(0.5D, 0.5D, 0.5D);
        pose.mulPose(new Quaternionf().rotationAxis(spin,
                positive.getStepX(), positive.getStepY(), positive.getStepZ()));
        pose.mulPose(new Quaternionf().rotationY(
                -BLOCKSTATE_Y_BY_2D[facing.get2DDataValue()] * Mth.DEG_TO_RAD));
        pose.translate(-0.5D, -0.5D, -0.5D);
        BakedModel drive = Minecraft.getInstance().getModelManager().getModel(DRIVE_MODEL);
        Minecraft.getInstance().getBlockRenderer().getModelRenderer()
                .renderModel(pose.last(), buffer.getBuffer(layer), state, drive,
                        1.0F, 1.0F, 1.0F, packedLight, packedOverlay,
                        ModelData.EMPTY, layer);
        pose.popPose();
    }

    /**
     * 让手轮角平滑到目标（指数逼近，与 Create 的 {@code LerpedFloat} 同口径）。
     *
     * <p>🔴 dt 取世界时刻之差（刻），不是 {@code partialTick}。
     * <p>异常帧（{@code dt <= 0} 或跨度过大 &gt; 20 刻，例如刚加载/切维度）直接吸附，
     * 免得一帧跳一大步。
     *
     * @param be          方块实体（当键用）
     * @param target      目标角（度）
     * @param partialTick 这一帧的插值比例
     * @return 这一帧应当画到哪个角度（度）
     */
    private static float chase(GasPumpBlockEntity be, float target, float partialTick) {
        Level level = be.getLevel();
        if (level == null) {
            return target;
        }
        float now = level.getGameTime() + partialTick;
        float[] cell = SHOWN.get(be);
        if (cell == null) {
            cell = new float[] {target, now};
            SHOWN.put(be, cell);
            return target;
        }
        float dt = now - cell[1];
        cell[1] = now;
        if (dt <= 0.0F || dt > 20.0F) {
            cell[0] = target;
            return target;
        }
        float k = 1.0F - (float) Math.exp(-CHASE_PER_TICK * dt);
        cell[0] += (target - cell[0]) * k;
        if (Math.abs(target - cell[0]) < SNAP_DEGREES) {
            cell[0] = target;
        }
        return cell[0];
    }
}
