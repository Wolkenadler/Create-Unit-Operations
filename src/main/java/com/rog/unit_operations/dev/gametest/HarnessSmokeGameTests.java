/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.dev.gametest;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.bootstrap.ModMachinePorts;
import com.rog.unit_operations.multiblock.MachineSpecs;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Vec3i;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

import java.util.Optional;

/**
 * <b>GameTest 骨架冒烟</b>：只证明无头 GameTestServer、空模板加载、真实能力查询与
 * {@code runAfterDelay} 异步回调这条链路是通的；不摆任何机器。
 *
 * <p>判据（全过才 {@code succeed}）：
 * <ul>
 *   <li>{@code unit_operations:smoke_arena} 模板能从结构管理器读到，尺寸 16×8×16；</li>
 *   <li>{@code MachineSpecs.ALL} = 50 台（与第一阶段真值一致）；</li>
 *   <li>在模板里放一个 {@code item_input_port}，六个方向的
 *       {@code level.getCapability(Capabilities.ItemHandler.BLOCK, ...)} 全为 null
 *       （没有控制器时能力不接通）；</li>
 *   <li>排一个 3 tick 后的回调确实被 GameTestServer 执行。</li>
 * </ul>
 */
@GameTestHolder(UnitOperations.MODID)
@PrefixGameTestTemplate(false)
public final class HarnessSmokeGameTests {

    private HarnessSmokeGameTests() {
    }

    @GameTest(template = "smoke_arena", timeoutTicks = 200)
    public static void harness_smoke(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Optional<StructureTemplate> template = level.getStructureManager()
                .get(ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "smoke_arena"));
        if (template.isEmpty()) {
            helper.fail("smoke_arena template was not loaded by the structure manager");
            return;
        }
        Vec3i size = template.get().getSize();
        if (!size.equals(new Vec3i(16, 8, 16))) {
            helper.fail("smoke_arena size mismatch: expected 16x8x16 but was " + size.toShortString());
            return;
        }
        if (MachineSpecs.ALL.size() != 50) {
            helper.fail("MachineSpecs.ALL size expected 50 but was " + MachineSpecs.ALL.size());
            return;
        }

        BlockPos rel = new BlockPos(2, 1, 2);
        BlockPos abs = helper.absolutePos(rel);
        BlockState portState = ModMachinePorts.ITEM_IN_BLOCK.get().defaultBlockState();
        level.setBlockAndUpdate(abs, portState);
        if (!level.getBlockState(abs).is(ModMachinePorts.ITEM_IN_BLOCK.get())) {
            helper.fail("placed port block did not stick at " + abs.toShortString());
            return;
        }
        for (Direction side : Direction.values()) {
            if (level.getCapability(Capabilities.ItemHandler.BLOCK, abs, side) != null) {
                helper.fail("unconnected port exposed an item handler on side " + side);
                return;
            }
        }

        helper.runAfterDelay(3, () -> {
            if (!level.getBlockState(abs).is(ModMachinePorts.ITEM_IN_BLOCK.get())) {
                helper.fail("port block disappeared before delayed callback");
                return;
            }
            level.setBlockAndUpdate(abs, Blocks.AIR.defaultBlockState());
            UnitOperations.LOGGER.info(
                    "GAMETEST_SMOKE PASS template=unit_operations:smoke_arena size=16x8x16 specs=50 "
                            + "unconnectedPortCapability=null delayedTicks=3");
            helper.succeed();
        });
    }
}
