<!-- exception-request.md: 보안 검사 예외 신청 양식입니다. -->
<!-- 08-05(예외와 기준선 관리) 랩 L08-05에서 씁니다. 승인되면 exceptions/에 만료일과 함께 옮깁니다. -->

# 보안 검사 예외 신청

예외는 「지금은 고치지 않는다」는 결정입니다. 「문제가 없다」는 뜻이 아닙니다. 모든 예외에는 만료일이 있습니다.

| 항목 | 내용 |
|---|---|
| 예외 ID(EX-번호) | |
| 신청자 | |
| 도구 | |
| 규칙 ID 또는 취약점 ID | |
| 위치(파일, 패키지) | |
| 종류 | 오탐 / 위험 수용 / 고칠 판 없음 / 영향 없음(VEX) |
| 근거 | |
| 대신 둔 보호 장치 | |
| 만료일(YYYY-MM-DD) | |
| 승인자 | |
| 승인 날짜 | |

## 어디에 적나

| 도구 | 적는 곳 | 만료 지원 |
|---|---|---|
| OSV-Scanner | `exceptions/osv-scanner.toml`의 `effectiveUntil` | 도구가 지원 |
| Trivy | `exceptions/.trivyignore`의 `exp:` | 도구가 지원 |
| Semgrep, Gitleaks, Grype 등 | `exceptions/exceptions.json` | `scripts/check_exceptions.py`가 검사 |

## 확인

- [ ] 만료일이 너무 멀지 않습니다(팀이 정한 최대 기간: ____일).
- [ ] 같은 문제의 예외가 이미 있지 않습니다.
- [ ] `make check-exceptions`가 통과합니다.
