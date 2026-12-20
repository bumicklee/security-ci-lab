#!/usr/bin/env python3
"""nuclei_count.py: Nuclei 결과(가린 사본)의 줄 수를 세어 count-<이름>.txt에 남기고 한 줄씩 보여 줍니다(4-10).

Nuclei는 결과가 있어도 종료 코드 0으로 끝납니다(4-10 실측). 그래서 CI는 종료 코드 대신 이 수로 판정합니다.
읽는 파일은 redact.py가 만든 <이름>.redacted.ndjson뿐입니다. 요청·응답 원문은 보여 주지 않습니다.
사용: python3 scripts/nuclei_count.py out/nuclei public team
표준 라이브러리만 씁니다.
"""
import json
import sys
from pathlib import Path


def main(argv):
    outdir, names = Path(argv[0]), argv[1:]
    for name in names:
        src = outdir / f"{name}.redacted.ndjson"
        rows = [json.loads(line) for line in src.read_text(encoding="utf-8").splitlines() if line.strip()]
        (outdir / f"count-{name}.txt").write_text(f"{len(rows)}\n", encoding="utf-8")
        print(f"[결과] {name} 템플릿 {len(rows)}건 -> {outdir}/count-{name}.txt")
        for r in rows:
            print(f"  - {r.get('template-id')} [{r.get('info', {}).get('severity')}] {r.get('matched-at', '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
