// lib/thumb.js: 관리자가 상품을 등록할 때 기본 썸네일을 상품용 이름으로 복사합니다.
// 02-03 패턴 규칙과 02-06 eslint-plugin-security(detect-child-process)가 V05를 찾는 곳입니다.
// 07-05 회귀 테스트는 이름 검사로 거부되는지만 봅니다.
const path = require('path');
const fs = require('fs/promises');

const DEFAULT_THUMB = path.join(__dirname, '..', 'assets', 'thumb-default.svg');

// 썸네일 이름은 영문 소문자, 숫자, 하이픈과 .png·.svg 확장자만 받습니다.
const SAFE_NAME = /^[a-z0-9-]{1,40}\.(png|svg)$/;

// V05 고침: 셸을 거치지 않고 파일 API로 복사합니다. 이름은 먼저 허용 모양인지 확인합니다.
async function makeThumbnail(thumbsDir, fileName) {
  if (!SAFE_NAME.test(String(fileName))) {
    const err = new Error('invalid thumbnail name');
    err.status = 400;
    err.expose = true;
    throw err;
  }
  try {
    await fs.mkdir(thumbsDir, { recursive: true });
    await fs.copyFile(DEFAULT_THUMB, path.join(thumbsDir, fileName));
    return true;
  } catch {
    // 썸네일은 부가 기능이라 복사에 실패해도 상품 등록은 계속합니다.
    return false;
  }
}

module.exports = { makeThumbnail };
