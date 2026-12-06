# HITL 四模式、边界四动作与图演化白名单

> 来源标注：`[官方工件]` = ANR specs/schema（编号—机制映射确认）；`[论文事实]` = arXiv:2611.23243（定义与四动作原文）；`[工程实现]` = 本技能适配。
> 措辞纪律：HITL 模式与 R1–R4 的**编号**来自仓库工件，论文正文逐字复核状态见 `fact-corrections.md`。统一写「论文定义的机制（仓库实现中记为四模式 / R1–R4）」。

## 1. HITL 四模式 `[官方工件]`

| 模式 | 语义 | 触发字段 | 示例 prompt |
|---|---|---|---|
| `predefined` | 确定性，每次必停 | `when: {tool: <name>}` | "Approve writing the deliverable to the designated workspace?" |
| `conditional` | mesh 按调用参数求值 | `when.tool` + `condition` 表达式 | "A candidate was already handled. Remove or justify." |
| `agent_initiated` | agent 自己拿不准时主动升级 | `allowed_for: [agent names]` | "Agent requested human review." |
| `platform_initiated` | 平台按累计次数/状态触发 | `trigger` 表达式（如 `count_of('write_deliverable') >= 2`） | "Two or more write attempts — verify no re-write." |

**工程约束** `[工程实现]`：
- `condition` / `trigger` 里引用的外部集合（如 `PRIOR_RECOMMENDED`）必须**外部注入**，不得硬编码。
- `candidates[]` 的字段结构（`source_file` / `stars` / `verified_at`）是假定 schema，需与生成器输出对齐后使用。
- R4（`instantiate_template`）无论规则如何，mesh 一律强制 HITL `[官方工件]`。

## 2. 边界策略四动作 `[论文事实 §III-B1]`

论文原文四类结果：

| action | 语义（原文要点） |
|---|---|
| `allow` | 交互原样通过 |
| `block` | 终止交互并返回结构化拒绝 |
| `sanitize` | 内容修改后放行（如脱敏、参数钳制） |
| `escalate_to_human` | 暂停交互并触发人工复核 |

方向 `[论文事实]`：`ingress` 检查外部→应用流量；`egress` 检查应用→外部流量。

配置字段 `[官方工件]`：`id` / `direction` / `tool` / `content_arg` / `action` / `match`（正则数组）/ `for_callers` / `message`；可选 `replacement`（sanitize 用）、`data_sensitivity_at_least`（escalate 用）。

**模板示例** `[工程实现]`：
- ingress：`sanitize_untrusted_text` — 对第三方文本做 instruction-like payload 净化（对应论文「ingress 净化规则必须保留」）。
- egress：`block_write_outside_workspace` — 阻止写到技能库 / 公众号草稿 / 只读输入目录。

**覆盖缺口（必须随策略一起披露）** `[工程实现]`：egress 的 `block` 在 envelope 里是**声明**，内置 `write_gate.py` 只对受保护路径 + 高危内容提供硬闸实证；公众号草稿路径**无硬闸**。详见 `fact-corrections.md` 第 5 节。

## 3. 图演化白名单 R1–R4 `[官方工件]`

| 标签 | `kind` | 机制 | 关键字段 |
|---|---|---|---|
| R1 | `spawn_instance` | 派生声明 agent 的并发实例 | `of_agent` / `max_concurrent` / `for_callers` |
| R2/R3 | `acquire_capability` | 运行时获取工具或委托目标 | `capability_kind` / `capability_name` / `requires_hitl` / `reason_required` |
| R4 | `instantiate_template` | 运行时实例化模板 agent | `template` / `max_total` / `for_callers`；**一律强制 HITL** |

**白名单语义** `[官方工件]`：`permitted_changes` 是允许列表，未列出即拒绝。创建工具、写技能库、对外发布等若不在列表，默认拒绝。

## 4. 权限派生表（模板 → 允许集）`[工程实现]`

1. 收集 `tools[].name` 为工具全集。
2. 对每个 agent，允许集 = `agents[agent].tools` ∪ 该 agent 经 `acquire_capability` 可获得的工具。
3. 引用一致性门禁：任何 agent 引用了不在工具全集的名字 → FAIL（见 `scripts/envelope_gate.py` 的 `check_schema_complete`）。
4. 写权限隔离：scout 无写工具；只有 writer 有 `write_deliverable`，且 `boundary_policies` egress block + `hitl_checkpoints` predefined 双重约束。

## 5. 与内置门禁的映射 `[工程实现]`

> v0.2.1 起门禁脚本内置于 `scripts/vendor/`，跨机无需安装护栏栈；换机先跑 `--selftest` / `--verify-vendor` 确认 5/5 SHA256。`GATE_*` / `GATE_REDFLAGS_DIR` 可覆盖为实盘版本（路径失效回退内置；外部脚本哈希不校验，需自行确认来源）。原「本机门禁」表述已作废。

| envelope 声明 | 内置门禁（可覆盖） | 证据强度 |
|---|---|---|
| 七段字段完备 / 引用一致 | `envelope_gate.check_schema_complete()` | 强（离线纯函数，selftest 覆盖） |
| 示例已填完 | `check_no_placeholders()`（v0.2.1） | 强（残留 `TODO_*` 即 FAIL） |
| 技能交付规范 | `spec_audit.py --json --strict` | 强（18 项 C01–C18；SKIP 转 FAIL） |
| 写技能库（带危险内容） | `write_gate.py --mode pre` | 强（真实 deny 实证，限受保护路径 + HIGH 内容） |
| 发公众号草稿 | 仅 egress 声明层 | **弱（无硬闸实证）** |
| envelope 文本安全 | `redflags.scan_text` | 中（high 级拦截） |
| 一票否决 | `gate_check.py --result` | 强（非 true 即 reward=0） |
