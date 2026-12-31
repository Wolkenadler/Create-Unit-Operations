/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.rog.unit_operations.blockentity.ChemicalReactionPoolBlockEntity;

import com.simibubi.create.content.processing.basin.BasinBlockEntity;
import com.simibubi.create.content.processing.basin.BasinRenderer;
import com.simibubi.create.foundation.blockEntity.behaviour.fluid.SmartFluidTankBehaviour;
import com.simibubi.create.foundation.blockEntity.behaviour.fluid.SmartFluidTankBehaviour.TankSegment;

import net.createmod.catnip.platform.NeoForgeCatnipServices;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.util.Mth;
import net.neoforged.neoforge.fluids.FluidStack;

/**
 * <b>两台池子共用的液面渲染器</b> —— 把 Create 工作盆那套液面映射的
 * <b>分母</b>从硬编码的 {@code 2000} 换成池子自己的输入总容量
 * （{@link ChemicalReactionPoolBlockEntity#INPUT_CAPACITY} ×
 * {@link ChemicalReactionPoolBlockEntity#INPUT_TANK_COUNT}）。
 *
 * <h2>🔴 为什么需要这一层</h2>
 * {@code BasinRenderer#renderFluids} 的字节码（offset 56–61）是：
 * <pre>
 *   level = Mth.clamp(totalUnits / 2000f, 0f, 1f)     // ← 分母写死 2000
 * </pre>
 * 而本工程两台池子的液体口径是 <b>{@link ChemicalReactionPoolBlockEntity#INPUT_CAPACITY}
 * × {@link ChemicalReactionPoolBlockEntity#INPUT_TANK_COUNT} = 2×4000 = 8000 mB</b>
 * （2026-11-23 双流体）⇒ 沿用父类的分母会在灌到一半时液面就画满。
 * 本类把那一句换成引用常量，得到「灌满 8000 才画满」。
 *
 * <h2>🔴 单一真相源</h2>
 * 分母取 {@link ChemicalReactionPoolBlockEntity#INPUT_CAPACITY} ×
 * {@link ChemicalReactionPoolBlockEntity#INPUT_TANK_COUNT}，
 * <b>不写第二份字面量</b> —— 容量哪天再改，液面自动跟着改。
 *
 * <h2>🔴 只改「画多高」，不动「能装多少」</h2>
 * 容量语义仍在 {@link ChemicalReactionPoolBlockEntity}（输入 2×4000）。
 * 本类纯客户端，只做映射。
 *
 * <h2>🔴 clamp 仍在</h2>
 * 与父类一致：映射结果钳在 {@code [0,1]}，输出侧罐里有东西时也不会画出格。
 *
 * <h2>两份复用</h2>
 * <ul>
 *   <li>化学反应池：{@code ClientSetup} 直接注册 {@code PoolFluidRenderer::new}；</li>
 *   <li>电解池：{@link ElectrolysisCellRenderer} <b>继承本类</b>，在其
 *       {@code renderSafe} 里先 {@code super.renderSafe(...)} ⇒ 液面走的就是这份覆写，
 *       再叠上电极。</li>
 * </ul>
 *
 * @see com.rog.unit_operations.blockentity.ChemicalReactionPoolBlockEntity 容量的唯一真相
 * @see BasinRenderer 被覆写的父类
 */
public class PoolFluidRenderer extends BasinRenderer {

    /**
     * 构造器：把 context 交给 {@link BasinRenderer}（它要用它拿流体/物品渲染所需的东西）。
     *
     * @param context 渲染器上下文
     */
    public PoolFluidRenderer(BlockEntityRendererProvider.Context context) {
        super(context);
    }

    /**
     * <b>覆写液面映射</b> —— 逻辑逐句镜像 {@code BasinRenderer#renderFluids}，
     * <b>唯一差别是分母</b>：父类写死 {@code 2000f}，这里换成
     * {@link ChemicalReactionPoolBlockEntity#INPUT_CAPACITY}。
     *
     * @param be          池子的方块实体
     * @param partialTick 这一帧的插值比例
     * @param pose        位姿栈
     * @param buffer      顶点缓冲
     * @param light       光照
     * @param overlay     叠加层
     * @return 液面顶部的 y（方块单位），交给父类 {@code renderSafe} 摆盆内物品
     */
    @Override
    protected float renderFluids(BasinBlockEntity be, float partialTick, PoseStack pose,
                                 MultiBufferSource buffer, int light, int overlay) {
        SmartFluidTankBehaviour input = be.getBehaviour(SmartFluidTankBehaviour.INPUT);
        SmartFluidTankBehaviour output = be.getBehaviour(SmartFluidTankBehaviour.OUTPUT);
        SmartFluidTankBehaviour[] behaviours = {input, output};

        float totalUnits = be.getTotalFluidUnits(partialTick);
        if (totalUnits < 1.0F) {
            return 0.0F;
        }

        // 🔴 全类唯一的分母。父类这里写死 2000f；我们引用池子的真实输入容量。
        // 2026-11-23 双流体：输入是 INPUT_TANK_COUNT × INPUT_CAPACITY（2×4000=8000），
        // 液面按总输入容量钳制；否则灌到 4000 就提前画满。
        float capacity = ChemicalReactionPoolBlockEntity.INPUT_CAPACITY
                * ChemicalReactionPoolBlockEntity.INPUT_TANK_COUNT;
        float level = Mth.clamp(totalUnits / capacity, 0.0F, 1.0F);
        level = 1.0F - (1.0F - level) * (1.0F - level);   // 与父类同一条缓动

        float xMin = 0.125F;
        float xMax = 0.125F;
        float yMax = 0.125F + 0.75F * level;

        for (SmartFluidTankBehaviour behaviour : behaviours) {
            if (behaviour == null) {
                continue;
            }
            for (TankSegment tank : behaviour.getTanks()) {
                FluidStack rendered = tank.getRenderedFluid();
                if (rendered.isEmpty()) {
                    continue;
                }
                float units = tank.getTotalUnits(partialTick);
                if (units < 1.0F) {
                    continue;
                }
                float fill = Mth.clamp(units / totalUnits, 0.0F, 1.0F);
                xMax += fill * 12.0F / 16.0F;
                NeoForgeCatnipServices.FLUID_RENDERER.renderFluidBox(
                        rendered, xMin, 0.125F, 0.125F, xMax, yMax, 0.875F,
                        buffer, pose, light, false, false);
                xMin = xMax;
            }
        }
        return yMax;
    }
}
