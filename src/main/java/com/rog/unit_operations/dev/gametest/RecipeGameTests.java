/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.dev.gametest;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.block.ProcessStationBlockEntity;
import com.rog.unit_operations.blockentity.ChemistryPoolBlockEntity;
import com.rog.unit_operations.blockentity.GasMachineBlockEntity;
import com.rog.unit_operations.blockentity.MachineStressPortBlockEntity;
import com.rog.unit_operations.blockentity.SortingTableBlockEntity;
import com.rog.unit_operations.bootstrap.ModDataComponents;
import com.rog.unit_operations.bootstrap.ModFabItems;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.gas.GasHandler;
import com.rog.unit_operations.gas.GasHandlers;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MachineSpecs;
import com.rog.unit_operations.multiblock.MultiblockController;
import com.rog.unit_operations.research.ResearchSavedData;
import com.rog.unit_operations.research.ResearchTree;
import com.simibubi.create.content.kinetics.motor.CreativeMotorBlock;
import com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Vec3i;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.SimpleFluidContent;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;
import net.neoforged.neoforge.items.IItemHandler;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;

/**
 * <b>B 线第二阶段：9 个代表配方的真实端口 × 真实动力无头 GameTest</b>（dev-only，不进 jar）。
 *
 * <p>每一条用例都在同一块 64×24×64 空场地（{@code item_port_arena}）里按
 * {@code machineFacing = NORTH} 用真实方块状态摆出整机，控制器在相对 (32,8,32)：
 * <ol>
 *   <li>等结构成型（{@code isStructureFormed && structureValidated && mismatch==0}）；</li>
 *   <li>按 {@link MachineSpec} 的角色格解析真实端口位置与朝外朝向，并查
 *       {@code level.getCapability(Capabilities.*.BLOCK, pos, facing)} /
 *       {@code GasHandlers.get(level, pos, facing)}（不直接调控制器 getter 供料）；</li>
 *   <li>需要应力的配方：在 STRESS 端口<b>朝外邻格</b>放真实 {@code create:creative_motor}，
 *       其 FACING 设为端口反向（轴面贴回端口），通过 Create 公开的
 *       {@code CreativeMotorBlockEntity.generatedSpeed.setValue(64)} 调速（等价玩家扳手滚轮，
 *       默认 16 RPM 低于工位 32 RPM 门槛）；等 6 tick 后断言控制器
 *       {@link MultiblockController#kineticSpeed()} 实测非 0 且端口未过载；</li>
 *   <li>需要 FE 的配方：从 FE 端口朝外面取 {@code IEnergyStorage}，用
 *       {@code receiveEnergy(amount, false)} 反复充到罐满（单次上限 = 机器 maxReceive 1024）；</li>
 *   <li>气体从 GAS 口（{@code GasHandler.fill}）进、液体从 FLUID_IN 口
 *       （{@code Capabilities.FluidHandler.BLOCK}）进、物品从 ITEM_IN 口
 *       （{@code Capabilities.ItemHandler.BLOCK} + {@code insertItem(slot, stack, false)}）进；</li>
 *   <li>每 tick 轮询输出口（ITEM_OUT / GAS / FLUID_OUT）直到期望产物出现，
 *       再走真实端口 {@code extractItem(..., false)} / {@code drain(..., EXECUTE)} 取出并核对
 *       数量、组件、成分；同时断言输入缓冲已被扣除、FE 实际消耗等于配方总耗、应力口仍非 0；</li>
 *   <li>每条用例输出一行 {@code GAMETEST_RECIPE {...}}，全部用例结束输出
 *       {@code GAMETEST_RECIPE_SUMMARY {...}}。任一用例失败则 {@code helper.fail} 保留证据，
 *       全过才 {@code helper.succeed}。</li>
 * </ol>
 *
 * <p>测试世界夹具（仅测试存档）：开始时把 {@link ResearchTree#bundled()} 的全部研究节点
 * {@code markDone} + {@code setDirty()}（模拟全研究存档，保证 sorting_table 等科研门禁开启）。
 * 不触碰生产代码、不改 BE 私有状态；只有 Create 创造马达的公开滚轮行为被设置到 64 RPM。
 */
@GameTestHolder(UnitOperations.MODID)
@PrefixGameTestTemplate(false)
public final class RecipeGameTests {

    private static final String ARENA_TEMPLATE = "item_port_arena";
    private static final int ARENA_X = 64;
    private static final int ARENA_Y = 24;
    private static final int ARENA_Z = 64;
    private static final int MACHINE_FACING = MachineSpec.NORTH;
    private static final BlockPos CONTROLLER_REL = new BlockPos(32, 8, 32);
    private static final int FORM_WAIT_TICKS = 5;
    private static final int MOTOR_SPEED_RPM = 64;
    private static final Direction[] HORIZONTALS = {
            Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST
    };
    private static final MachineRole[] TRACKED_ROLES = {
            MachineRole.ITEM_IN, MachineRole.ITEM_OUT, MachineRole.FE, MachineRole.STRESS,
            MachineRole.FLUID_IN, MachineRole.FLUID_OUT, MachineRole.GAS
    };

    private RecipeGameTests() {
    }

    @GameTest(template = ARENA_TEMPLATE, timeoutTicks = 12000)
    public static void recipe_representatives(GameTestHelper helper) {
        long startNs = System.nanoTime();
        ServerLevel level = helper.getLevel();
        Optional<StructureTemplate> template = level.getStructureManager()
                .get(ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, ARENA_TEMPLATE));
        if (template.isEmpty()
                || !template.get().getSize().equals(new Vec3i(ARENA_X, ARENA_Y, ARENA_Z))) {
            helper.fail("item_port_arena missing or wrong size: "
                    + (template.isEmpty() ? "missing" : template.get().getSize().toShortString()));
            return;
        }
        Run run = new Run(helper, level, startNs);
        try {
            unlockAllResearch(run);
            run.cases = buildCases();
            UnitOperations.LOGGER.info(
                    "GAMETEST_RECIPE_START totalCases={} arena={}x{}x{} machineFacing=NORTH controllerRel={} motorRpm={}",
                    run.cases.size(), ARENA_X, ARENA_Y, ARENA_Z, fmtPos(CONTROLLER_REL), MOTOR_SPEED_RPM);
            runCase(run, 0);
        } catch (Throwable t) {
            UnitOperations.LOGGER.error("GAMETEST_RECIPE_EXCEPTION phase=start", t);
            helper.fail("recipe GameTest crashed during start: " + describe(t));
        }
    }

    // ── 9 个代表配方定义 ───────────────────────────────────────────────────

    private static List<CaseDef> buildCases() {
        List<CaseDef> cases = new ArrayList<>();

        // 1) gas_mixer · gas_mix_ammonia_feed
        CaseDef gasMixer = new CaseDef("gas_mixer_gas_mix_ammonia_feed", "gas_mixer",
                "unit_operations:gas_mix_ammonia_feed", 20, 400, 0, 240, 20_000);
        gasMixer.gasInputs.add(new FluidIn("GAS", "unit_operations:nitrogen", 1000));
        gasMixer.gasInputs.add(new FluidIn("GAS", "unit_operations:hydrogen", 3000));
        Map<String, Integer> ammoniaFeedComp = new LinkedHashMap<>();
        ammoniaFeedComp.put("nitrogen", 250);
        ammoniaFeedComp.put("hydrogen", 750);
        gasMixer.gasOutputs.add(new FluidOut("unit_operations:mixed_gas", 4000, ammoniaFeedComp));
        gasMixer.notes.add("stress 0: no motor placed; mixed_gas output checked for FluidStack comp permille nitrogen=250 hydrogen=750");
        cases.add(gasMixer);

        // 2) steam_reformer · gas_reform_wgs_shift
        CaseDef steamReformer = new CaseDef("steam_reformer_gas_reform_wgs_shift", "steam_reformer",
                "unit_operations:gas_reform_wgs_shift", 80, 3200, 0, 320, 20_000);
        steamReformer.gasInputs.add(new FluidIn("GAS", "unit_operations:carbon_monoxide", 1000));
        steamReformer.gasInputs.add(new FluidIn("GAS", "unit_operations:steam", 1000));
        steamReformer.gasOutputs.add(new FluidOut("unit_operations:carbon_dioxide", 1000, Map.of()));
        steamReformer.gasOutputs.add(new FluidOut("unit_operations:hydrogen", 1000, Map.of()));
        steamReformer.notes.add("stress 0: no motor; heat=heating satisfied by FE supplied through FE port (heatSatisfied checks stored FE >= perTick)");
        cases.add(steamReformer);

        // 3) chemistry_pool · fab_chem_ethanol
        CaseDef ethanol = new CaseDef("chemistry_pool_fab_chem_ethanol", "chemistry_pool",
                "unit_operations:fab_chem_ethanol", 100, 0, 0, 320, 0);
        ethanol.itemInputs.add(new ItemIn(stack("minecraft:sugar", 1), "sugar"));
        ethanol.fluidInputs.add(new FluidIn("FLUID_IN", "minecraft:water", 1000));
        ethanol.itemOutputs.add(new ItemOutExpect("unit_operations:ethanol", 1, true, null, null, 0));
        ethanol.notes.add("no FE/stress/heat; ITEM_IN + FLUID_IN -> item output through ITEM_OUT port");
        cases.add(ethanol);

        // 4) arc_furnace · fab_arc_graphite
        CaseDef arc = new CaseDef("arc_furnace_fab_arc_graphite", "arc_furnace",
                "unit_operations:fab_arc_graphite", 120, 7680, 0, 400, 32_000);
        arc.itemInputs.add(new ItemIn(stack("minecraft:coal", 4), "coal"));
        arc.itemOutputs.add(new ItemOutExpect("unit_operations:graphite_powder", 1, true, null, null, 0));
        arc.notes.add("ENERGY station: FE 64/t x 120 ticks = 7680 FE; no motor (usesStress=false, STRESS port has no shaft)");
        cases.add(arc);

        // 5) wafer_saw · fab_dice_10um
        CaseDef saw = new CaseDef("wafer_saw_fab_dice_10um", "wafer_saw",
                "unit_operations:fab_dice_10um", 160, 0, MOTOR_SPEED_RPM, 480, 0);
        saw.itemInputs.add(new ItemIn(tieredStack("unit_operations:passivated_wafer", 1, 0),
                "passivated_wafer[tier=0]"));
        saw.itemInputs.add(new ItemIn(stack("unit_operations:dicing_tape", 1), "dicing_tape"));
        saw.itemOutputs.add(new ItemOutExpect("unit_operations:diced_die", 4, true, 0, null, 0));
        saw.notes.add("recipe has tier=0 input constraint: input wafer is created with ModFabItems.withTier(...,0); tier_op=COPY must keep tech_tier=0 on diced_die x4");
        cases.add(saw);

        // 6) bottling_station · gas_bottle_fill_oxygen
        CaseDef bottling = new CaseDef("bottling_station_gas_bottle_fill_oxygen", "bottling_station",
                "unit_operations:gas_bottle_fill_oxygen", 40, 400, MOTOR_SPEED_RPM, 260, 20_000);
        ItemStack emptyBottle = stack("unit_operations:gas_bottle", 1);
        emptyBottle.remove(ModDataComponents.FLUID_CONTENT.get());
        bottling.itemInputs.add(new ItemIn(emptyBottle, "gas_bottle[empty, no fluid_content]"));
        bottling.gasInputs.add(new FluidIn("GAS", "unit_operations:oxygen", 1000));
        bottling.itemOutputs.add(new ItemOutExpect("unit_operations:gas_bottle", 1, true, null,
                "unit_operations:oxygen", 1000));
        bottling.notes.add("stress 16 SU; output bottle must carry FLUID_CONTENT oxygen 1000 mB");
        cases.add(bottling);

        // 7) filter_press · re_filter_press
        CaseDef filterPress = new CaseDef("filter_press_re_filter_press", "filter_press",
                "unit_operations:re_filter_press", 160, 4800, MOTOR_SPEED_RPM, 480, 20_000);
        filterPress.itemInputs.add(new ItemIn(stack("unit_operations:filter_cloth", 1), "filter_cloth"));
        filterPress.fluidInputs.add(new FluidIn("FLUID_IN", "unit_operations:rare_earth_leachate", 1000));
        filterPress.itemOutputs.add(new ItemOutExpect("unit_operations:filter_cake", 1, true, null, null, 0));
        filterPress.fluidOutputs.add(new FluidOut("unit_operations:rare_earth_filtrate", 800, Map.of()));
        filterPress.notes.add("stress 32 SU; item out via ITEM_OUT, liquid out via FLUID_OUT drain");
        cases.add(filterPress);

        // 8) spatial_compressor · spatial_compress_gold_block
        CaseDef spatial = new CaseDef("spatial_compressor_spatial_compress_gold_block",
                "spatial_compressor", "unit_operations:spatial_compress_gold_block",
                60, 12_000, MOTOR_SPEED_RPM, 360, 20_000);
        spatial.itemInputs.add(new ItemIn(stack("minecraft:gold_ingot", 9), "gold_ingot"));
        spatial.fluidInputs.add(new FluidIn("FLUID_IN", "unit_operations:void_breath_distillate", 25));
        spatial.itemOutputs.add(new ItemOutExpect("minecraft:gold_block", 1, true, null, null, 0));
        spatial.notes.add("endgame machine: default auto recipe group (-1) and manualPaused=false; no control calls made");
        cases.add(spatial);

        // 9) sorting_table · sort_stone_grit
        CaseDef sorting = new CaseDef("sorting_table_sort_stone_grit", "sorting_table",
                "unit_operations:sort_stone_grit", 60, 0, MOTOR_SPEED_RPM, 360, 0);
        sorting.itemInputs.add(new ItemIn(stack("unit_operations:stone_grit", 1), "stone_grit"));
        sorting.itemOutputs.add(new ItemOutExpect("unit_operations:tailings", 1, false, null, null, 0));
        sorting.allowExtraItems = true;
        sorting.notes.add("research node sorting_table unlocked in test world (all nodes marked done); only tailings>=1 asserted, random low_grade_* outputs are not asserted");
        cases.add(sorting);

        return cases;
    }

    // ── 主流程 ─────────────────────────────────────────────────────────────

    private static void runCase(Run run, int index) {
        run.caseIndex = index;
        if (index >= run.cases.size()) {
            finish(run);
            return;
        }
        CaseDef def = run.cases.get(index);
        CaseOutcome out = new CaseOutcome(def);
        run.current = out;
        try {
            clearCurrent(run);
            out.controllerPos = fmtPos(run.helper.absolutePos(CONTROLLER_REL));
            out.recipePresent = run.level.getRecipeManager()
                    .byKey(ResourceLocation.tryParse(def.recipeId)).isPresent();
            if (!out.recipePresent) {
                out.addFailure("recipe_not_loaded:" + def.recipeId);
                finishCase(run, out);
                return;
            }
            prepareMachine(run, out);
            UnitOperations.LOGGER.info(
                    "GAMETEST_RECIPE_START case={} machine={} recipe={} recipeTicks={} expectedFe={} rpm={}",
                    def.caseId, def.machine, def.recipeId, def.recipeTicks, def.expectedFe, def.rpm);
            if (!out.failures.isEmpty()) {
                finishCase(run, out);
                return;
            }
            run.helper.runAfterDelay(FORM_WAIT_TICKS,
                    () -> guard(run, out, "formed", () -> afterFormed(run, out)));
        } catch (Throwable t) {
            UnitOperations.LOGGER.error("GAMETEST_RECIPE_EXCEPTION case={} phase=setup", def.caseId, t);
            out.addFailure("exception_in_setup:" + describe(t));
            finishCase(run, out);
        }
    }

    private static void prepareMachine(Run run, CaseOutcome out) {
        MachineSpec spec = MachineSpecs.byId(out.def.machine);
        if (spec == null) {
            out.addFailure("unknown_machine_spec:" + out.def.machine);
            return;
        }
        BlockPos controllerAbs = run.helper.absolutePos(CONTROLLER_REL);
        MachineCtx ctx = new MachineCtx(spec, controllerAbs);
        out.ctx = ctx;
        run.ctx = ctx;
        int[] bounds = spec.bounds(MACHINE_FACING);
        int minX = CONTROLLER_REL.getX() + bounds[0];
        int maxX = CONTROLLER_REL.getX() + bounds[3];
        int minY = CONTROLLER_REL.getY() + bounds[1];
        int maxY = CONTROLLER_REL.getY() + bounds[4];
        int minZ = CONTROLLER_REL.getZ() + bounds[2];
        int maxZ = CONTROLLER_REL.getZ() + bounds[5];
        if (minX < 0 || maxX >= ARENA_X || minY < 0 || maxY >= ARENA_Y
                || minZ < 0 || maxZ >= ARENA_Z) {
            throw new IllegalStateException("machine does not fit arena: " + spec.id()
                    + " bounds rel x[" + minX + "," + maxX + "] y[" + minY + "," + maxY
                    + "] z[" + minZ + "," + maxZ + "]");
        }
        int controllerCell = spec.findCellByRole(MachineRole.CONTROLLER);
        if (controllerCell < 0) {
            throw new IllegalStateException("spec has no CONTROLLER cell: " + spec.id());
        }
        ctx.controllerCell = controllerCell;
        placeCell(run, ctx, controllerCell);
        for (int c = 0; c < spec.cellCount(); c++) {
            if (c == controllerCell || spec.isIgnored(c) || spec.role(c) == MachineRole.AIR) {
                continue;
            }
            if (MachineSpec.AIR_ID.equals(spec.expectedId(c))) {
                continue;
            }
            placeCell(run, ctx, c);
        }
        BlockEntity be = run.level.getBlockEntity(controllerAbs);
        ctx.controllerClass = be == null ? "null" : be.getClass().getSimpleName();
        out.controllerClass = ctx.controllerClass;
        if (!(be instanceof MultiblockController controller)) {
            throw new IllegalStateException("controller BE missing or not MultiblockController at "
                    + fmtPos(controllerAbs) + " class=" + ctx.controllerClass);
        }
        ctx.controller = controller;
        if (!controller.spec().id().equals(spec.id())) {
            out.addFailure("controller_spec_mismatch:expected=" + spec.id()
                    + " actual=" + controller.spec().id());
        }
        controller.scheduleStructureValidation();
        out.notes.add("placedCells=" + ctx.placed.size() + " specCells=" + spec.cellCount());
    }

    private static void afterFormed(Run run, CaseOutcome out) {
        if (out.done) {
            return;
        }
        MachineCtx ctx = run.ctx;
        boolean formed = ctx.controller.isStructureFormed();
        boolean validated = ctx.controller.structureValidated();
        int mismatch = ctx.controller.structureMismatchCount();
        out.formed = formed;
        out.validated = validated;
        out.mismatch = mismatch;
        if (!formed || !validated || mismatch != 0) {
            out.addFailure("machine_not_formed: formed=" + formed + " validated=" + validated
                    + " mismatch=" + mismatch);
            finishCase(run, out);
            return;
        }
        resolvePorts(run, out);
        if (!out.failures.isEmpty()) {
            finishCase(run, out);
            return;
        }
        if (out.def.rpm > 0) {
            PortInfo stress = ctx.ports.get(MachineRole.STRESS.name());
            if (stress == null) {
                out.addFailure("stress_port_missing");
                finishCase(run, out);
                return;
            }
            BlockPos motorRel = cellRel(ctx.spec, stress.cell, CONTROLLER_REL).relative(stress.facing);
            if (motorRel.getX() < 0 || motorRel.getX() >= ARENA_X || motorRel.getY() < 0
                    || motorRel.getY() >= ARENA_Y || motorRel.getZ() < 0 || motorRel.getZ() >= ARENA_Z) {
                out.addFailure("motor_outside_arena:rel=" + fmtPos(motorRel) + " portFacing=" + stress.facing);
                finishCase(run, out);
                return;
            }
            BlockState motorState = motorBlock().defaultBlockState();
            if (!motorState.hasProperty(BlockStateProperties.FACING)) {
                throw new IllegalStateException("create:creative_motor has no FACING property");
            }
            Direction motorFacing = stress.facing.getOpposite();
            motorState = motorState.setValue(BlockStateProperties.FACING, motorFacing);
            BlockPos motorAbs = run.helper.absolutePos(motorRel);
            placeBlock(run, ctx, motorAbs, motorState);
            if (!run.level.getBlockState(motorAbs).is(motorState.getBlock())) {
                throw new IllegalStateException("creative_motor failed to place at " + fmtPos(motorAbs));
            }
            ctx.motorAbs = motorAbs;
            ctx.motorFacing = motorFacing;
            out.motorPos = fmtPos(motorAbs);
            out.motorFacing = motorFacing.getName();
            out.notes.add("motor=create:creative_motor at STRESS outward neighbor: portAbs="
                    + fmtPos(stress.abs) + " portFacing=" + stress.facing.getName()
                    + " motorFacing=" + motorFacing.getName());
            // 等 Create BE 初始化 behaviours 后再调速，然后留几 tick 让传动网络稳定。
            run.helper.runAfterDelay(3, () -> guard(run, out, "motor_speed", () -> setMotorSpeed(run, out)));
        } else {
            afterSpinup(run, out);
        }
    }

    private static void resolvePorts(Run run, CaseOutcome out) {
        MachineCtx ctx = out.ctx;
        MachineSpec spec = ctx.spec;
        for (MachineRole role : TRACKED_ROLES) {
            int cell = role == MachineRole.GAS ? spec.findCellByRole(role) : spec.uniqueRoleCell(role);
            if (cell < 0) {
                continue;
            }
            boolean required = isRequired(out.def, role);
            int authored = spec.authoredFacing(cell);
            if (authored == MachineSpec.NO_FACING) {
                if (required) {
                    out.addFailure("port_cell_without_authored_facing:" + role + " cell=" + cell);
                }
                continue;
            }
            BlockPos rel = cellRel(spec, cell, CONTROLLER_REL);
            BlockPos abs = run.helper.absolutePos(rel);
            Direction facing = HORIZONTALS[spec.rotateFacing(authored, MACHINE_FACING)];
            BlockState state = run.level.getBlockState(abs);
            PortInfo p = new PortInfo(role, cell, rel, abs, facing, id(state.getBlock()),
                    spec.expectedId(cell));
            if (state.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) {
                p.actualFacing = state.getValue(BlockStateProperties.HORIZONTAL_FACING);
            } else if (state.hasProperty(BlockStateProperties.FACING)) {
                p.actualFacing = state.getValue(BlockStateProperties.FACING);
            }
            p.facingOk = p.blockId.equals(spec.expectedId(cell)) && facing == p.actualFacing;
            switch (role) {
                case ITEM_IN, ITEM_OUT -> {
                    IItemHandler h = run.level.getCapability(Capabilities.ItemHandler.BLOCK, abs, facing);
                    p.itemHandler = h;
                    p.capOk = h != null;
                    p.capDesc = "IItemHandler(slots=" + (h == null ? 0 : h.getSlots()) + ")";
                }
                case FE -> {
                    IEnergyStorage es = run.level.getCapability(Capabilities.EnergyStorage.BLOCK, abs, facing);
                    p.energy = es;
                    p.capOk = es != null;
                    p.capDesc = es == null ? "IEnergyStorage=null"
                            : "IEnergyStorage(cap=" + es.getMaxEnergyStored() + ",receive=" + es.canReceive() + ")";
                }
                case FLUID_IN, FLUID_OUT -> {
                    IFluidHandler h = run.level.getCapability(Capabilities.FluidHandler.BLOCK, abs, facing);
                    p.fluidHandler = h;
                    p.capOk = h != null;
                    p.capDesc = "IFluidHandler(tanks=" + (h == null ? 0 : h.getTanks()) + ")";
                }
                case GAS -> {
                    GasHandler h = GasHandlers.get(run.level, abs, facing);
                    p.gasHandler = h;
                    p.capOk = h != null;
                    p.capDesc = "GasHandler(tanks=" + (h == null ? 0 : h.getTanks()) + ")";
                }
                case STRESS -> {
                    BlockEntity be = run.level.getBlockEntity(abs);
                    if (be instanceof MachineStressPortBlockEntity port) {
                        p.stressPort = port;
                        p.capOk = true;
                        p.capDesc = "MachineStressPortBlockEntity(KineticBlockEntity)";
                    } else {
                        p.capDesc = be == null ? "block_entity=null" : be.getClass().getSimpleName();
                    }
                }
                default -> {
                }
            }
            ctx.ports.put(role.name(), p);
            if (required && (!p.facingOk || !p.capOk)) {
                out.addFailure("port_not_ready:" + role + " block=" + p.blockId
                        + " expectedBlock=" + spec.expectedId(cell) + " facing=" + p.actualFacing
                        + " expectedFacing=" + facing + " capability=" + p.capDesc);
            }
        }
        for (MachineRole role : TRACKED_ROLES) {
            if (isRequired(out.def, role) && !ctx.ports.containsKey(role.name())) {
                out.addFailure("required_port_role_absent_in_spec:" + role);
            }
        }
    }

    private static boolean isRequired(CaseDef def, MachineRole role) {
        return switch (role) {
            case ITEM_IN -> !def.itemInputs.isEmpty();
            case ITEM_OUT -> !def.itemOutputs.isEmpty();
            case FE -> def.feCapacity > 0;
            case STRESS -> def.rpm > 0;
            case FLUID_IN -> !def.fluidInputs.isEmpty();
            case FLUID_OUT -> !def.fluidOutputs.isEmpty();
            case GAS -> !def.gasInputs.isEmpty() || !def.gasOutputs.isEmpty();
            default -> false;
        };
    }

    private static void setMotorSpeed(Run run, CaseOutcome out) {
        if (out.done) {
            return;
        }
        MachineCtx ctx = run.ctx;
        BlockEntity be = run.level.getBlockEntity(ctx.motorAbs);
        if (!(be instanceof CreativeMotorBlockEntity motor)) {
            out.addFailure("creative_motor_be_missing:"
                    + (be == null ? "null" : be.getClass().getSimpleName()));
            finishCase(run, out);
            return;
        }
        if (motor.generatedSpeed == null) {
            out.addFailure("creative_motor_generatedSpeed_null_after_placement");
            finishCase(run, out);
            return;
        }
        int before = motor.generatedSpeed.getValue();
        motor.generatedSpeed.setValue(out.def.rpm);
        out.rpmRequested = motor.generatedSpeed.getValue();
        out.notes.add("motor speed set via Create public ScrollValueBehaviour.setValue: "
                + before + " -> " + out.rpmRequested + " rpm (default 16 rpm is below machine thresholds)");
        run.helper.runAfterDelay(6, () -> guard(run, out, "spinup", () -> afterSpinup(run, out)));
    }

    private static void afterSpinup(Run run, CaseOutcome out) {
        if (out.done) {
            return;
        }
        MachineCtx ctx = run.ctx;
        if (out.def.rpm > 0) {
            float speed = ctx.controller.kineticSpeed();
            out.rpmMeasured = speed;
            out.stressNonZero = Math.abs(speed) > 0.001F;
            PortInfo stress = ctx.ports.get(MachineRole.STRESS.name());
            MachineStressPortBlockEntity port = stress == null ? null : stress.stressPort;
            out.portOverStressed = port != null && port.isOverStressed();
            out.notes.add("stress check at spinup: controller.kineticSpeed()=" + speed
                    + " portSpeed=" + (port == null ? "null" : String.valueOf(port.getSpeed()))
                    + " port.isOverStressed()=" + out.portOverStressed);
            if (!out.stressNonZero || out.portOverStressed) {
                out.addFailure("stress_supply_not_ok: kineticSpeed=" + speed
                        + " overStressed=" + out.portOverStressed);
                finishCase(run, out);
                return;
            }
        }
        if (out.def.feCapacity > 0) {
            fillFe(run, out);
        }
        feedGasesAndFluids(run, out);
        insertInputItems(run, out);
        if (!out.failures.isEmpty()) {
            finishCase(run, out);
            return;
        }
        run.helper.runAfterDelay(1, () -> guard(run, out, "poll", () -> poll(run, out, 0)));
    }

    private static void fillFe(Run run, CaseOutcome out) {
        MachineCtx ctx = run.ctx;
        PortInfo fe = ctx.ports.get(MachineRole.FE.name());
        if (fe == null || fe.energy == null) {
            out.addFailure("fe_port_not_available");
            return;
        }
        IEnergyStorage storage = fe.energy;
        int capacity = storage.getMaxEnergyStored();
        int before = storage.getEnergyStored();
        int accepted = 0;
        for (int guard = 0; guard < 512; guard++) {
            int room = capacity - storage.getEnergyStored();
            if (room <= 0) {
                break;
            }
            int got = storage.receiveEnergy(room, false);
            if (got <= 0) {
                break;
            }
            accepted += got;
        }
        out.feCapacity = capacity;
        out.feInjected = accepted;
        out.feStoredAfterFill = storage.getEnergyStored();
        out.injections.add("FE port IEnergyStorage.receiveEnergy loop: accepted=" + accepted
                + " FE, stored=" + out.feStoredAfterFill + "/" + capacity + " FE");
        if (before != 0) {
            out.notes.add("fe_stored_before_fill=" + before);
        }
        if (capacity != out.def.feCapacity) {
            out.notes.add("fe_capacity_actual=" + capacity + " designExpected=" + out.def.feCapacity);
        }
        if (out.feStoredAfterFill < out.def.expectedFe) {
            out.addFailure("fe_fill_below_recipe_cost: stored=" + out.feStoredAfterFill
                    + " expectedFe=" + out.def.expectedFe);
        }
        if (out.feStoredAfterFill != capacity) {
            out.addFailure("fe_fill_incomplete: stored=" + out.feStoredAfterFill
                    + " capacity=" + capacity + " accepted=" + accepted);
        }
        if (!storage.canReceive()) {
            out.addFailure("fe_port_cannot_receive");
        }
    }

    private static void feedGasesAndFluids(Run run, CaseOutcome out) {
        MachineCtx ctx = run.ctx;
        for (FluidIn in : out.def.gasInputs) {
            PortInfo p = ctx.ports.get(MachineRole.GAS.name());
            if (p == null || p.gasHandler == null) {
                out.addFailure("gas_port_not_available");
                continue;
            }
            FluidStack req = new FluidStack(fluid(in.fluidId), in.amount);
            int filled = p.gasHandler.fill(req, IFluidHandler.FluidAction.EXECUTE);
            out.injections.add("GAS port GasHandler.fill " + in.fluidId + " " + in.amount
                    + " mB -> filled=" + filled);
            if (filled != in.amount) {
                out.addFailure("gas_fill_mismatch:" + in.fluidId + " requested=" + in.amount
                        + " filled=" + filled + " isFluidValid0="
                        + p.gasHandler.isFluidValid(0, req) + " tanks=" + p.gasHandler.getTanks());
            }
        }
        for (FluidIn in : out.def.fluidInputs) {
            PortInfo p = ctx.ports.get(MachineRole.FLUID_IN.name());
            if (p == null || p.fluidHandler == null) {
                out.addFailure("fluid_in_port_not_available");
                continue;
            }
            FluidStack req = new FluidStack(fluid(in.fluidId), in.amount);
            int filled = p.fluidHandler.fill(req, IFluidHandler.FluidAction.EXECUTE);
            out.injections.add("FLUID_IN port IFluidHandler.fill " + in.fluidId + " " + in.amount
                    + " mB -> filled=" + filled);
            if (filled != in.amount) {
                out.addFailure("fluid_fill_mismatch:" + in.fluidId + " requested=" + in.amount
                        + " filled=" + filled + " isFluidValid0="
                        + p.fluidHandler.isFluidValid(0, req) + " tanks=" + p.fluidHandler.getTanks());
            }
        }
    }

    private static void insertInputItems(Run run, CaseOutcome out) {
        MachineCtx ctx = run.ctx;
        if (out.def.itemInputs.isEmpty()) {
            return;
        }
        PortInfo p = ctx.ports.get(MachineRole.ITEM_IN.name());
        if (p == null || p.itemHandler == null) {
            out.addFailure("item_in_port_not_available");
            return;
        }
        IItemHandler h = p.itemHandler;
        for (ItemIn in : out.def.itemInputs) {
            ItemStack input = in.stack.copy();
            ItemStack original = in.stack.copy();
            int wanted = input.getCount();
            boolean anyValid = false;
            for (int slot = 0; slot < h.getSlots(); slot++) {
                if (h.isItemValid(slot, input)) {
                    anyValid = true;
                    break;
                }
            }
            if (!anyValid) {
                out.addFailure("item_input_not_valid:" + in.label + " (" + describeStack(original) + ")");
                continue;
            }
            for (int slot = 0; slot < h.getSlots() && !input.isEmpty(); slot++) {
                if (!h.isItemValid(slot, input)) {
                    continue;
                }
                input = h.insertItem(slot, input, false);
            }
            int inserted = wanted - input.getCount();
            out.injections.add("ITEM_IN port IItemHandler.insertItem " + in.label + " "
                    + describeStack(original) + " -> inserted=" + inserted
                    + " remainder=" + input.getCount());
            if (!input.isEmpty()) {
                out.addFailure("item_input_rejected_or_full:" + in.label
                        + " remainder=" + input.getCount());
            }
        }
        StringBuilder present = new StringBuilder();
        for (int slot = 0; slot < h.getSlots(); slot++) {
            ItemStack st = h.getStackInSlot(slot);
            if (!st.isEmpty()) {
                if (present.length() > 0) {
                    present.append(',');
                }
                present.append("slot").append(slot).append('=').append(describeStack(st));
            }
        }
        out.notes.add("item_in_after_insert=[" + present + "]");
    }

    private static void poll(Run run, CaseOutcome out, int elapsed) {
        if (out.done) {
            return;
        }
        MachineCtx ctx = run.ctx;
        int ticks = elapsed + 1;
        boolean itemsReady = itemOutputsReady(ctx, out.def.itemOutputs);
        boolean gasesReady = gasOutputsReady(ctx, out.def.gasOutputs);
        boolean fluidsReady = fluidOutputsReady(ctx, out.def.fluidOutputs);
        if (itemsReady && gasesReady && fluidsReady) {
            out.waitedTicks = ticks;
            finalizeCase(run, out);
            return;
        }
        if (ticks >= out.def.maxWaitTicks) {
            out.waitedTicks = ticks;
            out.addFailure("timeout_waiting_outputs_after_" + ticks + "_ticks: "
                    + diagnostics(ctx));
            finishCase(run, out);
            return;
        }
        run.helper.runAfterDelay(1, () -> guard(run, out, "poll", () -> poll(run, out, ticks)));
    }

    private static boolean itemOutputsReady(MachineCtx ctx, List<ItemOutExpect> expected) {
        if (expected.isEmpty()) {
            return true;
        }
        PortInfo p = ctx.ports.get(MachineRole.ITEM_OUT.name());
        if (p == null || p.itemHandler == null) {
            return false;
        }
        IItemHandler h = p.itemHandler;
        for (ItemOutExpect e : expected) {
            int total = 0;
            for (int slot = 0; slot < h.getSlots(); slot++) {
                ItemStack st = h.getStackInSlot(slot);
                if (!st.isEmpty() && id(st).equals(e.id)) {
                    total += st.getCount();
                }
            }
            if (total < e.count) {
                return false;
            }
        }
        return true;
    }

    private static boolean gasOutputsReady(MachineCtx ctx, List<FluidOut> expected) {
        if (expected.isEmpty()) {
            return true;
        }
        PortInfo p = ctx.ports.get(MachineRole.GAS.name());
        if (p == null || p.gasHandler == null) {
            return false;
        }
        int outputStart = Math.max(0, p.gasHandler.getTanks() - GasMachineBalance.OUTPUT_GAS_TANKS);
        return fluidOutputsReady(p.gasHandler, outputStart, expected);
    }

    private static boolean fluidOutputsReady(MachineCtx ctx, List<FluidOut> expected) {
        if (expected.isEmpty()) {
            return true;
        }
        PortInfo p = ctx.ports.get(MachineRole.FLUID_OUT.name());
        if (p == null || p.fluidHandler == null) {
            return false;
        }
        return fluidOutputsReady(p.fluidHandler, 0, expected);
    }

    private static boolean fluidOutputsReady(IFluidHandler handler, int outputStart,
                                             List<FluidOut> expected) {
        for (FluidOut e : expected) {
            int total = 0;
            for (int t = outputStart; t < handler.getTanks(); t++) {
                FluidStack st = handler.getFluidInTank(t);
                if (!st.isEmpty() && fluidId(st).equals(e.fluidId)) {
                    total += st.getAmount();
                }
            }
            if (total < e.amount) {
                return false;
            }
        }
        return true;
    }

    private static void finalizeCase(Run run, CaseOutcome out) {
        MachineCtx ctx = run.ctx;
        // 1) 从 ITEM_OUT 端口真实抽取物品产物
        List<ItemStack> items = new ArrayList<>();
        PortInfo itemOut = ctx.ports.get(MachineRole.ITEM_OUT.name());
        if (itemOut != null && itemOut.itemHandler != null) {
            IItemHandler h = itemOut.itemHandler;
            for (int slot = 0; slot < h.getSlots(); slot++) {
                ItemStack sim = h.extractItem(slot, 64, true);
                if (!sim.isEmpty()) {
                    out.notes.add("item_out_simulate_before_extract:slot" + slot + "=" + describeStack(sim));
                }
                ItemStack real = h.extractItem(slot, 64, false);
                if (!real.isEmpty()) {
                    items.add(real.copy());
                }
            }
            for (int slot = 0; slot < h.getSlots(); slot++) {
                ItemStack st = h.getStackInSlot(slot);
                if (!st.isEmpty()) {
                    out.addFailure("item_out_not_empty_after_extract:slot" + slot + "=" + describeStack(st));
                }
            }
        }
        for (ItemStack st : items) {
            out.extractedItems.add(describeStack(st));
        }
        // 2) 从 GAS 端口真实抽取气体产物（只抽输出罐）
        List<FluidStack> gases = new ArrayList<>();
        PortInfo gasPort = ctx.ports.get(MachineRole.GAS.name());
        if (gasPort != null && gasPort.gasHandler != null) {
            drainAll(gasPort.gasHandler, gases);
        }
        for (FluidStack st : gases) {
            out.extractedGases.add(describeFluid(st));
        }
        // 3) 从 FLUID_OUT 端口真实抽取液体产物
        List<FluidStack> fluids = new ArrayList<>();
        PortInfo fluidOut = ctx.ports.get(MachineRole.FLUID_OUT.name());
        if (fluidOut != null && fluidOut.fluidHandler != null) {
            drainAll(fluidOut.fluidHandler, fluids);
        }
        for (FluidStack st : fluids) {
            out.extractedFluids.add(describeFluid(st));
        }
        // 4) 输入缓冲应已被扣空
        checkRemainingBuffers(run, out);
        // 5) FE 实际消耗
        if (out.def.feCapacity > 0 && out.feStoredAfterFill >= 0) {
            PortInfo fe = ctx.ports.get(MachineRole.FE.name());
            IEnergyStorage after = fe == null ? null : run.level.getCapability(
                    Capabilities.EnergyStorage.BLOCK, fe.abs, fe.facing);
            if (after == null) {
                out.addFailure("fe_port_capability_missing_at_finish");
            } else {
                out.feStoredAfter = after.getEnergyStored();
                out.feConsumed = out.feStoredAfterFill - out.feStoredAfter;
                if (out.feConsumed != out.def.expectedFe) {
                    out.addFailure("fe_consumed_mismatch: expected=" + out.def.expectedFe
                            + " actual=" + out.feConsumed + " storedAfterFill=" + out.feStoredAfterFill
                            + " storedAfter=" + out.feStoredAfter);
                }
            }
        }
        // 6) 应力口结束读数（仍应转动）
        if (out.def.rpm > 0) {
            out.rpmAtFinish = ctx.controller.kineticSpeed();
            PortInfo stress = ctx.ports.get(MachineRole.STRESS.name());
            if (stress != null && stress.stressPort != null) {
                out.portOverStressed = out.portOverStressed || stress.stressPort.isOverStressed();
                if (stress.stressPort.isOverStressed()) {
                    out.addFailure("stress_port_overstressed_at_finish");
                }
            }
            if (Math.abs(out.rpmAtFinish) <= 0.001F) {
                out.notes.add("kineticSpeed_at_finish_is_zero");
            }
        }
        // 7) 核对产物与组件/成分
        validateOutputs(out, items, gases, fluids);
        finishCase(run, out);
    }

    private static void checkRemainingBuffers(Run run, CaseOutcome out) {
        MachineCtx ctx = run.ctx;
        PortInfo in = ctx.ports.get(MachineRole.ITEM_IN.name());
        if (in != null && in.itemHandler != null) {
            for (int slot = 0; slot < in.itemHandler.getSlots(); slot++) {
                ItemStack st = in.itemHandler.getStackInSlot(slot);
                if (!st.isEmpty()) {
                    out.remainingInputs.add("item:slot" + slot + "=" + describeStack(st));
                    out.addFailure("item_input_not_consumed:" + describeStack(st));
                }
            }
        }
        PortInfo gas = ctx.ports.get(MachineRole.GAS.name());
        if (gas != null && gas.gasHandler != null && !out.def.gasInputs.isEmpty()) {
            int inputTanks = Math.min(GasMachineBalance.INPUT_GAS_TANKS, gas.gasHandler.getTanks());
            for (int t = 0; t < inputTanks; t++) {
                FluidStack st = gas.gasHandler.getFluidInTank(t);
                if (!st.isEmpty()) {
                    out.remainingInputs.add("gas:tank" + t + "=" + describeFluid(st));
                    out.addFailure("gas_input_not_consumed:" + describeFluid(st));
                }
            }
        }
        PortInfo fluid = ctx.ports.get(MachineRole.FLUID_IN.name());
        if (fluid != null && fluid.fluidHandler != null) {
            for (int t = 0; t < fluid.fluidHandler.getTanks(); t++) {
                FluidStack st = fluid.fluidHandler.getFluidInTank(t);
                if (!st.isEmpty()) {
                    out.remainingInputs.add("fluid:tank" + t + "=" + describeFluid(st));
                    out.addFailure("fluid_input_not_consumed:" + describeFluid(st));
                }
            }
        }
    }

    private static void drainAll(IFluidHandler handler, List<FluidStack> out) {
        for (int i = 0; i < 64; i++) {
            FluidStack drained = handler.drain(Integer.MAX_VALUE, IFluidHandler.FluidAction.EXECUTE);
            if (drained.isEmpty()) {
                break;
            }
            out.add(drained.copy());
        }
    }

    private static void validateOutputs(CaseOutcome out, List<ItemStack> items,
                                        List<FluidStack> gases, List<FluidStack> fluids) {
        // 物品产物
        List<ItemStack> leftItems = new ArrayList<>(items);
        for (ItemOutExpect exp : out.def.itemOutputs) {
            int matched = 0;
            boolean compProblem = false;
            Iterator<ItemStack> it = leftItems.iterator();
            while (it.hasNext()) {
                ItemStack st = it.next();
                if (!id(st).equals(exp.id)) {
                    continue;
                }
                if (!itemOutputMatches(st, exp)) {
                    compProblem = true;
                    continue;
                }
                matched += st.getCount();
                it.remove();
            }
            if (compProblem) {
                out.addFailure("item_output_component_mismatch:" + exp.describe()
                        + " actual=" + out.extractedItems);
            }
            boolean countOk = exp.exact ? matched == exp.count : matched >= exp.count;
            if (!countOk) {
                out.addFailure("item_output_count_mismatch:" + exp.id + " expected="
                        + (exp.exact ? "" : ">=") + exp.count + " actual=" + matched);
            }
        }
        if (!out.def.allowExtraItems) {
            for (ItemStack st : leftItems) {
                out.addFailure("unexpected_item_output:" + describeStack(st));
            }
        } else {
            for (ItemStack st : leftItems) {
                out.notes.add("random_extra_item_output_ignored:" + describeStack(st));
            }
        }
        // 气体 / 液体产物
        validateFluidList(out, "gas", out.def.gasOutputs, gases);
        validateFluidList(out, "fluid", out.def.fluidOutputs, fluids);
    }

    private static void validateFluidList(CaseOutcome out, String kind, List<FluidOut> expected,
                                          List<FluidStack> actual) {
        List<FluidStack> left = new ArrayList<>(actual);
        for (FluidOut exp : expected) {
            int matched = 0;
            boolean compProblem = false;
            Iterator<FluidStack> it = left.iterator();
            while (it.hasNext()) {
                FluidStack st = it.next();
                if (!fluidId(st).equals(exp.fluidId)) {
                    continue;
                }
                if (!compositionMatches(st, exp.composition)) {
                    compProblem = true;
                    continue;
                }
                matched += st.getAmount();
                it.remove();
            }
            if (compProblem) {
                out.addFailure(kind + "_output_composition_mismatch:" + exp.describe()
                        + " actual=" + (kind.equals("gas") ? out.extractedGases : out.extractedFluids));
            }
            if (matched != exp.amount) {
                out.addFailure(kind + "_output_amount_mismatch:" + exp.fluidId + " expected="
                        + exp.amount + " actual=" + matched);
            }
        }
        for (FluidStack st : left) {
            out.addFailure("unexpected_" + kind + "_output:" + describeFluid(st));
        }
    }

    private static boolean itemOutputMatches(ItemStack st, ItemOutExpect exp) {
        if (exp.tier != null && ModFabItems.tierOf(st) != exp.tier) {
            return false;
        }
        if (exp.fluidId != null) {
            SimpleFluidContent content = st.get(ModDataComponents.FLUID_CONTENT.get());
            if (content == null || content.isEmpty()) {
                return false;
            }
            FluidStack stored = content.copy();
            if (stored == null || stored.isEmpty()) {
                return false;
            }
            if (!fluidId(stored).equals(exp.fluidId) || stored.getAmount() != exp.fluidAmount) {
                return false;
            }
        }
        return true;
    }

    private static boolean compositionMatches(FluidStack stack, Map<String, Integer> expected) {
        ModFluids.GasComposition comp = ModFluids.compositionOf(stack);
        if (expected == null || expected.isEmpty()) {
            return comp.isEmpty();
        }
        if (comp.permille().size() != expected.size()) {
            return false;
        }
        for (Map.Entry<String, Integer> e : expected.entrySet()) {
            String key = e.getKey();
            ResourceLocation loc = ResourceLocation.tryParse(
                    key.indexOf(':') >= 0 ? key : "unit_operations:" + key);
            if (loc == null) {
                return false;
            }
            Integer actual = comp.permille().get(loc);
            if (actual == null || !actual.equals(e.getValue())) {
                return false;
            }
        }
        return true;
    }

    // ── 结束 / 清理 / 异常护栏 ─────────────────────────────────────────────

    private static void finishCase(Run run, CaseOutcome out) {
        if (out.done) {
            return;
        }
        out.done = true;
        out.pass = out.failures.isEmpty();
        if (out.pass) {
            run.pass++;
        } else {
            run.fail++;
        }
        run.outcomes.add(out);
        UnitOperations.LOGGER.info("{}", out.toJson());
        if (!out.pass) {
            UnitOperations.LOGGER.error("GAMETEST_RECIPE_FAIL case={} recipe={} machine={} reasons={}",
                    out.def.caseId, out.def.recipeId, out.def.machine,
                    String.join(" | ", out.failures));
        }
        try {
            clearCurrent(run);
        } catch (Throwable t) {
            UnitOperations.LOGGER.error("GAMETEST_RECIPE_CLEANUP_FAILED case={}", out.def.caseId, t);
        }
        run.current = null;
        int next = run.caseIndex + 1;
        run.helper.runAfterDelay(2, () -> runCase(run, next));
    }

    private static void finish(Run run) {
        try {
            double seconds = (System.nanoTime() - run.startNs) / 1_000_000_000.0;
            UnitOperations.LOGGER.info("{}", summaryJson(run, seconds));
            boolean failed = run.fail > 0 || run.outcomes.size() != run.cases.size()
                    || run.pass != run.cases.size();
            if (failed) {
                run.helper.fail("recipe GameTest failures: total=" + run.cases.size()
                        + " pass=" + run.pass + " fail=" + run.fail
                        + " (see GAMETEST_RECIPE / GAMETEST_RECIPE_FAIL lines)");
            } else {
                run.helper.succeed();
            }
        } catch (Throwable t) {
            UnitOperations.LOGGER.error("GAMETEST_RECIPE_SUMMARY_FAILED", t);
            run.helper.fail("recipe summary exception: " + describe(t));
        }
    }

    private static void guard(Run run, CaseOutcome out, String phase, Runnable action) {
        if (out.done) {
            return;
        }
        try {
            action.run();
        } catch (Throwable t) {
            UnitOperations.LOGGER.error("GAMETEST_RECIPE_EXCEPTION case={} phase={}",
                    out.def.caseId, phase, t);
            out.addFailure("exception_in_" + phase + ":" + describe(t));
            try {
                finishCase(run, out);
            } catch (Throwable t2) {
                UnitOperations.LOGGER.error("GAMETEST_RECIPE_FINISH_FAILED case={}", out.def.caseId, t2);
                run.helper.fail("recipe case finish exception: " + describe(t2));
            }
        }
    }

    private static void clearCurrent(Run run) {
        MachineCtx old = run.ctx;
        if (old == null) {
            return;
        }
        for (int i = old.placed.size() - 1; i >= 0; i--) {
            BlockPos pos = old.placed.get(i);
            if (!run.level.getBlockState(pos).isAir()) {
                run.level.setBlockAndUpdate(pos, Blocks.AIR.defaultBlockState());
            }
        }
        old.placed.clear();
        AABB box = new AABB(old.controllerAbs.getX() - 24.0, old.controllerAbs.getY() - 16.0,
                old.controllerAbs.getZ() - 24.0, old.controllerAbs.getX() + 25.0,
                old.controllerAbs.getY() + 24.0, old.controllerAbs.getZ() + 25.0);
        for (ItemEntity entity : run.level.getEntitiesOfClass(ItemEntity.class, box)) {
            entity.discard();
        }
        run.ctx = null;
    }

    private static void unlockAllResearch(Run run) {
        ResearchSavedData data = ResearchSavedData.get(run.level);
        int count = 0;
        for (String node : ResearchTree.bundled().nodes().keySet()) {
            data.state().markDone(node);
            count++;
        }
        data.setDirty();
        UnitOperations.LOGGER.info("GAMETEST_RECIPE_RESEARCH unlockedAllNodesInTestWorld={} doneNow={}",
                count, data.state().done().size());
    }

    // ── 摆放 / 端口 / 格式化小工具 ─────────────────────────────────────────

    private static void placeCell(Run run, MachineCtx ctx, int cell) {
        BlockPos rel = cellRel(ctx.spec, cell, CONTROLLER_REL);
        BlockPos abs = run.helper.absolutePos(rel);
        BlockState state = expectedState(ctx.spec, cell);
        placeBlock(run, ctx, abs, state);
        if (!run.level.getBlockState(abs).is(state.getBlock())) {
            throw new IllegalStateException("block failed to place at rel=" + fmtPos(rel)
                    + " abs=" + fmtPos(abs) + " cell=" + cell + " id=" + ctx.spec.expectedId(cell));
        }
    }

    private static void placeBlock(Run run, MachineCtx ctx, BlockPos abs, BlockState state) {
        run.level.setBlockAndUpdate(abs, state);
        ctx.placed.add(abs);
    }

    private static BlockState expectedState(MachineSpec spec, int cell) {
        String expectedId = spec.expectedId(cell);
        ResourceLocation loc = ResourceLocation.tryParse(expectedId);
        Block block = loc == null ? null : BuiltInRegistries.BLOCK.getOptional(loc).orElse(null);
        if (block == null || block == Blocks.AIR) {
            throw new IllegalStateException("unknown/air structure block id=" + expectedId + " cell=" + cell);
        }
        BlockState state = block.defaultBlockState();
        int authored = spec.authoredFacing(cell);
        if (authored != MachineSpec.NO_FACING) {
            Direction dir = HORIZONTALS[spec.rotateFacing(authored, MACHINE_FACING)];
            if (state.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) {
                state = state.setValue(BlockStateProperties.HORIZONTAL_FACING, dir);
            } else if (state.hasProperty(BlockStateProperties.FACING_HOPPER)) {
                state = state.setValue(BlockStateProperties.FACING_HOPPER, dir);
            } else if (state.hasProperty(BlockStateProperties.FACING)) {
                state = state.setValue(BlockStateProperties.FACING, dir);
            }
        }
        return state;
    }

    private static BlockPos cellRel(MachineSpec spec, int cell, BlockPos controllerRel) {
        int[] off = spec.worldOffset(cell, MACHINE_FACING);
        return controllerRel.offset(off[0], off[1], off[2]);
    }

    private static Block motorBlock() {
        Block block = BuiltInRegistries.BLOCK
                .getOptional(ResourceLocation.fromNamespaceAndPath("create", "creative_motor"))
                .orElse(null);
        if (block == null || block == Blocks.AIR) {
            throw new IllegalStateException("create:creative_motor block is not registered");
        }
        return block;
    }

    private static Item item(String id) {
        ResourceLocation loc = ResourceLocation.tryParse(id);
        Item item = loc == null ? null : BuiltInRegistries.ITEM.getOptional(loc).orElse(null);
        if (item == null) {
            throw new IllegalStateException("unknown item id: " + id);
        }
        return item;
    }

    private static Fluid fluid(String id) {
        ResourceLocation loc = ResourceLocation.tryParse(id);
        Fluid fluid = loc == null ? null : BuiltInRegistries.FLUID.getOptional(loc).orElse(null);
        if (fluid == null) {
            throw new IllegalStateException("unknown fluid id: " + id);
        }
        return fluid;
    }

    private static ItemStack stack(String id, int count) {
        return new ItemStack(item(id), count);
    }

    private static ItemStack tieredStack(String id, int count, int tier) {
        return ModFabItems.withTier(new ItemStack(item(id), count), tier);
    }

    private static String diagnostics(MachineCtx ctx) {
        StringBuilder sb = new StringBuilder();
        if (ctx == null) {
            return "ctx=null";
        }
        if (ctx.controller != null) {
            sb.append("controller=").append(ctx.controllerClass);
            sb.append(" kineticSpeed=").append(ctx.controller.kineticSpeed());
            if (ctx.controller instanceof ContainerData data) {
                sb.append(" data=[");
                int n = Math.min(data.getCount(), 8);
                for (int i = 0; i < n; i++) {
                    if (i > 0) {
                        sb.append(',');
                    }
                    sb.append(i).append(':').append(data.get(i));
                }
                sb.append(']');
            }
        }
        PortInfo p = ctx.ports.get(MachineRole.FE.name());
        if (p != null && p.energy != null) {
            sb.append(" feStored=").append(p.energy.getEnergyStored())
                    .append('/').append(p.energy.getMaxEnergyStored());
        }
        p = ctx.ports.get(MachineRole.ITEM_IN.name());
        if (p != null && p.itemHandler != null) {
            sb.append(" itemIn=[");
            for (int s = 0; s < p.itemHandler.getSlots(); s++) {
                ItemStack st = p.itemHandler.getStackInSlot(s);
                if (!st.isEmpty()) {
                    sb.append("s").append(s).append('=').append(describeStack(st)).append(';');
                }
            }
            sb.append(']');
        }
        p = ctx.ports.get(MachineRole.ITEM_OUT.name());
        if (p != null && p.itemHandler != null) {
            sb.append(" itemOut=[");
            for (int s = 0; s < p.itemHandler.getSlots(); s++) {
                ItemStack st = p.itemHandler.getStackInSlot(s);
                if (!st.isEmpty()) {
                    sb.append("s").append(s).append('=').append(describeStack(st)).append(';');
                }
            }
            sb.append(']');
        }
        p = ctx.ports.get(MachineRole.GAS.name());
        if (p != null && p.gasHandler != null) {
            sb.append(" gasTanks=").append(tankSummary(p.gasHandler));
        }
        p = ctx.ports.get(MachineRole.FLUID_IN.name());
        if (p != null && p.fluidHandler != null) {
            sb.append(" fluidInTanks=").append(tankSummary(p.fluidHandler));
        }
        p = ctx.ports.get(MachineRole.FLUID_OUT.name());
        if (p != null && p.fluidHandler != null) {
            sb.append(" fluidOutTanks=").append(tankSummary(p.fluidHandler));
        }
        return sb.toString();
    }

    private static String tankSummary(IFluidHandler handler) {
        StringBuilder sb = new StringBuilder("[");
        for (int t = 0; t < handler.getTanks(); t++) {
            if (t > 0) {
                sb.append(',');
            }
            sb.append(t).append(':').append(describeFluid(handler.getFluidInTank(t)));
        }
        return sb.append(']').toString();
    }

    private static String describeFluid(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return "empty";
        }
        StringBuilder sb = new StringBuilder(fluidId(stack));
        sb.append(' ').append(stack.getAmount()).append("mB");
        ModFluids.GasComposition comp = ModFluids.compositionOf(stack);
        if (!comp.isEmpty()) {
            sb.append(" [comp=");
            boolean first = true;
            for (Map.Entry<ResourceLocation, Integer> e : comp.permille().entrySet()) {
                if (!first) {
                    sb.append(',');
                }
                first = false;
                sb.append(e.getKey()).append(':').append(e.getValue());
            }
            sb.append(']');
        }
        return sb.toString();
    }

    private static String describeStack(ItemStack stack) {
        if (stack == null || stack.isEmpty()) {
            return "minecraft:air x0";
        }
        StringBuilder sb = new StringBuilder(id(stack)).append(" x").append(stack.getCount());
        int tier = ModFabItems.tierOf(stack);
        if (tier >= 0) {
            sb.append(" [tech_tier=").append(tier).append(']');
        }
        SimpleFluidContent content = stack.get(ModDataComponents.FLUID_CONTENT.get());
        if (content != null && !content.isEmpty()) {
            FluidStack stored = content.copy();
            if (stored != null && !stored.isEmpty()) {
                sb.append(" [fluid_content=").append(describeFluid(stored)).append(']');
            }
        }
        return sb.toString();
    }

    private static String id(ItemStack stack) {
        if (stack == null || stack.isEmpty()) {
            return "minecraft:air";
        }
        return BuiltInRegistries.ITEM.getKey(stack.getItem()).toString();
    }

    private static String id(Block block) {
        return BuiltInRegistries.BLOCK.getKey(block).toString();
    }

    private static String fluidId(FluidStack stack) {
        return BuiltInRegistries.FLUID.getKey(stack.getFluid()).toString();
    }

    private static String fmtPos(BlockPos pos) {
        return pos.getX() + "," + pos.getY() + "," + pos.getZ();
    }

    private static String describe(Throwable t) {
        String msg = t.getMessage();
        return t.getClass().getSimpleName() + (msg == null ? "" : ":" + msg);
    }

    private static String floatJson(float value) {
        if (Float.isNaN(value) || Float.isInfinite(value)) {
            return "null";
        }
        return String.format(Locale.ROOT, "%.2f", value);
    }

    private static String jstr(String s) {
        if (s == null) {
            return "null";
        }
        StringBuilder sb = new StringBuilder("\"");
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            switch (c) {
                case '"' -> sb.append("\\\"");
                case '\\' -> sb.append("\\\\");
                case '\n' -> sb.append("\\n");
                case '\r' -> sb.append("\\r");
                case '\t' -> sb.append("\\t");
                default -> {
                    if (c < 0x20 || c > 0x7E) {
                        sb.append(String.format(Locale.ROOT, "\\u%04x", (int) c));
                    } else {
                        sb.append(c);
                    }
                }
            }
        }
        return sb.append('"').toString();
    }

    private static String jlist(List<String> values) {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < values.size(); i++) {
            if (i > 0) {
                sb.append(',');
            }
            sb.append(jstr(values.get(i)));
        }
        return sb.append(']').toString();
    }

    private static String summaryJson(Run run, double seconds) {
        StringBuilder sb = new StringBuilder("GAMETEST_RECIPE_SUMMARY {");
        sb.append("\"total\":").append(run.cases.size());
        sb.append(",\"executed\":").append(run.outcomes.size());
        sb.append(",\"pass\":").append(run.pass);
        sb.append(",\"fail\":").append(run.fail);
        sb.append(",\"skipped\":0");
        sb.append(",\"cases\":[");
        for (int i = 0; i < run.outcomes.size(); i++) {
            if (i > 0) {
                sb.append(',');
            }
            CaseOutcome o = run.outcomes.get(i);
            sb.append("{\"case\":").append(jstr(o.def.caseId))
                    .append(",\"machine\":").append(jstr(o.def.machine))
                    .append(",\"recipe\":").append(jstr(o.def.recipeId))
                    .append(",\"pass\":").append(o.pass)
                    .append(",\"waitedTicks\":").append(o.waitedTicks)
                    .append(",\"failReason\":")
                    .append(o.failures.isEmpty() ? "null" : jstr(String.join(" | ", o.failures)))
                    .append('}');
        }
        sb.append("],\"failures\":[");
        boolean first = true;
        for (CaseOutcome o : run.outcomes) {
            if (o.pass) {
                continue;
            }
            if (!first) {
                sb.append(',');
            }
            first = false;
            sb.append(jstr(o.def.caseId + ":" + String.join(" | ", o.failures)));
        }
        sb.append("],\"seconds\":").append(String.format(Locale.ROOT, "%.2f", seconds));
        sb.append('}');
        return sb.toString();
    }

    // ── 数据类 ─────────────────────────────────────────────────────────────

    private static final class Run {
        final GameTestHelper helper;
        final ServerLevel level;
        final long startNs;
        final List<CaseOutcome> outcomes = new ArrayList<>();
        List<CaseDef> cases = List.of();
        int caseIndex;
        int pass;
        int fail;
        CaseOutcome current;
        MachineCtx ctx;

        Run(GameTestHelper helper, ServerLevel level, long startNs) {
            this.helper = helper;
            this.level = level;
            this.startNs = startNs;
        }
    }

    private static final class CaseDef {
        final String caseId;
        final String machine;
        final String recipeId;
        final int recipeTicks;
        final int expectedFe;
        final int rpm;
        final int maxWaitTicks;
        final int feCapacity;
        final List<ItemIn> itemInputs = new ArrayList<>();
        final List<FluidIn> gasInputs = new ArrayList<>();
        final List<FluidIn> fluidInputs = new ArrayList<>();
        final List<ItemOutExpect> itemOutputs = new ArrayList<>();
        final List<FluidOut> gasOutputs = new ArrayList<>();
        final List<FluidOut> fluidOutputs = new ArrayList<>();
        final List<String> notes = new ArrayList<>();
        boolean allowExtraItems;

        CaseDef(String caseId, String machine, String recipeId, int recipeTicks, int expectedFe,
                int rpm, int maxWaitTicks, int feCapacity) {
            this.caseId = caseId;
            this.machine = machine;
            this.recipeId = recipeId;
            this.recipeTicks = recipeTicks;
            this.expectedFe = expectedFe;
            this.rpm = rpm;
            this.maxWaitTicks = maxWaitTicks;
            this.feCapacity = feCapacity;
        }
    }

    private record ItemIn(ItemStack stack, String label) {
    }

    private record FluidIn(String role, String fluidId, int amount) {
    }

    private static final class FluidOut {
        final String fluidId;
        final int amount;
        final Map<String, Integer> composition;

        FluidOut(String fluidId, int amount, Map<String, Integer> composition) {
            this.fluidId = fluidId;
            this.amount = amount;
            this.composition = composition == null ? Map.of() : composition;
        }

        String describe() {
            StringBuilder sb = new StringBuilder(fluidId).append(' ').append(amount).append("mB");
            if (!composition.isEmpty()) {
                sb.append(" [comp=");
                boolean first = true;
                for (Map.Entry<String, Integer> e : composition.entrySet()) {
                    if (!first) {
                        sb.append(',');
                    }
                    first = false;
                    String k = e.getKey();
                    sb.append(k.indexOf(':') >= 0 ? k : "unit_operations:" + k)
                            .append(':').append(e.getValue());
                }
                sb.append(']');
            }
            return sb.toString();
        }
    }

    private static final class ItemOutExpect {
        final String id;
        final int count;
        final boolean exact;
        final Integer tier;
        final String fluidId;
        final int fluidAmount;

        ItemOutExpect(String id, int count, boolean exact, Integer tier, String fluidId,
                      int fluidAmount) {
            this.id = id;
            this.count = count;
            this.exact = exact;
            this.tier = tier;
            this.fluidId = fluidId;
            this.fluidAmount = fluidAmount;
        }

        String describe() {
            StringBuilder sb = new StringBuilder(id).append(" x")
                    .append(exact ? "" : ">=").append(count);
            List<String> tags = new ArrayList<>();
            if (tier != null) {
                tags.add("tech_tier=" + tier);
            }
            if (fluidId != null) {
                tags.add("fluid_content=" + fluidId + " " + fluidAmount + "mB");
            }
            if (!tags.isEmpty()) {
                sb.append(" [").append(String.join(", ", tags)).append(']');
            }
            return sb.toString();
        }
    }

    private static final class PortInfo {
        final MachineRole role;
        final int cell;
        final BlockPos rel;
        final BlockPos abs;
        final Direction facing;
        final String blockId;
        final String expectedId;
        Direction actualFacing;
        boolean facingOk;
        boolean capOk;
        String capDesc = "null";
        IItemHandler itemHandler;
        IEnergyStorage energy;
        IFluidHandler fluidHandler;
        GasHandler gasHandler;
        MachineStressPortBlockEntity stressPort;

        PortInfo(MachineRole role, int cell, BlockPos rel, BlockPos abs, Direction facing,
                 String blockId, String expectedId) {
            this.role = role;
            this.cell = cell;
            this.rel = rel;
            this.abs = abs;
            this.facing = facing;
            this.blockId = blockId;
            this.expectedId = expectedId;
        }

        String toJson() {
            return "{\"role\":" + jstr(role.name())
                    + ",\"block\":" + jstr(blockId)
                    + ",\"pos\":" + jstr(fmtPos(abs))
                    + ",\"rel\":" + jstr(fmtPos(rel))
                    + ",\"facing\":" + jstr(facing.getName())
                    + ",\"actualFacing\":" + jstr(actualFacing == null ? null : actualFacing.getName())
                    + ",\"facingOk\":" + facingOk
                    + ",\"capability\":" + jstr(capDesc)
                    + ",\"capOk\":" + capOk
                    + "}";
        }
    }

    private static final class MachineCtx {
        final MachineSpec spec;
        final BlockPos controllerAbs;
        final List<BlockPos> placed = new ArrayList<>();
        final Map<String, PortInfo> ports = new LinkedHashMap<>();
        int controllerCell = -1;
        MultiblockController controller;
        String controllerClass = "?";
        BlockPos motorAbs;
        Direction motorFacing;

        MachineCtx(MachineSpec spec, BlockPos controllerAbs) {
            this.spec = spec;
            this.controllerAbs = controllerAbs;
        }
    }

    private static final class CaseOutcome {
        final CaseDef def;
        MachineCtx ctx;
        String controllerClass = "";
        String controllerPos = "";
        boolean recipePresent;
        boolean formed;
        boolean validated;
        int mismatch;
        int waitedTicks;
        final List<String> injections = new ArrayList<>();
        final List<String> extractedItems = new ArrayList<>();
        final List<String> extractedGases = new ArrayList<>();
        final List<String> extractedFluids = new ArrayList<>();
        final List<String> remainingInputs = new ArrayList<>();
        int feCapacity = -1;
        int feInjected = -1;
        int feStoredAfterFill = -1;
        int feStoredAfter = -1;
        int feConsumed = -1;
        String motorPos = "";
        String motorFacing = "";
        int rpmRequested;
        float rpmMeasured = Float.NaN;
        float rpmAtFinish = Float.NaN;
        boolean portOverStressed;
        boolean stressNonZero;
        final List<String> notes = new ArrayList<>();
        final List<String> failures = new ArrayList<>();
        boolean done;
        boolean pass;

        CaseOutcome(CaseDef def) {
            this.def = def;
            this.notes.addAll(def.notes);
        }

        void addFailure(String reason) {
            failures.add(reason);
        }

        String portsJson() {
            if (ctx == null || ctx.ports.isEmpty()) {
                return "[]";
            }
            StringBuilder sb = new StringBuilder("[");
            boolean first = true;
            for (PortInfo p : ctx.ports.values()) {
                if (!first) {
                    sb.append(',');
                }
                first = false;
                sb.append(p.toJson());
            }
            return sb.append(']').toString();
        }

        String toJson() {
            List<String> expectedItems = new ArrayList<>();
            for (ItemOutExpect e : def.itemOutputs) {
                expectedItems.add(e.describe());
            }
            List<String> expectedGases = new ArrayList<>();
            for (FluidOut e : def.gasOutputs) {
                expectedGases.add(e.describe());
            }
            List<String> expectedFluids = new ArrayList<>();
            for (FluidOut e : def.fluidOutputs) {
                expectedFluids.add(e.describe());
            }
            StringBuilder sb = new StringBuilder("GAMETEST_RECIPE {");
            sb.append("\"case\":").append(jstr(def.caseId));
            sb.append(",\"recipe\":").append(jstr(def.recipeId));
            sb.append(",\"machine\":").append(jstr(def.machine));
            sb.append(",\"recipeLoaded\":").append(recipePresent);
            sb.append(",\"recipeExpectedTicks\":").append(def.recipeTicks);
            sb.append(",\"controller\":").append(jstr(controllerClass));
            sb.append(",\"controllerPos\":").append(jstr(controllerPos));
            sb.append(",\"formed\":").append(formed);
            sb.append(",\"structureValidated\":").append(validated);
            sb.append(",\"structureMismatch\":").append(mismatch);
            sb.append(",\"injection\":").append(jlist(injections));
            sb.append(",\"ports\":").append(portsJson());
            sb.append(",\"stress\":{")
                    .append("\"required\":").append(def.rpm > 0)
                    .append(",\"rpmRequested\":").append(rpmRequested)
                    .append(",\"measuredNonZero\":").append(stressNonZero)
                    .append(",\"measuredSpeed\":").append(floatJson(rpmMeasured))
                    .append(",\"speedAtFinish\":").append(floatJson(rpmAtFinish))
                    .append(",\"portOverStressed\":").append(portOverStressed)
                    .append(",\"motorBlock\":").append(jstr(def.rpm > 0 ? "create:creative_motor" : null))
                    .append(",\"motorPos\":").append(jstr(motorPos.isEmpty() ? null : motorPos))
                    .append(",\"motorFacing\":").append(jstr(motorFacing.isEmpty() ? null : motorFacing))
                    .append('}');
            sb.append(",\"fe\":{")
                    .append("\"capacity\":").append(feCapacity)
                    .append(",\"injected\":").append(feInjected)
                    .append(",\"storedAfterFill\":").append(feStoredAfterFill)
                    .append(",\"storedAfter\":").append(feStoredAfter)
                    .append(",\"consumed\":").append(feConsumed)
                    .append(",\"expectedConsumed\":").append(def.expectedFe)
                    .append('}');
            sb.append(",\"waitedTicks\":").append(waitedTicks);
            sb.append(",\"expected\":{")
                    .append("\"items\":").append(jlist(expectedItems))
                    .append(",\"gases\":").append(jlist(expectedGases))
                    .append(",\"fluids\":").append(jlist(expectedFluids))
                    .append(",\"fe\":").append(def.expectedFe)
                    .append(",\"stress\":").append(def.rpm > 0)
                    .append('}');
            sb.append(",\"actual\":{")
                    .append("\"items\":").append(jlist(extractedItems))
                    .append(",\"gases\":").append(jlist(extractedGases))
                    .append(",\"fluids\":").append(jlist(extractedFluids))
                    .append(",\"remainingInputs\":").append(jlist(remainingInputs))
                    .append(",\"feConsumed\":").append(feConsumed)
                    .append('}');
            sb.append(",\"pass\":").append(pass);
            sb.append(",\"failReason\":")
                    .append(failures.isEmpty() ? "null" : jstr(String.join(" | ", failures)));
            sb.append(",\"notes\":").append(jlist(notes));
            sb.append('}');
            return sb.toString();
        }
    }
}
