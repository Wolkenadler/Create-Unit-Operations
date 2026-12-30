# 计算机数据网络 · 数据接线柱改小 + 数据线改样式 + 真连上（2026-12-30）

> 本文件由收尾/交接用：记录改动、离线校验结果、以及 **`UnitOperationsSelfTest.java` 需要同步的条目**
> （本任务按要求**未修改** `UnitOperationsSelfTest.java`，**未跑 gradle / 构建并自证.sh**，未部署、未 commit）。

---

## 1. 新方块：`unit_operations:data_connector`（数据接线柱 / Data Connector）

| 项 | 值 |
|---|---|
| 方块 id | `unit_operations:data_connector`（`DataConnectorBlock`，无 BE） |
| 物品 | `ModComputerBlocks.DATA_CONNECTOR_ITEM`（`registerSimpleBlockItem("data_connector", ...)`），已并入 `ALL_BLOCKS` / `ALL_ITEMS`（创造页 computing 自动收录） |
| 造型 | 6 向表面贴装小接线柱：钢底座法兰 6×2 → 暖瓷柱身 4×2 → 蓝青数据识别环 4×1 → 钢/蓝青接线耳 2×2；总高 **7 px**（最大截面 6×6）；与高压/特高压电力连接器（瓷柱 + 紫铜顶帽，HV 4×4/7px、UHV 6×6/9px）区分 |
| 盒表（本地基形 `facing=down`=柱身朝上，与 Java/生成器同一份真值） | `(5,0,5)-(11,2,11)` / `(6,2,6)-(10,4,10)` / `(6,4,6)-(10,5,10)` / `(7,5,7)-(9,7,9)` |
| 朝向 | 6 向 `FACING`（`BlockStateProperties.FACING`）= **被贴宿主的那一面**（`getClickedFace().getOpposite()`），可贴地面 / 天花 / 四侧任意实体面；`canSurvive` 查宿主对应面 sturdy；宿主没了 `neighborChanged` 掉落自身；`onRemove` 清 Links 并返还数据线 |
| 形状 / 特性 | 按 FACING 旋转的小 VoxelShape（选取/描边）；`noCollission` + `noOcclusion` + 需镐 + 金属声 + `pushReaction(BLOCK)` |
| 锚点（数据线） | 接线耳顶面：方块中心沿 `facing` 方向偏移 `(8 − 柱高)/16` 格 = **1/16**（柱高 7px）；旧 CA 小连接器柱高 5px → 3/16 |
| 资产 | `工具/gen_computer_connector_assets.py`（幂等；连跑两次第 2 次 0 写）生成 6 张 16×16 贴图、模型、物品模型、6 向 blockstate、loot table、配方 `craft_data_connector`（铜板+红石+铁板→2）、lang、pickaxe 标签；贴图审计：每面 3–7 色（侧 7 / 顶 4 / 底 4）、通道 ≤ 238（最大 227）、无孤立像素（4 邻）、六面两两不雷同 |

## 2. 兼容策略（主用新方块，旧 id 仍认）

- `TerminalNetworkState`：
  - 保留 `CONNECTOR_ID = "createaddition:connector"`（旧存档 / 旧蓝图 / 自测锚点）；
  - 新增 `DATA_CONNECTOR_ID = "unit_operations:data_connector"` 与 `isConnectorId(String)`；
  - `kindOfId`（6 邻接成边）与 `rescan` 的链接对端校验全部改走 `isConnectorId`。
- `ComputerCableInteractions.isConnector` / `discover`、`ComputerNetworkEvents`（右键 / 拆 / 放 / 爆炸 / 活塞）全部改走 `isConnectorId`。
- 结论：新放置用 `data_connector`；旧存档里的 `createaddition:connector`、旧蓝图里的 CA 接线器仍被识别为接线柱，旧 Links 照常有效。

## 3. 数据线渲染（`client/ComputerWireRenderer.java` 第 2 版）

- 改成创想附加线样式（与 `PowerWireRenderer` 同口径）：无贴图纯色四边形带 `RenderType` = `POSITION_COLOR_LIGHTMAP` + `QUADS` + `RENDERTYPE_LEASH_SHADER` + `NO_TEXTURE` + `NO_CULL` + `LIGHTMAP`，光照片着色。
- 24 段垂弧：`sag = sin(f·π) × 0.5 × min(1, 距离 / 32)`（照 CA `hang`，最大链接距离 32）。
- 配色：线身蓝青 `#3FA7A3`（`0x3F/0xA7/0xA3`）；两端各 10% 为稍粗黄铜端套 `#C9A227`（`0xC9/0xA2/0x27`）；每段两根交叉色带（水平 + 竖直 0.7× 明度，CA 扭转明暗）。
- **锚点修复**：旧版用 `center + facing × 0.40`，方向反了（`facing` 指向宿主，柱身朝 `facing.getOpposite()`）且偏移不对；现按 `center + facing × (8 − 柱高)/16` 精确落在接线耳顶面（`data_connector` 7px→1/16；旧 CA 小连接器 5px→3/16），仍只按属性名 `"facing"` 读取，不 import 创想附加类。
- 链路数据仍走现有 `ComputerLinkSyncPayload` / `ComputerWireSync` / `ClientComputerWireCache`，两端区块都加载才画，断开即消失。

## 4. 「真的连上」链路核对与修复（三个真实 bug）

1. **【根因】远程两柱永远连不上**（`ComputerCableInteractions.handleConnectorClick`）：
   旧代码 `discover(server, start, data)` 只从起点 A 沿 6 邻接 + 已有 Links 做 BFS；目标 B 不在 A 的连通分量里时不会出现在 `nodes`，`ComputerCableGraph.checkLink(A, B, nodes, links)` 的 `isConnector(b, nodes)` 直接判假 → 返回 `LINK_NOT_CONNECTOR`（提示“只能连接创想附加小型接线器”），线永远建不上。
   **修复**：发现 A 所在分量后，若 `nodes` 不含 B，再 `nodes.putAll(discover(server, pos, data))` 合并 B 所在分量，再交给 `checkLink`（两端识别、≤32 格、≤6 条/柱、重复、合并组件 ≤512 全部照常校验）。
   已用纯图测试复现：A-only `checkLink = 2 (LINK_NOT_CONNECTOR)`；合并后 `= 0 (LINK_OK)`；加链后 `componentFrom(terminal)` = OWNER_OWNED / terminals=1 / connectors=2 / links=1。
2. **蓝图接线柱朝向写反**（`工具/gen_blueprint_computer.py` `conn_facing2`）：
   旧映射把 facing 写成“背对支撑”的方向（支撑在西 → 写 `east`）；但 CA 的 `canSurvive` 与我方 `DataConnectorBlock` 都是 `facing` = 宿主方向（`pos.relative(facing)` 是宿主）。蓝图铺下后接线柱 `canSurvive=false` / 可能立刻掉落。
   **修复**：facing 直接取支撑所在方向（西→`west`、南→`south`、北→`north`、东→`east`），并在生成期 + NBT 回读期断言每根接线柱 `pos.relative(facing)` 都是支撑方块。新蓝图 18 根全部 `facing=west`。
3. **活塞误剪**（`ComputerNetworkEvents.onPiston`）：
   旧代码只要活塞正前方是接线器就无条件 `cleanupConnectorRemoved`；我方新接线柱 `pushReaction=BLOCK` 推不动，链接本应有效。
   **修复**：活塞后若正前方仍是接线柱（仍在原位）则不清理；只有已不是接线柱（被推走/推毁/顶掉）才清理并返还数据线。

其它核对结论（现有实现已闭环，未改）：
- 交互入口：`ComputerNetworkEvents.onRightClickBlock`（服务端优先于方块/物品 use，处理成功 cancel=SUCCESS）+ `DataCableItem.useOn` 兜底；新方块 id 由 `isConnectorId` 识别，客户端 `DataCableItem.useOn` 也认新 id。
- 终端 / 柜机 / 接线柱 6 邻接自动成边；接线柱之间 Links 存 `ComputerLinkSavedData`（每维一份），`addLink` 后 `ComputerWireSync.broadcast` + `ComputerNetworkManager.markAllDirty`；终端下一 tick rescan BFS（6 邻接 + Links）即可跨接线柱认到远处柜机。
- 拆 / 爆炸 / 宿主消失：`BreakEvent`、`ExplosionEvent.Detonate`、新方块 `onRemove`（覆盖宿主被拆 `neighborChanged` 的路径）统一 `cleanupConnectorRemoved`（清 Links + 掉数据线 + 广播 + 标 dirty）；重复调用幂等（`degreeOf==0` 直接返回，不重复退款）。
- 渲染同步：登录 / 重生 / 换维 `ComputerWireSync.sendTo`；连 / 断 / 清链 `broadcast`；客户端 `ClientComputerWireCache.update` 整体替换。

## 5. 蓝图 / 文案 / 资产

- `工具/gen_blueprint_computer.py`：
  - X 符号 → `unit_operations:data_connector`（仅 `facing` 属性，不再写 `mode/variant`）；回读断言 `set(props)=={"facing"}` 且 `pos.relative(facing)` 是宿主；
  - 重新生成并回写 `src/main/resources/assets/unit_operations/schematics/晶体管机房-拉线分散蓝图.nbt`（54×1×5 / 72 格 / 18 接线柱 / 17 计划链接，幂等：两次 md5 相同）与 `工具/计算设备新蓝图补线说明.txt`。
- `工具/gen_computer_v6_assets.py`：更新手册 `manual.computer_architecture.l3/l12/l14`（中英）、`data_cable` 消息（`not_connector` 等）、`data_cable` JEI 文案，并补 `data_connector` 方块/物品名键；连跑两次第 2 次 0 变更。
- `client/ManualLayout.java`：同步 l3/l12/l14 中文 fallback 文案。
- `lang/zh_cn.json` / `en_us.json`：另直接更新了非生成器维护的 `jei.unit_operations.info.transistor_computer_terminal.1`（中英）——主用数据接线柱 + 注明旧 CA 接线器兼容；新增 `jei.unit_operations.info.data_connector.1`。
- `client/jei/UnitOperationsJeiPlugin.java`：为 `DATA_CONNECTOR_ITEM` 注册 JEI 信息页。
- `client/BlueprintInstaller.java`：注释同步。
- 其它源码注释同步：`ModComputerBlocks`、`DataCableItem`、`ComputerCableGraph`、`ComputerLinkSavedData`。

## 6. 检查结果（全部离线，未跑 gradle）

| 检查 | 结果 |
|---|---|
| 离线 `javac`（12 个改动/新增 Java 文件，cp=build/classes/java/main + neoforge merged + libraries + libs/jei + annotations） | **exit 0** |
| 纯 Java 图测试（旧 A-only discover 复现 bug / 合并后 checkLink OK / componentFrom 归属） | **SELFTEST_OK** |
| `python 工具/check_lang_keys.py` | exit 0（注册面 504 方块 / 335 物品 × 2 份 lang 全覆盖，含 data_connector） |
| `python 工具/check_blockstates.py` | exit 0（504 个 blockstate 全合法） |
| `python 工具/check_model_uv.py --quiet` | exit 0（7373 模型 UV ≤16、贴图齐全） |
| `python 工具/check_model_faces.py` | exit 0（每 element 1..6 面） |
| `python 工具/check_model_solid.py --all` | exit 0（无穿模 / 无同向共面） |
| `python 工具/check_blueprint_installer.py` | exit 0（6 Java 判据 + 2 蓝图判据 + 注入自证） |
| `python 工具/gen_computer_connector_assets.py`（跑两次） | 第 1 次 11 写/0 未变 + lang 3+3 + pickaxe updated；第 2 次 0 写/11 未变；贴图审计通过 |
| `python 工具/gen_blueprint_computer.py`（跑两次） | md5 一致；72 格 / 18 接线柱 / 17 链接 / facing 指向宿主断言通过 |
| `python 工具/gen_computer_v6_assets.py`（跑两次） | 第 1 次仅 2 个 lang 变化；第 2 次 0 变更 |

## 7. `UnitOperationsSelfTest.java` 待同步条目（本任务未改自测）

1. **第 159 组 · 新蓝图断言（约 `UnitOperationsSelfTest.java:40116-40128`）** — 当前必红：
   - 标题/断言里的 `wiredBp.contains("createaddition:connector")` 改为 `wiredBp.contains("unit_operations:data_connector")`；
   - 去掉 `wiredBp.contains("mode") && wiredBp.contains("none") && wiredBp.contains("variant") && wiredBp.contains("default")`，改为断言 `!wiredBp.contains("createaddition:connector") && !wiredBp.contains("mode") && !wiredBp.contains("variant") && wiredBp.contains("facing")`；
   - 可顺带断言 `minBp` 同样不含 `data_connector`（保持现状即可）。
   - 建议补充：
     - `ModComputerBlocks` 源码含 `"data_connector"`、`DATA_CONNECTOR`；
     - `TerminalNetworkState` 含 `DATA_CONNECTOR_ID = "unit_operations:data_connector"` 与 `isConnectorId(`；
     - 资源存在：`blockstates/data_connector.json`、`models/block/data_connector.json`、`models/item/data_connector.json`、`textures/block/data_connector_{north,south,east,west,up,down}.png`、`loot_table/blocks/data_connector.json`、`recipe/craft_data_connector.json`；
     - lang 键 `block.unit_operations.data_connector` / `item.unit_operations.data_connector` / `jei.unit_operations.info.data_connector.1`；
     - 连接链路修复锚点：`ComputerCableInteractions` 含 `nodes.putAll(discover(server, pos, data))`；`ComputerNetworkEvents` 活塞分支含 `stillConnector`；`ComputerWireRenderer` 含 `DataConnectorBlock.HEIGHT_PX` 与 `LEGACY_CA_HEIGHT_PX`。
2. **保持绿灯的既有断言（无需改，但请注意别被误改）**：
   - `TerminalNetworkState.CONNECTOR_ID = "createaddition:connector"` 字符串**保留**（兼容旧存档），故 39953 行仍绿；
   - `ComputerWireRenderer` 里 `0x3F / 0xA7 / 0xC9 / 0xA2`、`"facing"`、`if (!level.isLoaded(a) || !level.isLoaded(b))`、`AFTER_TRANSLUCENT_BLOCKS`、无 `com.mrh0` 均**保留**，故 39984 行渲染断言仍绿；
   - `ModComputerBlocks` 中未出现 `"transistor"` 字面量，39887 行仍绿；
   - `ComputerCableInteractions` / `DataCableItem` 的既有锚点（`data.addLink(`、`ComputerCableGraph.checkLink(`、`ComputerWireSync.broadcast(`、`cleanupConnectorRemoved(`、`START_TTL_TICKS = 600L` 等）均保留。
3. 本任务**未改** `UnitOperationsSelfTest.java`，也**未跑** gradle / `构建并自证.sh`；收尾 agent 构建前请按第 1 条同步自测，再跑自测确认。

## 8. 改动文件清单

新增：
- `src/main/java/com/rog/unit_operations/block/DataConnectorBlock.java`
- `工具/gen_computer_connector_assets.py`
- `工具/_COMPUTER_CONNECTOR_STATUS.md`（本文件）
- 资源：`blockstates/data_connector.json`、`models/block/data_connector.json`、`models/item/data_connector.json`、`textures/block/data_connector_{north,south,east,west,up,down}.png`、`loot_table/blocks/data_connector.json`、`recipe/craft_data_connector.json`

修改：
- Java：`bootstrap/ModComputerBlocks.java`、`blockentity/TerminalNetworkState.java`、`block/ComputerCableInteractions.java`、`block/DataCableItem.java`、`bootstrap/ComputerNetworkEvents.java`、`client/ComputerWireRenderer.java`、`client/ManualLayout.java`、`client/BlueprintInstaller.java`、`client/jei/UnitOperationsJeiPlugin.java`、`research/ComputerCableGraph.java`、`research/ComputerLinkSavedData.java`
- 资源：`lang/zh_cn.json`、`lang/en_us.json`、`data/minecraft/tags/block/mineable/pickaxe.json`、`schematics/晶体管机房-拉线分散蓝图.nbt`（重新生成；`小型机房-最省蓝图.nbt` 内容未变）
- 工具：`工具/gen_blueprint_computer.py`、`工具/gen_computer_v6_assets.py`、`工具/计算设备新蓝图补线说明.txt`（重新生成）
