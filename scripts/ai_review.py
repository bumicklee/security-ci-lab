#!/usr/bin/env python3
"""ai_review.py: 파일을 로컬 LLM에 보내 보안 리뷰 지적(review)이나 수정 제안(fix)을 받아 저장합니다.

11-03(자동 수정 다시 검사하기), 11-05(리뷰 지침 파일), 11-06(AI 리뷰어 평가)에서 씁니다.
review 모드는 같은 입력을 --runs번 돌려 회차마다 out/ai/review/run-N.json을 남기고, scripts/ai_eval.py가 그것을 채점합니다.
fix 모드는 제안을 마크다운으로만 남깁니다. 자동으로 적용하지 않습니다. 사람이 읽고 손으로 옮긴 뒤 SAST와 테스트를 다시 돌립니다.
호출·가림·주소 검사는 scripts/ai_triage.py의 함수를 그대로 씁니다. 표준 라이브러리만 씁니다.
review 모드는 보내기 전에 정답을 알려 주는 주석(「V12: …」, fixes/ 경로 등)을 빈 줄로 바꿉니다(scripts/ai_strip.py).
줄 수는 그대로라 정답표 줄 범위가 맞습니다. 주석을 남긴 채 재려면 --keep-hints나 AI_KEEP_HINTS=1을 줍니다(11-05 비교).

예:
  python3 scripts/ai_review.py --files shop-api/routes/orders.js shop-api/lib/auth.js --runs 5
  python3 scripts/ai_review.py --files shop-api/routes/orders.js --instructions ai/review/security-review-instructions.md
  python3 scripts/ai_review.py --mode fix --files shop-api/routes/products.js --issue "V01 SQL 문자열 조립"
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

import ai_strip
import ai_triage as core

DEFAULT_REVIEW_PROMPT = "ai/prompts/review.md"
DEFAULT_FIX_PROMPT = "ai/prompts/fix.md"


def numbered(text: str) -> str:
    return "\n".join(f"{n:4d}| {line}" for n, line in enumerate(text.splitlines(), start=1))


def review_messages(system_prompt: str, path: str, source: str, instructions: str = "") -> list:
    system = system_prompt
    if instructions:
        system += "\n\n팀 리뷰 지침(이 저장소 규칙):\n" + instructions
    user = f"파일: {path}\n\n```\n{core.redact(numbered(source))}\n```"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def parse_findings(content: str, path: str) -> tuple[list, bool]:
    """모델 답에서 지적 목록을 꺼냅니다. (목록, 형식이 맞았는지)."""
    obj = core.extract_json(content)
    if not isinstance(obj, dict) or not isinstance(obj.get("findings"), list):
        return [], False
    out = []
    for f in obj["findings"]:
        if not isinstance(f, dict):
            continue
        line = f.get("line")
        out.append({
            "file": path,
            "line": line if isinstance(line, int) else None,
            "cwe": f.get("cwe") if isinstance(f.get("cwe"), str) else "",
            "title": str(f.get("title", ""))[:200],
            "reason": str(f.get("reason", ""))[:500],
        })
    return out, True


def context_warning(usage: dict, context_length: int) -> str:
    """입력 토큰이 문맥 길이에 거의 닿으면 경고합니다(Ollama 기본 4k 함정, 11-01)."""
    used = usage.get("prompt_tokens") if isinstance(usage, dict) else None
    if isinstance(used, int) and context_length and used >= int(context_length * 0.95):
        return f"입력 {used}토큰이 문맥 길이 {context_length}에 거의 닿았습니다. 앞부분이 잘렸을 수 있습니다"
    return ""


def env_flag(name: str) -> bool:
    return os.environ.get(name, "0").strip().lower() in ("1", "true", "yes")


def make_asker(args):
    if args.dry_run:
        fixture = json.loads(Path(args.fixture).read_text(encoding="utf-8"))

        def ask(messages):
            first_line = messages[-1]["content"].splitlines()[0]
            path = first_line.replace("파일: ", "").strip()
            val = fixture.get(path, fixture.get("*", ""))
            return {"content": val if isinstance(val, str) else json.dumps(val, ensure_ascii=False), "usage": {}}
        return ask, "dry-run"
    endpoint = core.check_endpoint(args.endpoint, args.allow_remote)
    return core.live_asker(endpoint, args.model, args.timeout), urlparse(endpoint).hostname


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="로컬 LLM으로 보안 리뷰 지적이나 수정 제안을 받습니다(권고).")
    ap.add_argument("--mode", choices=("review", "fix"), default="review")
    ap.add_argument("--files", nargs="+", required=True, help="LAB 루트 기준 파일 경로")
    ap.add_argument("--runs", type=int, default=1, help="review 모드 반복 횟수(11-06은 5)")
    ap.add_argument("--out-dir", default="out/ai/review")
    ap.add_argument("--instructions", help="팀 리뷰 지침 파일(11-05)")
    ap.add_argument("--issue", default="", help="fix 모드에서 고칠 약점 설명")
    ap.add_argument("--prompt", help="시스템 프롬프트 파일(기본: 모드별 ai/prompts/*.md)")
    ap.add_argument("--endpoint", default=os.environ.get("AI_ENDPOINT", core.DEFAULT_ENDPOINT))
    ap.add_argument("--model", default=os.environ.get("AI_MODEL", core.DEFAULT_MODEL))
    ap.add_argument("--context-length", type=int, default=int(os.environ.get("AI_CONTEXT_LENGTH", "16384")))
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--fixture", help="--dry-run 답 JSON. 키는 파일 경로, 없으면 「*」")
    ap.add_argument("--allow-remote", action="store_true", help="[선택: 외부 전송] 로컬 밖 주소 허용")
    ap.add_argument("--keep-hints", action="store_true", default=env_flag("AI_KEEP_HINTS"),
                    help="정답 단서 주석을 지우지 않고 보냅니다(기본: 지움. 환경 변수 AI_KEEP_HINTS=1과 같음)")
    args = ap.parse_args(argv)

    if args.dry_run and not args.fixture:
        ap.error("--dry-run에는 --fixture가 필요합니다")
    try:
        ask, host = make_asker(args)
    except ValueError as exc:
        print(f"[멈춤] {exc}", file=sys.stderr)
        return 2

    prompt_path = Path(args.prompt or (DEFAULT_REVIEW_PROMPT if args.mode == "review" else DEFAULT_FIX_PROMPT))
    system_prompt = prompt_path.read_text(encoding="utf-8")
    instructions = Path(args.instructions).read_text(encoding="utf-8") if args.instructions else ""
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {
        "model": args.model if not args.dry_run else "fixture",
        "endpointHost": host,
        "promptSha256": core.sha256_file(prompt_path),
        "instructionsSha256": core.sha256_file(Path(args.instructions)) if args.instructions else "",
        "contextLength": args.context_length,
        "files": list(args.files),
        "hintsStripped": args.mode == "review" and not args.keep_hints,
        "generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "advisory": True,
    }

    if args.mode == "fix":
        failed = 0
        for path in args.files:
            source = Path(path).read_text(encoding="utf-8")
            msgs = review_messages(system_prompt, path, source)
            msgs[-1]["content"] += f"\n\n고칠 약점: {args.issue or '(설명 없음)'}"
            try:
                reply = ask(msgs)
            except (OSError, KeyError, IndexError, TypeError, ValueError) as exc:
                print(f"[실패] {path}: 모델 호출 실패 {exc}. 제안 파일을 만들지 않았습니다", file=sys.stderr)
                failed += 1
                continue
            name = Path(path).name.replace(".", "_")
            target = out_dir / f"fix-{name}.md"
            header = (f"<!-- ai_review.py fix 제안. 자동 적용하지 않습니다. 모델 {meta['model']}, "
                      f"프롬프트 {meta['promptSha256']} -->\n\n")
            target.write_text(header + reply.get("content", ""), encoding="utf-8")
            print(f"[제안] {target} (사람이 검토하고, 적용 뒤 make scan-semgrep과 make test-security를 다시 돌립니다)")
        return 1 if failed else 0

    sources = {p: Path(p).read_text(encoding="utf-8") for p in args.files}
    if not args.keep_hints:
        sources = {p: ai_strip.strip_hints(src, p) for p, src in sources.items()}
    for n in range(1, max(1, args.runs) + 1):
        findings, problems, usage = [], [], []
        for path, source in sources.items():
            try:
                reply = ask(review_messages(system_prompt, path, source, instructions))
            except (OSError, KeyError, IndexError, TypeError, ValueError) as exc:
                problems.append(f"{path}: 호출 실패 {exc}")
                continue
            u = reply.get("usage") if isinstance(reply.get("usage"), dict) else {}
            # 파일마다 입력 토큰 수를 남깁니다. 문맥 길이에 얼마나 가까웠는지 숫자로 봅니다(11-01).
            usage.append({"file": path, "prompt_tokens": u.get("prompt_tokens"),
                          "completion_tokens": u.get("completion_tokens")})
            got, ok = parse_findings(reply.get("content", ""), path)
            if not ok:
                problems.append(f"{path}: 답이 약속한 JSON 형식이 아닙니다")
            warn = context_warning(reply.get("usage", {}), args.context_length)
            if warn:
                problems.append(f"{path}: {warn}")
            findings.extend(got)
        target = out_dir / f"run-{n}.json"
        target.write_text(json.dumps({**meta, "run": n, "findings": findings, "problems": problems, "usage": usage},
                                     ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[리뷰 {n}회차] 지적 {len(findings)}건, 문제 {len(problems)}건 → {target}")
    print("[안내] 지적은 권고입니다. scripts/ai_eval.py로 정답표와 대조합니다(11-06).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
