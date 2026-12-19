// routes/orders.js: 주문 한 건을 조회합니다. 로그인이 필요합니다.
// V12(IDOR)는 범용 스캐너가 기본 설정으로 잡지 못합니다. 02-04의 우리 규칙과 07-03의 테스트가 맡습니다.
const express = require('express');
const { requireAuth } = require('../lib/auth');

function toOrderView(order) {
  return {
    id: order.id,
    userId: order.user_id,
    total: order.total,
    items: JSON.parse(order.items_json),
    receiptFile: order.receipt_file,
    createdAt: order.created_at,
  };
}

module.exports = function ordersRouter({ db, config }) {
  const router = express.Router();

  router.get('/:id', requireAuth(config), (req, res) => {
    const order = db.prepare('SELECT * FROM orders WHERE id = ?').get(req.params.id);

    // V12: 로그인만 확인하고 주문의 주인인지 확인하지 않습니다(fixes/V12.patch에서 고침).
    // 없는 주문 번호면 toOrderView가 실패해 500이 납니다(V24). V12 패치가 함께 404로 바꿉니다.

    res.json(toOrderView(order));
  });

  return router;
};
