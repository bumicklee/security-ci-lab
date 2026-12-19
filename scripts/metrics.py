#!/usr/bin/env python3
"""metrics.py: DefectDojo에서 내보낸 결과로 월간 보안 지표를 계산합니다(09-05).

입력은 DefectDojo findings API 응답 모양의 JSON입니다({"results":[…]}).
쓰는 필드: id, date, mitigated, active, false_p, risk_accepted, severity.
필드 이름은 실제 DefectDojo 판에서 다시 확인합니다. TODO(P2 확인)
- 수정까지 걸린 시간: 그달에 닫힌(mitigated) 결과의 (닫힌 날 - 생긴 날) 중앙값. 심각도별로도 나눕니다.
- 예외 비율·오탐 비율: 분모는 그달에 새로 생긴 결과입니다. 내보낸 범위가 달라도 값이 흔들리지 않습니다.
- 그달 말 열린 수와 가장 오래 열린 결과의 나이: 그달에 닫힌 것만 세면 오래 열린 결과가 빠지므로 함께 적습니다.
지표마다 「잘못 읽기 쉬운 점」을 함께 출력합니다.
표준 라이브러리만 씁니다.
"""
import argparse
import calendar
import json
import statistics
import sys
from datetime import date
from pathlib import Path

TTR = "수정까지 걸린 시간(중앙값)"
SEVERITIES = ("Critical", "High", "Medium", "Low", "Info")

CAVEATS = {
    TTR: "고친 것만 셉니다. 오래 열려 있는 문제는 빠지므로 실제보다 짧아 보입니다. 아래 두 줄과 함께 봅니다.",
    "그달 말 열린 수": "날짜 없이 닫힌 결과(active가 false이고 mitigated가 없는 오탐·위험 수용)는 뺍니다.",
    "가장 오래 열린 결과": "한 건의 나이입니다. 그 결과가 왜 열려 있는지 메모로 함께 적습니다.",
    "새로 생긴 수": "도구나 규칙을 더한 달에는 코드가 나빠지지 않아도 늘어납니다.",
    "예외 비율": "그달 새 결과 가운데 위험 수용 비율입니다. 낮다고 좋은 것은 아닙니다. 예외를 적지 않고 그냥 두면 낮아집니다.",
    "오탐 비율": "그달 새 결과 가운데 오탐 표시 비율입니다. 사람이 표시한 것만 셉니다. 아무도 보지 않으면 0으로 보입니다.",
}


def parse_day(s):
    if not s:
        return None
    return date.fromisoformat(str(s)[:10])


def in_month(d, month):
    return d is not None and d.strftime("%Y-%m") == month


def month_end(month):
    y, m = (int(x) for x in month.split("-"))
    return date(y, m, calendar.monthrange(y, m)[1])


def severity_of(f):
    s = str(f.get("severity") or "").strip().capitalize()
    return s if s in SEVERITIES else "(없음)"


def is_open_at(f, end):
    """그달 말(end)에 열려 있던 결과인지 봅니다."""
    opened = parse_day(f.get("date"))
    closed = parse_day(f.get("mitigated"))
    if opened is None or opened > end or f.get("false_p"):
        return False
    if closed is not None:
        return closed > end
    # mitigated가 없는데 active가 false면 날짜 없이 닫힌 결과(오탐·위험 수용)입니다.
    return f.get("active") is not False


def compute(findings, month, exceptions_count=None):
    """한 달(YYYY-MM)의 지표를 사전으로 돌려줍니다."""
    end = month_end(month)
    days = []
    by_sev = {}
    new_items = []
    for f in findings:
        opened = parse_day(f.get("date"))
        closed = parse_day(f.get("mitigated"))
        if in_month(opened, month):
            new_items.append(f)
        if closed and in_month(closed, month) and opened:
            d = (closed - opened).days
            days.append(d)
            by_sev.setdefault(severity_of(f), []).append(d)
    new = len(new_items)
    accepted = sum(1 for f in new_items if f.get("risk_accepted"))
    fp = sum(1 for f in new_items if f.get("false_p"))
    open_items = [f for f in findings if is_open_at(f, end)]
    oldest = max(((end - parse_day(f["date"])).days for f in open_items), default=None)
    sev_rows = []
    for sev in SEVERITIES + ("(없음)",):
        open_n = sum(1 for f in open_items if severity_of(f) == sev)
        fixed = by_sev.get(sev, [])
        if fixed or open_n:
            sev_rows.append((sev, statistics.median(fixed) if fixed else None, len(fixed), open_n))
    return {
        "기간": month,
        TTR: statistics.median(days) if days else None,
        "고친 수": len(days),
        "새로 생긴 수": new,
        "예외 비율": accepted / new if new else None,
        "오탐 비율": fp / new if new else None,
        "그달 말 열린 수": len(open_items),
        "가장 오래 열린 결과": oldest,
        "심각도별": sev_rows,
        "전체 결과 수": len(findings),
        "예외 파일 항목 수": exceptions_count,
    }


def to_markdown(m):
    def pct(x):
        return "-" if x is None else f"{x * 100:.1f}%"

    def days_text(x, n=None):
        if x is None:
            return "-"
        return f"{x}일" + (f" ({n}건 기준)" if n is not None else "")

    rows = [
        (TTR, days_text(m[TTR], m["고친 수"])),
        ("그달 말 열린 수", str(m["그달 말 열린 수"])),
        ("가장 오래 열린 결과", days_text(m["가장 오래 열린 결과"])),
        ("새로 생긴 수", str(m["새로 생긴 수"])),
        ("예외 비율", pct(m["예외 비율"])),
        ("오탐 비율", pct(m["오탐 비율"])),
    ]
    lines = [
        f"# 보안 지표 {m['기간']}",
        "",
        f"파일의 전체 결과 {m['전체 결과 수']}건 가운데 이 달에 해당하는 것으로 계산했습니다. "
        f"두 비율의 분모는 이 달에 새로 생긴 결과 {m['새로 생긴 수']}건입니다.",
        "",
    ]
    if m["예외 파일 항목 수"] is not None:
        lines += [f"exceptions/exceptions.json 항목 {m['예외 파일 항목 수']}개.", ""]
    lines += ["| 지표 | 값 | 잘못 읽기 쉬운 점 |", "|---|---|---|"]
    for k, v in rows:
        lines.append(f"| {k} | {v} | {CAVEATS[k]} |")
    lines += ["", "## 심각도별", "", "| 심각도 | 수정까지 걸린 시간(중앙값) | 고친 수 | 그달 말 열린 수 |", "|---|---|---|---|"]
    for sev, med, n, open_n in m["심각도별"]:
        lines.append(f"| {sev} | {days_text(med)} | {n} | {open_n} |")
    if not m["심각도별"]:
        lines.append("| - | - | 0 | 0 |")
    lines += ["", "건수가 적은 심각도의 중앙값은 한두 건에 크게 흔들립니다. 건수와 함께 읽습니다.", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--findings", required=True)
    ap.add_argument("--exceptions", help="exceptions/exceptions.json(선택)")
    ap.add_argument("--month", help="YYYY-MM. 없으면 결과에서 가장 최근 달")
    a = ap.parse_args(argv)
    if not Path(a.findings).is_file():
        print(f"[오류] 파일이 없습니다: {a.findings}", file=sys.stderr)
        return 2
    with open(a.findings, encoding="utf-8") as f:
        data = json.load(f)
    findings = data.get("results", data if isinstance(data, list) else [])
    month = a.month
    if not month:
        ds = [parse_day(f.get("mitigated")) or parse_day(f.get("date")) for f in findings]
        ds = [d for d in ds if d]
        month = max(ds).strftime("%Y-%m") if ds else date.today().strftime("%Y-%m")
    exc = None
    if a.exceptions and Path(a.exceptions).is_file():
        with open(a.exceptions, encoding="utf-8") as f:
            e = json.load(f)
        exc = len(e.get("exceptions", e if isinstance(e, list) else []))
    print(to_markdown(compute(findings, month, exc)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
