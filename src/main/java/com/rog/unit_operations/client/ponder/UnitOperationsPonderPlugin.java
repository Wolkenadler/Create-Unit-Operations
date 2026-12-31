/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.ponder;

import com.rog.unit_operations.UnitOperations;

import net.createmod.ponder.api.registration.PonderPlugin;
import net.createmod.ponder.api.registration.PonderSceneRegistrationHelper;
import net.minecraft.resources.ResourceLocation;

/**
 * <b>本模组交给 Create「思索（Ponder）」的插件入口</b>。
 *
 * <h2>🔴 第三方 mod 到底能不能注册思索场景 —— 能，就是靠这个接口</h2>
 * {@code javap} 核过 ponder 库（{@code libs/ponder-neoforge-1.0.82+mc1.21.1.jar}，
 * 它是 Create 自带的内嵌前置、已在 {@code build.gradle} 里 {@code compileOnly}）：
 * <ul>
 *   <li>{@code net.createmod.ponder.api.registration.PonderPlugin} 是 <b>public interface</b>，
 *       只有 {@link #getModId()} 是抽象方法，{@code registerScenes}/{@code registerTags}/... 全是
 *       {@code default} ⇒ 第三方只实现一个方法就能注册；</li>
 *   <li>注册入口是 {@code net.createmod.ponder.foundation.PonderIndex.addPlugin(PonderPlugin)} ——
 *       <b>public static</b>，任何 mod 都能调。</li>
 * </ul>
 * 🔴 <b>Create 自己就是这么干的</b>（从 create jar 反编译到的原文）：
 * <pre>
 *   // com.simibubi.create.CreateClient#clientInit(FMLClientSetupEvent)
 *   PonderIndex.addPlugin(new CreatePonderPlugin());
 * </pre>
 * <b>本类逐字照抄这条姿态</b> —— 不新增任何依赖、不改 {@code build.gradle}、
 * 不需要额外的注册文件（场景全在 Java 里登记，见 {@link UnitOperationsPonderScenes}）。
 *
 * <h2>🔴 注册时点：必须早于 ponder 自己的 registerAll()</h2>
 * ponder 在 {@code PonderClient.init()}（它自己的 {@code FMLClientSetupEvent} 监听）里先
 * {@code addPlugin(BasePonderPlugin)}，再在 {@code FMLLoadCompleteEvent} →
 * {@code PonderClient.modLoadCompleted()} → {@code PonderIndex.registerAll()} 里统一登记。
 * ⇒ 我们在 {@code FMLClientSetupEvent} 里 addPlugin（见 {@code ClientSetup.onClientSetup}）
 * 一定赶在 registerAll() 之前。
 *
 * <h2>🔴 为什么本类住在 {@code client/} 下</h2>
 * 思索是纯客户端的东西（{@code PonderIndex} 的编译期依赖里带
 * {@code net.minecraft.client.*}，例如 {@code Minecraft.getInstance()}）。
 * 万一专服加载到它，解析就会炸。所以本类只被
 * {@code @EventBusSubscriber(value = Dist.CLIENT)} 的 {@code ClientSetup} 引用
 * —— 与本工程「客户端代码只许被 ClientSetup 引用」的硬纪律一致。
 *
 * @see UnitOperationsPonderScenes 场景本体（电解池）
 */
public final class UnitOperationsPonderPlugin implements PonderPlugin {

    /**
     * @return 本模组的命名空间 —— ponder 用它作为场景注册表的命名空间
     *         （决定 {@code assets/<ns>/ponder/<name>.nbt} 里的 {@code <ns>}）。
     */
    @Override
    public String getModId() {
        return UnitOperations.MODID;
    }

    /**
     * 登记本模组的思索场景。
     *
     * <p>本模组<b>只覆盖这一个方法</b>：标签（{@code registerTags}）、共享文本、
     * 索引排除全部走接口默认实现（空）。将来加光刻机/两台池子/机床的场景，
     * 只需在 {@link UnitOperationsPonderScenes#register} 里继续加 storyboard。
     *
     * @param helper ponder 交给我们往注册表里塞场景的入口
     */
    @Override
    public void registerScenes(PonderSceneRegistrationHelper<ResourceLocation> helper) {
        UnitOperationsPonderScenes.register(helper);
    }
}
