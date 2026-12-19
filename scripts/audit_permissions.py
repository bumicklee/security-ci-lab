#!/usr/bin/env python3
"""audit_permissions.py: 워크플로마다 permissions 선언을 표로 모읍니다(08-08).

YAML 파서 없이 줄 단위로 읽습니다(표준 라이브러리만 쓰기 위해서입니다).
그래서 흔한 모양(블록 형식, `permissions: {}`, `read-all`, `write-all`)만 알아봅니다.
판정: 선언 없음 → 「기본값 따름」, write-all 또는 write가 있으면 「쓰기 있음」.

고칠 것(종료 코드 1로 알림):
  - 「기본값 따름」: 파일에 permissions 선언이 하나도 없음. 저장소 설정의 기본 권한을 그대로 받습니다.
  - write-all: 워크플로나 잡이 모든 쓰기 권한을 받습니다.
  - 워크플로 최상위의 쓰기 권한: 모든 잡에 퍼집니다. 필요한 잡으로 내립니다.
잡에 둔 쓰기 권한(예: security-events: write)은 표에만 보이고 실패로 보지 않습니다. 사람이 이유를 확인합니다.
종료 코드: 0 고칠 것 없음, 1 고칠 것 있음, 2 경로 없음.
--report-only를 주면 고칠 것이 있어도 0으로 끝납니다(월간 보고처럼 표만 필요할 때).
"""
import argparse
import re
import sys
from pathlib import Path

WF_SUFFIX = (".yml", ".yaml")


def indent(line):
    return len(line) - len(line.lstrip(" "))


def parse_permissions(text):
    """(위치, 값) 목록을 돌려줍니다. 위치는 「워크플로」 또는 「잡 이름」입니다."""
    lines = text.splitlines()
    out = []
    job = None
    jobs_indent = None
    for i, line in enumerate(lines):
        s = line.split("#", 1)[0].rstrip()
        if not s.strip():
            continue
        ind = indent(s)
        if re.match(r"^jobs:\s*$", s):
            jobs_indent = 0
            continue
        if jobs_indent is not None and ind == 2 and re.match(r"^\s{2}[A-Za-z0-9_-]+:\s*$", s):
            job = s.strip()[:-1]
            continue
        m = re.match(r"^(\s*)permissions:\s*(.*)$", s)
        if not m:
            continue
        where = "워크플로" if ind == 0 else (job or "?")
        val = m.group(2).strip()
        if not val:
            items = []
            for nxt in lines[i + 1:]:
                n = nxt.split("#", 1)[0].rstrip()
                if not n.strip():
                    continue
                if indent(n) <= ind:
                    break
                items.append(n.strip())
            val = ", ".join(items) if items else "(비어 있음)"
        out.append((where, val))
    return out


def judge(val):
    v = val.replace(" ", "")
    if "write-all" in v or ":write" in v:
        return "쓰기 있음"
    if v in ("{}", "(비어 있음)"):
        return "권한 없음"
    return "읽기만"


def audit(paths):
    rows = []
    for root in paths:
        root = Path(root)
        files = [root] if root.is_file() else sorted(
            p for p in root.rglob("*") if p.suffix in WF_SUFFIX and p.is_file()
        )
        for f in files:
            text = f.read_text(encoding="utf-8")
            if not re.search(r"^jobs:", text, re.M):
                continue
            perms = parse_permissions(text)
            if not perms:
                rows.append((str(f), "-", "(선언 없음)", "기본값 따름"))
            for where, val in perms:
                rows.append((str(f), where, val, judge(val)))
    return rows


def problems(rows):
    """고칠 것만 (파일, 위치, 이유) 목록으로 돌려줍니다."""
    out = []
    for f, where, val, verdict in rows:
        if verdict == "기본값 따름":
            out.append((f, where, "permissions 선언 없음"))
        elif "write-all" in val.replace(" ", ""):
            out.append((f, where, "write-all"))
        elif where == "워크플로" and verdict == "쓰기 있음":
            out.append((f, where, "최상위 쓰기 권한(모든 잡에 퍼짐)"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="*", default=[".github/workflows"], help="워크플로 파일이나 폴더")
    ap.add_argument("--report-only", action="store_true", help="고칠 것이 있어도 종료 코드 0")
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    missing = [p for p in a.paths if not Path(p).exists()]
    if missing:
        print(f"[오류] 경로가 없습니다: {', '.join(missing)}", file=sys.stderr)
        return 2
    rows = audit(a.paths)
    print("| 파일 | 위치 | permissions | 판정 |")
    print("|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(r) + " |")
    n_default = sum(1 for r in rows if r[3] == "기본값 따름")
    n_write = sum(1 for r in rows if r[3] == "쓰기 있음")
    print(f"\n선언 없음 {n_default}곳, 쓰기 권한 {n_write}곳. 쓰기 권한은 이유가 적혀 있는지 봅니다.")
    probs = problems(rows)
    if not probs:
        print("[통과] 고칠 권한 선언이 없습니다.")
        return 0
    print(f"[실패] 고칠 권한 선언 {len(probs)}곳:")
    for f, where, why in probs:
        print(f"  - {f} ({where}): {why}")
    return 0 if a.report_only else 1


if __name__ == "__main__":
    sys.exit(main())
