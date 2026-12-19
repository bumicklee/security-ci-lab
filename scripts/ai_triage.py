#!/usr/bin/env python3
"""ai_triage.py: SAST SARIF 결과마다 로컬 LLM에 「진짜·의심·오탐」을 묻고, 답을 SARIF properties에 붙입니다.

11-02(SAST 결과를 LLM으로 거르기)에서 쓰고, 11-06 평가(scripts/ai_eval.py)가 결과를 읽습니다.
원칙(기획안 11부): 원래 결과는 지우지 않고 level도 바꾸지 않습니다. 라벨은 권고(advisory)일 뿐입니다.
주소는 로컬(127.0.0.1·localhost·ollama)만 받습니다. 다른 주소는 --allow-remote를 줘야 하며 [선택: 외부 전송] 랩에서만 씁니다.
--dry-run은 네트워크 없이 시험 자료(--fixture)의 답을 씁니다. 표준 라이브러리만 씁니다.

예:
  python3 scripts/ai_triage.py --sarif out/semgrep/semgrep.sarif --out out/ai/semgrep.triaged.sarif --runs 3
  python3 scripts/ai_triage.py --sarif scripts/testdata/semgrep.sarif --out /tmp/x.sarif --dry-run \\
      --fixture scripts/testdata/ai/triage-fixture.json
  python3 scripts/ai_triage.py --verify-lock ai/ai.lock
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

LABELS = ("진짜", "의심", "오탐")
FAIL_LABEL = "판정 실패"
PROPERTY_KEY = "aiTriage"
LOCAL_HOSTS = {"127.0.0.1", "localhost", "ollama", "::1"}
DEFAULT_ENDPOINT = "http://127.0.0.1:11434/v1"
DEFAULT_MODEL = "qwen2.5-coder:7b"
DEFAULT_PROMPT = "ai/prompts/triage.md"

# 코드 조각을 모델에 보내기 전에 키처럼 보이는 값을 가립니다. 가짜 키라도 습관으로 가립니다.
SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{12,}"),
    re.compile(r"(?i)((?:secret|password|passwd|token|api[_-]?key|access[_-]?key)[\w-]*\s*[:=]\s*)(['\"])[^'\"]{6,}\2"),
    re.compile(r"FAKE-[A-Za-z0-9._-]{6,}"),
]

Asker = Callable[[list], dict]


# ---------------------------------------------------------------------------
# 안전 장치
# ---------------------------------------------------------------------------

def check_endpoint(url: str, allow_remote: bool = False) -> str:
    """주소가 로컬 범위인지 확인합니다. 밖이면 ValueError를 던집니다."""
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError(f"LLM 주소 형식이 아닙니다: {url}")
    if p.hostname not in LOCAL_HOSTS and not allow_remote:
        raise ValueError(
            f"LLM 주소 {p.hostname}는 로컬 범위 밖입니다. 외부 전송 랩이면 --allow-remote를 주고, 보내는 코드를 먼저 확인하세요."
        )
    return url.rstrip("/")


def redact(text: str) -> str:
    """키처럼 보이는 값을 <가림>으로 바꿉니다."""
    out = SECRET_PATTERNS[0].sub("<가림>", text)
    out = SECRET_PATTERNS[1].sub(lambda m: f"{m.group(1)}{m.group(2)}<가림>{m.group(2)}", out)
    out = SECRET_PATTERNS[2].sub("<가림>", out)
    return out


def sha256_file(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# SARIF 읽기
# ---------------------------------------------------------------------------

def result_location(result: dict) -> tuple[str, int | None]:
    try:
        phys = result["locations"][0]["physicalLocation"]
        uri = phys["artifactLocation"]["uri"]
    except (KeyError, IndexError, TypeError):
        return "", None
    line = (phys.get("region") or {}).get("startLine")
    return uri, line if isinstance(line, int) else None


def read_snippet(src_root: Path, uri: str, line: int | None, context: int = 6) -> str:
    """결과 줄 앞뒤 context줄을 줄 번호와 함께 돌려줍니다. 파일이 없으면 빈 글자."""
    rel = uri[len("file://"):] if uri.startswith("file://") else uri
    path = (src_root / rel).resolve()
    try:
        path.relative_to(src_root.resolve())
    except ValueError:
        return ""  # 저장소 밖 파일은 읽지 않습니다.
    if not path.is_file():
        return ""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if line is None:
        start, end = 1, min(len(lines), context * 2)
    else:
        start, end = max(1, line - context), min(len(lines), line + context)
    return "\n".join(f"{n:4d}| {lines[n - 1]}" for n in range(start, end + 1))


def build_messages(system_prompt: str, result: dict, snippet: str) -> list:
    uri, line = result_location(result)
    rule = result.get("ruleId", "")
    msg = (result.get("message") or {}).get("text", "")
    user = (
        f"도구 규칙: {rule}\n파일: {uri}\n줄: {line}\n도구 메시지: {msg}\n\n"
        f"코드 조각(줄 번호| 코드):\n```\n{redact(snippet) or '(코드를 찾지 못함)'}\n```"
    )
    return [{"role": "system", "content": system_prompt}, {"role": "user", "content": user}]


# ---------------------------------------------------------------------------
# 모델 호출
# ---------------------------------------------------------------------------

def chat(endpoint: str, model: str, messages: list, *, temperature: float = 0, seed: int = 7,
         timeout: int = 180, opener=urllib.request.urlopen) -> dict:
    """OpenAI 호환 /chat/completions를 한 번 부릅니다. {'content': str, 'usage': dict}를 돌려줍니다."""
    body = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "seed": seed,
        "stream": False,
        # TODO(P2 확인): Ollama OpenAI 호환 API가 response_format json_object를 받는지
        "response_format": {"type": "json_object"},
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{endpoint}/chat/completions", data=body, method="POST",
        headers={"content-type": "application/json"},
    )
    with opener(req, timeout=timeout) as res:
        data = json.loads(res.read().decode("utf-8"))
    content = data["choices"][0]["message"]["content"]
    return {"content": content if isinstance(content, str) else "", "usage": data.get("usage") or {}}


def extract_json(text: str):
    """모델 답에서 첫 JSON 객체를 꺼냅니다. 코드 블록으로 감싼 답도 받습니다. 없으면 None."""
    if not isinstance(text, str):
        return None
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[start:i + 1])
                    except json.JSONDecodeError:
                        break
        start = text.find("{", start + 1)
    return None


def parse_label(content: str) -> dict:
    """모델 답을 {label, reason, evidence_lines}로 바꿉니다. 형식이 틀리면 「판정 실패」."""
    obj = extract_json(content)
    if not isinstance(obj, dict) or obj.get("label") not in LABELS:
        return {"label": FAIL_LABEL, "reason": "모델 답이 약속한 JSON 형식이 아닙니다", "evidence_lines": []}
    lines = obj.get("evidence_lines")
    lines = [n for n in lines if isinstance(n, int)] if isinstance(lines, list) else []
    reason = obj.get("reason") if isinstance(obj.get("reason"), str) else ""
    return {"label": obj["label"], "reason": reason[:500], "evidence_lines": lines[:20]}


def majority(labels: list[str]) -> tuple[str, float]:
    """회차별 라벨에서 다수 라벨과 일치율을 구합니다. 동률이면 「의심」."""
    if not labels:
        return FAIL_LABEL, 0.0
    counts = Counter(labels).most_common()
    top, n = counts[0]
    if len(counts) > 1 and counts[1][1] == n:
        top = "의심"
    return top, round(n / len(labels), 3)


# ---------------------------------------------------------------------------
# 분류
# ---------------------------------------------------------------------------

def triage_sarif(sarif: dict, ask: Asker, *, system_prompt: str, src_root: Path, runs: int = 1,
                 context: int = 6, max_results: int = 0, meta: dict | None = None) -> dict:
    """SARIF 사본에 라벨을 붙여 돌려줍니다. 결과 수와 level은 그대로 둡니다."""
    out = copy.deepcopy(sarif)
    meta = dict(meta or {})
    done = 0
    for run in out.get("runs", []):
        run.setdefault("properties", {})[PROPERTY_KEY] = {
            **meta, "runs": runs, "advisory": True,
            "note": "AI 라벨은 권고입니다. 결과를 지우거나 level을 바꾸지 않습니다(11-02).",
        }
        for result in run.get("results", []):
            if max_results and done >= max_results:
                break
            uri, line = result_location(result)
            snippet = read_snippet(src_root, uri, line, context)
            messages = build_messages(system_prompt, result, snippet)
            answers = []
            for _ in range(max(1, runs)):
                try:
                    reply = ask(messages)
                    answers.append(parse_label(reply.get("content", "")))
                except (urllib.error.URLError, TimeoutError, OSError, KeyError, ValueError) as exc:
                    answers.append({"label": FAIL_LABEL, "reason": f"호출 실패: {exc}", "evidence_lines": []})
            labels = [a["label"] for a in answers]
            final, agreement = majority(labels)
            first = next((a for a in answers if a["label"] == final), answers[0])
            result.setdefault("properties", {})[PROPERTY_KEY] = {
                "label": final,
                "reason": first["reason"],
                "evidenceLines": first["evidence_lines"],
                "labels": labels,
                "agreement": agreement,
                "advisory": True,
            }
            done += 1
    return out


def fixture_asker(fixture: dict) -> Asker:
    """시험 자료에서 답을 찾습니다. 키는 「규칙ID|파일|줄」, 「규칙ID」, 「*」 순서로 봅니다."""
    def ask(messages: list) -> dict:
        user = messages[-1]["content"]
        rule = re.search(r"도구 규칙: (.*)", user)
        uri = re.search(r"파일: (.*)", user)
        line = re.search(r"줄: (.*)", user)
        keys = []
        if rule and uri and line:
            keys.append(f"{rule.group(1).strip()}|{uri.group(1).strip()}|{line.group(1).strip()}")
        if rule:
            keys.append(rule.group(1).strip())
        keys.append("*")
        for k in keys:
            if k in fixture:
                val = fixture[k]
                return {"content": val if isinstance(val, str) else json.dumps(val, ensure_ascii=False), "usage": {}}
        return {"content": "", "usage": {}}
    return ask


def live_asker(endpoint: str, model: str, timeout: int) -> Asker:
    def ask(messages: list) -> dict:
        return chat(endpoint, model, messages, timeout=timeout)
    return ask


# ---------------------------------------------------------------------------
# ai.lock 확인
# ---------------------------------------------------------------------------

BOM_NAME = "ml-bom.cdx.json"
BOM_KINDS = ("model", "prompt")  # ML-BOM에 꼭 있어야 하는 ai.lock 줄의 종류


def bom_key(bom_ref: str) -> str:
    """ML-BOM의 bom-ref를 ai.lock 키로 바꿉니다. model-<키>, runtime-<키>, 그 밖은 그대로."""
    for prefix in ("model-", "runtime-"):
        if bom_ref.startswith(prefix):
            return bom_ref[len(prefix):]
    return bom_ref


def plain_digest(value: str) -> str:
    """「sha256:abc」와 「abc」를 같은 값으로 봅니다."""
    v = (value or "").strip()
    return v.split(":", 1)[1] if v.lower().startswith("sha256:") else v


def verify_bom(bom_path: Path, lock_rows: dict) -> list[str]:
    """ML-BOM의 SHA-256 값이 ai.lock 다이제스트와 같은지, 모델·프롬프트 줄이 ML-BOM에 다 있는지 봅니다(11-10)."""
    try:
        bom = json.loads(bom_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"ML-BOM을 읽지 못했습니다 ({bom_path}: {exc})"]
    problems, seen = [], set()
    for comp in bom.get("components", []) if isinstance(bom, dict) else []:
        key = bom_key(str(comp.get("bom-ref", "")))
        if key not in lock_rows:
            continue
        seen.add(key)
        sha = next((h.get("content", "") for h in comp.get("hashes", []) or []
                    if str(h.get("alg", "")).upper() == "SHA-256"), "")
        if plain_digest(sha) != plain_digest(lock_rows[key][1]):
            problems.append(f"{key}: ML-BOM 해시와 ai.lock 다이제스트가 다릅니다 ({BOM_NAME})")
    for key, (kind, _digest) in lock_rows.items():
        if kind in BOM_KINDS and key not in seen:
            problems.append(f"{key}: ML-BOM에 이 {kind} 항목이 없습니다 ({BOM_NAME})")
    return problems


def verify_lock(lock_path: Path, root: Path) -> list[str]:
    """ai.lock에서 TODO 다이제스트와 프롬프트 해시 불일치를 찾습니다.
    ai.lock 옆에 ml-bom.cdx.json이 있으면 그 해시가 ai.lock과 같은지 함께 봅니다."""
    problems = []
    rows = {}
    for raw in lock_path.read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        cols = [c.strip() for c in raw.split("|")]
        if len(cols) < 5:
            problems.append(f"칸 수가 모자랍니다: {raw}")
            continue
        key, kind, name, _tag, digest = cols[:5]
        rows[key] = (kind, digest)
        if kind == "prompt":
            path = root / name
            if not path.is_file():
                problems.append(f"{key}: 프롬프트 파일 없음 {name}")
            elif sha256_file(path) != digest:
                problems.append(f"{key}: 프롬프트 해시가 다릅니다. 프롬프트를 바꿨다면 ai.lock도 바꿉니다 ({name})")
        elif "TODO" in digest:
            problems.append(f"{key}: 다이제스트가 아직 TODO입니다 ({name})")
    bom_path = lock_path.parent / BOM_NAME
    if bom_path.is_file():
        problems.extend(verify_bom(bom_path, rows))
    return problems


# ---------------------------------------------------------------------------
# 진입점
# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="SARIF 결과에 로컬 LLM 분류 라벨을 붙입니다(권고).")
    ap.add_argument("--sarif", help="입력 SARIF")
    ap.add_argument("--out", help="출력 SARIF")
    ap.add_argument("--src-root", default=".", help="SARIF uri의 기준 폴더(기본: 현재 폴더)")
    ap.add_argument("--endpoint", default=os.environ.get("AI_ENDPOINT", DEFAULT_ENDPOINT))
    ap.add_argument("--model", default=os.environ.get("AI_MODEL", DEFAULT_MODEL))
    ap.add_argument("--prompt", default=DEFAULT_PROMPT)
    ap.add_argument("--runs", type=int, default=1, help="같은 결과를 몇 번 물을지(안정성, 11-06)")
    ap.add_argument("--context-lines", type=int, default=6)
    ap.add_argument("--max-results", type=int, default=0, help="0이면 모두")
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--dry-run", action="store_true", help="네트워크 없이 --fixture의 답을 씁니다")
    ap.add_argument("--fixture", help="--dry-run에서 쓸 답 JSON")
    ap.add_argument("--allow-remote", action="store_true", help="[선택: 외부 전송] 로컬 밖 주소 허용")
    ap.add_argument("--verify-lock", metavar="AI_LOCK", help="ai.lock의 TODO와 프롬프트 해시만 확인하고 끝냅니다")
    args = ap.parse_args(argv)

    if args.verify_lock:
        problems = verify_lock(Path(args.verify_lock), Path("."))
        for p in problems:
            print(f"[확인 필요] {p}")
        print(f"[ai.lock] 문제 {len(problems)}건")
        return 1 if problems else 0

    if not args.sarif or not args.out:
        ap.error("--sarif와 --out이 필요합니다")
    prompt_path = Path(args.prompt)
    system_prompt = prompt_path.read_text(encoding="utf-8")
    sarif = json.loads(Path(args.sarif).read_text(encoding="utf-8"))

    if args.dry_run:
        if not args.fixture:
            ap.error("--dry-run에는 --fixture가 필요합니다")
        ask = fixture_asker(json.loads(Path(args.fixture).read_text(encoding="utf-8")))
        endpoint_host = "dry-run"
    else:
        try:
            endpoint = check_endpoint(args.endpoint, args.allow_remote)
        except ValueError as exc:
            print(f"[멈춤] {exc}", file=sys.stderr)
            return 2
        ask = live_asker(endpoint, args.model, args.timeout)
        endpoint_host = urlparse(endpoint).hostname

    meta = {
        "model": args.model if not args.dry_run else "fixture",
        "promptSha256": sha256_file(prompt_path),
        "endpointHost": endpoint_host,
        "generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    out = triage_sarif(sarif, ask, system_prompt=system_prompt, src_root=Path(args.src_root),
                       runs=args.runs, context=args.context_lines, max_results=args.max_results, meta=meta)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    counts = Counter(
        r.get("properties", {}).get(PROPERTY_KEY, {}).get("label", "라벨 없음")
        for run in out.get("runs", []) for r in run.get("results", [])
    )
    print("[분류] " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) + f" → {args.out}")
    print("[안내] 라벨은 권고입니다. 차단 기준(policy/security-gate.json)은 바꾸지 않습니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
