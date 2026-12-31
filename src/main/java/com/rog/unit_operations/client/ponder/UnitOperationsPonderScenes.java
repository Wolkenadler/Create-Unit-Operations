/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.ponder;

import com.rog.unit_operations.blockentity.ElectrolysisCellBlockEntity;
import com.rog.unit_operations.bootstrap.ModItems;
import com.rog.unit_operations.bootstrap.ModPoolItems;

import net.createmod.catnip.math.Pointing;
import net.createmod.ponder.api.PonderPalette;
import net.createmod.ponder.api.registration.PonderSceneRegistrationHelper;
import net.createmod.ponder.api.scene.SceneBuilder;
import net.createmod.ponder.api.scene.SceneBuildingUtil;
import net.createmod.ponder.api.scene.Selection;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;

/**
 * <b>本模组的「思索（Ponder）」场景登记表 + 场景本体</b>。
 *
 * <h2>以后加场景只动这一个文件</h2>
 * 每台机器写一个 {@code public static void xxx(SceneBuilder, SceneBuildingUtil)}，
 * 再在 {@link #register} 里加一行 {@code helper.addStoryBoard(...)} 即可
 * （光刻机 / 化学反应池 / 机床 / 车床… 都照这个形状）。
 * <b>框架（插件、入口、示意结构的落点）不随场景数量变化。</b>
 *
 * <h2>🔴 场景要三样东西，缺一不可</h2>
 * <ol>
 *   <li><b>Java storyboard</b> —— 本文件里的 {@code electrolysisPool(...)}；</li>
 *   <li><b>示意结构</b> {@code assets/unit_operations/ponder/electrolysis_pool.nbt}
 *       —— {@code StructureTemplate} 格式（gzip 过的 NBT）。
 *       ponder 的 {@code PonderSceneRegistry.compile()} 会去读
 *       {@code <ns>:ponder/<name>.nbt}；<b>读不到不会崩</b>，只会记一条
 *       {@code "Ponder schematic missing"} 并把基座当成空世界 ⇒ 什么也演示不了；</li>
 *   <li><b>文本</b> —— 键是 {@code unit_operations.ponder.<标题名>.header}
 *       与 {@code .text_1 .. .text_N}（见 {@code lang/zh_cn.json}）。
 *       <b>键缺失不会崩</b>，会回落到 Java 里写的默认英文。</li>
 * </ol>
 *
 * <h2>🔴 各步骤的数值与物品身份，单一真值点</h2>
 * 文本里出现的「3 电解铜 / 1 残极 / 1 阳极泥 / 5 秒 / 250 mB / 64 FE/t / 4000 mB」
 * 全部来自 {@code ElectrolysisBalance} 与 {@code ChemicalReactionPoolBlockEntity}
 * —— 本文件把它们<b>写成了文字</b>，所以数值一改、这里的文案要跟着改。
 * 这是文案与实现的<b>已知耦合点</b>（离线只能靠第 25 组的数据断言盯住键与文件，
 * 盯不住「文案里的数字」），如实记。
 *
 * @see UnitOperationsPonderPlugin 唯一的注册入口
 */
public final class UnitOperationsPonderScenes {

    private UnitOperationsPonderScenes() {
    }

    /** 场景主键：同时是标题名（{@code unit_operations.ponder.<它>.header}）与示意结构名。 */
    private static final String SCENE = "electrolysis_pool";

    /** 示意结构里电解池那一格（与 {@code ponder/electrolysis_pool.nbt} 里 pool 的坐标一致）。 */
    private static final int POOL_X = 2;
    private static final int POOL_Y = 1;
    private static final int POOL_Z = 2;
    private static final BlockPos POOL = new BlockPos(POOL_X, POOL_Y, POOL_Z);

    /**
     * 阳极端子在世界里的指向点。
     * <p>author 模型里阳极在<b>西</b>排（局部 x 0.05..1.95px），硬件底在 y=16px ⇒
     * 世界坐标 ≈ (x+0.10, y+1.10, z+0.5)。阴极对称（东排，≈ x+0.90）。
     * <p>⚠️ 这里是<b>示意</b>坐标（只是文字指向用），不参与任何判定；
     * 真正的判定与命中盒在 {@code PoolGeometry}。
     */
    private static final Vec3 ANODE_TIP = new Vec3(POOL_X + 0.10, POOL_Y + 1.10, POOL_Z + 0.5);
    private static final Vec3 CATHODE_TIP = new Vec3(POOL_X + 0.90, POOL_Y + 1.10, POOL_Z + 0.5);

    /**
     * 把本模组的场景登记进 ponder 的注册表。
     *
     * @param helper 注册入口（命名空间已由 {@code UnitOperationsPonderPlugin#getModId} 定为
     *               {@code unit_operations}）
     */
    public static void register(PonderSceneRegistrationHelper<ResourceLocation> helper) {
        // 组件 = 第四代电解池终端物品本身（2026-12-26：旧 electrolysis_pool 已退役、不进创造栏）；
        // 示意结构名 = SCENE ⇒ 读 assets/unit_operations/ponder/electrolysis_pool.nbt
        // （示意结构里的方块也已同步为新终端 electrolysis_pool_terminal）。
        ResourceLocation pool = ResourceLocation.fromNamespaceAndPath(
                "unit_operations", "electrolysis_pool_terminal");
        helper.addStoryBoard(pool, SCENE, UnitOperationsPonderScenes::electrolysisPool);
    }

    /**
     * <b>电解池 —— 怎么让它干活</b>。
     *
     * <p>六拍：放下 → 插阳极 → 插阴极 → 灌电解液 → 接电（Push）→ 出料。
     * 电极端子的插入用 {@code modifyBlockEntityNBT} 直接把物品写进 BE，
     * 渲染器便会把电极画出来（它只读槽里的 {@code ItemStack}、不认具体物品）。
     *
     * @param scene 场景构建器
     * @param util  选择/坐标工具
     */
    public static void electrolysisPool(SceneBuilder scene, SceneBuildingUtil util) {
        scene.title(SCENE, "Electrolysis Pool");

        Selection pool = util.select().position(POOL);

        // ① 放下电解池（示意结构里已摆好；底层地板做一次入场动画）
        scene.world().showSection(util.select().layer(0), Direction.UP);
        scene.idle(10);
        scene.overlay().showOutline(PonderPalette.GREEN, "pool", pool, 80);
        scene.overlay().showText(80)
                .text("Electrolysis Pool: red lamp marks the anode side — place it facing you")
                .pointAt(util.vector().centerOf(POOL))
                .placeNearTarget();
        scene.idle(90);

        // ② 阳极：铜阳极板（消耗品）
        scene.overlay().showOutline(PonderPalette.RED, "anode", pool, 80);
        scene.overlay().showText(80)
                .text("Anode: aim at the WEST terminal row, right-click with Copper Anode Plates (they get consumed)")
                .pointAt(ANODE_TIP)
                .placeNearTarget();
        scene.idle(10);
        scene.world().modifyBlockEntityNBT(pool, ElectrolysisCellBlockEntity.class, tag -> {
            tag.put(ElectrolysisCellBlockEntity.NBT_ANODE,
                    new ItemStack(ModPoolItems.COPPER_ANODE.get(), 16)
                            .saveOptional(scene.world().getHolderLookupProvider()));
        }, true);
        scene.idle(70);

        // ③ 阴极：铜种板 / 石墨电极（只作条件、永不消耗）
        scene.overlay().showOutline(PonderPalette.BLUE, "cathode", pool, 80);
        scene.overlay().showText(80)
                .text("Cathode: WEST row is anode, EAST row is cathode — insert Copper Starter Plates or Graphite Electrodes (never consumed)")
                .pointAt(CATHODE_TIP)
                .placeNearTarget();
        scene.idle(10);
        scene.world().modifyBlockEntityNBT(pool, ElectrolysisCellBlockEntity.class, tag -> {
            tag.put(ElectrolysisCellBlockEntity.NBT_CATHODE,
                    new ItemStack(ModPoolItems.COPPER_CATHODE.get(), 16)
                            .saveOptional(scene.world().getHolderLookupProvider()));
        }, true);
        scene.idle(70);

        // ④ 灌电解液：硫酸铜溶液桶（4000 mB = 4 桶）
        scene.overlay().showText(80)
                .text("Electrolyte: right-click the pool body with Copper Sulfate Solution Buckets (holds 4 buckets = 4000 mB)")
                .pointAt(util.vector().topOf(POOL))
                .placeNearTarget();
        scene.overlay().showControls(util.vector().blockSurface(POOL, Direction.UP), Pointing.DOWN, 80)
                .rightClick()
                .withItem(new ItemStack(ModItems.COPPER_SULFATE_BUCKET.get()));
        scene.idle(90);

        // ⑤ 接电：只有四个水平池壁能接；连接器必须 Push
        scene.overlay().showOutline(PonderPalette.BLUE, "power", pool, 80);
        scene.overlay().showText(90)
                .text("Power: only the FOUR HORIZONTAL pool walls accept a connector — and it MUST be in Push mode")
                .pointAt(util.vector().topOf(POOL))
                .placeNearTarget();
        scene.idle(10);
        scene.world().modifyBlockEntityNBT(pool, ElectrolysisCellBlockEntity.class, tag -> {
            tag.putInt(ElectrolysisCellBlockEntity.NBT_ENERGY, ElectrolysisCellBlockEntity.ENERGY_CAPACITY);
        }, true);
        scene.idle(80);

        // ⑥ 出料：约 5 秒一轮
        scene.overlay().showText(90)
                .text("About 5 seconds per cycle: 3 Electrolytic Copper + 1 Spent Anode + 1 Anode Slime")
                .pointAt(util.vector().topOf(POOL))
                .placeNearTarget();
        scene.idle(10);
        // 演示用数量：与 electrolytic_copper.json 的 products.*.count 一致（3 / 1 / 1）。
        // 思索场景没有 RecipeManager 可查，这里只是画面演示，与上方文字逐字同数。
        scene.world().createItemEntity(util.vector().topOf(POOL), util.vector().of(0.0D, 0.30D, 0.0D),
                new ItemStack(ModPoolItems.ELECTROLYTIC_COPPER.get(), 3));
        scene.world().createItemEntity(util.vector().of(POOL_X + 0.3D, POOL_Y + 1.0D, POOL_Z + 0.7D),
                util.vector().of(0.10D, 0.30D, 0.0D), new ItemStack(ModPoolItems.SPENT_ANODE.get(), 1));
        scene.world().createItemEntity(util.vector().of(POOL_X + 0.7D, POOL_Y + 1.0D, POOL_Z + 0.7D),
                util.vector().of(-0.10D, 0.30D, 0.0D), new ItemStack(ModPoolItems.ANODE_SLIME.get(), 1));
        scene.effects().indicateSuccess(POOL);
        scene.idle(70);

        scene.markAsFinished();
    }
}
