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

    // V12 고침: 주문의 주인이거나 관리자일 때만 보여 줍니다.
    // 없는 주문과 남의 주문을 똑같이 404로 답해 주문 번호가 있는지 드러내지 않습니다.
    if (!order || (order.user_id !== req.user.id && req.user.role !== 'admin')) {
      return res.status(404).json({ error: 'not found' });
    }
    res.json(toOrderView(order));
  });

  return router;
};
