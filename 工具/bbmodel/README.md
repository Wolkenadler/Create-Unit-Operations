# 工具/bbmodel —— 旧 Blockbench 源现状 + 新手工源规则

> 工作流见 `.dsh/skills/unit-operations-blockbench/SKILL.md`；校验器与导出/落位细节见 `工具/blockbench/README.md`。
> 本目录现有 `.bbmodel`/PNG **不得**移动、删除或批量改写。

## 现状（2026-12-30 实查）
- 共 **98 个 `.bbmodel` + 41 个 PNG**（139 个文件，约 3.0 MiB，全部已被 Git 跟踪）。
- 98 个 `.bbmodel` 的 `meta.model_format` 全是 `java_block`、`format_version` 全是 `3.2`（旧版 Blockbench 写出；本机 Blockbench 5.2.1 可读旧格式、存档会写 5.0）；共 306 条贴图，全部是 `data:image/png;base64` 内嵌，无动画字段。
- 目录：`chemistry/`、`electrolysis/`、`gas_chamber/V1..V8`、`gas_pipe/{A,B,C}`、`gas_port/{A..D}`、`gas_pump/`、`gas_tank_v2/`、`lithography/`、`machines/{machine_tool,lathe}`、`separator/`。
- **这些不是“手工真值源”**：多数是旧 `gen_*` 脚本按当时管线写出的产物/迭代快照。实查 `工具/*.py`：
  - 写口：`gen_pool3d.py` → `chemistry/`、`electrolysis/`；`gen_gas_pump.py` → `gas_pump/`；`gen_lithography.py` → `lithography/`；`gen_machines_bbmodel.py` → `machines/`（脚本头写的是从 `src/.../models/block/` 读旧 machine_tool/lathe 模型反推；当前 models/block 已找不到这组旧模型，未验证能否运行，**不要盲跑**）。
  - 只读消费者：`gen_machines_3d.py`、`gen_anchor_compare.py`、`gen_shaft_compare.py`、`gen_shaft_front_back.py` 读 `machines/**/` 的旧 `.bbmodel` 算对照/预览；`pool_lib.py`、`litho_lib.py` 等是这些旧链的构建库。
  - `gen_gas_pipe.py` 是 **RETIRED 占位**（旧 gas_pipe 皮肤已退役，现行 gas_pipe 走 `gen_gas_pipe_mp.py` / `gen_gas_smart_pipe.py`）。`gas_chamber/`、`gas_port/`、`gas_tank_v2/`、`separator/` 未发现当前顶层工具脚本直接读写其 `.bbmodel`，按历史快照保存。
  - 与现役名重合：只有 `lithography/` 的 12 个部件名（`casing`、`control_panel`、`fe_port`、`frame_beam`、`frame_post`、`lens_barrel`、`plinth`、`reticle_stage`、`source_chamber`、`vent_panel`、`viewport`、`wafer_stage`）仍是现行 `models/block/*.json`/blockstate 的名字；它们由 `gen_lithography.py` 生成，**不是**这些旧 bbmodel 的生效源。gas/machines/chemistry 等旧 bbmodel 名字在当前 models/block 中已无同名生效件。
  - 旧文件有真实结构问题（校验器实测：`gas_tank_t4.bbmodel` 4 个 `from>to`；10 个文件共 96 个零面 element；整台拼合件大量元素超出 MC 单元素 [-16,32]），不能当干净模板直接导出。
- 价值：历史设计迭代、旧机床/池子/光刻机对照和部分预览脚本的只读输入。**保留、只读引用，不覆盖、不删。**

## 新增手工源规则（2026-12-30 起）
1. 新独立 Blockbench 工程放 **`工具/bbmodel/source/<id>/<id>.bbmodel`**，贴图 PNG 放同目录（或 `textures/` 子目录）；`<id>` 统一 `uob_<subject>[_<part>]`（如 `uob_arc_smelter`、`uob_arc_smelter_chamber`），贴图名 `uob_*.png`。源进入 Git。`source/` 首次建模时创建，**不要**往任何旧子目录里塞新源。
2. `.bbmodel` 内嵌贴图时必须同时保留外置 PNG（设计源的一部分）；Blockbench 里贴图 Namespace=`unit_operations`、Folder=`block`（物品 `item`）。
3. **先预览后实装**：先交 `.bbmodel`+贴图源、离线可看的 HTML 预览与贴图样张（放 `预览/<主题>-YYYYMMDD/`，标明“方案/待拍板”），等用户明确确认后才导出到 `工具/blockbench/out/<id>/` 并落位 `src/`。用户明确只要图片（贴图试作）时只交 PNG。不自动开浏览器；`预览/` 是重要设计资产，保留旧稿、不覆盖不删（主仓白名单 + 完整本地归档仓，见 `预览/INDEX.md` 与 `memory/DSH_HANDOFF.md`）。

## 快速自检
```powershell
python 工具/blockbench/check_bbmodel.py --check-target uob_example
python 工具/blockbench/check_bbmodel.py 工具/bbmodel/source/uob_example/uob_example.bbmodel
python 工具/blockbench/check_bbmodel.py --structure-only 工具/bbmodel/chemistry/chemistry_pool.bbmodel   # 只读审计旧件
```
