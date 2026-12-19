// routes/receipts.js: receipts/ 폴더의 영수증 파일을 내려받습니다.
// 02-05(CodeQL)와 06-06(능동 스캔)에서 V03을 봅니다.
// 07-05 회귀 테스트는 이름에 경로 구분자가 든 요청이 거부되는지 확인합니다.
const path = require('path');
const express = require('express');

module.exports = function receiptsRouter({ config }) {
  const router = express.Router();

  router.get('/:file', (req, res, next) => {
    // V03: 파일 이름을 검사하지 않고 경로에 붙입니다(fixes/V03.patch에서 고침).
    const filePath = path.join(config.receiptsDir, req.params.file);
    res.sendFile(filePath, (err) => {
      if (err) next(err);
    });
  });

  return router;
};
