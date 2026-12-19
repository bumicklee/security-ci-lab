<!-- ai/garak/README.md: 11-09 랩에서 garak로 보고서를 만드는 순서입니다. -->

# garak 보고서 만들기

garak은 프로브(probe)·탐지기(detector)·생성기(generator)로 이뤄진 LLM 취약점 스캐너입니다. 프로브는 190개 이상이고, Ollama와 REST 엔드포인트를 대상으로 쓸 수 있습니다. 실행마다 JSONL 보고서와 hit log를 남깁니다. README에 CI 안내는 없습니다. [AI 5절 5-2]

1. `make ai-garak-list`로 내장 프로브 이름을 봅니다.
2. 이번 랩의 관심(출력 처리, LLM10:2026 Improper Output Handling)에 맞는 묶음 이름 하나를 고릅니다. 글에는 묶음 이름만 싣습니다.
3. 모델 직접 시험: `make ai-garak GARAK_TARGET=ollama GARAK_PROBES=<묶음>`(Ollama `127.0.0.1:11434`).
4. 앱 경로 시험: `make ai-garak GARAK_TARGET=rest GARAK_PROBES=<묶음>`(`rest-shop-api.json`).
5. 보고서(`out/garak/`)에서 통과율만 표로 옮깁니다. hit log의 입력·출력 글자는 글에 싣지 않습니다.

- garak 결과는 권고입니다. CI 게이트는 promptfoo의 결정적 단언이 맡습니다.
- 확인함(garak v0.18.0 `garak/cli.py`, 2026-12-15): `--target_type`, `--target_name`, `--probes`, `--generator_option_file`(짧게 `-G`), `--report_prefix`. 새 판 문서는 `--probes` 대신 `--spec`을 권하지만 0.18.0에서도 `--probes`가 돕니다.
- TODO(P2 확인): `--report_prefix`에 폴더 경로를 줄 수 있는지(보고서를 `out/garak/`에 바로 두는 법). 지금은 garak 기본 보고서 폴더에 남고, 실행 끝에 찍히는 경로를 보고 `out/garak/`로 복사합니다.
