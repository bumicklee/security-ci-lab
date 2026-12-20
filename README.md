<!-- README.md: security-ci-lab 실습 저장소의 첫 안내서입니다. -->

# security-ci-lab

인프런 강의 「보안 테스트를 CI에 넣기: SAST·SCA·DAST 실전」과 같은 이름의 블로그 시리즈가 함께 쓰는 실습 저장소입니다. 일부러 취약하게 만든 작은 쇼핑몰 API(`shop-api`)와, 그 앱을 검사하는 도구 설정·규칙·워크플로·양식이 들어 있습니다.

- **강의 수강생:** 이 저장소(`https://github.com/bumicklee/security-ci-lab.git`)를 받아 씁니다(1-2 수업). PR 실습(5-1 수업)은 **내 계정으로 포크**한 뒤 포크에서 합니다. 수업별로 쓰는 곳은 [6. 강의 수업별 안내](#6-강의-수업별-안내)에 있습니다.
- **번호 읽는 법:** 파일 주석과 아래 표의 `NN-MM`(예: `04-07`)은 블로그 글 번호입니다. 강의 수업 번호(예: `3-7`)와 다릅니다. 두 번호의 짝은 6절 표에 있습니다.
- **강의 범위:** 강의는 SAST·SCA·DAST와 파이프라인(블로그 1·2·4·6·8부의 일부)을 다룹니다. `capstone/`, `ai/`, `supplychain/`, 시크릿·컨테이너·IaC 실습 파일은 블로그 시리즈용이며 강의에서는 쓰지 않습니다.

> **주의.** 이 앱은 일부러 취약합니다. 내 PC의 `127.0.0.1`에서만 켭니다. 인터넷에 열린 서버나 회사 네트워크에 올리지 않습니다.

## 1. 무엇이 들어 있나

| 폴더·파일 | 내용 | 처음 쓰는 블로그 글 |
|---|---|---|
| `shop-api/` | 실습 앱(Node.js, Express, SQLite). 취약점 V01~V24가 심겨 있습니다 | 01-08 |
| `shop-java/` | SpotBugs 비교용 짧은 Java 예제 | 02-06 |
| `examples/` | Bandit·gosec·pip-audit 비교용 짧은 Python·Go 예제 | 02-06 |
| `fixes/` | 취약점마다 고치는 패치(`V01.patch`~`V24.patch`, V07은 안내문). 11부 전용 `V25.patch`는 따로 적용합니다 | 02-02 |
| `rules/` | 우리가 쓴 Semgrep 규칙, Gitleaks 사내 규칙, ZAP 규칙 파일, Nuclei 팀 템플릿(강의 4-10) | 02-03 |
| `zap/` | ZAP Automation Framework 계획 파일 | 06-08 |
| `exceptions/` | 만료일이 있는 예외 목록 | 08-05 |
| `policy/` | PR 차단 기준(`security-gate.json`) | 08-04 |
| `vex/` | V09의 「영향 없음」 기록(OpenVEX) | 04-04 |
| `infra/`, `deploy/` | 일부러 잘못 설정한 Terraform·Kubernetes 파일(적용하지 않습니다) | 05-03 |
| `.github/workflows/`, `ci/` | 실습용 워크플로와 GitHub·GitLab·Jenkins 파이프라인 예 | 01-03 |
| `scripts/` | 결과 합치기·판정·예외 검사 같은 작은 Python 스크립트(표준 라이브러리만) | 02-08 |
| `templates/` | 허가서, 판단표, 예외 신청, 정책 같은 양식 | 01-04 |
| `capstone/` | 10-03에서 여는 시험용 PR 패치 | 10-03 |
| `ai/` | 11부 로컬 LLM 랩: Ollama compose, `ai.lock`, 프롬프트, PR-Agent 설정, 리뷰 지침, AI 리뷰 워크플로 두 모양, ZAP LLM·promptfoo·garak 설정, ML-BOM | 11-01 |
| `supplychain/` | 12-01 악성 패키지 랩: GuardDog 대상 목록, `ignore-scripts` 예시 | 12-01 |
| `mk/` | 부별 추가 make 대상(`ai.mk` 11부, `extra.mk` 12부). 루트 Makefile이 읽습니다 | 11-01 |
| `docs/` | 앱 파일 안내, 취약 의존성, 탐지 매트릭스, 종료 코드 표 | 01-08 |
| `tools.lock` | 모든 도구의 판과 이미지 다이제스트 | 01-08 |
| `Makefile` | 모든 실습 명령. `make help`로 목록을 봅니다 | 01-08 |

## 2. 준비물

| 준비물 | 기준 | 확인 명령 |
|---|---|---|
| Docker | Docker Desktop 또는 Docker Engine + Compose v2 | `docker compose version` |
| git, make, curl, jq | 아무 최신 판 | `make doctor` |
| Python | 3.11 이상(스크립트가 `tomllib`을 씁니다) | `python3 --version` |
| Node.js | 24 계열 `24.15.0` 이상 또는 `26` 이상(`shop-api/package.json`의 engines). npm은 12(`npx npm@12.2.3`도 됨) | `node --version` |
| uv | pip-audit, detect-secrets, Schemathesis를 `uvx`로 돌릴 때만 | `uv --version` |
| GitHub 계정 | 강의 5-1과 블로그 8부 실습은 자기 **공개** 포크에서 합니다 | |

`make doctor`가 위 항목과 포트 8080, `tools.lock`의 다이제스트 상태를 한 번에 확인합니다.

## 3. 안전 수칙

1. **앱은 127.0.0.1에서만 켭니다.** compose 파일이 `127.0.0.1:8080`에만 포트를 엽니다. 바꾸지 않습니다.
2. **DAST는 내 PC의 앱에만 돌립니다.** Makefile이 대상 주소를 검사해 `http://127.0.0.1:포트`가 아니면 멈춥니다. 능동 스캔은 `CONFIRM=yes`를 줘야 돕니다. 스캔 전에 `templates/scan-permission.md`를 채웁니다. 모든 ZAP·Schemathesis 대상은 앱이 바깥으로 요청을 보내게 만들 수 있는 `/api/images/fetch`(V04)를 뺍니다. 능동 스캔 전에는 `make up-isolated`로 앱을 바깥 통신이 없는 네트워크에 둡니다.
3. **진짜 키를 쓰지 않습니다.** 저장소의 모든 키는 `FAKE-`로 시작하거나 문서용 값입니다. 계정 번호는 문서용 `111122223333`, 주소는 `192.0.2.x`·`198.51.100.x`·`203.0.113.x`·`example.com`만 씁니다.
4. **공격 값을 공개하지 않습니다.** DAST 보고서에는 도구가 보낸 시험 입력이 들어 있습니다. 글이나 PR에는 `make redact`가 만든 가린 사본(`*.redacted.*`, HTML 포함)만 옮깁니다.
5. **TruffleHog는 키 검증 없이 돌립니다.** `--no-verification`을 늘 붙입니다. 찾은 값을 외부 서비스에 보내 확인하지 않습니다.
6. **Terraform은 적용하지 않습니다.** `infra/`는 검사 대상일 뿐입니다. `terraform apply`를 하지 않습니다.
7. **도구는 고정한 판만 씁니다.** 이미지는 `tools.lock`의 다이제스트로, 액션은 커밋 SHA로 받습니다. Trivy는 v0.77.0을 씁니다. 2026-03에 침해된 판(v0.69.4, Docker Hub 0.69.5·0.69.6)은 쓰지 않습니다.

## 4. 빠른 시작

```bash
git clone https://github.com/bumicklee/security-ci-lab.git   # PR 실습(강의 5-1)은 포크한 뒤 내 포크 주소로 받습니다
cd security-ci-lab
make doctor          # 준비물 확인
make setup           # 도구 이미지를 다이제스트로 받고 앱 의존성 설치
make up              # http://127.0.0.1:8080 에 앱을 켭니다
make check           # PR 검사(강의 5-1, 블로그 08-02)와 같은 순서로 돌리고 판정합니다
make down            # 앱 끄기
```

- 실행하지 않고 순서만 보려면 `make -n check`를 씁니다.
- 결과는 `out/<도구>/`에 쌓이고, 종료 코드는 `out/<도구>/exit-code*.txt`에 남습니다.
- 앱 데이터를 처음 상태로 되돌리려면 `make reset`을 씁니다.
- `tools.lock`의 다이제스트는 2026-12-15에 채웠습니다.

## 5. 고치고 되돌리기

```bash
make fix V=V01       # V01 패치 하나 적용
make unfix V=V01     # 되돌리기
make fix-all         # 모두 적용
make unfix V=ALL     # 모두 되돌리기
```

V07은 커밋 기록 실습이라 패치 대신 `fixes/V07.md` 안내를 따릅니다. 실습용 기록은 `make plant-v07`이 로컬 브랜치에 만듭니다.

V25(11-09 AI 기능의 출력 처리)는 V01~V24 점수판 밖입니다. `make fix-all`에 들어가지 않으므로 `make fix V=V25`로 따로 적용합니다. 요약 경로는 `LAB_AI=1`일 때만 켜집니다.

## 6. 강의 수업별 안내

인프런 강의 「보안 테스트를 CI에 넣기: SAST·SCA·DAST 실전」의 수업과 이 저장소의 짝입니다. 「블로그 글」 칸은 파일 주석에 적힌 번호입니다.

| 수업 | 제목 | 주로 쓰는 make | 주로 보는 파일 | 블로그 글 |
|---|---|---|---|---|
| 1-1 | 보안 테스트를 CI에 넣는다는 것과 강의 소개 | - | `ci/security.yml`, `shop-api/` | 01-01~01-03 |
| 1-2 | 실습 저장소 준비: shop-api와 V01~V24 | `doctor`, `setup`, `up`, `help`, `fix`, `unfix`, `down` | `README.md`, `tools.lock`, `Makefile`, `shop-api/compose.yaml` | 01-08 |
| 2-1 | SAST는 코드를 트리와 데이터 흐름으로 읽는다 | `test-rules` | `shop-api/routes/products.js`, `rules/semgrep/sql-taint.*` | 02-01 |
| 2-2 | Semgrep 첫 스캔: V01·V02 찾기와 --error | `scan-semgrep`, `fix V=V01` | `ci/security.yml` | 02-02 |
| 2-3 | Semgrep 규칙 읽기: 패턴과 테인트 | `test-rules` | `rules/semgrep/sql-*.yaml` | 02-03 |
| 2-4 | 우리 팀 규칙 만들기: V11·V12·V18 | `test-rules`, `scan-semgrep` | `rules/semgrep/` | 02-04 |
| 2-5 | CodeQL 입문과 라이선스 조건 | `scan-codeql` | `LICENSE` | 02-05 |
| 2-6 | 언어마다 다른 SAST와 종료 코드 함정 | `scan-spotbugs`, `scan-bandit`, `scan-gosec`, `scan-eslint` | `shop-java/`, `examples/` | 02-06 |
| 2-7 | 결과 거르기: 진짜와 오탐을 가르는 다섯 가지 질문 | `scan-semgrep`, `check-exceptions` | `templates/triage-table.md`, `exceptions/` | 02-07 |
| 2-8 | SARIF: 도구가 달라도 같은 모양으로 | `sarif-merge` | `scripts/sarif_merge.py` | 02-08 |
| 2-9 | 기준선과 차이 검사: 새 문제만 막기 | `scan-semgrep BASELINE=…` | `ci/security.yml` | 02-09 |
| 2-10 | SAST 결과를 시큐어 코딩 지침으로 바꾸기 | `scan-semgrep` | `templates/evidence-list.md` | 02-10 |
| 2-11 | 파일을 넘나드는 데이터 흐름: V04 | `scan-semgrep`, `scan-opengrep`, `scan-codeql` | `rules/semgrep/ssrf-taint.yaml` | 02-11 |
| 3-1 | 의존성 나무와 SCA가 보는 자리 | - (`npm ls`, `npm explain`) | `docs/vulnerable-deps.md` | 04-01 |
| 3-2 | npm audit·pip-audit·OSV-Scanner 비교 | `scan-npm-audit`, `scan-pip-audit`, `scan-osv` | | 04-02 |
| 3-3 | Trivy fs와 심각도 필터 | `scan-trivy-fs` | | 04-03 |
| 3-4 | 도달 가능성과 VEX | `scan-trivy-fs TRIVY_ARGS=…` | `vex/shop-api.openvex.json` | 04-04 |
| 3-5 | CVSS·EPSS·KEV로 고칠 순서 정하기 | `enrich` | `data/`, `scripts/enrich_epss_kev.py` | 04-05 |
| 3-6 | SBOM 만들기: Syft, CycloneDX와 SPDX | `scan-syft`, `sbom-trivy`, `scan-grype` | | 04-06 |
| 3-7 | Dependabot과 Renovate로 업데이트 자동화 | - | `.github/dependabot.yml`, `renovate.json` | 04-07 |
| 3-8 | 라이선스 검사 | `scan-trivy-license` | | 04-08 |
| 3-9 | 패키지 무결성: 잠금 파일과 해시, 설치 스크립트 허용 목록 | `doctor` | `shop-api/package.json`(`allowScripts`) | 04-09 |
| 3-10 | 컨테이너 이미지 스캔과 푸시 차단 | `build-image`, `scan-trivy-image`, `local-registry`, `push-if-clean` | `ci/image.yml`, `exceptions/trivy-image.yaml`, `shop-api/Dockerfile` | 05-02 |
| 4-1 | DAST의 원리와 지켜야 할 안전 규칙 | `dast-guard` | `templates/scan-permission.md` | 06-01, 06-02 |
| 4-2 | ZAP 기본 스캔을 Docker로 | `up`, `scan-zap-baseline` | | 06-03 |
| 4-3 | ZAP 경고 읽기 | `scan-zap-baseline`, `redact` | | 06-04 |
| 4-4 | ZAP 규칙 조정 | `scan-zap-baseline ZAP_RULES=…` | `rules/zap/*.tsv` | 06-05 |
| 4-5 | 능동 전체 스캔과 격리 네트워크 | `up-isolated`, `scan-zap-full CONFIRM=yes` | `zap/exclude_hook.py`, `shop-api/compose.isolated.yaml` | 06-06 |
| 4-6 | 로그인한 상태로 스캔하기 | `token`, `scan-zap-auth` | `zap/auth.yaml` | 06-07 |
| 4-7 | ZAP Automation Framework 계획 파일 | `scan-zap-af PLAN=zap/baseline.yaml` | `zap/` | 06-08 |
| 4-8 | OpenAPI로 API 스캔 | `scan-zap-api` | `zap/api.yaml`, `shop-api/openapi.yaml` | 06-09 |
| 4-9 | DAST 도구 지형과 사각지대 | `matrix` | `docs/detection-matrix.md` | 06-10, 06-11 |
| 4-10 | Nuclei로 알려진 취약점 템플릿 검사 | `nuclei-templates`, `scan-nuclei`, `fix-all` | `rules/nuclei/`, `tools.lock`(nuclei, nuclei-templates), `ci/dast.yml`(nuclei 잡), `scripts/nuclei_count.py` | - |
| 5-1 | 세 검사를 한 워크플로로 묶고 PR을 막기 | `check`, `gate`, `fix-all` | `ci/security.yml`, `ci/dast.yml`, `policy/security-gate.json`, `docs/exit-codes.md` | 08-02, 08-04 |

- 3-10(심화)의 이미지 게이트는 `cp ci/image.yml .github/workflows/`로 따로 옮깁니다. 고치기 전 main에서는 검사 잡이 레드이고 푸시 잡은 건너뛰는 것이 정상입니다.
- 5-1에서는 `cp ci/security.yml ci/dast.yml .github/workflows/`로 워크플로를 옮긴 뒤, 포크의 Actions 탭에서 워크플로 사용을 켜고 **내 포크의 main**으로 PR을 엽니다.
- **Dependabot PR을 병합하지 않습니다.** 이 저장소의 의존성은 실습을 위해 일부러 취약한 판에 고정되어 있습니다. 의존성을 올리는 PR을 병합하면 SCA 실습(V08, V09)의 결과가 사라집니다. 3-7 수업처럼 포크에서 Dependabot을 켠 경우에도, 확인만 하고 닫습니다.
- 원본 저장소(이 저장소)에 실습 PR을 보내지 않습니다. 실습 PR은 모두 내 포크 안에서 엽니다.

## 7. 블로그 시리즈 랩 목록

블로그 글 번호(NN-MM)와 랩 번호(LNN-MM)는 같습니다. 「make」 칸이 「-」인 랩은 양식을 채우거나 글의 명령을 직접 따라 하는 랩입니다.

| 랩 | 글 제목 | 주로 쓰는 make | 쓰는 파일 |
|---|---|---|---|
| L01-03 | CI/CD 기초: 파이프라인·잡·러너·아티팩트 | - (`act`로 직접 실행) | `.github/workflows/starter.yml` |
| L01-04 | 취약점 이름표 읽기: CWE·CVE·CVSS·EPSS·KEV | - | `templates/cve-decision-sheet.md` |
| L01-06 | 보안 요구사항과 기준 문서: ASVS·WSTG·SSDF·시큐어코딩 가이드 | - | `templates/asvs-mapping.md` |
| L01-08 | 실습 환경 만들기: shop-api와 도구 상자 | `doctor`, `setup`, `up`, `reset`, `-n check` | `tools.lock`, `LICENSE` |
| L02-01 | SAST 원리: 코드가 트리와 데이터 흐름이 되기까지 | - (Semgrep `--dump-ast`를 직접 실행) | `shop-api/routes/products.js` |
| L02-02 | Semgrep 첫 스캔: shop-api에서 V01·V02 찾기 | `scan-semgrep`, `fix V=V01` | |
| L02-03 | Semgrep 규칙 읽기: 패턴·메타변수·taint 모드 | `test-rules` | `rules/semgrep/sql-*.yaml` |
| L02-04 | 우리 코드 전용 Semgrep 규칙 쓰기: V11·V12·V18 | `test-rules`, `scan-semgrep` | `rules/semgrep/` |
| L02-05 | CodeQL 입문: 코드를 데이터베이스처럼 질의하기 | `scan-codeql` | |
| L02-06 | 언어별 SAST 도구: Java·Python·Go·JavaScript | `scan-spotbugs`, `scan-bandit`, `scan-gosec`, `scan-eslint` | `shop-java/`, `examples/` |
| L02-07 | SAST 결과 가려 읽기: 진짜 취약점과 오탐 | `scan-semgrep` | `templates/triage-table.md` |
| L02-08 | SARIF: 스캐너 결과의 공통 형식 | `sarif-merge` | `scripts/sarif_merge.py` |
| L02-09 | PR에서만 새 문제 보기: 차이 검사와 기준선 | `scan-semgrep BASELINE=main` | |
| L02-10 | 시큐어코딩 가이드와 SAST: 보안약점 목록을 규칙으로 | `scan-semgrep` | `templates/evidence-list.md` |
| L02-11 | 파일을 넘는 데이터 흐름: Semgrep CE·Opengrep·CodeQL로 V04 비교하기 | `scan-semgrep`, `scan-opengrep`, `scan-codeql` | `rules/semgrep/ssrf-taint.yaml` |
| L03-02 | Gitleaks: 현재 코드와 커밋 기록까지 검사 | `plant-v07`, `scan-gitleaks` | |
| L03-03 | 커밋 전에 막기: pre-commit 훅과 push protection | - (`pre-commit install`) | `.pre-commit-config.yaml` |
| L03-04 | 시크릿 검사 도구 비교와 사내 규칙 | `scan-gitleaks GITLEAKS_CUSTOM=1`, `scan-betterleaks`, `scan-trufflehog`, `scan-detect-secrets` | `rules/gitleaks/` |
| L03-05 | 키가 유출됐을 때: 폐기·교체·기록 정리 순서 | - | `templates/secret-leak-runbook.md` |
| L04-01 | SCA 원리: 의존성 트리와 취약 버전 찾기 | - (`npm ls`를 직접 실행) | `docs/vulnerable-deps.md` |
| L04-02 | npm audit·pip-audit·OSV-Scanner: 같은 앱, 다른 결과 | `scan-npm-audit`, `scan-pip-audit`, `scan-osv` | |
| L04-03 | Trivy로 의존성 검사: 파일 시스템 모드와 심각도 필터 | `scan-trivy-fs` | |
| L04-04 | 도달 가능성: 취약 함수를 실제로 부르나(코드 확인과 VEX) | `scan-trivy-fs TRIVY_ARGS=…` | `vex/shop-api.openvex.json` |
| L04-05 | 우선순위: CVSS·EPSS·KEV·도달 가능성을 한 표로 | `enrich` | `data/`, `scripts/enrich_epss_kev.py` |
| L04-06 | SBOM 만들기: Syft·CycloneDX·SPDX | `scan-syft`, `sbom-trivy`, `scan-grype` | |
| L04-07 | 의존성 업데이트 자동화: Dependabot·Renovate | - | `.github/dependabot.yml`, `renovate.json` |
| L04-08 | 라이선스 검사: 상업 서비스에 넣으면 안 되는 의존성 | `scan-trivy-license` | |
| L04-09 | 패키지 무결성: lockfile·설치 스크립트 허용 목록(npm 12)·출처 확인 | `doctor` | `shop-api/package.json`(`allowScripts`) |
| L05-01 | Dockerfile 검사: Hadolint와 안전한 이미지 만들기 | `scan-hadolint`, `scan-trivy-config`, `fix V=V19` | `.hadolint.yaml` |
| L05-02 | 이미지 취약점 스캔: Trivy image와 Grype | `scan-trivy-image`, `scan-grype`, `fix V=V20` | |
| L05-03 | Terraform 검사: trivy config·Checkov | `scan-trivy-config`, `scan-checkov`, `fix V=V21` | `infra/terraform/` |
| L05-04 | Kubernetes 매니페스트 검사: Pod 보안 기준과 정적 검사 | `scan-kube-linter`, `scan-checkov`, `fix V=V22` | `deploy/k8s/` |
| L05-05 | GitHub Actions 워크플로 검사: actionlint·zizmor·Scorecard | `scan-actionlint`, `scan-zizmor`, `fix V=V23` | `.github/workflows/v23-pr-title.yml` |
| L05-06 | 이미지 서명과 출처 증명: cosign v3·SLSA v1.2·artifact attestation | `local-registry`, `cosign-keygen`, `cosign-sign`, `cosign-verify`, `verify-before-deploy` | `ci/deploy-gate.yml`, `scripts/verify-before-deploy.sh` |
| L05-07 | 보안 도구가 공격받을 때: Trivy 침해에서 배우는 도구 고정 | `check-pins`, `local-registry` | `templates/tool-compromise-checklist.md` |
| L06-02 | DAST 안전 수칙: 어디에, 누구의 허락으로, 얼마나 세게 | `dast-guard` | `templates/scan-permission.md` |
| L06-03 | ZAP 시작: Docker로 기본 스캔 한 번 | `up`, `scan-zap-baseline` | |
| L06-04 | ZAP 경고 읽기: 위험도·신뢰도·증거 | `scan-zap-baseline`, `redact` | |
| L06-05 | ZAP 규칙 조정: 경고 끄기·바꾸기·실패 기준 | `scan-zap-baseline ZAP_RULES=…` | `rules/zap/*.tsv` |
| L06-06 | 능동 스캔: 스테이징에서만 하는 전체 스캔 | `up-isolated`, `scan-zap-full CONFIRM=yes` | `zap/exclude_hook.py`, `shop-api/compose.isolated.yaml` |
| L06-07 | 로그인 뒤 화면 검사: 인증된 스캔 | `token`, `scan-zap-auth` | `zap/auth.yaml` |
| L06-08 | ZAP Automation Framework: YAML 한 장으로 재현되는 스캔 | `scan-zap-af PLAN=zap/baseline.yaml` | `zap/` |
| L06-09 | API DAST: OpenAPI 스펙으로 ZAP API 스캔 | `scan-zap-api` | `zap/api.yaml`, `shop-api/openapi.yaml` |
| L06-11 | DAST가 못 찾는 것: 업무 로직과 권한 | `matrix` | `docs/detection-matrix.md` |
| L07-01 | OWASP API Security Top 10으로 우리 API 보기 | - | `shop-api/openapi.yaml` |
| L07-02 | 스펙 기반 퍼징: Schemathesis로 500 오류와 스펙 위반 찾기 | `reset`, `scan-schemathesis` | `schemathesis.toml` |
| L07-03 | 권한 시험 자동화: 사용자 둘로 IDOR 잡기 | `test-security`, `scan-schemathesis-authz` | `templates/authz-test-matrix.md`, `schemathesis-peers.toml` |
| L07-04 | 보안 단위 테스트: 횟수 제한·쿠키 속성·오류 응답 | `test-security` | `shop-api/test/` |
| L07-05 | 회귀 방지: 고친 취약점마다 테스트 하나 | `fix`, `unfix`, `test-security` | `.github/pull_request_template.md` |
| L08-02 | GitHub Actions에 SAST·시크릿·SCA 넣기 | `check` | `ci/security.yml` |
| L08-03 | GitHub Actions에 DAST 넣기: 서비스 컨테이너로 앱 띄워 스캔 | `scan-zap-baseline` | `ci/dast.yml` |
| L08-04 | 차단 기준 정하기: 무엇이 PR을 멈추나(종료 코드 함정 표) | `gate`, `check STRICT=1` | `policy/security-gate.json`, `docs/exit-codes.md` |
| L08-05 | 예외와 기준선 관리: 억제에도 만료일을 | `check-exceptions`, `scan-osv` | `exceptions/`, `templates/exception-request.md` |
| L08-06 | GitLab CI와 Jenkins에서 같은 파이프라인 | `check` | `ci/.gitlab-ci.yml`, `ci/Jenkinsfile` |
| L08-07 | 로컬과 CI를 같게: Makefile·pre-commit·devcontainer | `check`, `test-scripts` | `Makefile`, `.pre-commit-config.yaml`, `.devcontainer/devcontainer.json` |
| L08-08 | CI 자체 보안: 토큰 권한·OIDC·러너·서드파티 액션·락파일 | `audit-permissions`, `check-trust-policy`, `check-pins` | `infra/aws-oidc/` |
| L08-09 | 배포 게이트: 스테이징 검사와 릴리스 승인 | `scan-zap-af` | `ci/deploy-gate.yml` |
| L08-10 | 파이프라인 성능: 느린 보안 검사 줄이기 | `check`, `timings` (`out/*/*.seconds`를 표로) | |
| L09-01 | 결과 한곳에 모으기: DefectDojo | `sarif-merge` | (ZAP 보고서는 XML로 올립니다) |
| L09-02 | SBOM을 계속 지켜보기: Dependency-Track | `scan-syft` | |
| L09-04 | 개발자에게 결과 전하기: 알림 피로 없이 | `sarif-merge`, `pr-summary` | `policy/fix-links.json` |
| L09-05 | 지표: 무엇을 재고 무엇을 재지 않나 | `metrics` | `data/defectdojo-findings.sample.json` |
| L09-07 | 감사·인증 증적: ISMS-P 개발보안·SSDF·공공 보안약점 진단 | - | `templates/evidence-list.md` |
| L10-01 | 캡스톤 ①: 아무것도 없는 저장소에 보안 파이프라인 세우기 | `check`, `test-security` | 전체 |
| L10-02 | 캡스톤 ②: 취약점 24개를 0개로 | `fix-all`, `matrix`, `enrich` | `docs/detection-matrix.md` |
| L10-03 | 캡스톤 ③: 새 취약점이 들어오는 PR 막기 | `capstone-pr PR=1`~`6` | `capstone/` |
| L11-01 | AI는 보안 테스트의 어디에 들어오나: 맡길 일과 로컬 LLM 실습 환경 | `ai-pull`, `ai-up`, `ai-smoke`, `ai-check-lock` | `ai/compose.yaml`, `ai/ai.lock` |
| L11-02 | SAST 결과를 LLM으로 거르기: 오탐 분류와 설명 | `scan-semgrep`, `ai-triage`, `ai-eval` | `scripts/ai_triage.py`, `ai/prompts/triage.md` |
| L11-03 | AI 자동 수정은 믿을 수 있나: Autofix를 다시 검사하기 | `ai-autofix`, `scan-semgrep`, `test-security`, `scan-guarddog` | `ai/prompts/fix.md` |
| L11-04 | 보안 관점 AI PR 리뷰 붙이기: PR-Agent와 로컬 모델 | `ai-pr-agent-config`, `ai-pr-agent` | `ai/review/.pr_agent.toml`, `ai/review/workflows/ai-review-fixed.yml` |
| L11-05 | 리뷰 지침 파일 쓰기: AI 리뷰어에게 우리 규칙 가르치기 | `ai-review`, `ai-review-guided`, `ai-eval` | `ai/review/security-review-instructions.md` |
| L11-06 | AI 리뷰어 평가하기: 정밀도·재현율·안정성 | `ai-review`, `ai-eval`, `ai-eval-clean` | `docs/answer-key.json`, `scripts/ai_eval.py`, `samples/ai-review-sample.md`(옛 L09-08) |
| L11-07 | AI 도구가 공격 면이 될 때: 프롬프트 인젝션·토큰·설정 파일 | `scan-ai-workflows` | `ai/review/workflows/` |
| L11-08 | AI와 DAST: ZAP LLM 애드온으로 경고 설명·거르기 | `up`, `ai-up-host`, `scan-zap-baseline` | `ai/zap-llm/` |
| L11-09 | 우리 앱에 AI 기능이 생기면: promptfoo·garak로 LLM 기능 시험하기 | `ai-up-host`, `ai-shop-api`, `ai-test-v25`, `ai-promptfoo`, `ai-garak`, `fix V=V25` | `ai/promptfoo/`, `ai/garak/`, `shop-api/routes/summary.js` |
| L11-10 | AI 도구 사용 기준 문서 쓰기: 데이터·라이선스·AI-BOM·AI 기본법 | `ai-check-lock` | `templates/ai-tool-policy.md`, `ai/ml-bom.cdx.json` |
| L12-01 | npm 악성 패키지 막기: OSV MAL, GuardDog, ignore-scripts, trusted publishing | `scan-osv`, `osv-mal`, `scan-guarddog`, `npm-ci-ignore-scripts` | `supplychain/` |
| L12-02 | CI 로그에 시크릿이 찍힐 때: 가림의 한계와 `::add-mask::` | `log-mask-demo` | `.github/workflows/l12-02-log-mask.yml` |
| L12-03 | 커버리지 퍼징을 CI에: Jazzer.js로 파서 함수 시험하기 | `fuzz`, `fuzz-nightly`, `fix V=V08` | `shop-api/fuzz/` |
| L12-04 | 보안 테스트를 시험하기: StrykerJS 변이 점수 | `fix-all`, `mutation` | `shop-api/stryker.config.json` |

09-08은 11부로 들어가는 입구 글이라 랩이 없습니다. 옛 L09-08(저장된 AI 리뷰 예시 대조)은 L11-06으로 옮겼습니다. 랩이 없는 글(09-03 수정 기한 정책, 10-04 90일 계획)은 `templates/remediation-sla-policy.md`, `templates/90-day-plan.md` 양식을 씁니다.

## 8. 정리하기

```bash
make clean
```

앱 컨테이너와 볼륨(격리 실행 포함), 로컬 레지스트리, 도구 캐시 볼륨(Trivy, Grype, Maven), `tools.lock`의 도구 이미지, `out/` 폴더를 지웁니다. 끝나면 `docker image ls`로 남은 이미지를 한 번 더 확인합니다. `make plant-v07`로 만든 브랜치는 `git branch -D lab/v07-history`로 지웁니다.

## 9. 라이선스

MIT입니다(`LICENSE`). 도구마다 라이선스가 다르며 `tools.lock`의 license 칸에 적었습니다. CodeQL은 OSI 라이선스 공개 저장소에서만 쓸 수 있으므로 이 저장소에 MIT `LICENSE`를 둡니다.
