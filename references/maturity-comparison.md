# 项目成熟度对照（2026 主线 / 2025 仅参考）

> 来源标注：`[一手核实]` 已访问官方页/仓库并核对；`[二手线索]` 来自聚合站或搜索摘要，未做一手核实。
> KK 年份指令：**2025 年项目只列参考、不进模板**；2026 年项目按核实状态分层吸收。二手线索在核实前不得写入模板或宣称「已验证」。
> 核心辨析：ANR 行为信封与下表项目是**同一问题域（Agent 行为治理）下的不同项目**，不是同一项目的迭代、不存在谁替代谁。

## 1. 主线（2026，一手已核实）— 进模板

| 项目 | 年份 | 核实 | 借鉴内容 | 落点 |
|---|---|---|---|---|
| `agent-native-apps/ANR` + arXiv:2611.23243 | 2026 | `[一手核实]` | 七段骨架、envelope 五子段、HITL 四模式枚举、图演化 R1–R4、边界四动作、schema `docs/schema/anr-spec-v0.json` | **templates/envelope.yaml**（骨架）+ envelope-schema.md |

ANR 元数据（一手）：0⭐、Apache-2.0、最后提交 2026-06-15、README 自称 "Proof-of-concept, not production"、单进程（spec 注释）。价值在可抄的结构，不在社区背书。

## 2. 2026 年其他项目（二手线索 — 仅对照，不进模板）

| 项目 | 年份 | 核实 | 机制要点 | 处理 |
|---|---|---|---|---|
| Agent Behavioral Contracts (ABC) `arXiv:2602.22302` | 2026 | `[二手线索]` | 声明式 ContractSpec + 运行时强制 + 行为漂移检测 + session 级契约 | 仅对照表；核实前不进模板 |
| Governance by Construction / CUGA `arXiv:2605.20874` | 2026 | `[二手线索]` | policy-as-code 五类 typed primitives；HITL Tool Approval；基于 LangGraph | 仅对照表 |
| Securing Agentic AI: From Per-Action Checks to Trajectory Assurance `arXiv:2608.01558` | 2026 | `[二手线索]` | 轨迹级 assurance；把 behavioral envelope 定义为「满足规则/不变量的完整轨迹集合」 | 仅对照表（概念更严格，可作未来演进方向） |
| `FailproofAI/failproofai` | 2026-04 | `[二手线索]`（GitHub search 返回 10,151⭐，未现场复核） | agent harness 可观测性 + 运行时策略执行 | 对照表；star 数标「未现场复核」 |
| `kodimoland/levee` | 2026-08 | `[二手线索]` | 规则手册形式化为 Lean 4 规范并运行时强制 | 汇总对照，不进模板 |
| `Jaycubic/toolboundary` | 2026-08 | `[二手线索]` | 本地运行时安全策略：权限/审批/限流/审计/kill switch | 汇总对照，不进模板 |
| `smerphy/ephorate-ai-governance-and-monitoring` | 2024–2026 | `[二手线索]` | 合规映射 NIST AI RMF / EU AI Act / OWASP LLM Top 10 | 汇总对照（合规维度是 ANR 缺失项） |
| `putmanmodel/agent-tool-governance-gateway` | 2026-02 | `[二手线索]` | 作用域租约、撤销、隔离、分阶段恢复 | 汇总对照 |
| 其他（agent-clave / agentguard / agent-safety-guardrail 等） | 2026 | `[二手线索]` | 运行时拦截 + 审计 / 断路器 / 工具调用策略门 | 原型量级，汇总对照 |

**未找到**：公认的独立「agent behavioral envelope schema/lint」行业标准工具。最接近的可复用件是 ANR 自带 schema 与本机 pmu 门禁脚本。

## 3. 2025 年项目（KK 指令：只列参考，不进模板）

| 项目 | 年份 | 核实 | 说明 |
|---|---|---|---|
| AgentSpec: Customizable Runtime Enforcement for Safe and Reliable LLM Agents `arXiv:2503.18666`，ICSE 2026 | 2025 | `[一手核实]`（arXiv 官方页） | DSL 三要素 trigger/predicate/enforcement；跨代码/具身/自动驾驶强制；实现 `haoyuwang99/ProbGuard`。**仅参考，不宣称底座**，不进模板。 |

## 4. 与本机 L3 护栏栈的划界（互补，非重复）

| 组件 | 阶段 | 与本技能关系 |
|---|---|---|
| 本技能 `unclekk-behavior-envelope` | 设计期声明 + 静态门禁判定 | 主线 |
| `pmu-misevolution-guard` | 写入期硬拦截 | 复用为硬闸（本技能调用它） |
| `unclekk-safety-harness-evolution` (SHE) | 运行期护栏自愈 | 划界，不接入 |
| `unclekk-fault-isolation-guard` | 告警后隔离 | 划界，不接入 |
| `可控自指MCP` + metacog | L3 自指治理 / 人类签名闸 | 未来 HITL 执行后端候选，不接入 |
| `unclekk-audit-then-optimize` + hermes_audit | 独立复审 | 交付门禁（自检复审分离） |

链路：设计期声明（本技能）→ 写入期拦截（pmu）→ 运行期自愈（SHE）→ 告警后隔离（fault-guard）→ 独立复审（hermes）。

## 5. 使用纪律

1. 本对照表**不构成本技能的性能/安全背书**；0⭐ 或非生产原型不代表方法无效，也不代表已验证。
2. 任何二手条目若要进入模板，必须先在实施阶段做一手核实（访问官方页/仓库并核对），否则维持「未核实」标注。
3. 2025 项目（AgentSpec）永远只在参考列，不进模板、不宣称底座——这是 KK 明确指令。
