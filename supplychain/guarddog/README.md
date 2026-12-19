<!-- supplychain/guarddog/README.md: 12-01 「npm 악성 패키지 막기」 랩 안내입니다. -->

# 악성 패키지 막기: OSV MAL, GuardDog, ignore-scripts, trusted publishing

취약한 판(V08·V09)과 「처음부터 악의적인 패키지」는 다른 문제입니다. 앞의 것은 SCA가 CVE·GHSA로 찾고, 뒤의 것은 패키지 코드와 메타데이터의 수상한 모양(설치 스크립트, 난독화, 자격 증명 수집 흔적)으로 찾습니다.

## 쓰는 것과 근거

| 무엇 | 사실 | 근거 |
|---|---|---|
| OSV의 악성 패키지 기록 | ossf/malicious-packages(Apache-2.0)가 OSV 형식으로 싣고, ID는 `MAL`로 시작합니다. OSV-Scanner 결과에서 `MAL-`로 시작하는 ID를 따로 봅니다 | AI 9절 9-6 |
| GuardDog | DataDog, Apache-2.0, v3.2.0(2026-08-12). PyPI·npm·Go·crates·RubyGems·GitHub Actions·VSCode 확장. `guarddog npm scan <패키지>` | AI 9절 9-6 |
| npm `ignore-scripts` | 기본값 false. 켜면 설치 스크립트를 돌리지 않습니다. npm 12는 설치 스크립트 허용 목록(04-09)이 따로 있습니다 | AI 9절 9-6, 04-09 카드 |
| npm trusted publishing | OIDC로 배포 토큰 없이 배포. npm CLI 11.5.1 이상, Node 22.14.0 이상 | AI 9절 9-6 |
| Shai-Hulud | CISA 경보 2025-09-23: npm 패키지 500개 이상 침해, 자기 복제 웜, 클라우드·GitHub 자격 증명 탈취. 권고: 잠금 파일·캐시 점검, 자격 증명 교체, 피싱 저항 MFA | AI 9절 9-7 |

## 랩 순서

1. `make scan-osv`의 결과에서 `MAL-` ID가 있는지 `make osv-mal`로 거릅니다. 실습 앱에는 없어야 정상입니다.
2. `make scan-guarddog`로 `targets.txt`의 패키지를 하나씩 살펴봅니다. 경고가 나오면 규칙 이름과 파일 위치만 기록하고, 사람이 패키지 코드를 열어 판단합니다.
3. `make npm-ci-ignore-scripts`로 설치 스크립트 없이 설치해 봅니다. `better-sqlite3`처럼 설치 스크립트가 필요한 패키지가 어떻게 되는지 보고, 04-09의 허용 목록과 비교합니다.
4. CI 시크릿 범위 줄이기: 의존성 설치 단계에 시크릿을 주지 않습니다(`ci/security.yml`의 잡 나누기 확인).
5. 내 패키지를 배포한다면 trusted publishing 조건(위 표)을 점검표로 확인합니다.

- 악성 패키지의 실제 코드는 저장소나 글에 옮기지 않습니다. 패키지 이름·판·권고 ID까지만 적습니다.
- TODO(P2 확인): GuardDog의 판 지정 옵션(`--version`), SARIF·JSON 출력 옵션, lockfile 전체 검사 명령(`npm verify` 계열) 유무, 공식 컨테이너 이미지 유무.
