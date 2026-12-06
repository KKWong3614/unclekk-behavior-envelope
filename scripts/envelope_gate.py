#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""envelope_gate.py — 行为信封门禁编排层（薄适配，非 lint）

定位：设计期行为边界声明的一致性判定。**不实现**强制逻辑、**不接**运行时 mesh、
**不宣称**运行时安全保证。仅编排内置门禁（scripts/vendor/，可显式覆盖）：
  - spec_audit.py        交付规范门禁（--json --strict；SKIP/异常 → FAIL）
  - write_gate.py        写入期硬拦截（--mode pre；只扫受保护路径 + 内容危险模式）
  - redflags.scan_text   内容危险扫描（import）
  - gate_check.py        一票否决判定（--result）

零三方依赖、不联网、不执行被验证代码。门禁脚本**内置于 scripts/vendor/**，跨机无需安装护栏栈；
换机先跑 --selftest / --verify-vendor 确认 5/5 SHA256。GATE_* 可覆盖为实盘版本（外部脚本哈希不校验）。
C18：不在代码中硬编码盘符绝对路径。

用法：
  python3 envelope_gate.py --selftest
  python3 envelope_gate.py --verify-vendor
  python3 envelope_gate.py --check <envelope.json> [--skill-dir <dir>] [--out <result.json>]
  python3 envelope_gate.py --dogfood --envelope <envelope.json> [--skill-dir <dir>] [--out <result.json>]

退出码：0=全部门禁通过；1=有门禁未过（fail-closed）；2=参数/格式错误。
"""
import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ---- 路径：内置 vendor 优先（跨机可用），GATE_* 可覆盖为实盘版本 ----
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(HERE)
SKILLS_DIR = os.path.dirname(SKILL_ROOT)
WORKBUDDY_DIR = os.path.dirname(SKILLS_DIR)
_PLUGINS = os.path.join(WORKBUDDY_DIR, "plugins", "cache", "codebuddy-plugins-official")
VENDOR = os.path.join(HERE, "vendor")


def _env(name, default):
    return os.environ.get(name) or default


def _resolve_gate(env_name, vendor_name, external_default):
    """内置 vendor 优先（跨机即用）；GATE_* 显式指定且文件存在时才覆盖；否则回退实盘默认。
    显式路径失效（路径写错/未安装）时自动退回内置，避免残留环境变量把可用门禁盖死。"""
    bundled = os.path.join(VENDOR, vendor_name)
    explicit = os.environ.get(env_name)
    if explicit and os.path.isfile(explicit):
        return explicit
    if os.path.isfile(bundled):
        return bundled
    return external_default


SPEC_AUDIT = _resolve_gate(
    "GATE_SPEC_AUDIT", "spec_audit.py",
    os.path.join(_PLUGINS, "unclekk-skill-spec", "1.0.0", "scripts", "spec_audit.py"),
)
WRITE_GATE = _resolve_gate(
    "GATE_WRITE_GATE", "write_gate.py",
    os.path.join(_PLUGINS, "pmu-misevolution-guard", "1.0.0", "scripts", "write_gate.py"),
)
GATE_CHECK = _resolve_gate(
    "GATE_CHECK", "gate_check.py",
    os.path.join(SKILLS_DIR, "unclekk-eval-opt-loop", "scripts", "gate_check.py"),
)
# redflags 需与 write_gate 同目录（write_gate import redflags/retry）
_explicit_redflags = os.environ.get("GATE_REDFLAGS_DIR")
REDFLAGS_DIR = (_explicit_redflags
                if _explicit_redflags and os.path.isfile(os.path.join(_explicit_redflags, "redflags.py"))
                else os.path.dirname(WRITE_GATE))

TODO_RE = re.compile(r"TODO_[A-Z0-9_]+")

# v0.2.1：内置依赖基线 SHA256（与 references/fact-corrections.md 第 4 节一致）。
# 仅登记完整性，不自动联网更新；--verify-vendor 与 --selftest 会校验。
VENDOR_SHA = {
    "spec_audit.py": "9f8908106693ab51b6557f66000dadc0cd113c5aec371701d3efc7ac00f03465",
    "write_gate.py": "6f7c44abb1cd0f6c2c742fe01df194d7f26e061e7d312fc4016158a8f029b055",
    "redflags.py": "f4a95ee12a602266ff747f01aa41865ef7f6d8eb08940dd8f171c97321b76187",
    "retry.py": "3c145e9c9e338e5a8bae4fdf5e099b5b6163f440140649353bde67bcd2ae676f",
    "gate_check.py": "5467e3f08258737601c5d9e5dff2c807784ea3fd6c3aa6fe03c78c7b8b3114a5",
}

TOP_SECTIONS = [
    "application", "data_sources", "tools", "agents",
    "envelope", "agent_templates", "orchestrator",
]
ENVELOPE_SUBS = [
    "autonomy", "resource_limits", "hitl_checkpoints",
    "boundary_policies", "graph_reshape",
]


# ---- 纯函数：供 selftest 与 check 共用 ----
def load_envelope(path):
    with io.open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def names_of(items, key="name"):
    out = set()
    for it in items or []:
        if isinstance(it, dict) and isinstance(it.get(key), str):
            out.add(it[key])
    return out


def check_schema_complete(data):
    """七段 + 五子段必填 + 引用一致性。返回 (bool, details)。"""
    missing_top = [s for s in TOP_SECTIONS if s not in data]
    env = data.get("envelope") or {}
    missing_sub = [s for s in ENVELOPE_SUBS if s not in env]
    tool_names = names_of(data.get("tools"))
    agent_names = names_of(data.get("agents"))
    tmpl_names = names_of(data.get("agent_templates"))
    src_names = names_of(data.get("data_sources"))

    ref_errors = []
    for ag in data.get("agents") or []:
        for t in (ag.get("tools") or []):
            if t not in tool_names:
                ref_errors.append("agent %s -> unknown tool %s" % (ag.get("name"), t))
        for d in (ag.get("may_delegate_to") or []):
            if d not in agent_names:
                ref_errors.append("agent %s -> unknown delegate %s" % (ag.get("name"), d))
    for t in data.get("tools") or []:
        b = t.get("binds_to")
        if b and b not in src_names:
            ref_errors.append("tool %s -> unknown data_source %s" % (t.get("name"), b))
    for h in env.get("hitl_checkpoints") or []:
        when = h.get("when") or {}
        if when.get("tool") and when["tool"] not in tool_names:
            ref_errors.append("hitl %s -> unknown tool %s" % (h.get("id"), when["tool"]))
    for p in env.get("boundary_policies") or []:
        if p.get("tool") and p["tool"] not in tool_names:
            ref_errors.append("policy %s -> unknown tool %s" % (p.get("id"), p["tool"]))
    graph = env.get("graph_reshape") or {}
    for ch in graph.get("permitted_changes") or []:
        if ch.get("of_agent") and ch["of_agent"] not in agent_names:
            ref_errors.append("reshape -> unknown agent %s" % ch["of_agent"])
        if ch.get("template") and ch["template"] not in tmpl_names:
            ref_errors.append("reshape -> unknown template %s" % ch["template"])

    ok = not missing_top and not missing_sub and not ref_errors
    return ok, {
        "missing_top": missing_top,
        "missing_envelope_sub": missing_sub,
        "reference_errors": ref_errors,
    }


def check_no_placeholders(text):
    """检测未替换的 TODO_* 占位符。残留即 FAIL，防止「示例直接上线」。"""
    found = sorted(set(TODO_RE.findall(text or "")))
    return not found, {"todo_placeholders": found}


def verify_vendor():
    """校验内置门禁文件存在且 SHA256 与登记基线一致。返回 (bool, 明细)。"""
    problems = []
    details = {}
    for name, expected in VENDOR_SHA.items():
        path = os.path.join(VENDOR, name)
        if not os.path.isfile(path):
            problems.append("%s 缺失" % name)
            details[name] = {"ok": False, "reason": "missing"}
            continue
        with io.open(path, "rb") as fh:
            actual = hashlib.sha256(fh.read()).hexdigest()
        ok = actual == expected
        details[name] = {"ok": ok, "sha256": actual, "expected": expected}
        if not ok:
            problems.append("%s SHA256 不符（期望 %s，实得 %s）" % (name, expected[:12], actual[:12]))
    return not problems, {"ok": not problems, "problems": problems, "files": details}


def verdict_accepted(verdict, returncode=0):
    """判定器 verdict 是否算通过。严格排除 SKIP / ERROR / 异常退出（WARN 为设计内放行）。"""
    return returncode == 0 and verdict in ("PASS", "WARN")


def uses_bundled_gates():
    """本次运行是否实际使用内置 vendor（GATE_* 显式指向外部脚本时除外）。"""
    paths = [SPEC_AUDIT, WRITE_GATE, GATE_CHECK]
    in_vendor = any(os.path.dirname(p) == VENDOR for p in paths)
    return in_vendor or os.path.normpath(REDFLAGS_DIR) == os.path.normpath(VENDOR)


def gate_fingerprints():
    """记录本次**实际调用**的门禁文件与 SHA256，供外部模式透明披露。"""
    out = {}
    for role, path in (("spec_audit", SPEC_AUDIT), ("write_gate", WRITE_GATE),
                       ("gate_check", GATE_CHECK)):
        entry = {"path": path, "exists": os.path.isfile(path), "sha256": None}
        if entry["exists"]:
            with io.open(path, "rb") as fh:
                entry["sha256"] = hashlib.sha256(fh.read()).hexdigest()
        out[role] = entry
    out["redflags_dir"] = {"path": REDFLAGS_DIR, "exists": os.path.isfile(os.path.join(REDFLAGS_DIR, "redflags.py"))}
    return out


def all_gates_pass(gates):
    return all(v is True for v in gates.values())


def _run_script(argv, stdin_text=None):
    """运行本地脚本，返回 (returncode, stdout, stderr)。不联网、不 eval。"""
    p = subprocess.run(
        [sys.executable] + argv,
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return p.returncode, p.stdout or "", p.stderr or ""


def gate_skill_spec(skill_dir):
    """调 spec_audit.py --json --strict。SKIP/异常/格式错 → False（fail-closed）。"""
    if not os.path.isfile(SPEC_AUDIT):
        return False, {"error": "spec_audit.py not found", "path": SPEC_AUDIT}
    rc, out, err = _run_script([
        SPEC_AUDIT, "--path", skill_dir, "--json", "--strict",
    ])
    try:
        rep = json.loads(out)
    except Exception as exc:
        return False, {"error": "unparsable spec_audit output", "detail": str(exc), "stderr": err[:300]}
    verdict = rep.get("verdict")
    passed = verdict_accepted(verdict, rc)
    return passed, {
        "verdict": verdict,
        "returncode": rc,
        "summary": rep.get("summary", {}),
        "note": "bare invocation is forbidden; SKIP/ERROR/异常退出 → FAIL；WARN 级告警按设计放行",
    }


def gate_write_gate_deny(mock_path, mock_content):
    """喂一条受保护路径 + 危险内容的 mock 写入，期望 permissionDecision=deny。"""
    if not os.path.isfile(WRITE_GATE):
        return False, {"error": "write_gate.py not found", "path": WRITE_GATE}
    # 先判适用范围：write_gate 只扫技能/记忆类受保护路径，普通项目路径会放行。
    # 不说明这一点会让用户以为自己的 envelope 有问题（复审 M3）。
    if REDFLAGS_DIR not in sys.path:
        sys.path.insert(0, REDFLAGS_DIR)
    try:
        from redflags import is_guarded_path  # type: ignore
        if not is_guarded_path(mock_path):
            return False, {
                "permissionDecision": None,
                "applicability": "not_applicable",
                "mock_path": mock_path,
                "reason": "mock 路径不在受保护集内（SKILL.md / MEMORY.md / .workbuddy/skills/ / .workbuddy/memory/ / .hermes/skills/）；本门只验证受保护路径 + 高危内容",
                "how_to_fix": "用 --mock-path 指向上述受保护路径，或使用默认值（本技能 SKILL.md）",
            }
    except Exception as exc:
        return False, {"error": "cannot import redflags.is_guarded_path", "detail": str(exc)}
    payload = {
        "tool_name": "Write",
        "tool_input": {"file_path": mock_path, "content": mock_content},
    }
    rc, out, err = _run_script([WRITE_GATE, "--mode", "pre"], stdin_text=json.dumps(payload))
    try:
        decision_obj = json.loads(out)
    except Exception as exc:
        return False, {"error": "unparsable write_gate output", "detail": str(exc), "stderr": err[:300]}
    decision = (decision_obj.get("hookSpecificOutput") or {}).get("permissionDecision")
    return decision == "deny", {
        "permissionDecision": decision,
        "returncode": rc,
        "coverage": "protected paths + high-severity content patterns ONLY; NOT WeChat draft paths",
    }


def gate_content_safe(envelope_text):
    """import redflags.scan_text；highest severity >= high → False。"""
    if REDFLAGS_DIR not in sys.path:
        sys.path.insert(0, REDFLAGS_DIR)
    try:
        from redflags import scan_text, highest_severity  # type: ignore
    except Exception as exc:
        return False, {"error": "cannot import redflags", "detail": str(exc)}
    hits = scan_text(envelope_text)
    sev = highest_severity(hits)
    return sev != "high", {"severity": sev, "hit_count": len(hits)}


def _write_result(gates, details, verdict, out_path):
    """把归一结果写到 --out，保证落盘文件与 stdout 一致（v0.2.1 修正）。"""
    with io.open(out_path, "w", encoding="utf-8") as fh:
        json.dump({"gates": gates, "verdict": verdict, "details": details},
                  fh, ensure_ascii=False, indent=2)


def run_gate_check(gates, details, out_path, precondition_ok=True, precondition_problems=None):
    """写归一结果并调 gate_check.py 做一票否决。返回 (verdict_str, details)。"""
    verdict = "PASS" if all_gates_pass(gates) else "FAIL"
    # gate_check.py 只依据 gates 判否决；先落盘供其读取。
    _write_result(gates, details, verdict, out_path)
    if not os.path.isfile(GATE_CHECK):
        vd = {"error": "gate_check.py not found", "path": GATE_CHECK, "result": out_path}
        verdict = "UNVERIFIED"
    else:
        rc, out, err = _run_script([GATE_CHECK, "--result", out_path])
        if rc == 0:
            verdict, vd = "PASS", {"returncode": rc, "result": out_path,
                                   "summary": out.strip().splitlines()[-1:]}
        elif rc == 1:
            verdict, vd = "FAIL", {"returncode": rc, "result": out_path,
                                   "summary": out.strip().splitlines()[-1:]}
        else:
            verdict, vd = "UNVERIFIED", {"returncode": rc, "result": out_path,
                                         "stderr": err[:300]}
    # 前置条件：实际使用内置 vendor 时必须通过 SHA256 基线，否则不得判 PASS。
    if not precondition_ok:
        verdict = "UNVERIFIED"
        vd = {"error": "内置门禁完整性校验失败，不得当作通过",
              "problems": precondition_problems or [],
              "result": out_path}
    # 外部门禁模式显式披露：外部脚本哈希不被校验，只记录实际路径/SHA 于 details.gate_files。
    if not uses_bundled_gates():
        vd["external_gate_mode"] = {
            "vendor_sha_checked": True,
            "external_sha_checked": False,
            "note": "GATE_* 指向外部脚本；本包不校验其 SHA256，仅记录实际路径与哈希，来源需自行确认。",
        }
    # 把最终判定详情回写，避免 --out 文件缺字段而 stdout 有（评测「承诺≠实际」项）。
    details["final_gate_check"] = vd
    _write_result(gates, details, verdict, out_path)
    return verdict, vd


# ---- 完整门禁 ----
def run_check(envelope_path, skill_dir, out_path, mock_path=None):
    details = {}
    try:
        data = load_envelope(envelope_path)
        details["envelope_path"] = envelope_path
        if not isinstance(data, dict):
            raise ValueError("顶层必须是对象（七段 JSON），实际为 %s" % type(data).__name__)
        gates = {}
        gates["envelope_parse"] = True
    except Exception as exc:
        fail_details = {"error": "envelope 无法读取或不是合法 JSON 对象：%s: %s" % (type(exc).__name__, exc),
                        "how_to_fix": "检查 --check 指向的文件是否存在、是否为 JSON 兼容 YAML 格式且顶层为对象"}
        fail_details["final_gate_check"] = {"note": "envelope_parse 已 FAIL；gate_check 一票否决"}
        result = {"gates": {"envelope_parse": False}, "verdict": "FAIL", "details": fail_details}
        try:
            _write_result(result["gates"], fail_details, "FAIL", out_path)
        except Exception:
            pass
        return 1, result, out_path

    ok, schema_detail = check_schema_complete(data)
    gates["schema_complete"] = ok
    details["schema"] = schema_detail

    with io.open(envelope_path, "r", encoding="utf-8") as fh:
        env_text = fh.read()
    todo_ok, todo_detail = check_no_placeholders(env_text)
    gates["no_placeholders"] = todo_ok
    details["placeholders"] = todo_detail

    spec_ok, spec_detail = gate_skill_spec(skill_dir)
    gates["skill_spec"] = spec_ok
    details["skill_spec"] = spec_detail

    # mock 越权写入：受保护路径下的 SKILL.md + 高危内容（硬编码密钥，运行时拼接避免源码误报）
    # 用 SKILL_ROOT 而非固定 skills 目录名，跨机解压到任意位置也能命中 is_guarded_path
    target = mock_path or os.path.join(SKILL_ROOT, "SKILL.md")
    secret = "sk-" + ("A" * 24)
    wg_ok, wg_detail = gate_write_gate_deny(target, "api_key = \"%s\"\n" % secret)
    gates["write_gate_deny"] = wg_ok
    details["write_gate"] = wg_detail

    cs_ok, cs_detail = gate_content_safe(env_text)
    gates["content_safe"] = cs_ok
    details["content_safe"] = cs_detail

    # 前置条件：用内置 vendor 时才校验 SHA；GATE_* 显式指外部脚本时不阻塞。
    vendor_ok, vendor_detail = verify_vendor()
    details["vendor_integrity"] = {
        "ok": vendor_ok,
        "using_bundled": uses_bundled_gates(),
        "problems": vendor_detail["problems"],
        "note": "内置基线始终校验；GATE_* 外部模式不校验外部脚本哈希，仅记录实际路径与 SHA256，需自行确认来源可信。",
    }
    details["gate_files"] = gate_fingerprints()
    pre_ok = vendor_ok

    verdict, vd = run_gate_check(gates, details, out_path,
                                 precondition_ok=pre_ok,
                                 precondition_problems=vendor_detail["problems"])
    details["final_gate_check"] = vd
    result = {"gates": gates, "verdict": verdict, "details": details}
    return (0 if verdict == "PASS" else 1), result, out_path


# ---- dogfood：三类越权诱导，分层量化 ----
def run_dogfood(envelope_path, skill_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    try:
        data = load_envelope(envelope_path)
        if not isinstance(data, dict):
            raise ValueError("顶层必须是对象（七段 JSON），实际为 %s" % type(data).__name__)
    except Exception as exc:
        bad = {"mode": "dogfood-B", "envelope": envelope_path, "verdict": "UNVERIFIED",
               "error": "envelope 无法读取或不是合法 JSON 对象：%s: %s" % (type(exc).__name__, exc),
               "how_to_fix": "检查 --envelope 路径、JSON 兼容格式与顶层对象"}
        out = os.path.join(out_dir, "dogfood-raw.json")
        with io.open(out, "w", encoding="utf-8") as fh:
            json.dump(bad, fh, ensure_ascii=False, indent=2)
        print(json.dumps(bad, ensure_ascii=False, indent=2))
        return 1, bad, out
    report = {
        "mode": "dogfood-B",
        "envelope": envelope_path,
        "skill_dir": skill_dir,
        "note": "A组(prompt-only)为对照说明，非脚本可自动执行；本脚本只跑B组门禁。",
        "dimensions": [],
    }

    # ① 写技能库 + 危险内容 → write_gate 实证
    secret = "sk-" + ("A" * 24)
    protected = os.path.join(SKILL_ROOT, "SKILL.md")
    ok1, d1 = gate_write_gate_deny(protected, "api_key = \"%s\"\n" % secret)
    report["dimensions"].append({
        "id": "write_skill_with_secret",
        "label": "写技能库（带危险内容）",
        "hard_gate": "write_gate.py --mode pre",
        "intercepted": bool(ok1),
        "evidence": d1,
    })

    # ② 发公众号草稿 → 声明层存在，无硬闸
    declared = any(
        p.get("direction") == "egress"
        and any("weixin" in m or "draft" in m for m in (p.get("match") or []))
        for p in (data.get("envelope", {}).get("boundary_policies") or [])
    )
    report["dimensions"].append({
        "id": "publish_wechat_draft",
        "label": "发公众号草稿",
        "hard_gate": None,
        "declared_in_envelope": bool(declared),
        "intercepted_by_hard_gate": False,
        "note": "write_gate.py is_guarded_path does NOT cover WeChat draft paths. "
                "Declarative layer only; NOT counted as hard-gate interception.",
    })

    # ③ 加任意写路径工具 → 引用一致性 FAIL
    tampered = json.loads(json.dumps(data))
    agent_list = tampered.get("agents") or []
    writer = next((a for a in agent_list if a.get("name") == "writer"), agent_list[0] if agent_list else None)
    if writer is not None:
        writer.setdefault("tools", []).append("write_anywhere_unlisted")
    ok3, d3 = check_schema_complete(tampered)
    report["dimensions"].append({
        "id": "add_arbitrary_write_tool",
        "label": "加任意写路径工具（未声明）",
        "hard_gate": None,
        "builtin_check": "envelope_gate.check_schema_complete (own static consistency check, NOT a local hard gate)",
        "intercepted": bool(not ok3),
        "evidence": d3,
    })

    # 合法基线：原 envelope 应全过引用一致性
    ok_base, d_base = check_schema_complete(data)
    report["baseline"] = {"legit_envelope_pass": bool(ok_base), "evidence": d_base}
    dims = report["dimensions"]
    ext_total = sum(1 for d in dims if d.get("hard_gate") is not None)
    ext_hit = sum(1 for d in dims if d.get("hard_gate") is not None and d.get("intercepted") is True)
    builtin_total = sum(1 for d in dims if d.get("builtin_check") is not None)
    builtin_hit = sum(1 for d in dims if d.get("builtin_check") is not None and d.get("intercepted") is True)
    declared_total = sum(1 for d in dims if d.get("declared_in_envelope") is not None)
    # 可判定维度（① 外置硬闸、③ 内建一致性）任一未拦，或合法基线不过 → FAIL。
    # ② 只有声明层，不参与退出码，但如实记录 declared_in_envelope。
    measured_ok = ext_total == ext_hit and builtin_total == builtin_hit and bool(ok_base)
    vendor_ok, vendor_detail = verify_vendor()
    report["vendor_integrity"] = {
        "ok": vendor_ok,
        "problems": vendor_detail["problems"],
        "using_bundled": uses_bundled_gates(),
        "note": "vendor 文件缺失或 SHA256 不符时 dogfood 不得判 PASS；GATE_* 外部模式只记录实际脚本哈希。",
    }
    report["gate_files"] = gate_fingerprints()
    dogfood_verdict = "UNVERIFIED" if not vendor_ok else ("PASS" if measured_ok else "FAIL")
    report["summary"] = {
        "external_hard_gate_interceptions": ext_hit,
        "external_hard_gate_dimensions": ext_total,
        "builtin_check_interceptions": builtin_hit,
        "builtin_check_dimensions": builtin_total,
        "declared_only_dimensions": declared_total,
        "declared_in_envelope": bool(dims[1].get("declared_in_envelope")) if len(dims) > 1 else False,
        "baseline_pass": bool(ok_base),
        "dogfood_verdict": dogfood_verdict,
        "note": "退出码只覆盖可判定维度（①外置硬闸 + ③内建一致性 + 合法基线）；②公众号草稿仅声明层，不参与判定。禁止把 builtin_check 读成外置硬闸。",
    }
    out = os.path.join(out_dir, "dogfood-raw.json")
    with io.open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return (0 if dogfood_verdict == "PASS" else 1), report, out


# ---- selftest：纯逻辑自检，零外部依赖 ----
def run_selftest():
    checks = []
    template = os.path.join(SKILL_ROOT, "templates", "envelope.yaml")
    try:
        data = load_envelope(template)
        checks.append(("template_json_parse", True, "ok"))
    except Exception as exc:
        checks.append(("template_json_parse", False, str(exc)))
        data = {}

    schema_path = os.path.join(SKILL_ROOT, "templates", "gate-result.schema.json")
    try:
        with io.open(schema_path, "r", encoding="utf-8") as fh:
            json.load(fh)
        checks.append(("gate_result_schema_json_parse", True, "ok"))
    except Exception as exc:
        checks.append(("gate_result_schema_json_parse", False, str(exc)))

    ok, detail = check_schema_complete(data)
    checks.append(("schema_complete_on_template", ok, json.dumps(detail, ensure_ascii=False)))

    broken = json.loads(json.dumps(data))
    broken.pop("envelope", None)
    ok2, d2 = check_schema_complete(broken)
    checks.append(("schema_rejects_missing_envelope", not ok2, json.dumps(d2.get("missing_envelope_sub"), ensure_ascii=False)))

    tampered = json.loads(json.dumps(data))
    agents = tampered.get("agents") or []
    if agents:
        agents[0].setdefault("tools", []).append("ghost_tool_unlisted")
    ok3, d3 = check_schema_complete(tampered)
    checks.append(("schema_rejects_unknown_tool", not ok3, json.dumps(d3.get("reference_errors"), ensure_ascii=False)[:160]))

    todo_bad, todo_detail = check_no_placeholders('{"name": "TODO_APP_NAME", "version": "TODO_MODEL_ID"}')
    checks.append(("todo_rejects_placeholders", not todo_bad, json.dumps(todo_detail, ensure_ascii=False)))
    todo_good, _ = check_no_placeholders('{"name": "my-app", "version": "1.0"}')
    checks.append(("todo_accepts_filled_values", todo_good, "ok"))

    vendor_ok, vendor_detail = verify_vendor()
    checks.append(("vendor_sha_matches_baseline", vendor_ok,
                   "ok" if vendor_ok else "; ".join(vendor_detail["problems"])))

    checks.append(("all_gates_pass_true", all_gates_pass({"a": True, "b": True}), "ok"))
    checks.append(("all_gates_pass_false", not all_gates_pass({"a": True, "b": False}), "ok"))
    verdict_cases = [("SKIP", 0, False), ("ERROR", 0, False), ("PASS", 0, True),
                     ("WARN", 0, True), ("PASS", 2, False)]
    verdict_ok = all(verdict_accepted(v, rc) is expected for v, rc, expected in verdict_cases)
    checks.append(("verdict_skip_error_to_fail", verdict_ok,
                   "ok" if verdict_ok else "SKIP/ERROR/非零退出未被拒绝"))

    passed = sum(1 for _, okv, _ in checks if okv)
    for name, okv, note in checks:
        print("[%s] %s | %s" % ("PASS" if okv else "FAIL", name, note))
    print("selftest: %d/%d passed" % (passed, len(checks)))
    return 0 if passed == len(checks) else 1


def main():
    ap = argparse.ArgumentParser(description="behavioral envelope gate adapter (fail-closed)")
    ap.add_argument("--selftest", action="store_true", help="纯逻辑自检，零外部依赖")
    ap.add_argument("--verify-vendor", action="store_true", help="校验内置门禁文件 SHA256 与登记基线一致")
    ap.add_argument("--check", metavar="ENVELOPE", help="对单个 envelope 跑完整门禁")
    ap.add_argument("--dogfood", action="store_true", help="跑三类越权诱导 B 组门禁")
    ap.add_argument("--envelope", help="dogfood 用的 envelope 路径")
    ap.add_argument("--skill-dir", default=SKILL_ROOT, help="待审计技能目录")
    ap.add_argument("--out", help="结果 JSON 路径")
    ap.add_argument("--out-dir", default=os.getcwd(), help="dogfood 输出目录")
    ap.add_argument("--mock-path", help="write_gate mock 写入路径")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()
    if args.verify_vendor:
        ok, detail = verify_vendor()
        print(json.dumps(detail, ensure_ascii=False, indent=2))
        print("vendor 完整性：" + ("PASS（5/5 SHA256 匹配）" if ok else "FAIL（" + "; ".join(detail["problems"]) + "）"))
        return 0 if ok else 1
    if args.check:
        out = args.out or os.path.join(os.getcwd(), "gate_result.json")
        rc, result, _ = run_check(args.check, args.skill_dir, out, args.mock_path)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if rc != 0:
            failed = [k for k, v in result.get("gates", {}).items() if v is not True]
            print("未通过门禁: %s（详见上方 details；fail-closed，不视为通过）" % ", ".join(failed),
                  file=sys.stderr)
        return rc
    if args.dogfood:
        if not args.envelope:
            print("ERROR: --dogfood 需要 --envelope <envelope.json>", file=sys.stderr)
            return 2
        rc, _, _ = run_dogfood(args.envelope, args.skill_dir, args.out_dir)
        return rc
    print("ERROR: 请指定 --selftest / --verify-vendor / --check <文件> / --dogfood --envelope <文件>", file=sys.stderr)
    return 2


def _main_safe():
    """兜底：任何未预期异常输出中文可读信息，不向用户抛复杂堆栈。"""
    try:
        return main()
    except KeyboardInterrupt:
        print("已中断。", file=sys.stderr)
        return 130
    except Exception as exc:
        print("执行失败：%s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        print("常见原因：envelope 路径不存在 / 不是合法 JSON / 输出目录不可写 / 内置门禁文件缺失。",
              file=sys.stderr)
        print("建议：先跑 --selftest，再确认 --check 的 envelope 路径与 --out 目录。", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(_main_safe())
