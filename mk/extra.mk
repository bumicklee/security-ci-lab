# mk/extra.mk: 12부 「빈 곳 메우기」 랩 명령입니다(악성 패키지, CI 로그 가림, 퍼징, 변이 시험). 루트 Makefile이 -include mk/*.mk로 읽습니다.
# 도구 판은 tools.lock의 cli 줄(guarddog, jazzer.js, stryker)을 읽습니다.
# 실행하지 않고 명령만 보려면 make -n <대상>을 씁니다.

GUARDDOG_TARGETS ?= supplychain/guarddog/targets.txt
FUZZ_TARGET ?= llm-response
FUZZ_SECONDS ?= 60
FUZZ_NIGHTLY_SECONDS ?= 600
# 입력 하나에 이 초를 넘기면 느린 입력으로 기록합니다(V08 ReDoS 관찰, 12-03).
FUZZ_TIMEOUT ?= 5

.PHONY: osv-mal scan-guarddog npm-ci-ignore-scripts log-mask-demo fuzz fuzz-nightly mutation

# ---------------------------------------------------------------------------
# 악성 패키지(12-01)
# ---------------------------------------------------------------------------
osv-mal: ## OSV-Scanner 결과에서 악성 패키지 기록(MAL-)만 거릅니다. 먼저 make scan-osv(12-01)
	@test -f $(OUT)/osv/osv.json || { echo "[멈춤] $(OUT)/osv/osv.json이 없습니다. make scan-osv를 먼저 돌립니다"; exit 1; }
	@ids=$$(grep -o '"MAL-[0-9A-Za-z-]*"' $(OUT)/osv/osv.json | sort -u); \
	if [ -n "$$ids" ]; then echo "[발견] 악성 패키지 기록:"; echo "$$ids"; exit 1; \
	else echo "[없음] MAL- 기록이 없습니다"; fi

scan-guarddog: ## GuardDog로 의존성 패키지를 하나씩 살펴봅니다(12-01)
	@mkdir -p $(OUT)/guarddog
	# TODO(P2 확인): 판 지정 옵션(--version)과 JSON·SARIF 출력 옵션
	@grep -vE '^[[:space:]]*(#|$$)' $(GUARDDOG_TARGETS) | while read -r spec; do \
		name=$${spec%@*}; ver=$${spec##*@}; \
		echo "[살펴보기] $$name $$ver"; \
		$(REC) $(OUT)/guarddog --name "exit-code-$$name" --stdout "$(OUT)/guarddog/$$name.txt" -- \
			uvx --from 'guarddog==$(call ver,guarddog)' guarddog npm scan "$$name" --version "$$ver"; \
	done

npm-ci-ignore-scripts: ## 설치 스크립트 없이 설치해 봅니다. better-sqlite3가 어떻게 되는지 봅니다(12-01, 04-09와 비교)
	@test -f shop-api/package-lock.json || { echo "[멈춤] shop-api/package-lock.json이 없습니다(P2에서 만듭니다)"; exit 1; }
	@mkdir -p $(OUT)/npm-ci-ignore-scripts
	$(REC) $(OUT)/npm-ci-ignore-scripts -- bash -c 'cd shop-api && npm ci --ignore-scripts'

# ---------------------------------------------------------------------------
# CI 로그 가림(12-02)
# ---------------------------------------------------------------------------
log-mask-demo: ## 가짜 값으로 로그 가림을 봅니다. 공개 포크의 Actions에서 손으로 돌리는 것이 기본입니다(12-02)
	@echo "[기본] 공개 포크 → Actions → l12-02-log-mask → Run workflow. 값은 모두 FAKE-입니다."
	# TODO(P2 확인): act가 ::add-mask::를 GitHub와 같게 처리하는지
	act workflow_dispatch -W .github/workflows/l12-02-log-mask.yml

# ---------------------------------------------------------------------------
# 커버리지 퍼징(12-03)
# ---------------------------------------------------------------------------
fuzz: ## Jazzer.js로 퍼즈 대상 하나를 짧게 돌립니다. 예: make fuzz FUZZ_TARGET=app-range(12-03)
	@test -f shop-api/fuzz/$(FUZZ_TARGET).fuzz.js || { echo "[멈춤] shop-api/fuzz/$(FUZZ_TARGET).fuzz.js 없음"; exit 1; }
	@mkdir -p $(OUT)/fuzz
	# TODO(P2 확인): Jazzer.js v4 CLI 형식과 libFuzzer 인자 전달
	$(REC) $(OUT)/fuzz --name exit-code-$(FUZZ_TARGET) -- bash -c 'cd shop-api && npx jazzer fuzz/$(FUZZ_TARGET).fuzz.js \
		fuzz/corpus/$(FUZZ_TARGET) -- -max_total_time=$(FUZZ_SECONDS) -timeout=$(FUZZ_TIMEOUT)'

fuzz-nightly: ## 퍼즈 대상 모두를 길게 돌립니다(야간 잡용, 12-03). STRICT=1이어도 둘 다 돈 뒤에 실패를 알립니다
	@rc=0; for t in llm-response app-range; do \
		$(MAKE) fuzz FUZZ_TARGET=$$t FUZZ_SECONDS=$(FUZZ_NIGHTLY_SECONDS) || rc=1; done; \
		if [ $$rc -ne 0 ]; then echo "[실패] 퍼즈 대상 가운데 실패한 것이 있습니다. $(OUT)/fuzz/exit-code-*.txt를 봅니다."; fi; exit $$rc

# ---------------------------------------------------------------------------
# 변이 시험(12-04)
# ---------------------------------------------------------------------------
mutation: ## StrykerJS로 보안 테스트의 변이 점수를 냅니다. make fix-all 뒤에 돌립니다(12-04)
	@# 보안 테스트가 겨누는 V12·V14·V15·V17 패치가 모두 적용돼 있어야 첫 실행(dry run)에서 멈추지 않습니다.
	@for v in V12 V14 V15 V17; do git apply -R --check fixes/$$v.patch 2>/dev/null || \
		{ echo "[멈춤] $$v 패치가 적용되지 않았습니다. 테스트가 모두 통과하는 고친 상태에서만 돕니다. make fix-all을 먼저 하세요"; exit 1; }; done
	@mkdir -p $(OUT)/stryker
	$(REC) $(OUT)/stryker -- bash -c 'cd shop-api && npx stryker run stryker.config.json'
