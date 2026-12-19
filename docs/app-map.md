# shop-api 파일 안내

shop-api는 이 시리즈의 실습 앱입니다. 일부러 취약하게 만들었고 `127.0.0.1:8080`에서만 엽니다.
아래 표는 파일마다 「무슨 일을 하나, 어떤 취약점(V)이 있나, 어느 글에서 쓰나」를 적었습니다. 글 번호는 기획안 5-1절을 따릅니다.
취약한 줄에는 `// V01: …(fixes/V01.patch에서 고침)` 같은 주석이 붙어 있으니 파일을 열면 바로 찾을 수 있습니다.

## 요청 하나가 지나가는 길

1. `server.js`가 `app.js`의 `createApp()`으로 앱을 만들고 포트를 엽니다.
2. `app.js`가 공통 처리(CORS, JSON 해석, 쿠키 읽기)를 거친 뒤 경로에 맞는 `routes/*.js`로 넘깁니다.
3. 라우터는 `db/`의 SQLite와 `lib/`의 도우미 함수를 씁니다.
4. 오류가 나면 `app.js` 맨 아래의 오류 처리기가 응답을 만듭니다.

## 앱 코드

| 파일 | 하는 일 | V | 쓰는 글 |
|---|---|---|---|
| `server.js` | 앱을 만들고 `HOST:PORT`로 엽니다. 기본값은 127.0.0.1 | | 01-08 |
| `app.js` | 앱 조립. 미들웨어, 라우터 등록, 404, 오류 처리. V마다 `----- VNN 구역 -----` 주석으로 나눴습니다 | V13, V15, V16, V18, V24 | 06-03, 06-04, 06-06, 07-04, 02-04 |
| `config.js` | 환경 변수로 설정을 만듭니다. 가짜 JWT 키와 AWS 키 모양 값이 하드코딩돼 있습니다 | V06 | 03-02, 03-04, 04-03 |
| `routes/auth.js` | 회원 가입, 로그인(JWT 발급, `session` 쿠키) | V14, V17, V24 | 06-04, 06-07, 07-02, 07-04 |
| `routes/products.js` | 상품 목록·검색 API(`GET /api/products?q=&appRange=`) | V01, V08, V09 | 02-01, 02-02, 02-03, 02-05, 04-04, 07-05 |
| `routes/search.js` | 검색 결과 HTML 화면(`GET /search?q=`). SQL은 안전하게 썼습니다 | (V02는 화면 파일에) | 02-02, 06-06 |
| `views/search.ejs` | 검색 화면 템플릿. 검색어를 이스케이프 없이 출력합니다 | V02 | 02-02, 06-06, 07-05 |
| `routes/receipts.js` | 영수증 파일 내려받기(`GET /api/receipts/:file`) | V03 | 02-05, 06-06, 07-05 |
| `routes/images.js` | 이미지 URL 확인(`POST /api/images/fetch`). 받은 URL을 다른 파일로 넘깁니다(source) | V04 | 02-01, 02-05, 02-11, 07-01 |
| `lib/fetch-image.js` | 실제로 URL에 요청을 보냅니다(sink) | V04 | 02-01, 02-05, 02-11, 07-05 |
| `routes/admin.js` | 관리자 상품 등록(`POST /api/admin/products`) | (V05는 lib/thumb.js에) | 02-06, 07-05 |
| `lib/thumb.js` | 썸네일 복사. 이름을 셸 명령 문자열에 붙입니다 | V05 | 02-03, 02-06, 07-05 |
| `routes/orders.js` | 주문 조회(`GET /api/orders/:id`). 로그인은 보지만 주인인지는 보지 않습니다 | V12, V24 | 02-04, 06-11, 07-01, 07-02, 07-03 |
| `routes/debug.js` | 설정 일부를 보여 주는 디버그 경로(`GET /api/debug/config`) | V18 | 02-04, 06-04 |
| `lib/auth.js` | 비밀번호 해시(MD5), JWT 발급·검증, 로그인 확인 미들웨어 | V10, V11 | 02-02, 02-04, 02-06 |
| `routes/summary.js` | 랩 전용 요약 미리보기(`POST /api/summary`). LAB_AI=1일 때만 등록. 모델 출력을 이스케이프 없이 HTML에 넣습니다 | V25 | 11-09 |
| `lib/llm-client.js` | 로컬 LLM(Ollama OpenAI 호환 API) 클라이언트. 주소는 127.0.0.1·localhost·ollama만 받습니다. 응답 해석 함수는 12-03 퍼즈 대상 | | 11-09, 12-03 |
| `db/schema.sql` | SQLite 테이블 정의 | | 01-08 |
| `db/seed.js` | 가짜 사용자(alice, bob, admin)와 상품, 주문(1001·1002·2001) | | 01-08, 07-03 |
| `db/index.js` | DB 연결, 스키마와 시드 넣기. 테스트는 `:memory:`로 엽니다 | | 01-08, 04-09 |

## 설정과 배포 파일

| 파일 | 하는 일 | V | 쓰는 글 |
|---|---|---|---|
| `package.json` | 의존성과 스크립트. 취약 판 `semver`·`lodash`, npm 12 `allowScripts`. 개발 의존성에 Jazzer.js·StrykerJS(12-03·12-04) | V08, V09 | 04-01~04-05, 04-07, 04-09, 12-03, 12-04 |
| `package-lock.json` | npm 12.2.3으로 만든 lockfile(lockfileVersion 3). semver 7.5.1은 직접 의존성과 node-abi(better-sqlite3 → prebuild-install 경유) 두 경로가 함께 씁니다 | V08, V09 | 04-01, 04-09 |
| `Dockerfile` | 이미지 만들기. `latest` 태그, root 실행, 쓰지 않는 도구 | V19 | 05-01, 05-02 |
| `compose.yaml` | `make up`이 씁니다. `127.0.0.1:8080:8080`으로만 엽니다 | | 01-08, 06-03 |
| `.dockerignore` | 이미지에 넣지 않을 파일(.env, 테스트, 로컬 DB) | | 05-01 |
| `.env.example` | 환경 변수 예시(가짜 값). `.env`로 복사해 씁니다 | | 01-08, 03-01 |
| `.gitignore` | 로컬 DB와 썸네일 폴더(`data/`)를 커밋하지 않습니다 | | 01-08 |
| `openapi.yaml` | 의도한 동작을 적은 OpenAPI 3.0.3 명세. 코드와 다른 곳을 도구가 찾습니다 | V24 | 06-09, 07-01, 07-02 |
| `eslint.config.js` | eslint-plugin-security 설정 | | 02-06 |
| `receipts/receipt-*.txt` | 가짜 영수증 셋(주문 1001·1002·2001) | | 02-05, 07-05 |
| `assets/thumb-default.svg` | 썸네일 원본 그림 | | 07-05 |

## 테스트(7부)

`npm test` 또는 `npm run test:security`로 돌립니다(`make test-security`). 서버를 띄우지 않고 supertest로 앱 객체에 요청합니다.
테스트는 「막혔는지 확인」만 합니다. 수정 전에는 실패하고, 해당 `fixes/VNN.patch`를 적용하면 통과하도록 썼습니다.

| 파일 | 확인하는 것 | V | 쓰는 글 |
|---|---|---|---|
| `jest.config.js` | Jest 설정 | | 07-03 |
| `test/setup-env.js` | 테스트용 환경 변수(가짜 JWT 키) | | 07-03 |
| `test/helpers.js` | 메모리 DB로 새 앱 만들기, 로그인 도우미 | | 07-03 |
| `test/V12-idor.test.js` | 사용자 둘(alice, bob)로 남의 주문을 볼 수 없는지 | V12 | 07-03 |
| `test/V14-cookie.test.js` | 운영 설정에서 쿠키에 HttpOnly, SameSite, Secure가 있는지 | V14 | 07-04 |
| `test/V15-error.test.js` | 오류 응답에 스택 트레이스가 없는지 | V15 | 07-04 |
| `test/V17-rate-limit.test.js` | 로그인 다섯 번 실패 뒤 429로 막는지 | V17 | 07-04 |
| `test/regression-V01-sql.test.js` | 따옴표가 든 검색어를 글자 그대로 찾는지 | V01 | 07-05 |
| `test/regression-V02-xss.test.js` | 검색어 속 꺾쇠가 이스케이프되는지 | V02 | 07-05 |
| `test/regression-V03-path.test.js` | 경로 구분자가 든 영수증 이름을 거부하는지 | V03 | 07-05 |
| `test/regression-V04-ssrf.test.js` | 내부 주소 URL을 요청 전에 거부하는지(가짜 fetch) | V04 | 07-05 |
| `test/regression-V05-command.test.js` | 허용 모양이 아닌 썸네일 이름을 거부하는지(가짜 child_process) | V05 | 07-05 |
| `test/V25-summary-output.test.js` | 모델 출력이 HTML에서 이스케이프되는지(가짜 모델). LAB_AI=1일 때만 돌고, 아니면 건너뜁니다 | V25 | 11-09 |

## 수정 패치가 더하는 파일

패치를 적용하면 아래 파일이 새로 생깁니다. 처음 저장소에는 없습니다.

| 파일 | 더하는 패치 | 하는 일 |
|---|---|---|
| `lib/security-headers.js` | V13 | 보안 헤더 미들웨어 |
| `lib/rate-limit.js` | V17 | 로그인 실패 횟수 제한 미들웨어 |
| `lib/validate.js` | V24 | openapi.yaml 형식에 맞는지 먼저 검사 |
| `healthcheck.js` | V19 | 셸 없는 이미지용 헬스 체크 |

## 같은 파일을 여러 V가 고칠 때

`app.js`, `routes/auth.js`, `lib/auth.js`, `package.json`은 여러 패치가 함께 고칩니다. 패치끼리 줄이 겹치지 않게 구역을 나눠 두었으니, 구역 사이의 빈 줄과 머리 주석을 지우지 마세요. 지우면 `make fix-all`이 실패할 수 있습니다.

## shop-java(02-06)

| 파일 | 하는 일 | V(옮겨 심은 것) | 쓰는 글 |
|---|---|---|---|
| `shop-java/pom.xml` | Spring Boot 4.2.0, SpotBugs 4.10.5.0 + FindSecBugs 1.14.0 | | 02-06 |
| `ShopJavaApplication.java` | 시작점 | | 02-06 |
| `ShopController.java` | 요청을 받아 넘깁니다(source) | | 02-06 |
| `ProductRepository.java` | 검색 SQL을 문자열로 조립합니다(sink) | V01 | 02-06 |
| `PasswordHasher.java` | MD5 비밀번호 해시 | V10 | 02-06 |

`fixes/V01.patch`와 `fixes/V10.patch`가 shop-java 쪽도 함께 고칩니다.

## V25와 11부·12부 파일

V25는 11부(11-09) 전용 취약점입니다. 기획안 4-2절 V01~V24 점수판 밖이라 `make fix-all`과 캡스톤 「24개를 0개로」에 들어가지 않습니다. 앱은 환경 변수 `LAB_AI=1`이거나 `createApp({ labAi: true })`일 때만 `/api/summary`를 등록합니다. 고칠 때는 `make fix V=V25`를 따로 씁니다.

| 파일 | 하는 일 | 쓰는 글 |
|---|---|---|
| `fixes/V25.patch` | 요약 HTML에 넣기 전에 이스케이프(`escapeHtml`). V01~V24를 모두 적용한 뒤에도 적용됩니다 | 11-09 |
| `fuzz/llm-response.fuzz.js` | `parseChatResponse`가 정해진 오류만 던지는지 퍼징 | 12-03 |
| `fuzz/app-range.fuzz.js` | semver 범위 해석이 시간 안에 끝나는지 퍼징(V08 관찰) | 12-03 |
| `fuzz/corpus/` | 정상 모양 씨앗 입력. 퍼저가 찾은 충돌 입력은 커밋하지 않습니다 | 12-03 |
| `stryker.config.json` | 보안 테스트가 지키는 파일(`routes/orders.js`, `routes/auth.js`, `lib/rate-limit.js`, `app.js`)에 변이를 넣는 설정. `make fix-all` 뒤에 돌립니다 | 12-04 |

## 정답표

`docs/answer-key.json`은 V01~V24의 파일·줄 범위·CWE를 적은 정답표입니다. 11-06에서 `scripts/ai_eval.py`가 AI 리뷰 지적을 채점할 때 씁니다. 줄 범위는 고치기 전 코드 기준이라, 앱 코드를 바꾸면 이 파일도 맞춥니다. V07(커밋 기록)과 V20(이미지)은 코드만 읽는 리뷰가 볼 수 없으므로 재현율 분모에서 뺍니다.

