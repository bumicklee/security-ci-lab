<!-- scripts/testdata/README.md: scripts/tests의 단위 테스트가 읽는 고정 입력입니다. -->
<!-- 모든 값은 가짜입니다. 실제 도구 출력의 모양만 흉내 냈습니다. -->

# scripts/testdata

| 파일 | 쓰는 테스트 |
|---|---|
| `semgrep.sarif`, `gitleaks.sarif`, `osv.sarif` | sarif_merge, gate, pr_summary |
| `exceptions.json`, `policy.json` | gate |
| `exceptions-ok/`, `exceptions-expired/` | check_exceptions |
| `trivy-fs.json`, `grype.json`, `epss.json`, `kev.json`, `vex.json` | enrich_epss_kev |
| `zap-report.json`, `zap-report.xml`, `schemathesis.ndjson` | redact |
| `defectdojo.json` | metrics |
| `trust-policy.json` | check_trust_policy |
| `workflows/` | audit_permissions, check_pins |
| `results/`, `matrix.md` | matrix, gate(종료 코드) |

`results/`는 `out/`과 같은 모양이지만 이름을 달리했습니다. `out/`은 `.gitignore`에 들어 있기 때문입니다.
