<!-- ai/README.md: 11부 「AI와 함께 쓰는 보안 테스트」 랩 폴더 안내입니다. 11-01에서 처음 엽니다. -->

# ai/: 로컬 LLM 랩

기본 경로는 **코드가 밖으로 나가지 않는** 길입니다. Docker의 Ollama, Apache-2.0 모델 `qwen2.5-coder:7b`(메모리가 8GB면 `:3b`), 표준 라이브러리만 쓰는 스크립트로 랩을 합니다. 호스트형 API나 상용 앱을 쓰는 랩은 글에서 **[선택: 외부 전송]**으로 표시하고, 이 저장소의 기본 명령은 로컬 주소 밖으로 보내지 않습니다.

원칙 두 가지:

1. AI 결과는 권고(advisory)입니다. PR을 멈추는 것은 결정적 게이트(규칙, 테스트)뿐입니다.
2. 같은 입력을 여러 번 돌려 안정성을 재고, 모델 태그·다이제스트·프롬프트 해시를 `ai.lock`에 남깁니다.

| 파일·폴더 | 내용 | 글 |
|---|---|---|
| `compose.yaml` | Ollama. 랩 중에는 내부 네트워크만, 내려받을 때만 바깥 네트워크, 호스트 도구용은 127.0.0.1 | 11-01 |
| `ai.lock` | 이미지·모델·프롬프트 고정표 | 11-01, 11-06, 11-10 |
| `prompts/` | 분류(triage)·리뷰(review)·수정 제안(fix) 시스템 프롬프트 | 11-02, 11-03, 11-04 |
| `review/.pr_agent.toml` | PR-Agent를 로컬 모델로 돌리는 설정 | 11-04 |
| `review/security-review-instructions.md` | shop-api 보안 리뷰 지침 | 11-05 |
| `review/workflows/` | AI 리뷰 워크플로의 위험한 모양과 고친 모양(검사 전용, 실행 안 함) | 11-07 |
| `zap-llm/` | ZAP LLM Support 애드온 랩 안내와 비교 양식 | 11-08 |
| `promptfoo/`, `garak/` | 랩 전용 요약 경로(V25) 시험 설정 | 11-09 |
| `ml-bom.cdx.json` | 모델·프롬프트를 적은 CycloneDX ML-BOM. 해시는 `ai.lock`과 같아야 하고 `make ai-check-lock`이 비교 | 11-10 |
| `variant/rename-map.json` | 이름만 바꾼 사본으로 하는 변형 시험의 이름 표(`make ai-review-variant`) | 11-06 |

명령은 `make help`의 `ai-` 대상을 봅니다(`mk/ai.mk`). 처음에는 `make ai-pull`(모델 받기) → `make ai-up` → `make ai-smoke` 순서입니다.

- 모델 파일은 Docker 볼륨에 수 GB가 쌓입니다. 끝나면 `make ai-clean`으로 지웁니다.
- 스크립트는 네트워크 없이 `--dry-run`으로도 돌아갑니다(`make ai-triage AI_DRY_RUN=1`). 시험 자료는 `scripts/testdata/ai/`에 있습니다.
- 실습 코드의 주석에는 「V12: …」처럼 정답이 적혀 있습니다. `scripts/ai_review.py`는 리뷰 전에 이런 주석을 빈 줄로 바꿔 보냅니다(줄 수 유지, `scripts/ai_strip.py`). 모델이 받는 글은 `make ai-strip-copy`로 `out/ai/src/`에 만들어 볼 수 있고, 주석을 남긴 채 재려면 `AI_KEEP_HINTS=1`을 줍니다.
- PR-Agent처럼 GitHub의 PR diff를 직접 읽는 리뷰(11-04)에는 이 장치가 닿지 않습니다. 캡스톤 패치(`capstone/`)의 「V01과 같은 종류」 같은 주석도 그대로 보이므로 결과표에 그 조건을 적습니다.
