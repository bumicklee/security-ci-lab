#!/usr/bin/env python3
"""check_pins.py: 도구 참조가 다이제스트·커밋 SHA로 고정됐는지 점검합니다(05-07, 08-08).

찾는 것:
  - tools.lock: image 줄의 다이제스트가 TODO이거나 비어 있음
  - 워크플로(.github/workflows, ci/*.yml): uses: 가 40자리 SHA가 아님(태그만), SHA 자리표시(0000…, TODO)
  - 컨테이너 참조(FROM, image:, docker://, Jenkinsfile image '…'): @sha256: 다이제스트 없음, latest 태그
  - 침해 이력이 있는 Trivy 판(v0.69.4, Docker Hub 0.69.5·0.69.6)과 trivy-action 옛 태그(0.0.1~0.34.2).
    「태그@sha256:」처럼 다이제스트를 붙여도 태그가 침해된 판이면 실패입니다
  - .pre-commit-config.yaml: 외부 훅 저장소의 rev가 40자리 커밋 SHA가 아님(태그만)
  - 자기 이미지(127.0.0.1:5000/…)의 다이제스트 자리표시 sha256:SET-IN-05-06은 「배포 때 채움」으로 넘깁니다.
    latest 태그는 자기 이미지여도 실패입니다(V22)
보지 않는 것: 액션 안에서 다시 부르는 액션·이미지(전이 참조). 액션 내용을 받아 와야 해서 이 스크립트 범위 밖입니다(05-07).
결과를 「참조, 위치, 종류, 판정」 표로 출력하고, 문제가 있으면 종료 코드 1입니다.
표준 라이브러리만 씁니다.
"""
import argparse
import re
import sys
from pathlib import Path

SHA40 = re.compile(r"^[0-9a-f]{40}$")
USES = re.compile(r"^\s*-?\s*uses:\s*['\"]?([^'\"\s#]+)['\"]?\s*(#.*)?$")
IMAGE_KEY = re.compile(r"^\s*-?\s*(?:image|docker_name):\s*['\"]?([^'\"\s#]+)['\"]?")
FROM = re.compile(r"^\s*FROM\s+(?:--platform=\S+\s+)?(\S+)", re.IGNORECASE)
JENKINS_IMAGE = re.compile(r"image\s+['\"]([^'\"]+)['\"]")
DOCKER_URI = re.compile(r"docker://([^\s'\"]+)")
COMPROMISED_TRIVY = {"0.69.4", "v0.69.4", "0.69.5", "0.69.6"}
PRECOMMIT_REV = re.compile(r"^\s*rev:\s*['\"]?([^'\"\s#]+)")
PRECOMMIT_REPO = re.compile(r"^\s*-\s*repo:\s*['\"]?([^'\"\s#]+)")
# 이 저장소가 직접 빌드해 올리는 이미지. 다이제스트는 05-06에서 각자 채웁니다.
SELF_IMAGE_PREFIXES = ("127.0.0.1:5000/",)
SELF_DIGEST_PLACEHOLDER = "sha256:SET-IN-05-06"


def version_tuple(tag):
    nums = re.findall(r"\d+", tag)
    return tuple(int(n) for n in nums[:3]) if nums else ()


def classify_image(ref):
    """컨테이너 참조를 (종류, 문제 또는 None)으로 판정합니다."""
    if "@sha256:" in ref:
        name_tag = ref.split("@", 1)[0]
        last = name_tag.rsplit("/", 1)[-1]
        if "trivy" in name_tag and ":" in last and last.rsplit(":", 1)[1].lstrip("v") in {t.lstrip("v") for t in COMPROMISED_TRIVY}:
            return "digest", f"침해된 Trivy 판 {last.rsplit(':', 1)[1]}입니다. 다이제스트가 있어도 쓰지 않습니다"
        if ref.startswith(SELF_IMAGE_PREFIXES) and ref.endswith("@" + SELF_DIGEST_PLACEHOLDER):
            return "자기 이미지(05-06에서 채움)", None
        if "TODO" in ref:
            return "digest(자리표시)", "다이제스트가 TODO입니다"
        return "digest", None
    if ref.startswith(("$", "${", "security-ci-lab/")) or ref in ("scratch",):
        return "변수", None
    tag = ref.rsplit(":", 1)[1] if ":" in ref.rsplit("/", 1)[-1] else "latest"
    if "trivy" in ref and tag.lstrip("v") in {t.lstrip("v") for t in COMPROMISED_TRIVY}:
        return "tag", f"침해된 Trivy 판 {tag}"
    if tag == "latest":
        return "tag(latest)", "latest 태그입니다. 다이제스트로 고정하세요"
    return "tag", "태그만 있습니다. @sha256: 다이제스트를 붙이세요"


def classify_uses(ref, comment):
    """uses: 참조를 판정합니다."""
    if ref.startswith("./"):
        return "local", None
    if ref.startswith("docker://"):
        return classify_image(ref[len("docker://"):])
    if "@" not in ref:
        return "없음", "@판 표시가 없습니다"
    name, at = ref.rsplit("@", 1)
    if SHA40.match(at):
        if set(at) == {"0"} or (comment and "TODO" in comment):
            return "sha(자리표시)", "SHA 자리표시입니다. P2에서 실제 SHA로 바꾸세요"
        return "sha", None
    if name.endswith("trivy-action") and not at.startswith("v"):
        v = version_tuple(at)
        if v and v <= (0, 34, 2):
            return "tag", f"침해 기간에 강제 푸시된 trivy-action 태그 {at}입니다"
    return "tag", "태그만 있습니다. 커밋 SHA로 고정하세요(또는 actions.lock)"


def scan_tools_lock(path):
    findings = []
    for n, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if raw.lstrip().startswith("#") or "|" not in raw:
            continue
        cols = [c.strip() for c in raw.split("|")]
        if len(cols) < 5:
            continue
        key, kind, image, tag, digest = cols[:5]
        ref = f"{image}:{tag}"
        if kind == "image":
            if "TODO" in digest or not digest.startswith("sha256:"):
                findings.append((ref, f"{path}:{n}", "digest(자리표시)", "tools.lock 다이제스트가 TODO입니다"))
            else:
                findings.append((ref, f"{path}:{n}", "digest", None))
        if "trivy" in key and tag in COMPROMISED_TRIVY:
            findings.append((ref, f"{path}:{n}", "tag", f"침해된 Trivy 판 {tag}"))
    return findings


def scan_text_file(path):
    findings = []
    is_workflow = path.suffix in (".yml", ".yaml")
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.split("#", 1)[0]
        m = USES.match(raw)
        if m:
            kind, prob = classify_uses(m.group(1), m.group(2))
            findings.append((m.group(1), f"{path}:{n}", kind, prob))
            continue
        if raw.lstrip().startswith("#"):
            continue
        for rx in (FROM, IMAGE_KEY) if is_workflow or path.name.startswith("Dockerfile") else (FROM,):
            mm = rx.match(line)
            if mm:
                ref = mm.group(1)
                if rx is FROM and ref.lower() in stage_names(path):
                    continue
                kind, prob = classify_image(ref)
                findings.append((ref, f"{path}:{n}", kind, prob))
        if path.name == "Jenkinsfile":
            for mm in JENKINS_IMAGE.finditer(line):
                kind, prob = classify_image(mm.group(1))
                findings.append((mm.group(1), f"{path}:{n}", kind, prob))
        for mm in DOCKER_URI.finditer(line):
            kind, prob = classify_image(mm.group(1))
            findings.append((mm.group(1), f"{path}:{n}", kind, prob))
    return findings


def scan_precommit(path):
    """.pre-commit-config.yaml의 외부 훅 저장소 rev가 커밋 SHA인지 봅니다. local·meta는 넘깁니다."""
    findings = []
    repo = None
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = PRECOMMIT_REPO.match(raw)
        if m:
            repo = m.group(1)
            continue
        m = PRECOMMIT_REV.match(raw)
        if m and repo and repo not in ("local", "meta"):
            rev = m.group(1)
            ref = f"{repo}@{rev}"
            if SHA40.match(rev):
                findings.append((ref, f"{path}:{n}", "sha", None))
            else:
                findings.append((ref, f"{path}:{n}", "tag", "pre-commit rev가 태그입니다. 커밋 SHA로 고정하세요(# frozen: 태그 주석)"))
    return findings


def stage_names(path):
    names = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*FROM\s+\S+\s+AS\s+(\S+)", raw, re.IGNORECASE)
        if m:
            names.add(m.group(1).lower())
    return names


def collect(root, only=None):
    root = Path(root)
    files = []
    if only in (None, "workflows"):
        for d in (root / ".github" / "workflows", root / "ci"):
            if d.exists():
                files += sorted(p for p in d.rglob("*") if p.is_file() and (p.suffix in (".yml", ".yaml") or p.name == "Jenkinsfile"))
    if only in (None, "images"):
        files += sorted(p for p in root.rglob("Dockerfile*") if "node_modules" not in p.parts and "out" not in p.parts)
        for sub in ("deploy", "shop-api"):
            d = root / sub
            if d.exists():
                files += sorted(p for p in d.rglob("*.y*ml") if "node_modules" not in p.parts and p.name != "openapi.yaml")
    findings = []
    if only in (None, "workflows") and (root / ".pre-commit-config.yaml").exists():
        findings += scan_precommit(root / ".pre-commit-config.yaml")
    if only in (None, "images") and (root / "tools.lock").exists():
        findings += scan_tools_lock(root / "tools.lock")
    seen = set()
    for f in files:
        if f in seen:
            continue
        seen.add(f)
        findings += scan_text_file(f)
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(description="도구 고정 점검")
    ap.add_argument("--root", default=".")
    ap.add_argument("--only", choices=["workflows", "images"], help="한 묶음만 검사")
    ap.add_argument("--all-rows", action="store_true", help="문제없는 참조도 표에 넣기")
    args = ap.parse_args(argv)

    findings = collect(args.root, args.only)
    problems = [f for f in findings if f[3]]
    print("| 참조 | 위치 | 종류 | 판정 |")
    print("|---|---|---|---|")
    for ref, loc, kind, prob in findings:
        if prob or args.all_rows:
            print(f"| `{ref}` | {loc} | {kind} | {prob or '고정됨'} |")
    kinds = {}
    for _, _, kind, _ in findings:
        kinds[kind] = kinds.get(kind, 0) + 1
    print("\n종류별 수: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())))
    if problems:
        print(f"[실패] 고정이 필요한 참조 {len(problems)}건")
        return 1
    print("[통과] 모든 참조가 고정돼 있습니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
