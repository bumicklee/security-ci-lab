#!/usr/bin/env python3
"""matrix.py: out/의 도구 결과로 탐지 매트릭스의 「실측」 표를 채웁니다(06-11, 10-02).

docs/detection-matrix.md의 「실측」 표(머리줄이 `| V | Semgrep CE | …`)를 찾아
칸마다 ○(잡음) 또는 ×(돌렸지만 못 잡음)를 적습니다. 결과 폴더가 없는 도구는 칸을 비워 둡니다.
ZAP 칸은 vmap.json에 그 V의 ZAP 규칙 ID가 없으면 -(판정할 규칙 ID 없음)를 적습니다.
×는 「보고서를 봤는데 없었다」, -는 「찾을 규칙 ID가 애초에 없다」입니다(06-11의 V12·V17).
「ZAP 능동」 칸은 능동 검사를 한 결과만 읽습니다: out/zap/full, out/zap/api의 안전 모드가 아닌 보고서,
out/zap/af의 능동 계획(full-staging·api) 보고서. 기본·인증 계획과 API 안전 모드 결과는 넣지 않습니다.
판정 단서는 scripts/vmap.json에 있습니다. 자동 판정은 출발점입니다.
글에 옮기기 전에 사람이 보고서를 열어 ○·×를 확인하고, 필요하면 △로 고칩니다.
표준 라이브러리만 씁니다.
"""
import argparse
import json
import re
import sys
from pathlib import Path

# 표의 칸 이름 → (out/ 아래 폴더들, 단서 종류)
TOOLS = {
    "Semgrep CE": (["semgrep"], "code"),
    "Opengrep": (["opengrep"], "code"),
    "CodeQL": (["codeql"], "code"),
    "Gitleaks": (["gitleaks"], "secret"),
    "npm audit": (["npm-audit"], "sca"),
    "OSV-Scanner": (["osv"], "sca"),
    "Trivy": (["trivy", "trivy-config"], "trivy"),
    "Grype": (["grype"], "grype"),
    "Hadolint": (["hadolint"], "config"),
    "Checkov": (["checkov"], "config"),
    "actionlint·zizmor": (["actionlint", "zizmor"], "config"),
    "ZAP 기본": (["zap/baseline"], "zap"),
    "ZAP 능동": (["zap/full", "zap/api", "zap/af"], "zap"),
    "Schemathesis": (["schemathesis"], "api"),
    "보안 단위 테스트": (["test-security"], "test"),
}
READ_SUFFIXES = {".sarif", ".json", ".ndjson", ".xml", ".txt", ".md", ".log", ".html"}

# 칸 이름 → {out/ 아래 폴더: 읽을 파일 이름 정규식}. 여기 없는 폴더는 모든 파일을 읽습니다.
# 「ZAP 능동」은 수동 결과가 섞이지 않게 능동 검사를 한 보고서만 읽습니다.
#   zap/api: make scan-zap-api가 report-<ZAP_API_MODE>.*로 씁니다. safe(-S, 수동만)는 뺍니다.
#   zap/af: AF 계획의 reportFile 이름입니다. full-staging.yaml은 full-report, api.yaml은 api-report입니다.
FILE_FILTERS = {
    "ZAP 능동": {
        "zap/api": re.compile(r"^report-(?!safe\b)"),
        "zap/af": re.compile(r"^(full|api)-report"),
    },
}


def load_records(folder, name_filter=None):
    """폴더의 결과 파일을 「결과 하나 = 글 한 덩어리」 목록으로 바꿉니다.

    SARIF는 결과마다 한 덩어리(규칙 ID, 메시지, 위치)로 나눕니다.
    그 밖의 파일은 파일 전체를 한 덩어리로 봅니다. *.redacted.*와 rec.sh 기록(.txt 종료 코드)은 뺍니다.
    name_filter(정규식)를 주면 파일 이름이 맞는 것만 읽습니다.
    """
    recs = []
    for p in sorted(Path(folder).rglob("*")):
        if not p.is_file() or p.suffix.lower() not in READ_SUFFIXES or ".redacted." in p.name:
            continue
        if name_filter is not None and not name_filter.search(p.name):
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        if p.suffix.lower() == ".txt" and text.strip().isdigit():
            continue
        if p.suffix.lower() == ".sarif":
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                recs.append(text)
                continue
            for run in data.get("runs") or []:
                for r in run.get("results") or []:
                    uris = [
                        ((loc.get("physicalLocation") or {}).get("artifactLocation") or {}).get("uri", "")
                        for loc in r.get("locations") or []
                    ]
                    msg = (r.get("message") or {}).get("text", "")
                    recs.append(" ".join([r.get("ruleId", ""), msg] + uris))
        else:
            recs.append(text)
    return recs


def has_any(text, words):
    low = text.lower()
    return any(w.lower() in low for w in words)


def detect(kind, hints, vid, recs):
    """한 칸의 ○·×를 정합니다. 단서가 없으면 ×입니다."""
    if kind == "code":
        h = hints.get("code")
        if not h:
            return False
        return any(has_any(t, h["paths"]) and has_any(t, h["keywords"]) for t in recs)
    if kind == "secret":
        return bool(hints.get("secret")) and any(has_any(t, hints["secret"]) for t in recs)
    if kind == "sca":
        return bool(hints.get("sca")) and any(
            re.search(r'["/@ ]' + re.escape(pkg) + r'["@ /]', t) for pkg in hints["sca"] for t in recs
        )
    if kind == "trivy":
        return detect("sca", hints, vid, recs) or detect("secret", hints, vid, recs) or \
            detect("config", hints, vid, recs) or detect("image", hints, vid, recs)
    if kind == "grype":
        return detect("sca", hints, vid, recs) or detect("image", hints, vid, recs)
    if kind == "config":
        return bool(hints.get("config")) and any(has_any(t, hints["config"]) for t in recs)
    if kind == "image":
        return bool(hints.get("image")) and any(has_any(t, hints["image"]) for t in recs)
    if kind == "zap":
        ids = hints.get("zap") or []
        return any(re.search(r'"?pluginid"?\s*[:=>]\s*"?' + re.escape(i) + r'\b', t, re.I) for i in ids for t in recs)
    if kind == "api":
        return bool(hints.get("api")) and any(has_any(t, hints["api"]) for t in recs)
    if kind == "test":
        if not hints.get("test"):
            return False
        pat = re.compile(r"^\s*FAIL\s+\S*" + re.escape(vid) + r"\b", re.M)
        return any(pat.search(t) for t in recs)
    return False


def find_table(lines):
    """「실측」 표의 머리줄 위치를 찾습니다. 「## 실측」 제목 아래 첫 표입니다."""
    start = None
    for i, line in enumerate(lines):
        if line.startswith("## ") and "실측" in line:
            start = i
        if start is not None and i > start and line.startswith("| V |"):
            return i
    return None


def fill(md_text, out_dir, vmap):
    lines = md_text.splitlines()
    h = find_table(lines)
    if h is None:
        raise ValueError("「## 실측」 아래에서 `| V |`로 시작하는 표를 찾지 못했습니다")
    cols = [c.strip() for c in lines[h].strip().strip("|").split("|")]
    cache = {}
    filled = 0
    i = h + 2
    while i < len(lines) and lines[i].startswith("| V"):
        cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
        vid = cells[0]
        hints = vmap.get(vid, {})
        for j, col in enumerate(cols[1:], 1):
            if col not in TOOLS:
                continue
            folders, kind = TOOLS[col]
            present = [f for f in folders if (Path(out_dir) / f).is_dir()]
            if not present:
                continue
            filters = FILE_FILTERS.get(col, {})
            key = (col, tuple(present))
            if key not in cache:
                cache[key] = [r for f in present for r in load_records(Path(out_dir) / f, filters.get(f))]
            if kind == "zap" and not hints.get("zap"):
                cells[j] = "-"
            else:
                cells[j] = "○" if detect(kind, hints, vid, cache[key]) else "×"
            filled += 1
        lines[i] = "| " + " | ".join(cells) + " |"
        i += 1
    return "\n".join(lines) + "\n", filled


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--matrix", default="docs/detection-matrix.md")
    ap.add_argument("--vmap", default=str(Path(__file__).with_name("vmap.json")))
    ap.add_argument("--write", help="결과를 쓸 파일. 없으면 표준 출력")
    a = ap.parse_args(argv)
    vmap = json.loads(Path(a.vmap).read_text(encoding="utf-8"))["vulns"]
    text, n = fill(Path(a.matrix).read_text(encoding="utf-8"), a.out_dir, vmap)
    if a.write:
        Path(a.write).parent.mkdir(parents=True, exist_ok=True)
        Path(a.write).write_text(text, encoding="utf-8")
        print(f"[완료] {a.write}: 칸 {n}개를 채웠습니다. 사람이 보고서와 대조해 확인합니다.")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
