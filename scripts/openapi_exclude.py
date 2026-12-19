#!/usr/bin/env python3
"""openapi_exclude.py: OpenAPI YAML에서 경로 하나를 지운 사본을 표준 출력으로 냅니다(06-09, 06-08).

ZAP API 스캔은 스펙에 적힌 경로를 실제로 부릅니다. 앱이 바깥으로 요청을 보내게 만들 수 있는 경로
(/api/images/fetch, V04)는 스캔용 사본에서 지웁니다. 원본 shop-api/openapi.yaml은 바꾸지 않습니다.
PyYAML 없이 들여쓰기로 찾습니다: paths: 아래에서 「  <경로>:」 줄부터 같은 들여쓰기의 다음 경로 전까지 지웁니다.
사용: python3 scripts/openapi_exclude.py shop-api/openapi.yaml /api/images/fetch > out/…/openapi.yaml
종료 코드: 0 성공, 1 경로를 못 찾음(스펙이 바뀌었는지 확인), 2 사용법 오류.
"""
import re
import sys


def exclude(text, path):
    lines = text.splitlines(keepends=True)
    out, skipping, indent, in_paths, found = [], False, None, False, False
    for line in lines:
        stripped = line.strip()
        cur = len(line) - len(line.lstrip(" "))
        if re.match(r"^paths:\s*$", line):
            in_paths = True
            out.append(line)
            continue
        if in_paths and stripped and cur == 0 and not stripped.startswith("#"):
            in_paths = False
        if skipping:
            if stripped and cur <= indent and not stripped.startswith("#"):
                skipping = False
            else:
                continue
        key = stripped.split(":", 1)[0].strip("'\"") if stripped.endswith(":") else None
        if in_paths and key == path:
            skipping, indent, found = True, cur, True
            continue
        out.append(line)
    return "".join(out), found


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    with open(args[0], encoding="utf-8") as f:
        text, found = exclude(f.read(), args[1])
    if not found:
        print(f"[실패] {args[1]} 경로를 {args[0]}에서 찾지 못했습니다.", file=sys.stderr)
        return 1
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
