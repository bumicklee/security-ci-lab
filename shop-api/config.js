// config.js: 앱 설정을 한곳에서 만듭니다.
// 03-02(Gitleaks)와 04-03(Trivy secret)에서 V06을 찾고, 06-04에서 V18이 이 값을 노출합니다.
// 이 파일의 키는 모두 가짜입니다. 이름과 값에 FAKE를 넣었습니다.
const path = require('path');

function loadConfig(env = process.env) {
  return {
    env: env.NODE_ENV || 'development',
    port: Number(env.PORT || 8080),
    host: env.HOST || '127.0.0.1',
    dbFile: env.DB_FILE || path.join(__dirname, 'data', 'shop.db'),
    receiptsDir: path.join(__dirname, 'receipts'),
    thumbsDir: env.THUMBS_DIR || path.join(__dirname, 'data', 'thumbs'),
    allowedOrigins: (env.ALLOWED_ORIGINS || 'http://127.0.0.1:8080').split(','),


    // V06: JWT 서명 키를 코드에 하드코딩했습니다(fixes/V06.patch에서 고침).
    // FAKE 값입니다. 실제 서비스에서 쓰지 않습니다.
    jwtSecret: 'FAKE-shop-api-jwt-signing-key-do-not-use-0f3c9a7d2b',


    aws: {
      region: env.AWS_REGION || 'ap-northeast-2',
      bucket: env.RECEIPT_BUCKET || 'example-shop-receipts',
      // V06: AWS 접근 키 모양의 가짜 값을 하드코딩했습니다(fixes/V06.patch에서 고침).
      // 탐지 도구가 형식을 알아보도록 AKIA로 시작하게 만들었습니다. 이 키는 어디서도 유효하지 않습니다.
      accessKeyId: 'AKIAFAKE2LAB3KEY4567',
      secretAccessKey: 'FAKEsecretKeyForLabOnly0000NotRealAbCdEf',
    },
  };
}

module.exports = { loadConfig };
