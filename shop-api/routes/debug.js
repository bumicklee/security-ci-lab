// routes/debug.js: 개발할 때 설정을 확인하려고 만든 경로입니다.
// V18: 운영 빌드에서도 켜져 있습니다. app.js가 늘 등록합니다(fixes/V18.patch에서 고침).
// 02-04의 우리 Semgrep 규칙과 06-04 ZAP 결과에서 봅니다.
const express = require('express');

module.exports = function debugRouter({ config }) {
  const router = express.Router();

  router.get('/config', (req, res) => {
    res.json({
      env: config.env,
      dbFile: config.dbFile,
      allowedOrigins: config.allowedOrigins,
      awsRegion: config.aws.region,
      awsAccessKeyId: config.aws.accessKeyId,
      node: process.version,
    });
  });

  return router;
};
