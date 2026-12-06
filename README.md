---
name: unclekk-behavior-envelope
description: >-
  给 Agent 项目写一份设计期行为边界声明，并用内置门禁做离线一致性判定：谁能调什么、什么条件必须找人、哪些图演化被允许，全部写成可校验的 YAML，任何越权即 fail-closed。门禁随包内置，跨机无需安装护栏栈（换机先跑 --selftest 确认依赖完整）；不自建 lint、不接运行时、不宣称运行时安全保证。 | Design-time behavioral envelope for Agent projects: declare permitted tools, HITL checkpoints, boundary policies and bounded graph reshape in a verifiable YAML, then judge it with bundled hard gates (fail-closed, offline, zero third-party dependencies). No local guard stack needed; run --selftest first on a new machine. No runtime enforcement or safety claim.
---

# 行为信封（Behavioral Envelope）

给 Agent 项目装一层「设计期边界声明」——先把谁能调什么、什么条件下必须找人、哪些图演化被允许写下来，再用静态门禁保证声明不越界。

A design-time boundary declaration for Agent projects: write down who may call what, when a human is required, and which graph evolutions are permitted — then use static gates to keep the declaration within bounds.

> 本技能只做**声明 + 静态判定**，不实现运行时 mesh、不宣称运行时安全保证。
> This skill provides declaration and static judgment only — no runtime mesh, no runtime safety claim.

## 核心概念 | Core Concepts

| 概念 Concept | 说明 Description |
|---|---|
| 七段骨架 Seven sections | `application` → `data_sources` → `tools` → `agents` → `envelope` → `agent_templates` → `orchestrator`，对齐 ANR 官方 spec 字段 |
| 信封五子段 Five subsections | `autonomy` / `resource_limits` / `hitl_checkpoints` / `boundary_policies` / `graph_reshape` |
| HITL 四模式 Four patterns | `predefined`（每次必停）/ `conditional`（条件触发）/ `agent_initiated`（agent 升级）/ `platform_initiated`（平台累计） |
| 边界四动作 Four actions | `allow` / `block` / `sanitize` / `escalate_to_human`，方向 `ingress` / `egress` |
| 图演化白名单 Graph reshape | R1 `spawn_instance` / R2-R3 `acquire_capability` / R4 `instantiate_template`；未列出即拒绝，R4 强制 HITL |
| 权限派生 Permission derivation | 从 `agents[].tools` + `graph_reshape` 推导允许集，引用不一致即 FAIL |

## 工作方式 | How it works

复用成熟门禁做薄编排，不自建 lint；5 个门禁脚本内置在 `scripts/vendor/`，跨机无需安装护栏栈（先跑 `--selftest` 确认 SHA256 完整）：
A thin adapter over mature hard gates — no hand-rolled lint; all five gates are bundled in `scripts/vendor/` (run `--selftest` on a new machine to verify SHA256 integrity):

| 门禁 Gate | 作用 Role |
|---|---|
| `envelope_gate.py --check` | 解析 + 七段/五子段字段完备 + 引用一致性 + `TODO_*` 占位检测 |
| `no_placeholders` | 模板占位未替换即 FAIL，防「示例直接上线」 / fail if template placeholders remain |
| `spec_audit.py --json --strict` | 技能交付规范 18 项 C01–C18；SKIP/异常转 FAIL |
| `write_gate.py --mode pre` | 受保护路径 + 高危内容的真实 deny 实证 |
| `redflags.scan_text` | envelope 文本高危模式扫描 |
| `gate_check.py --result` | 一票否决判定（任一 gate 非 true 即 FAIL） |

全程离线、零三方依赖。本机无 PyYAML，模板用 JSON 兼容 YAML 子集，标准库 `json` 即可解析。只在你想用实盘新版时才设 `GATE_*` / `GATE_REDFLAGS_DIR` 指向真实脚本；路径失效自动回退内置。外部模式不校验外部脚本哈希，只在结果中记录实际路径与 SHA256，来源需自行确认。
Fully offline, zero third-party dependencies. The template is a JSON-compatible YAML subset parsed by the standard library `json` (no PyYAML required). Set `GATE_*` / `GATE_REDFLAGS_DIR` only to override with a real local script; an invalid path automatically falls back to the bundled copy.

## 快速开始 | Quick Start

```bash
python3 scripts/envelope_gate.py --selftest          # 11/11 PASS
python3 scripts/envelope_gate.py --verify-vendor     # 5/5 SHA256 匹配
python3 scripts/envelope_gate.py --check my-envelope.json --skill-dir . --out gate_result.json
python3 scripts/envelope_gate.py --dogfood --envelope my-envelope.json --out-dir .
```

工作流：复制 `templates/envelope.yaml` → 替换 `TODO_*` → 填七段五子段 → 跑 `--check` → 看判定报告。
Workflow: copy the template, replace `TODO_*`, fill the seven sections and five subsections, run `--check`, read the verdict.

- `--check` 对原始模板会 FAIL（`no_placeholders`）——这是提醒先填完，属预期。 / Running `--check` on the raw template fails on `no_placeholders` by design — fill it first.
- 包内**不附带**结果文件；运行会写到 `--out` / `--out-dir`（缺省为当前目录）。 / No result files are shipped; runs write to `--out` / `--out-dir` (default: cwd).
- `--dogfood` 是分层量化报告：①③ 实测未拦则退出 1，② 仅声明层不参与；发布门禁以 `--check` 为准。 / `--dogfood` is a report: exit 1 if measurable dimensions ①③ are not intercepted; ② is declaration-only; use `--check` as the release gate.
- 未预期异常输出中文可读提示，不抛堆栈。 / Unexpected errors print a readable Chinese hint instead of a stack trace.

## 进阶 | Going further

- 完整可过 6 门的填充示例与错误用法清单见 `SKILL.md` 的「完整填充示例」「错误用法清单」。
  A fully filled example that passes all six gates and a list of common mistakes are in `SKILL.md` ("完整填充示例" / "错误用法清单").
- 字段定义、HITL / 边界 / 图演化模式、事实修正、内置依赖来源见 `references/`（含 `VENDOR-NOTICE.md`）。
  Field definitions, patterns, fact corrections and bundled-dependency provenance are in `references/` (including `VENDOR-NOTICE.md`).

## 诚实边界 | Honest boundaries

- `write_gate.py` 只扫受保护路径里的内容危险模式，**不覆盖公众号草稿路径**，也不拦无危险内容的普通越权写 — 该维仅声明层，无硬闸实证。
  `write_gate.py` only scans high-risk content patterns in protected paths; it does **not** cover WeChat draft paths — that dimension is declaration-only, with no hard-gate evidence.
- `spec_audit.py` 默认 fail-open，必须 `--strict` 且 SKIP 转 FAIL；禁止裸调用。
  `spec_audit.py` is fail-open by default — always use `--strict` and convert SKIP to FAIL.
- 静态门禁只检查声明与授权一致性，**不能证明运行时无越权**。
  Static gates check declaration/authorization consistency; they cannot prove absence of runtime violations.
- 论文 arXiv:2611.23243 无性能/安全评估（TABLE I 为审计派生计数）；ANR 仓库 0⭐、非生产原型、单进程。
  The paper has no performance/security evaluation; the ANR repo is a 0-star, non-production, single-process prototype.

## 事实来源 | Sources

- 论文事实 Paper facts: arXiv:2611.23243, IEEE Access 2026, DOI 10.1109/ACCESS.2026.3720448
- 官方原型 Official prototype: `agent-native-apps/ANR` specs + `docs/schema/anr-spec-v0.json`
- 工程实现 Engineering: 权限派生表、门禁编排层、condition schema（非论文结论）

详细见 `references/envelope-schema.md`、`references/fact-corrections.md`。
Details in `references/envelope-schema.md` and `references/fact-corrections.md`.
