// lib/thumb.js: 관리자가 상품을 등록할 때 기본 썸네일을 상품용 이름으로 복사합니다.
// 02-03 패턴 규칙과 02-06 eslint-plugin-security(detect-child-process)가 V05를 찾는 곳입니다.
// 07-05 회귀 테스트는 이름 검사로 거부되는지만 봅니다.
const path = require('path');
const { exec } = require('child_process');

const DEFAULT_THUMB = path.join(__dirname, '..', 'assets', 'thumb-default.svg');

// V05: 사용자가 준 썸네일 이름을 셸 명령 문자열에 그대로 붙입니다(fixes/V05.patch에서 고침).
function makeThumbnail(thumbsDir, fileName) {
  return new Promise((resolve) => {
    exec('mkdir -p ' + thumbsDir + ' && cp ' + DEFAULT_THUMB + ' ' + thumbsDir + '/' + fileName, (err) => {
      // 썸네일은 부가 기능이라 실패해도 상품 등록은 계속합니다.
      resolve(!err);
    });
  });
}

module.exports = { makeThumbnail };
