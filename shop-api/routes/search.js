// routes/search.js: 검색 결과를 HTML 화면으로 보여 줍니다.
// V02는 이 라우터가 아니라 views/search.ejs의 출력 방식에 있습니다(02-02, 06-06).
// 여기의 SQL은 자리표시자를 써서 V01과 섞이지 않게 했습니다.
const express = require('express');

module.exports = function searchRouter({ db }) {
  const router = express.Router();

  router.get('/', (req, res) => {
    const q = typeof req.query.q === 'string' ? req.query.q : '';
    const items = db
      .prepare('SELECT id, name, price FROM products WHERE name LIKE ? ORDER BY id')
      .all('%' + q + '%');
    res.render('search', { q, items });
  });

  return router;
};
