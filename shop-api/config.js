// config.js: 앱 설정을 한곳에서 만듭니다.
// 03-02(Gitleaks)와 04-03(Trivy secret)에서 V06을 찾고, 06-04에서 V18이 이 값을 노출합니다.
// 이 파일의 키는 모두 가짜입니다. 이름과 값에 FAKE를 넣었습니다.
const path = require('path');

// 꼭 있어야 하는 환경 변수를 읽습니다. 없으면 시작할 때 바로 멈춥니다.
function requireEnv(env, name) {
  const value = env[name];
  if (!value) throw new Error(`환경 변수 ${name}이(가) 필요합니다. .env.example을 보세요.`);
  return value;
}

function loadConfig(env = process.env) {
  return {
    env: env.NODE_ENV || 'development',
    port: Number(env.PORT || 8080),
    host: env.HOST || '127.0.0.1',
    dbFile: env.DB_FILE || path.join(__dirname, 'data', 'shop.db'),
    receiptsDir: path.join(__dirname, 'receipts'),
    thumbsDir: env.THUMBS_DIR || path.join(__dirname, 'data', 'thumbs'),
    allowedOrigins: (env.ALLOWED_ORIGINS || 'http://127.0.0.1:8080').split(','),


    // V06 고침: JWT 서명 키는 환경 변수에서만 읽습니다.
    jwtSecret: requireEnv(env, 'JWT_SECRET'),


    aws: {
      region: env.AWS_REGION || 'ap-northeast-2',
      bucket: env.RECEIPT_BUCKET || 'example-shop-receipts',
      // V06 고침: AWS 키는 코드에 두지 않습니다. 운영에서는 역할(IAM Role)이나 OIDC로 받습니다(08-08).
      accessKeyId: env.AWS_ACCESS_KEY_ID || '',
      secretAccessKey: env.AWS_SECRET_ACCESS_KEY || '',
    },
  };
}

module.exports = { loadConfig };
