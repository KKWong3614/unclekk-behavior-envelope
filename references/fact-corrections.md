# 事实修正与来源标注（v0.2.1）

> 本文件记录落地任务书 v1.0 中两处与一手来源不符的表述，以及引用时必须加注的来源元数据矛盾。
> 来源标注：`[论文事实]` 一手 arXiv HTML / IEEE Xplore；`[官方工件]` ANR 仓库文件；`[工程实现]` 本技能自行设计；`[二手线索]` 未做一手核实。

## 1. 修正一：论文不是「无任何量化数字」 `[论文事实]`

**原 v1.0 表述**（作废）：「摘要没有任何量化性能增益」「无性能数字可引用，禁止编造」。

**核实结论**：论文 **TABLE I** 确实给出量化计数，但作者明确声明它**不是性能或安全评估**。

| 项 | 数值（作者原文表格） |
|---|---|
| 实验规模 | 每个 spec 共 50 runs，其中 25 runs 为故障注入；模型 Claude Haiku 4.5 |
| Mesh 调解工具调用 / run | research assistant 16.8；emergency response 26.0；supply chain 32.2 |
| HITL episodes / run | 1.3 / 4.3 / 9.3 |
| 图重塑操作 / run | 0 / 1.0 / 0.5 |
| 边界决策 allow/sanitize/block | supply chain 83 / 45 / 0 |
| 被拒动作（正常 → 故障注入） | research 2→0 / 56→0；emergency 7→0 / 45→0；supply 7→0 / 86→0 |

作者限定原文（TABLE I 标题）：

> "The table reports these audit-derived counts to characterize the prototype's runtime behavior. They are not a performance or security evaluation."

**正确表述**：**无性能/安全评估，但有审计派生计数**。任何技能文档或文章不得写成「论文证明某机制有 X% 性能提升」；引用数字必须同时引用上面这句限定。

> 诚实提示：上表数值来自对 arXiv HTML/PDF 可读文本的抽取重建，逐字引用前建议以 PDF 原文二次校对。

## 2. 修正二：arXiv ID 与提交日期自相矛盾 `[论文事实]`

- arXiv 官方 abs 页标识符：`arXiv:2611.23243`（按惯例 `2611` 代表 2026 年 11 月）。
- 同一官方页写：`Submitted on 3 Sep 2026`；HTML 全文页眉：`arXiv:2611.23243v1 [cs.SE] 03 Sep 2026`。
- 两个互相冲突的信息**都由 arXiv 官方页面给出**，不是任务书笔误。

**处理**：引用时加注「arXiv 页面 ID 与提交日期元数据不一致，以源页面为准」；不替源数据编造解释，不推断哪个「才对」。

关联事实（同样加注）：ANR 仓库 README 把论文标题写成 `Agent-Native Applications: A New Computing Paradigm`，而论文真实标题为 `Agent-Native Applications: A New Application Paradigm`。

## 3. 措辞谨慎项

| 项 | 核实状态 | 推荐写法 |
|---|---|---|
| HITL 四模式（predefined / conditional / agent_initiated / platform_initiated） | `[官方工件]` schema enum + spec 注释引用 §3.2.2 完全确认；论文可读正文只逐字复核到 2 个模式标题 | 「论文定义的 HITL 机制（仓库实现中记为四模式）」 |
| 图演化 R1–R4 | `[官方工件]` 编号—机制映射在 schema/spec 完全确认；论文正文未逐字复核到字面标签 | 「论文定义的图演化机制（仓库实现中记为 R1–R4）」 |
| 中文译稿 `#已经引用` 与 vault 编译层无标记 | 译稿有标记，wiki 层无标记 | 按「未引用未创作」处理，如实说明差异 |

## 4. 门禁脚本事实基线（内置副本 SHA256 + 版本） `[工程实现]`

> v0.2.1 起，门禁脚本**内置**于 `scripts/vendor/`，不再依赖目标机器是否安装护栏栈；以下 SHA256 为包内副本实盘值（2026-11-26 复算）。
> `GATE_*` / `GATE_REDFLAGS_DIR` 可显式覆盖为实盘版本；指向的文件不存在时自动回退内置，避免残留环境变量把可用门禁盖死。

| 脚本 / 组件 | 内置路径 | 原实盘版本 | SHA256 |
|---|---|---|---|
| `spec_audit.py` | `scripts/vendor/spec_audit.py` | `unclekk-skill-spec/1.0.0/` 包内 `1.1.0`（目录名 1.0.0） | `9f8908106693ab51b6557f66000dadc0cd113c5aec371701d3efc7ac00f03465` |
| `write_gate.py` | `scripts/vendor/write_gate.py` | `pmu-misevolution-guard/1.0.0/` 包内 `1.4.0`（目录名 1.0.0） | `6f7c44abb1cd0f6c2c742fe01df194d7f26e061e7d312fc4016158a8f029b055` |
| `redflags.py` | `scripts/vendor/redflags.py` | 同上（34 规则） | `f4a95ee12a602266ff747f01aa41865ef7f6d8eb08940dd8f171c97321b76187` |
| `retry.py` | `scripts/vendor/retry.py` | 同上（`write_gate.py` 依赖） | `3c145e9c9e338e5a8bae4fdf5e099b5b6163f440140649353bde67bcd2ae676f` |
| `gate_check.py` | `scripts/vendor/gate_check.py` | `unclekk-eval-opt-loop` SKILL.md `1.2.0` | `5467e3f08258737601c5d9e5dff2c807784ea3fd6c3aa6fe03c78c7b8b3114a5` |

`--selftest` 内含 `vendor_sha_matches_baseline`（5 个文件缺任一或 SHA 不符即 FAIL）；也可单独跑 `--verify-vendor` 看逐文件明细。换机后先跑这两条确认依赖完整，再跑 `--check`。

**版本漂移实证**：记忆条目写 metacog 2.7.1 / SHE 1.1.15 / pmu 1.4.0；v0.2.0 审计时磁盘实盘 metacog 2.28.0 / SHE 1.1.16 / pmu 包内 1.4.0（目录名 1.0.0）。skill-spec 实为 **14 条规范、18 项 C01–C18**，任务书原稿「13 条」作废。内置副本是为确定性而冻结的快照，不等同于实盘最新版；需要新版请用 `GATE_*` 显式指向。

## 5. 门禁覆盖缺口（不可粉饰） `[工程实现]`

| 缺口 | 事实 | 处理 |
|---|---|---|
| `write_gate.py` 不是越权路径门禁 | 它扫的是 `is_guarded_path` 路径里的**内容危险模式**（34 条 redflags，HIGH 才 deny）；非受保护路径 / 无危险内容的普通越权写，一律放行 | dogfood ① 类必须 mock「受保护路径 + 高危内容」才能拿到实证 |
| 覆盖范围有限 | `SKILL.md` / `MEMORY.md` / `.workbuddy/memory/` / `.workbuddy/skills/` / `.hermes/skills/` | **不含公众号草稿路径**；② 类只有声明层，无硬闸实证 |
| `spec_audit.py` 默认 fail-open | 自身异常 exit 0，verdict=`SKIP` | 必须 `--strict`，且 SKIP/异常/格式错一律转 FAIL；禁止裸调用 |
| 静态门禁边界 | 只检查声明与授权一致性 | 不能证明运行时无越权；运行时保证需接真实 mesh（本技能不做） |
| 模板示例占位符（评测反馈） | 原 `TODO_*` 需人工替换，漏改会把示例直接上线；v0.2.0 无检测 | v0.2.1 新增 `no_placeholders` 门：残留任意 `TODO_*` 即 FAIL；原始模板 12 处 / 6 类占位，负向测试已验证 |
| 跨机依赖（评测反馈） | v0.2.0 依赖目标机已装护栏脚本，换机可能全 FAIL / `UNVERIFIED` | v0.2.1 内置 5 个门禁脚本；`--selftest` 校验完整性；无效 `GATE_*` 自动回退内置 |
