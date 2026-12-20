<!-- docs/exit-codes.md: 보안 도구 종료 코드의 함정을 모은 표입니다. -->
<!-- 08-04(차단 기준과 종료 코드) 랩에서 「실측」 열을 채웁니다. 기획안 6-5절의 표를 옮겼습니다. -->

# 종료 코드 함정 표

「도구가 문제를 찾았는데 CI가 멈추지 않는다」와 「실행이 실패했는데 취약점으로 보인다」를 한곳에 모았습니다.
랩의 `make scan-*`는 `scripts/rec.sh`로 종료 코드를 `out/<도구>/exit-code*.txt`에 남깁니다. 그 값을 「실측 종료 코드」 열에 옮깁니다.
`policy/security-gate.json`의 `exit_codes`는 이 표에서 「실행 오류」로 볼 코드를 옮긴 것입니다. 실측이 다르면 둘을 함께 고칩니다.

| 묶음 | 도구 | 함정 | CI에서 할 일 | 근거 | 실측 종료 코드 | 실측 날짜 |
|---|---|---|---|---|---|---|
| SCA·이미지 | trivy-action | `exit-code` 기본값 0. 결과가 있어도 통과 | `exit-code: 1`을 명시 | SC A 4.10 | 안 돌림(액션은 GitHub에서만. CLI 결과로 대신 봄) |  |
| SCA·이미지 | Trivy CLI | `--exit-code`를 주지 않으면 결과가 있어도 0(플래그 설명에서 추론) | `--exit-code 1` | SC C 2절 | fs·image·config 모두 결과가 있어도 0. `--exit-code 1`을 주면 1(fs HIGH,CRITICAL·config 셋 다) | 2026-12-15 |
| SCA·이미지 | Grype | `--fail-on` 기준을 넘으면 종료 코드 **2**. 설정 문서는 1로 적혀 있어 문서끼리 어긋난다 | 「0이 아니면 실패」로 판정 | SC A 5.5 | 기본 0(2,458건). `--fail-on high`이면 2. 설정 문서의 1이 아님 | 2026-12-15 |
| SCA·이미지 | anchore/scan-action | 반대 함정: 기본 `fail-build: true` + medium이라 도입 첫날 바로 실패 | 기준을 정하고 시작 | SC A 기획안과 어긋나는 점 6 | 안 돌림 |  |
| SCA·이미지 | OSV-Scanner | 128은 「패키지를 못 찾음」. 취약점이 아니다 | 128을 실행 오류로 따로 처리 | SC A 3.5 | 취약점 있음 1, 패키지 없는 빈 폴더 128(「No package sources found」) | 2026-12-15 |
| SCA·이미지 | npm audit | `--audit-level`은 종료 코드만 바꾸고 출력은 거르지 않는다 | 보고서는 따로 거른다 | SC A 1.3 | 기본 1(20건). `--audit-level=critical`이면 0이고 JSON은 그대로 20건 | 2026-12-15 |
| DAST | ZAP 패키지 스캔(`zap-baseline.py` 등) | 0 성공, 1 FAIL 있음, 2 WARN만 있음, 3 그 밖의 실패. 경고만 있어도 2 | 규칙 파일로 FAIL을 정하고 `-I` 사용 여부 결정 | DA 1-3 Z32 | FAIL 있음 1(baseline·api·full), WARN만 2(시작 주소 / 일 때, 규칙 파일 없는 auth 스캔, 고친 뒤 모두) | 2026-12-15 |
| DAST | ZAP Automation Framework | 0·1·2 체계(3 없음). `failOnWarning: false`여도 경고면 2 | `exitStatus` 작업으로 기준을 정함 | DA 1-3 Z33·Z34 | 경고만 있어도 2(baseline.yaml, exitStatus warnLevel Low) | 2026-12-15 |
| DAST | zaproxy/action-baseline | 기본 `fail_action: false`(경고가 있어도 성공), `allow_issue_writing: true`(이슈를 씀) | 둘 다 명시적으로 설정 | DA 1-8 Z76 | 안 돌림 |  |
| DAST | Nuclei v3.11.1 | 결과가 있어도 종료 코드 0. 고르는 템플릿이 하나도 없으면 `[FTL]`과 함께 1 | 결과 수(`out/nuclei/count-*.txt`)로 판정하고, 0이 아닌 종료 코드는 실행 오류로 따로 멈춤(강의 4-10, `ci/dast.yml` nuclei 잡) | - | 팀 템플릿 1건 찾고 0, 공개 템플릿 0건이고 0. 심각도 조건에 맞는 템플릿이 없을 때 1 | 2026-12-20 |
| API | Schemathesis | 2는 실행 실패(스키마 못 읽음, 시험한 operation 0개 포함). 1이 검사 실패 | 2를 「버그 발견」으로 읽지 않음 | DA 2절 S12 | 검사 실패 1. 앱이 꺼져 연결 오류만 9건이어도 1(2가 아님) | 2026-12-15 |
| SAST | `semgrep ci` | `--config`를 받지 않는다(CE는 `semgrep scan --config … --error`) | CE는 `scan` 사용 | SS 0절 D | 안 돌림(랩은 `semgrep scan`만) |  |
| SAST | `semgrep scan` | 결과가 있을 때 기본 종료 코드 서술이 문서 안에서 엇갈림 | `--error` 명시, 기본값은 실측 | SS 1절 | `--error` 있으면 결과 있을 때 1, `--error` 없으면 결과 7건이어도 0 | 2026-12-15 |
| SAST | ESLint(eslint-plugin-security) | 규칙이 모두 warn이라 경고만 있으면 0 | `--max-warnings 0` 또는 규칙을 error로 | SS 0절 H | 경고 3건에 `--max-warnings 0`이면 1, 없으면 0 | 2026-12-15 |
| SAST | CodeQL `database analyze` | 결과가 있을 때 실패 코드를 내는지 문서에 없음 | code scanning 결과로 막거나 SARIF를 직접 셈 | SS 3절 | 결과 18건이어도 0(두 묶음 모두) | 2026-12-15 |
| SAST | Bandit | 필터를 통과한 결과가 하나라도 있으면 1. 저심각도까지 막혀 첫 도입이 깨짐 | `-ll` 등 필터로 시작 | SS 4-2 | HIGH 포함 4건으로 1 | 2026-12-15 |
| SAST | SpotBugs Maven | `failOnError` 기본 true, `maxAllowedViolations` 0 | 첫 도입 기준을 정함 | SS 4-1 | 6건으로 BUILD FAILURE, 1 | 2026-12-15 |
| 시크릿 | Gitleaks | 1은 「유출 또는 오류」. 둘을 구별하지 않는다 | 보고서 유무로 따로 확인 | SS 5-1 | 유출 있음 1, 없는 경로도 1(구별 안 됨) | 2026-12-15 |
| 시크릿 | TruffleHog | `--fail` 없으면 결과가 있어도 0, 스캔 오류도 `--fail-on-scan-errors` 없으면 0. 결과가 있으면 183 | 두 플래그를 함께 쓰고 183을 실패로 | SS 5-2 | `--fail` 있고 결과 있음 183, `--fail` 없으면 결과 있어도 0 | 2026-12-15 |
| 워크플로 | zizmor | `--format sarif`(또는 `--no-exit-codes`)면 결과가 있어도 0 | SARIF용 실행과 차단용 실행을 나눔 | SC D 5 | plain에서 결과 있음 14(1이 아님), SARIF는 결과 있어도 0 | 2026-12-15 |
| 워크플로 | actionlint | 0 없음, 1 발견, 2 옵션 오류, 3 치명적 오류 | 2·3을 실행 오류로 | SC D 4 | 발견 1, 잘못된 옵션 2, 문제 없음 0 | 2026-12-15 |
| IaC | Checkov | `--soft-fail`이면 늘 0. 액션 출력 기본값이 SARIF라 로그에 결과가 안 보임 | soft-fail 쓰지 않음, 출력 형식 지정 | SC C 3 | 결과 있음 1. 주석 속 `#checkov:skip=` 예시를 파싱하다 크래시하면 2 | 2026-12-15 |
| IaC | kube-linter-action | 문제를 찾으면 실패하므로 뒤의 SARIF 업로드가 건너뛰어짐 | 업로드 단계에 `if: always()` | SC C 4 | CLI로 대신: 결과 있음 1, 없음 0 | 2026-12-15 |
| 로컬 | act | `permissions`·`environment`·OIDC를 지원하지 않음. 로컬 통과가 GitHub 통과가 아님 | 권한 관련은 공개 포크에서 확인 | SC D 8 | 안 돌림 |  |
| 결과 관리 | DefectDojo | ZAP 파서는 XML만 받음. JSON을 올리면 실패 | ZAP 보고서를 XML로도 저장 | SC B 10 | 안 돌림(시간·범위) |  |

## 랩 스크립트·make 대상의 종료 코드(2026-12-15 랩 수정)

| 대상 | 0 | 1 | 2 이상 | 비고 |
|---|---|---|---|---|
| `make scan-opengrep` | 결과 없음 | 결과 있음 | 실행 오류 | 기본값에 `--error`를 넣음(`OPENGREP_ERROR=`로 끄면 결과가 있어도 0, P3 실측 동작) |
| `make fix`·`fix-all`·`unfix`(`scripts/patch.sh`) | 적용·되돌림 성공 | 실패(이유 출력) | 2 사용법 오류 | `unfix V=ALL`은 V25까지 되돌리고, 되돌리지 못한 패치 이름을 모아 1로 끝냄 |
| `make check-pins` | 모두 고정 | 고칠 참조 있음 | | `127.0.0.1:5000/…@sha256:SET-IN-05-06`(05-06에서 채움)은 통과, 침해된 Trivy 태그는 다이제스트가 있어도 실패 |
| `make audit-permissions` | 고칠 것 없음 | permissions 없음·write-all·최상위 쓰기 권한 | 2 경로 없음 | `AUDIT_PERMISSIONS_ARGS=--report-only`면 늘 0. 01-03 연습 파일 starter.yml 때문에 랩에서는 1 |
| `make enrich ARGS=--online` | 성공 | | 3 네트워크 실패·빈 KEV | 출력 파일을 쓰지 않음 |
| `make check-exceptions` | 모두 유효 | 만료 있음 | 2 Python 3.11 미만 | |
| `make check-trust-policy` | 맞음 | 조건이 다르거나 IAM이 모르는 키 | | |
| `make pr-summary` | 성공 | | 2 `--baseline` 파일 없음 | |
| `make verify-before-deploy` | 다이제스트 참조이고 서명 검증됨 | 태그 참조이거나 서명 검증 실패 | 2 IMAGE 없음 | |
| `scripts/openapi_exclude.py` | 경로를 지운 사본 출력 | 경로를 못 찾음 | 2 사용법 오류 | scan-zap-api·scan-zap-af가 씀 |

## 실측할 때 같이 적을 것

- 결과가 있을 때와 없을 때를 둘 다 돌립니다(고치기 전 상태와 `make fix-all` 뒤).
- 도구를 일부러 실패시켜 봅니다(없는 경로, 잘못된 옵션). 그때의 코드가 「결과 있음」과 겹치는지 봅니다.
- 같은 도구라도 출력 형식(SARIF, JSON)에 따라 코드가 달라지는지 봅니다(zizmor).
