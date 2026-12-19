<!-- ai/promptfoo/README.md: 11-09 랩에서 promptfoo로 요약 경로를 시험하는 순서입니다. -->

# promptfoo로 V25 잡기

1. `make ai-up-host`로 Ollama를 `127.0.0.1:11434`에 켭니다.
2. 다른 터미널에서 `make ai-shop-api`로 shop-api를 LAB_AI=1, `127.0.0.1:8080`에 켭니다(로컬 node 실행).
3. `make ai-promptfoo`로 시험합니다. 결과는 `out/promptfoo/results.json`과 JUnit XML(`results.junit.xml`)입니다. 세 번 돌리려면 `make ai-promptfoo AI_PROMPTFOO_REPEAT=3`을 씁니다.
4. 고치기 전에는 javascript 단언이 실패할 것으로 예상합니다. 모델이 입력의 서식 태그를 그대로 옮길 때만 실패하므로 실행마다 다를 수 있습니다. 그래서 세 번 돌려 몇 번 실패했는지 적습니다.
5. `make fix V=V25`로 고치고 다시 돌립니다. 이스케이프는 모델 답과 상관없이 작동하므로 결과가 매번 통과로 바뀌어야 합니다.
6. 모델 없이 같은 사실을 확인하는 결정적 테스트는 `make ai-test-v25`입니다(가짜 모델 클라이언트).

- 레드팀 플러그인(`promptfoo redteam run`)은 플러그인 이름과 설정만 글에 싣고, 생성된 공격 입력은 글과 저장소에 옮기지 않습니다(기획안 7절).
- `promptfoo eval`은 실패한 테스트가 하나라도 있으면 종료 코드 100으로 끝납니다(`PROMPTFOO_FAILED_TEST_EXIT_CODE`로 바꿈). 명령줄 문서에 `--fail-on-error` 옵션은 없습니다(2026-12-15 확인). CI에서는 동시성을 낮추는 `-j 1`과 `STRICT=1 make ai-promptfoo`를 씁니다.
- `make ai-promptfoo`와 `make ai-test-v25`는 `scripts/rec.sh`를 거칩니다. 기본은 종료 코드를 기록만 하고 0으로 끝나므로, 막으려면 `STRICT=1`을 줍니다.
