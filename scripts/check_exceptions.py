#!/usr/bin/env python3
"""check_exceptions.py: 억제·예외 목록에서 만료일이 지난 항목을 찾습니다(08-05).

읽는 파일(있는 것만):
  - exceptions/exceptions.json: 만료를 지원하지 않는 도구용 우리 예외 목록
    (필수 키: id, tool, rule, reason, approver, expires)
  - exceptions/osv-scanner.toml: [[IgnoredVulns]]의 effectiveUntil
  - exceptions/.trivyignore: 줄 끝 exp:YYYY-MM-DD
만료가 지났거나 필수 키가 빠진 항목이 하나라도 있으면 종료 코드 1입니다.
Python 3.11 이상이 필요합니다. osv-scanner.toml을 읽는 tomllib가 3.11에 들어왔기 때문입니다.
더 낮은 판이면 종료 코드 2로 멈춥니다(만료 검사를 건너뛰고 통과하지 않게 하려는 것입니다).
표준 라이브러리만 씁니다.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

MIN_PYTHON = (3, 11)

REQUIRED = ("id", "tool", "rule", "reason", "approver", "expires")


def parse_date(value):
    """YYYY-MM-DD 문자열이나 date를 date로 바꿉니다."""
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    return dt.date.fromisoformat(str(value).strip())


def check_json(path, today):
    """우리 예외 목록을 검사해 (문제 목록, 항목 수)를 돌려줍니다."""
    problems = []
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    items = data.get("exceptions", [])
    for i, item in enumerate(items):
        label = item.get("id", f"#{i}")
        missing = [k for k in REQUIRED if not item.get(k)]
        if missing:
            problems.append(f"{path}: {label}: 필수 키 없음 {missing}")
            continue
        try:
            exp = parse_date(item["expires"])
        except ValueError:
            problems.append(f"{path}: {label}: 만료일 형식 오류 {item['expires']!r}")
            continue
        if exp < today:
            problems.append(f"{path}: {label}: 만료됨 {exp} (승인자 {item['approver']})")
    return problems, len(items)


def check_osv_toml(path, today):
    """osv-scanner.toml의 effectiveUntil을 검사합니다. 만료 키가 없는 항목도 알립니다."""
    import tomllib
    problems = []
    with open(path, "rb") as f:
        data = tomllib.load(f)
    items = list(data.get("IgnoredVulns", [])) + list(data.get("PackageOverrides", []))
    for item in items:
        label = item.get("id") or item.get("name") or "?"
        until = item.get("effectiveUntil")
        if until is None:
            problems.append(f"{path}: {label}: effectiveUntil 없음(만료 없는 예외)")
        elif parse_date(until) < today:
            # OSV-Scanner는 이 항목을 스스로 다시 보고합니다. 우리는 목록 정리를 요구합니다.
            problems.append(f"{path}: {label}: 만료됨 {parse_date(until)} (OSV-Scanner가 다시 보고함)")
    return problems, len(items)


TRIVY_EXP = re.compile(r"exp:(\d{4}-\d{2}-\d{2})")


def check_trivyignore(path, today):
    problems, count = [], 0
    for n, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        count += 1
        m = TRIVY_EXP.search(line)
        if not m:
            problems.append(f"{path}:{n}: {line}: exp: 없음(만료 없는 예외)")
        elif parse_date(m.group(1)) < today:
            problems.append(f"{path}:{n}: {line.split()[0]}: 만료됨 {m.group(1)}")
    return problems, count


def main(argv=None):
    if sys.version_info < MIN_PYTHON:
        print(f"[오류] Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} 이상이 필요합니다(tomllib). "
              f"지금 판: {sys.version.split()[0]}", file=sys.stderr)
        return 2
    ap = argparse.ArgumentParser(description="예외 만료일 검사")
    ap.add_argument("--dir", default="exceptions", help="예외 파일 폴더(기본 exceptions)")
    ap.add_argument("--today", help="기준 날짜 YYYY-MM-DD(시험용, 기본 오늘)")
    args = ap.parse_args(argv)
    today = parse_date(args.today) if args.today else dt.date.today()
    base = Path(args.dir)

    checks = [
        (base / "exceptions.json", check_json),
        (base / "osv-scanner.toml", check_osv_toml),
        (base / ".trivyignore", check_trivyignore),
    ]
    all_problems, total = [], 0
    for path, fn in checks:
        if path.exists():
            probs, n = fn(path, today)
            all_problems += probs
            total += n
            print(f"[읽음] {path}: 항목 {n}개, 문제 {len(probs)}개")
    if all_problems:
        print(f"\n기준일 {today}에 고칠 예외 {len(all_problems)}건:")
        for p in all_problems:
            print("  - " + p)
        return 1
    print(f"기준일 {today}: 예외 {total}개 모두 유효합니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
