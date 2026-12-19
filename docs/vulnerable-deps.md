# V08·V09: 일부러 넣은 취약 의존성

shop-api의 `package.json`에는 알려진 취약 판을 두 개 넣었습니다. 4부(SCA)에서 쓰며, 04-04의 「도달 가능성」 실습이 이 둘의 차이를 다룹니다.
권고 ID는 2026-12-15에 OSV API(`https://api.osv.dev/v1/vulns/<ID>`)와 osv.dev 목록에서 확인했습니다.

## 한눈에 보기

| V | 패키지 | 넣은 판 | 앱이 취약 함수를 부르나 | 고친 판(패치) |
|---|---|---|---|---|
| V08 | `semver` | 7.5.1 | 부릅니다. `routes/products.js`의 `filterByAppRange`가 사용자가 준 `appRange`를 `semver.satisfies`로 넘깁니다 | 7.8.6 (`fixes/V08.patch`) |
| V09 | `lodash` | 4.17.20 | 부르지 않습니다. `routes/products.js`의 `listCategories`가 `_.uniq`만 씁니다 | 4.18.1 (`fixes/V09.patch`) |

## V08: semver 7.5.1

| 항목 | 값 |
|---|---|
| 권고 | GHSA-c2qf-rxjj-qqgw (CVE-2022-25883) |
| 내용 | `new Range`에 신뢰할 수 없는 문자열을 넘기면 정규식 처리 시간이 크게 늘어나는 ReDoS. CWE-1333 |
| 심각도 | GitHub 등급 HIGH, CVSS 3.1 `AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H` |
| 영향 판 | 7.0.0 이상 7.5.2 미만(6.x는 6.3.1, 그 아래는 5.7.2에서 고침) |
| 앱의 호출 경로 | `GET /api/products?appRange=…` → `filterByAppRange` → `semver.satisfies(…, appRange)` → 내부에서 `new Range(appRange)` |
| 고른 이유 | 권고가 하나뿐이라 결과를 읽기 쉽습니다. 취약 함수(`Range` 해석)와 사용자 입력이 한 줄로 이어져 「부른다」를 코드로 보여 주기 쉽습니다. 설치 스크립트가 없는 순수 JS 패키지입니다(의존성 `lru-cache` 하나) |
| 고친 판 | 7.8.6(2026-12-15 기준 최신). 7.5.2부터 고쳐졌습니다 |

참고: `jsonwebtoken` 9.0.3은 `semver ^7.5.4`를 써서 자기 폴더 아래에 7.8.6을 따로 받습니다. 그래서 설치하면 semver가 두 판 들어옵니다. 도구 결과에는 7.5.1만 걸려야 합니다.

7.5.1은 직접 의존성만의 것이 아닙니다. `better-sqlite3` 12.10.0 → `prebuild-install` 7.1.3 → `node-abi` 3.104.0이 `semver ^7.3.5`를 요구하고, 이 범위를 7.5.1이 만족하므로 node-abi도 루트의 7.5.1을 함께 씁니다. 개발용이 아닌 간접 경로입니다. `package.json`의 semver만 올리면(fixes/V08.patch) 두 경로 모두 7.8.6을 쓰게 됩니다. 04-01에서 `npm explain semver`로 두 경로를 확인합니다.

| lockfile 키 | 판 | 요구한 패키지(범위) | 개발용 |
|---|---|---|---|
| `node_modules/semver` | 7.5.1 | shop-api(`7.5.1`), node-abi 3.104.0(`^7.3.5`) | 아님 |
| `node_modules/jsonwebtoken/node_modules/semver` | 7.8.6 | jsonwebtoken 9.0.3(`^7.5.4`) | 아님 |

## V09: lodash 4.17.20

4.17.20에 걸리는 권고는 넷입니다. 앱은 이 가운데 어느 함수도 부르지 않습니다.

| 권고 | CVE | 취약 함수 | 고친 판 | GitHub 등급 |
|---|---|---|---|---|
| GHSA-35jh-r3h4-6jhm | CVE-2021-23337 | `_.template` | 4.17.21 | HIGH |
| GHSA-29mw-wpgm-hmr9 | CVE-2020-28500 | `_.toNumber`, `_.trim`, `_.trimEnd` | 4.17.21 | MODERATE |
| GHSA-xxjr-mmjv-4gpg | CVE-2025-13465 | `_.unset`, `_.omit`, `_.pullAt` | 4.17.23 | MODERATE |
| GHSA-r5fr-rjxr-66jc | CVE-2026-4800 | `_.template`(`options.imports` 키 이름) | 4.18.0 | HIGH |

- GHSA-f23m-r3pf-42rh(CVE-2026-2950, `_.unset`·`_.omit`·`_.pullAt`)는 4.17.23부터 4.18.1 미만에만 걸립니다. 4.17.20에는 해당하지 않지만, 고친 판을 4.17.23으로 고르면 걸리므로 패치는 4.18.1로 올립니다.
- GHSA-p6mc-m468-83gw(CVE-2020-8203, `_.pick`·`_.set`·`_.zipObjectDeep`)는 lodash 4.17.19에서 고쳐져 4.17.20에는 해당하지 않습니다.

| 항목 | 값 |
|---|---|
| 앱의 호출 | `_.uniq` 하나뿐입니다. `grep -rn "_\." shop-api/routes shop-api/lib`로 확인합니다 |
| 고른 이유 | 초보자도 아는 패키지이고, HIGH 권고가 있어도 앱이 그 함수를 부르지 않는 상황을 그대로 보여 줍니다. 04-04에서 OpenVEX `not_affected`(근거 `vulnerable_code_not_in_execute_path`)로 기록하는 연습에 맞습니다. 의존성과 설치 스크립트가 없는 순수 JS 패키지입니다 |
| 고친 판 | 4.18.1(2026-12-15 기준 최신) |

## 도구가 둘을 구별하나

npm audit, OSV-Scanner, Trivy, Grype는 V08과 V09를 똑같이 「취약 판 사용」으로 보고할 것으로 예상합니다. OSV-Scanner의 도달 가능성 분석은 Go·Rust만 지원합니다(SC A 3절). 둘을 가르는 일은 사람이 코드를 확인하고 VEX로 남기는 몫입니다(04-04). P3 실측에서도 네 도구 모두 V08과 V09를 똑같이 보고했습니다(`docs/detection-matrix.md`). 단 `make scan-osv`는 기본으로 `exceptions/osv-scanner.toml`을 읽어 V09를 숨기므로, 예외 없이 보려면 `OSV_CONFIG=`로 끕니다.

## 패치가 서로 겹치지 않게 한 배치

`package.json`의 `dependencies`에서 `lodash`를 맨 위에, `semver`를 맨 아래에 두었습니다. 두 줄이 가까우면 `fixes/V08.patch`와 `fixes/V09.patch`의 앞뒤 문맥 줄이 겹쳐 차례로 적용할 수 없기 때문입니다. `npm install <패키지>`로 새 의존성을 더하면 npm이 이름 순으로 다시 정렬할 수 있으니, 실습 중에는 의존성을 더하지 않습니다.

## lockfile

`shop-api/package-lock.json`(lockfileVersion 3)은 P2에서 npm 12.2.3(`npx -y npm@12.2.3 install`)으로 만들어 커밋했습니다. 개발 의존성이 늘어난 뒤 `npm install --package-lock-only`로 한 번 더 맞췄습니다(2026-12-15). `npm ci`와 SCA 도구가 이 파일을 기준으로 돕니다. npm audit는 lockfile이 꼭 있어야 합니다(SC A 1.3).

- `fixes/V08.patch`·`V09.patch`는 지금 `package.json`만 바꿉니다. 패치를 적용한 뒤에는 lockfile도 다시 맞춰야 `npm ci`가 됩니다.

## 네이티브 모듈 better-sqlite3와 npm 12

- `package.json`의 `allowScripts`에 `"better-sqlite3@12.10.0": true`를 넣었습니다. npm 12는 의존성 설치 스크립트를 기본으로 막고, 루트 `package.json`의 `allowScripts` 정책에 있는 것만 실행합니다(SC A 1절). 판을 붙인 항목(`pkg@1.2.3`)은 npm 12 문서의 형식을 따랐고, npm 12.2.3에서 그대로 동작했습니다.
- 12.10.0의 설치 스크립트는 `prebuild-install || node-gyp rebuild --release`입니다(npm 레지스트리에서 확인).
- 확인한 사실: better-sqlite3 13.x(최신 13.2.0)는 미리 빌드한 바이너리를 패키지에 함께 넣고 설치 스크립트를 없앴습니다. 13.x로 올리면 04-09의 「설치 스크립트 승인」 예가 사라집니다. 그래서 13절 결정 11을 따라 12.x를 골랐습니다. 저자 확인이 필요합니다.
- TODO(P2 확인): GitHub 릴리스의 12.12.0은 npm 레지스트리 판별 주소가 404를 돌려줘, 레지스트리에서 확인한 12.10.0을 썼습니다. `npm view better-sqlite3 versions`로 12.x 최신 판을 다시 확인합니다.
- P2에서 확인: 승인 명령은 `npm install-scripts approve <패키지>`입니다(`ls`, `deny`도 있음). `npm approve-scripts`라는 명령은 없습니다. lockfile을 만들 때 막힌 설치 스크립트는 `@parcel/watcher@2.6.0`(jest 쪽 개발 의존성, 감시 모드 전용) 하나였고 테스트에는 영향이 없습니다.
