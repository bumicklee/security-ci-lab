<!-- vex/README.md: shop-api의 OpenVEX 문서를 설명합니다. -->
<!-- 04-04(도달 가능성과 VEX)에서 씁니다. 04-05의 make enrich도 이 파일을 읽습니다. -->

# vex/

`shop-api.openvex.json`은 「이 취약점이 우리 앱에 실제로 영향을 주는가」를 사람이 판단해 남긴 기록입니다. JSON은 주석을 달 수 없어서 설명을 이 파일에 둡니다.

| 권고 | 패키지 | 상태 | 근거 |
|---|---|---|---|
| GHSA-35jh-r3h4-6jhm | lodash 4.17.20 (V09) | not_affected | vulnerable_code_not_in_execute_path |
| GHSA-29mw-wpgm-hmr9 | lodash 4.17.20 (V09) | not_affected | vulnerable_code_not_in_execute_path |
| GHSA-xxjr-mmjv-4gpg | lodash 4.17.20 (V09) | not_affected | vulnerable_code_not_in_execute_path |
| GHSA-r5fr-rjxr-66jc | lodash 4.17.20 (V09) | not_affected | vulnerable_code_not_in_execute_path |
| GHSA-c2qf-rxjj-qqgw | semver 7.5.1 (V08) | affected | 사용자 입력이 `semver.satisfies`로 들어갑니다 |

권고 목록의 근거는 `docs/vulnerable-deps.md`에 있습니다.

## 쓰는 법

```bash
make scan-trivy-fs TRIVY_ARGS="--vex /src/vex/shop-api.openvex.json"
make enrich
```

## 확인할 것

- `products`에는 취약한 패키지 자체(`pkg:npm/lodash@4.17.20`)를 적습니다. Trivy 0.77.0의 파일시스템 스캔은 앱(`pkg:npm/shop-api@1.0.0`)을 제품으로 두고 패키지를 `subcomponents`로 적은 문서를 맞추지 못해, V09 결과가 그대로 남았습니다(2026-12-20 확인).
- Trivy가 결과를 CVE ID로 보고하면 `vulnerability.name`과 `aliases`를 바꿔 봅니다. TODO(P2 확인)
- `@id`의 example.com 주소는 식별용 이름일 뿐 실제 주소가 아닙니다.
- VEX는 「지금 코드 기준」 판단입니다. 누군가 `_.template`을 부르기 시작하면 이 문서는 틀린 기록이 됩니다. 그래서 08-05의 예외처럼 만료일을 두고 다시 봅니다.
