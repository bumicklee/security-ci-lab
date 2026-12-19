<!-- examples/README.md: shop-api 밖의 짧은 비교용 예제를 설명합니다. -->
<!-- 02-06(언어별 SAST)과 04-02(SCA 도구 비교)에서 씁니다. -->

# examples/

shop-api는 JavaScript입니다. 다른 언어의 도구가 같은 취약 모양을 어떻게 보고하는지 보려고 아주 짧은 예제를 두었습니다. 실행하지 않고, 정적 검사 대상으로만 씁니다.

| 폴더 | 도구 | make |
|---|---|---|
| `python-mini/` | Bandit, pip-audit | `make scan-bandit`, `make scan-pip-audit` |
| `go-mini/` | gosec | `make scan-gosec` |

주석의 규칙 번호(B602, G401 등)는 예상입니다. 실제로 나온 번호는 P3에서 확인합니다. TODO(P2 확인)
Java 예제는 lab-app이 만든 `shop-java/`를 씁니다(`make scan-spotbugs`).
