// routes/images.js: 상품 이미지 URL을 받아 미리 확인합니다.
// V04의 source입니다. 받은 url을 다른 파일(lib/fetch-image.js)의 함수로 넘깁니다.
// 02-11에서 Semgrep CE·Opengrep·CodeQL이 이 파일 경계를 따라가는지 비교합니다.
const express = require('express');
const { fetchImage } = require('../lib/fetch-image');

module.exports = function imagesRouter() {
  const router = express.Router();

  router.post('/fetch', async (req, res) => {
    const { url } = req.body || {};
    const result = await fetchImage(url);
    res.json(result);
  });

  return router;
};
