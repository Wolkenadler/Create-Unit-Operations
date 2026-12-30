/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasTankBlock;
import com.rog.unit_operations.blockentity.GasTankBlockEntity;
import com.rog.unit_operations.gas.GasHandlers;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>储气罐（{@code gas_tank}，2026-10-06 P6 起<b>自建</b>）这一支的注册器</b>
 * —— 方块 + BE 类型 + 方块物品，自包含的三个 {@link DeferredRegister}，
 * 不往 {@link ModGasBlocks} / {@link ModBlockEntities} 里塞
 * （同「一支一表、可整体摘掉」口径，照 {@link ModGasDrain} / {@link ModGasPump}）。
 *
 * <h2>🔴 注册顺序（三者不能反）</h2>
 * <ol>
 *   <li><b>方块</b>（BE 类型与方块物品都引用它）；</li>
 *   <li><b>BE 类型</b>（{@code Builder.of(..., GAS_TANK.get())}）；</li>
 *   <li><b>方块物品</b>（{@code registerItem} + 自建 {@link GasTankItem} —— 见
 *       {@link #GAS_TANK_ITEM}：「放一格自动铺满整层」已自建在物品类里，
 *       P6 起不再借 Create 的 {@code ConnectivityHandler} 找控制器）。</li>
 * </ol>
 * ⚠️ 反了会拿到 null（症状是「运行期方块不 tick」/「物品拿不到」）。
 *
 * <h2>🔴 为什么 BE 类型必须自建</h2>
 * 旧实现继承 Create 的 {@code FluidTankBlockEntity} 时，Create 的
 * {@code AllBlockEntityTypes.FLUID_TANK} 用 {@code .validBlocks(AllBlocks.FLUID_TANK)}
 * 白名单锁死（javap 现核）⇒ 子类方块塞不进去；P6 自建 BE 之后更是自己的类型。
 * 合并器按 {@code BE.getType()} 找同族 ⇒ 我们的罐只跟自己合并。
 *
 * <h2>🔴 能力必须为「我们的 BE 类型」登记（静默陷阱）</h2>
 * 2026-10-06（P6）自建 BE 之后，能交付能力的来源就是<b>我们自己</b>的 public 入口：
 * <pre>
 *   controller = be.getControllerBE();      // public（成员格顺指针找控制器）
 *   return controller.getTankInventory();   // public（控制器那本罐）
 * </pre>
 * 漏了登记的症状是静默的：相邻 {@code gas_pipe} / 分气池<b>就是不连、且不报错</b>。
 *
 * <h2>🔴 没有蒸汽锅炉这条支路（P6 之后是结构性的）</h2>
 * 旧实现继承 Create 时，父类 provider 在<b>蒸汽锅炉激活</b>下会改交
 * {@code boiler.createHandler()}；我们当时只能靠「恒定给 {@code tankInventory}」屏蔽掉它。
 * P6 自建 BE 之后<b>本类里根本没有锅炉这个概念</b>（没有 {@code BoilerData}、没有
 * {@code createHandler()}）⇒ 气体罐充当蒸汽锅炉这件事在<b>结构上</b>不存在。
 * <p>未合并 / 控制器解析不到时返回 {@code null} = 该面没有能力（管道不会在此长臂）。
 *
 * <h2>⚠️ 不挂渲染器 = 不画液面</h2>
 * Create {@code AllBlockEntityTypes.FLUID_TANK} 挂了 {@code FluidTankRenderer}，
 * 而那个渲染器<b>只画筒内液面（+ 锅炉表）</b>，不画外壳（javap 现核）。用户拍板
 * 「不画液面，玩家用护目镜看即可」⇒ 这里<b>刻意不</b> registerBlockEntityRenderer。
 * 外壳由 blockstate → 模型正常绘制；液面一格不画。
 */
public final class ModGasTank {

    private ModGasTank() {
    }

    /** 注册 id / 模型 / 资产文件名（逐字）—— 也用在 lang 与本类各条目上。 */
    public static final String TANK_ID = "gas_tank";

    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITY_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /** 储气罐方块（P6 起<b>自建</b>：原版 {@code Block} + {@code EntityBlock} + {@code IWrenchable}）。 */
    public static final DeferredBlock<GasTankBlock> GAS_TANK =
            BLOCKS.register(TANK_ID, () -> new GasTankBlock(ModGasBlocks.machineProperties()));

    /** 储气罐的方块实体类型（自建；见类 javadoc）。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<GasTankBlockEntity>> GAS_TANK_BE =
            BLOCK_ENTITY_TYPES.register(TANK_ID,
                    () -> BlockEntityType.Builder.of(GasTankBlockEntity::new, GAS_TANK.get()).build(null));

    /**
     * 储气罐的方块物品 —— <b>不是</b>原版 {@code BlockItem}，而是 {@link GasTankItem}。
     *
     * <p>🔴 2026-10-04 修：用户要的「<b>像机械动力原版的自动补全</b>」= Create 的
     * {@code FluidTankItem#tryMultiPlace}：点已合并罐的<b>顶/底面</b>放一格 ⇒
     * <b>自动把整个 width×width 的一层补齐</b>。我们原先用
     * {@code registerSimpleBlockItem}（= 原版 {@code BlockItem}）⇒ 只放一格、没有补全。
     * 换成 {@link GasTankItem} 即补上（逻辑见该类 javadoc）。
     */
    public static final DeferredItem<GasTankItem> GAS_TANK_ITEM =
            ITEMS.registerItem(TANK_ID, properties -> new GasTankItem(GAS_TANK.get(), properties));

    /**
     * 挂载三个注册器（顺序见类 javadoc）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        BLOCK_ENTITY_TYPES.register(bus);
        ITEMS.register(bus);
    }

    /**
     * 把储气罐的<b>气体能力</b>登记到<b>我们自己的 BE 类型</b>上。
     * <p>漏了这一行的症状是静默的：管道 / 分气池「就是不连」。
     * <p>🔴 <b>P2 起是 {@code GasHandlers.GAS_HANDLER}</b>（原来 {@code FluidHandler.BLOCK}
     * ⇒ Create 的管 / 泵也能接上气罐）。
     *
     * @param event 能力注册事件（mod 总线）
     */
    public static void registerCapabilities(RegisterCapabilitiesEvent event) {
        // 每一格都暴露同一个罐（含顶层）：非 controller 顺指针到 controller 的那本账
        // 由 getControllerBE() 完成；没有蒸汽锅炉这条支路（P6 自建后结构性不存在）。
        //
        // 🔴 2026-10-04 P2：能力对象换成我们自己的 GasHandlers.GAS_HANDLER。
        //    原来登记的是 Capabilities.FluidHandler.BLOCK —— 那是 Create 也看得见的全局
        //    能力（§六 第 3 条点名的缺口：管道隔离了、气罐没有）⇒ Create 的管 / 泵
        //    照样接上气罐。换成我们自己的能力之后这一条才真正关上。
        //    🔸 2026-10-06 P6：getTankInventory() 现在是我们自己 BE 的 public 方法
        //    （原来是 Create 父类的 public API）⇒ 用 GasHandlers.of(...) 包成我们自己的
        //    气体能力（同一本账，零拷贝）。
        event.registerBlockEntity(GasHandlers.GAS_HANDLER, GAS_TANK_BE.get(),
                (be, side) -> {
                    GasTankBlockEntity controller = be.getControllerBE();
                    // 复用 BE 已缓存的同一个能力对象（同一本账；每次查询不再 new View）。
                    return controller == null ? null : controller.getFluidCapability();
                });
    }
}
