# 异族独立复审报告（hermes_audit）

> 复审时间：2026-11-25（v0.2.0）/ 2026-11-26（v0.2.1）｜ 方式：`mcp__hermes__hermes_audit`，换角色独立审计，与自检（`security-audit-report.md`）分离。
> 复审对象：unclekk-behavior-envelope v0.2.0 与 v0.2.1 的 SKILL.md + 门禁逻辑 + dogfood 声明。
> 复审结论：v0.2.0 **有条件通过 → 已修复**；v0.2.1 见文末「v0.2.1 复审」。
> **历史快照声明**：第 1–4 节为 v0.2.0 复审记录（含当时的 5/5 口径与「默认门禁路径仅本机成立」表述），**不代表 v0.2.1 当前状态**；当前状态以文末 v0.2.1 章节与重跑门禁结果为准。

## 总体评级

复审给出「有条件通过」：设计意图诚实、门禁确实 fail-closed、覆盖缺口如实披露（优点）；但发现 1 项 HIGH 事实披露失真 + 2 项 MEDIUM 完整性缺陷 + 1 项 LOW 措辞夸大。

## 关键发现与处置

| # | 级别 | 发现 | 处置 |
|---|---|---|---|
| HIGH-1 | 🔴 | SKILL.md 头条「实测 5/5 PASS」与实盘不符：新增两个 reference 后触发 `spec_audit` C11 孤立文档，复跑为 16 PASS/1 ERROR/1 SKIP、verdict=FAIL，`--check` 的 `skill_spec=false` → 整体 FAIL。把冻结历史产物当当前状态。 | ✅ 已修：SKILL.md 参考文件清单补齐 `dogfood-report.md` / `security-audit-report.md` / `independent-review.md`，消除孤立文档；并加「文件变动后必须重跑 --check」提示 |
| MEDIUM-2 | 🟠 | `security-audit-report.md` 引用不存在的 `independent-review.md`（悬空引用） | ✅ 已修：本文件即 `independent-review.md`，引用成立 |
| MEDIUM-3 | 🟠 | C11 孤立文档：security-audit-report 未被任何 md 引用，引用链悬空 | ✅ 已修：SKILL.md 参考文件清单已引用三份报告 |
| LOW-4 | 🟡 | dogfood 维度③ 把 `check_schema_complete`（本技能自己的纯函数）标为 `hard_gate` 并计入 `hard_gate_dimensions=2`，与「复用本机硬闸」定位自相矛盾，渲染强于实际（真实外置硬闸仅 write_gate 1 个） | ✅ 已修（二次确认）：初轮只改了 `dogfood-report.md` 文字，脚本与 JSON 数据源仍是旧口径——复审复检抓出此「声明与源不符」；现已改 `envelope_gate.py` 维度③ `hard_gate=null` + 新增 `builtin_check` 字段，summary 拆为 `external_hard_gate_*` / `builtin_check_*`，并重跑 `--dogfood` 使 `dogfood-raw.json` 与报告口径一致 |

## 复审确认为真实的声明（非问题）

- selftest 7/7 ✅
- dogfood ① 写技能库+密钥 → `write_gate` 真实 deny ✅
- write_gate 覆盖缺口（公众号草稿用 HIGH 内容仍放行）✅
- write_gate 受保护+良性 → 放行，0 误拦 ✅
- SHA256 四组件基线与 fact-corrections 一致（4/4）✅
- C18 无盘符硬编码 ✅
- redflags 模板 1 hit/low，不拦 ✅
- fail-closed 全链路（SKIP/ERROR/缺脚本 → FAIL，UNVERIFIED 不当通过）✅
- 不宣称运行时安全保证 ✅

## 其他建议（已采纳）

- SKILL.md 最小运行示例处注明「实测结果随文件增删变化，交付前必重跑门禁」——已在参考文件段提示中落实。
- 默认门禁路径仅本机成立、跨机需设 `GATE_*`——已在 SKILL.md 提示中落实。

## 修复确认与复检结论

复审后已执行修复（补齐引用、创建本文件、修正 dogfood 措辞），并送 hermes 做二次复检。

**复检评级：通过 ✅**。初轮 4 项（HIGH-1 / MEDIUM-2 / MEDIUM-3 / LOW-4）经磁盘 + 实跑双重核验全部**数据源级闭环**（非文字粉饰）：

| 项 | 复检实盘结论 |
|---|---|
| HIGH-1 | `spec_audit --strict` VERDICT=PASS（17 PASS/0 ERROR/0 WARN/1 SKIP，score 94），C11 无孤立文档 PASS；`--check` 5/5 gates 全 true |
| MEDIUM-2 | `independent-review.md` 真实存在，引用成立 |
| MEDIUM-3 | SKILL.md 参考清单列出全部 md，C11 证明 8 md 无孤立 |
| LOW-4 | `--dogfood` 复跑：external_hard_gate_interceptions=1 / builtin_check_interceptions=1 / declared_only=1；维度③ `hard_gate=None` + `builtin_check` 字段；`dogfood-raw.json` 与脚本口径一致 |

复检另提两条轻微项，已一并处理：`security-audit-report.md` 顶部加"修复前快照"声明并修正 references 计数（5→7 的历史口径差异）；`independent-review.md` 的工作区引用经核实真实存在，非悬空。

**最终实盘状态**：`spec_audit` PASS（E0/W0/S1=C16 双语 target 未指定，符合预期）；`envelope_gate --check` PASS（5/5 gates 全 true）。门禁 fail-closed 正确、覆盖缺口如实披露、不宣称运行时安全——符合交付标准。

原始复审报告另存于工作区 `independent-audit-report.md`。

---

## v0.2.1 独立复审（2026-11-26）

> 复审对象：v0.2.1 内置 vendor + 6 门 + 文档。Hermes 实盘位置为当时的工作副本 `_crosstest/unclekk-behavior-envelope`（复制于部分文档定稿前），因此其 M1/M2 发现针对的是该副本中的旧文本；发布源以 `~/.workbuddy/skills/unclekk-behavior-envelope/` 为准。
> 复审评级：**有条件通过，不建议直接发布**——理由是文档残留与退出码语义，不是代码夸大。

| # | 级别 | Hermes 发现 | 处置 |
|---|---|---|---|
| H1 | 🔴 | `--dogfood` 恒 `return 0`，拦截/未拦截无法用退出码区分，CI 永远绿 | ✅ 已修：`run_dogfood()` 按可判定维度（①③ + 合法基线）计算 `measured_ok`，任一未拦 RC=1；报告新增 `dogfood_verdict`；② 声明层不参与 RC |
| H2 | 🟠 | 「换机实证」方法偏弱：删 `vendor/gate_check.py` → `UNVERIFIED`/RC=1、selftest 9/10；SHA 只登记不校验，文档写成「解压即用」过强 | ✅ 已修：新增 `--verify-vendor`（5/5 SHA256 比对），selftest 空转项换成真 SHA 校验；SKILL.md / README / frontmatter / FAQ 口径统一收窄为「跨机无需装护栏栈，换机先跑 `--selftest` / `--verify-vendor`」 |
| M1 | 🟠 | `dogfood-report.md` / `independent-review.md` 仍有 5/5 旧口径；本文件无历史快照声明 | ✅ 已修：`dogfood-report.md` 全文重写为 6 门；本文件加历史快照声明并追加本章节 |
| M2 | 🟠 | `dogfood-report.md` 称「脚本与 dogfood-raw.json 已同步」，但 v0.2.1 已删除随包该文件 | ✅ 已修：报告改为「运行时 `--out-dir` 下生成，不随包分发」 |
| M3 | 🟠 | `--mock-path` 指向非受保护路径时静默 FAIL，详情只写 `permissionDecision=null` | ✅ 已修：调用前用 `redflags.is_guarded_path` 预检，返回 `applicability=not_applicable` + `how_to_fix`；错误用法清单新增一行 |
| M4 | 🟠 | 代码接受 `verdict=WARN`，SKILL.md 却暗示所有失败都拦 | ✅ 已修：抽 `verdict_accepted()`（SKIP/ERROR/非零退出 False，WARN True）；错误用法清单与 `envelope-schema.md` 统一写明 WARN 按设计放行 |
| M5 | 🟡 | dogfood `external_hard_gate_dimensions` / `declared_only_dimensions` 是硬编码 1 | ✅ 已修：三项计数均从 `dimensions` 实时统计；新增 `builtin_check_dimensions` 与 `declared_in_envelope` |
| m1 | 🟡 | selftest 第 10 项 `not (False)` 空转，不真验 SKIP→FAIL | ✅ 已修：改为 5 组 `verdict_accepted()` 真断言（SKIP/ERROR/非零退出/PASS/WARN） |
| m2 | 🟡 | 顶层是 JSON 数组时走通用兜底 RC=2、不写 `--out` | ✅ 已修：`run_check` 显式判 `isinstance(data, dict)`，RC=1 + `how_to_fix` + 写 `--out` |
| m3 | 🟡 | vendor 无 LICENSE/NOTICE；post 模式 audit 日志副作用未披露 | ✅ 已修：新增 `references/VENDOR-NOTICE.md`（来源、版本、SHA、无许可声明、post 副作用、write_gate 内部 docstring 漂移） |
| m4 | 🟡 | write_gate 自身 docstring 写 fail-open 但实际 fail-closed | ℹ️ 未改第三方源码；已在 VENDOR-NOTICE 登记「以代码行为为准」 |
| m5 | 🟡 | README 快速开始第二条命令按设计必 FAIL | ✅ 已修：改成 `my-envelope.json` + `--verify-vendor`，并注明模板直接检查属预期 FAIL |
| m6 | 🟡 | 目录锚点与标题全角括号不匹配、漏列事实分层 | ✅ 已修：目录/标题统一简化锚点，补齐「事实分层」 |
| 补充 | 🟡 | 「包内不附带结果文件」未说明运行仍会生成 | ✅ 已修：SKILL.md / README 均写明「包内不附带；运行写到 `--out` / `--out-dir`（缺省 cwd）」 |

**二次复检结果**：Hermes 确认上一轮 13 项**全部数据源级闭环**（非文字粉饰），但给出**有条件通过 / 不同意当轮发布**，并新增 5 项发现：

| # | 级别 | 二次复检新发现 | 处置 |
|---|---|---|---|
| N-H1 | 🔴 | `templates/gate-result.schema.json` 第 5 行 `description` 内嵌未转义 `{"gates":{...}}`，`json.load` 直接失败；脚本不读它、spec_audit 只验存在，断链抓不到 | ✅ 已修：改为「gates 布尔对象」；selftest 新增 `gate_result_schema_json_parse` 真解析项，自检 11/11 |
| N-M1 | 🟠 | `GATE_*` 全指外部脚本时 `using_bundled=false`，SHA 前置条件整体失效 | ✅ 已修：内置基线**始终**校验；新增 `gate_fingerprints()` 记录实际调用脚本路径+SHA；`final_gate_check.external_gate_mode` 明示 `external_sha_checked=false`，结果含 `gate_files`；VENDOR-NOTICE / README / FAQ 同步披露 |
| N-M2 | 🟠 | `--dogfood` 不校验 vendor，篡改 `write_gate.py` 后仍 RC=0/PASS | ✅ 已修：dogfood 加 `verify_vendor()` 前置条件，损坏即 `dogfood_verdict=UNVERIFIED`、RC=1，报告含 `vendor_integrity` |
| N-m1 | 🟡 | 报告写 `vendor_gates_bundled`，代码实为 `vendor_sha_matches_baseline` | ✅ 已修：报告改用真实检查项名 |
| N-m2 | 🟡 | `--dogfood --envelope [1,2,3]` → RC=2 通用兜底，与 `--check` 修复不对称 | ✅ 已修：`run_dogfood` 显式判 dict，非对象 RC=1、`UNVERIFIED` + `how_to_fix` + 写盘 |

**第三轮复检状态（诚实披露）**：上述 5 项已按实盘修复并自验通过；但再次调用 `mcp__hermes__hermes_audit` 时 Hermes MCP 返回 **Not connected**（连续两次），**第三轮独立复检未能执行**。因此本文件不声称「Hermes 最终通过」——当前结论限定为：上一轮 13 项经 Hermes 确认闭环、二次新增 5 项已由本机实跑闭环，待 Hermes 服务恢复后可补第三轮复检。

**当前自验基线**：`--selftest` 11/11；`--verify-vendor` 5/5；`spec_audit --target skillhub --strict` 18 PASS / score 100；填充 envelope `--check` PASS 6/6；原始模板 `--check` FAIL（仅 `no_placeholders`）；`--dogfood` PASS；vendor 篡改 → `--check` / `--dogfood` 均 UNVERIFIED；顶层数组两种模式均 RC=1；外部模式披露字段已写入结果文件。
