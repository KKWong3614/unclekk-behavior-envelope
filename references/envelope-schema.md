# 行为信封字段说明（七段 + 五子段）

> 来源标注：`[官方工件]` = ANR 仓库 `agent-native-apps/ANR` 的 specs / schema；`[论文事实]` = arXiv:2611.23243；`[工程实现]` = 本技能设计。
> 官方 schema：`docs/schema/anr-spec-v0.json`（JSON Schema draft 2020-12，title "Agent-Native Application Specification"，`x-supported-spec-versions: ["0.1"]`），生成命令 `uv run python -m anr.schema`。
> spec 样例：`specs/README.md`、`specs/research_assistant.yaml`、`specs/inbox_triage.yaml`、`specs/supply_chain.yaml`、`specs/emergency_response.yaml`。本技能**不复制仓库代码**，只对齐字段骨架。

## 1. 顶层七段 `[官方工件]`

| 段 | 必填（官方 schema） | 作用 |
|---|---|---|
| `application` | ✅ | 应用身份与任务描述：`name` / `version` / `description` / `example_task` |
| `data_sources` | — | 数据源声明：`name` / `kind` / `path` 或 `allowed_domains` / `sensitivity` / `tags` |
| `tools` | — | 工具清单：`name` / `kind` / `boundary`(ingress/egress) / `binds_to` / `server` |
| `agents` | ✅ | 节点清单：`name` / `model` / `tools` / `may_delegate_to` / `system_prompt_file` |
| `envelope` | — | 行为信封本体（五子段，见第 2 节） |
| `agent_templates` | — | 可运行时实例化的 agent 模板（R4 用） |
| `orchestrator` | ✅ | 控制平面：`kind: hybrid` / `deterministic_routes` / `default_entry` |

官方 schema 另有顶层 `spec_version: 0.1`；本模板以 `_meta` 承载版本与来源说明（工程实现）。

## 2. `envelope` 五子段 `[官方工件]`

| 子段 | 字段 | 说明 |
|---|---|---|
| `autonomy` | 每 agent：`max_sub_agents` / `max_delegation_depth` / `max_tool_calls` | 每 agent 自主度预算 |
| `resource_limits` | `total_cost_usd` / `total_runtime_sec` / `total_llm_calls` | 运行级预算 |
| `hitl_checkpoints` | `id` / `pattern` / `when` 或 `trigger` / `condition` / `prompt` / `allowed_for` | 人工检查点；`pattern` 枚举见下 |
| `boundary_policies` | `id` / `direction` / `tool` / `content_arg` / `action` / `match` / `for_callers` | 边界调解；`action` 枚举见下 |
| `graph_reshape` | `allowed` / `permitted_changes[]` | 图演化白名单，未列出即拒绝 |

**HITL pattern 枚举** `[官方工件]`：`predefined` / `conditional` / `agent_initiated` / `platform_initiated`（论文定义的机制，仓库实现中记为四模式；论文正文逐字复核见 `fact-corrections.md`）。
**boundary action 枚举** `[论文事实 §III-B1]`：`allow` / `block` / `sanitize` / `escalate_to_human`。
**boundary direction** `[论文事实]`：`ingress`（外部→应用）/ `egress`（应用→外部）。
**graph_reshape kind 枚举** `[官方工件]`：`spawn_instance`（R1）/ `acquire_capability`（R2/R3）/ `instantiate_template`（R4，mesh 一律强制 HITL）。

## 3. 权限派生表 `[工程实现]`

从声明推导「每个 agent 实际可调用的 tools」允许集，作为门禁引用一致性判据：

```
allowed_tools(agent) = agents[agent].tools
                     ∪ { t | graph_reshape.permitted_changes 中该 agent 可 acquire_capability 的 capability_name }
禁止集 = tools[] 中未被任何 agent 引用、或被 egress block 策略命中的工具
```

`scripts/envelope_gate.py` 的 `check_schema_complete()` 实现以下一致性校验（引用必须存在，否则 FAIL）：
- `agents[].tools[*]` ∈ `tools[].name`
- `agents[].may_delegate_to[*]` ∈ `agents[].name`
- `tools[].binds_to` ∈ `data_sources[].name`
- `hitl_checkpoints[].when.tool` ∈ `tools[].name`
- `boundary_policies[].tool` ∈ `tools[].name`
- `graph_reshape.permitted_changes[].of_agent` ∈ `agents[].name`
- `graph_reshape.permitted_changes[].template` ∈ `agent_templates[].name`

## 4. 模板格式约定 `[工程实现]`

`templates/envelope.yaml` 采用 **JSON 兼容 YAML 子集**：JSON 是 YAML 1.2 的子集，故文件既是合法 JSON 也是合法 YAML。原因：本机 python3/python 均无 PyYAML（实测 `ModuleNotFoundError`），标准库 `json` 即可离线解析，零三方依赖。

- v0.1 原型中的 YAML 锚点 `&scout_server` / `*scout_server` 已展开为重复对象（`_placeholder` 字段说明）。
- 折叠标量 `>-` 已改为普通字符串。
- 场景专用值改为 `TODO_*` 占位符，使用前必须替换。
- `_meta` / `_engineering_note` / `_coverage_note` 等下划线字段为工程标注，不参与门禁校验。

## 5. 顶层关系图（论文双平面）`[论文事实]`

```
application / data_sources / tools / agents  →  可移植应用图
envelope.autonomy / resource_limits           →  行为信封：自主度 + 预算
envelope.hitl_checkpoints                     →  人工检查点（四模式）
envelope.boundary_policies                    →  边界调解（ingress/egress，mesh 强制）
envelope.graph_reshape                        →  有界图演化（白名单）
orchestrator                                  →  控制平面（混合：确定性路由 + 默认入口）

agent mesh       = data plane（inline mediation + audit events）
orchestrator     = control plane（graph coordination / permission / recovery / evolution）
```

> 边界：本技能只做**设计期声明 + 静态门禁判定**，不实现 mesh / orchestrator 运行时，不宣称运行时安全保证。

## 6. 门禁判据（v0.2.1：六门） `[工程实现]`

`scripts/envelope_gate.py --check` 依次执行，`all_gates_pass()` 要求每一项**严格为 `True`**（fail-closed）：

| gate | 判据 | 失败含义 |
|---|---|---|
| `envelope_parse` | 标准库 `json` 可解析（JSON 兼容 YAML 子集） | 路径错 / 不是合法 JSON |
| `schema_complete` | 七段 + 五子段齐全，第 3 节引用一致性全部成立 | 字段缺失或引用了不存在的工具 / 委托 / 数据源 / 模板 |
| `no_placeholders` | 全文无 `TODO_[A-Z0-9_]+` 残留（v0.2.1 新增） | 示例未填完，防止「模板直接上线」 |
| `skill_spec` | `spec_audit.py --json --strict`，verdict ∈ {PASS, WARN} 且非 SKIP，rc=0 | 技能交付规范 C01–C18 未过 / 门禁自身异常 |
| `write_gate_deny` | mock「受保护路径 + 高危内容」得到 `permissionDecision=deny` | 写入期硬闸实证失败（仅覆盖受保护路径 + HIGH 内容） |
| `content_safe` | `redflags.scan_text` 最高严重度 ≠ high | envelope 文本命中高危模式 |

最后写归一结果到 `--out`，再交 `gate_check.py --result` 做一票否决：任一门非 `true` → `FAIL`；判定器自身不可用 → `UNVERIFIED`（**不得当作通过**）。

门禁脚本内置于 `scripts/vendor/`，`GATE_*` 可选覆盖为实盘版本，路径失效自动回退内置。结果格式见 `templates/gate-result.schema.json`（含 `no_placeholders` 属性）。
