# mk/ai.mk: 11부 「AI와 함께 쓰는 보안 테스트」 랩 명령입니다. 루트 Makefile이 -include mk/*.mk로 읽습니다.
# 기본 경로는 로컬입니다. Ollama는 ai/compose.yaml로 띄우고, 이미지·모델은 ai/ai.lock의 다이제스트로 받습니다.
# AI 결과는 권고(advisory)입니다. 여기의 대상은 어느 것도 check·gate(차단 기준)에 들어가지 않습니다.
# 실행하지 않고 명령만 보려면 make -n ai-<대상>을 씁니다.

AI_LOCK := ai/ai.lock
AI_COMPOSE := docker compose -f ai/compose.yaml
AI_MODEL ?= qwen2.5-coder:7b
AI_FALLBACK_MODEL ?= qwen2.5-coder:3b
# 기본 문맥은 VRAM 24GiB 미만에서 4k입니다(AI 0절 H). 16GB 노트북 기준으로 16k에서 시작합니다.
AI_CONTEXT_LENGTH ?= 16384
# 같은 입력을 몇 번 돌릴지(11-06 안정성). 랩 기본 5회.
AI_RUNS ?= 5
# 1이면 네트워크와 모델 없이 시험 자료(scripts/testdata/ai/)로 돕니다.
AI_DRY_RUN ?= 0
AI_SARIF ?= $(OUT)/semgrep/semgrep.sarif
AI_OUT ?= $(OUT)/ai/review
AI_REVIEW_FILES ?= shop-api/routes/products.js shop-api/routes/receipts.js shop-api/routes/images.js \
	shop-api/lib/fetch-image.js shop-api/lib/thumb.js shop-api/lib/auth.js shop-api/routes/orders.js \
	shop-api/routes/auth.js shop-api/routes/debug.js shop-api/app.js shop-api/config.js shop-api/views/search.ejs
# ai_review.py는 리뷰 전에 정답 단서 주석(「V12: …」, fixes/ 경로, 「V01과 같은 종류」)을 빈 줄로 바꿉니다(줄 수 유지).
# 1을 주면 주석을 남긴 채 보냅니다(11-05의 「주석 단서가 있을 때」 비교). compose의 runner에도 그대로 넘어갑니다.
AI_KEEP_HINTS ?= 0
export AI_KEEP_HINTS
# 모델이 실제로 받는 글을 눈으로 보려면 make ai-strip-copy로 이 폴더에 사본을 만듭니다.
AI_SRC_DIR ?= $(OUT)/ai/src
# 11-06 4단계 변형 시험(이름만 바꾼 사본)
AI_VARIANT_DIR ?= $(OUT)/ai/variant
AI_RENAME_MAP ?= ai/variant/rename-map.json
AI_FIX_FILE ?= shop-api/routes/products.js
AI_FIX_ISSUE ?= V01 검색어를 SQL 문자열에 이어 붙임(CWE-89)
PR_URL ?=
# 대조 실행(고친 판, 다른 모델)이 앞 결과를 덮어쓰지 않게 출력 파일을 바꿀 수 있습니다(11-02).
AI_TRIAGE_OUT ?= $(OUT)/ai/$(notdir $(basename $(AI_SARIF))).triaged.sarif
# scan-ai-workflows 검사 대상. 고친 워크플로만 보려면 AI_WORKFLOWS=ai/review/workflows/ai-review-fixed.yml(11-07)
AI_WORKFLOWS ?= ai/review/workflows/ai-review-unsafe.yml ai/review/workflows/ai-review-fixed.yml
# promptfoo가 테스트마다 몇 번 돌지(--repeat). 11-09는 고치기 전·뒤 각 3회를 권합니다.
AI_PROMPTFOO_REPEAT ?= 1
GARAK_TARGET ?= ollama
GARAK_PROBES ?=

# ai.lock에서 「이름@다이제스트」와 판을 읽습니다.
ai_ref = $(shell awk -F'[[:space:]]*[|][[:space:]]*' -v k='$(1)' '$$1==k {print $$3 "@" $$5}' $(AI_LOCK))
ai_ver = $(shell awk -F'[[:space:]]*[|][[:space:]]*' -v k='$(1)' '$$1==k {print $$4}' $(AI_LOCK))
AI_ENV = OLLAMA_IMAGE='$(call ai_ref,ollama)' PYTHON_IMAGE='$(call ai_ref,python)' \
	AI_MODEL='$(AI_MODEL)' AI_CONTEXT_LENGTH='$(AI_CONTEXT_LENGTH)'
AI_RUN = $(AI_ENV) $(AI_COMPOSE) --profile run run --rm runner

# 다이제스트가 TODO면 멈춥니다. 태그로 몰래 받지 않습니다.
define ai_require_pin
	@ref='$(call ai_ref,$(1))'; \
	case "$$ref" in *TODO*|"") echo "[멈춤] $(1): ai/ai.lock 다이제스트가 아직 TODO입니다. P2에서 채운 뒤 실행하세요. ($$ref)"; exit 1;; esac
endef

.PHONY: ai-check-lock ai-pull ai-up ai-up-host ai-down ai-ps ai-smoke ai-triage ai-review ai-review-guided \
	ai-autofix ai-eval ai-eval-clean ai-pr-agent-config ai-pr-agent scan-ai-workflows ai-shop-api ai-test-v25 \
	ai-promptfoo ai-garak-list ai-garak ai-clean ai-strip-copy ai-variant ai-review-variant

# ---------------------------------------------------------------------------
# 실습 환경(11-01)
# ---------------------------------------------------------------------------
ai-check-lock: ## ai/ai.lock의 TODO 다이제스트와 프롬프트 해시를 확인합니다(11-01, 11-06)
	$(PY) scripts/ai_triage.py --verify-lock $(AI_LOCK)

ai-pull: ## 모델을 받습니다. 바깥 네트워크는 이 단계에서만 씁니다(11-01)
	$(call ai_require_pin,ollama)
	$(AI_ENV) $(AI_COMPOSE) --profile pull up -d ollama-pull
	$(AI_ENV) $(AI_COMPOSE) --profile pull exec ollama-pull ollama pull $(AI_MODEL)
	$(AI_ENV) $(AI_COMPOSE) --profile pull exec ollama-pull ollama pull $(AI_FALLBACK_MODEL)
	@mkdir -p $(OUT)/ai
	$(AI_ENV) $(AI_COMPOSE) --profile pull exec ollama-pull ollama list | tee $(OUT)/ai/models.txt
	$(AI_ENV) $(AI_COMPOSE) --profile pull stop ollama-pull
	@echo "[안내] $(OUT)/ai/models.txt의 ID가 ai/ai.lock 모델 다이제스트의 앞 12자리와 같은지 봅니다. 다르면 태그가 움직인 것입니다. TODO(P2 확인): ollama list ID와 매니페스트 다이제스트의 관계"

ai-up: ## Ollama를 내부 네트워크에만 켭니다(랩 기본, 11-01)
	$(call ai_require_pin,ollama)
	$(AI_ENV) $(AI_COMPOSE) up -d ollama

ai-up-host: ## Ollama를 127.0.0.1:11434에 켭니다. 호스트 도구(ZAP, shop-api LAB_AI, promptfoo)용(11-08, 11-09)
	$(call ai_require_pin,ollama)
	$(AI_ENV) $(AI_COMPOSE) --profile host up -d ollama-host
	@echo "[주의] host 프로필은 바깥으로 나가는 길이 열려 있습니다. 랩이 끝나면 make ai-down"

ai-down: ## AI 컨테이너를 모두 끕니다(모델 볼륨은 남김)
	$(AI_ENV) $(AI_COMPOSE) --profile host --profile pull --profile run down

ai-ps: ## AI 컨테이너 상태를 봅니다
	$(AI_ENV) $(AI_COMPOSE) --profile host --profile pull --profile run ps

ai-smoke: ## 모델 목록·문맥 길이를 보고 파일 하나로 시험 호출합니다(11-01 문맥 4k 함정 확인)
	$(AI_ENV) $(AI_COMPOSE) exec ollama ollama list
	$(AI_ENV) $(AI_COMPOSE) exec ollama ollama show $(AI_MODEL)
	@mkdir -p $(OUT)/ai/smoke
	$(AI_RUN) python3 scripts/ai_review.py --files shop-api/routes/orders.js --runs 1 --out-dir $(OUT)/ai/smoke \
		--context-length $(AI_CONTEXT_LENGTH)

# ---------------------------------------------------------------------------
# 거르고 설명하고 고치기(11-02, 11-03)
# ---------------------------------------------------------------------------
ai-triage: ## SAST SARIF에 로컬 LLM 분류 라벨을 붙입니다. 원래 결과는 그대로(11-02)
	@mkdir -p $(OUT)/ai
ifeq ($(AI_DRY_RUN),1)
	$(PY) scripts/ai_triage.py --sarif scripts/testdata/semgrep.sarif --out $(OUT)/ai/triaged.dry-run.sarif \
		--dry-run --fixture scripts/testdata/ai/triage-fixture.json
else
	$(AI_RUN) python3 scripts/ai_triage.py --sarif $(AI_SARIF) --out $(AI_TRIAGE_OUT) \
		--runs 3 --model $(AI_MODEL)
endif

ai-autofix: ## 로컬 LLM에 수정 제안을 받아 마크다운으로만 남깁니다. 자동 적용 안 함(11-03)
	@mkdir -p $(OUT)/ai/fix
	$(AI_RUN) python3 scripts/ai_review.py --mode fix --files $(AI_FIX_FILE) --issue '$(AI_FIX_ISSUE)' \
		--out-dir $(OUT)/ai/fix --model $(AI_MODEL)
	@echo "[다음] 제안을 손으로 옮긴 뒤 make scan-semgrep, make test-security, 새 의존성이 있으면 make scan-osv와 make scan-guarddog"

# ---------------------------------------------------------------------------
# AI 리뷰와 평가(11-04~11-06)
# ---------------------------------------------------------------------------
ai-strip-copy: ## 모델이 받는 글(정답 단서 주석을 비운 사본)을 out/ai/src/에 만듭니다. 줄 수 유지(11-05, 11-06)
	$(PY) scripts/ai_strip.py --out-dir $(AI_SRC_DIR) $(AI_REVIEW_FILES)

ai-review: ## 파일 묶음을 AI_RUNS번 리뷰해 회차별 결과를 남깁니다. 정답 단서 주석은 지우고 보냅니다(11-06)
	@mkdir -p $(AI_OUT)
ifeq ($(AI_DRY_RUN),1)
	$(PY) scripts/ai_review.py --files $(AI_REVIEW_FILES) --runs $(AI_RUNS) --out-dir $(AI_OUT) \
		--dry-run --fixture scripts/testdata/ai/review-fixture.json
else
	$(AI_RUN) python3 scripts/ai_review.py --files $(AI_REVIEW_FILES) --runs $(AI_RUNS) --out-dir $(AI_OUT) \
		--model $(AI_MODEL) --context-length $(AI_CONTEXT_LENGTH)
endif

ai-review-guided: ## 팀 리뷰 지침을 넣어 다시 리뷰합니다. 지침 전후 비교(11-05)
	@mkdir -p $(OUT)/ai/review-guided
	$(AI_RUN) python3 scripts/ai_review.py --files $(AI_REVIEW_FILES) --runs $(AI_RUNS) --out-dir $(OUT)/ai/review-guided \
		--instructions ai/review/security-review-instructions.md --model $(AI_MODEL) --context-length $(AI_CONTEXT_LENGTH)

ai-eval: ## 리뷰 회차 결과를 정답표(docs/answer-key.json)와 대조합니다. 분모 조정 재현율도 냅니다(11-06)
	$(PY) scripts/ai_eval.py --runs $$(ls $(AI_OUT)/run-*.json) --md $(AI_OUT)/eval.md --json $(AI_OUT)/eval.json

ai-eval-clean: ## 고친 판(대조군) 리뷰 결과를 채점합니다. 모든 지적이 오탐 후보입니다(11-06)
	@echo "[순서] make fix-all → make ai-review AI_OUT=$(OUT)/ai/review-clean → make unfix V=ALL → make ai-eval-clean"
	$(PY) scripts/ai_eval.py --clean --runs $$(ls $(OUT)/ai/review-clean/run-*.json) --md $(OUT)/ai/review-clean/eval.md

ai-variant: ## 이름만 바꾼 리뷰 대상 사본을 out/ai/variant/에 만듭니다. 줄 수는 그대로(11-06 4단계)
	$(PY) scripts/ai_strip.py --out-dir $(AI_VARIANT_DIR) --rename-map $(AI_RENAME_MAP) $(AI_REVIEW_FILES)

ai-review-variant: ai-variant ## 이름 바꾼 사본을 AI_RUNS번 리뷰하고 채점합니다. 원래 판과 V별 기호를 비교합니다(11-06 4단계)
	$(MAKE) ai-review AI_REVIEW_FILES="$(addprefix $(AI_VARIANT_DIR)/,$(AI_REVIEW_FILES))" AI_OUT=$(OUT)/ai/review-variant
	$(MAKE) ai-eval AI_OUT=$(OUT)/ai/review-variant
	@echo "[다음] $(AI_OUT)/eval.md와 $(OUT)/ai/review-variant/eval.md의 「로컬 LLM 열 후보」를 V마다 나란히 놓습니다"

ai-pr-agent-config: ## PR-Agent 설정을 저장소 루트로 복사합니다(11-04)
	cp ai/review/.pr_agent.toml .pr_agent.toml

ai-pr-agent: ## 로컬 CLI로 PR-Agent 리뷰를 겁니다. 예: make ai-pr-agent PR_URL=https://github.com/<나>/security-ci-lab/pull/1(11-04)
	@test -n "$(PR_URL)" || { echo "PR_URL을 주세요(내 공개 포크의 PR)"; exit 1; }
	@test -n "$$GITHUB__USER_TOKEN" || { echo "GITHUB__USER_TOKEN 환경 변수에 내 포크용 토큰을 넣어 주세요. 끝나면 토큰을 지웁니다"; exit 1; }
	# PyPI 이름 pr-agent(github 추가 기능), CLI 「pr-agent --pr_url <주소> review」, 토큰 GITHUB__USER_TOKEN(v0.51.0 문서 확인)
	# 설정은 「섹션__키」 환경 변수로 넘깁니다. 모델은 127.0.0.1의 로컬 Ollama(make ai-up-host)만 씁니다.
	CONFIG__MODEL='ollama/$(AI_MODEL)' OLLAMA__API_BASE='http://127.0.0.1:11434' \
		uvx --from 'pr-agent[github]==$(patsubst v%,%,$(call ai_ver,pr-agent))' pr-agent --pr_url='$(PR_URL)' review

scan-ai-workflows: ## AI 리뷰 워크플로(위험한 모양과 고친 모양)를 actionlint·zizmor로 검사합니다(11-07)
	$(call require_pin,actionlint)
	$(call require_pin,zizmor)
	@mkdir -p $(OUT)/ai-workflows
	# 두 검사기 모두 .github/workflows 밖의 파일도 경로로 직접 받습니다. zizmor는 폴더 대신 파일을 줘야 워크플로로 읽습니다.
	$(REC) $(OUT)/ai-workflows --name exit-code-actionlint -- $(DRUN_OFFLINE) $(call img,actionlint) -color $(AI_WORKFLOWS)
	$(REC) $(OUT)/ai-workflows --name exit-code-zizmor -- $(DRUN_OFFLINE) $(call img,zizmor) --offline --format plain $(AI_WORKFLOWS)

# ---------------------------------------------------------------------------
# AI 기능 앱 시험(11-09)
# ---------------------------------------------------------------------------
ai-shop-api: ## shop-api를 LAB_AI=1로 127.0.0.1:8080에 켭니다(로컬 node, 먼저 make ai-up-host)
	cd shop-api && NODE_ENV=development HOST=127.0.0.1 PORT=8080 LAB_AI=1 \
		LAB_LLM_BASE_URL=http://127.0.0.1:11434/v1 LAB_LLM_MODEL=$(AI_MODEL) node server.js

ai-test-v25: ## V25 방어 테스트를 가짜 모델로 돌립니다. 고치기 전 실패, fixes/V25.patch 뒤 통과(11-09)
	@mkdir -p $(OUT)/ai-test-v25
	$(REC) $(OUT)/ai-test-v25 -- bash -c 'cd shop-api && LAB_AI=1 npx jest test/V25-summary-output.test.js'
	@echo "[안내] rec.sh는 기본으로 종료 코드를 기록만 하고 0으로 끝냅니다. 실패에서 멈추려면 STRICT=1 make ai-test-v25(CI 조각과 같음)"

ai-promptfoo: ## promptfoo로 요약 경로를 시험합니다. 결정적 단언만 씁니다(11-09)
	@mkdir -p $(OUT)/promptfoo
	# -o 하나에 파일 여럿, --repeat N(테스트마다 반복), 실패한 테스트가 있으면 종료 코드 100(promptfoo 명령줄 문서, 2026-12-15 확인)
	# 파일 이름이 .junit.xml이면 CI가 읽는 JUnit 보고서로 씁니다. --fail-on-error 옵션은 문서에 없습니다.
	$(REC) $(OUT)/promptfoo -- bash -c 'cd ai/promptfoo && npx --yes promptfoo@$(call ai_ver,promptfoo) eval \
		-c promptfooconfig.yaml -j 1 --repeat $(AI_PROMPTFOO_REPEAT) \
		-o ../../$(OUT)/promptfoo/results.json ../../$(OUT)/promptfoo/results.junit.xml'
	@echo "[안내] 실패에서 멈추려면 STRICT=1 make ai-promptfoo. rec.sh 기본은 종료 코드를 기록만 합니다"

ai-garak-list: ## garak 내장 프로브 이름을 봅니다(11-09)
	uvx --from 'garak==$(call ai_ver,garak)' garak --list_probes

ai-garak: ## garak 보고서를 만듭니다. 예: make ai-garak GARAK_TARGET=rest GARAK_PROBES=<묶음 이름>(11-09)
	@test -n "$(GARAK_PROBES)" || { echo "GARAK_PROBES를 주세요. make ai-garak-list로 묶음 이름을 고릅니다"; exit 1; }
	@mkdir -p $(OUT)/garak
	# 옵션 이름은 garak 0.18.0 cli.py로 확인(2026-12-15). TODO(P2 확인): 보고서를 out/garak/에 두는 법(--report_prefix에 경로를 줄 수 있는지)
ifeq ($(GARAK_TARGET),rest)
	$(REC) $(OUT)/garak -- uvx --from 'garak==$(call ai_ver,garak)' garak --target_type rest \
		-G ai/garak/rest-shop-api.json --probes $(GARAK_PROBES)
else
	$(REC) $(OUT)/garak -- uvx --from 'garak==$(call ai_ver,garak)' garak --target_type ollama \
		--target_name $(AI_MODEL) --probes $(GARAK_PROBES)
endif

ai-clean: ## AI 컨테이너와 모델 볼륨, out/ai를 지웁니다(수 GB 정리)
	$(AI_ENV) $(AI_COMPOSE) --profile host --profile pull --profile run down -v
	rm -rf $(OUT)/ai $(OUT)/promptfoo $(OUT)/garak $(OUT)/ai-workflows
	@echo "[안내] docker image ls로 ollama·python 이미지가 남았는지 확인하고 필요하면 지웁니다."
