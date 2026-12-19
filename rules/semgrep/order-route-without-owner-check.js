// order-route-without-owner-check.js: 규칙 테스트 대상입니다(02-04). 실제 앱 코드가 아닙니다.
const express = require('express');

module.exports = function ordersRouter({ db, requireAuth }) {
  const router = express.Router();

  router.get('/bad/:id', requireAuth, (req, res) => {
    // ruleid: order-route-without-owner-check
    const order = db.prepare('SELECT * FROM orders WHERE id = ?').get(req.params.id);
    res.json(order);
  });

  router.get('/good-if/:id', requireAuth, (req, res) => {
    // ok: order-route-without-owner-check
    const order = db.prepare('SELECT * FROM orders WHERE id = ?').get(req.params.id);
    if (!order || order.user_id !== req.user.id) {
      return res.status(404).json({ error: 'not found' });
    }
    return res.json(order);
  });

  router.get('/good-sql/:id', requireAuth, (req, res) => {
    // ok: order-route-without-owner-check
    const order = db.prepare('SELECT * FROM orders WHERE id = ? AND user_id = ?').get(req.params.id, req.user.id);
    res.json(order || {});
  });

  return router;
};
