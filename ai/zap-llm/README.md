<!-- ai/zap-llm/README.md: 11-08 「AI와 DAST: ZAP LLM 애드온으로 경고 설명·거르기」 랩 안내입니다. -->

# ZAP LLM Support 애드온을 로컬 모델에 붙이기

ZAP LLM Support는 마켓플레이스에서 고르는 선택(opt-in) 애드온입니다. 설치하지 않으면 ZAP은 LLM에 아무것도 보내지 않습니다. 공급자를 「Trusted」로 표시하면 HTTP 메시지 같은 더 많은 문맥을 보내고, 아니면 최소 데이터만 보냅니다. 모든 LLM 통신은 Output 탭에 기록됩니다. [AI 4절 4-1]

## 랩 원칙

1. 대상은 `127.0.0.1:8080`의 shop-api뿐입니다(기획안 7절, 06-02 허가서).
2. 공급자는 로컬 Ollama만 씁니다. `make ai-up-host`로 `127.0.0.1:11434`에 엽니다.
3. 공급자를 **Untrusted**로 둡니다. 최소 데이터만 보내는 설정이 기본입니다.
4. LLM 설명과 Alert Filter LLM의 분류는 권고입니다. 원래 경고와 06-05 규칙 파일(`rules/zap/*.tsv`)의 실패 기준은 바꾸지 않습니다.
5. MCP 애드온과 함께 LLM이 스파이더·능동 스캔을 직접 부르게 하는 설정은 이 랩에서 켜지 않습니다. 자율 실행은 범위·속도 통제가 먼저입니다. [AI 4절 4-9]

## 순서

1. `make up`으로 shop-api를, `make ai-up-host`로 Ollama를 켭니다.
2. `make scan-zap-baseline`으로 원래 경고(V13~V16)를 먼저 받아 둡니다. 비교 기준입니다.
3. ZAP 데스크톱에서 마켓플레이스 → LLM Support를 설치합니다(의존 애드온 OpenAPI LLM Support, Alert Filter LLM Support가 함께 올 수 있습니다).
4. 옵션의 LLM 공급자에 Ollama 또는 OpenAI 호환을 고르고 주소 `http://127.0.0.1:11434`, 모델 `qwen2.5-coder:7b`를 넣습니다. Trusted 표시는 하지 않습니다.
5. 기본 스캔 경고 가운데 V13·V14·V15·V16에 해당하는 경고를 골라 설명을 받습니다.
6. Alert Filter LLM으로 같은 경고를 분류해 봅니다.
7. `compare-template.md`에 원래 경고, LLM 설명, LLM 분류를 나란히 적고, 설명이 경고의 증거(Evidence)와 맞는지 확인합니다. 증거 값은 표에 옮기지 않습니다(공격 값 가림 원칙).
8. Output 탭의 LLM 통신 기록에서 무엇이 모델로 갔는지 확인합니다.

## TODO(P2 확인)

- 애드온 상태(alpha·beta·release)와 판, 공급자 목록(검색 요약상 Azure OpenAI, Anthropic, Gemini, Ollama, OpenAI 호환). [AI 4절 4-2, 12절]
- Automation Framework에서 이 애드온을 쓰는 작업 이름과 키. 확인 전에는 데스크톱 랩으로만 씁니다. 그래서 이 폴더에는 AF 계획 파일을 두지 않았습니다.
- 컨테이너 ZAP을 쓸 때 `host.docker.internal:11434`로 Ollama에 닿는지(06-03의 DAST_TARGET 방식과 같은지).
