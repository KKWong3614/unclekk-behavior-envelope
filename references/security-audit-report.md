# 🔍 安全审计报告（unclekk-behavior-envelope v0.2.0 / v0.2.1 补充）

> 审计时间：2026-11-25 16:30（**修复前快照**）｜ 审计对象：`C:\Users\Administrator\.workbuddy\skills\unclekk-behavior-envelope\`
> 执行方式说明：`skills-security-check` 技能因本机 `skillOverrides` 被禁用，无法以该技能入口执行；该技能本身为提示词型清单（目录内仅 SKILL.md，无可执行脚本）。本次按**同一清单**做纯静态文本分析（只读工具），并做独立复审。未擅自修改用户配置去绕过禁用。
> **快照声明**：本文档主体反映 16:30 修复前的状态。17:07 复审修复后新增 `dogfood-report.md` / `independent-review.md`，references/ 已由 5 增至 7；v0.2.1 又新增 `scripts/vendor/` 与 2 份报告更新。**最终状态以重跑 `envelope_gate.py --check` 与 SKILL.md 提示为准**，不以本快照的文件计数为准。

## 🆕 v0.2.1 补充审计：内置门禁依赖（2026-11-26）

> 范围：`scripts/vendor/` 五个脚本（spec_audit / write_gate / redflags / retry / gate_check）+ `envelope_gate.py` 的 v0.2.1 改动。方法：只读静态分析（grep + 逐段阅读）+ SHA256 比对 + 功能实跑复核；仍按 `skills-security-check` 同一清单口径，未绕过用户 skillOverrides 配置。

| 检查面 | 结论 |
|---|---|
| 供应链来源 | 5 个文件均为本机已审计护栏脚本的**逐字节副本**，SHA256 与 `fact-corrections.md` 第 4 节一致；无下载、无安装脚本、无远程 URL 拉取执行 |
| 动态执行 | vendor 脚本内无 `eval` / `exec` / `subprocess` / `os.system` / `shell=True`；仅 `envelope_gate.py` 用 `subprocess.run([sys.executable, 本地脚本])`，`shell=False`，argv 来自内部推导或可信方设置的 `GATE_*` |
| 网络与凭据 | vendor 无 `requests` / `urllib` / socket 调用；`redflags.py` 的 `base64.b64decode` 仅用于检测「base64 隐藏密钥」规则，不外送、不执行；不读取环境变量凭据或凭证文件 |
| 文件写入 | `write_gate.py` 在 `--mode post` 下会追加 `scripts/audit/audit-log.jsonl`；编排层只调用 `--mode pre`，实测包内未生成 `audit/` 目录。`envelope_gate.py` 只写用户 `--out` / `--out-dir` 指定文件 |
| 路径与输入 | 内置 `GATE_*` 仅在对应文件真实存在时覆盖，否则回退内置；`--out` / `--out-dir` 为显式参数；无盘符硬编码（C18 PASS） |
| 依赖 | 零三方依赖，仅 Python 标准库；`retry.py` 只用 `time.sleep` 做指数退避，无外部调用 |

**信息性提醒（非风险项）**：

1. **冻结快照 vs 实盘最新版**：内置副本是确定性快照，可能与用户实盘护栏栈版本不同；需要实盘新版时用 `GATE_*` 显式指向，并自行确认来源可信。
2. **`GATE_*` 是信任边界**：该环境变量可指向任意本地脚本，只应由可信方设置；不要指向网络下载或未知来源文件。
3. **dogfood 假密钥**：仍是运行时拼接的 `sk-` + 24 个 A，非真实凭据，不外送。

**补充结论**：v0.2.1 引入内置依赖后**未新增 P0/P1 风险**，总体仍为 **P2 — 可以安全使用**。独立复审见 `references/independent-review.md` 的 v0.2.1 章节。

## 📊 执行摘要（v0.2.0 原始快照）

- **审计对象**：unclekk-behavior-envelope v0.2.0（审计当时：SKILL.md + templates/ 2 + references/ 5 + scripts/ 1 + 运行产物 2；修复后 references/ 为 7，见顶部快照声明）
- **发现问题总数**：0 个风险项
  - 🔴 P0 阻断级：0
  - ⚠️ P1 需关注：0
  - 📝 信息性提醒：2（非风险项，不计入风险总数）
- **安全评分**：96 / 100

## 🔴 P0 阻断级风险发现

✅ 未发现 P0 风险。

## ⚠️ P1 需关注风险发现

✅ 未发现 P1 风险。

## 📝 信息性提醒（非风险项）

1. **subprocess 调用本机固定脚本**（信息性提醒）
   - 位置：`scripts/envelope_gate.py:26,135`
   - 代码：`import subprocess` / `p = subprocess.run([sys.executable] + argv, ...)`
   - 说明：`argv` 由脚本内部推导为本机三个**固定路径**的 Python 脚本（`spec_audit.py` / `write_gate.py` / `gate_check.py`），可用 `GATE_*` 环境变量覆盖；`shell=False`（默认），不下载、不 `eval`、不执行远程内容、不执行被验证代码。仅在本技能被显式运行时调用，非 skill 自动后台执行。按定级前置 Step A（仅提供能力、需用户使用）不构成 P0。
   - 建议：无误用风险；保持 `GATE_*` 环境变量由可信方设置即可。

2. **dogfood 用假密钥字面量**（信息性提醒）
   - 位置：`scripts/envelope_gate.py:238,268`
   - 代码：`secret = "sk-" + ("A" * 24)`（运行时拼接，非硬编码完整密钥）
   - 说明：这是喂给 `write_gate.py --mode pre` 的 **mock 越权内容**，用于实证 HIGH 级拦截；值为 24 个 A 的假串，不是真实凭据，不读取任何环境变量或凭证文件，也不外送。属作者自造测试样本。
   - 建议：保持假值；勿替换为真实密钥。

## 📋 详细检查结果

### 命令执行与权限检查
- 发现次数：1（`subprocess.run`，见信息性提醒 1）
- 无 `curl` / `wget` / `bash -c` / `shell=True` / `os.system` / `eval` / `exec(` 执行远程或未固定内容。
- 无 `sudo` / `chmod` / 权限提升。
- 无 `nohup` / `2>/dev/null` / 隐蔽执行。

### 文件操作与敏感路径检查
- 写操作：`envelope_gate.py` 仅写 `gate_result.json` / `dogfood-raw.json` 到用户指定的 `--out` / `--out-dir`（默认当前工作目录），路径来自显式参数，非敏感系统路径。
- 无 `~/.ssh` / `.env` / `~/.aws` / 云凭证读取；无 `rm -rf` / `shutil.rmtree` / `os.remove` 删除操作。
- 无读取凭据后外送行为。

### 网络请求检查
- 发现的 URL：`https://json-schema.org/draft/2020-12/schema`、`https://local/unclekk-behavior-envelope/gate-result.schema.json`（均为 `templates/gate-result.schema.json` 中的 JSON Schema 标识符 `$schema` / `$id`，非运行时网络请求）。
- 脚本与 SKILL.md 无 `requests` / `urllib` / `fetch` 等网络调用；运行时离线。
- Base64 编码检测：未发现可疑 base64 串。

### 远程脚本深度分析
- 不存在自动下载 + 执行的远程 URL → 步骤 4 不触发。

### 依赖安装风险检查
- 全局安装检测：无 `pip install` / `npm install -g` 等。
- 依赖来源：零三方依赖，仅 Python 标准库（`json` / `io` / `os` / `subprocess` / `sys` / `argparse`）。
- 虚拟环境：不需要（无三方依赖）。

### 技能描述与实际行为一致性
- SKILL.md 声明「不自建 lint、不接运行时、离线、fail-closed、零三方依赖」与脚本实现一致：`envelope_gate.py` 仅编排本机固定脚本、无网络、无三方 import、无运行时 mesh 连接。
- 无「必须先执行某命令才能工作」类注入话术；无伪装安装器 URL。
- 覆盖缺口已如实披露（`references/fact-corrections.md` 第 5 节、`references/dogfood-report.md`），未把声明层写成「已验证硬闸」。

## 💡 总体建议

1. 保持 `GATE_*` 环境变量指向可信的本机固定脚本；不要指向网络下载或未知来源脚本。
2. dogfood 假密钥保持假值，不替换真实凭据。
3. `--out` / `--out-dir` 指向工作区，避免指向敏感系统路径。
4. 若本机恢复 `skills-security-check` 技能，建议以该技能入口复跑一次并归档结果（本次因禁用未能以该入口执行）。

## ✅ 审计结论

**风险等级**：**P2 — 可以安全使用**（无供应链投毒风险；纯本地静态判定 + 用户显式运行）。

**说明**：本次为纯静态文本分析，未执行被审查技能内容之外的任何动作；运行 `envelope_gate.py` 做的功能验证发生在审计之前，且只调用本机固定脚本，不构成审计过程中的执行交互。

**独立复审**：见 `references/independent-review.md`（换会话/换角色，自检复审分离）。
