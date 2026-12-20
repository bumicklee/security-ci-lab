// routes/receipts.js: receipts/ 폴더의 영수증 파일을 내려받습니다.
// 02-05(CodeQL)와 06-06(능동 스캔)에서 V03을 봅니다.
// 07-05 회귀 테스트는 이름에 경로 구분자가 든 요청이 거부되는지 확인합니다.
const path = require('path');
const express = require('express');

// 영수증 이름은 receipt-주문번호.txt 모양만 받습니다.
const RECEIPT_NAME = /^receipt-[0-9]{1,10}\.txt$/;

module.exports = function receiptsRouter({ config }) {
  const router = express.Router();

  router.get('/:file', (req, res, next) => {
    // V03 고침: 이름 모양을 먼저 확인합니다. 경로 구분자가 든 이름은 여기서 400이 됩니다.
    // sendFile의 root 옵션으로 receipts 폴더 밖의 파일은 보내지 않게 한 번 더 막습니다.
    const file = req.params.file;
    if (!RECEIPT_NAME.test(file) || path.basename(file) !== file) {
      return res.status(400).json({ error: 'invalid receipt name' });
    }
    return res.sendFile(file, { root: config.receiptsDir }, (err) => {
      if (err) next(err);
    });
  });

  return router;
};
