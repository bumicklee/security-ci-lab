<!-- docs/detection-matrix.md: V01~V24를 어떤 도구가 잡는지 적는 탐지 매트릭스입니다. -->
<!-- 06-11(도구 비교)과 10-02(캡스톤 ②)에서 실측으로 채웁니다. 기획안 4-3절의 예상값을 옮겨 두었습니다. -->

# 탐지 매트릭스

이 문서에는 표가 둘 있습니다.

1. **예상**: 기획안 4-3절의 값을 그대로 옮겼습니다. 모든 값은 「예상」입니다.
2. **실측**: 2026-12-15 P3에서 고치기 전 상태로 모든 도구를 돌리고 보고서를 사람이 열어 채웠습니다. `make matrix`의 자동 판정은 출발점으로만 씁니다.

기호: ○ 잡음, △ 조건이 맞을 때만·일부만, × 못 잡음 또는 그 도구가 보는 대상이 아님. 실측 칸에는 가능하면 규칙 ID도 함께 적습니다(예: `○ 10038`).
빈칸은 「아직 돌리지 않음」입니다. ×와 다릅니다.

## 예상(기획안 4-3절)

| V | Semgrep CE | Opengrep | CodeQL | Gitleaks | npm audit | OSV-Scanner | Trivy | Grype | Hadolint | Checkov | actionlint·zizmor | ZAP 기본 | ZAP 능동 | Schemathesis | 보안 단위 테스트 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V01 | 예상 ○ | 예상 ○ | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 ○ | 예상 △ | 예상 ○ |
| V02 | 예상 △ | 예상 △ | 예상 △ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 ○ | 예상 × | 예상 ○ |
| V03 | 예상 ○ | 예상 ○ | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 △ | 예상 △ | 예상 ○ |
| V04 | 예상 × | 예상 ○ | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 △ | 예상 × | 예상 ○ |
| V05 | 예상 ○ | 예상 ○ | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 △ | 예상 △ | 예상 ○ |
| V06 | 예상 △ | 예상 △ | 예상 △ | 예상 ○ | 예상 × | 예상 × | 예상 ○ | 예상 × | 예상 × | 예상 △ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × |
| V07 | 예상 × | 예상 × | 예상 × | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × |
| V08 | 예상 × | 예상 × | 예상 × | 예상 × | 예상 ○ | 예상 ○ | 예상 ○ | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × |
| V09 | 예상 × | 예상 × | 예상 × | 예상 × | 예상 ○ | 예상 ○ | 예상 ○ | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × |
| V10 | 예상 ○ | 예상 ○ | 예상 △ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 △ |
| V11 | 예상 ○ | 예상 ○ | 예상 △ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 △ |
| V12 | 예상 ○ | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 △ | 예상 ○ |
| V13 | 예상 △ | 예상 △ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 ○ | 예상 ○ | 예상 × | 예상 △ |
| V14 | 예상 △ | 예상 △ | 예상 △ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 ○ | 예상 ○ | 예상 × | 예상 ○ |
| V15 | 예상 △ | 예상 △ | 예상 △ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 △ | 예상 △ | 예상 △ | 예상 ○ |
| V16 | 예상 △ | 예상 △ | 예상 △ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 △ | 예상 △ | 예상 × | 예상 △ |
| V17 | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 ○ |
| V18 | 예상 ○ | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 △ | 예상 △ | 예상 × | 예상 △ |
| V19 | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 ○ | 예상 × | 예상 ○ | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × |
| V20 | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 △ | 예상 ○ | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × |
| V21 | 예상 △ | 예상 △ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 ○ | 예상 × | 예상 × | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × |
| V22 | 예상 △ | 예상 △ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 ○ | 예상 × | 예상 × | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × |
| V23 | 예상 △ | 예상 △ | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 △ | 예상 ○ | 예상 × | 예상 × | 예상 × | 예상 × |
| V24 | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 × | 예상 △ | 예상 ○ | 예상 △ |

예상값의 근거와 한계는 기획안 4-3절 아래 목록을 봅니다. 요점만 옮깁니다.

- V04의 Semgrep CE ×는 CE의 taint 추적이 함수 안만 보기 때문입니다. Opengrep ○는 `--enable-interfile`을 켰을 때의 예상입니다.
- V08과 V09는 SCA 도구가 똑같이 보고할 것으로 예상합니다. 둘을 가르는 일은 코드 확인과 VEX(`vex/shop-api.openvex.json`)가 맡습니다.
- V14의 ZAP ○는 HttpOnly·SameSite 기준입니다. Secure 규칙(10011)은 HTTPS 요청만 검사하므로 이 랩에서는 나오지 않습니다.
- V12의 Schemathesis △는 사용자(peers)를 둘 이상 설정했을 때만입니다.
- 보안 단위 테스트 ○는 7부에서 쓰는 테스트 기준입니다. 테스트는 쓴 만큼만 잡습니다.

## 실측

`make matrix`가 이 표를 찾아 채웁니다. 표 머리줄과 칸 이름을 바꾸지 않습니다(`scripts/matrix.py`의 TOOLS와 맞춰야 합니다).

| 측정 날짜 | 도구 판(tools.lock) | 기준 커밋 |
|---|---|---|
| 2026-12-15 (P3) | tools.lock 2026-12-15판(semgrep 1.189.0, Opengrep v2.1.0, CodeQL 2.27.7, gitleaks v8.30.1, npm 11.21.3 audit, osv-scanner v2.7.1, trivy 0.77.0, grype v0.122.1, hadolint v2.16.1, checkov 3.4.15, actionlint 1.7.12, zizmor 1.33.1, ZAP 2.17.1, schemathesis 4.36.1, jest 30.5.2) | 저장소 git 기록 없음. 랩 사본 커밋 기준, 결과는 `_검수/outputs/` |

| V | Semgrep CE | Opengrep | CodeQL | Gitleaks | npm audit | OSV-Scanner | Trivy | Grype | Hadolint | Checkov | actionlint·zizmor | ZAP 기본 | ZAP 능동 | Schemathesis | 보안 단위 테스트 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V01 | ○ sql-string-concat(우리 규칙) | ○ sql-string-concat, sql-taint(--taint-intrafile) | ○ js/sql-injection | × | × | × | × | × | × | × | × | × | ○ 40018(API 능동) | × | ○ regression-V01 |
| V02 | × | × | ○ js/xss(search.ejs) | × | × | × | × | × | × | × | × | × | ○ 40012·40026 | × | ○ regression-V02 |
| V03 | ○ express-path-join-resolve-traversal(p/javascript) | ×(우리 규칙만 돌림) | ○ js/path-injection | × | × | × | × | × | × | × | × | × | × | × | ○ regression-V03 |
| V04 | × | △ ssrf-taint(--enable-interfile + 규칙 options.interfile일 때만) | ○ js/request-forgery | × | × | × | × | × | × | × | × | × | × | × | ○ regression-V04 |
| V05 | ○ exec-string-concat(우리 규칙, 랩 수정 뒤) | ○ 예상(같은 규칙, 랩 수정 뒤 미실측) | ○ js/command-line-injection | × | × | × | × | × | × | × | × | × | × | × | ○ regression-V05 |
| V06 | × | × | × | △ aws-access-token(JWT 키는 못 잡음) | × | × | △ aws-access-key-id(fs secret, JWT 키는 못 잡음) | × | × | × | × | × | × | × | × |
| V07 | × | × | × | ○ aws-access-token(git 모드, plant-v07 키 고친 뒤) | × | × | × | × | × | × | × | × | × | × | × |
| V08 | × | × | × | × | ○ GHSA-c2qf-rxjj-qqgw(high) | ○ GHSA-c2qf-rxjj-qqgw | ○ CVE-2022-25883 | ○ GHSA-c2qf-rxjj-qqgw | × | × | × | × | × | × | × |
| V09 | × | × | × | × | ○ GHSA-35jh-r3h4-6jhm 외(high) | △ 예외 파일이 숨김(예외 없으면 ○ 4건) | ○ CVE-2021-23337 외 3 | ○ GHSA 4건 | × | × | × | × | × | × | × |
| V10 | × | × | ○ js/insufficient-password-hash | × | × | × | × | × | × | × | × | × | × | × | × |
| V11 | ○ jwt-verify-without-algorithms | ○ jwt-verify-without-algorithms | × | × | × | × | × | × | × | × | × | × | × | × | × |
| V12 | ○ order-route-without-owner-check | ○ order-route-without-owner-check | × | × | × | × | × | × | × | × | × | × | × | ×(peers 설정 안 함) | ○ V12-idor |
| V13 | × | × | × | × | × | × | × | × | × | × | × | ○ 10038·10021·10020(랩 수정 뒤 기본 시작 주소가 /search?q=sale. P3의 / 시작은 △) | ○ 10038·10021·10020 | × | × |
| V14 | ○ cookie-without-security-flags(우리 규칙, 랩 수정 뒤) | ○ 예상(같은 규칙, 미실측) | × | × | × | × | × | × | × | × | × | △ 10010·10054(API 안전 스캔만. 크롤링 기본 스캔은 ×) | ○ 10010·10054 | × | ○ V14-cookie(Secure 포함) |
| V15 | ○ error-stack-in-response(우리 규칙, 랩 수정 뒤) | ○ 예상(같은 규칙, 미실측) | × | × | × | × | × | × | × | × | × | △ 90022(API 안전 스캔만) | ○ 90022(10023은 안 나옴) | △ ST101 서버 오류 | ○ V15-error |
| V16 | × | × | ○ js/cors-permissive-configuration | × | × | × | × | × | × | × | × | ×(10098 안 나옴) | ○ 40040(full 스캔만, API 능동은 ×) | × | × |
| V17 | × | × | △ js/missing-rate-limiting(모든 라우트에 붙는 일반 경고) | × | × | × | × | × | × | × | × | × | × | × | ○ V17-rate-limit |
| V18 | ○ debug-route-in-production | ○ debug-route-in-production | × | × | × | × | × | × | × | × | × | × | × | × | × |
| V19 | × | × | × | × | × | × | ○ DS-0001·0002·0026·0029(trivy config) | × | ○ DL3007·DL3002·DL3008 | ○ CKV_DOCKER_2·7·8(CHECKOV_DIRS에 shop-api를 넣었을 때) | × | × | × | × | × |
| V20 | × | × | × | × | × | (안 돌림) | ○ OS 패키지 CRITICAL 6·HIGH 474 | ○ Critical 42·High 450 | × | × | × | × | × | × | × |
| V21 | × | × | × | × | × | × | ○ AWS-0086~0094·0107·0028 | × | × | ○ CKV_AWS_20·24·79 | × | × | × | × | × |
| V22 | × | × | × | × | × | × | ○ KSV-0017·0001·0012 외 | × | × | ○ CKV_K8S_16·20·23 외 | × | × | × | × | × |
| V23 | × | × | × | × | × | × | × | × | × | △ CKV_GHA_2·CKV2_GHA_1(기본 CHECKOV_DIRS 밖) | ○ actionlint expression, zizmor template-injection·unpinned-uses·excessive-permissions | × | × | × | × |
| V24 | × | × | × | × | × | × | × | × | × | × | × | △ 100000(API 안전 스캔만) | ○ 100000(API 능동) | ○ ST101·ST108·ST201·ST103 | △ V15-error(깨진 JSON 400)만 |

## 예상과 다른 곳

| V | 도구 | 예상 | 실측 | 이유 | 글감으로 쓸 글 |
|---|---|---|---|---|---|
| V02 | Semgrep CE·Opengrep | △ | × | p/javascript와 우리 규칙에 EJS `<%-` 규칙이 없음. CodeQL은 템플릿까지 보고 ○ | 02-05, 02-11 |
| V03 | Opengrep | ○ | × | Opengrep 랩은 우리 규칙만 돌림. 레지스트리 규칙(p/javascript)을 넣은 Semgrep만 ○ | 02-11 |
| V04 | Opengrep | ○ | △ | `--enable-interfile`은 `options.interfile`을 켠 규칙에만 적용. 처음 규칙으로는 ×, 옵션을 단 뒤 ○ | 02-11 |
| V05 | Semgrep CE·Opengrep | ○ | × | 레지스트리·우리 규칙 모두 exec 템플릿 문자열을 안 잡음. eslint-plugin-security(detect-child-process)와 CodeQL은 ○ | 02-02, 02-06 |
| V06 | Semgrep·Opengrep·CodeQL | △ | × | 하드코딩 키 규칙이 걸리지 않음. 시크릿 도구도 AWS ID 모양만 잡고 JWT 서명 키는 못 잡아 △ | 03-02 |
| V07 | Gitleaks | ○ | ○(키를 고친 뒤) | 처음 키 `AKIAFAKEV07EXAMPLE12`는 0·1 포함, EXAMPLE 끝이라 기본 규칙 밖. TruffleHog는 숫자 없는 ID도 놓침 | 03-02, 03-04 |
| V09 | OSV-Scanner | ○ | △ | 기본 make가 예외 파일(V09 4건 effectiveUntil 2027-03-31)을 읽어 숨김. 의도된 동작 | 04-02, 08-05 |
| V10 | Semgrep CE·Opengrep | ○ | × | p/javascript에 MD5 비밀번호 규칙이 걸리지 않음. CodeQL만 ○ | 02-02 |
| V10·V11 | CodeQL | △ | V10 ○, V11 × | js/insufficient-password-hash는 잡고 jwt 서명 방식(algorithms) 고정을 보는 쿼리가 없음 | 02-05 |
| V13 | ZAP 기본 | ○ | △ | `/`가 링크 없는 404 JSON이라 spider가 3 URL만 봄. 시작 주소를 /search로 주면 ○ | 06-03, 06-04 |
| V14 | ZAP 기본 | ○ | △ | 쿠키는 POST 로그인 응답에만 있어 크롤링 기본 스캔은 못 봄. API 스캔(스펙)에서만 10010·10054 | 06-04, 06-09 |
| V15 | ZAP | △ | 90022 ○ | Express 스택 응답은 90022에 걸리고 10023은 안 나옴 | 06-05 |
| V16 | ZAP 기본·능동 | △ | 기본 ×, full ○ 40040 | 10098은 안 나옴. 40040은 full 스캔에서 돌고 API 능동에서는 안 나옴 | 06-06 |
| V16 | CodeQL | △ | ○ | js/cors-permissive-configuration | 02-05 |
| V17 | CodeQL | × | △ | js/missing-rate-limiting이 로그인 경로에도 붙음(모든 라우트 일반 경고, 고친 뒤에도 남음) | 02-05, 07-05 |
| V18 | ZAP | △ | × | /api/debug는 크롤링에 안 걸림 | 06-04 |
| V19 | Checkov | ○ | ○(조건) | Makefile 기본 CHECKOV_DIRS에 shop-api가 없음. 넣으면 CKV_DOCKER_2·7·8 | 05-01, 05-03 |
| V21·V22 | Semgrep·Opengrep | △ | × | p/javascript는 HCL·YAML을 보지 않음 | 02-11 |
| V23 | Checkov | △ | △ | .github/workflows를 따로 주면 CKV_GHA_2(셸 인젝션)·CKV2_GHA_1 | 05-05 |
| V12 | Schemathesis | △ | × | schemathesis.toml의 peers 설정이 TODO라 돌리지 못함 | 07-03 |

고친 뒤(`make fix-all`) 다시 돌린 결과 요약: Semgrep 2건(고친 receipts.js의 sendFile 경고, 11부 summary.js), Opengrep 0, CodeQL은 request-forgery(fetch-image.js:55)·path-injection(thumb.js:22)·missing-rate-limiting이 남음(우리 검사 함수를 sanitizer로 모름), Gitleaks·TruffleHog는 기록과 패치 파일 때문에 남음, npm audit·OSV는 lodash·semver가 빠지고 개발 의존성만, Trivy fs 0건, 이미지 OS 취약점 4,223 → 41, Hadolint DL3066(info)만, kube-linter 0, actionlint 0, zizmor 2(starter.yml 권한, ci/dast.yml 서비스 이미지), ZAP 모든 FAIL 0, Schemathesis ST101 0(대신 ST202 4), 보안 단위 테스트 25/25 통과.
세부는 `_검수/outputs/<도구>/summary.md`와 `_검수/p3-results.md`를 봅니다.

### 랩 수정 뒤 바뀐 칸(2026-12-15)

- V05·V14·V15 Semgrep: 새 규칙 exec-string-concat(lib/thumb.js:12), cookie-without-security-flags(routes/auth.js:38), error-stack-in-response(app.js:74)이 잡음. 취약 상태 6건 → 9건, 고친 뒤는 그대로 2건(`_검수/outputs/semgrep/after-labfix/`). Opengrep은 같은 규칙 폴더를 읽어 ○로 예상하지만 다시 돌리지는 못했습니다.
- V18 Semgrep: debug-route-in-production이 ERROR가 되어 `make gate`도 막습니다.
- V13 ZAP 기본: `ZAP_START` 기본값이 /search?q=sale이라 기본 명령으로 10038·10021·10020이 나옵니다(`_검수/outputs/zap/after-labfix/`).
- V12 Schemathesis: `make scan-schemathesis-authz`(peers 설정)가 생겼지만 다시 돌리지는 않았습니다.
- DAST는 이제 모두 /api/images/fetch(V04)를 뺍니다. V04의 ZAP·Schemathesis 칸은 원래 ×라 바뀌지 않습니다.
| V | 도구 | 예상 | 실측 | 이유 | 글감으로 쓸 글 |
|---|---|---|---|---|---|
| 2026-12-15 (P3) | tools.lock 2026-12-15판(semgrep 1.189.0, Opengrep v2.1.0, CodeQL 2.27.7, gitleaks v8.30.1, npm 11.21.3 audit, osv-scanner v2.7.1, trivy 0.77.0, grype v0.122.1, hadolint v2.16.1, checkov 3.4.15, actionlint 1.7.12, zizmor 1.33.1, ZAP 2.17.1, schemathesis 4.36.1, jest 30.5.2) | 저장소 git 기록 없음. 랩 사본 커밋 기준, 결과는 `_검수/outputs/` |
