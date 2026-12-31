# 储能电池合并结构容量 long 化 —— 状态与自测待改清单（2026-12-30）

## 根因

- 9 档电池单块容量 4,096,000 → 524,288,000（`BatteryTier`），合并柱体（同档、方形截面 1×1/2×2/3×3 × 竖向任意高）容量 / 速率 = 单块 × N。
- T7/T8 从 5 块起就超过 Java `int` 上限 2,147,483,647：
  - 2×2×2 = 8 块 → 524,288,000 × 8 = **4,194,304,000**
  - 3×3×1 = 9 块 → **4,718,592,000**
  - T8 放电速率 ×1000 块 = 4,194,304,000 FE/t
- 旧实现：`BatteryEnergyStorage extends EnergyStorage`（NeoForge 用 int capacity/energy）、`BatteryStructure.poolCapacity/poolRate/allocate` 饱和到 `Integer.MAX_VALUE`、BE NBT `Energy` 是 `putInt`、物品组件 `battery_charge` 是 `Codec.INT`、读数/比较器/份额全是 int → 溢出 / 饱和 / 丢电。

## 改动文件与关键设计

| 文件 | 改动 |
| --- | --- |
| `block/BatteryTier.java` | 新增 `clampCharge(long) -> long`（保留 `clampCharge(int)`）；更新注释（单块 int，合并池 long）。 |
| `block/BatteryEnergyStorage.java` | **不再 `extends EnergyStorage`，改为 `implements IEnergyStorage`**，自持 `long energy/capacity/maxReceive/maxExtract`。int 适配：`getEnergyStored()/getMaxEnergyStored()` 超过 `Integer.MAX_VALUE` 时夹到 int 上限；`receiveEnergy(int,boolean)/extractEnergy(int,boolean)` 委托 long 版（单次入参本身 ≤ int，返回值 ≤ 入参，不丢记账）。新增 `receiveEnergyLong/extractEnergyLong/storedLong/capacityLong/maxReceiveLong/maxExtractLong`；保留 `stored()/setStored(int)/configure(int,int,int)` 作为兼容包装（selftest 源码钉 `configure(int,int,int)` 仍命中），并新增 long 重载。`canReceive/canExtract` 按 long 速率 > 0。 |
| `block/BatteryStructure.java` | 纯类（仍零 MC import）。`poolCapacity/poolRate` 返回 **long**（仅 long 溢出饱和，不再 int 饱和）；`removedShare/remainingAfterRemoval/allocate` 参数与返回全 **long**（`long[] allocate(...)`；比例分配用除法拆开防乘法溢出；`saturate(long)->int` 保留兼容，`debug(long[])` 新增）。 |
| `blockentity/BatteryStructureManager.java` | `takeDropShare/shareForClone` 返回 long；`recomputeAt`/`onRemoved`/`redistributeAfterRemoval`/`applyGroup` 的 cap/stored/share/carried/alloc 全 long。 |
| `blockentity/BatteryBlockEntity.java` | `stored()/capacity()/ownStored()/poolMaxIn()/poolMaxOut()` 返回 long；`configureAsController`/`configureAsSingle`/`setOwnStoredRaw` long；保留 `setStored(int)` 重载 + 新增 `setStored(long)`；`dropReserved` 改 **long = -1L**；比较器 `signalOf(long,long)`、读数百分比/千分位 `fmt(long)` 全 long；NBT `Energy` 改 `putLong`，读取走 `readEnergyCompat`（按 tag 实际类型分派：LONG/INT/SHORT/BYTE/FLOAT/DOUBLE 都转 long；`getUpdateTag` 同步也用 `putLong`）。 |
| `block/BatteryBlock.java` | `getDrops/getCloneItemStack` 份额 long 写 Long 组件；`setPlacedBy` 读 `Long charge`（保留 `battery.setStored(charge == null ? 0 : charge)` 文本，三元提升为 long 命中 long 重载）；比较器保持 `15L * battery.stored() / battery.capacity()`（long 运算）。 |
| `bootstrap/BatteryBlockItem.java` | tooltip 读 `Long`，按 `clampCharge(long)` 夹取，千分位格式 long。 |
| `bootstrap/ModDataComponents.java` | `BATTERY_CHARGE` 类型改 `DataComponentType<Long>`；持久化用 `BATTERY_CHARGE_CODEC = Codec.either(Codec.LONG, Codec.INT).xmap(int→long, write=Either.left(long))`（旧 int 组件值可读，新值一律写 TAG_LONG）；网络同步改 `ByteBufCodecs.VAR_LONG`。 |
| `工具/gen_battery_assets.py` | **未改**：lang 文案本来就是 `%s` 占位，Java 侧用 `String.format("%,d", long)`，无需重生成资产。 |
| `工具/check_energy_sink.py` | **未改**（见下）。 |

## 兼容性

- **旧世界 NBT**：旧存档 `Energy` 是 `TAG_INT`，新代码 `tag.putLong` 写 `TAG_LONG`；`readEnergyCompat` 同时接受 int/long（以及 short/byte/float/double），旧存档直接读入，不丢电。
  - 实测（MC 1.21.1 `CompoundTag`）：`getLong` 对 `TAG_INT` 实际也会返回数值，但仍显式按类型分派，防版本/映射差异。
- **旧物品组件**：旧 NBT 里 `unit_operations:battery_charge` 是 int，`Codec.either(LONG, INT)` 读 int 自动升 long，写永远是 long；JVM 内组件对象类型变为 `Long`（无外部调用方，仅 `BatteryBlock` / `BatteryBlockItem` 读写）。
- **方块物品组件范围**：拆块份额 `floor(S/N) ≤ 单块容量 ≤ 524,288,000`，组件本身不会超 int；long 化是为一致性与未来空间，真正超 int 的是 BE 池存量 / 容量 / 速率 / NBT 同步 / 读数。
- **不兼容方向**：新存档 `Energy` 为 `TAG_LONG`，**回退到旧版模组**时旧代码 `getInt` 读 long tag 会得 0（旧版本来也无法承载 >int 合并池）；向前（旧→新）完全兼容。
- **网络同步**：无 GUI / 无 `ContainerData`；靠 `getUpdateTag`（`putLong` 能量）+ `loadAdditional`（兼容读）与方块更新包同步 long 存量。

## `check_energy_sink.py` 影响

- `BatteryEnergyStorage` 不再 `extends EnergyStorage`，没有 `super(...)`，`NEW_RE` / `EXTENDS_RE` 都不会命中它 ⇒ 不会误报。
- 已跑：`python 工具/check_energy_sink.py --selftest` → 11/11 PASS；主检查 → `[PASS] ... (388 files)`，exit 0。
- 注意：脚本里 `VETTED_SUPER = {"GeneratorEnergyStorage", "BatteryEnergyStorage"}` 的 `BatteryEnergyStorage` 条目现在**处于惰性状态**（类已不继承），脚本不再守护它的双向语义；如后续要防回归，可另加针对 `implements IEnergyStorage` 的电池豁免/检查（本次未改工具）。

## 离线验证（未跑 gradle / 构建脚本）

- 用 `build/moddev/artifacts/neoforge-21.1.250-merged.jar` + Gradle 缓存 jars + 旧 `build/classes` 对 10 个改动 java 做 `javac`：通过（仅既有的 deprecation note）。
- 独立临时测试（工程外）通过：T7 8 块容量 4,194,304,000 / 9 块 4,718,592,000、T8 1000 块速率 4,194,304,000；`removedShare/remainingAfterRemoval/allocate` long 守恒与拆分；`BatteryEnergyStorage` 500 次 `receiveEnergy(8,388,608)` 充到 4,194,304,000（`storedLong` 精确、`getEnergyStored()` 饱和 `Integer.MAX_VALUE`）、`extractEnergy(int)` 继续工作、`receiveEnergyLong(5B)`；`configure(long)`；int 兼容重载；NBT `Codec.either(LONG,INT)` 读旧 int / 新 long、写 long。

## 自测 `UnitOperationsSelfTest.java` 待改清单（**本次未改**，按行号）

### A. 编译错误（方法签名 long 化导致）

1. `group169_batteryStorage` 内：
   - L43760-43761：`int share = BatteryStructure.removedShare(s, n);` / `int rem = BatteryStructure.remainingAfterRemoval(s, n);` → `long`。
   - L43770-43779：`int[] al1..al10 = BatteryStructure.allocate(...)` → `long[]`；对应 `Arrays.equals(alX, new int[]{...})` → `new long[]{...}`（数值加 `L` 后缀，al9/al10 期望值不变：`2_097_152_000L`、`{1_717_986_918L, 429_496_729L}`）。
   - L43794-43796：`int shareMid/rem2`、`int[] split` → `long` / `long[]`。
   - L43801-43804：`int shareCorner/remL`、`int[] lAlloc`、`int sumL` → `long` / `long[]`。
2. 建议 `saturate` 相关：无直接调用，无需改。

### B. 运行时断言（int 饱和期望过期）

3. L43733：`BatteryStructure.poolCapacity(capT8, 5) == Integer.MAX_VALUE` → 改为 `== 2_621_440_000L`。
4. L43738：`BatteryStructure.poolRate(BatteryTier.SUPERCAPACITOR.maxOut(), 1000) == Integer.MAX_VALUE` → 改为 `== 4_194_304_000L`。
5. L43740-43741 检查标题文案「T7/T8 5 块容量饱和 int 上限、T8 1000 块放饱和」→ 改为「long 不饱和」。

### C. 源码锚点（字符串钉）

6. L43964：`saveBody.contains("tag.putInt(KEY_ENERGY, storage.stored())")` → `"tag.putLong(KEY_ENERGY, storage.storedLong())"`。
7. L43969：`loadBody.contains("? tag.getInt(KEY_ENERGY) : 0")` → `loadBody.contains("readEnergyCompat(tag, KEY_ENERGY)")`（L43968 `loadBody.contains("tag.contains(KEY_ENERGY)")` 已保留）。
8. L43986：`beSrc.contains("int dropReserved = -1")` → `"long dropReserved = -1L"`。
9. L43992：`"public static int poolCapacity(int perBlockCapacity, int blocks)"` → `"public static long poolCapacity(int perBlockCapacity, int blocks)"`。
10. L43993：`"public static int poolRate(int perBlockRate, int blocks)"` → `"public static long poolRate(int perBlockRate, int blocks)"`。
11. L43994：`"public static int removedShare(int totalStored, int blockCount)"` → `"public static long removedShare(long totalStored, int blockCount)"`。
12. L43995：`"public static int[] allocate("` → `"public static long[] allocate("`。
13. L44052/44056-44057：标题「组件登记 battery_charge（Codec.INT + VAR_INT）」与断言 `compSrc.contains("persistent(Codec.INT)")` / `networkSynchronized(ByteBufCodecs.VAR_INT)` **当前会因其它组件（TECH_TIER/WAFER_LAYER）仍含 Codec.INT 而假绿**；建议改为断言 `persistent(BATTERY_CHARGE_CODEC)` + `networkSynchronized(ByteBufCodecs.VAR_LONG)` + `Codec.LONG, Codec.INT`（或直接检查 `BATTERY_CHARGE_CODEC`）。

### D. 仍可原样保留的锚点（已刻意保持文本）

- `storeSrc.contains("public void configure(int capacity, int maxIn, int maxOut)")`（保留 int 重载）。
- BE `BatteryStructure.poolRate(tier.maxIn(), poolBlocks())` / `poolRate(tier.maxOut(), poolBlocks())` / `poolCapacity(tier.capacity(), blocks)`。
- `placedBody.contains("battery.setStored(charge == null ? 0 : charge)")`、`stack.get(ModDataComponents.BATTERY_CHARGE.get())`。
- `analogBody.contains("15L * battery.stored()")` 与 `"/ battery.capacity()"`。
- manager `oldBe.dropReserved >= 0`、`oldBe.dropReserved = share`、`holder.setOwnStoredRaw`。

## 建议新增 long 行为断言（group169 ②'/②'' 后追加）

1. **池容量 / 速率不饱和**：
   - `poolCapacity(524_288_000, 8) == 4_194_304_000L`（T7 2×2×2）
   - `poolCapacity(524_288_000, 9) == 4_718_592_000L`（T7 3×3×1）
   - `poolCapacity(524_288_000, 0) == 0L`、负数块数 → 0
   - `poolRate(SUPERCAPACITOR.maxOut(), 1000) == 4_194_304_000L`
2. **拆放守恒（long 大池）**：
   - `S = 4_194_304_000L, N = 8` → `share = 524_288_000L`、`rem = 3_670_016_000L`、`share + rem == S`、`share <= 单块容量`、`rem <= cap*(N-1)`
   - 循环 totals 用 long：`{0, 1, cap-1, cap, 5L*cap, 8L*cap, 4_194_304_000L, 4_718_592_000L, 9L*cap}`，N=1..18（部分 N 会 clamp 到 N*cap）
3. **allocate long**：
   - `allocate(4_194_304_000L, 524_288_000, {4,4}, 0)` → `{2_097_152_000L, 2_097_152_000L}`
   - `allocate(4_718_592_000L, 524_288_000, {9}, 0)` → `{4_718_592_000L}`
   - 溢出 clamp：`allocate(10_000_000_000L, 524_288_000, {3}, 0)` → `{1_572_864_000L}`
   - 余数 / 主单元优先沿用现有用例
4. **BatteryEnergyStorage long 账本 + int 适配**：
   - `new BatteryEnergyStorage(4_194_304_000L, 8_388_608L, 8_388_608L)`：循环 300 次 `receiveEnergy(8_388_608, false)` → `storedLong() == 2_516_582_400L`（> int 上限）、`getEnergyStored() == Integer.MAX_VALUE`、`getMaxEnergyStored() == Integer.MAX_VALUE`
   - 继续充到 `storedLong() == 4_194_304_000L`；再 `receiveEnergy(1,false)==0`
   - `setStored(4_194_304_000L - 100)` + `receiveEnergyLong(10^12,false) == 100L`
   - `extractEnergy(int)` 在 `storedLong == 3_000_000_000L` 时按速率扣减；`simulate` 不改
   - `configure(10B, 10B, 10B)` + `receiveEnergyLong(5_000_000_000L,false) == 5_000_000_000L`
   - 单块 9 档既有断言应全部保持通过（int 包装）
5. **NBT 旧 int 兼容**：
   - 手工构 `CompoundTag`：`putInt("Energy", 123_456_789)` → BE `loadAdditional`（或模拟 `readEnergyCompat`）读出 `123_456_789L`；`putLong("Energy", 4_194_304_000L)` 读出 `4_194_304_000L`；`putShort/putByte` 也可读；缺失 = 0
   - `saveAdditional` 写出的 `Energy` tag 类型为 `Tag.TAG_LONG`
6. **组件旧 int 兼容 / long**：
   - 旧 int NBT 经 `BATTERY_CHARGE` persistent codec 解码为 `Long`（例如 24_000 → 24_000L）
   - 编码总为 TAG_LONG；`4_194_304_000L` 可存 / 读回
   - tooltip / 读数千分位 long 文本（可抽 `fmt(long)` 或纯算术：`4_194_304_000` → `"4,194,304,000"`）
7. **比较器 / 百分比 long**：`stored=3_000_000_000L, cap=4_194_304_000L` → `signal = floor(15×3e9/4.194304e9) = 10`；`percent = floor(100×3e9/4.194304e9) = 71`（避免 `stored * 15` 先截 int）。

## 风险 / 取舍

- **外部 FE 能力读数饱和**：第三方连接器/机器通过 `IEnergyStorage.getEnergyStored()/getMaxEnergyStored()` 只能看到 ≤ `Integer.MAX_VALUE`；若外部逻辑用 `maxStored - stored` 自己算 room，在存量 >2.147B 后会以为满了而停止灌电。我方 `PowerConnectorNetwork` 用 `receiveEnergy(room, true)` 探测，不受影响（已核对）。单次 `receiveEnergy/extractEnergy` 入参是 int，每次最多 2.1B，但可多次调用、long 记账不丢。
- **`getEnergyStored()` 夹取值不是真存量**：护目镜 / 读数 / 比较器 / NBT / 物品组件都走 long API，不依赖该 int 读数；只有外部 FE 能力受限。
- **`BatteryEnergyStorage` 脱离 `check_energy_sink` 的 `extends` 守护**：见上，本次未改工具；如需可补 `implements IEnergyStorage` 的专门规则。
- **旧版回读新存档**：`Energy` 为 long tag，旧版 `getInt` 会读 0（旧版本来也处理不了 >int 合并池）。
- **`15L * stored` / `*100` 溢出边界**：世界高度上限下最大池 ~3.4e12 FE，×15 / ×100 远小于 long 上限（9.2e18），安全。
