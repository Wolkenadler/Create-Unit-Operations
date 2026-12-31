/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.dev.gametest;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.block.ProcessStationBlockEntity;
import com.rog.unit_operations.blockentity.ChemicalReactionPoolBlockEntity;
import com.rog.unit_operations.blockentity.ChemistryPoolBlockEntity;
import com.rog.unit_operations.blockentity.GasMachineBlockEntity;
import com.rog.unit_operations.blockentity.MagneticPressBlockEntity;
import com.rog.unit_operations.blockentity.MinicomputerTerminalBlockEntity;
import com.rog.unit_operations.blockentity.ResearchTerminalBlockEntity;
import com.rog.unit_operations.blockentity.SortingTableBlockEntity;
import com.rog.unit_operations.bootstrap.ModDataComponents;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MachineSpecs;
import com.rog.unit_operations.multiblock.MultiblockController;
import com.rog.unit_operations.recipe.ChemistryPoolRecipe;
import com.rog.unit_operations.recipe.ElectrolysisGasRecipe;
import com.rog.unit_operations.recipe.ElectrolysisRefiningRecipe;
import com.rog.unit_operations.recipe.MachineRecipe;
import com.rog.unit_operations.recipe.MagneticPressRecipe;
import com.rog.unit_operations.recipe.ModRecipes;
import com.rog.unit_operations.recipe.ProcessStationRecipe;
import com.rog.unit_operations.recipe.SortingRecipe;
import com.rog.unit_operations.research.ResearchSavedData;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Vec3i;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.SimpleFluidContent;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.IItemHandlerModifiable;
import net.neoforged.neoforge.items.ItemHandlerHelper;
import net.neoforged.neoforge.items.ItemStackHandler;

import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Optional;

/**
 * <b>50 台多方块机器的真实物品端口能力实测</b>（无头 GameTestServer，dev-only，不进 jar）。
 *
 * <p>每个 {@link MachineSpecs#ALL} 机器都在同一块 64×24×64 空场地（{@code item_port_arena}）
 * 里按 {@code machineFacing = NORTH} 用真实方块状态摆出，控制器放在相对 (32,8,32)：
 * <ol>
 *   <li><b>未成型门控</b>：先少摆一个非端口结构格（优先 SHELL/FRAME/GLASS/CORE）→ 等 4 tick →
 *       断言 {@code isStructureFormed()==false} 且该机 ITEM_IN / ITEM_OUT 口六个方向
 *       {@code level.getCapability(Capabilities.ItemHandler.BLOCK, ...)} 全为 null；</li>
 *   <li><b>成型</b>：补回缺格 → 排结构核对 → 等 4 tick → 断言成型且 mismatch=0；</li>
 *   <li><b>端口能力</b>：通过真实 {@code level.getCapability(...)} 查询（不直接调 controller）：
 *       仅端口 FACING 朝外面非 null，其余五面为 null；控制器自身六面为 null；</li>
 *   <li><b>ITEM_IN</b>：槽数 / 槽上限 &gt; 0；插入前后 {@code extractItem} 全槽恒空；
 *       候选物品优先取该机配方的 item input（含 tag / 气瓶组件展开），handler
 *       {@code isItemValid} 不认再遍历注册物品表；simulate 与真实 insert 后控制器输入库存有该物品；
 *       若全部候选都不被接收，记录明确发现 {@code NO_ACCEPTABLE_ITEM}（不静默跳过）；
 *       <b>连续投料回归（2026-12-30）</b>：首件之后还要能继续进 —— 同种第 2 件
 *       （simulate+real）、可接受异种第 2 种、填满首件槽后用
 *       {@code ItemHandlerHelper.insertItemStacked} 溢出到第二空槽（两池
 *       {@code BasinInventory} “同物品只能占一格”修复的回归）、到堆叠上限仍拒、
 *       全槽皆不认的探测物仍原样退回；1 格输入视图跳过溢出/异种断言（被首件占着拒绝是合法的）；</li>
 *   <li><b>ITEM_OUT</b>：槽数 / 槽上限 &gt; 0；空输出 extract 为空；所有槽 insert 原样退回；
 *       通过控制器公开 getter / 反射把测试物品放进输出库存，再从输出口 capability
 *       {@code extractItem(..., false)} 取出并核对（不能安全注入的类记录 EXTRACT_NOT_VERIFIED）。</li>
 * </ol>
 * 结果以单行 JSON 写日志：{@code GAMETEST_MACHINE} / {@code GAMETEST_PORT} /
 * {@code GAMETEST_SUMMARY}；任一门禁 / 端口失败会在结尾 {@code helper.fail}，
 * GameTestServer 退出码 = 失败 required 测试数。
 */
@GameTestHolder(UnitOperations.MODID)
@PrefixGameTestTemplate(false)
public final class ItemPortGameTests {

    private static final String ARENA_TEMPLATE = "item_port_arena";
    private static final int ARENA_X = 64;
    private static final int ARENA_Y = 24;
    private static final int ARENA_Z = 64;
    private static final int MACHINE_FACING = MachineSpec.NORTH;
    private static final BlockPos CONTROLLER_REL = new BlockPos(32, 8, 32);
    private static final int WAIT_TICKS = 4;
    private static final Direction[] HORIZONTALS = {
            Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST
    };

    private ItemPortGameTests() {
    }

    @GameTest(template = ARENA_TEMPLATE, timeoutTicks = 12000)
    public static void item_ports_all_machines(GameTestHelper helper) {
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
        List<MachineSpec> specs = MachineSpecs.ALL;
        int itemInMachines = 0;
        int itemOutMachines = 0;
        for (MachineSpec spec : specs) {
            if (spec.findCellByRole(MachineRole.ITEM_IN) >= 0) {
                itemInMachines++;
            }
            if (spec.findCellByRole(MachineRole.ITEM_OUT) >= 0) {
                itemOutMachines++;
            }
        }
        if (specs.size() != 50 || itemInMachines != 48 || itemOutMachines != 47) {
            helper.fail("spec census mismatch: specs=" + specs.size()
                    + " itemInMachines=" + itemInMachines
                    + " itemOutMachines=" + itemOutMachines);
            return;
        }
        Run run = new Run(helper, level, specs, startNs, itemInMachines, itemOutMachines);
        UnitOperations.LOGGER.info("GAMETEST_PORTS_START specs={} itemInMachines={} itemOutMachines={} "
                        + "arena={}x{}x{} machineFacing=NORTH waitTicks={}",
                specs.size(), itemInMachines, itemOutMachines, ARENA_X, ARENA_Y, ARENA_Z, WAIT_TICKS);
        beginMachine(run, 0);
    }

    // ── 流程 ─────────────────────────────────────────────────────────────────

    private static void beginMachine(Run run, int index) {
        run.index = index;
        try {
            clearCurrent(run);
            if (index >= run.specs.size()) {
                finish(run);
                return;
            }
            MachineSpec spec = run.specs.get(index);
            MachineContext ctx = prepareMachine(run, spec);
            run.ctx = ctx;
            run.helper.runAfterDelay(WAIT_TICKS, () -> {
                try {
                    phaseUnformed(run, ctx);
                } catch (Throwable t) {
                    onPhaseCrash(run, ctx, "unformed", t);
                }
            });
        } catch (Throwable t) {
            MachineSpec spec = run.specs.get(index);
            MachineContext ctx = run.ctx;
            if (ctx != null && ctx.spec == spec) {
                ctx.setupFailures.add("prepare_exception:" + describe(t));
                UnitOperations.LOGGER.error("GAMETEST_EXCEPTION machine={} phase=prepare", spec.id(), t);
                emitMachine(run, ctx);
            } else {
                run.stats.failures.add(spec.id() + ":prepare_exception:" + describe(t));
                UnitOperations.LOGGER.error("GAMETEST_EXCEPTION machine={} phase=prepare", spec.id(), t);
            }
            beginMachine(run, index + 1);
        }
    }

    private static MachineContext prepareMachine(Run run, MachineSpec spec) {
        MachineContext ctx = new MachineContext(spec, run.helper.absolutePos(CONTROLLER_REL));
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
            throw new IllegalStateException("machine does not fit arena: bounds rel x[" + minX + "," + maxX
                    + "] y[" + minY + "," + maxY + "] z[" + minZ + "," + maxZ + "]");
        }
        int missing = -1;
        for (MachineRole pref : new MachineRole[] {
                MachineRole.SHELL, MachineRole.FRAME, MachineRole.GLASS, MachineRole.CORE}) {
            for (int c = 0; c < spec.cellCount(); c++) {
                if (spec.role(c) == pref && !spec.isIgnored(c)
                        && !MachineSpec.AIR_ID.equals(spec.expectedId(c))) {
                    missing = c;
                    break;
                }
            }
            if (missing >= 0) {
                break;
            }
        }
        if (missing < 0) {
            throw new IllegalStateException("no non-port structural cell available for missing-cell gate");
        }
        ctx.setMissing(missing, cellRel(spec, missing, CONTROLLER_REL));

        // 控制器先摆（端口 onPlace 即可反查到它；BE 也更早存在）。
        placeCell(run, ctx, ctx.controllerCell);
        for (int c = 0; c < spec.cellCount(); c++) {
            if (c == ctx.controllerCell || c == missing || spec.isIgnored(c)
                    || spec.role(c) == MachineRole.AIR) {
                continue;
            }
            if (MachineSpec.AIR_ID.equals(spec.expectedId(c))) {
                continue;
            }
            placeCell(run, ctx, c);
        }
        BlockEntity be = run.level.getBlockEntity(ctx.controllerAbs);
        ctx.controllerClass = be == null ? "null" : be.getClass().getSimpleName();
        if (!(be instanceof MultiblockController controller)) {
            throw new IllegalStateException("controller BE missing or not MultiblockController at "
                    + ctx.controllerAbs.toShortString() + " class=" + ctx.controllerClass);
        }
        ctx.controller = controller;
        if (!controller.spec().id().equals(spec.id())) {
            ctx.setupFailures.add("controller_spec_mismatch:" + controller.spec().id());
        }
        controller.scheduleStructureValidation();
        UnitOperations.LOGGER.info("GAMETEST_SETUP machine={} controller={} cells={} placed={} "
                        + "missingCell={} missingRole={} missingId={}",
                spec.id(), ctx.controllerClass, spec.cellCount(), ctx.placed.size(),
                ctx.missingCell, ctx.missingRole, ctx.missingId);
        return ctx;
    }

    private static void phaseUnformed(Run run, MachineContext ctx) {
        boolean formed = ctx.controller.isStructureFormed();
        boolean missingIsAir = run.level.getBlockState(ctx.missingAbs).isAir();
        boolean portsNull = true;
        for (MachineRole role : new MachineRole[] {MachineRole.ITEM_IN, MachineRole.ITEM_OUT}) {
            int cell = ctx.spec.findCellByRole(role);
            if (cell < 0) {
                continue;
            }
            BlockPos portAbs = run.helper.absolutePos(cellRel(ctx.spec, cell, CONTROLLER_REL));
            for (Direction side : Direction.values()) {
                IItemHandler h = run.level.getCapability(Capabilities.ItemHandler.BLOCK, portAbs, side);
                if (h != null) {
                    portsNull = false;
                    ctx.setupFailures.add("unformed_capability_not_null:" + role + ":" + side);
                }
            }
        }
        ctx.unformedGatePass = !formed && missingIsAir && portsNull;
        if (formed) {
            ctx.setupFailures.add("unformed_gate:isStructureFormed=true");
        }
        if (!missingIsAir) {
            ctx.setupFailures.add("unformed_gate:missing_cell_not_air");
        }
        // 补回缺格 → 排结构核对 → 等成型。
        run.level.setBlockAndUpdate(ctx.missingAbs, expectedState(ctx.spec, ctx.missingCell));
        ctx.placed.add(ctx.missingAbs);
        ctx.controller.scheduleStructureValidation();
        run.helper.runAfterDelay(WAIT_TICKS, () -> {
            try {
                phaseFormed(run, ctx);
            } catch (Throwable t) {
                onPhaseCrash(run, ctx, "formed", t);
            }
        });
    }

    private static void phaseFormed(Run run, MachineContext ctx) {
        boolean formed = ctx.controller.isStructureFormed();
        boolean validated = ctx.controller.structureValidated();
        int mismatch = ctx.controller.structureMismatchCount();
        ctx.formedGatePass = formed && validated && mismatch == 0;
        if (!formed) {
            ctx.setupFailures.add("formed_gate:isStructureFormed=false mismatch=" + mismatch);
        }
        if (!validated) {
            ctx.setupFailures.add("formed_gate:structureValidated=false");
        }
        if (mismatch != 0) {
            ctx.setupFailures.add("formed_gate:mismatchCount=" + mismatch);
        }
        boolean controllerCapNull = true;
        for (Direction side : Direction.values()) {
            if (run.level.getCapability(Capabilities.ItemHandler.BLOCK, ctx.controllerAbs, side) != null) {
                controllerCapNull = false;
                ctx.setupFailures.add("controller_item_capability_nonnull:" + side);
            }
        }
        ctx.controllerCapPass = controllerCapNull;

        int inCell = ctx.spec.findCellByRole(MachineRole.ITEM_IN);
        if (inCell >= 0) {
            ctx.in = checkInput(run, ctx, inCell);
        } else {
            ctx.in = absentResult("ITEM_IN", "spec_has_no_ITEM_IN_role");
        }
        int outCell = ctx.spec.findCellByRole(MachineRole.ITEM_OUT);
        if (outCell >= 0) {
            ctx.out = checkOutput(run, ctx, outCell);
        } else {
            ctx.out = absentResult("ITEM_OUT", "spec_has_no_ITEM_OUT_role");
        }
        emitMachine(run, ctx);
        beginMachine(run, run.index + 1);
    }

    private static void onPhaseCrash(Run run, MachineContext ctx, String phase, Throwable t) {
        UnitOperations.LOGGER.error("GAMETEST_EXCEPTION machine={} phase={}", ctx.spec.id(), phase, t);
        if (!ctx.logged) {
            ctx.setupFailures.add("exception_in_" + phase + ":" + describe(t));
            emitMachine(run, ctx);
        }
        beginMachine(run, run.index + 1);
    }

    private static void finish(Run run) {
        clearCurrent(run);
        Stats s = run.stats;
        double seconds = (System.nanoTime() - run.startNs) / 1_000_000_000.0;
        String summary = "GAMETEST_SUMMARY {"
                + "\"machines\":" + s.totalMachines
                + ",\"machinesPass\":" + s.machinesPass
                + ",\"machinesFail\":" + s.machinesFail
                + ",\"setupFailures\":" + s.setupFailures
                + ",\"itemInMachines\":" + s.totalIn
                + ",\"itemInPass\":" + s.inPass
                + ",\"itemInFail\":" + s.inFail
                + ",\"itemInFindings\":" + s.inFinding
                + ",\"itemOutMachines\":" + s.totalOut
                + ",\"itemOutPass\":" + s.outPass
                + ",\"itemOutFail\":" + s.outFail
                + ",\"itemOutFindings\":" + s.outFinding
                + ",\"extractNotVerified\":" + jlist(s.extractNotVerified)
                + ",\"noAcceptableItem\":" + jlist(s.noAcceptableItem)
                + ",\"failures\":" + jlist(s.failures)
                + ",\"findings\":" + jlist(s.findings)
                + ",\"seconds\":" + String.format(Locale.ROOT, "%.1f", seconds)
                + "}";
        UnitOperations.LOGGER.info("{}", summary);
        boolean failed = !s.failures.isEmpty() || s.setupFailures > 0
                || s.inFail > 0 || s.outFail > 0 || s.machinesFail > 0;
        if (failed) {
            run.helper.fail("item port GameTest failures: setup=" + s.setupFailures
                    + " inFail=" + s.inFail + " outFail=" + s.outFail
                    + " machinesFail=" + s.machinesFail + " (see GAMETEST_FAIL lines)");
        } else {
            run.helper.succeed();
        }
    }

    private static void clearCurrent(Run run) {
        MachineContext old = run.ctx;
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
        AABB box = new AABB(ctxX(old.controllerAbs) - 48.0, old.controllerAbs.getY() - 16.0,
                old.controllerAbs.getZ() - 48.0, old.controllerAbs.getX() + 49.0,
                old.controllerAbs.getY() + 32.0, old.controllerAbs.getZ() + 49.0);
        for (ItemEntity entity : run.level.getEntitiesOfClass(ItemEntity.class, box)) {
            entity.discard();
        }
        run.ctx = null;
    }

    private static int ctxX(BlockPos pos) {
        return pos.getX();
    }

    // ── 物品口实测 ───────────────────────────────────────────────────────────

    private static PortResult checkInput(Run run, MachineContext ctx, int cell) {
        PortResult r = new PortResult("ITEM_IN", true, -1);
        try {
            PortSite site = portSite(run, ctx, cell, r);
            if (site == null) {
                r.status = "FAIL";
                return r;
            }
            int slots = site.handler.getSlots();
            r.slots = slots;
            if (slots <= 0) {
                r.failures.add("input_slots_zero");
            }
            measureSlotLimits(site.handler, slots, r, "input");
            r.extractEmptyBefore = checkExtractEmpty(site.handler, slots, "input_extract_before", r.failures);

            List<Candidate> recipeCandidates = recipeCandidates(run, ctx);
            r.candidateCountRecipe = recipeCandidates.size();
            Found found = findAcceptable(site.handler, slots, recipeCandidates);
            if (found == null) {
                List<Candidate> registry = registryCandidates(run);
                r.candidateCountRegistry = registry.size();
                found = findAcceptable(site.handler, slots, registry);
            }
            if (found == null && ctx.controller instanceof SortingTableBlockEntity) {
                // 分选机输入过滤走 SortingTableBlockEntity.findRecipe -> ResearchRecipes.find：
                // 未解锁研究节点 sorting_table 时 stone_grit 配方被科研门禁拦住（视作不存在），
                // 新世界 / 无研究进度下输入口会拒收所有物品。这里在测试夹具里标记该节点已完成，
                // 模拟「玩家已解锁分选摇床」后的端口语义；未解锁时的现象记入 notes。
                r.notes.add("NO_ACCEPTABLE_ITEM_BEFORE_RESEARCH_UNLOCK: sorting_table input recipe is gated by research node sorting_table");
                ResearchSavedData data = ResearchSavedData.get(run.level);
                data.state().markDone("sorting_table");
                data.setDirty();
                r.notes.add("test_fixture_unlocked_research_node:sorting_table");
                found = findAcceptable(site.handler, slots, recipeCandidates(run, ctx));
                if (found == null) {
                    found = findAcceptable(site.handler, slots, registryCandidates(run));
                }
                if (found != null) {
                    r.notes.add("accepted_after_research_unlock:" + found.source);
                }
            }
            if (found == null) {
                r.notes.add("NO_ACCEPTABLE_ITEM: capability reachable, slots=" + slots
                        + ", recipeCandidates=" + r.candidateCountRecipe
                        + ", registryItemsTried=" + r.candidateCountRegistry);
                r.extractEmptyAfter = r.extractEmptyBefore;
                r.status = "FINDING_NO_ACCEPTABLE_ITEM";
                return r;
            }
            r.item = id(found.stack);
            r.itemSource = found.source;
            r.insertedSlot = found.slot;
            if (!site.handler.getStackInSlot(found.slot).isEmpty()) {
                r.notes.add("input_slot_not_empty_before_insert:slot" + found.slot);
            }
            ItemStack one = found.stack.copyWithCount(1);
            ItemStack sim = site.handler.insertItem(found.slot, one.copy(), true);
            r.simRemainder = sim.getCount();
            if (!sim.isEmpty()) {
                r.failures.add("insert_simulate_remainder=" + stackStr(sim));
            }
            if (!site.handler.getStackInSlot(found.slot).isEmpty()) {
                r.failures.add("insert_simulate_mutated_inventory");
            }
            ItemStack realRem = site.handler.insertItem(found.slot, one.copy(), false);
            r.realRemainder = realRem.getCount();
            if (!realRem.isEmpty()) {
                r.failures.add("insert_real_remainder=" + stackStr(realRem));
            }
            int stored = 0;
            for (int s = 0; s < slots; s++) {
                ItemStack st = site.handler.getStackInSlot(s);
                if (sameItem(st, found.stack)) {
                    stored += st.getCount();
                }
            }
            r.storedCount = stored;
            if (stored <= 0) {
                r.failures.add("inserted_item_not_in_controller_input");
            }
            IItemHandler direct = ctx.controller.inputItems();
            boolean directFound = false;
            if (direct != null) {
                for (int s = 0; s < direct.getSlots(); s++) {
                    if (sameItem(direct.getStackInSlot(s), found.stack)) {
                        directFound = true;
                        break;
                    }
                }
            }
            if (!directFound) {
                r.failures.add("controller_input_view_missing_inserted_item");
            }
            boolean afterSim = true;
            for (int s = 0; s < slots; s++) {
                ItemStack ex = site.handler.extractItem(s, 1, true);
                if (!ex.isEmpty()) {
                    afterSim = false;
                    r.failures.add("input_extract_after_simulate_nonempty:slot" + s + "=" + stackStr(ex));
                }
            }
            boolean afterReal = true;
            for (int s = 0; s < slots; s++) {
                ItemStack ex = site.handler.extractItem(s, 1, false);
                if (!ex.isEmpty()) {
                    afterReal = false;
                    r.failures.add("input_extract_after_real_nonempty:slot" + s + "=" + stackStr(ex));
                }
            }
            r.extractEmptyAfter = afterSim && afterReal;
            int storedAfter = 0;
            for (int s = 0; s < slots; s++) {
                ItemStack st = site.handler.getStackInSlot(s);
                if (sameItem(st, found.stack)) {
                    storedAfter += st.getCount();
                }
            }
            if (storedAfter != stored) {
                r.failures.add("inserted_item_changed_by_extract_attempts:before=" + stored
                        + " after=" + storedAfter);
            }
            checkContinuousInsert(run, ctx, site.handler, found, slots, r);
            r.status = r.failures.isEmpty() ? "PASS" : "FAIL";
        } catch (Throwable t) {
            r.failures.add("exception:" + describe(t));
            r.status = "FAIL";
            UnitOperations.LOGGER.error("GAMETEST_EXCEPTION machine={} role=ITEM_IN", ctx.spec.id(), t);
        }
        return r;
    }

    /**
     * <b>连续投料回归</b>（2026-12-30，物品输入口“首件之后再也进不去”修复）：
     * <ol>
     *   <li><b>同种第 2 件</b>：simulate 不落账、real 落账 +1（堆叠上限允许时）；</li>
     *   <li><b>异种第 2 种</b>：slots &gt; 1 的机器再找一种可接受物品（配方候选优先、注册表兜底，
     *       按物品 + 组件比较，气瓶变体也算异种），simulate+real 都应被接收；1 格视图被首件占着，
     *       拒绝是合法的，跳过；</li>
     *   <li><b>满堆叠后溢出</b>：把首件槽填到 min(槽上限, 最大堆叠)，再用
     *       {@link ItemHandlerHelper#insertItemStacked} 塞 1 件（等价 Create 漏斗 / 溜槽
     *       “先叠已有、满了找空格”的分配）。slots &gt; 1 的机器必须落进另一个空槽 ——
     *       修复前两池（{@code ChemicalReactionPoolBlockEntity} / {@code ElectrolysisCellBlockEntity}
     *       的输入 {@code BasinInventory}）会在这里返回 remainder=1（同物品不可占第二格）；
     *       1 格视图跳过；</li>
     *   <li><b>到上限仍拒</b>：首件槽已满时直接再插返回原样 remainder；</li>
     *   <li><b>不合法仍拒</b>：找到全槽 {@code isItemValid=false} 的探测物时，simulate / real
     *       都必须原样退回、库存总计数不变（无过滤的机器找不到这种物品，跳过）。</li>
     * </ol>
     */
    private static void checkContinuousInsert(Run run, MachineContext ctx, IItemHandler handler,
                                              Found found, int slots, PortResult r) {
        ItemStack first = found.stack.copyWithCount(1);
        int limit = Math.min(handler.getSlotLimit(found.slot), first.getMaxStackSize());
        r.secondSameLimit = limit;

        // ① 同种第 2 件：simulate 不改库存、real 落账 +1。
        if (limit >= 2) {
            int before = countSame(handler, slots, first);
            ItemStack sim2 = handler.insertItem(found.slot, first.copy(), true);
            int afterSim = countSame(handler, slots, first);
            r.secondSameSimRemainder = sim2.getCount();
            if (!sim2.isEmpty()) {
                r.failures.add("second_same_simulate_remainder=" + stackStr(sim2));
            }
            if (afterSim != before) {
                r.failures.add("second_same_simulate_mutated:before=" + before
                        + " after=" + afterSim);
            }
            ItemStack real2 = handler.insertItem(found.slot, first.copy(), false);
            int afterReal = countSame(handler, slots, first);
            r.secondSameRealRemainder = real2.getCount();
            r.secondSameStored = afterReal;
            if (!real2.isEmpty()) {
                r.failures.add("second_same_real_remainder=" + stackStr(real2));
            }
            if (afterReal != before + 1) {
                r.failures.add("second_same_not_stored:before=" + before
                        + " after=" + afterReal);
            }
            r.secondSameAccepted = sim2.isEmpty() && real2.isEmpty()
                    && afterReal == before + 1;
        }

        // ② 异种第 2 种（仅多格视图断言；按标准“先叠已有、再落首空”分配）。
        if (slots > 1) {
            Candidate other = findDifferentAcceptable(run, ctx, handler, slots, first);
            if (other != null) {
                ItemStack secondType = other.stack.copyWithCount(1);
                r.secondTypeItem = id(secondType);
                int before = countSame(handler, slots, secondType);
                ItemStack sim = ItemHandlerHelper.insertItemStacked(handler, secondType.copy(), true);
                int afterSim = countSame(handler, slots, secondType);
                ItemStack real = ItemHandlerHelper.insertItemStacked(handler, secondType.copy(), false);
                int afterReal = countSame(handler, slots, secondType);
                r.secondTypeSimRemainder = sim.getCount();
                r.secondTypeRemainder = real.getCount();
                r.secondTypeAccepted = sim.isEmpty() && real.isEmpty()
                        && afterSim == before && afterReal == before + 1;
                if (!sim.isEmpty()) {
                    r.failures.add("second_type_simulate_remainder=" + stackStr(sim));
                }
                if (afterSim != before) {
                    r.failures.add("second_type_simulate_mutated:before=" + before
                            + " after=" + afterSim);
                }
                if (!real.isEmpty()) {
                    r.failures.add("second_type_real_remainder=" + stackStr(real));
                }
                if (afterReal != before + 1) {
                    r.failures.add("second_type_not_stored:before=" + before
                            + " after=" + afterReal);
                }
            }
        }

        // ③ 填满首件槽 → ④ 到上限仍拒 → 满堆叠后溢出到第二格（两池 BasinInventory 回归）。
        int cur = handler.getStackInSlot(found.slot).getCount();
        if (cur < limit) {
            ItemStack fill = handler.insertItem(found.slot, first.copyWithCount(limit - cur), false);
            if (!fill.isEmpty()) {
                r.failures.add("fill_slot_remainder=" + stackStr(fill));
            }
        }
        int filled = handler.getStackInSlot(found.slot).getCount();
        r.spillSlotLimit = limit;
        if (filled >= limit) {
            ItemStack fullProbe = handler.insertItem(found.slot, first.copy(), false);
            r.overflowRejected = sameItem(fullProbe, first) && fullProbe.getCount() == 1;
            if (!r.overflowRejected) {
                r.failures.add("full_slot_overflow_not_rejected=" + stackStr(fullProbe));
            }
            if (slots > 1) {
                int beforeTotal = countSame(handler, slots, first);
                ItemStack simSpill = ItemHandlerHelper.insertItemStacked(handler, first.copy(), true);
                int afterSimSpill = countSame(handler, slots, first);
                ItemStack realSpill = ItemHandlerHelper.insertItemStacked(handler, first.copy(), false);
                int afterRealSpill = countSame(handler, slots, first);
                r.spillSimRemainder = simSpill.getCount();
                r.spillRealRemainder = realSpill.getCount();
                r.spillAccepted = simSpill.isEmpty() && realSpill.isEmpty()
                        && afterSimSpill == beforeTotal && afterRealSpill == beforeTotal + 1;
                if (!simSpill.isEmpty()) {
                    r.failures.add("spill_simulate_remainder=" + stackStr(simSpill));
                }
                if (afterSimSpill != beforeTotal) {
                    r.failures.add("spill_simulate_mutated:before=" + beforeTotal
                            + " after=" + afterSimSpill);
                }
                if (!realSpill.isEmpty()) {
                    r.failures.add("spill_real_remainder=" + stackStr(realSpill));
                }
                if (afterRealSpill != beforeTotal + 1) {
                    r.failures.add("spill_not_stored:before=" + beforeTotal
                            + " after=" + afterRealSpill);
                }
                for (int s = 0; s < slots; s++) {
                    if (s == found.slot) {
                        continue;
                    }
                    ItemStack st = handler.getStackInSlot(s);
                    if (!st.isEmpty() && ItemStack.isSameItemSameComponents(st, first)) {
                        r.spillTargetSlot = s;
                        break;
                    }
                }
                if (r.spillTargetSlot < 0) {
                    r.failures.add("spill_not_in_second_slot");
                }
            }
        }

        // ⑤ 不合法物品仍拒：全槽皆不认的探测物 simulate / real 原样退回、库存不变。
        Candidate invalid = findInvalidProbe(run, handler, slots);
        if (invalid != null) {
            ItemStack probe = invalid.stack.copyWithCount(1);
            r.invalidProbe = id(probe);
            int beforeTotal = countAll(handler, slots);
            ItemStack sim = handler.insertItem(0, probe.copy(), true);
            ItemStack real = handler.insertItem(0, probe.copy(), false);
            int afterTotal = countAll(handler, slots);
            r.invalidRejected = sameItem(sim, probe) && sim.getCount() == 1
                    && sameItem(real, probe) && real.getCount() == 1
                    && afterTotal == beforeTotal;
            if (!(sameItem(sim, probe) && sim.getCount() == 1)) {
                r.failures.add("invalid_simulate_not_rejected=" + stackStr(sim)
                        + " probe=" + id(probe));
            }
            if (!(sameItem(real, probe) && real.getCount() == 1)) {
                r.failures.add("invalid_real_not_rejected=" + stackStr(real)
                        + " probe=" + id(probe));
            }
            if (afterTotal != beforeTotal) {
                r.failures.add("invalid_insert_mutated_inventory:before=" + beforeTotal
                        + " after=" + afterTotal);
            }
        }
    }

    /** 与 {@code proto} 同物品同组件（空栈不算）的库存总数。 */
    private static int countSame(IItemHandler handler, int slots, ItemStack proto) {
        if (proto == null || proto.isEmpty()) {
            return 0;
        }
        int total = 0;
        for (int s = 0; s < slots; s++) {
            ItemStack st = handler.getStackInSlot(s);
            if (!st.isEmpty() && ItemStack.isSameItemSameComponents(st, proto)) {
                total += st.getCount();
            }
        }
        return total;
    }

    /** 全部槽的物品总件数（不区分种类）。 */
    private static int countAll(IItemHandler handler, int slots) {
        int total = 0;
        for (int s = 0; s < slots; s++) {
            total += handler.getStackInSlot(s).getCount();
        }
        return total;
    }

    /**
     * 再找一种可接受的异种物品：先取该机配方的原料候选，再用注册表物品兜底；
     * 按「物品 + 组件」与 {@code exclude} 比较（气瓶变体算异种）。
     */
    private static Candidate findDifferentAcceptable(Run run, MachineContext ctx, IItemHandler handler,
                                                     int slots, ItemStack exclude) {
        List<Candidate> candidates = new ArrayList<>(recipeCandidates(run, ctx));
        candidates.addAll(registryCandidates(run));
        for (Candidate c : candidates) {
            if (c.stack.isEmpty() || ItemStack.isSameItemSameComponents(c.stack, exclude)) {
                continue;
            }
            for (int s = 0; s < slots; s++) {
                if (handler.isItemValid(s, c.stack)) {
                    return c;
                }
            }
        }
        return null;
    }

    /** 找一个在该 handler 全部输入槽都 {@code isItemValid=false} 的注册表物品（无过滤机器返回 null）。 */
    private static Candidate findInvalidProbe(Run run, IItemHandler handler, int slots) {
        for (Candidate c : registryCandidates(run)) {
            boolean anyValid = false;
            for (int s = 0; s < slots && !anyValid; s++) {
                anyValid = handler.isItemValid(s, c.stack);
            }
            if (!anyValid) {
                return c;
            }
        }
        return null;
    }

    private static PortResult checkOutput(Run run, MachineContext ctx, int cell) {
        PortResult r = new PortResult("ITEM_OUT", true, -1);
        try {
            PortSite site = portSite(run, ctx, cell, r);
            if (site == null) {
                r.status = "FAIL";
                return r;
            }
            int slots = site.handler.getSlots();
            r.slots = slots;
            if (slots <= 0) {
                r.failures.add("output_slots_zero");
            }
            measureSlotLimits(site.handler, slots, r, "output");
            boolean emptyBefore = true;
            for (int s = 0; s < slots; s++) {
                ItemStack initial = site.handler.getStackInSlot(s);
                if (!initial.isEmpty()) {
                    emptyBefore = false;
                    r.failures.add("output_not_empty_initially:slot" + s + "=" + stackStr(initial));
                }
                ItemStack simEx = site.handler.extractItem(s, 1, true);
                if (!simEx.isEmpty()) {
                    emptyBefore = false;
                    r.failures.add("empty_output_extract_simulate_nonempty:slot" + s + "=" + stackStr(simEx));
                }
                ItemStack realEx = site.handler.extractItem(s, 1, false);
                if (!realEx.isEmpty()) {
                    emptyBefore = false;
                    r.failures.add("empty_output_extract_real_nonempty:slot" + s + "=" + stackStr(realEx));
                }
            }
            r.emptyExtract = emptyBefore;
            ItemStack probe = new ItemStack(Items.STONE, 1);
            boolean rejected = true;
            for (int s = 0; s < slots; s++) {
                ItemStack simRem = site.handler.insertItem(s, probe.copy(), true);
                if (!(sameItem(simRem, probe) && simRem.getCount() == 1)) {
                    rejected = false;
                    r.failures.add("output_insert_simulate_accepted:slot" + s + " rem=" + stackStr(simRem));
                }
                if (!site.handler.getStackInSlot(s).isEmpty()) {
                    rejected = false;
                    r.failures.add("output_insert_simulate_mutated:slot" + s + "=" + stackStr(site.handler.getStackInSlot(s)));
                }
                ItemStack realRem = site.handler.insertItem(s, probe.copy(), false);
                if (!(sameItem(realRem, probe) && realRem.getCount() == 1)) {
                    rejected = false;
                    r.failures.add("output_insert_real_accepted:slot" + s + " rem=" + stackStr(realRem));
                }
                ItemStack after = site.handler.getStackInSlot(s);
                if (!after.isEmpty()) {
                    rejected = false;
                    r.failures.add("output_insert_real_mutated:slot" + s + "=" + stackStr(after));
                }
            }
            r.insertRejected = rejected;
            ItemStack injected = new ItemStack(Items.STONE, 1);
            String via = injectOutput(ctx.controller, injected);
            if (via == null) {
                r.extractInjectionUnsupported = true;
                r.notes.add("EXTRACT_NOT_VERIFIED: no safe public/reflection output injection for "
                        + ctx.controllerClass);
            } else {
                r.injectVia = via;
                r.injected = id(injected);
                int visibleSlot = -1;
                for (int s = 0; s < slots; s++) {
                    if (sameItem(site.handler.getStackInSlot(s), injected)) {
                        visibleSlot = s;
                        break;
                    }
                }
                if (visibleSlot < 0) {
                    r.failures.add("output_view_cannot_see_injected_stack");
                } else {
                    if (visibleSlot != 0) {
                        r.notes.add("injected_visible_in_slot" + visibleSlot + "_instead_of_0");
                    }
                    ItemStack simEx = site.handler.extractItem(visibleSlot, 1, true);
                    if (!(sameItem(simEx, injected) && simEx.getCount() == 1)) {
                        r.failures.add("output_extract_simulate_mismatch:" + stackStr(simEx));
                    }
                    if (!sameItem(site.handler.getStackInSlot(visibleSlot), injected)) {
                        r.failures.add("output_extract_simulate_mutated");
                    }
                    ItemStack realEx = site.handler.extractItem(visibleSlot, 1, false);
                    r.extracted = stackStr(realEx);
                    if (!(sameItem(realEx, injected) && realEx.getCount() == 1)) {
                        r.failures.add("output_extract_real_mismatch:" + r.extracted);
                    } else {
                        r.extractVerified = true;
                    }
                    for (int s = 0; s < slots; s++) {
                        ItemStack after = site.handler.getStackInSlot(s);
                        if (!after.isEmpty() && sameItem(after, injected)) {
                            r.failures.add("output_still_contains_injected_after_extract:slot" + s);
                        }
                    }
                }
            }
            if (!r.failures.isEmpty()) {
                r.status = "FAIL";
            } else if (!r.extractVerified) {
                r.status = "PASS_EXTRACT_UNVERIFIED";
            } else {
                r.status = "PASS";
            }
        } catch (Throwable t) {
            r.failures.add("exception:" + describe(t));
            r.status = "FAIL";
            UnitOperations.LOGGER.error("GAMETEST_EXCEPTION machine={} role=ITEM_OUT", ctx.spec.id(), t);
        }
        return r;
    }

    private static PortResult absentResult(String role, String note) {
        PortResult r = new PortResult(role, false, -1);
        r.status = "NEGATIVE_ABSENT";
        r.notes.add(note);
        r.notes.add("controller_item_capability_all_sides_null_checked_separately");
        return r;
    }

    private static PortSite portSite(Run run, MachineContext ctx, int cell, PortResult r) {
        MachineSpec spec = ctx.spec;
        int authored = spec.authoredFacing(cell);
        if (authored == MachineSpec.NO_FACING) {
            r.failures.add("port_cell_has_no_authored_facing");
            return null;
        }
        Direction expected = HORIZONTALS[spec.rotateFacing(authored, MACHINE_FACING)];
        r.facing = expected.getName();
        BlockPos rel = cellRel(spec, cell, CONTROLLER_REL);
        BlockPos abs = run.helper.absolutePos(rel);
        BlockState state = run.level.getBlockState(abs);
        String expectedId = spec.expectedId(cell);
        String actualId = id(state.getBlock());
        if (!expectedId.equals(actualId)) {
            r.failures.add("port_block_mismatch expected=" + expectedId + " actual=" + actualId);
        }
        if (!state.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) {
            r.failures.add("port_block_no_horizontal_facing");
        } else if (state.getValue(BlockStateProperties.HORIZONTAL_FACING) != expected) {
            r.failures.add("port_facing_mismatch expected=" + expected
                    + " actual=" + state.getValue(BlockStateProperties.HORIZONTAL_FACING));
        }
        boolean facingCap = false;
        boolean wrongSidesNull = true;
        for (Direction side : Direction.values()) {
            IItemHandler h = run.level.getCapability(Capabilities.ItemHandler.BLOCK, abs, side);
            if (side == expected) {
                facingCap = h != null;
            } else if (h != null) {
                wrongSidesNull = false;
                r.failures.add("capability_nonnull_on_other_side:" + side);
            }
        }
        r.capabilityOnFacing = facingCap;
        r.wrongSidesNull = wrongSidesNull;
        if (!facingCap) {
            r.failures.add("capability_null_on_facing:" + expected);
            return null;
        }
        IItemHandler handler = run.level.getCapability(Capabilities.ItemHandler.BLOCK, abs, expected);
        if (handler == null) {
            r.failures.add("capability_null_on_second_query");
            return null;
        }
        return new PortSite(abs, expected, handler);
    }

    private static void measureSlotLimits(IItemHandler handler, int slots, PortResult r, String role) {
        int min = Integer.MAX_VALUE;
        int max = 0;
        for (int s = 0; s < slots; s++) {
            int limit = handler.getSlotLimit(s);
            min = Math.min(min, limit);
            max = Math.max(max, limit);
            if (limit <= 0) {
                r.failures.add(role + "_slot_limit_nonpositive:slot" + s + "=" + limit);
            }
        }
        r.minSlotLimit = slots > 0 ? min : 0;
        r.maxSlotLimit = max;
    }

    private static boolean checkExtractEmpty(IItemHandler handler, int slots, String prefix,
                                            List<String> failures) {
        boolean ok = true;
        for (int s = 0; s < slots; s++) {
            ItemStack sim = handler.extractItem(s, 1, true);
            if (!sim.isEmpty()) {
                ok = false;
                failures.add(prefix + "_simulate_nonempty:slot" + s + "=" + stackStr(sim));
            }
            ItemStack real = handler.extractItem(s, 1, false);
            if (!real.isEmpty()) {
                ok = false;
                failures.add(prefix + "_real_nonempty:slot" + s + "=" + stackStr(real));
            }
        }
        return ok;
    }

    private static Found findAcceptable(IItemHandler handler, int slots, List<Candidate> candidates) {
        for (int slot = 0; slot < slots; slot++) {
            for (Candidate candidate : candidates) {
                if (handler.isItemValid(slot, candidate.stack)) {
                    return new Found(slot, candidate.stack, candidate.source);
                }
            }
        }
        return null;
    }

    private static List<Candidate> registryCandidates(Run run) {
        if (run.registryItems == null) {
            List<Candidate> list = new ArrayList<>();
            for (Item item : BuiltInRegistries.ITEM) {
                if (item == Items.AIR) {
                    continue;
                }
                list.add(new Candidate(new ItemStack(item, 1), "registry_scan"));
            }
            run.registryItems = list;
        }
        return run.registryItems;
    }

    private static List<Candidate> recipeCandidates(Run run, MachineContext ctx) {
        List<Candidate> out = new ArrayList<>();
        RecipeManager manager = run.level.getRecipeManager();
        MultiblockController controller = ctx.controller;
        if (controller instanceof GasMachineBlockEntity) {
            for (RecipeHolder<MachineRecipe> holder
                    : manager.getAllRecipesFor(ModRecipes.MACHINE_RECIPE.get())) {
                MachineRecipe recipe = holder.value();
                if (!ctx.spec.id().equals(recipe.machine())) {
                    continue;
                }
                String source = "recipe:" + holder.id();
                for (MachineRecipe.ItemSpec spec : recipe.itemInputs()) {
                    addItemSpecCandidates(spec, source, out);
                }
                addIngredients(recipe.getIngredients(), source, out);
            }
        } else if (controller instanceof ProcessStationBlockEntity) {
            for (RecipeHolder<ProcessStationRecipe> holder
                    : manager.getAllRecipesFor(ModRecipes.PROCESS_STATION.get())) {
                addIngredients(holder.value().getIngredients(), "recipe:" + holder.id(), out);
            }
        } else if (controller instanceof ChemistryPoolBlockEntity) {
            for (RecipeHolder<ChemistryPoolRecipe> holder
                    : manager.getAllRecipesFor(ModRecipes.CHEMISTRY_POOL.get())) {
                addIngredients(holder.value().getIngredients(), "recipe:" + holder.id(), out);
            }
        } else if (controller instanceof ChemicalReactionPoolBlockEntity) {
            for (RecipeHolder<ElectrolysisRefiningRecipe> holder
                    : manager.getAllRecipesFor(ModRecipes.ELECTROLYSIS_REFINING.get())) {
                addIngredients(holder.value().getIngredients(), "recipe:" + holder.id(), out);
            }
            for (RecipeHolder<ElectrolysisGasRecipe> holder
                    : manager.getAllRecipesFor(ModRecipes.ELECTROLYSIS_GAS.get())) {
                addIngredients(holder.value().getIngredients(), "recipe:" + holder.id(), out);
            }
        } else if (controller instanceof MagneticPressBlockEntity) {
            for (RecipeHolder<MagneticPressRecipe> holder
                    : manager.getAllRecipesFor(ModRecipes.MAGNETIC_PRESS.get())) {
                addIngredients(holder.value().getIngredients(), "recipe:" + holder.id(), out);
            }
        } else if (controller instanceof SortingTableBlockEntity) {
            for (RecipeHolder<SortingRecipe> holder
                    : manager.getAllRecipesFor(ModRecipes.SORTING.get())) {
                addIngredients(holder.value().getIngredients(), "recipe:" + holder.id(), out);
            }
        }
        return out;
    }

    private static void addIngredients(List<Ingredient> ingredients, String source,
                                       List<Candidate> out) {
        if (ingredients == null) {
            return;
        }
        for (Ingredient ingredient : ingredients) {
            if (ingredient == null || ingredient.isEmpty()) {
                continue;
            }
            for (ItemStack stack : ingredient.getItems()) {
                if (!stack.isEmpty()) {
                    out.add(new Candidate(stack.copyWithCount(1), source));
                }
            }
        }
    }

    private static void addItemSpecCandidates(MachineRecipe.ItemSpec spec, String source,
                                              List<Candidate> out) {
        List<Item> items = new ArrayList<>();
        if (spec.isTag()) {
            ResourceLocation loc = ResourceLocation.tryParse(spec.tagId());
            if (loc != null) {
                TagKey<Item> key = TagKey.create(Registries.ITEM, loc);
                for (Item item : BuiltInRegistries.ITEM) {
                    if (item != Items.AIR && item.getDefaultInstance().is(key)) {
                        items.add(item);
                    }
                }
            }
        } else if (!spec.itemId().isEmpty()) {
            ResourceLocation loc = ResourceLocation.tryParse(spec.itemId());
            if (loc != null) {
                BuiltInRegistries.ITEM.getOptional(loc).ifPresent(items::add);
            }
        }
        for (Item item : items) {
            ItemStack stack = new ItemStack(item, 1);
            if (spec.hasBottleFluid()) {
                ResourceLocation loc = ResourceLocation.tryParse(spec.bottleFluid());
                if (loc == null) {
                    continue;
                }
                var fluid = BuiltInRegistries.FLUID.getOptional(loc).orElse(null);
                if (fluid == null) {
                    continue;
                }
                FluidStack content = new FluidStack(fluid, GasMachineBalance.BOTTLE_FLUID_CAPACITY);
                stack.set(ModDataComponents.FLUID_CONTENT.get(), SimpleFluidContent.copyOf(content));
            }
            out.add(new Candidate(stack, source + "#" + spec.key()));
        }
    }

    /** 通过控制器公开 getter / 反射把测试物品放进输出库存（返回注入路径说明；null=做不到）。 */
    private static String injectOutput(MultiblockController controller, ItemStack stack) {
        try {
            if (controller instanceof GasMachineBlockEntity gas) {
                gas.outputHandler().setStackInSlot(0, stack.copy());
                return "GasMachineBlockEntity.outputHandler()[0]";
            }
            if (controller instanceof ProcessStationBlockEntity station) {
                station.outputHandler().setStackInSlot(0, stack.copy());
                return "ProcessStationBlockEntity.outputHandler()[0]";
            }
            if (controller instanceof ChemistryPoolBlockEntity pool) {
                pool.outputHandler().setStackInSlot(0, stack.copy());
                return "ChemistryPoolBlockEntity.outputHandler()[0]";
            }
            if (controller instanceof MagneticPressBlockEntity press) {
                press.itemsHandler().setStackInSlot(1, stack.copy());
                return "MagneticPressBlockEntity.itemsHandler()[1]";
            }
            if (controller instanceof ResearchTerminalBlockEntity terminal) {
                terminal.itemsForTest().setStackInSlot(1, stack.copy());
                return "ResearchTerminalBlockEntity.itemsForTest()[1]";
            }
            if (controller instanceof MinicomputerTerminalBlockEntity mini) {
                mini.itemsForTest().setStackInSlot(1, stack.copy());
                return "MinicomputerTerminalBlockEntity.itemsForTest()[1]";
            }
            if (controller instanceof ChemicalReactionPoolBlockEntity pool) {
                IItemHandlerModifiable capability = pool.getItemCapability();
                int slot = ChemicalReactionPoolBlockEntity.INPUT_SLOTS;
                capability.setStackInSlot(slot, stack.copy());
                return "ChemicalReactionPoolBlockEntity.getItemCapability()[" + slot + "]";
            }
            if (controller instanceof SortingTableBlockEntity sorting) {
                Field field = SortingTableBlockEntity.class.getDeclaredField("output");
                field.setAccessible(true);
                Object handler = field.get(sorting);
                if (handler instanceof ItemStackHandler output) {
                    output.setStackInSlot(0, stack.copy());
                    return "SortingTableBlockEntity.output(reflect)[0]";
                }
            }
            for (String name : new String[] {"outputHandler", "output", "outputItems"}) {
                try {
                    Field field = controller.getClass().getDeclaredField(name);
                    field.setAccessible(true);
                    Object handler = field.get(controller);
                    if (handler instanceof IItemHandlerModifiable modifiable) {
                        modifiable.setStackInSlot(0, stack.copy());
                        return controller.getClass().getSimpleName() + "." + name + "(reflect)[0]";
                    }
                } catch (NoSuchFieldException ignored) {
                    // try next candidate field name
                }
            }
        } catch (Throwable t) {
            UnitOperations.LOGGER.warn("GAMETEST_INJECT_OUTPUT_FAILED class={} error={}",
                    controller.getClass().getSimpleName(), describe(t));
        }
        return null;
    }

    // ── 摆放 / 结果输出 ───────────────────────────────────────────────────────

    private static void placeCell(Run run, MachineContext ctx, int cell) {
        BlockPos rel = cellRel(ctx.spec, cell, CONTROLLER_REL);
        BlockPos abs = run.helper.absolutePos(rel);
        BlockState state = expectedState(ctx.spec, cell);
        run.level.setBlockAndUpdate(abs, state);
        ctx.placed.add(abs);
        if (!run.level.getBlockState(abs).is(state.getBlock())) {
            throw new IllegalStateException("block failed to place at " + rel.toShortString()
                    + " cell=" + cell + " id=" + ctx.spec.expectedId(cell));
        }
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

    private static void emitMachine(Run run, MachineContext ctx) {
        if (ctx.logged) {
            return;
        }
        ctx.logged = true;
        Stats s = run.stats;
        s.totalMachines++;
        boolean machineFail = !ctx.setupFailures.isEmpty()
                || (ctx.in != null && ctx.in.isFail())
                || (ctx.out != null && ctx.out.isFail());
        if (machineFail) {
            s.machinesFail++;
        } else {
            s.machinesPass++;
        }
        s.setupFailures += ctx.setupFailures.size();
        for (String failure : ctx.setupFailures) {
            s.failures.add(ctx.spec.id() + ":machine:" + failure);
            UnitOperations.LOGGER.error("GAMETEST_FAIL machine={} role=MACHINE detail={}",
                    ctx.spec.id(), failure);
        }
        if (ctx.in != null) {
            accountPort(run, ctx, ctx.in);
        }
        if (ctx.out != null) {
            accountPort(run, ctx, ctx.out);
        }
        if (ctx.in != null) {
            emitPort(ctx, ctx.in);
        }
        if (ctx.out != null) {
            emitPort(ctx, ctx.out);
        }
        String line = "GAMETEST_MACHINE {"
                + "\"id\":" + jstr(ctx.spec.id())
                + ",\"controller\":" + jstr(ctx.controllerClass)
                + ",\"size\":" + jstr(ctx.spec.sizeX() + "x" + ctx.spec.sizeY() + "x" + ctx.spec.sizeZ())
                + ",\"cells\":" + ctx.spec.cellCount()
                + ",\"placedCells\":" + ctx.placed.size()
                + ",\"missingCell\":" + jstr(ctx.missingCell + "@"
                + ctx.spec.cellX(ctx.missingCell) + "," + ctx.spec.cellY(ctx.missingCell) + ","
                + ctx.spec.cellZ(ctx.missingCell))
                + ",\"missingRole\":" + jstr(ctx.missingRole)
                + ",\"missingId\":" + jstr(ctx.missingId)
                + ",\"unformedGatePass\":" + ctx.unformedGatePass
                + ",\"formedGatePass\":" + ctx.formedGatePass
                + ",\"controllerCapabilityNull\":" + ctx.controllerCapPass
                + ",\"itemIn\":" + jstr(ctx.in == null ? "NONE" : ctx.in.status)
                + ",\"itemOut\":" + jstr(ctx.out == null ? "NONE" : ctx.out.status)
                + ",\"pass\":" + !machineFail
                + ",\"setupFailures\":" + jlist(ctx.setupFailures)
                + ",\"notes\":" + jlist(ctx.notes)
                + "}";
        UnitOperations.LOGGER.info("{}", line);
    }

    private static void accountPort(Run run, MachineContext ctx, PortResult r) {
        Stats s = run.stats;
        if (!r.exists) {
            return;
        }
        boolean out = "ITEM_OUT".equals(r.role);
        if (r.isFail()) {
            if (out) {
                s.outFail++;
            } else {
                s.inFail++;
            }
            for (String failure : r.failures) {
                s.failures.add(ctx.spec.id() + ":" + r.role + ":" + failure);
                UnitOperations.LOGGER.error("GAMETEST_FAIL machine={} role={} detail={}",
                        ctx.spec.id(), r.role, failure);
            }
        } else if (r.isFinding()) {
            if (out) {
                s.outFinding++;
            } else {
                s.inFinding++;
            }
            String label = "FINDING_NO_ACCEPTABLE_ITEM".equals(r.status)
                    ? "NO_ACCEPTABLE_ITEM" : "EXTRACT_NOT_VERIFIED";
            s.findings.add(ctx.spec.id() + ":" + r.role + ":" + label);
            if ("FINDING_NO_ACCEPTABLE_ITEM".equals(r.status)) {
                s.noAcceptableItem.add(ctx.spec.id());
            } else if ("PASS_EXTRACT_UNVERIFIED".equals(r.status)) {
                s.extractNotVerified.add(ctx.spec.id());
            }
            for (String note : r.notes) {
                UnitOperations.LOGGER.warn("GAMETEST_FINDING machine={} role={} detail={}",
                        ctx.spec.id(), r.role, note);
            }
        } else {
            if (out) {
                s.outPass++;
            } else {
                s.inPass++;
            }
        }
    }

    private static void emitPort(MachineContext ctx, PortResult r) {
        String line = "GAMETEST_PORT {"
                + "\"machine\":" + jstr(ctx.spec.id())
                + ",\"role\":" + jstr(r.role)
                + ",\"exists\":" + r.exists
                + ",\"status\":" + jstr(r.status)
                + ",\"expectedFacing\":" + jstr(r.facing)
                + ",\"capabilityOnFacing\":" + r.capabilityOnFacing
                + ",\"wrongSidesNull\":" + r.wrongSidesNull
                + ",\"slots\":" + r.slots
                + ",\"minSlotLimit\":" + r.minSlotLimit
                + ",\"maxSlotLimit\":" + r.maxSlotLimit
                + ",\"extractEmptyBefore\":" + r.extractEmptyBefore
                + ",\"extractEmptyAfter\":" + r.extractEmptyAfter
                + ",\"item\":" + jstr(r.item)
                + ",\"itemSource\":" + jstr(r.itemSource)
                + ",\"recipeCandidates\":" + r.candidateCountRecipe
                + ",\"registryCandidates\":" + r.candidateCountRegistry
                + ",\"insertedSlot\":" + r.insertedSlot
                + ",\"simRemainder\":" + r.simRemainder
                + ",\"realRemainder\":" + r.realRemainder
                + ",\"storedCount\":" + r.storedCount
                + ",\"secondSameLimit\":" + r.secondSameLimit
                + ",\"secondSameAccepted\":" + r.secondSameAccepted
                + ",\"secondSameSimRemainder\":" + r.secondSameSimRemainder
                + ",\"secondSameRealRemainder\":" + r.secondSameRealRemainder
                + ",\"secondSameStored\":" + r.secondSameStored
                + ",\"secondTypeItem\":" + jstr(r.secondTypeItem)
                + ",\"secondTypeAccepted\":" + r.secondTypeAccepted
                + ",\"secondTypeSimRemainder\":" + r.secondTypeSimRemainder
                + ",\"secondTypeRemainder\":" + r.secondTypeRemainder
                + ",\"spillAccepted\":" + r.spillAccepted
                + ",\"spillSlotLimit\":" + r.spillSlotLimit
                + ",\"spillSimRemainder\":" + r.spillSimRemainder
                + ",\"spillRealRemainder\":" + r.spillRealRemainder
                + ",\"spillTargetSlot\":" + r.spillTargetSlot
                + ",\"overflowRejected\":" + r.overflowRejected
                + ",\"invalidProbe\":" + jstr(r.invalidProbe)
                + ",\"invalidRejected\":" + r.invalidRejected
                + ",\"insertRejected\":" + r.insertRejected
                + ",\"emptyExtract\":" + r.emptyExtract
                + ",\"extractVerified\":" + r.extractVerified
                + ",\"injectVia\":" + jstr(r.injectVia)
                + ",\"injected\":" + jstr(r.injected)
                + ",\"extracted\":" + jstr(r.extracted)
                + ",\"failures\":" + jlist(r.failures)
                + ",\"notes\":" + jlist(r.notes)
                + "}";
        UnitOperations.LOGGER.info("{}", line);
    }

    private static boolean sameItem(ItemStack a, ItemStack b) {
        return a != null && b != null && !a.isEmpty() && !b.isEmpty() && ItemStack.isSameItem(a, b);
    }

    private static String id(Block block) {
        return BuiltInRegistries.BLOCK.getKey(block).toString();
    }

    private static String id(ItemStack stack) {
        if (stack == null || stack.isEmpty()) {
            return "minecraft:air";
        }
        return BuiltInRegistries.ITEM.getKey(stack.getItem()).toString();
    }

    private static String stackStr(ItemStack stack) {
        return stack == null ? "null" : id(stack) + "x" + stack.getCount();
    }

    private static String describe(Throwable t) {
        String msg = t.getMessage();
        return t.getClass().getSimpleName() + (msg == null ? "" : ":" + msg);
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

    // ── 小数据类 ───────────────────────────────────────────────────────────

    private static final class Run {
        final GameTestHelper helper;
        final ServerLevel level;
        final List<MachineSpec> specs;
        final long startNs;
        final Stats stats = new Stats();
        int index;
        MachineContext ctx;
        List<Candidate> registryItems;

        Run(GameTestHelper helper, ServerLevel level, List<MachineSpec> specs, long startNs,
            int totalIn, int totalOut) {
            this.helper = helper;
            this.level = level;
            this.specs = specs;
            this.startNs = startNs;
            this.stats.totalIn = totalIn;
            this.stats.totalOut = totalOut;
        }
    }

    private static final class Stats {
        int totalMachines;
        int machinesPass;
        int machinesFail;
        int setupFailures;
        int totalIn;
        int totalOut;
        int inPass;
        int inFail;
        int inFinding;
        int outPass;
        int outFail;
        int outFinding;
        final List<String> failures = new ArrayList<>();
        final List<String> findings = new ArrayList<>();
        final List<String> extractNotVerified = new ArrayList<>();
        final List<String> noAcceptableItem = new ArrayList<>();
    }

    private static final class MachineContext {
        final MachineSpec spec;
        final BlockPos controllerAbs;
        final int controllerCell;
        final List<BlockPos> placed = new ArrayList<>();
        final List<String> setupFailures = new ArrayList<>();
        final List<String> notes = new ArrayList<>();
        MultiblockController controller;
        String controllerClass = "?";
        int missingCell = -1;
        BlockPos missingAbs;
        String missingRole = "?";
        String missingId = "?";
        boolean unformedGatePass;
        boolean formedGatePass;
        boolean controllerCapPass;
        boolean logged;
        PortResult in;
        PortResult out;

        MachineContext(MachineSpec spec, BlockPos controllerAbs) {
            this.spec = spec;
            this.controllerAbs = controllerAbs;
            this.controllerCell = spec.findCellByRole(MachineRole.CONTROLLER);
        }

        void setMissing(int cell, BlockPos rel) {
            this.missingCell = cell;
            this.missingRole = spec.role(cell).name();
            this.missingId = spec.expectedId(cell);
            this.missingAbs = controllerAbs.offset(
                    rel.getX() - CONTROLLER_REL.getX(),
                    rel.getY() - CONTROLLER_REL.getY(),
                    rel.getZ() - CONTROLLER_REL.getZ());
        }
    }

    private static final class PortResult {
        final String role;
        final boolean exists;
        String status = "UNKNOWN";
        String facing = "";
        int slots;
        int minSlotLimit;
        int maxSlotLimit;
        boolean capabilityOnFacing;
        boolean wrongSidesNull;
        boolean extractEmptyBefore;
        boolean extractEmptyAfter;
        String item = "";
        String itemSource = "";
        int candidateCountRecipe;
        int candidateCountRegistry;
        int insertedSlot = -1;
        int simRemainder = -1;
        int realRemainder = -1;
        int storedCount = -1;
        /** 连续投料回归：首件槽的堆叠上限（min(槽上限, 物品最大堆叠)）。 */
        int secondSameLimit = -1;
        boolean secondSameAccepted;
        int secondSameSimRemainder = -1;
        int secondSameRealRemainder = -1;
        int secondSameStored = -1;
        String secondTypeItem = "";
        boolean secondTypeAccepted;
        int secondTypeSimRemainder = -1;
        int secondTypeRemainder = -1;
        /** 填满首件槽后 insertItemStacked 溢出到第二格（两池 BasinInventory 回归）。 */
        boolean spillAccepted;
        int spillSlotLimit = -1;
        int spillSimRemainder = -1;
        int spillRealRemainder = -1;
        int spillTargetSlot = -1;
        boolean overflowRejected;
        String invalidProbe = "";
        boolean invalidRejected;
        boolean insertRejected;
        boolean emptyExtract;
        boolean extractVerified;
        boolean extractInjectionUnsupported;
        String injectVia = "";
        String injected = "";
        String extracted = "";
        final List<String> failures = new ArrayList<>();
        final List<String> notes = new ArrayList<>();

        PortResult(String role, boolean exists, int slots) {
            this.role = role;
            this.exists = exists;
            this.slots = slots;
        }

        boolean isFail() {
            return "FAIL".equals(status);
        }

        boolean isFinding() {
            return "FINDING_NO_ACCEPTABLE_ITEM".equals(status)
                    || "PASS_EXTRACT_UNVERIFIED".equals(status);
        }
    }

    private record Candidate(ItemStack stack, String source) {
    }

    private record Found(int slot, ItemStack stack, String source) {
    }

    private record PortSite(BlockPos abs, Direction facing, IItemHandler handler) {
    }
}
