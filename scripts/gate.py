#!/usr/bin/env python3
"""gate.py: 합친 SARIF와 차단 정책으로 PR 통과·실패를 정합니다(08-04).

정책 파일(JSON, 예: policy/security-gate.json)의 키:
  default.block_levels: 막을 SARIF 수준 목록(error, warning, note)
  default.min_security_severity: rule.properties["security-severity"]가 이 값 이상이면 막음(선택)
  tools.<이름 조각>: 도구별로 default를 덮어씀. 도구 이름(driver.name) 소문자에 조각이 들어 있으면 적용
  exit_codes.<out 폴더>.error: 「실행 오류」로 볼 종료 코드 목록. 결과 없음과 구별합니다
예외 목록(exceptions/exceptions.json)에서 만료되지 않은 항목은 결과를 억제합니다.
만료된 예외는 억제하지 않습니다. YAML 정책은 PyYAML이 있을 때만 읽습니다.
종료 코드: 0 통과, 1 차단, 2 입력 오류.
"""
import argparse
import datetime as dt
import fnmatch
import json
import sys
from pathlib import Path

LEVELS = ("error", "warning", "note", "none")


def load_policy(path):
    text = Path(path).read_text(encoding="utf-8")
    if str(path).endswith((".yaml", ".yml")):
        try:
            import yaml  # 선택 의존성
        except ImportError:
            raise SystemExit("[오류] YAML 정책은 PyYAML이 필요합니다. JSON 정책을 쓰세요.")
        return yaml.safe_load(text)
    return json.loads(text)


def load_exceptions(path, today):
    """만료되지 않은 예외만 돌려줍니다."""
    if not path or not Path(path).exists():
        return []
    items = json.loads(Path(path).read_text(encoding="utf-8")).get("exceptions", [])
    live = []
    for it in items:
        try:
            if dt.date.fromisoformat(str(it.get("expires", ""))) >= today:
                live.append(it)
        except ValueError:
            pass
    return live


def rule_index(run):
    idx = {}
    for rule in run.get("tool", {}).get("driver", {}).get("rules", []) or []:
        idx[rule.get("id")] = rule
    return idx


def result_level(result, rule):
    if result.get("level"):
        return result["level"]
    if rule:
        lvl = rule.get("defaultConfiguration", {}).get("level")
        if lvl:
            return lvl
    return "warning"  # SARIF 기본값


def security_severity(rule):
    try:
        return float((rule or {}).get("properties", {}).get("security-severity"))
    except (TypeError, ValueError):
        return None


def tool_policy(policy, tool):
    merged = dict(policy.get("default", {}))
    for key, override in (policy.get("tools") or {}).items():
        if key.lower() in tool.lower():
            merged.update(override)
    return merged


def location(result):
    locs = result.get("locations") or []
    if not locs:
        return "", 0
    phys = locs[0].get("physicalLocation", {})
    return phys.get("artifactLocation", {}).get("uri", ""), phys.get("region", {}).get("startLine", 0)


def rule_matches(rule_id, ex_rule):
    """예외의 rule과 결과의 ruleId가 같은 규칙인지 봅니다.

    점(.)으로 나뉜 이름 조각 단위로만 앞을 생략할 수 있습니다.
      같음: rule_id == ex_rule
      예외가 짧게 적음: rules.semgrep.sql-taint 결과와 예외 sql-taint
      결과가 짧게 나옴: sql-taint 결과와 예외 rules.semgrep.sql-taint
    sql-taint 예외가 my-sql-taint나 nosql-taint 결과를 억제하지는 않습니다.
    """
    if not rule_id or not ex_rule:
        return False
    return (
        rule_id == ex_rule
        or rule_id.endswith("." + ex_rule)
        or ex_rule.endswith("." + rule_id)
    )


def path_matches(path, ex_path):
    """예외의 path가 결과 위치와 맞는지 봅니다. 와일드카드(fnmatch)나 경로 끝 조각 단위로 비교합니다.

    auth.js 예외가 routes/oauth.js 결과를 억제하지 않게, 끝을 비교할 때는 / 경계를 지킵니다.
    """
    if fnmatch.fnmatch(path, ex_path):
        return True
    return path == ex_path or path.endswith("/" + ex_path.lstrip("/"))


def suppressed(tool, rule_id, path, exceptions):
    for ex in exceptions:
        if ex.get("tool", "").lower() not in tool.lower():
            continue
        if ex.get("rule") and not rule_matches(rule_id, ex["rule"]):
            continue
        if ex.get("path") and not path_matches(path, ex["path"]):
            continue
        return ex.get("id", "?")
    return None


def evaluate(sarif, policy, exceptions):
    """(차단 목록, 억제 목록, 실행 오류 목록)을 돌려줍니다."""
    blocking, muted, run_errors = [], [], []
    for run in sarif.get("runs", []):
        tool = run.get("tool", {}).get("driver", {}).get("name", "unknown")
        for inv in run.get("invocations", []) or []:
            if inv.get("executionSuccessful") is False:
                run_errors.append(f"{tool}: invocation.executionSuccessful=false")
        pol = tool_policy(policy, tool)
        if pol.get("enabled") is False:
            continue
        block_levels = set(pol.get("block_levels", ["error"]))
        min_sev = pol.get("min_security_severity")
        rules = rule_index(run)
        for res in run.get("results", []) or []:
            rid = res.get("ruleId", "")
            rule = rules.get(rid)
            lvl = result_level(res, rule)
            path, line = location(res)
            sev = security_severity(rule)
            hit = lvl in block_levels or (min_sev is not None and sev is not None and sev >= float(min_sev))
            if not hit:
                continue
            item = (tool, rid, lvl, f"{path}:{line}")
            ex_id = suppressed(tool, rid, path, exceptions)
            if ex_id:
                muted.append(item + (ex_id,))
            else:
                blocking.append(item)
    return blocking, muted, run_errors


def check_exit_codes(out_dir, policy):
    """out/<도구>/exit-code*.txt를 읽어 정책의 「실행 오류」 코드를 찾습니다."""
    errors = []
    rules = policy.get("exit_codes") or {}
    base = Path(out_dir)
    for tool, spec in rules.items():
        for f in sorted((base / tool).glob("**/exit-code*.txt")) if (base / tool).exists() else []:
            try:
                code = int(f.read_text().strip())
            except ValueError:
                continue
            if code in spec.get("error", []):
                errors.append(f"{f}: 종료 코드 {code}는 실행 오류입니다({spec.get('meaning', '')})")
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description="SARIF + 정책으로 통과·실패 판정")
    ap.add_argument("--sarif", required=True)
    ap.add_argument("--policy", required=True)
    ap.add_argument("--exceptions")
    ap.add_argument("--out-dir", default="out", help="exit-code.txt를 찾을 폴더")
    ap.add_argument("--today")
    args = ap.parse_args(argv)

    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    if not Path(args.sarif).exists():
        print(f"[오류] {args.sarif}가 없습니다. make sarif-merge를 먼저 돌리세요.")
        return 2
    sarif = json.loads(Path(args.sarif).read_text(encoding="utf-8"))
    policy = load_policy(args.policy)
    exceptions = load_exceptions(args.exceptions, today)

    blocking, muted, run_errors = evaluate(sarif, policy, exceptions)
    run_errors += check_exit_codes(args.out_dir, policy)

    print("| 판정 | 도구 | 규칙 | 수준 | 위치 | 예외 |")
    print("|---|---|---|---|---|---|")
    for t, r, l, loc in blocking:
        print(f"| 차단 | {t} | {r} | {l} | {loc} | |")
    for t, r, l, loc, ex in muted:
        print(f"| 억제 | {t} | {r} | {l} | {loc} | {ex} |")
    for e in run_errors:
        print(f"| 실행 오류 | {e} | | | | |")
    print()
    if blocking or run_errors:
        print(f"[실패] 차단 {len(blocking)}건, 실행 오류 {len(run_errors)}건, 억제 {len(muted)}건")
        return 1
    print(f"[통과] 차단 0건, 억제 {len(muted)}건")
    return 0


if __name__ == "__main__":
    sys.exit(main())
