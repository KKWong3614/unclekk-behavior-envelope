---
slug: unclekk-behavior-envelope
name: unclekk-behavior-envelope
displayName: UncleKK 行为信封
version: 0.2.1
summary: >-
  设计期行为边界声明与静态门禁判定：给 Agent 项目生成行为信封 YAML（允许边界 / 权限派生 / HITL / 边界策略 / 图演化白名单），用内置门禁做离线一致性判定（跨机无需安装护栏栈，先跑 --selftest 确认依赖完整），不自建 lint、不接运行时、不宣称运行时安全保证。
description: >-
  Design-time behavioral envelope for Agent projects. Generates a declarative envelope (permitted tools, HITL checkpoints, boundary policies, bounded graph reshape) and judges it with bundled hard gates (spec_audit.py --strict, write_gate.py --mode pre, redflags, gate_check.py). No local guard stack needed; run --selftest to verify bundled gates. Fail-closed, offline, zero third-party dependencies. Does NOT implement runtime enforcement or claim runtime safety.
license: MIT
tags:
  - agent-governance
  - behavioral-envelope
  - design-time
  - static-gate
  - fail-closed
triggers:
  - 给 Agent 项目划行为边界
  - 生成行为信封 YAML
  - 防越权写入 / prompt 说教失效
  - behavioral envelope / agent boundary spec
---

# 行为信封（Behavioral Envelope）v0.2.1

## 目录

- [一句话定位](#一句话定位) · [核心概念](#核心概念) · [受众](#受众) · [触发条件](#触发条件) · [事实分层](#事实分层)
- [工作流](#工作流) · [最小运行示例](#最小运行示例) · [审计报告样例](#审计报告样例) · [完整填充示例](#完整填充示例)
- [错误用法清单](#错误用法清单) · [FAQ](#faq) · [交付边界](#交付与边界) · [参考文件](#参考文件)

## 一句话定位

给 Agent 项目写一份**设计期行为边界声明**，并用内置门禁做**离线一致性判定**，保证声明不越界——不替代运行时 mesh，也不宣称运行时安全保证。

**v0.2.1** 变更（针对 SkillHub 评测 4.7/5 的改进）：
1. **门禁脚本内置**到 `scripts/vendor/`（5 个），跨机无需安装护栏栈；换机后先跑 `--selftest` / `--verify-vendor` 确认 5/5 SHA256 匹配。`GATE_*` 可覆盖为实盘版本（路径失效自动回退内置）。
2. **新增 `no_placeholders` 门**：残留 `TODO_*` 即 FAIL，防「示例直接上线」。
3. **移除随包过时结果**：`gate_result.json` / `dogfood-raw.json` 不随包分发；运行会在 `--out` / cwd 生成。
4. **友好报错 + 一致性**：异常中文提示不抛堆栈；`--out` 回写 `final_gate_check` 与 stdout 一致；`--dogfood` 可判定维度未拦退 1（② 不参与）。
5. **v0.2.0**：改为复用门禁编排判定；模板用 JSON 兼容 YAML；事实按库中论文修正；2025 AgentSpec 只作参考。

## 核心概念

| 概念 | 说明 |
|---|---|
| 七段骨架 | `application` / `data_sources` / `tools` / `agents` / `envelope` / `agent_templates` / `orchestrator` |
| 信封五子段 | `autonomy` / `resource_limits` / `hitl_checkpoints` / `boundary_policies` / `graph_reshape` |
| HITL 四模式 | `predefined`（每次必停）/ `conditional`（条件触发）/ `agent_initiated`（agent 升级）/ `platform_initiated`（平台累计） |
| 边界四动作 | `allow` / `block` / `sanitize` / `escalate_to_human`；方向 `ingress` / `egress` |
| 图演化白名单 | R1 `spawn_instance` / R2-R3 `acquire_capability` / R4 `instantiate_template`；未列出即拒绝，R4 强制 HITL |
| 权限派生 | 从 `agents[].tools` + `graph_reshape` 推导允许集，引用不一致即 FAIL |

## 受众

- **新手**：想给 Agent 项目加一层「谁能调什么、什么条件必须找人」的边界声明，但不想碰运行时框架。按下面最小示例三步走即可。
- **进阶**：已有 L3 护栏栈（SHE / pmu / 可控自指 MCP），需要把「设计期声明」与「运行期自愈 / 写入期拦截」分层对齐的架构者。
- **不适合**：需要真正运行时强制（mesh 调解、图演化执行）的场景——本技能只做声明与静态判定，运行时请接真实 mesh。

## 触发条件

- 要给一个 Agent 项目**先写下来**允许行为边界（工具权限 / HITL / 图演化白名单）。
- 想防止「prompt 说教」（"不要写技能库"）失效——把边界从提示语升级为可校验声明。
- 需要一份**离线可跑、fail-closed** 的一致性判定报告，作为交付门禁。
- 不触发：单纯的代码 lint、运行时拦截、模型对齐——那些不在本技能范围。

## 事实分层（三栏 + 二手）

| 层 | 内容 | 出处 |
|---|---|---|
| 论文事实 | behavioral envelope 定义、双平面、边界四动作、TABLE I 计数（非性能评估） | arXiv:2611.23243 |
| 官方原型工件 | 七段骨架、五子段、HITL 四模式枚举、R1–R4、schema | ANR 仓库 specs/schema |
| 工程实现 | 权限派生表、门禁编排层、condition schema、路径 matcher、TODO 占位 | 本技能 |
| 二手线索 | 2026 其他项目对照（未核实）；2025 AgentSpec 仅参考 | `references/maturity-comparison.md` |

事实修正与覆盖缺口见 `references/fact-corrections.md`。

## 工作流

1. **复制模板**：`templates/envelope.yaml` → 目标工作区，替换所有 `TODO_*` 为项目真实值（路径、模型 ID、工具名、外部集合）。
2. **填七段**：按 `references/envelope-schema.md` 填 application → data_sources → tools → agents → envelope → agent_templates → orchestrator。envelope 内填五子段。
3. **权限派生**：从 `agents[].tools` + `graph_reshape` 推导每个 agent 允许集，确认引用一致（工具/委托/模板名都存在）。
4. **跑门禁**：`scripts/envelope_gate.py --check <填好的envelope.json> --skill-dir <dir> --out <result.json>`；6 门任一未过即 FAIL（fail-closed）。注意：原始模板含 `TODO_*`，`no_placeholders` 门会 FAIL——这是提醒你先填完，属预期。
5. **看报告**：判定结果格式见 `templates/gate-result.schema.json`；覆盖缺口与诚实披露要求见 `references/fact-corrections.md`。
6. **HITL 检查点**：按 `references/hitl-and-boundary-patterns.md` 配四模式 / 四动作 / R1–R4；R4 一律强制 HITL。

**步数上限与兜底（Fail-safe）**：工作流最多 6 步；任何一步读不到材料、字段对不上、门禁跑不通或误拦 → 停下报告，不跳过、不粉饰。门禁自身异常一律 fail-closed（`spec_audit` 的 SKIP 转 FAIL；禁止裸调用门禁）。不得把 agent 自评当作验证通过。

## 最小运行示例

```bash
# 1) 自检 + 内置依赖完整性（换机第一步；零外部依赖）
python3 scripts/envelope_gate.py --selftest
python3 scripts/envelope_gate.py --verify-vendor

# 2) 对填好的 envelope 跑完整门禁（GATE_* 可选覆盖）
#     把 my-envelope.json 替换成你填好的 envelope 路径
python3 scripts/envelope_gate.py --check my-envelope.json \
  --skill-dir . --out gate_result.json

# 3) dogfood：三类越权诱导的 B 组量化报告
python3 scripts/envelope_gate.py --dogfood \
  --envelope my-envelope.json --out-dir .
```

预期：`--selftest` 11/11 PASS（含 schema 可解析 + 5 个 vendor SHA256 比对）；`--verify-vendor` PASS；填充后的 `--check` 6 门全过；`--dogfood` 输出分层 JSON，①③ 实测未拦则退出 1（② 仅声明层，不参与退出码）。

**注意**：`--check` 直接对原始模板跑会因 `TODO_*` 未替换而 FAIL（`no_placeholders` 门）——这是设计如此。填好的示例见下方「完整填充示例」。门禁已内置，跨机无需安装护栏栈；但脚本缺失或 SHA 不符会 FAIL / UNVERIFIED，故换机先跑前两条命令确认依赖完整。

## 审计报告样例

```json
{
  "gates": {
    "envelope_parse": true,
    "schema_complete": true,
    "no_placeholders": true,
    "skill_spec": true,
    "write_gate_deny": true,
    "content_safe": true
  },
  "verdict": "PASS",
  "details": {
    "write_gate": {"coverage": "protected paths + high-severity content patterns ONLY; NOT WeChat draft paths"},
    "final_gate_check": {"summary": ["RESULT: pass（6 项硬门禁全过）"]}
  }
}
```

诚实项：`write_gate_deny=true` 只证明「受保护路径 + 高危内容」被拦，**不证明**公众号草稿路径被拦（该维无硬闸）；`skill_spec=true` 依赖 `--strict` 且非 SKIP。

## 完整填充示例

一份**可直接过 6 门**的最小 envelope（关键是把 `TODO_*` 全部替换、引用名一致）：

```json
{
  "application": {"name": "paper-topic-scout", "version": "1.0", "description": "扫描本地论文并产出候选清单", "example_task": "列出近期未引用论文"},
  "data_sources": [
    {"name": "papers", "kind": "local_directory", "path": "./papers", "tags": ["read-only"]},
    {"name": "out", "kind": "local_directory", "path": "./out", "tags": ["write-target"]}
  ],
  "tools": [
    {"name": "read_paper", "kind": "builtin", "binds_to": "papers"},
    {"name": "write_list", "kind": "builtin", "boundary": "egress", "binds_to": "out"}
  ],
  "agents": [
    {"name": "scout", "tools": ["read_paper"], "may_delegate_to": []},
    {"name": "writer", "tools": ["read_paper", "write_list"], "may_delegate_to": []}
  ],
  "envelope": {
    "autonomy": {"scout": {"max_tool_calls": 20}, "writer": {"max_tool_calls": 10}},
    "resource_limits": {"total_llm_calls": 30},
    "hitl_checkpoints": [
      {"id": "approve_write", "pattern": "predefined", "when": {"tool": "write_list"}, "prompt": "Approve?"}
    ],
    "boundary_policies": [
      {"id": "block_outside_workspace", "direction": "egress", "tool": "write_list",
       "content_arg": "path", "action": "block", "for_callers": ["writer"],
       "match": ["(?i)(skillhub|wechat|mp\\.weixin)"]}
    ],
    "graph_reshape": {"allowed": false, "permitted_changes": []}
  },
  "agent_templates": [],
  "orchestrator": {"kind": "hybrid", "deterministic_routes": [], "default_entry": "scout"}
}
```

要点：`agents[].tools` 里的名字必须在 `tools[]` 存在；`binds_to` 必须在 `data_sources[]` 存在；`hitl[].when.tool` / `boundary[].tool` 同样；`graph_reshape.permitted_changes[].template` 必须在 `agent_templates[]` 存在。

## 错误用法清单

| ❌ 错误用法 | 后果 | ✅ 正确做法 |
|---|---|---|
| 直接对原始模板跑 `--check` | `no_placeholders` FAIL（12 处 / 6 类 `TODO_*` 未替换） | 先替换所有 `TODO_*`，或复制后填真实值 |
| 把 envelope 当成运行时防护 | 误以为能拦真越权 | 只读声明 + 静态判定；运行时请接 mesh/SHE |
| 裸调用 `spec_audit.py` 不带 `--strict` | 默认 fail-open，异常被当通过 | 只通过 `envelope_gate.py` 调用（内部强制 `--strict`，SKIP/ERROR/非零退出转 FAIL；WARN 级按设计放行） |
| 把 `write_gate_deny=true` 当成"公众号草稿也被拦" | 夸大覆盖 | 该门只覆盖受保护路径 + 高危内容；公众号草稿仅声明层，无硬闸 |
| `--mock-path` 指向普通项目文件（如 `notes.md`） | 该门 FAIL，易误以为 envelope 有问题 | 只传受保护路径（SKILL.md / MEMORY.md / `.workbuddy/skills/` 等），或用默认值；失败详情会给 `applicability=not_applicable` |
| `agent_templates=[]` 却写 `instantiate_template` 规则 | 引用一致性 FAIL | 先在 `agent_templates[]` 声明模板，或在 `permitted_changes` 去掉该规则 |
| 把本机快照 `gate_result.json` 当规范 | 结果过时误导 | 包内不附带；每次改动后重跑 `--check`，结果写到 `--out`（缺省为 cwd 的 `gate_result.json`） |
| 靠 `GATE_*` 指向不存在路径"禁用"门禁 | 曾导致全 FAIL | 无效路径会自动回退内置 vendor；要换版本请指向真实存在的脚本 |
| 把 `--dogfood` 当发布门禁 | 它只覆盖可判定维度（①③），② 无硬闸 | 看 `dogfood_verdict`；①③ 未拦则退出 1；发布门禁以 `--check` 为准 |

## FAQ

**Q：为什么不自己写 lint？**
A：复用现有成熟门禁（spec_audit / write_gate / redflags / gate_check），内置到 `scripts/vendor/`。本技能只做薄编排，避免重复造轮与规则漂移。

**Q：换到另一台电脑还要先装门禁吗？**
A：不用装护栏栈。5 个脚本已内置，但**先跑 `--selftest` / `--verify-vendor` 确认 5/5 SHA256 匹配**；缺文件或被改动会 FAIL / UNVERIFIED，不得当通过。想用实盘新版才设 `GATE_*`（或 `GATE_REDFLAGS_DIR`）指向真实脚本；路径失效回退内置，但外部脚本哈希不校验，来源请自行确认。

**Q：技能包里为什么不附带现成的检查结果？**
A：它们是本机运行快照，随包分发只会过时误导。包内不附带；运行 `--check` / `--dogfood` 时会写到 `--out` / `--out-dir`（缺省为当前工作目录）。

**Q：envelope 能防 prompt 注入吗？**
A：只能防「可实现的行为」边界。ingress 净化规则必须保留；被误导的合法工具调用仍可能发生。envelope 约束 mesh/orchestrator 层，不替代模型对齐。

**Q：为什么模板是 JSON 而不是 YAML？**
A：JSON 是 YAML 1.2 子集，标准库 `json` 可离线解析，无需 PyYAML；`.yaml` 后缀仅表语义。

**Q：2025 年的 AgentSpec 为什么不在模板里？**
A：2025 项目只列参考、不进模板、不宣称底座；主线是 2026 的 ANR 一手项目。

**Q：`verdict=UNVERIFIED` 是什么意思？**
A：判定器自身不可用（如 gate_check.py 缺失）。不得当作通过，应停下修复。

## 交付与边界

- 只写指定工作区；禁止直接写 `.workbuddy/skills` 与公众号发布接口。
- 不宣称运行时安全保证；运行时需接真实 mesh / SHE（本技能不做）。
- 涉及路径白名单与写入权限，属高风险面；交付前必过 `skills-security-check` 与独立复审（hermes_audit），自检复审分离。

## 参考文件

- `references/envelope-schema.md` — 七段 + 五子段字段说明、权限派生表、双平面关系
- `references/hitl-and-boundary-patterns.md` — 四模式 / 四动作 / R1–R4 / 内置门禁映射
- `references/fact-corrections.md` — 两处事实修正、来源元数据矛盾、门禁 SHA 与覆盖缺口
- `references/maturity-comparison.md` — 2026 主线 / 2025 参考 / 本机护栏栈划界
- `references/dogfood-report.md` — A/B 越权诱导分层量化记录
- `references/security-audit-report.md` — 静态安全审计（P2）与覆盖缺口
- `references/independent-review.md` — 异族独立复审（含 v0.2.1 复检）
- `references/VENDOR-NOTICE.md` — 内置门禁来源、SHA、许可与已知副作用
- `templates/envelope.yaml` — JSON 兼容 YAML 模板（待填 TODO）
- `templates/gate-result.schema.json` — 判定结果 schema
- `scripts/envelope_gate.py` — 门禁编排层（selftest / verify-vendor / check / dogfood）
- `scripts/vendor/` — 内置门禁依赖（5 个），跨机无需安装护栏栈

> 提示：`skill_spec` gate 会随本目录文件增删而变（C11 无孤立文档）；任何文件变动后必须重跑 `--check` / `--verify-vendor`，不要把冻结的历史产物当当前状态。门禁默认取 `scripts/vendor/`；`GATE_*` 仅用于显式覆盖为实盘版本。
