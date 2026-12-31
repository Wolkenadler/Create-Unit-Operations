/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.dev.gametest;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.BatteryBlock;
import com.rog.unit_operations.block.PowerConnectorBlock;
import com.rog.unit_operations.block.PowerConnectorTier;
import com.rog.unit_operations.block.SolarPvPlantConsoleBlock;
import com.rog.unit_operations.blockentity.BatteryBlockEntity;
import com.rog.unit_operations.blockentity.PowerConnectorBlockEntity;
import com.rog.unit_operations.blockentity.SolarPvPlantBlockEntity;
import com.rog.unit_operations.bootstrap.ModBattery;
import com.rog.unit_operations.bootstrap.ModPowerConnectors;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.SolarPvPlantSpec;
import com.rog.unit_operations.research.PowerConnectorLinks;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

/**
 * 诊断用 GameTest：太阳能光伏电站 → HV 连接器 → 储能电池 的充电链路实测。
 * <p>dev-only（{@code dev/**} 不进 jar）；使用隔离的 gametest gameDir。
 */
@GameTestHolder(UnitOperations.MODID)
@PrefixGameTestTemplate(false)
public final class PowerConnectorGameTests {

    private PowerConnectorGameTests() {
    }

    private static final Direction[] HORIZONTALS = {
            Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST
    };

    @GameTest(template = "item_port_arena", timeoutTicks = 600)
    public static void solar_to_battery_charge(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        level.setDayTime(6000L);

        MachineSpec spec = SolarPvPlantSpec.SPEC;
        int machineFacing = MachineSpec.SOUTH;
        BlockPos controllerRel = new BlockPos(8, 4, 8);
        BlockPos controllerAbs = helper.absolutePos(controllerRel);
        int[] feOff = spec.worldOffset(spec.cellIndex(8, 0, 6), machineFacing);
        BlockPos fePortAbs = controllerAbs.offset(feOff[0], feOff[1], feOff[2]);

        try {
            // 放控制器（朝南），再放其余结构格（与 spec authored 朝向一致：steps=0）。
            for (int c = 0; c < spec.cellCount(); c++) {
                if (spec.isAir(c) || spec.isIgnored(c)) {
                    continue;
                }
                String id = spec.expectedId(c);
                if (MachineSpec.AIR_ID.equals(id)) {
                    continue;
                }
                ResourceLocation loc = ResourceLocation.tryParse(id);
                Block block = loc == null ? null : BuiltInRegistries.BLOCK.getOptional(loc).orElse(null);
                if (block == null) {
                    throw new IllegalStateException("unknown block " + id + " at cell " + c);
                }
                int[] off = spec.worldOffset(c, machineFacing);
                BlockPos abs = controllerAbs.offset(off[0], off[1], off[2]);
                BlockState state = block.defaultBlockState();
                int authored = spec.authoredFacing(c);
                if (authored != MachineSpec.NO_FACING) {
                    Direction dir = HORIZONTALS[spec.rotateFacing(authored, machineFacing)];
                    if (state.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) {
                        state = state.setValue(BlockStateProperties.HORIZONTAL_FACING, dir);
                    }
                }
                level.setBlockAndUpdate(abs, state);
            }
            if (level.getBlockEntity(controllerAbs) instanceof SolarPvPlantBlockEntity solar) {
                solar.scheduleStructureValidation();
            }
            // GameTest 脚手架在场地顶部放了一层 barrier（y≈-35）；生产世界没有这层。
            // 遮挡检测扫到世界顶，先把板层上方 64 格、9×7 列内的非空气清掉，模拟露天环境。
            // 坐标：控制器在 authored (0,0,6)，板层 cells 在 authored x 0..8 / z 0..6，
            // 故相对控制器为 dx 0..8、dz -6..0（控制器在 z=6 一侧）。
            int panelWorldY = controllerAbs.getY() + 4;
            int clearTop = Math.min(level.getMaxBuildHeight(), panelWorldY + 64);
            for (int y = panelWorldY + 1; y < clearTop; y++) {
                for (int dx = 0; dx < 9; dx++) {
                    for (int dz = -6; dz <= 0; dz++) {
                        BlockPos p = new BlockPos(controllerAbs.getX() + dx, y, controllerAbs.getZ() + dz);
                        if (!level.getBlockState(p).isAir()) {
                            level.setBlockAndUpdate(p, Blocks.AIR.defaultBlockState());
                        }
                    }
                }
            }
        } catch (Throwable t) {
            helper.fail("place solar failed: " + t);
            return;
        }

        helper.runAfterDelay(2, () -> pollSolar(helper, level, controllerAbs, fePortAbs, 0));
    }

    private static void pollSolar(GameTestHelper helper, ServerLevel level, BlockPos controllerAbs,
                                  BlockPos fePortAbs, int step) {
        try {
            SolarPvPlantBlockEntity solar = level.getBlockEntity(controllerAbs)
                    instanceof SolarPvPlantBlockEntity s ? s : null;
            int solarStored = solar == null ? -1 : solar.generatorEnergy().stored();
            boolean formed = solar != null && solar.isStructureFormed();
            int mismatch = solar == null ? -1 : solar.structureMismatchCount();
            int cooldown = -1;
            boolean cachedOccluded = false;
            try {
                java.lang.reflect.Field fc = SolarPvPlantBlockEntity.class.getDeclaredField("occlusionCooldown");
                fc.setAccessible(true);
                cooldown = solar == null ? -1 : fc.getInt(solar);
                java.lang.reflect.Field fo = SolarPvPlantBlockEntity.class.getDeclaredField("cachedOccluded");
                fo.setAccessible(true);
                cachedOccluded = solar != null && fo.getBoolean(solar);
            } catch (Throwable ignored) {
            }
            UnitOperations.LOGGER.info("GAMETEST_POWER poll step={} gameTime={} dayTime={} formed={} mismatch={} "
                            + "stored={} status={} occluded={} cachedOccluded={} cooldown={}",
                    step, level.getGameTime(), level.getDayTime(), formed, mismatch, solarStored,
                    solar == null ? "null" : solar.status(), solar == null ? "?" : solar.occluded(),
                    cachedOccluded, cooldown);
            if (step < 12) {
                helper.runAfterDelay(5, () -> pollSolar(helper, level, controllerAbs, fePortAbs, step + 1));
                return;
            }
            IEnergyStorage feCap = level.getCapability(
                    Capabilities.EnergyStorage.BLOCK, fePortAbs, Direction.EAST);
            int feSim = -1;
            boolean feExtract = false;
            boolean feReceive = false;
            if (feCap != null) {
                feExtract = feCap.canExtract();
                feReceive = feCap.canReceive();
                feSim = feCap.extractEnergy(PowerConnectorTier.HV.rated(), true);
            }
            UnitOperations.LOGGER.info("GAMETEST_POWER solar formed={} mismatch={} stored={} status={} "
                            + "fePort={} feCapNull={} feCanExtract={} feCanReceive={} feSimExtract={}",
                    formed, mismatch, solarStored, solar == null ? "null" : solar.status(),
                    fePortAbs.toShortString(), feCap == null, feExtract, feReceive, feSim);
            if (solar == null || !formed || solarStored <= 0 || feCap == null) {
                helper.fail("solar/fe precondition failed: formed=" + formed + " mismatch=" + mismatch
                        + " stored=" + solarStored + " feCapNull=" + (feCap == null));
                return;
            }
            runChargePhase(helper, level, fePortAbs, controllerAbs);
        } catch (Throwable t) {
            helper.fail("phase1 failed: " + t);
        }
    }

    private static void runChargePhase(GameTestHelper helper, ServerLevel level, BlockPos fePortAbs,
                                       BlockPos controllerAbs) {
        Direction portFacing = level.getBlockState(fePortAbs).hasProperty(SolarPvPlantConsoleBlock.FACING)
                ? level.getBlockState(fePortAbs).getValue(BlockStateProperties.HORIZONTAL_FACING)
                : Direction.EAST;
        // 连接器 A：贴 FE 口朝外面（FACING = 点击面反向 = 朝宿主的方向）。
        BlockPos connA = fePortAbs.relative(portFacing);
        BlockState connAState = ModPowerConnectors.HV_CONNECTOR.get().defaultBlockState()
                .setValue(PowerConnectorBlock.FACING, portFacing.getOpposite());
        level.setBlockAndUpdate(connA, connAState);

        // 电池放在空地（远离机器），连接器 B 贴在电池顶面（FACING = DOWN）。
        BlockPos batteryPos = helper.absolutePos(new BlockPos(44, 4, 44));
        level.setBlockAndUpdate(batteryPos, ModBattery.LEAD_ACID_BATTERY.get().defaultBlockState());
        BlockPos connB = batteryPos.above();
        BlockState connBState = ModPowerConnectors.HV_CONNECTOR.get().defaultBlockState()
                .setValue(PowerConnectorBlock.FACING, Direction.DOWN);
        level.setBlockAndUpdate(connB, connBState);

        boolean linked = PowerConnectorLinks.get(level).addLink(connA, connB, PowerConnectorTier.HV);
        IEnergyStorage batCap = level.getCapability(
                Capabilities.EnergyStorage.BLOCK, batteryPos, Direction.UP);
        UnitOperations.LOGGER.info("GAMETEST_POWER place connA={} facing={} connB={} facing={} battery={} "
                        + "linked={} batCapNull={} batCanExtract={} batCanReceive={} batStored={} batCap={}",
                connA.toShortString(), connAState.getValue(PowerConnectorBlock.FACING),
                connB.toShortString(), connBState.getValue(PowerConnectorBlock.FACING),
                batteryPos.toShortString(), linked, batCap == null,
                batCap != null && batCap.canExtract(), batCap != null && batCap.canReceive(),
                batCap == null ? -1 : batCap.getEnergyStored(),
                batCap == null ? -1 : batCap.getMaxEnergyStored());

        helper.runAfterDelay(8, () -> {
            try {
                SolarPvPlantBlockEntity solar = level.getBlockEntity(controllerAbs)
                        instanceof SolarPvPlantBlockEntity s ? s : null;
                BatteryBlockEntity battery = level.getBlockEntity(batteryPos)
                        instanceof BatteryBlockEntity b ? b : null;
                PowerConnectorBlockEntity a = level.getBlockEntity(connA)
                        instanceof PowerConnectorBlockEntity c ? c : null;
                PowerConnectorBlockEntity b = level.getBlockEntity(connB)
                        instanceof PowerConnectorBlockEntity c ? c : null;
                long batStored = battery == null ? -1 : battery.stored();
                int solarStored = solar == null ? -1 : solar.generatorEnergy().stored();
                String aState = a == null ? "null" : a.lastState() + "/flow=" + a.lastFlow() + "/pull=" + a.lastPulled();
                String bState = b == null ? "null" : b.lastState() + "/flow=" + b.lastFlow() + "/pull=" + b.lastPulled();
                IEnergyStorage feCapNow = level.getCapability(
                        Capabilities.EnergyStorage.BLOCK, fePortAbs, portFacing);
                IEnergyStorage batCapNow = level.getCapability(
                        Capabilities.EnergyStorage.BLOCK, batteryPos, Direction.UP);
                UnitOperations.LOGGER.info("GAMETEST_POWER result batteryStored={} solarStored={} "
                                + "connA={} connB={} feCapNow={} feNow={} batCapNow={} batNow={}",
                        batStored, solarStored, aState, bState, feCapNow == null, 
                        feCapNow == null ? -1 : feCapNow.getEnergyStored(),
                        batCapNow == null, batCapNow == null ? -1 : batCapNow.getEnergyStored());
                if (batStored > 0) {
                    UnitOperations.LOGGER.info("GAMETEST_POWER PASS1 batteryStored={}", batStored);
                    // 第二阶段：电池非空（双向能力）时仍应作为受电方继续充电。
                    if (battery != null) {
                        battery.setStored(1000L);
                    }
                    helper.runAfterDelay(6, () -> {
                        try {
                            BatteryBlockEntity bat2 = level.getBlockEntity(batteryPos)
                                    instanceof BatteryBlockEntity bb ? bb : null;
                            long stored2 = bat2 == null ? -1 : bat2.stored();
                            PowerConnectorBlockEntity a2 = level.getBlockEntity(connA)
                                    instanceof PowerConnectorBlockEntity c ? c : null;
                            PowerConnectorBlockEntity b2 = level.getBlockEntity(connB)
                                    instanceof PowerConnectorBlockEntity c ? c : null;
                            UnitOperations.LOGGER.info("GAMETEST_POWER result2 batteryStored={} connA={} connB={}",
                                    stored2,
                                    a2 == null ? "null" : a2.lastState() + "/flow=" + a2.lastFlow()
                                            + "/pull=" + a2.lastPulled(),
                                    b2 == null ? "null" : b2.lastState() + "/flow=" + b2.lastFlow()
                                            + "/pull=" + b2.lastPulled());
                            if (stored2 > 1000L) {
                                UnitOperations.LOGGER.info("GAMETEST_POWER PASS2 batteryStored={}", stored2);
                                helper.succeed();
                            } else {
                                helper.fail("non-empty battery not charged: stored=" + stored2);
                            }
                        } catch (Throwable t) {
                            helper.fail("phase3 failed: " + t);
                        }
                    });
                } else {
                    helper.fail("battery not charged: stored=" + batStored + " solar=" + solarStored
                            + " connA=" + aState + " connB=" + bState);
                }
            } catch (Throwable t) {
                helper.fail("phase2 failed: " + t);
            }
        });
    }
}
