/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.blaze3d.vertex.VertexFormat;
import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.PowerConnectorBlock;
import com.rog.unit_operations.block.PowerConnectorRules;
import com.rog.unit_operations.block.PowerConnectorTier;
import com.rog.unit_operations.network.PowerConnectorLinkSyncPayload;

import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderStateShard;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;

import java.util.List;

/**
 * <b>高压 / 特高压导线全局渲染（第 4 版：Create Addition 线样式）</b> ——
 * {@code RenderLevelStageEvent.AFTER_TRANSLUCENT_BLOCKS}。
 *
 * <p>按用户实机反馈「线也是用创想附加的线的样式」：不再用贴图 / 细线，而是照 CA
 * {@code com.mrh0.createaddition.rendering.CARenderType} 的 {@code WIRE} 建一个<b>无贴图纯色四边形带</b>
 * RenderType：{@code DefaultVertexFormat.POSITION_COLOR_LIGHTMAP} + {@code QUADS} +
 * {@code RENDERTYPE_LEASH_SHADER}（GameRenderer::getRendertypeLeashShader）+ {@code NO_TEXTURE} +
 * {@code NO_CULL} + {@code LIGHTMAP}（与 CA 逐项一致）；顶点 = {@code addVertex(...).setColor(r,g,b,a).setLight(light)}，
 * 颜色由光照片（{@link LightTexture#pack}）着色 —— 与 CA 铜线 / 金线同观感。
 *
 * <ul>
 *   <li><b>垂弧</b>：照 CA {@code WireNodeRenderer.hang}：{@code sag = sin(f·π) × 0.5 × min(1, 距离 / 线长上限)}
 *       （HANG = 0.5，按 距离/线长 缩放），24 段折线，中点最垂；</li>
 *   <li><b>颜色</b>：HV = CA 铜线色 rgb(78, 37, 30)；UHV = 金 / 琥珀色 rgb(140, 104, 34)；</li>
 *   <li><b>线宽</b>：半宽 0.026 / 0.034 格；每段两根交叉色带（水平 + 竖直，竖直带 0.7× 明度 —— 照 CA 的交替明暗），
 *       任意角度看都是有厚度的缆绳；</li>
 *   <li><b>锚点</b>：小接线柱<b>接线耳顶端</b> —— 方块中心 + 朝外方向（{@code FACING.getOpposite()}）×
 *       (tip − 0.5) 格，tip = 7/16（HV）或 9/16（UHV）（模型盒以方块最小角为 0 起算，接线耳顶面即
 *       y=tip）；贴地（facing=DOWN）HV 落 y=7/16、UHV 落 y=9/16，6 向旋转一致。
 *       读取客户端 blockstate 的 {@code facing} 属性（6 向）。</li>
 * </ul>
 * 两端所在区块都加载才画；断开即消失（服务端同步驱动，见 {@code PowerConnectorWireSync}）。
 */
@EventBusSubscriber(modid = UnitOperations.MODID, value = Dist.CLIENT)
public final class PowerWireRenderer {

    private PowerWireRenderer() {
    }

    /**
     * CA 同款导线 RenderType：{@code POSITION_COLOR_LIGHTMAP} + {@code QUADS} +
     * {@code RENDERTYPE_LEASH_SHADER} / {@code NO_TEXTURE} / {@code NO_CULL} / {@code LIGHTMAP}，无贴图纯色。
     */
    public static final RenderType WIRE = RenderType.create(
            "unit_operations_power_wire",
            DefaultVertexFormat.POSITION_COLOR_LIGHTMAP,
            VertexFormat.Mode.QUADS,
            256,
            false,
            true,
            RenderType.CompositeState.builder()
                    .setShaderState(RenderStateShard.RENDERTYPE_LEASH_SHADER)
                    .setTextureState(RenderStateShard.NO_TEXTURE)
                    .setCullState(RenderStateShard.NO_CULL)
                    .setLightmapState(RenderStateShard.LIGHTMAP)
                    .createCompositeState(false));

    /** HV 导线色：CA COPPER = rgb(78, 37, 30)。 */
    private static final int[] HV_BODY = {78, 37, 30};
    /** UHV 导线色：金 / 琥珀 = rgb(140, 104, 34)。 */
    private static final int[] UHV_BODY = {140, 104, 34};

    /** 每根导线的折线段数（照 CA WireNodeRenderer：24 段）。 */
    private static final int SEGMENTS = 24;
    /** 垂弧幅度（照 CA HANG = 0.5）。 */
    private static final float HANG = 0.5F;
    /** 半线宽（格）：HV 稍细，UHV 稍粗。 */
    private static final float HALF_HV = 0.026F;
    private static final float HALF_UHV = 0.034F;
    /** 交叉带副带明度（照 CA 的 0.7× 交替明暗）。 */
    private static final float SIDE_SHADE = 0.7F;

    @SubscribeEvent
    public static void onRenderLevelStage(RenderLevelStageEvent event) {
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_TRANSLUCENT_BLOCKS) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        ClientLevel level = mc.level;
        if (level == null) {
            return;
        }
        List<PowerConnectorLinkSyncPayload.Link> links =
                ClientPowerWireCache.linksOf(level.dimension().location());
        if (links.isEmpty()) {
            return;
        }
        Camera camera = event.getCamera();
        Vec3 cam = camera.getPosition();
        PoseStack pose = event.getPoseStack();
        MultiBufferSource.BufferSource buffers = mc.renderBuffers().bufferSource();
        VertexConsumer vc = buffers.getBuffer(WIRE);
        pose.pushPose();
        pose.translate(-cam.x, -cam.y, -cam.z);
        for (PowerConnectorLinkSyncPayload.Link l : links) {
            BlockPos a = l.a();
            BlockPos b = l.b();
            if (!level.isLoaded(a) || !level.isLoaded(b)) {
                continue;
            }
            boolean uhv = PowerConnectorTier.UHV.id().equals(l.tier());
            PowerConnectorTier tier = uhv ? PowerConnectorTier.UHV : PowerConnectorTier.HV;
            Vec3 p0 = anchor(level, a);
            Vec3 p1 = anchor(level, b);
            drawWire(vc, pose.last(), level, p0, p1, tier.maxLength(), uhv);
        }
        pose.popPose();
        buffers.endBatch(WIRE);
    }

    /** 画一根导线：24 段垂弧折线 + 每段两根交叉四边形带（无贴图纯色 + 光照片）。 */
    private static void drawWire(VertexConsumer vc, PoseStack.Pose pose, ClientLevel level, Vec3 p0, Vec3 p1,
                                 int maxLen, boolean uhv) {
        double dist = p0.distanceTo(p1);
        if (dist < 1e-4) {
            return;
        }
        // 照 CA：sag(f) = sin(f·π) · HANG · (距离 / 该型线长上限)（≤ 1 倍）
        double hangAmp = HANG * Math.min(1.0, dist / (double) maxLen);
        int n = SEGMENTS;
        Vec3[] pts = new Vec3[n + 1];
        int[] lights = new int[n + 1];
        for (int i = 0; i <= n; i++) {
            double f = (double) i / n;
            Vec3 base = p0.lerp(p1, f);
            double sag = Math.sin(f * Math.PI) * hangAmp;
            Vec3 q = base.subtract(0.0, sag, 0.0);
            pts[i] = q;
            BlockPos bp = BlockPos.containing(q.x, q.y, q.z);
            lights[i] = LightTexture.pack(level.getBrightness(LightLayer.BLOCK, bp),
                    level.getBrightness(LightLayer.SKY, bp));
        }
        int[] c = uhv ? UHV_BODY : HV_BODY;
        int r = c[0];
        int g = c[1];
        int bl = c[2];
        float half = uhv ? HALF_UHV : HALF_HV;
        for (int i = 0; i < n; i++) {
            Vec3 a0 = pts[i];
            Vec3 a1 = pts[i + 1];
            Vec3 t = a1.subtract(a0);
            if (t.lengthSqr() < 1e-9) {
                continue;
            }
            t = t.normalize();
            Vec3 side = t.cross(new Vec3(0.0, 1.0, 0.0));
            if (side.lengthSqr() < 1e-6) {
                side = new Vec3(1.0, 0.0, 0.0);
            }
            side = side.normalize();
            Vec3 up = side.cross(t);
            if (up.lengthSqr() < 1e-6) {
                up = new Vec3(0.0, 1.0, 0.0);
            }
            up = up.normalize();
            Vec3 sh = side.scale(half);
            Vec3 uh = up.scale(half);
            // 水平带（主色）
            quad(vc, pose, a0.subtract(sh), a0.add(sh), a1.add(sh), a1.subtract(sh),
                    r, g, bl, lights[i], lights[i + 1]);
            // 竖直带（0.7× 明度 —— CA 电缆的扭转明暗）
            int r2 = Math.round(r * SIDE_SHADE);
            int g2 = Math.round(g * SIDE_SHADE);
            int b2 = Math.round(bl * SIDE_SHADE);
            quad(vc, pose, a0.subtract(uh), a0.add(uh), a1.add(uh), a1.subtract(uh),
                    r2, g2, b2, lights[i], lights[i + 1]);
        }
    }

    /** 一个四边形带段（QUADS：v0→v1→v2→v3）；NO_CULL 双面可见。 */
    private static void quad(VertexConsumer vc, PoseStack.Pose pose, Vec3 p0, Vec3 p1, Vec3 p2, Vec3 p3,
                             int r, int g, int b, int light0, int light1) {
        vert(vc, pose, p0, r, g, b, light0);
        vert(vc, pose, p1, r, g, b, light0);
        vert(vc, pose, p2, r, g, b, light1);
        vert(vc, pose, p3, r, g, b, light1);
    }

    private static void vert(VertexConsumer vc, PoseStack.Pose pose, Vec3 p, int r, int g, int b, int light) {
        vc.addVertex(pose, (float) p.x, (float) p.y, (float) p.z)
                .setColor(r, g, b, 255)
                .setLight(light);
    }

    /**
     * 小接线柱<b>接线耳顶端</b>锚点：方块中心 + 朝外方向（{@code FACING.getOpposite()}）×(tip − 0.5) 格，
     * tip = 7/16（HV）或 9/16（UHV）—— 模型盒坐标 0..16 自方块最小角起算，接线耳顶面就在 y=tip，
     * 所以相对方块中心（+0.5）的偏移量是 tip − 0.5（HV -1/16 · UHV +1/16）。
     * <p>贴地（facing=DOWN、outward=UP）锚点：HV y=7/16、UHV y=9/16；6 向旋转一致。
     * 偏移量走纯函数 {@link PowerConnectorRules#wireAnchorOffset}，离线自测直接断言。
     * 读取客户端 blockstate 的 {@code facing}（6 向）；不是连接器方块时退回方块中心。
     */
    private static Vec3 anchor(ClientLevel level, BlockPos pos) {
        Vec3 center = new Vec3(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5);
        BlockState st = level.getBlockState(pos);
        if (!(st.getBlock() instanceof PowerConnectorBlock connector)) {
            return center;
        }
        Direction facing = st.getValue(PowerConnectorBlock.FACING);
        Direction outward = facing.getOpposite();
        double[] off = PowerConnectorRules.wireAnchorOffset(outward.getStepX(), outward.getStepY(),
                outward.getStepZ(), connector.tier() == PowerConnectorTier.UHV);
        return center.add(off[0], off[1], off[2]);
    }
}
