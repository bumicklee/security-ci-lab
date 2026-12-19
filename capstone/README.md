<!-- capstone/README.md: 캡스톤 ③(10-03)의 시험용 PR 패치와 기대 결과를 설명합니다. -->
<!-- 파이프라인이 실제로 막는지 시험할 때 씁니다. -->

# capstone/

10-03에서 「새 취약점이 들어오는 PR」을 일부러 열어 파이프라인이 기대한 단계에서 멈추는지 확인합니다. PR1~PR5는 막혀야 하고, PR6은 통과해야 하는 대조용입니다.

## 준비

1. 10-02까지 마쳐 `make fix-all`을 적용한 상태를 기준으로 합니다. PR3·PR4는 고친 뒤의 파일에만 적용됩니다.
2. 자기 공개 포크에서 합니다. 원본 저장소로 PR을 보내지 않습니다.
3. `make capstone-pr PR=번호`가 `capstone/pr<번호>` 브랜치를 만들고 패치를 커밋합니다. 그다음 포크에 push해서 PR을 엽니다.
   - 커밋하지 않은 변경이 있으면 멈춥니다. 1번의 수정 커밋을 먼저 만듭니다. 패치는 `git apply --index`로 적용해 패치가 바꾼 파일만 커밋합니다.
4. 기본 브랜치에서 `ci/security.yml`을 `.github/workflows/security.yml`로 복사해 둡니다. PR마다 이 워크플로가 돕니다.
   로컬에서 같은 검사를 보려면 PR 브랜치에서 `make check GITLEAKS_LOG_OPTS=main..HEAD BASELINE=main`을 씁니다.

## 기대 결과

| PR | 파일 | 들어오는 문제 | 같은 종류 | 멈춰야 할 단계 | 기대 도구·규칙 | 실측 단계 | 메시지가 이해되나 |
|---|---|---|---|---|---|---|---|
| 1 | `pr1-sql-concat.patch` | 쿠폰 조회 SQL 문자열 조립 | V01 | PR SAST | Semgrep `sql-string-concat`, `p/javascript` | | |
| 2 | `pr2-fake-key.patch` | 제휴사 키를 코드에 적음(FAKE-) | V06 | PR 시크릿 검사 | Gitleaks `daon-api-key`(CI가 GITLEAKS_CUSTOM=1로 돌림) | | |
| 3 | `pr3-vulnerable-package.patch` | minimist 1.2.5 추가(GHSA-xvch-5gv4-984h), lockfile 포함 | V08 | PR SCA | OSV-Scanner(CI), Trivy fs(로컬) | | |
| 4 | `pr4-root-image.patch` | 실행 이미지 `node:latest`, USER 없음 | V19 | 이미지·설정 검사 | `image-config` 잡: Hadolint DL3007, `trivy config` DS-0001·DS-0002, `check-pins` | | |
| 5 | `pr5-missing-authz.patch` | 주인 확인이 빠진 `GET /api/orders/:id/summary` | V12 | 보안 테스트 | `make test-security`(함께 낸 권한 시험) | | |
| 6 | `pr6-control.patch` | 가격 표시 도우미(보안과 무관) | 없음 | 모두 통과 | 없음 | | |

## 기록할 때 볼 것

- 「멈춘 이유」가 결과인지 실행 실패인지 나눕니다. 종료 코드 표(`docs/exit-codes.md`)와 `out/<도구>/exit-code*.txt`를 함께 봅니다. 도구 실행 실패로 멈춘 것은 성공으로 세지 않습니다.
- PR5는 범용 스캐너가 잡지 못할 것으로 예상합니다. 우리 Semgrep 규칙이 잡으면 그 사실도 적습니다.
- PR6이 막히면 오탐이거나 설정 문제입니다. 원인을 적고 고칩니다.
- PR2의 키는 가짜입니다. 그래도 PR을 닫은 뒤 브랜치를 지웁니다. 실제 키였다면 03-05 런북(`templates/secret-leak-runbook.md`)대로 먼저 키를 바꿉니다.
- main에 있는 `pr2-fake-key.patch` 파일 자체도 Gitleaks 결과로 나옵니다. `exceptions/exceptions.json`의 EX-003이 이 파일에만 예외를 겁니다. 고친 뒤에도 남는 `fixes/V06.patch`와 `scripts/plant-v07.sh`의 FAKE 키는 EX-004·EX-005입니다. CI는 Gitleaks 결과를 이 예외 목록과 함께 `scripts/gate.py`로 판정합니다.
- 기본 브랜치(고친 상태)에서 모든 잡이 그린이어야 시험이 성립합니다. 고친 뒤에도 남는 결과는 다음처럼 정리했습니다: OSV-Scanner 개발 의존성은 `exceptions/osv-scanner.toml`의 group dev 예외, zizmor의 `starter.yml`(01-03 연습 파일)은 `.github/zizmor.yml`, `ci/dast.yml` 서비스 이미지는 줄 주석, Terraform·Kubernetes의 남은 결과는 `ci/iac.yml`(infra/·deploy/를 바꾼 PR에서만 돎).

## PR3 lockfile

SCA 도구는 `package-lock.json`을 읽습니다. 이 패치는 `package.json`과 함께 lockfile 변경을 넣었습니다(npm 12.2.3, 2026-12-15). 고친 상태(V08·V09 패치가 lockfile까지 바꿈)를 기준으로 만들었습니다.
