/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.SortingTableBlock;
import com.rog.unit_operations.blockentity.SortingTableBlockEntity;
import com.simibubi.create.content.kinetics.base.IRotate;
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
import net.neoforged.neoforge.client.model.data.ModelData;

import org.joml.Quaternionf;

/**
 * <b>分选摇床（{@code sorting_table}）的方块实体渲染器</b>。
 *
 * <h2>🔴 画两件东西</h2>
 * <ol>
 *   <li><b>背面传动轴</b> —— 复用 19 站那份 {@link StationShaftRenderer#SHAFT}
 *       （只有轴本体），按 {@code BACK} 侧摆到模型 +Z（背面），相位取 Create 的
 *       {@link KineticBlockEntityRenderer#getAngleForBe} ⇒ 轴转多快、它就转多快；</li>
 *   <li><b>筛床（{@code sorting_table_deck}）</b> —— 不在任何 blockstate 里，
 *       BER 单独画；<b>正在分选</b>时沿模型局部 X 做小幅往返摇动（用户要的
 *       「摇床 / 筛分」观感），停机回静止姿态。</li>
 * </ol>
 * <p>没有新增 blockstate 属性、没有 GUI：状态靠<b>动画 + 筛屑粒子 + 护目镜</b>表达。
 *
 * <h2>🔴 专服安全</h2>
 * 本类 import 了 {@code net.minecraft.client.*} ⇒ 只许被 {@code ClientSetup} 直接引用。
 */
public class SortingTableRenderer implements BlockEntityRenderer<SortingTableBlockEntity> {

    /** 筛床运动件模型（不挂在 blockstate 上 ⇒ 必须登记进附加模型表）。 */
    public static final ModelResourceLocation DECK = loc("sorting_table_deck");

    private static final int[] BLOCKSTATE_Y_BY_2D = blockstateYOf();

    private static ModelResourceLocation loc(String name) {
        return ModelResourceLocation.standalone(
                ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "block/" + name));
    }

    private static int[] blockstateYOf() {
        int[] table = new int[4];
        int y = 0;
        for (Direction dir : Direction.Plane.HORIZONTAL) {
            table[dir.get2DDataValue()] = y;
            y += 90;
        }
        return table;
    }

    public SortingTableRenderer(BlockEntityRendererProvider.Context context) {
        // 有意为空
    }

    @Override
    public void render(SortingTableBlockEntity be, float partialTick, PoseStack pose,
                       MultiBufferSource buffer, int packedLight, int packedOverlay) {
        Level level = be.getLevel();
        if (level == null) {
            return;
        }
        BlockState state = be.getBlockState();
        if (!(state.getBlock() instanceof SortingTableBlock)
                || !state.hasProperty(SortingTableBlock.FACING)) {
            return;
        }
        Direction facing = state.getValue(SortingTableBlock.FACING);
        float yRot = -BLOCKSTATE_Y_BY_2D[facing.get2DDataValue()] * Mth.DEG_TO_RAD;
        float time = level.getGameTime() + partialTick;

        // ── 背面传动轴：与 StationShaftRenderer 的 BACK 侧同一套姿态 ──────────
        if (state.getBlock() instanceof IRotate rotate) {
            Direction.Axis axis = rotate.getRotationAxis(state);
            // 应力端口驱动时转速在端口 BE 身上（控制器自身 getSpeed() 恒 0）⇒ 用端口算相位。
            com.rog.unit_operations.blockentity.MachineStressPortBlockEntity port = be.stressPort();
            com.simibubi.create.content.kinetics.base.KineticBlockEntity source =
                    port != null ? port : be;
            float angle = KineticBlockEntityRenderer.getAngleForBe(
                    source, source.getBlockPos(), axis);
            Direction positive = Direction.get(Direction.AxisDirection.POSITIVE, axis);
            BakedModel shaft = Minecraft.getInstance().getModelManager()
                    .getModel(StationShaftRenderer.SHAFT);
            pose.pushPose();
            pose.translate(0.5D, 0.5D, 0.5D);
            pose.mulPose(new Quaternionf().rotationAxis(angle,
                    positive.getStepX(), positive.getStepY(), positive.getStepZ()));
            pose.mulPose(new Quaternionf().rotationY(yRot));
            // station_shaft authored 西侧（-X），BACK 侧 = 绕 Y +90°（西 → 南）。
            pose.mulPose(new Quaternionf().rotationY(Mth.PI / 2.0F));
            pose.translate(-0.5D, -0.5D, -0.5D);
            drawModel(pose, buffer, state, shaft, packedLight, packedOverlay);
            pose.popPose();
        }

        // ── 筛床：分选时沿模型局部 X 小幅往返；停机静止 ────────────────────
        pose.pushPose();
        pose.translate(0.5D, 0.5D, 0.5D);
        pose.mulPose(new Quaternionf().rotationY(yRot));
        pose.translate(-0.5D, -0.5D, -0.5D);
        if (be.isSorting()) {
            pose.translate(0.045D * Mth.sin(time * 0.85F), 0.0D, 0.0D);
        }
        drawModel(pose, buffer, state, Minecraft.getInstance().getModelManager().getModel(DECK),
                packedLight, packedOverlay);
        pose.popPose();
    }

    private static void drawModel(PoseStack pose, MultiBufferSource buffer, BlockState state,
                                  BakedModel model, int packedLight, int packedOverlay) {
        RenderType layer = RenderType.cutout();
        Minecraft.getInstance().getBlockRenderer().getModelRenderer()
                .renderModel(pose.last(), buffer.getBuffer(layer), state, model,
                        1.0F, 1.0F, 1.0F, packedLight, packedOverlay,
                        ModelData.EMPTY, layer);
    }
}
