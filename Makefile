# Makefile: 실습 저장소의 모든 명령을 한곳에 모았습니다(01-08, 08-07).
# 글은 여기 대상 이름을 그대로 씁니다. 먼저 `make help`와 `make doctor`를 돌려 보세요.
# 모든 스캔 이미지는 tools.lock의 「이름@sha256:…」로 받습니다. 태그만으로 받지 않습니다.
# 결과는 out/<도구>/ 아래에 남고, 종료 코드는 out/<도구>/exit-code.txt에 남습니다.
# 실행하지 않고 명령만 보려면 `make -n <대상>`을 씁니다(드라이런).

SHELL := /bin/bash
.DEFAULT_GOAL := help

# ---------------------------------------------------------------------------
# 공통 변수
# ---------------------------------------------------------------------------
OUT := out
REC := scripts/rec.sh
PY := python3

# 앱 실행. compose 파일은 shop-api/ 아래에 있습니다(127.0.0.1:8080:8080으로만 엽니다).
COMPOSE_FILE ?= shop-api/compose.yaml
COMPOSE := docker compose -f $(COMPOSE_FILE)
APP_IMAGE ?= security-ci-lab/shop-api:local

# DAST 대상은 이 변수 하나뿐입니다. 아래 dast-guard가 127.0.0.1과 host.docker.internal 밖을 막습니다.
DAST_TARGET ?= http://127.0.0.1:8080
# 도구 컨테이너 안에서 본 같은 주소(Docker Desktop과 Linux 모두 host-gateway로 엽니다).
DAST_TARGET_DOCKER = $(subst 127.0.0.1,host.docker.internal,$(DAST_TARGET))
DOCKER_HOST_GW := --add-host=host.docker.internal:host-gateway
# ZAP 컨테이너의 네트워크. 비우면 host-gateway(Docker Desktop, 로컬 기본)로 엽니다.
# Linux 러너(GitHub Actions)에서는 127.0.0.1에만 연 앱에 host-gateway로 닿지 않으므로 ZAP_NETWORK=host를 줍니다(08-03).
ZAP_NETWORK ?=
ZAP_NET_ARGS = $(if $(filter host,$(ZAP_NETWORK)),--network host,$(DOCKER_HOST_GW))
ZAP_TARGET = $(if $(filter host,$(ZAP_NETWORK)),$(DAST_TARGET),$(DAST_TARGET_DOCKER))
# 크롤링을 시작할 경로. /는 링크 없는 JSON이라 spider가 거의 아무것도 못 봅니다(P3 실측). ZAP_START= 로 비우면 /에서 시작합니다(06-03).
ZAP_START ?= /search?q=sale
# 앱이 바깥 주소로 요청을 보내게 만들 수 있는 경로(V04). 모든 DAST·Schemathesis 대상이 이 경로를 뺍니다(06-06, 06-09, 07-02).
DAST_EXCLUDE_PATH := /api/images/fetch
DAST_EXCLUDE_REGEX := .*/api/images/fetch.*
# ZAP 스크립트 대상(baseline·full·api)에 붙이는 훅. ZAP이 켜지자마자 위 경로를 spider·능동 스캔·프록시에서 뺍니다.
ZAP_HOOK = --hook=/zap/wrk/exclude_hook.py

# 능동 스캔(전체 스캔, API 능동 스캔)은 허가서를 채운 뒤 CONFIRM=yes를 줘야 돕니다(06-02).
CONFIRM ?= no

# STRICT=1이면 스캔 대상이 도구의 0이 아닌 종료 코드로 멈춥니다. 기본은 기록만 합니다.
STRICT ?= 0
export STRICT

# Docker 볼륨(취약점 DB 캐시). make clean이 지웁니다.
TRIVY_CACHE_VOL := security-ci-lab-trivy-cache
GRYPE_CACHE_VOL := security-ci-lab-grype-cache

# tools.lock에서 「이미지@다이제스트」를 읽습니다. 예: $(call img,trivy)
img = $(shell awk -F'[[:space:]]*[|][[:space:]]*' -v k='$(1)' '$$1==k && $$2=="image" {print $$3 "@" $$5}' tools.lock)
# tools.lock에서 판(tag 칸)을 읽습니다. cli 도구용.
ver = $(shell awk -F'[[:space:]]*[|][[:space:]]*' -v k='$(1)' '$$1==k {print $$4}' tools.lock)

# 다이제스트가 TODO면 실행 전에 멈춥니다. 태그로 몰래 받지 않습니다.
define require_pin
	@ref='$(call img,$(1))'; \
	if [ -z "$$ref" ]; then echo "[멈춤] tools.lock에 $(1) 이미지가 없습니다."; exit 1; fi; \
	case "$$ref" in *TODO*) echo "[멈춤] $(1): tools.lock 다이제스트가 아직 TODO입니다. P2에서 채운 뒤 실행하세요. ($$ref)"; exit 1;; esac
endef

# 저장소를 /src로 붙이는 기본 docker 실행
DRUN := docker run --rm -v "$(CURDIR):/src" -w /src
# 네트워크가 필요 없는 도구는 네트워크를 끊고 돌립니다.
DRUN_OFFLINE := $(DRUN) --network none
# 컨테이너 안 git이 저장소 소유자 차이로 멈추지 않게 safe.directory를 환경 변수로 줍니다.
GIT_SAFE := -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/src
DOCKER_SOCK := -v /var/run/docker.sock:/var/run/docker.sock

# ---------------------------------------------------------------------------
# 도구별 기본 인자(글에서 바꿔 가며 씁니다)
# ---------------------------------------------------------------------------
# Semgrep: 레지스트리 묶음은 불러 쓰기만 합니다. p/javascript는 1.189.0에서 받아짐(P3 실측, 우리 규칙 포함 74개).
SEMGREP_CONFIGS ?= p/javascript rules/semgrep
SEMGREP_ERROR ?= --error
SEMGREP_TARGET ?= shop-api
BASELINE ?=
# 차이 검사는 컨테이너 안 git이 저장소를 읽어야 하므로 BASELINE이 있을 때 GIT_SAFE를 붙입니다(02-09).
# Opengrep: 비워 두면 기본, --taint-intrafile, --enable-interfile 가운데 하나(02-11)
OPENGREP ?= opengrep
OPENGREP_MODE ?=
# Semgrep처럼 결과가 있으면 1로 끝나게 합니다. OPENGREP_ERROR= 로 비우면 결과가 있어도 0입니다(02-11).
OPENGREP_ERROR ?= --error
OPENGREP_MODE_NAME = $(if $(OPENGREP_MODE),$(subst --,,$(OPENGREP_MODE)),default)
# CodeQL: code-scanning(= default 묶음) 또는 security-extended. 묶음 경로는 아래 그대로 동작(P3 실측, 2.27.7).
CODEQL ?= codeql
CODEQL_SUITE ?= code-scanning
# ESLint: 02-06에서 ESLINT_ARGS= 로 한 번, 기본값으로 한 번 돌립니다.
ESLINT_ARGS ?= --max-warnings 0
# Gitleaks: GITLEAKS_CUSTOM=1이면 사내 규칙(rules/gitleaks/gitleaks.toml)을 씁니다(03-04).
GITLEAKS_CUSTOM ?= 0
GITLEAKS_CONFIG_ARG = $(if $(filter 1,$(GITLEAKS_CUSTOM)),-c /src/rules/gitleaks/gitleaks.toml,)
# git 모드에서 볼 커밋 범위. PR에서는 GITLEAKS_LOG_OPTS="기준SHA..HEAD"로 이 PR의 커밋만 봅니다(03-02, 08-02).
# 비우면 전체 기록을 봅니다. V06을 고친 뒤에도 옛 커밋의 키가 남아 있으므로 전체 기록 검사는 레드입니다.
GITLEAKS_LOG_OPTS ?=
GITLEAKS_LOG_ARG = $(if $(GITLEAKS_LOG_OPTS),--log-opts="$(GITLEAKS_LOG_OPTS)",)
# npm audit: 04-02에서 NPM_AUDIT_ARGS=--audit-level=high 로 바꿔 봅니다.
NPM_AUDIT_ARGS ?=
# OSV-Scanner: 예외 파일(08-05). 비우면 예외 없이 돕니다.
OSV_CONFIG ?= exceptions/osv-scanner.toml
OSV_CONFIG_ARG = $(if $(OSV_CONFIG),--config=/src/$(OSV_CONFIG),)
# Trivy: 04-03에서 "--severity HIGH,CRITICAL --ignore-unfixed --exit-code 1"처럼 더합니다.
TRIVY_ARGS ?=
TRIVY_CONFIG_TARGETS ?= infra/terraform deploy/k8s shop-api
# trivy image·grype 결과 파일 이름(확장자 빼고). 고치기 전후를 나란히 남길 때 바꿉니다. 예: TRIVY_IMAGE_NAME=image-before
TRIVY_IMAGE_NAME ?= image
GRYPE_NAME ?= grype
# Grype: 05-02에서 GRYPE_ARGS="--fail-on high"
GRYPE_TARGET ?= docker:$(APP_IMAGE)
GRYPE_ARGS ?=
CHECKOV_DIRS ?= infra/terraform deploy/k8s shop-api
# Checkov에 더 줄 인자. 예: CHECKOV_ARGS="--framework dockerfile" 또는 "--skip-check CKV_AWS_18"(05-03)
CHECKOV_ARGS ?=
HADOLINT_FILE ?= shop-api/Dockerfile
WORKFLOW_FILES ?= .github/workflows ci/security.yml ci/dast.yml ci/deploy-gate.yml ci/iac.yml
# ZAP
ZAP_RULES ?= rules/zap/baseline.tsv
ZAP_ARGS ?=
ZAP_API_MODE ?= safe
PLAN ?= zap/baseline.yaml
TOKEN ?=
# 인증 헤더를 붙일 호스트(ZAP_AUTH_HEADER_SITE). 대상 호스트 이름만 씁니다.
ZAP_AUTH_SITE = $(word 1,$(subst :, ,$(patsubst http://%,%,$(ZAP_TARGET))))
LAB_USER ?= alice@example.com
# Schemathesis
ST_ARGS ?=
# enrich에 더 줄 인자. 예: ARGS=--online(EPSS·KEV를 내려받음, 실패하면 종료 코드 3, 04-05)
ARGS ?=
# pr-summary에 더 줄 인자. 예: PR_SUMMARY_ARGS="--baseline out-base/merged.sarif"(새 문제만, 09-04)
PR_SUMMARY_ARGS ?=
# audit-permissions에 더 줄 인자. --report-only면 표만 내고 늘 0(08-08)
AUDIT_PERMISSIONS_ARGS ?=
# 수정 패치
V ?=
ALL_V := V01 V02 V03 V04 V05 V06 V07 V08 V09 V10 V11 V12 V13 V14 V15 V16 V17 V18 V19 V20 V21 V22 V23 V24
# 캡스톤 PR 번호(1~6)
PR ?=
# 이미지 서명(05-06). 서명·검증할 이미지는 다이제스트 참조로 줍니다. 예: IMAGE=127.0.0.1:5000/shop-api@sha256:…
IMAGE ?=
COSIGN_KEY ?= cosign.key
COSIGN_PUB ?= cosign.pub
# 결과 보존(make snapshot). 예: make snapshot TOOL=osv NAME=before
TOOL ?=
NAME ?=
# 이미지·설정 검사(make check, CI image-config 잡)가 보는 trivy config 대상. 고친 뒤에도 남는 IaC 결과는 ci/iac.yml이 따로 봅니다.
CHECK_TRIVY_CONFIG_TARGETS ?= shop-api

.PHONY: help setup up down reset logs doctor clean check check-pins fix fix-all unfix \
	scan-semgrep scan-opengrep scan-codeql scan-eslint scan-gitleaks scan-betterleaks scan-trufflehog \
	scan-npm-audit scan-osv scan-trivy-fs scan-trivy-image scan-grype scan-syft scan-hadolint scan-checkov \
	scan-trivy-config scan-kube-linter scan-actionlint scan-zizmor scan-zap-baseline scan-zap-full \
	scan-zap-api scan-zap-af scan-schemathesis test-security sarif-merge matrix plant-v07 capstone-pr \
	dast-guard active-guard test-rules test-scripts check-exceptions gate enrich redact scan-bandit scan-gosec \
	scan-spotbugs scan-pip-audit scan-detect-secrets scan-trivy-license sbom-trivy scan-zap-auth token \
	audit-permissions check-trust-policy local-registry pr-summary metrics \
	build-image up-isolated scan-schemathesis-authz zap-gen-rules cosign-keygen cosign-sign cosign-verify \
	verify-before-deploy snapshot timings

help: ## 대상 목록을 보여 줍니다
	@grep -hE '^[a-zA-Z0-9_-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-22s %s\n", $$1, $$2}'

# ---------------------------------------------------------------------------
# 준비와 앱(01-08)
# ---------------------------------------------------------------------------
setup: ## 도구 이미지를 다이제스트로 받고 shop-api 의존성을 설치합니다
	@if grep -q 'sha256:TODO' tools.lock; then echo "[멈춤] tools.lock에 TODO 다이제스트가 남아 있습니다. make check-pins로 확인하세요."; exit 1; fi
	@awk -F'[[:space:]]*[|][[:space:]]*' '$$2=="image" {print $$3 "@" $$5}' tools.lock | while read -r ref; do \
		echo "[받기] $$ref"; docker pull "$$ref" || exit 1; done
	@if [ -f shop-api/package-lock.json ]; then cd shop-api && npm ci; \
	else echo "[안내] shop-api/package-lock.json이 없습니다. 처음 한 번은 cd shop-api && npm install로 만드세요."; fi

up: ## shop-api를 127.0.0.1:8080에 켭니다
	$(COMPOSE) up -d --build
	@for i in $$(seq 1 30); do \
		if curl -fsS "$(DAST_TARGET)/health" >/dev/null 2>&1; then echo "[준비 완료] $(DAST_TARGET)/health"; exit 0; fi; \
		sleep 2; done; echo "[실패] 60초 안에 /health가 응답하지 않았습니다. make logs로 보세요."; exit 1

down: ## shop-api를 끕니다
	$(COMPOSE) down

reset: ## 앱 컨테이너를 지우고 다시 켭니다. DB는 컨테이너 안에 있어 함께 처음 상태가 됩니다(DB 초기화)
	$(COMPOSE) down -v
	$(MAKE) up

up-isolated: ## DAST용: 앱을 바깥 통신이 없는 내부 네트워크에 두고 127.0.0.1:8080 중계만 엽니다(06-06, 06-09, 07-02)
	$(call require_pin,socat)
	SOCAT_IMAGE='$(call img,socat)' docker compose -f $(COMPOSE_FILE) -f shop-api/compose.isolated.yaml up -d --build
	@for i in $$(seq 1 30); do \
		if curl -fsS "$(DAST_TARGET)/health" >/dev/null 2>&1; then echo "[준비 완료] $(DAST_TARGET)/health (격리 네트워크)"; exit 0; fi; \
		sleep 2; done; echo "[실패] 60초 안에 /health가 응답하지 않았습니다. make logs로 보세요."; exit 1

build-image: ## shop-api 이미지만 만듭니다(05-01, 05-02). 이름은 APP_IMAGE
	$(COMPOSE) build

logs: ## 앱 로그를 봅니다
	$(COMPOSE) logs -f --tail=100

doctor: ## 준비물(Docker, Node·npm 판, 포트, 다이제스트)을 점검합니다
	@bash scripts/doctor.sh

clean: ## 컨테이너·볼륨·도구 이미지·out/을 모두 지웁니다(작업 뒤 정리)
	-$(COMPOSE) down -v --rmi local
	-SOCAT_IMAGE='$(call img,socat)' docker compose -f $(COMPOSE_FILE) -f shop-api/compose.isolated.yaml down -v --rmi local 2>/dev/null
	-docker rm -f security-ci-lab-registry 2>/dev/null
	-docker volume rm security-ci-lab-m2 2>/dev/null
	-docker volume rm $(TRIVY_CACHE_VOL) $(GRYPE_CACHE_VOL) 2>/dev/null
	-@awk -F'[[:space:]]*[|][[:space:]]*' '$$2=="image" {print $$3 "@" $$5}' tools.lock | grep -v TODO | while read -r ref; do \
		docker image rm "$$ref" 2>/dev/null && echo "[지움] $$ref"; done; true
	-docker image rm $(APP_IMAGE) 2>/dev/null
	rm -rf $(OUT)
	@echo "[정리 끝] docker image ls 로 남은 이미지를 한 번 더 확인하세요."

# ---------------------------------------------------------------------------
# 묶음 검사(08-02와 같은 순서, 08-07)
# ---------------------------------------------------------------------------
check: ## ci/security.yml과 같은 검사를 같은 순서로 돌리고 판정합니다(08-02, 08-07, 10-03)
	$(MAKE) scan-semgrep
	$(MAKE) scan-gitleaks GITLEAKS_CUSTOM=1
	$(MAKE) scan-osv
	$(MAKE) scan-zizmor
	$(MAKE) scan-hadolint
	$(MAKE) scan-trivy-config TRIVY_CONFIG_TARGETS="$(CHECK_TRIVY_CONFIG_TARGETS)" TRIVY_ARGS="--exit-code 1"
	$(MAKE) check-pins
	$(MAKE) check-exceptions
	$(MAKE) test-security
	$(MAKE) sarif-merge
	$(MAKE) gate

check-pins: ## 태그만 쓴 이미지·액션, TODO 다이제스트, 침해된 Trivy 판을 찾습니다(05-07)
	$(PY) scripts/check_pins.py

check-exceptions: ## 만료일이 지난 예외가 있으면 실패합니다(08-05)
	$(PY) scripts/check_exceptions.py

gate: ## 합친 SARIF를 정책으로 판정합니다(08-04)
	$(PY) scripts/gate.py --sarif $(OUT)/merged.sarif --policy policy/security-gate.json --exceptions exceptions/exceptions.json

# ---------------------------------------------------------------------------
# 수정 패치(fixes/VNN.patch)
# ---------------------------------------------------------------------------
fix: ## 패치 하나를 적용합니다. 예: make fix V=V01
	@test -n "$(V)" || { echo "V를 주세요. 예: make fix V=V01"; exit 1; }
	@bash scripts/patch.sh apply fixes/$(V).patch

fix-all: ## V01~V24 패치를 순서대로 모두 적용합니다(V25는 넣지 않습니다)
	@for v in $(ALL_V); do \
		if [ -f fixes/$$v.patch ]; then bash scripts/patch.sh apply fixes/$$v.patch || exit 1; \
		else echo "[건너뜀] fixes/$$v.patch 없음"; fi; done

unfix: ## 패치를 되돌립니다. 예: make unfix V=V01, 모두는 make unfix V=ALL(V25 포함)
	@test -n "$(V)" || { echo "V를 주세요. 예: make unfix V=V01"; exit 1; }
	@if [ "$(V)" = "ALL" ]; then \
		failed=""; \
		for v in V25 $$(echo $(ALL_V) | tr ' ' '\n' | sort -r); do \
			[ -f fixes/$$v.patch ] || continue; \
			bash scripts/patch.sh revert fixes/$$v.patch 2>/dev/null && continue; \
			if git apply --check fixes/$$v.patch 2>/dev/null || git apply -C0 --check fixes/$$v.patch 2>/dev/null; then \
				echo "[그대로] $$v (적용되지 않은 상태)"; else failed="$$failed $$v"; fi; done; \
		if [ -n "$$failed" ]; then echo "[실패] 되돌리지 못한 패치:$$failed. git diff --stat으로 확인합니다."; exit 1; fi; \
	else bash scripts/patch.sh revert fixes/$(V).patch; fi

# ---------------------------------------------------------------------------
# SAST(2부)
# ---------------------------------------------------------------------------
scan-semgrep: ## Semgrep CE로 shop-api를 검사합니다(02-02~02-04, 02-09)
	$(call require_pin,semgrep)
	@mkdir -p $(OUT)/semgrep
	$(REC) $(OUT)/semgrep -- $(DRUN) $(if $(BASELINE),$(GIT_SAFE),) -e SEMGREP_SEND_METRICS=off $(call img,semgrep) \
		semgrep scan $(foreach c,$(SEMGREP_CONFIGS),--config $(c)) --metrics off $(SEMGREP_ERROR) \
		$(if $(BASELINE),--baseline-commit $(BASELINE),) \
		--json-output=$(OUT)/semgrep/semgrep.json --sarif-output=$(OUT)/semgrep/semgrep.sarif $(SEMGREP_TARGET)

test-rules: ## 우리 Semgrep 규칙 테스트(ruleid:, ok:)를 돌립니다(02-03, 02-04)
	$(call require_pin,semgrep)
	$(DRUN) -e SEMGREP_SEND_METRICS=off $(call img,semgrep) semgrep --test --metrics off rules/semgrep

scan-opengrep: ## Opengrep을 기본·--taint-intrafile·--enable-interfile로 돌립니다(02-11)
	@command -v $(OPENGREP) >/dev/null || { echo "[멈춤] opengrep이 없습니다. tools.lock의 판(v2.1.0)을 설치하세요."; exit 1; }
	@mkdir -p $(OUT)/opengrep/$(OPENGREP_MODE_NAME)
	# opengrep 2.1.0에서 --json-output·--sarif-output 이름 그대로(P3 실측).
	$(REC) $(OUT)/opengrep/$(OPENGREP_MODE_NAME) -- $(OPENGREP) scan --config rules/semgrep $(OPENGREP_MODE) $(OPENGREP_ERROR) \
		--json-output=$(OUT)/opengrep/$(OPENGREP_MODE_NAME)/opengrep.json \
		--sarif-output=$(OUT)/opengrep/$(OPENGREP_MODE_NAME)/opengrep.sarif shop-api

scan-codeql: ## CodeQL CLI로 데이터베이스를 만들고 분석합니다(02-05, 공개 저장소 전제)
	@command -v $(CODEQL) >/dev/null || { echo "[멈춤] codeql CLI가 없습니다(선택 준비물)."; exit 1; }
	@test -f LICENSE || { echo "[멈춤] LICENSE가 없습니다. CodeQL 약관은 OSI 라이선스 코드베이스를 요구합니다."; exit 1; }
	@mkdir -p $(OUT)/codeql
	$(CODEQL) database create $(OUT)/codeql/db --language=javascript-typescript --source-root shop-api --overwrite
	# 묶음 경로 javascript-code-scanning.qls·javascript-security-extended.qls 확인(P3 실측). 결과가 있어도 종료 코드 0.
	$(REC) $(OUT)/codeql --name exit-code-$(CODEQL_SUITE) -- $(CODEQL) database analyze $(OUT)/codeql/db \
		--format=sarifv2.1.0 --output=$(OUT)/codeql/codeql-$(CODEQL_SUITE).sarif \
		--sarif-category=codeql-$(CODEQL_SUITE) --download \
		codeql/javascript-queries:codeql-suites/javascript-$(CODEQL_SUITE).qls

scan-eslint: ## eslint-plugin-security로 검사합니다. 경고만이면 0인 점을 봅니다(02-06)
	@mkdir -p $(OUT)/eslint
	$(REC) $(OUT)/eslint -- bash -c 'cd shop-api && npx --no-install eslint . $(ESLINT_ARGS) -f json -o ../$(OUT)/eslint/eslint.json'

scan-bandit: ## 짧은 Python 예제에 Bandit을 돌립니다(02-06)
	$(call require_pin,bandit)
	@mkdir -p $(OUT)/bandit
	$(REC) $(OUT)/bandit -- $(DRUN_OFFLINE) $(call img,bandit) -r examples/python-mini -f json -o $(OUT)/bandit/bandit.json

scan-gosec: ## Go 예제에 gosec(ghcr 이미지)을 돌립니다(02-06)
	$(call require_pin,gosec)
	@mkdir -p $(OUT)/gosec
	$(REC) $(OUT)/gosec -- docker run --rm -v "$(CURDIR)/examples/go-mini:/app" -w /app $(call img,gosec) \
		-fmt sarif -out /app/gosec.sarif ./...
	-@mv examples/go-mini/gosec.sarif $(OUT)/gosec/gosec.sarif 2>/dev/null

scan-spotbugs: ## shop-java를 컴파일하고 SpotBugs+FindSecBugs로 검사합니다(02-06)
	$(call require_pin,maven)
	@mkdir -p $(OUT)/spotbugs
	# 내려받은 Maven 의존성은 호스트 ~/.m2가 아니라 Docker 볼륨(security-ci-lab-m2)에 둡니다. make clean이 지웁니다.
	# 결과(spotbugsXml.xml)는 shop-java/target에서 out/spotbugs로 옮깁니다.
	$(REC) $(OUT)/spotbugs -- $(DRUN) -v security-ci-lab-m2:/root/.m2 $(call img,maven) \
		mvn -B -f shop-java/pom.xml compile spotbugs:check
	-@cp shop-java/target/spotbugsXml.xml $(OUT)/spotbugs/ 2>/dev/null; rm -rf shop-java/target

# ---------------------------------------------------------------------------
# 시크릿(3부)
# ---------------------------------------------------------------------------
scan-gitleaks: ## Gitleaks dir(현재 파일)와 git(커밋 기록) 검사를 합니다(03-02)
	$(call require_pin,gitleaks)
	@mkdir -p $(OUT)/gitleaks
	$(REC) $(OUT)/gitleaks --name exit-code-dir -- $(DRUN_OFFLINE) $(call img,gitleaks) \
		dir /src $(GITLEAKS_CONFIG_ARG) --redact -f json -r /src/$(OUT)/gitleaks/dir.json
	$(REC) $(OUT)/gitleaks --name exit-code-dir-sarif -- $(DRUN_OFFLINE) $(call img,gitleaks) \
		dir /src $(GITLEAKS_CONFIG_ARG) --redact -f sarif -r /src/$(OUT)/gitleaks/gitleaks.sarif
	$(REC) $(OUT)/gitleaks --name exit-code-git -- $(DRUN_OFFLINE) $(GIT_SAFE) $(call img,gitleaks) \
		git /src $(GITLEAKS_CONFIG_ARG) $(GITLEAKS_LOG_ARG) --redact -f json -r /src/$(OUT)/gitleaks/git.json
	# 커밋 기록 결과도 SARIF로 남겨 함께 올립니다(V07처럼 기록에만 있는 키, 08-04).
	$(REC) $(OUT)/gitleaks --name exit-code-git-sarif -- $(DRUN_OFFLINE) $(GIT_SAFE) $(call img,gitleaks) \
		git /src $(GITLEAKS_CONFIG_ARG) $(GITLEAKS_LOG_ARG) --redact -f sarif -r /src/$(OUT)/gitleaks/gitleaks-git.sarif

scan-betterleaks: ## Betterleaks로 같은 검사를 해 Gitleaks와 비교합니다(03-04)
	$(call require_pin,betterleaks)
	@mkdir -p $(OUT)/betterleaks
	# Betterleaks v1.10.1은 dir, --redact, -f, -r이 Gitleaks와 같습니다(P3 실측). 다만 .gitleaks.toml을 저절로 읽지 않아 -c로 줍니다.
	$(REC) $(OUT)/betterleaks -- $(DRUN_OFFLINE) $(call img,betterleaks) \
		dir /src -c /src/$(if $(filter 1,$(GITLEAKS_CUSTOM)),rules/gitleaks/gitleaks.toml,.gitleaks.toml) --redact -f json -r /src/$(OUT)/betterleaks/dir.json

scan-trufflehog: ## TruffleHog를 키 검증 없이(--no-verification) 돌립니다(03-04)
	$(call require_pin,trufflehog)
	@mkdir -p $(OUT)/trufflehog
	$(REC) $(OUT)/trufflehog --stdout $(OUT)/trufflehog/trufflehog.jsonl -- $(DRUN_OFFLINE) $(GIT_SAFE) $(call img,trufflehog) \
		git file:///src --no-verification --json --fail --fail-on-scan-errors

scan-detect-secrets: ## detect-secrets로 기준선을 만듭니다(03-04). uv가 필요합니다
	@mkdir -p $(OUT)/detect-secrets
	$(REC) $(OUT)/detect-secrets --stdout $(OUT)/detect-secrets/baseline.json -- \
		uvx --from 'detect-secrets==$(call ver,detect-secrets)' detect-secrets scan

# ---------------------------------------------------------------------------
# SCA·SBOM(4부)
# ---------------------------------------------------------------------------
scan-npm-audit: ## npm audit을 JSON으로 돌립니다(04-02)
	@mkdir -p $(OUT)/npm-audit
	$(REC) $(OUT)/npm-audit --stdout $(OUT)/npm-audit/npm-audit.json -- bash -c 'cd shop-api && npm audit --json $(NPM_AUDIT_ARGS)'

scan-osv: ## OSV-Scanner를 고정 이미지로 돌립니다. 128은 「패키지 못 찾음」입니다(04-02, 08-05)
	$(call require_pin,osv-scanner)
	@mkdir -p $(OUT)/osv
	$(REC) $(OUT)/osv --name exit-code-json -- $(DRUN) $(call img,osv-scanner) scan source -r $(OSV_CONFIG_ARG) \
		--format json --output-file /src/$(OUT)/osv/osv.json /src/shop-api
	$(REC) $(OUT)/osv -- $(DRUN) $(call img,osv-scanner) scan source -r $(OSV_CONFIG_ARG) \
		--format sarif --output-file /src/$(OUT)/osv/osv.sarif /src/shop-api

scan-pip-audit: ## 짧은 Python 예제에 pip-audit을 돌립니다(04-02). uv가 필요합니다
	@mkdir -p $(OUT)/pip-audit
	$(REC) $(OUT)/pip-audit -- uvx --from 'pip-audit==$(call ver,pip-audit)' pip-audit \
		-r examples/python-mini/requirements.txt -f json -o $(OUT)/pip-audit/pip-audit.json

scan-trivy-fs: ## Trivy fs(기본 vuln,secret)로 shop-api를 검사합니다(04-03, 04-04)
	$(call require_pin,trivy)
	@mkdir -p $(OUT)/trivy
	$(REC) $(OUT)/trivy --name exit-code-fs -- $(DRUN) -v $(TRIVY_CACHE_VOL):/cache $(call img,trivy) \
		fs --cache-dir /cache --format json --output /src/$(OUT)/trivy/fs.json $(TRIVY_ARGS) /src/shop-api
	$(REC) $(OUT)/trivy --name exit-code-fs-sarif -- $(DRUN) -v $(TRIVY_CACHE_VOL):/cache $(call img,trivy) \
		fs --cache-dir /cache --format sarif --output /src/$(OUT)/trivy/fs.sarif $(TRIVY_ARGS) /src/shop-api

scan-trivy-license: ## Trivy 라이선스 스캐너로 검사합니다(04-08)
	$(call require_pin,trivy)
	@mkdir -p $(OUT)/trivy
	$(REC) $(OUT)/trivy --name exit-code-license -- $(DRUN) -v $(TRIVY_CACHE_VOL):/cache $(call img,trivy) \
		fs --cache-dir /cache --scanners license --format json --output /src/$(OUT)/trivy/license.json $(TRIVY_ARGS) /src/shop-api

sbom-trivy: ## Trivy로 CycloneDX SBOM을 만듭니다. 형식 값은 cyclonedx입니다(04-06)
	$(call require_pin,trivy)
	@mkdir -p $(OUT)/sbom
	$(DRUN) -v $(TRIVY_CACHE_VOL):/cache $(call img,trivy) \
		fs --cache-dir /cache --format cyclonedx --output /src/$(OUT)/sbom/trivy.cdx.json /src/shop-api

scan-syft: ## Syft로 폴더·이미지 SBOM(CycloneDX·SPDX)을 만듭니다(04-06)
	$(call require_pin,syft)
	@mkdir -p $(OUT)/syft
	$(DRUN) $(call img,syft) dir:/src/shop-api \
		-o cyclonedx-json=/src/$(OUT)/syft/dir.cdx.json -o spdx-json=/src/$(OUT)/syft/dir.spdx.json
	$(DRUN) $(DOCKER_SOCK) $(call img,syft) docker:$(APP_IMAGE) \
		-o cyclonedx-json=/src/$(OUT)/syft/image.cdx.json -o spdx-json=/src/$(OUT)/syft/image.spdx.json

enrich: ## SCA 결과에 EPSS·KEV를 더합니다(04-05). 기본은 오프라인 파일, ARGS=--online이면 내려받습니다
	$(PY) scripts/enrich_epss_kev.py --input $(OUT)/trivy/fs.json --epss data/epss.json --kev data/kev.json \
		--reachability vex/shop-api.openvex.json --output $(OUT)/priority.md $(ARGS)

# ---------------------------------------------------------------------------
# 컨테이너·IaC·CI 설정(5부)
# ---------------------------------------------------------------------------
scan-trivy-image: ## Trivy로 shop-api 이미지를 검사합니다(05-02)
	$(call require_pin,trivy)
	@mkdir -p $(OUT)/trivy
	$(REC) $(OUT)/trivy --name exit-code-$(TRIVY_IMAGE_NAME) -- $(DRUN) $(DOCKER_SOCK) -v $(TRIVY_CACHE_VOL):/cache $(call img,trivy) \
		image --cache-dir /cache --format json --output /src/$(OUT)/trivy/$(TRIVY_IMAGE_NAME).json $(TRIVY_ARGS) $(APP_IMAGE)

scan-grype: ## Grype로 이미지나 SBOM을 검사합니다. --fail-on이면 종료 코드 2입니다(05-02, 04-06)
	$(call require_pin,grype)
	@mkdir -p $(OUT)/grype
	# GRYPE_DB_CACHE_DIR로 볼륨 캐시가 동작(P3 실측: 두 번째 실행부터 DB를 다시 받지 않음).
	$(REC) $(OUT)/grype --name exit-code$(if $(filter-out grype,$(GRYPE_NAME)),-$(GRYPE_NAME),) -- $(DRUN) $(DOCKER_SOCK) -v $(GRYPE_CACHE_VOL):/cache -e GRYPE_DB_CACHE_DIR=/cache \
		$(call img,grype) $(GRYPE_TARGET) -o json --file /src/$(OUT)/grype/$(GRYPE_NAME).json $(GRYPE_ARGS)

scan-hadolint: ## Hadolint로 Dockerfile을 검사합니다. 설정은 .hadolint.yaml(05-01)
	$(call require_pin,hadolint)
	@mkdir -p $(OUT)/hadolint
	# 작업 폴더(/src)의 .hadolint.yaml을 저절로 읽음(P3 실측: failure-threshold가 적용됨).
	$(REC) $(OUT)/hadolint -- $(DRUN_OFFLINE) $(call img,hadolint) hadolint $(HADOLINT_FILE)
	$(REC) $(OUT)/hadolint --name exit-code-sarif --stdout $(OUT)/hadolint/hadolint.sarif -- \
		$(DRUN_OFFLINE) $(call img,hadolint) hadolint --format sarif $(HADOLINT_FILE)

scan-checkov: ## Checkov로 Terraform과 매니페스트를 검사합니다. --soft-fail은 쓰지 않습니다(05-03)
	$(call require_pin,checkov)
	@for d in $(CHECKOV_DIRS); do \
		name=$$(echo $$d | tr '/' '-'); mkdir -p $(OUT)/checkov/$$name; \
		$(REC) $(OUT)/checkov/$$name -- $(DRUN) $(call img,checkov) -d /src/$$d -o cli -o sarif \
			--output-file-path /src/$(OUT)/checkov/$$name $(CHECKOV_ARGS); done

scan-trivy-config: ## trivy config로 Terraform·매니페스트·Dockerfile을 검사합니다(05-01, 05-03, 05-04)
	$(call require_pin,trivy)
	@for d in $(TRIVY_CONFIG_TARGETS); do \
		name=$$(echo $$d | tr '/' '-'); mkdir -p $(OUT)/trivy-config; \
		$(REC) $(OUT)/trivy-config --name exit-code-$$name -- $(DRUN) -v $(TRIVY_CACHE_VOL):/cache $(call img,trivy) \
			config --cache-dir /cache --format json --output /src/$(OUT)/trivy-config/$$name.json $(TRIVY_ARGS) /src/$$d; done

scan-kube-linter: ## kube-linter로 deploy/k8s를 검사합니다(05-04)
	$(call require_pin,kube-linter)
	@mkdir -p $(OUT)/kube-linter
	# 이미지 엔트리포인트는 kube-linter(P3 실측).
	$(REC) $(OUT)/kube-linter --stdout $(OUT)/kube-linter/kube-linter.sarif -- $(DRUN_OFFLINE) $(call img,kube-linter) \
		lint --config /src/deploy/k8s/.kube-linter.yaml --format sarif /src/deploy/k8s

scan-actionlint: ## actionlint로 워크플로를 검사합니다. 0·1·2·3 종료 코드(05-05)
	$(call require_pin,actionlint)
	@mkdir -p $(OUT)/actionlint
	$(REC) $(OUT)/actionlint -- $(DRUN_OFFLINE) $(call img,actionlint) -color
	$(REC) $(OUT)/actionlint --name exit-code-json --stdout $(OUT)/actionlint/actionlint.json -- \
		$(DRUN_OFFLINE) $(call img,actionlint) -format '{{json .}}' .github/workflows/*.yml ci/*.yml

scan-zizmor: ## zizmor를 차단용(plain)과 SARIF용으로 두 번 돌립니다(05-05, 08-04)
	$(call require_pin,zizmor)
	@mkdir -p $(OUT)/zizmor
	# 엔트리포인트는 zizmor, ci/*.yml도 인자로 받음(P3 실측). plain은 결과가 있으면 종료 14, SARIF는 0.
	$(REC) $(OUT)/zizmor -- $(DRUN_OFFLINE) $(call img,zizmor) --offline --format plain $(WORKFLOW_FILES)
	$(REC) $(OUT)/zizmor --name exit-code-sarif --stdout $(OUT)/zizmor/zizmor.sarif -- \
		$(DRUN_OFFLINE) $(call img,zizmor) --offline --format sarif $(WORKFLOW_FILES)

audit-permissions: ## 모든 워크플로의 permissions를 표로 모읍니다. 고칠 것이 있으면 1(08-08)
	$(PY) scripts/audit_permissions.py .github/workflows ci $(AUDIT_PERMISSIONS_ARGS)

check-trust-policy: ## OIDC 신뢰 정책의 sub 조건이 예시 값과 맞는지 봅니다. AWS는 부르지 않습니다(08-08)
	$(PY) scripts/check_trust_policy.py infra/aws-oidc/trust-policy.json infra/aws-oidc/sample-subs.json
	-$(PY) scripts/check_trust_policy.py infra/aws-oidc/trust-policy.legacy.json infra/aws-oidc/sample-subs.json

local-registry: ## 127.0.0.1:5000에 로컬 레지스트리를 켭니다(05-06, 05-07)
	$(call require_pin,registry)
	docker run -d --name security-ci-lab-registry -p 127.0.0.1:5000:5000 $(call img,registry)

# 서명(05-06). 키 쌍은 저장소 맨 위에 만듭니다. cosign.key는 .gitignore에 있고 cosign.pub은 커밋해도 됩니다.
# cosign 컨테이너는 ZAP과 같은 방식으로 127.0.0.1:5000 레지스트리에 닿습니다. 기본은 host-gateway(이미지 주소의 127.0.0.1을
# host.docker.internal로 바꿈), Linux에서는 ZAP_NETWORK=host. 로컬 레지스트리는 HTTP라 두 allow 옵션을 줍니다(P3 실측).
COSIGN_RUN = docker run --rm $(ZAP_NET_ARGS) -v "$(CURDIR):/src" -w /src -e COSIGN_PASSWORD $(call img,cosign)
COSIGN_REG = --allow-http-registry --allow-insecure-registry
IMAGE_DOCKER = $(if $(filter host,$(ZAP_NETWORK)),$(IMAGE),$(subst 127.0.0.1,host.docker.internal,$(IMAGE)))

cosign-keygen: ## 서명 키 쌍(cosign.key, cosign.pub)을 만듭니다. COSIGN_PASSWORD 환경 변수를 씁니다(05-06)
	$(call require_pin,cosign)
	@test ! -f $(COSIGN_KEY) || { echo "[멈춤] $(COSIGN_KEY)가 이미 있습니다. 지우고 다시 만들 때만 손으로 지웁니다."; exit 1; }
	$(COSIGN_RUN) generate-key-pair

cosign-sign: ## 다이제스트 참조 이미지에 서명합니다. 예: make cosign-sign IMAGE=127.0.0.1:5000/shop-api@sha256:…(05-06)
	$(call require_pin,cosign)
	@echo "$(IMAGE)" | grep -q '@sha256:' || { echo "[멈춤] IMAGE는 태그가 아니라 @sha256: 다이제스트 참조로 줍니다."; exit 1; }
	# 로컬 레지스트리 실습이라 투명성 로그(Rekor)에 올리지 않습니다. 두 옵션은 함께 써야 합니다(P3 실측, cosign v3.1.6).
	$(COSIGN_RUN) sign --key /src/$(COSIGN_KEY) $(COSIGN_REG) --tlog-upload=false --use-signing-config=false --yes $(IMAGE_DOCKER)

cosign-verify: ## 서명을 검증합니다. 예: make cosign-verify IMAGE=127.0.0.1:5000/shop-api@sha256:…(05-06)
	$(call require_pin,cosign)
	$(COSIGN_RUN) verify --key /src/$(COSIGN_PUB) $(COSIGN_REG) --insecure-ignore-tlog=true $(IMAGE_DOCKER)

verify-before-deploy: ## 배포 전에 다이제스트 참조와 서명을 확인합니다. 예: make verify-before-deploy IMAGE=…(05-06, 08-09)
	@IMAGE='$(IMAGE)' IMAGE_DOCKER='$(IMAGE_DOCKER)' COSIGN_PUB='$(COSIGN_PUB)' COSIGN_IMAGE='$(call img,cosign)' \
		NET_ARGS='$(ZAP_NET_ARGS)' bash scripts/verify-before-deploy.sh

# ---------------------------------------------------------------------------
# DAST·API(6·7부)
# ---------------------------------------------------------------------------
dast-guard:
	@# 경로까지는 허용합니다(예: http://127.0.0.1:8080/search?q=sale). 호스트는 두 이름만 받습니다(P3 실측으로 고침).
	@echo "$(DAST_TARGET)" | grep -Eq '^http://(127\.0\.0\.1|host\.docker\.internal):[0-9]{1,5}(/[^[:space:]@]*)?$$' || \
		{ echo "[멈춤] DAST_TARGET=$(DAST_TARGET)는 허용 범위 밖입니다. 127.0.0.1이나 host.docker.internal의 포트(와 경로)만 씁니다(06-02)."; exit 1; }

active-guard:
	@[ "$(CONFIRM)" = "yes" ] || { echo "[멈춤] 능동 스캔입니다. templates/scan-permission.md를 채운 뒤 CONFIRM=yes를 주세요(06-02, 06-06)."; exit 1; }

scan-zap-baseline: dast-guard ## ZAP 기본 스캔(수동 규칙만). 경고만 있으면 종료 코드 2입니다(06-03~06-05)
	$(call require_pin,zap)
	@mkdir -p $(OUT)/zap/baseline && chmod a+rwx $(OUT)/zap/baseline
	@if [ -n "$(ZAP_RULES)" ]; then cp $(ZAP_RULES) $(OUT)/zap/baseline/rules.tsv; fi
	@cp zap/exclude_hook.py $(OUT)/zap/baseline/exclude_hook.py
	$(REC) $(OUT)/zap/baseline -- docker run --rm $(ZAP_NET_ARGS) -v "$(CURDIR)/$(OUT)/zap/baseline:/zap/wrk:rw" \
		$(call img,zap) zap-baseline.py -t $(ZAP_TARGET)$(ZAP_START) $(if $(ZAP_RULES),-c rules.tsv,) $(ZAP_HOOK) \
		-r report.html -x report.xml -J report.json $(ZAP_ARGS)
	$(PY) scripts/redact.py $(OUT)/zap/baseline/report.json $(OUT)/zap/baseline/report.xml $(OUT)/zap/baseline/report.html

zap-gen-rules: dast-guard ## 기본 스캔을 돌려 규칙 파일 초안(rules.tsv, 모두 WARN)을 만듭니다. 고쳐 쓴 뒤 ZAP_RULES로 줍니다(06-05)
	$(call require_pin,zap)
	@mkdir -p $(OUT)/zap/gen && chmod a+rwx $(OUT)/zap/gen
	@cp zap/exclude_hook.py $(OUT)/zap/gen/exclude_hook.py
	$(REC) $(OUT)/zap/gen -- docker run --rm $(ZAP_NET_ARGS) -v "$(CURDIR)/$(OUT)/zap/gen:/zap/wrk:rw" \
		$(call img,zap) zap-baseline.py -t $(ZAP_TARGET)$(ZAP_START) -g rules.tsv $(ZAP_HOOK) $(ZAP_ARGS)
	@echo "[안내] $(OUT)/zap/gen/rules.tsv를 rules/zap/ 아래로 복사해 고친 뒤 make scan-zap-baseline ZAP_RULES=… 로 씁니다."

scan-zap-auth: dast-guard ## 인증 헤더를 붙여 기본 스캔합니다. TOKEN=… 필요(06-07)
	$(call require_pin,zap)
	@test -n "$(TOKEN)" || { echo "[멈춤] TOKEN을 주세요. 예: make scan-zap-auth TOKEN=\$$(make -s token)"; exit 1; }
	@mkdir -p $(OUT)/zap/auth && chmod a+rwx $(OUT)/zap/auth
	@cp zap/exclude_hook.py $(OUT)/zap/auth/exclude_hook.py
	# ZAP_AUTH_HEADER_SITE로 인증 헤더를 대상 호스트에만 붙입니다. 다른 호스트로 토큰이 나가지 않게 합니다(06-07).
	@echo "[실행] 인증 헤더(Bearer ***)를 붙여 ZAP 기본 스캔. 토큰은 화면에 찍지 않습니다"; $(REC) $(OUT)/zap/auth -- docker run --rm $(ZAP_NET_ARGS) -e ZAP_AUTH_HEADER_VALUE="Bearer $(TOKEN)" \
		-e ZAP_AUTH_HEADER_SITE="$(ZAP_AUTH_SITE)" \
		-v "$(CURDIR)/$(OUT)/zap/auth:/zap/wrk:rw" $(call img,zap) zap-baseline.py -t $(ZAP_TARGET)$(ZAP_START) $(ZAP_HOOK) \
		-r report.html -x report.xml -J report.json $(ZAP_ARGS)
	$(PY) scripts/redact.py $(OUT)/zap/auth/report.json $(OUT)/zap/auth/report.xml $(OUT)/zap/auth/report.html

token: dast-guard ## 테스트 사용자로 로그인해 JWT만 출력합니다(06-07, 07-02). LAB_PASSWORD 필요
	@test -n "$$LAB_PASSWORD" || { echo "[멈춤] LAB_PASSWORD 환경 변수를 주세요(shop-api/db/seed.js의 FAKE- 비밀번호)." >&2; exit 1; }
	@curl -fsS -X POST "$(DAST_TARGET)/api/auth/login" -H 'content-type: application/json' \
		-d "{\"email\":\"$(LAB_USER)\",\"password\":\"$$LAB_PASSWORD\"}" | jq -r .token

scan-zap-full: dast-guard active-guard ## ZAP 전체 스캔(능동). 로컬 스테이징에서만 돌립니다(06-06)
	$(call require_pin,zap)
	@mkdir -p $(OUT)/zap/full && chmod a+rwx $(OUT)/zap/full
	@if [ -n "$(ZAP_RULES)" ]; then cp $(ZAP_RULES) $(OUT)/zap/full/rules.tsv; fi
	@cp zap/exclude_hook.py $(OUT)/zap/full/exclude_hook.py
	# 훅이 $(DAST_EXCLUDE_PATH)를 spider·능동 스캔에서 뺍니다. 그래도 make up-isolated로 앱을 격리해 두는 것을 권합니다.
	$(REC) $(OUT)/zap/full -- docker run --rm $(ZAP_NET_ARGS) -v "$(CURDIR)/$(OUT)/zap/full:/zap/wrk:rw" \
		$(call img,zap) zap-full-scan.py -t $(ZAP_TARGET)$(ZAP_START) $(if $(ZAP_RULES),-c rules.tsv,) $(ZAP_HOOK) \
		-r report.html -x report.xml -J report.json $(ZAP_ARGS)
	$(PY) scripts/redact.py $(OUT)/zap/full/report.json $(OUT)/zap/full/report.xml $(OUT)/zap/full/report.html

scan-zap-api: dast-guard ## OpenAPI 스펙으로 ZAP API 스캔. 기본은 -S 안전 모드(06-09)
	$(call require_pin,zap)
	@if [ "$(ZAP_API_MODE)" != "safe" ]; then $(MAKE) -s active-guard CONFIRM=$(CONFIRM); fi
	@mkdir -p $(OUT)/zap/api && chmod a+rwx $(OUT)/zap/api
	# 스펙 사본에서 $(DAST_EXCLUDE_PATH)를 지웁니다. API 스캔은 스펙의 경로를 실제로 부르기 때문입니다(P3 실측).
	@$(PY) scripts/openapi_exclude.py shop-api/openapi.yaml $(DAST_EXCLUDE_PATH) | \
		sed 's#http://127.0.0.1:8080#$(ZAP_TARGET)#g' > $(OUT)/zap/api/openapi.yaml
	@cp rules/zap/api.tsv $(OUT)/zap/api/rules.tsv
	@cp zap/exclude_hook.py $(OUT)/zap/api/exclude_hook.py
	$(REC) $(OUT)/zap/api --name exit-code-$(ZAP_API_MODE) -- docker run --rm $(ZAP_NET_ARGS) \
		-v "$(CURDIR)/$(OUT)/zap/api:/zap/wrk:rw" $(call img,zap) zap-api-scan.py -t openapi.yaml -f openapi \
		-c rules.tsv $(if $(filter safe,$(ZAP_API_MODE)),-S,) $(ZAP_HOOK) \
		-r report-$(ZAP_API_MODE).html -x report-$(ZAP_API_MODE).xml -J report-$(ZAP_API_MODE).json $(ZAP_ARGS)
	$(PY) scripts/redact.py $(OUT)/zap/api/report-$(ZAP_API_MODE).json $(OUT)/zap/api/report-$(ZAP_API_MODE).xml \
		$(OUT)/zap/api/report-$(ZAP_API_MODE).html

scan-zap-af: dast-guard ## ZAP Automation Framework 계획 파일을 돌립니다. PLAN=zap/…yaml(06-08)
	$(call require_pin,zap)
	@case "$(PLAN)" in *full-staging*|*api*) $(MAKE) -s active-guard CONFIRM=$(CONFIRM);; esac
	@mkdir -p $(OUT)/zap/af/spec && chmod -R a+rwx $(OUT)/zap/af
	# 계획의 excludePaths와 별도로, openapi 작업이 읽는 스펙 사본에서도 $(DAST_EXCLUDE_PATH)를 지웁니다.
	@$(PY) scripts/openapi_exclude.py shop-api/openapi.yaml $(DAST_EXCLUDE_PATH) > $(OUT)/zap/af/spec/openapi.yaml
	# TOKEN이 없으면 인증 헤더 환경 변수를 아예 넘기지 않습니다(빈 Authorization 헤더 방지, 06-07).
	$(REC) $(OUT)/zap/af --name exit-code-$(basename $(notdir $(PLAN))) -- docker run --rm $(ZAP_NET_ARGS) \
		-e TARGET=$(ZAP_TARGET) -e START=$(ZAP_START) \
		$(if $(TOKEN),-e ZAP_AUTH_HEADER_VALUE="Bearer $(TOKEN)" -e ZAP_AUTH_HEADER_SITE="$(ZAP_AUTH_SITE)",) \
		-v "$(CURDIR)/zap:/zap/wrk/plans:ro" -v "$(CURDIR)/$(OUT)/zap/af/spec:/zap/wrk/spec:ro" \
		-v "$(CURDIR)/$(OUT)/zap/af:/zap/wrk/out:rw" \
		$(call img,zap) zap.sh -cmd -autorun /zap/wrk/plans/$(notdir $(PLAN))
	$(PY) scripts/redact.py $$(ls $(OUT)/zap/af/*.json $(OUT)/zap/af/*.xml $(OUT)/zap/af/*.html 2>/dev/null | grep -v '\.redacted\.')

scan-schemathesis: dast-guard ## Schemathesis로 스펙 기반 퍼징을 합니다. 먼저 make reset(07-02)
	@mkdir -p $(OUT)/schemathesis
	# $(DAST_EXCLUDE_PATH)는 앱이 바깥으로 요청을 보내게 만들 수 있어 뺍니다(07-02).
	$(REC) $(OUT)/schemathesis -- uvx --from 'schemathesis==$(call ver,schemathesis)' schemathesis run shop-api/openapi.yaml \
		--url $(DAST_TARGET) --exclude-path $(DAST_EXCLUDE_PATH) --report html --report-dir $(OUT)/schemathesis $(ST_ARGS)
	-@$(PY) scripts/redact.py $$(find $(OUT)/schemathesis -type f \( -name '*.html' -o -name '*.ndjson' -o -name '*.json' \) ! -name '*.redacted.*' 2>/dev/null)

scan-schemathesis-authz: dast-guard ## 사용자 둘(alice, bob)로 object_level_authorization 검사를 돌립니다(07-03). 비밀번호 두 개 필요
	@test -n "$$ALICE_PASSWORD" -a -n "$$BOB_PASSWORD" || { echo "[멈춤] ALICE_PASSWORD, BOB_PASSWORD를 주세요(shop-api/db/seed.js의 FAKE- 비밀번호)."; exit 1; }
	@mkdir -p $(OUT)/schemathesis-authz && chmod 700 $(OUT)/schemathesis-authz
	# 토큰은 out/ 아래 파일에만 씁니다(out/은 .gitignore). schemathesis-peers.toml이 이 파일을 읽습니다.
	@login() { curl -fsS -X POST "$(DAST_TARGET)/api/auth/login" -H 'content-type: application/json' \
		-d "{\"email\":\"$$1\",\"password\":\"$$2\"}" | jq -r .token; }; \
		a=$$(login alice@example.com "$$ALICE_PASSWORD") && b=$$(login bob@example.com "$$BOB_PASSWORD") && \
		A="$$a" B="$$b" $(PY) -c 'import json,os; print(json.dumps({"auth":[{"name":"alice","fixedHeaders":[{"name":"Authorization","value":"Bearer "+os.environ["A"]}]},{"name":"bob","fixedHeaders":[{"name":"Authorization","value":"Bearer "+os.environ["B"]}]}]}))' \
		> $(OUT)/schemathesis-authz/auth.json
	$(REC) $(OUT)/schemathesis-authz -- uvx --from 'schemathesis==$(call ver,schemathesis)' schemathesis --config-file schemathesis-peers.toml \
		run shop-api/openapi.yaml --url $(DAST_TARGET) --exclude-path $(DAST_EXCLUDE_PATH) \
		--checks object_level_authorization --report ndjson --report-dir $(OUT)/schemathesis-authz $(ST_ARGS)
	@rm -f $(OUT)/schemathesis-authz/auth.json
	-@$(PY) scripts/redact.py $$(find $(OUT)/schemathesis-authz -type f -name '*.ndjson' ! -name '*.redacted.*' 2>/dev/null)

redact: ## ZAP·Schemathesis 출력의 Attack·Evidence 값을 가립니다(7절 2항)
	$(PY) scripts/redact.py $$(find $(OUT)/zap $(OUT)/schemathesis -type f \( -name '*.json' -o -name '*.xml' -o -name '*.ndjson' -o -name '*.html' \) ! -name '*.redacted.*' 2>/dev/null)

test-security: ## shop-api 보안 테스트(7부)를 돌립니다
	@mkdir -p $(OUT)/test-security
	$(REC) $(OUT)/test-security -- bash -c 'cd shop-api && npm test'

# ---------------------------------------------------------------------------
# 결과 모으기(8·9부)
# ---------------------------------------------------------------------------
sarif-merge: ## out/ 아래 SARIF를 하나로 합칩니다(02-08, 08-02)
	$(PY) scripts/sarif_merge.py -o $(OUT)/merged.sarif --table $(OUT)/sarif-table.md $$(find $(OUT) -name '*.sarif' ! -name 'merged.sarif' 2>/dev/null | sort)

matrix: ## out/ 결과로 탐지 매트릭스의 실측 칸을 채웁니다(06-11, 10-02)
	$(PY) scripts/matrix.py --out-dir $(OUT) --matrix docs/detection-matrix.md --write $(OUT)/detection-matrix.md
	@echo "[안내] 확인한 뒤 cp $(OUT)/detection-matrix.md docs/detection-matrix.md 로 옮깁니다."

pr-summary: ## 합친 SARIF에서 새 문제만 묶어 PR 요약 댓글을 만듭니다(09-04)
	$(PY) scripts/pr_summary.py --sarif $(OUT)/merged.sarif --output $(OUT)/pr-summary.md $(PR_SUMMARY_ARGS)

metrics: ## DefectDojo에서 내보낸 결과로 월간 지표를 계산합니다(09-05)
	$(PY) scripts/metrics.py --findings data/defectdojo-findings.sample.json --exceptions exceptions/exceptions.json

test-scripts: ## scripts/의 Python 단위 테스트를 돌립니다
	$(PY) -m unittest discover -s scripts/tests

snapshot: ## out/<TOOL>을 out/<TOOL>-<NAME>으로 복사해 다음 실행에 덮이지 않게 합니다. 예: make snapshot TOOL=osv NAME=before
	@test -n "$(TOOL)" -a -n "$(NAME)" || { echo "TOOL과 NAME을 주세요. 예: make snapshot TOOL=osv NAME=before"; exit 1; }
	@test -d $(OUT)/$(TOOL) || { echo "[멈춤] $(OUT)/$(TOOL)이 없습니다."; exit 1; }
	rm -rf $(OUT)/$(TOOL)-$(NAME) && cp -R $(OUT)/$(TOOL) $(OUT)/$(TOOL)-$(NAME)

timings: ## out/ 아래 *.seconds를 「도구, 단계, 초」 표로 모읍니다(08-10)
	@echo "| 도구 | 단계 | 초 |"; echo "|---|---|---|"
	@find $(OUT) -name '*.seconds' 2>/dev/null | sort | while read -r f; do \
		d=$${f#$(OUT)/}; echo "| $${d%/*} | $$(basename $$f .seconds) | $$(cat $$f) |"; done

# ---------------------------------------------------------------------------
# 실습 도우미
# ---------------------------------------------------------------------------
plant-v07: ## V07 실습 브랜치를 만듭니다(.env를 넣었다 지우는 커밋 둘)(03-02, 03-05)
	bash scripts/plant-v07.sh

capstone-pr: ## 캡스톤 PR 브랜치를 만듭니다. 예: make capstone-pr PR=1(10-03)
	@test -n "$(PR)" || { echo "PR 번호(1~6)를 주세요. 예: make capstone-pr PR=1"; exit 1; }
	@f=$$(ls capstone/pr$(PR)-*.patch 2>/dev/null | head -1); test -n "$$f" || { echo "capstone/pr$(PR)-*.patch 없음"; exit 1; }; \
		if ! git diff --quiet || ! git diff --cached --quiet; then \
			echo "[멈춤] 커밋하지 않은 변경이 있습니다. make fix-all 결과를 먼저 기본 브랜치에 커밋합니다(10-03 2절)."; exit 1; fi; \
		git switch -c capstone/pr$(PR) && git apply --index "$$f" && \
		git commit -m "capstone: PR$(PR) 시험 ($$f)" && echo "[준비] 브랜치 capstone/pr$(PR). 공개 포크에 push해 PR을 여세요."

# ---------------------------------------------------------------------------
# 부별 추가 명령: 11부(mk/ai.mk), 12부(mk/extra.mk). 파일이 없어도 멈추지 않습니다.
# ---------------------------------------------------------------------------
-include mk/*.mk

# ---------------------------------------------------------------------------
# 3-10 이미지 게이트와 4-10 Nuclei(2026-12-20에 더함. 앞 수업들이 인용하는 줄 번호가 바뀌지 않게 파일 끝에 둡니다)
# ---------------------------------------------------------------------------
# 이미지 게이트(3-10): push-if-clean이 이 인자로 이미지를 검사하고, 종료 코드가 0일 때만 PUSH_IMAGE로 올립니다.
# 예외 파일을 더하려면 IMAGE_GATE_ARGS에 "--ignorefile /src/exceptions/trivy-image.yaml"을 덧붙입니다.
IMAGE_GATE_ARGS ?= --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1
PUSH_IMAGE ?= 127.0.0.1:5000/shop-api:checked
.PHONY: push-if-clean
push-if-clean: ## 이미지를 Trivy로 검사해 통과할 때만 PUSH_IMAGE(기본 127.0.0.1:5000)로 올립니다(3-10)
	@# 빌드 → 스캔 → 통과할 때만 푸시. 검사 결과는 out/trivy/image-gate.json, 종료 코드는 out/trivy/exit-code-image-gate.txt.
	@$(MAKE) --no-print-directory scan-trivy-image TRIVY_IMAGE_NAME=image-gate TRIVY_ARGS="$(IMAGE_GATE_ARGS)" STRICT=0
	@code=$$(cat $(OUT)/trivy/exit-code-image-gate.txt); \
	if [ "$$code" != "0" ]; then echo "[멈춤] 이미지 검사 종료 코드 $$code. $(PUSH_IMAGE)로 올리지 않습니다(결과: $(OUT)/trivy/image-gate.json)"; exit 1; fi
	docker tag $(APP_IMAGE) $(PUSH_IMAGE)
	docker push $(PUSH_IMAGE)
	@echo "[푸시] 검사를 통과한 이미지만 $(PUSH_IMAGE)로 올렸습니다"

# Nuclei(4-10): 이미지는 tools.lock 다이제스트, 템플릿 묶음은 tools.lock의 nuclei-templates 줄(태그와 커밋)로 고정합니다.
# make nuclei-templates가 한 번 받아 out/nuclei-templates/<태그>에 둡니다. 실행 때는 -duc로 최신 템플릿을 받지 않습니다.
NUCLEI_TPL_VER = $(call ver,nuclei-templates)
NUCLEI_TPL_SHA = $(shell awk -F'[[:space:]]*[|][[:space:]]*' '$$1=="nuclei-templates" {print substr($$9,1,40)}' tools.lock)
NUCLEI_TPL_DIR = $(OUT)/nuclei-templates/$(NUCLEI_TPL_VER)
# 공개 템플릿에서 고를 심각도. 팀 템플릿(rules/nuclei)은 우리 규칙이라 심각도와 상관없이 모두 돌립니다.
NUCLEI_SEVERITY ?= high,critical
# 초당 요청 수 상한(-rl). 내 PC의 작은 앱이라 낮게 둡니다.
NUCLEI_RATE ?= 20
NUCLEI_ARGS ?=
# 안전 옵션: -duc 갱신 확인 끔, -ni 바깥 OAST 서버(interactsh) 끔, -or·-ot 결과 파일에서 요청·응답 원문과 템플릿 본문 뺌,
# -pt http HTTP 템플릿만, -etags 서비스 거부·퍼징·무차별 대입·침입적 템플릿 뺌. 퍼징 모드(-dast)는 쓰지 않습니다.
# -nmhe: 오류(시간 초과)가 30번 쌓여도 대상을 건너뛰지 않고 끝까지 봅니다. 이 옵션 없이 돌린 4-10 첫 실측에서 「Skipped … unresponsive」 줄이 나왔습니다.
NUCLEI_SAFE = -duc -ni -or -ot -nc -pt http -etags dos,fuzz,bruteforce,intrusive -rl $(NUCLEI_RATE) -nmhe
# 템플릿 묶음의 기본 제외 목록(.nuclei-ignore)을 Nuclei 설정 자리에 읽기 전용으로 붙입니다.
NUCLEI_IGNORE = -v "$(CURDIR)/$(NUCLEI_TPL_DIR)/.nuclei-ignore:/root/.config/nuclei/.nuclei-ignore:ro"

.PHONY: nuclei-templates scan-nuclei
nuclei-templates: ## Nuclei 템플릿을 tools.lock의 태그로 받고 커밋이 맞는지 확인합니다. 한 번 받으면 다시 받지 않습니다(4-10)
	@dir='$(NUCLEI_TPL_DIR)'; sha='$(NUCLEI_TPL_SHA)'; \
	if [ -f "$$dir/.pinned-commit" ] && [ "$$(cat "$$dir/.pinned-commit")" = "$$sha" ]; then \
		echo "[템플릿] $(NUCLEI_TPL_VER)(커밋 $${sha:0:12}) 이미 있음 -> $$dir"; exit 0; fi; \
	rm -rf "$$dir" "$$dir.tmp"; mkdir -p "$$(dirname "$$dir")"; \
	echo "[템플릿] nuclei-templates $(NUCLEI_TPL_VER) 받는 중(약 100MB)"; \
	git -c advice.detachedHead=false clone --quiet --depth 1 --branch '$(NUCLEI_TPL_VER)' \
		https://github.com/projectdiscovery/nuclei-templates.git "$$dir.tmp" || exit 1; \
	got=$$(git -c safe.directory='*' -C "$$dir.tmp" rev-parse HEAD); \
	if [ "$$got" != "$$sha" ]; then echo "[멈춤] 태그 $(NUCLEI_TPL_VER)의 커밋($$got)이 tools.lock($$sha)과 다릅니다. 태그가 옮겨졌을 수 있습니다."; rm -rf "$$dir.tmp"; exit 1; fi; \
	rm -rf "$$dir.tmp/.git"; echo "$$sha" > "$$dir.tmp/.pinned-commit"; mv "$$dir.tmp" "$$dir"; \
	echo "[템플릿] 커밋 $$sha 확인 -> $$dir"

scan-nuclei: dast-guard nuclei-templates ## Nuclei 공개 템플릿과 팀 템플릿(rules/nuclei)을 돌리고 결과 수를 셉니다(4-10)
	$(call require_pin,nuclei)
	@mkdir -p $(OUT)/nuclei && chmod a+rwx $(OUT)/nuclei && rm -f $(OUT)/nuclei/*.ndjson
	# 대상은 dast-guard를 통과한 주소 하나뿐입니다. 결과 파일에는 요청·응답 원문과 템플릿 본문을 남기지 않습니다(-or -ot).
	# 찾은 결과 줄(표준 출력)은 화면 대신 *.stdout.txt에만 씁니다. 화면에는 아래 가린 사본의 요약만 보여 줍니다.
	$(REC) $(OUT)/nuclei --name exit-code-public --stdout $(OUT)/nuclei/public.stdout.txt -- docker run --rm $(ZAP_NET_ARGS) $(NUCLEI_IGNORE) \
		-v "$(CURDIR)/$(NUCLEI_TPL_DIR):/root/nuclei-templates:ro" -v "$(CURDIR)/$(OUT)/nuclei:/out:rw" $(call img,nuclei) \
		-u $(ZAP_TARGET) -t /root/nuclei-templates -s $(NUCLEI_SEVERITY) $(NUCLEI_SAFE) -jle /out/public.ndjson $(NUCLEI_ARGS)
	$(REC) $(OUT)/nuclei --name exit-code-team --stdout $(OUT)/nuclei/team.stdout.txt -- docker run --rm $(ZAP_NET_ARGS) $(NUCLEI_IGNORE) \
		-v "$(CURDIR)/rules/nuclei:/team:ro" -v "$(CURDIR)/$(OUT)/nuclei:/out:rw" $(call img,nuclei) \
		-u $(ZAP_TARGET) -t /team $(NUCLEI_SAFE) -jle /out/team.ndjson $(NUCLEI_ARGS)
	@for f in public team; do [ -e $(OUT)/nuclei/$$f.ndjson ] || : > $(OUT)/nuclei/$$f.ndjson; done  # Linux 러너에서는 컨테이너가 root로 만든 파일이라 touch가 실패합니다
	$(PY) scripts/redact.py $(OUT)/nuclei/public.ndjson $(OUT)/nuclei/team.ndjson
	@# Nuclei는 결과가 있어도 종료 코드 0으로 끝나므로(4-10 실측) 결과 수를 count-*.txt로 따로 남깁니다. CI는 이 수로 판정합니다.
	@$(PY) scripts/nuclei_count.py $(OUT)/nuclei public team
