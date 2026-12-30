/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.rog.unit_operations.block.ElectrolysisCellBlock;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.blockentity.ElectrolysisCellBlockEntity;

import com.simibubi.create.content.processing.basin.BasinBlockEntity;
import com.simibubi.create.content.processing.basin.BasinRenderer;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

import org.joml.Quaternionf;

/**
 * <b>把插在电解池上的电极画出来</b> —— 阳极 / 阴极各一块，随方块朝向转。
 *
 * <h2>🔴 第零判据：与液体渲染【合体】（一个 BE 类型只能挂一个渲染器）</h2>
 * MC 里一个 {@code BlockEntityType} 只认一个 {@code BlockEntityRenderer} ⇒ 电解池的
 * 「盆内液体 + 盆内物品」与「电极」必须由一个渲染器一起画。
 * <p>做法：本类 <b>{@code extends }{@link PoolFluidRenderer}</b>（后者 extends
 * {@link BasinRenderer}），{@link #renderSafe} 里
 * <b>先 {@code super.renderSafe(...)}</b>（画出盆内液面与物品），再画电极。
 * 液面读的是 {@code BasinBlockEntity.getBehaviour(INPUT/OUTPUT)}，而池子 BE 的
 * behaviours 表在构造期已被换成重建后的 4000 mB 罐
 * （见 {@code ChemicalReactionPoolBlockEntity}）⇒ 水画得出来；且
 * {@link PoolFluidRenderer} 已把液面映射的分母换成
 * {@code ChemicalReactionPoolBlockEntity.INPUT_CAPACITY} ⇒ 灌满 4000 才画满。
 * <p>🔸 继承链同时拿到 Create 的 {@code getViewDistance()}；
 * 本类只<b>追加</b>一条更宽松的 {@link #getRenderBoundingBox}（基类返回 {@code null}，
 * 没有别的行为会被覆盖掉），保证长在 y&gt;1.0 的电极不被视锥剔除。
 *
 * <h2>🔴 第一判据：本渲染器【不认物品】</h2>
 * 本类<b>没有任何</b> {@code stack.is(...)} / 物品 id / 白名单 —— 它只做一件事：
 * <b>读槽里那一叠 {@link ItemStack}，然后让原版的 {@code ItemRenderer} 把它画出来</b>。
 * 于是以后往槽里放<b>任何</b>新电极物品（铜 / 铅 / 石墨 / 铂…），
 * 只要它能被插进槽，就<b>自动显示</b>，本文件一个字都不用改。
 *
 * <h2>🔴 第二判据：位置与命中盒【同一份来源】</h2>
 * 命中盒在 {@code ElectrolysisCellBlock#getShape}，阳极判定在
 * {@code PoolGeometry#sideAt}，本渲染器在 {@link PoolGeometry#centerPx} /
 * {@link PoolGeometry#yawDegrees} —— <b>三处都读同一个纯类里的同一份 authored 坐标</b>。
 * 本类再按 {@link #MARGIN} 缩放（<b>1.0 = 不缩</b>，画出来 = 判定盒本身）
 * ⇒ 画出来的电极<b>既落在他能命中的那个盒子里、也铺满它</b>
 * （方案 ② 才成立），且方块转 90° 时三者一起转、不会错位。
 *
 * <h2>🔴 第三判据：空槽什么都不画</h2>
 * 槽里没东西 ⇒ {@link ItemStack#isEmpty()} ⇒ 直接返回，不留占位、不留残影。
 *
 * <h2>🔴 专服安全</h2>
 * 本类 import 了 {@code net.minecraft.client.*} ⇒ 只许被 {@code Dist.CLIENT} 的
 * {@link ClientSetup} 引用。NeoForge 先扫注解再决定加载哪些类 ⇒ 专服上本类不会被加载。
 *
 * <h2>摆放几何（从模型读来的）</h2>
 * S1 模型里电极硬件是绝缘子 + 母排 + 端子，全在方块顶面之上（y 16..19.82px）。
 * 能画电极的那段空间就是 {@link PoolGeometry} 里那两块盒子。
 * ⇒ 电极被画成一块<b>薄板</b>：法线朝外向（阳/阴各朝一侧），沿母排铺开。
 * 平面的物品（如 {@code item/generated} 的铜阳极板）只有一面 ⇒ 正反各画一遍；
 * 立体的物品（方块电极）四面都能看 ⇒ 只画一遍，避免两份几何叠在一起 Z-fighting。
 *
 * @see ClientSetup 唯一的挂载点
 * @see PoolGeometry 三处几何的唯一真相
 * @see PoolFluidRenderer 盆内液体/物品的绘制方（本类的父类；液面分母已改成 INPUT_CAPACITY）
 * @see BasinRenderer PoolFluidRenderer 的父类（Create 原版盆内渲染）
 */
public class ElectrolysisCellRenderer extends PoolFluidRenderer {

    /**
     * 画出来的电极四周留的缝（相对判定盒尺寸的比例）。
     * <p>🔴 <b>1.0 = 完全填满</b>（2026-10-03 用户报「判定范围和电极体积不一致」：
     * 之前留 5% 缝 ⇒ 画出来的板比判定盒小一圈，「看得见」与「点得中」差一点点）。
     * 现在板面 = {@link PoolGeometry#boxPx} 的 100% ⇒ <b>看得见的边界就是判定边界</b>。
     */
    private static final double MARGIN = 1.0;

    /** 🔴 渲染包围盒必须重写：默认是那一格 1×1×1 的立方体，而电极长在 y&gt;1.0 ⇒ 不重写会被视锥剔除。 */
    private static final double RENDER_BOX_INFLATE = 0.5;

    /**
     * 构造器：把 context 交给 {@link BasinRenderer}（它要用它拿流体/物品渲染所需的东西）。
     *
     * @param context 渲染器上下文
     */
    public ElectrolysisCellRenderer(BlockEntityRendererProvider.Context context) {
        super(context);
    }

    /**
     * 🔴 覆盖只<b>追加</b>，不覆盖基类行为：{@code BasinRenderer}/{@code SmartBlockEntityRenderer}
     * 都没有覆盖 {@code getRenderBoundingBox}（基类默认返回 {@code null}）⇒ 这里给一个
     * 「方块那一格 + 顶面之上那段电极」的轴对齐盒子即可，没有需要合并的基类盒。
     *
     * @param be 池子的方块实体
     * @return 覆盖「方块那一格 + 顶面之上那段电极」的轴对齐盒子
     */
    @Override
    public AABB getRenderBoundingBox(BasinBlockEntity be) {
        return new AABB(be.getBlockPos()).inflate(RENDER_BOX_INFLATE);
    }

    /**
     * <b>先液体后电极</b>：第一步 {@code super.renderSafe(...)} 交给 {@link BasinRenderer}
     * 画盆内液体与物品；第二步再把两极画出来（空槽什么都不画）。
     *
     * <p>🔴 参数类型必须是 {@link BasinBlockEntity}（基类 {@code renderSafe} 的口径）。
     * 若不是电解池 BE（理论上不会，本渲染器只挂在电解池类型上）就只画液体、不画电极。
     *
     * @param be            池子的方块实体（本类挂电解池 ⇒ 实际是 {@link ElectrolysisCellBlockEntity}）
     * @param partialTick   这一帧的插值比例（电极是静态摆件，不用）
     * @param pose          位姿栈
     * @param buffer        顶点缓冲
     * @param packedLight   光照
     * @param packedOverlay 叠加层
     */
    @Override
    protected void renderSafe(BasinBlockEntity be, float partialTick, PoseStack pose,
                              MultiBufferSource buffer, int packedLight, int packedOverlay) {
        // ① 🔴 先判「方块还在不在」。BE 比方块活得久是常态（挖掉那一帧 / 存档里 BE 与方块
        //    不一致）⇒ 这时关卡里那一格已经是 {@code minecraft:air}：它既不该被画成
        //    漂浮的液面，也读不到 {@code FACING}（2026-10-03 实测崩溃：
        //    {@code crash-2026-10-03_15.39.20-client.txt}）⇒ 整帧什么都不画。
        if (!(be instanceof ElectrolysisCellBlockEntity cell)) {
            // 理论上不会（本渲染器只挂电解池类型）⇒ 与改动前一致：只画液体、不画电极。
            super.renderSafe(be, partialTick, pose, buffer, packedLight, packedOverlay);
            return;
        }
        Level level = cell.getLevel();
        // 🔴 朝向必须与命中盒 / 阳极判定【同源】：那两处拿到的是 {@code getShape/useItemOn}
        // 被 MC 传进来的 state = 【关卡里的真状态】；这里若读 {@code cell.getBlockState()}
        // 读到的却是 {@code BlockEntity} 的【缓存字段】（{@code javap} 核过：
        // {@code BlockEntity#getBlockState()} 直接返回 private 字段 {@code blockState}，
        // 它与关卡状态是两个来源、可能差一拍）⇒ 会出现「看得见的电极」与「点得中的电极」错开。
        // ⇒ 兜底：关卡拿不到（某些渲染路径 level 可能为 null）才退回 BE 缓存，绝不 NPE。
        BlockState state = level != null
                ? level.getBlockState(cell.getBlockPos())
                : cell.getBlockState();
        // 🔴 BE 活得比方块久（第 ① 条那条路）⇒ 方块已经不是电解池，别画。
        if (!(state.getBlock() instanceof ElectrolysisCellBlock)) {
            return;
        }

        // ② 盆内液体 + 盆内物品（Create 那套坐标，全在方块格内）。
        super.renderSafe(be, partialTick, pose, buffer, packedLight, packedOverlay);

        // ③ 电极（长在 y>1.0 的池口之上，与液体不抢同一块空间）。空槽什么都不画。
        //    走到这里 state 必是电解池 ⇒ facingIndex 拿到的是带 FACING 的真状态。
        int facing = ElectrolysisCellBlock.facingIndex(state);
        // 🔴 只读槽里的 ItemStack，然后把它画出来 —— 没有任何「是哪件物品」的判断。
        drawElectrode(cell.getAnodeStack(), facing, true,
                pose, buffer, packedLight, packedOverlay, level);
        drawElectrode(cell.getCathodeStack(), facing, false,
                pose, buffer, packedLight, packedOverlay, level);
    }

    /**
     * <b>把一叠物品画成那一极的电极板</b>。
     *
     * <p>🔴 本方法只问「空不空」和「模型平不平」两件事，<b>不问「是哪件物品」</b>。
     * 位置 / 朝向 / 尺寸全部从 {@link PoolGeometry} 读，与命中盒同源。
     *
     * @param stack         槽里那一叠（空 ⇒ 什么都不做）
     * @param facing        水平朝向下标
     * @param anode         true = 阳极
     * @param pose          位姿栈
     * @param buffer        顶点缓冲
     * @param packedLight   光照
     * @param packedOverlay 叠加层
     * @param level         世界（给 {@code ItemRenderer} 查模型用）
     */
    private static void drawElectrode(ItemStack stack, int facing, boolean anode,
                                      PoseStack pose, MultiBufferSource buffer,
                                      int packedLight, int packedOverlay, Level level) {
        if (stack.isEmpty()) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        BakedModel model = mc.getItemRenderer().getModel(stack, level, null, 0);
        // 平面模型（item/generated 那种）只有一面 ⇒ 正反各画一遍才两面都看得见；
        // 立体模型四面可见 ⇒ 只画一遍（画两遍会两份几何重叠、Z-fighting）。
        boolean flat = !model.isGui3d();
        float yaw = PoolGeometry.yawDegrees(facing, anode);
        renderPlate(stack, facing, anode, yaw, pose, buffer, packedLight, packedOverlay, level);
        if (flat) {
            renderPlate(stack, facing, anode, yaw + 180.0F,
                    pose, buffer, packedLight, packedOverlay, level);
        }
    }

    /**
     * 画一遍板面：平移到板面中心（{@link PoolGeometry#centerPx}）、绕 Y 转到面朝方向
     * （{@link PoolGeometry#yawDegrees}）、按 {@link PoolGeometry#plateSizePx} 缩放。
     *
     * <p>缩放把物品模型的单位立方体映射成那一极的板面：
     * 局部 X（模型宽）→ 沿母排长度、局部 Y（模型高）→ 世界高、局部 Z（模型厚）→ 法线方向。
     */
    private static void renderPlate(ItemStack stack, int facing, boolean anode, float yawDegrees,
                                    PoseStack pose, MultiBufferSource buffer,
                                    int packedLight, int packedOverlay, Level level) {
        double[] c = PoolGeometry.centerPx(facing, anode);
        double[] s = PoolGeometry.plateSizePx();
        double px = PoolGeometry.PX;
        pose.pushPose();
        pose.translate(c[0] * px, c[1] * px, c[2] * px);
        pose.mulPose(new Quaternionf().rotationY(yawDegrees * ((float) Math.PI / 180.0F)));
        pose.scale((float) (s[0] * MARGIN * px), (float) (s[1] * MARGIN * px), (float) (s[2] * MARGIN * px));
        // ItemDisplayContext.NONE：不加任何展示变换，模型就以其单位立方体居中在原点
        // （ItemRenderer 内部固定 translate(-0.5) 把 [0,1] 挪到 [-0.5,0.5]）。
        Minecraft.getInstance().getItemRenderer().renderStatic(
                stack, ItemDisplayContext.NONE, packedLight, packedOverlay,
                pose, buffer, level, 0);
        pose.popPose();
    }
}
