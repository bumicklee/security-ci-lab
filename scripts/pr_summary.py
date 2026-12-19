#!/usr/bin/env python3
"""pr_summary.py: 합친 SARIF에서 PR 요약 댓글(마크다운)을 만듭니다(09-04).

--baseline에 기준 브랜치(main)의 합친 SARIF를 주면 거기 없던 결과(새 문제)만 남깁니다.
기준선은 도구와 관계없이 (도구, 규칙, 파일, 지문 또는 메시지 첫 줄)이 같으면 같은 결과로 봅니다.
줄 번호는 코드가 조금만 바뀌어도 움직이므로 비교에 쓰지 않습니다.
--baseline이 없으면 받은 결과를 모두 셉니다(Semgrep --baseline-commit처럼 앞 단계가 이미 거른 경우).
도구별·수준별로 세고, 자세한 표는 같은 도구·규칙·파일을 한 줄로 묶어 차단 대상(level=error)을 위에 둡니다.
규칙 ID에 policy/fix-links.json의 key가 낱말 단위로 들어 있거나 도구 이름이 tools에 있으면 「고치는 법」 링크를 붙입니다.
DAST 결과의 공격 값은 넣지 않습니다. 규칙·위치·메시지 첫 줄만 씁니다.
표준 라이브러리만 씁니다.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

MAX_ROWS = 20
LEVEL_ORDER = {"error": 0, "warning": 1, "note": 2, "none": 3}


def level_of(r, run):
    """결과 level, 없으면 규칙의 defaultConfiguration.level, 그것도 없으면 warning입니다."""
    if r.get("level"):
        return r["level"]
    rules = ((run.get("tool") or {}).get("driver") or {}).get("rules") or []
    for rule in rules:
        if rule.get("id") == r.get("ruleId"):
            return (rule.get("defaultConfiguration") or {}).get("level") or "warning"
    return "warning"


def results(sarif):
    for run in sarif.get("runs") or []:
        tool = ((run.get("tool") or {}).get("driver") or {}).get("name", "?")
        for r in run.get("results") or []:
            loc, uri = "", ""
            for l in r.get("locations") or []:
                pl = l.get("physicalLocation") or {}
                uri = (pl.get("artifactLocation") or {}).get("uri", "")
                line = (pl.get("region") or {}).get("startLine")
                loc = f"{uri}:{line}" if line else uri
                break
            msg = ((r.get("message") or {}).get("text") or "").splitlines()
            fp = r.get("partialFingerprints") or {}
            yield {
                "tool": tool,
                "rule": r.get("ruleId", "?"),
                "level": level_of(r, run),
                "loc": loc,
                "file": uri,
                "msg": (msg[0] if msg else "")[:120],
                "fp": fp.get("primaryLocationLineHash") or "",
            }


def identity(item):
    """기준선과 비교할 열쇠입니다. 지문이 있으면 지문, 없으면 메시지 첫 줄을 씁니다."""
    return (item["tool"].lower(), item["rule"], item["file"], item["fp"] or item["msg"])


def new_only(items, base_items):
    """기준선에 있던 결과를 뺀 목록을 돌려줍니다. 같은 열쇠가 여러 번이면 개수만큼 뺍니다."""
    left = Counter(identity(i) for i in base_items)
    out = []
    for i in items:
        k = identity(i)
        if left[k] > 0:
            left[k] -= 1
            continue
        out.append(i)
    return out


def word_in(key, text):
    """key가 text 안에 낱말 단위(앞뒤가 영문자·숫자가 아님)로 있는지 봅니다."""
    return re.search(r"(?<![a-z0-9])" + re.escape(key.lower()) + r"(?![a-z0-9])", text.lower()) is not None


def link_for(item, links):
    """규칙 ID만 봅니다. 메시지는 보지 않습니다(「path」 같은 낱말이 메시지에 흔해서 엉뚱한 링크가 붙었습니다)."""
    for l in links:
        keys = l.get("key") or []
        keys = [keys] if isinstance(keys, str) else keys
        tools = [t.lower() for t in l.get("tools") or []]
        if any(word_in(k, item["rule"]) for k in keys) or any(t in item["tool"].lower() for t in tools):
            return f"[{l['title']}]({l['url']})"
    return "-"


def group(items):
    """같은 수준·도구·규칙·파일을 한 줄로 묶습니다. 위치는 첫 결과, 건수는 묶인 수입니다."""
    groups = {}
    for i in items:
        k = (i["level"], i["tool"], i["rule"], i["file"])
        if k not in groups:
            groups[k] = dict(i, count=0)
        groups[k]["count"] += 1
    return list(groups.values())


def summarize(sarif, links, baseline=None):
    items = list(results(sarif))
    old = 0
    if baseline is not None:
        fresh = new_only(items, list(results(baseline)))
        old = len(items) - len(fresh)
        items = fresh
    by = Counter((i["tool"], i["level"]) for i in items)
    out = ["## 보안 검사 요약", ""]
    if baseline is not None:
        out += [f"기준선에 이미 있던 결과 {old}건은 빼고 새 결과만 셉니다.", ""]
    if not items:
        out += ["새로 찾은 문제가 없습니다.", ""]
        return "\n".join(out)
    blocking = sum(1 for i in items if i["level"] == "error")
    out += [f"전체 {len(items)}건, 그 가운데 차단 대상(error) {blocking}건입니다.", ""]
    out += ["| 도구 | 수준 | 건수 |", "|---|---|---|"]
    for (tool, level), n in sorted(by.items(), key=lambda x: (x[0][0], LEVEL_ORDER.get(x[0][1], 9))):
        out.append(f"| {tool} | {level} | {n} |")
    rows = sorted(group(items), key=lambda x: (LEVEL_ORDER.get(x["level"], 9), x["tool"], x["loc"]))
    out += ["", "| 수준 | 도구 | 규칙 | 위치 | 건수 | 고치는 법 |", "|---|---|---|---|---|---|"]
    for i in rows[:MAX_ROWS]:
        out.append(f"| {i['level']} | {i['tool']} | `{i['rule']}` | `{i['loc']}` | {i['count']} | {link_for(i, links)} |")
    if len(rows) > MAX_ROWS:
        out.append(f"\n나머지 {len(rows) - MAX_ROWS}줄은 code scanning 화면이나 out/merged.sarif에서 봅니다.")
    out += ["", "오탐이라고 판단하면 exceptions/에 만료일과 함께 적어 주세요(08-05)."]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sarif", required=True)
    ap.add_argument("--links", default="policy/fix-links.json")
    ap.add_argument("--output")
    ap.add_argument("--baseline", help="기준 브랜치의 합친 SARIF(선택). 여기 있던 결과는 빼고 새 결과만 씁니다")
    a = ap.parse_args(argv)
    if not Path(a.sarif).is_file():
        print(f"[오류] SARIF가 없습니다: {a.sarif}", file=sys.stderr)
        return 2
    if a.baseline and not Path(a.baseline).is_file():
        print(f"[오류] 기준선 SARIF가 없습니다: {a.baseline}", file=sys.stderr)
        return 2
    sarif = json.loads(Path(a.sarif).read_text(encoding="utf-8"))
    baseline = json.loads(Path(a.baseline).read_text(encoding="utf-8")) if a.baseline else None
    links = json.loads(Path(a.links).read_text(encoding="utf-8")).get("links", []) if Path(a.links).is_file() else []
    md = summarize(sarif, links, baseline)
    if a.output:
        Path(a.output).write_text(md, encoding="utf-8")
        print(f"[완료] {a.output}")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
