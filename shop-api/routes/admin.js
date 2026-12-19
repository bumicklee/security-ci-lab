// routes/admin.js: 관리자 상품 등록입니다.
// 상품을 넣은 뒤 lib/thumb.js로 썸네일을 만듭니다. V05는 lib/thumb.js에 있습니다.
// 07-05 회귀 테스트가 이 경로로 썸네일 이름 검사를 확인합니다.
const express = require('express');
const { requireAuth, requireAdmin } = require('../lib/auth');
const { makeThumbnail } = require('../lib/thumb');

module.exports = function adminRouter({ db, config }) {
  const router = express.Router();

  router.post('/products', requireAuth(config), requireAdmin, async (req, res) => {
    const { name, price, category, thumbnail } = req.body || {};
    // 썸네일을 먼저 만듭니다. 이름이 잘못되면 상품을 넣기 전에 멈추게 하려는 순서입니다.
    const thumbCreated = thumbnail ? await makeThumbnail(config.thumbsDir, thumbnail) : false;
    const info = db
      .prepare('INSERT INTO products (name, price, category, thumbnail) VALUES (?, ?, ?, ?)')
      .run(name, price, category || 'etc', thumbnail || null);
    res.status(201).json({ id: Number(info.lastInsertRowid), thumbCreated });
  });

  return router;
};
