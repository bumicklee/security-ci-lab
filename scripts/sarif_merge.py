#!/usr/bin/env python3
"""sarif_merge.py: 여러 도구의 SARIF 파일을 하나로 합칩니다(02-08, 08-02).

SARIF 2.1.0만 받습니다. 파일마다 runs를 그대로 옮기고, 도구 이름을
run.automationDetails.id(분류 이름)로 남깁니다. --table <경로>를 주면 결과를
도구·규칙·수준·위치·지문 여부로 정리한 마크다운 표도 씁니다(make sarif-merge가 out/sarif-table.md로 씀).
결과에 level이 없으면 규칙의 defaultConfiguration.level을 봅니다.
표준 라이브러리만 씁니다.
"""
import argparse
import json
import sys
from pathlib import Path

SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"


def load_sarif(path):
    """SARIF 파일 하나를 읽습니다. 2.1.0이 아니면 ValueError를 냅니다."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if data.get("version") != "2.1.0":
        raise ValueError(f"{path}: SARIF 2.1.0이 아닙니다(version={data.get('version')!r})")
    return data


def tool_name(run):
    """run에서 도구 이름을 꺼냅니다."""
    return run.get("tool", {}).get("driver", {}).get("name", "unknown")


def merge(paths):
    """SARIF 파일 목록을 받아 합친 sarifLog(dict)를 돌려줍니다."""
    merged = {"$schema": SARIF_SCHEMA, "version": "2.1.0", "runs": []}
    for p in paths:
        data = load_sarif(p)
        for run in data.get("runs", []):
            details = run.setdefault("automationDetails", {})
            # 같은 커밋에 여러 분석을 올릴 때 code scanning이 쓰는 분류 이름(category)과 같은 자리입니다.
            details.setdefault("id", f"{tool_name(run).lower()}/")
            props = run.setdefault("properties", {})
            props.setdefault("sourceFile", str(p))
            merged["runs"].append(run)
    return merged


def first_location(result):
    """결과의 첫 위치를 (파일, 줄)로 돌려줍니다. 없으면 ("", 0)."""
    locs = result.get("locations") or []
    if not locs:
        return "", 0
    phys = locs[0].get("physicalLocation", {})
    uri = phys.get("artifactLocation", {}).get("uri", "")
    line = phys.get("region", {}).get("startLine", 0)
    return uri, line


def rule_for(result, run):
    """결과가 가리키는 규칙(reportingDescriptor)을 찾습니다. 없으면 None."""
    rules = run.get("tool", {}).get("driver", {}).get("rules") or []
    idx = result.get("ruleIndex")
    if isinstance(idx, int) and 0 <= idx < len(rules):
        return rules[idx]
    rid = result.get("ruleId")
    for rule in rules:
        if rule.get("id") == rid:
            return rule
    return None


def result_level(result, run):
    """결과의 수준을 정합니다. SARIF 2.1.0 3.27.10의 순서를 따릅니다.

    결과에 level이 있으면 그 값, 없으면 규칙의 defaultConfiguration.level,
    둘 다 없으면 SARIF 기본값 warning입니다. Semgrep처럼 규칙에만 수준을 적는 도구가 있습니다.
    """
    if result.get("level"):
        return result["level"]
    rule = rule_for(result, run)
    lvl = ((rule or {}).get("defaultConfiguration") or {}).get("level")
    return lvl or "warning"


def rows(merged):
    """표로 만들 행 목록: (도구, 규칙, 수준, 파일, 줄, 지문 있음)."""
    out = []
    for run in merged.get("runs", []):
        name = tool_name(run)
        for r in run.get("results", []):
            uri, line = first_location(r)
            out.append((name, r.get("ruleId", ""), result_level(r, run), uri, line,
                        "예" if r.get("partialFingerprints") else "아니오"))
    return out


def to_markdown(merged):
    lines = ["| 도구 | 규칙 ID | 수준 | 파일 | 줄 | partialFingerprints |", "|---|---|---|---|---|---|"]
    for row in rows(merged):
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="SARIF 파일을 하나로 합칩니다")
    ap.add_argument("inputs", nargs="*", help="합칠 SARIF 파일들")
    ap.add_argument("-o", "--output", required=True, help="합친 SARIF를 쓸 경로")
    ap.add_argument("--table", help="마크다운 표를 쓸 경로(선택)")
    args = ap.parse_args(argv)

    if not args.inputs:
        print("[안내] 합칠 SARIF가 없습니다. 먼저 scan-* 대상을 돌리세요.", file=sys.stderr)
    merged = merge(args.inputs)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    total = sum(len(r.get("results", [])) for r in merged["runs"])
    print(f"[합침] 파일 {len(args.inputs)}개, run {len(merged['runs'])}개, 결과 {total}건 -> {args.output}")
    if args.table:
        Path(args.table).parent.mkdir(parents=True, exist_ok=True)
        Path(args.table).write_text(to_markdown(merged), encoding="utf-8")
        print(f"[표] {args.table}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
