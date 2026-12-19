<!-- shop-api/fuzz/README.md: 12-03 「커버리지 퍼징을 CI에」 랩의 안내입니다. -->

# 퍼즈 대상(Jazzer.js)

| 파일 | 시험하는 함수 | 약속 | 관련 V |
|---|---|---|---|
| `llm-response.fuzz.js` | `lib/llm-client.js`의 `parseChatResponse` | 글자를 돌려주거나 `LlmResponseError`만 던진다 | V25 주변(11-09) |
| `app-range.fuzz.js` | `semver.satisfies`(routes/products.js가 부름) | 범위 64자 안에서 예외 없이 끝나고, 시간 제한 안에 끝난다 | V08 |

- `corpus/<대상>/`에는 정상 모양의 씨앗 입력만 둡니다. 퍼저가 찾은 충돌 입력(`crash-*`, `timeout-*`)은 저장소에 커밋하지 않습니다(`.gitignore`). 공격 입력을 글이나 저장소에 싣지 않는다는 기획안 7절 원칙입니다.
- 실행: `make fuzz FUZZ_TARGET=llm-response FUZZ_SECONDS=60`(PR용 짧은 실행), `make fuzz-nightly`(야간용 긴 실행).
- Jazzer.js 이력: 2023-10 v2.1.0 뒤 2023-12 오픈소스 중단 공지가 있었고, 2026-04-15 v4.0.0으로 재개했습니다. `@jazzer.js/bug-detectors` npm 패키지는 폐기 표시가 붙었습니다. [AI 9절 9-2]
- ClusterFuzzLite는 지원 언어 목록에 JavaScript가 없습니다. 그래서 이 랩은 Jazzer.js를 직접 CI에서 돌립니다. [AI 9절 9-1]
- TODO(P2 확인): Jazzer.js v4.0.0 CLI의 정확한 형식(`jazzer <대상> <corpus> -- <libFuzzer 인자>`), CommonJS 대상 지원, `-timeout` 인자 전달 방식, `@jazzer.js/core`가 npm 12 설치 스크립트 승인(`allowScripts`)을 필요로 하는지.
