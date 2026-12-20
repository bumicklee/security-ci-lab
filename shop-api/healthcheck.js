// healthcheck.js: 셸이 없는 실행 이미지에서 HEALTHCHECK로 쓰는 작은 검사입니다(V19 수정 패치가 더합니다).
// /health가 200이면 0, 아니면 1로 끝납니다.
// distroless 이미지 안의 node 경로는 /nodejs/bin/node입니다(이미지 엔트리포인트로 확인, 2026-12-15).
const http = require('http');

const req = http.get({ host: '127.0.0.1', port: process.env.PORT || 8080, path: '/health', timeout: 2000 }, (res) => {
  process.exit(res.statusCode === 200 ? 0 : 1);
});
req.on('error', () => process.exit(1));
req.on('timeout', () => {
  req.destroy();
  process.exit(1);
});
