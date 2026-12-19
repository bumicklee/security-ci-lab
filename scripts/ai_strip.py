#!/usr/bin/env python3
"""ai_strip.py: AI 리뷰에 보낼 코드에서 정답을 알려 주는 주석을 지웁니다. 줄 수는 그대로 둡니다.

11-05·11-06에서 씁니다. 실습 코드의 주석에는 「V12: …」, 「fixes/V12.patch」, 「V01과 같은 종류」처럼 정답이 적혀 있습니다.
모델이 이 주석을 읽으면 회사 코드보다 점수가 좋게 나옵니다. 그래서 리뷰 전에 이런 주석을 빈 줄로 바꿉니다.
줄을 지우지 않고 비우므로 docs/answer-key.json의 줄 범위가 그대로 맞습니다.

규칙:
  - 주석만 있는 줄이 이어진 묶음(같은 주석 기호) 가운데 한 줄이라도 단서가 있으면 그 묶음 전체를 빈 줄로 바꿉니다.
  - 코드 뒤에 붙은 주석에 단서가 있으면 주석 부분만 지웁니다(문자열 안의 // 는 건드리지 않습니다).
  - 단서: V 번호(V01~V99), fixes/ 경로, CWE 번호, GHSA 번호, 「취약」, 「같은 종류」, 「고침」, 글 번호(02-04 같은 NN-MM).
  - --rename-map을 주면 이름 바꾸기 변형 사본(11-06 4단계)도 만듭니다. 단어 경계로만 바꾸므로 줄 수는 그대로입니다.
표준 라이브러리만 씁니다.

예:
  python3 scripts/ai_strip.py --out-dir out/ai/src shop-api/routes/orders.js shop-api/app.js
  python3 scripts/ai_strip.py --out-dir out/ai/variant --rename-map ai/variant/rename-map.json shop-api/routes/products.js
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HINT = re.compile(
    r"\bV\d{2}\b|fixes/|CWE-\d+|GHSA-|취약|같은 종류|고침|(?<![\d.-])(?:0\d|1[0-2])-\d{2}(?![\d-])"
)

# 확장자별 한 줄 주석 기호. Dockerfile·YAML·Terraform·셸은 #, JS는 //, EJS·HTML은 따로 봅니다.
HASH_STYLE = {".yml", ".yaml", ".tf", ".sh", ".toml", ".py", ".cfg", ".conf"}


def has_hint(text: str) -> bool:
    return bool(HINT.search(text))


def comment_style(path: str) -> str:
    p = Path(path)
    if p.name == "Dockerfile" or p.name.startswith("Dockerfile.") or p.suffix in HASH_STYLE:
        return "#"
    if p.suffix in {".ejs", ".html", ".htm"}:
        return "ejs"
    if p.suffix in {".js", ".mjs", ".cjs", ".ts", ".java", ".go"}:
        return "//"
    return ""


def code_comment_start(line: str, marker: str) -> int:
    """문자열 밖에서 marker가 처음 나오는 위치. 없으면 -1."""
    quote = ""
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = ""
        elif ch in ("'", '"', "`"):
            quote = ch
        elif line.startswith(marker, i):
            return i
        i += 1
    return -1


def _is_comment_line(line: str, style: str) -> bool:
    s = line.strip()
    if not s:
        return False
    if style == "//":
        return s.startswith("//") or s.startswith("/*") or s.startswith("*")
    if style == "#":
        return s.startswith("#") and not s.startswith("#!")
    if style == "ejs":
        return (s.startswith("<%#") and s.endswith("%>")) or (s.startswith("<!--") and s.endswith("-->"))
    return False


def strip_hints(text: str, path: str) -> str:
    """정답 단서가 든 주석을 비운 글을 돌려줍니다. 줄 수와 줄 끝 개행은 그대로입니다."""
    style = comment_style(path)
    if not style:
        return text
    ends_nl = text.endswith("\n")
    lines = text.split("\n")
    if ends_nl:
        lines = lines[:-1]
    out = list(lines)
    i = 0
    while i < len(lines):
        if _is_comment_line(lines[i], style):
            j = i
            while j < len(lines) and _is_comment_line(lines[j], style):
                j += 1
            if any(has_hint(x) for x in lines[i:j]):
                for k in range(i, j):
                    out[k] = ""
            i = j
            continue
        line = lines[i]
        if style in ("//", "#"):
            pos = code_comment_start(line, style if style == "#" else "//")
            if pos > 0 and has_hint(line[pos:]):
                out[i] = line[:pos].rstrip()
        elif style == "ejs":
            out[i] = re.sub(r"<%#.*?%>|<!--.*?-->", lambda m: "" if has_hint(m.group(0)) else m.group(0), line)
        i += 1
    return "\n".join(out) + ("\n" if ends_nl else "")


def rename(text: str, mapping: dict) -> str:
    """이름을 단어 경계로만 바꿉니다. 긴 이름부터 바꿔 겹침을 막습니다."""
    for old in sorted(mapping, key=len, reverse=True):
        text = re.sub(rf"\b{re.escape(old)}\b", mapping[old], text)
    return text


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="정답 단서 주석을 비운 사본을 만듭니다(줄 수 유지).")
    ap.add_argument("files", nargs="+", help="LAB 루트 기준 파일 경로")
    ap.add_argument("--out-dir", required=True, help="사본을 둘 폴더. 원래 경로 구조를 그대로 씁니다")
    ap.add_argument("--rename-map", help="이름 바꾸기 표 JSON({\"옛 이름\": \"새 이름\"})")
    ap.add_argument("--keep-hints", action="store_true", help="주석은 그대로 두고 이름만 바꿉니다")
    args = ap.parse_args(argv)

    mapping = {}
    if args.rename_map:
        raw = json.loads(Path(args.rename_map).read_text(encoding="utf-8"))
        mapping = {k: v for k, v in raw.items() if not k.startswith("_")}
    out_root = Path(args.out_dir)
    changed = 0
    for f in args.files:
        src = Path(f)
        rel = Path(*[p for p in src.parts if p not in ("..", "/")])
        text = src.read_text(encoding="utf-8")
        new = text if args.keep_hints else strip_hints(text, f)
        if mapping:
            new = rename(new, mapping)
        if new.count("\n") != text.count("\n"):
            print(f"[멈춤] {f}: 줄 수가 바뀌었습니다. 정답표 줄 범위가 어긋납니다", file=sys.stderr)
            return 1
        target = out_root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(new, encoding="utf-8")
        diff = sum(1 for a, b in zip(text.split("\n"), new.split("\n")) if a != b)
        changed += diff
        print(f"[사본] {target} (바뀐 줄 {diff})")
    print(f"[안내] 바뀐 줄 모두 {changed}. 줄 수는 원본과 같습니다. 원본 파일은 건드리지 않았습니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
