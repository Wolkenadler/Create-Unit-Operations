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
import com.rog.unit_operations.block.DataConnectorBlock;
import com.rog.unit_operations.network.ComputerLinkSyncPayload;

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
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;

import java.util.List;

/**
 * <b>数据线全局渲染（第 2 版：创想附加线样式 · 蓝青数据缆 + 黄铜端套）</b> ——
 * {@code RenderLevelStageEvent.AFTER_TRANSLUCENT_BLOCKS}。
 *
 * <p>照我方电力导线 {@code PowerWireRenderer}（= 创想附加 {@code CARenderType.WIRE}）的观感：
 * 不再用贴图 / 细线，而是<b>无贴图纯色四边形带</b> RenderType：{@code DefaultVertexFormat.POSITION_COLOR_LIGHTMAP}
 * + {@code QUADS} + {@code RENDERTYPE_LEASH_SHADER} + {@code NO_TEXTURE} + {@code NO_CULL} + {@code LIGHTMAP}；
 * 顶点 = {@code addVertex(...).setColor(r,g,b,a).setLight(light)}，由光照片着色。
 *
 * <ul>
 *   <li><b>垂弧</b>：照 CA {@code WireNodeRenderer.hang}：{@code sag = sin(f·π) × 0.5 × min(1, 距离 / 32)}
 *       （最大链接距离 32 格），24 段折线，中点最垂；</li>
 *   <li><b>颜色</b>：线身蓝青 {@code #3FA7A3}（rgb 63,167,163）；两端各 10% 为黄铜端套 {@code #C9A227}
 *       （rgb 201,162,39），稍粗；每段两根交叉色带（水平 + 竖直，副带 0.7× 明度 —— CA 扭转明暗）；</li>
 *   <li><b>锚点</b>：接线耳顶端（只认我方 {@code data_connector}，柱高 7 px → 方块中心沿
 *       {@code facing} 方向偏移 (8−7)/16 格 = 接线耳顶面）；非 {@code data_connector} 退回方块中心；</li>
 *   <li>两端所在区块都加载才画；断开即消失（服务端同步驱动，见 {@code ComputerWireSync}）。</li>
 * </ul>
 */
@EventBusSubscriber(modid = UnitOperations.MODID, value = Dist.CLIENT)
public final class ComputerWireRenderer {

    private ComputerWireRenderer() {
    }

    /**
     * CA 同款导线 RenderType：{@code POSITION_COLOR_LIGHTMAP} + {@code QUADS} +
     * {@code RENDERTYPE_LEASH_SHADER} / {@code NO_TEXTURE} / {@code NO_CULL} / {@code LIGHTMAP}，无贴图纯色。
     */
    public static final RenderType WIRE = RenderType.create(
            "unit_operations_data_wire",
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

    /** 线身蓝青 #3FA7A3。 */
    private static final int[] CABLE_BODY = {0x3F, 0xA7, 0xA3};
    /** 两端黄铜接头 #C9A227。 */
    private static final int[] CABLE_BRASS = {0xC9, 0xA2, 0x27};

    /** 每根线折线段数（照 CA WireNodeRenderer：24 段）。 */
    private static final int SEGMENTS = 24;
    /** 垂弧幅度（照 CA HANG = 0.5，按 距离 / 最大链接距离 缩放）。 */
    private static final float HANG = 0.5F;
    /** 最大链接距离（格）—— 与 ComputerNetworkRules.MAX_LINK_DISTANCE = 32 一致。 */
    private static final int MAX_LEN = 32;
    /** 半线宽（格）。 */
    private static final float HALF_WIDTH = 0.024F;
    /** 交叉带副带明度（照 CA 的 0.7× 交替明暗）。 */
    private static final float SIDE_SHADE = 0.7F;
    /** 两端黄铜端套占比（每端 10%）。 */
    private static final float FERRULE_FRAC = 0.10F;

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
        List<ComputerLinkSyncPayload.Link> links =
                ClientComputerWireCache.linksOf(level.dimension().location());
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
        for (ComputerLinkSyncPayload.Link l : links) {
            BlockPos a = l.a();
            BlockPos b = l.b();
            if (!level.isLoaded(a) || !level.isLoaded(b)) {
                continue;
            }
            Vec3 p0 = anchor(level, a);
            Vec3 p1 = anchor(level, b);
            drawWire(vc, pose.last(), level, p0, p1);
        }
        pose.popPose();
        buffers.endBatch(WIRE);
    }

    /** 画一根数据线：24 段垂弧折线 + 每段两根交叉四边形带（无贴图纯色 + 光照片）。 */
    private static void drawWire(VertexConsumer vc, PoseStack.Pose pose, ClientLevel level, Vec3 p0, Vec3 p1) {
        double dist = p0.distanceTo(p1);
        if (dist < 1e-4) {
            return;
        }
        // 照 CA：sag(f) = sin(f·π) · HANG · min(1, 距离 / 最大链接距离)
        double hangAmp = HANG * Math.min(1.0, dist / (double) MAX_LEN);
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
            double fMid = (i + 0.5) / n;
            boolean ferrule = fMid < FERRULE_FRAC || fMid > 1.0 - FERRULE_FRAC;
            int[] c = ferrule ? CABLE_BRASS : CABLE_BODY;
            float half = ferrule ? HALF_WIDTH * 1.25F : HALF_WIDTH;
            int r = c[0];
            int g = c[1];
            int bl = c[2];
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
     * 接线耳顶端锚点：方块中心沿 {@code facing}（= 被贴宿主的那一面）方向偏移 (8 − 柱高) / 16 格。
     * <ul>
     *   <li>数据接线柱 {@code data_connector}：柱高 7 px → 1/16 格（facing=down 即在方块顶面 7/16 处）；</li>
     *   <li>不是数据接线柱 / 无 facing 退回方块中心。</li>
     * </ul>
     */
    private static Vec3 anchor(ClientLevel level, BlockPos pos) {
        Vec3 center = new Vec3(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5);
        BlockState state = level.getBlockState(pos);
        if (!(state.getBlock() instanceof DataConnectorBlock)) {
            return center;
        }
        Direction facing = facingOf(state);
        if (facing == null) {
            return center;
        }
        double inset = (8.0 - DataConnectorBlock.HEIGHT_PX) / 16.0;
        return center.add(facing.getStepX() * inset,
                facing.getStepY() * inset, facing.getStepZ() * inset);
    }

    /** 只按属性名读 facing。 */
    private static Direction facingOf(BlockState state) {
        for (Property<?> p : state.getProperties()) {
            if ("facing".equals(p.getName())) {
                Object v = state.getValue(p);
                if (v instanceof Direction d) {
                    return d;
                }
            }
        }
        return null;
    }
}
