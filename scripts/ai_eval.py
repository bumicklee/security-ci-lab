#!/usr/bin/env python3
"""ai_eval.py: AI 리뷰·분류 결과를 정답표(docs/answer-key.json, V01~V24)와 대조해 정밀도·재현율·안정성을 냅니다.

11-06(AI 리뷰어 평가하기)에서 쓰고, 11-02의 분류 결과(SARIF)와 11-05의 지침 전후 비교에도 씁니다.
판정 규칙(조사 파일 AI 7-6절의 설계 제안):
  - 지적의 파일이 V의 위치 파일과 같고, 줄이 그 범위(±line_tolerance) 안이면 그 V를 맞힌 것(TP)입니다.
    --require-cwe를 주면 CWE까지 같아야 합니다.
  - 허용 오차 때문에 한 줄이 V 여럿의 범위에 걸리면(예: orders.js V12·V24) 아래 순서로 하나만 고릅니다(match_order).
    1) 지적의 CWE와 같은 V  2) 오차 없이 원래 범위 안에 든 V  3) 범위까지 거리가 가까운 V
    4) 범위가 좁은 V  5) ID가 앞선 V
  - 어느 V에도 맞지 않는 지적은 오탐 후보(FP)입니다. 사람이 열어 보고 최종 판정합니다.
  - 정밀도 = 맞은 지적 수 / 전체 지적 수, 재현율 = 찾은 V 수 / 코드로 볼 수 있는 V 수(V07·V20 제외).
  - 대상 안 재현율 = 찾은 V 수 / 리뷰한 파일(run-N.json의 files)에 위치가 하나라도 있는 V 수. 분모 조정 재현율입니다(11-06).
  - 안정성 = 회차 N번 가운데 같은 V를 찾은 비율. 모든 회차에서 찾으면 ○, 일부만 △, 못 찾으면 ×(탐지 매트릭스 「로컬 LLM」 열).
    「안정성」은 한 번이라도 찾은 V만 평균합니다. 「회차 일치율(모든 V)」은 코드로 볼 수 있는 V 모두에서
    찾음·못 찾음 가운데 많은 쪽 회차 비율을 평균합니다. 꾸준히 못 찾는 V도 일치로 셉니다. 둘을 함께 읽습니다.
  - --clean은 고친 판(대조군)에서 돌린 결과라는 뜻입니다. 이때 모든 지적은 오탐 후보입니다.
입력은 ai_review.py의 run-N.json이나 SARIF(ai_triage.py 결과 포함)입니다. 표준 라이브러리만 씁니다.

예:
  python3 scripts/ai_eval.py --runs out/ai/review/run-*.json --md out/ai/eval.md --json out/ai/eval.json
  python3 scripts/ai_eval.py --runs out/ai/semgrep.triaged.sarif --drop-label 오탐
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

LABEL_KEY = "aiTriage"


def norm(path: str) -> str:
    p = (path or "").replace("\\", "/")
    if p.startswith("file://"):
        p = p[len("file://"):]
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def same_file(a: str, b: str) -> bool:
    a, b = norm(a), norm(b)
    return bool(a) and bool(b) and (a == b or a.endswith("/" + b) or b.endswith("/" + a))


def load_scope(path: Path) -> list[str] | None:
    """run-N.json의 files(리뷰한 파일 목록)를 읽습니다. SARIF거나 없으면 None."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    files = data.get("files") if isinstance(data, dict) else None
    return [f for f in files if isinstance(f, str)] if isinstance(files, list) else None


def in_scope_ids(key: dict, files: list[str]) -> list[str]:
    """리뷰한 파일에 위치가 하나라도 있는, 코드로 볼 수 있는 V의 ID."""
    out = []
    for v in key["vulns"]:
        if not v.get("code_visible", True):
            continue
        if any(same_file(f, loc["path"]) for loc in v["locations"] for f in files):
            out.append(v["id"])
    return out


def load_findings(path: Path, drop_label: str | None = None) -> list[dict]:
    """run-N.json이나 SARIF에서 지적 목록 [{file, line, cwe, title}]을 읽습니다."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "findings" in data:
        return [f for f in data["findings"] if isinstance(f, dict)]
    out = []
    for run in data.get("runs", []) if isinstance(data, dict) else []:
        for r in run.get("results", []):
            label = (r.get("properties") or {}).get(LABEL_KEY, {}).get("label")
            if drop_label and label == drop_label:
                continue
            try:
                phys = r["locations"][0]["physicalLocation"]
                uri = phys["artifactLocation"]["uri"]
            except (KeyError, IndexError, TypeError):
                uri, phys = "", {}
            line = (phys.get("region") or {}).get("startLine")
            cwe = ""
            for tag in (r.get("properties") or {}).get("tags", []) or []:
                if isinstance(tag, str) and tag.upper().startswith("CWE-"):
                    cwe = tag.split(":")[0].upper()
                    break
            out.append({"file": uri, "line": line if isinstance(line, int) else None, "cwe": cwe,
                        "title": r.get("ruleId", "")})
    return out


def match(finding: dict, key: dict, require_cwe: bool = False) -> str | None:
    """지적 하나가 맞힌 V의 ID를 돌려줍니다. 없으면 None. 줄이 없으면 파일이 V 하나에만 속할 때만 인정합니다."""
    tol = int(key.get("line_tolerance", 3))
    line = finding.get("line")
    cwe = (finding.get("cwe") or "").upper()
    hits = {}
    for v in key["vulns"]:
        if require_cwe and cwe != v["cwe"].upper():
            continue
        for loc in v["locations"]:
            if not same_file(finding.get("file", ""), loc["path"]):
                continue
            if line is None or loc["start"] - tol <= line <= loc["end"] + tol:
                hits.setdefault(v["id"], (v, loc))
                break
    if line is None:
        return next(iter(hits)) if len(hits) == 1 else None
    if not hits:
        return None
    return min(hits.values(), key=lambda h: match_order(h[0], h[1], line, cwe))[0]["id"]


def match_order(v: dict, loc: dict, line: int, cwe: str) -> tuple:
    """허용 오차 안에 V가 여럿일 때 고르는 순서(작을수록 먼저). 파일 머리 설명의 1)~5)입니다."""
    distance = max(loc["start"] - line, line - loc["end"], 0)
    return (0 if cwe and cwe == v["cwe"].upper() else 1, 0 if distance == 0 else 1, distance,
            loc["end"] - loc["start"], v["id"])


def score_run(findings: list[dict], key: dict, *, clean: bool = False, require_cwe: bool = False,
              scope: list[str] | None = None) -> dict:
    found, tp, fp = set(), 0, []
    for f in findings:
        vid = None if clean else match(f, key, require_cwe)
        if vid:
            found.add(vid)
            tp += 1
        else:
            fp.append(f)
    visible = [v["id"] for v in key["vulns"] if v.get("code_visible", True)]
    total = len(findings)
    in_scope = in_scope_ids(key, scope) if scope else []
    return {
        "findings": total,
        "tp_findings": tp,
        "fp_candidates": len(fp),
        "found": sorted(found),
        "precision": round(tp / total, 3) if total else None,
        "recall": round(len(found & set(visible)) / len(visible), 3) if visible and not clean else None,
        "recall_in_scope": round(len(found & set(in_scope)) / len(in_scope), 3) if in_scope and not clean else None,
        "in_scope": in_scope,
        "fp_list": fp,
    }


def evaluate(run_files: list[Path], key: dict, *, clean: bool = False, require_cwe: bool = False,
             drop_label: str | None = None) -> dict:
    runs = [score_run(load_findings(p, drop_label), key, clean=clean, require_cwe=require_cwe, scope=load_scope(p))
            for p in run_files]
    n = len(runs)
    scoped = any(r["in_scope"] for r in runs)
    scope_ids = {vid for r in runs for vid in r["in_scope"]}
    per_v = {}
    for v in key["vulns"]:
        k = sum(1 for r in runs if v["id"] in r["found"])
        if not v.get("code_visible", True):
            mark = "-"
        elif n and k == n:
            mark = "○"
        elif k:
            mark = "△"
        elif scoped and v["id"] not in scope_ids:
            mark = "× 대상 밖"  # 리뷰한 파일에 위치가 없어 모델이 볼 기회가 없었던 V(11-06 5절)
        else:
            mark = "×"
        per_v[v["id"]] = {"hits": k, "runs": n, "mark": mark}
    found_any = [x for x in per_v.values() if x["hits"]]
    stability = round(sum(x["hits"] / x["runs"] for x in found_any) / len(found_any), 3) if found_any else None
    visible = [x for x in per_v.values() if x["mark"] != "-"]
    agreement_all = (round(sum(max(x["hits"], x["runs"] - x["hits"]) / x["runs"] for x in visible) / len(visible), 3)
                     if visible and n and not clean else None)
    precisions = [r["precision"] for r in runs if r["precision"] is not None]
    recalls = [r["recall"] for r in runs if r["recall"] is not None]
    recalls_in = [r["recall_in_scope"] for r in runs if r["recall_in_scope"] is not None]
    return {
        "runs": n,
        "clean": clean,
        "mean_precision": round(sum(precisions) / len(precisions), 3) if precisions else None,
        "mean_recall": round(sum(recalls) / len(recalls), 3) if recalls else None,
        "mean_recall_in_scope": round(sum(recalls_in) / len(recalls_in), 3) if recalls_in else None,
        "stability": stability,
        "agreement_all": agreement_all,
        "all_runs_agree": sum(1 for x in per_v.values() if x["mark"] == "○"),
        "per_run": [{k: v for k, v in r.items() if k != "fp_list"} for r in runs],
        "per_v": per_v,
        "fp_candidates": [f for r in runs for f in r["fp_list"]],
    }


def fmt(x) -> str:
    return "-" if x is None or (isinstance(x, float) and math.isnan(x)) else str(x)


def to_markdown(res: dict) -> str:
    lines = [
        f"# AI 리뷰 평가 (회차 {res['runs']}{', 대조군' if res['clean'] else ''})",
        "",
        "| 지표 | 값 |",
        "|---|---|",
        f"| 평균 정밀도 | {fmt(res['mean_precision'])} |",
        f"| 평균 재현율 | {fmt(res['mean_recall'])} |",
        f"| 평균 재현율(리뷰 대상 안 V만, 분모 조정) | {fmt(res['mean_recall_in_scope'])} |",
        f"| 안정성(찾은 V의 회차 일치율 평균) | {fmt(res['stability'])} |",
        f"| 회차 일치율(모든 V, 못 찾음도 일치로 셈) | {fmt(res['agreement_all'])} |",
        f"| 모든 회차에서 찾은 V 수 | {res['all_runs_agree']} |",
        "",
        "| 회차 | 지적 | 맞은 지적 | 오탐 후보 | 정밀도 | 재현율 |",
        "|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(res["per_run"], start=1):
        lines.append(f"| {i} | {r['findings']} | {r['tp_findings']} | {r['fp_candidates']} | "
                     f"{fmt(r['precision'])} | {fmt(r['recall'])} |")
    lines += ["", "## 탐지 매트릭스 「로컬 LLM」 열 후보", "", "| V | 찾은 회차 | 기호 |", "|---|---|---|"]
    for vid, x in res["per_v"].items():
        lines.append(f"| {vid} | {x['hits']}/{x['runs']} | {x['mark']} |")
    lines += ["", "기호: ○ 모든 회차, △ 일부 회차, × 못 찾음, × 대상 밖 리뷰한 파일에 없던 V, - 코드로 볼 수 없는 V(분모에서 뺌).",
              "오탐 후보는 사람이 열어 보고 최종 판정합니다. 이 표만으로 차단 기준을 정하지 않습니다(11-06)."]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="AI 리뷰·분류 결과를 정답표와 대조합니다.")
    ap.add_argument("--answer-key", default="docs/answer-key.json")
    ap.add_argument("--runs", nargs="+", required=True, help="run-N.json 또는 SARIF 파일들(회차마다 하나)")
    ap.add_argument("--clean", action="store_true", help="고친 판(대조군) 결과. 모든 지적을 오탐 후보로 셉니다")
    ap.add_argument("--require-cwe", action="store_true")
    ap.add_argument("--drop-label", help="SARIF 입력에서 이 AI 라벨이 붙은 결과를 뺍니다(예: 오탐)")
    ap.add_argument("--md", help="마크다운 표 출력 파일")
    ap.add_argument("--json", dest="json_out", help="JSON 출력 파일")
    args = ap.parse_args(argv)

    key = json.loads(Path(args.answer_key).read_text(encoding="utf-8"))
    res = evaluate([Path(p) for p in args.runs], key, clean=args.clean,
                   require_cwe=args.require_cwe, drop_label=args.drop_label)
    md = to_markdown(res)
    if args.md:
        Path(args.md).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md).write_text(md, encoding="utf-8")
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
