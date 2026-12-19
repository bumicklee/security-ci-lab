#!/usr/bin/env python3
"""enrich_epss_kev.py: SCA 결과에 EPSS·KEV·도달 가능성을 붙여 우선순위 표를 만듭니다(04-05).

입력은 Trivy JSON(--format json) 또는 Grype JSON(-o json)입니다.
기본은 오프라인입니다. data/epss.json, data/kev.json 파일을 읽습니다.
--online을 주면 EPSS API와 CISA KEV 목록을 urllib로 받아 옵니다(make enrich ARGS=--online).
종료 코드: 0 완료, 2 입력 파일 없음, 3 --online에서 EPSS·KEV를 받지 못함(결과 파일을 쓰지 않음).
결과는 세 묶음(지금 고침, 이번 주기, 기록만)으로 나눈 마크다운입니다.
CVSS 점수 순서와 나란히 보여 주어 두 순서가 어떻게 다른지 비교합니다.
표준 라이브러리만 씁니다.
"""
import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

# 온라인 주소입니다. 응답 형식은 data/epss.json, data/kev.json과 같다고 가정합니다.
EPSS_API = "https://api.first.org/data/v1/epss"
KEV_URL = (
    "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
)
# EPSS 기준값입니다. 조직마다 정합니다. 여기 값은 실습용 예시입니다.
EPSS_THRESHOLD = 0.1

SEVERITY_ORDER = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "MODERATE": 2, "LOW": 1}


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def parse_trivy(data):
    """Trivy JSON의 Results[].Vulnerabilities[]를 공통 모양으로 바꿉니다."""
    out = []
    for result in data.get("Results") or []:
        for v in result.get("Vulnerabilities") or []:
            score = None
            for src in (v.get("CVSS") or {}).values():
                s = src.get("V3Score") or src.get("V40Score")
                if s is not None:
                    score = max(score or 0.0, float(s))
            aliases = [a for a in (v.get("VendorIDs") or []) if a]
            out.append({
                "id": v.get("VulnerabilityID", ""),
                "aliases": aliases,
                "package": v.get("PkgName", ""),
                "version": v.get("InstalledVersion", ""),
                "fixed": v.get("FixedVersion", ""),
                "severity": (v.get("Severity") or "").upper(),
                "cvss": score,
            })
    return out


def parse_grype(data):
    """Grype JSON의 matches[]를 공통 모양으로 바꿉니다."""
    out = []
    for m in data.get("matches") or []:
        v = m.get("vulnerability") or {}
        art = m.get("artifact") or {}
        score = None
        for c in v.get("cvss") or []:
            s = (c.get("metrics") or {}).get("baseScore")
            if s is not None:
                score = max(score or 0.0, float(s))
        aliases = [r.get("id") for r in m.get("relatedVulnerabilities") or [] if r.get("id")]
        fixed = ", ".join((v.get("fix") or {}).get("versions") or [])
        out.append({
            "id": v.get("id", ""),
            "aliases": aliases,
            "package": art.get("name", ""),
            "version": art.get("version", ""),
            "fixed": fixed,
            "severity": (v.get("severity") or "").upper(),
            "cvss": score,
        })
    return out


def parse_findings(data):
    if "Results" in data or "SchemaVersion" in data:
        return parse_trivy(data)
    if "matches" in data:
        return parse_grype(data)
    raise ValueError("Trivy JSON도 Grype JSON도 아닙니다")


def epss_map(data):
    """EPSS API 응답 모양({"data":[{"cve","epss","percentile"}]})을 사전으로 바꿉니다.

    API는 숫자를 문자열로 줍니다. float로 바꿉니다.
    """
    out = {}
    for row in data.get("data") or []:
        try:
            out[row["cve"]] = (float(row["epss"]), float(row.get("percentile", 0)))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def kev_set(data):
    """KEV 목록({"vulnerabilities":[{"cveID":…}]})에서 CVE ID 집합을 만듭니다."""
    return {v.get("cveID") for v in data.get("vulnerabilities") or [] if v.get("cveID")}


def vex_map(data):
    """OpenVEX 문서에서 (취약점 ID → 상태, 근거)를 만듭니다. 별칭도 같은 값으로 넣습니다."""
    out = {}
    for st in (data or {}).get("statements") or []:
        vul = st.get("vulnerability") or {}
        val = (st.get("status", ""), st.get("justification", ""))
        for name in [vul.get("name")] + list(vul.get("aliases") or []):
            if name:
                out[name] = val
    return out


def cve_ids(f):
    return [i for i in [f["id"]] + f["aliases"] if i.startswith("CVE-")]


def enrich(findings, epss, kev, vex):
    for f in findings:
        best = None
        for c in cve_ids(f):
            if c in epss and (best is None or epss[c][0] > best[0]):
                best = epss[c]
        f["epss"] = best[0] if best else None
        f["percentile"] = best[1] if best else None
        f["kev"] = any(c in kev for c in cve_ids(f))
        status = ""
        for i in [f["id"]] + f["aliases"]:
            if i in vex:
                status = vex[i][0]
                break
        f["vex"] = status
        f["bucket"] = bucket(f)
    return findings


def bucket(f):
    """세 묶음으로 나눕니다. 기준은 04-05 글의 예시 규칙입니다."""
    if f.get("vex") == "not_affected":
        return "기록만"
    if f.get("kev"):
        return "지금 고침"
    if f.get("epss") is not None and f["epss"] >= EPSS_THRESHOLD:
        return "지금 고침"
    return "이번 주기"


class OnlineError(Exception):
    """--online에서 EPSS나 KEV를 받지 못했을 때 냅니다."""


def fetch_online(cves):
    """--online일 때만 부릅니다. 하나라도 받지 못하면 OnlineError를 냅니다.

    빈 값으로 계속하면 모든 결과가 「이번 주기」로 가서 「급한 것이 없다」로 읽힙니다.
    그래서 조용히 넘어가지 않고 멈춥니다(종료 코드 3).
    """
    epss, kev = {}, set()
    if cves:
        q = urllib.parse.urlencode({"cve": ",".join(sorted(cves))})
        try:
            with urllib.request.urlopen(f"{EPSS_API}?{q}", timeout=20) as r:
                epss = epss_map(json.load(r))
        except Exception as e:
            raise OnlineError(f"EPSS를 받지 못했습니다: {e}") from e
    try:
        with urllib.request.urlopen(KEV_URL, timeout=30) as r:
            data = json.load(r)
    except Exception as e:
        raise OnlineError(f"KEV 목록을 받지 못했습니다: {e}") from e
    kev = kev_set(data)
    if not kev:
        # 빈 목록으로 대조하면 「겹치는 CVE 없음」이 조용히 통과합니다(01-04).
        raise OnlineError("KEV 목록이 비어 있습니다")
    return epss, kev


def fmt(x, nd=3):
    return "-" if x is None else f"{x:.{nd}f}"


def to_markdown(findings):
    lines = ["# 의존성 취약점 우선순위", ""]
    lines.append(f"EPSS 기준값 {EPSS_THRESHOLD}. KEV에 있거나 EPSS가 기준값 이상이면 「지금 고침」입니다.")
    lines.append("VEX에서 not_affected로 적은 것은 「기록만」입니다.")
    lines.append("")
    for name in ("지금 고침", "이번 주기", "기록만"):
        rows = [f for f in findings if f["bucket"] == name]
        rows.sort(key=lambda f: (-(f["epss"] or 0), -(f["cvss"] or 0)))
        lines.append(f"## {name} ({len(rows)}건)")
        lines.append("")
        if not rows:
            lines.append("없음")
            lines.append("")
            continue
        lines.append("| ID | 패키지 | 판 | 고친 판 | 심각도 | CVSS | EPSS | KEV | VEX |")
        lines.append("|---|---|---|---|---|---|---|---|---|")
        for f in rows:
            lines.append(
                f"| {f['id']} | {f['package']} | {f['version']} | {f['fixed'] or '-'} | "
                f"{f['severity'] or '-'} | {fmt(f['cvss'], 1)} | {fmt(f['epss'])} | "
                f"{'예' if f['kev'] else '아니오'} | {f['vex'] or '-'} |"
            )
        lines.append("")
    lines.append("## CVSS 순서와 비교")
    lines.append("")
    lines.append("| CVSS 순위 | ID | CVSS | 우리 묶음 |")
    lines.append("|---|---|---|---|")
    by_cvss = sorted(findings, key=lambda f: -(f["cvss"] or 0))
    for i, f in enumerate(by_cvss, 1):
        lines.append(f"| {i} | {f['id']} | {fmt(f['cvss'], 1)} | {f['bucket']} |")
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", required=True, help="Trivy 또는 Grype JSON")
    ap.add_argument("--epss", default="data/epss.json")
    ap.add_argument("--kev", default="data/kev.json")
    ap.add_argument("--reachability", help="OpenVEX 문서(선택)")
    ap.add_argument("--online", action="store_true", help="EPSS API와 KEV 목록을 네트워크로 받습니다")
    ap.add_argument("--output", help="마크다운을 쓸 파일. 없으면 표준 출력")
    a = ap.parse_args(argv)

    if not Path(a.input).is_file():
        print(f"[오류] 입력 파일이 없습니다: {a.input}", file=sys.stderr)
        return 2
    findings = parse_findings(load_json(a.input))
    if a.online:
        cves = {c for f in findings for c in cve_ids(f)}
        try:
            epss, kev = fetch_online(cves)
        except OnlineError as e:
            print(f"[오류] {e}. 결과 파일을 쓰지 않고 멈춥니다. 오프라인 파일로 돌리려면 --online을 빼세요.",
                  file=sys.stderr)
            return 3
    else:
        epss = epss_map(load_json(a.epss)) if Path(a.epss).is_file() else {}
        kev = kev_set(load_json(a.kev)) if Path(a.kev).is_file() else set()
    vex = vex_map(load_json(a.reachability)) if a.reachability and Path(a.reachability).is_file() else {}
    md = to_markdown(enrich(findings, epss, kev, vex))
    if a.output:
        Path(a.output).parent.mkdir(parents=True, exist_ok=True)
        Path(a.output).write_text(md, encoding="utf-8")
        print(f"[완료] {a.output}: {len(findings)}건")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
