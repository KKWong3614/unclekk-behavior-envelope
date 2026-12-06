# 内置门禁依赖说明（VENDOR NOTICE）

> v0.2.1 起，`scripts/vendor/` 随技能包分发 5 个门禁脚本，用于消除「换机缺护栏栈」故障。本文登记来源、版本、SHA256 与已知限制，便于跨机核对与审计追溯。

## 1. 文件清单与来源

| 文件 | 来源（本机安装位置，v0.2.0 审计时） | 版本口径 | SHA256（与 `fact-corrections.md` 第 4 节一致） |
|---|---|---|---|
| `spec_audit.py` | `unclekk-skill-spec/1.0.0/scripts/` | 包内 `1.1.0`（目录名 1.0.0） | `9f8908106693ab51b6557f66000dadc0cd113c5aec371701d3efc7ac00f03465` |
| `write_gate.py` | `pmu-misevolution-guard/1.0.0/scripts/` | 包内 `1.4.0`（目录名 1.0.0） | `6f7c44abb1cd0f6c2c742fe01df194d7f26e061e7d312fc4016158a8f029b055` |
| `redflags.py` | 同上 | 34 条规则 | `f4a95ee12a602266ff747f01aa41865ef7f6d8eb08940dd8f171c97321b76187` |
| `retry.py` | 同上（`write_gate.py` 的依赖） | 1.2.15 新增模块 | `3c145e9c9e338e5a8bae4fdf5e099b5b6163f440140649353bde67bcd2ae676f` |
| `gate_check.py` | `unclekk-eval-opt-loop/scripts/` | SKILL.md `1.2.0` | `5467e3f08258737601c5d9e5dff2c807784ea3fd6c3aa6fe03c78c7b8b3114a5` |

- **复制方式**：逐字节副本，未修改源码。校验：`python3 scripts/envelope_gate.py --verify-vendor`，或 `--selftest`（内含同一 SHA256 比对项）。
- **许可/署名**：上述源脚本文件头**未包含 LICENSE 或 copyright 声明**，本包也未附带其原仓库许可文件。使用、再分发或商用前请自行向来源技能的许可条款核实；本包不为其授予额外许可。
- **版本性质**：这是为确定性而**冻结的快照**，不等同于实盘最新版；需要实盘新版时用 `GATE_*` / `GATE_REDFLAGS_DIR` 显式指向真实文件，并自行确认来源可信。

## 2. 已知副作用与文档漂移（如实披露）

1. `write_gate.py` 在 `--mode post` 下会追加写 `scripts/audit/audit-log.jsonl`（在 vendor 的上级目录创建 `audit/`）。本编排层**只调用 `--mode pre`**，实测不产生该目录；直接调用 post 模式时请知悉此写入。
2. `write_gate.py` 内部 `_friendly_fail` 的 docstring 写「已按 fail-open 自动放行」，但 `main()` 在 pre 模式下实际返回 `deny`（fail-closed）。**以代码行为为准**；本文未修改该脚本，只登记漂移。
3. `redflags.py` 使用 `base64.b64decode` 仅用于检测「base64 隐藏密钥」规则；无网络、无执行。

## 3. 完整性失败时的行为

- 任一 vendor 文件**缺失或 SHA256 不符** → `--selftest` FAIL、`--verify-vendor` FAIL。
- `--check` 与 `--dogfood` 都有**前置条件**：内置 vendor 任一文件缺失 / SHA 不符即 `verdict`（或 `dogfood_verdict`）`=UNVERIFIED`、RC=1，即使六门显示 true 也不得当作通过；`gate_check.py` 缺失同样 `UNVERIFIED`。
- 显式 `GATE_*` 指向外部脚本时，**本包不校验外部脚本的 SHA256**（不能声称其可信）；只在 `details.gate_files` / 报告的 `gate_files` 记录实际路径与哈希，需由设置者自行确认来源。内置基线仍始终校验。
- 因此「换机即用」的准确说法是：**依赖已内置，无需安装护栏栈；换机后先跑 `--selftest` 确认 5/5 SHA256 匹配，再跑 `--check`**。
