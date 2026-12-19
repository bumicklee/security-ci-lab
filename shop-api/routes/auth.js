// routes/auth.js: 회원 가입과 로그인입니다.
// 06-04(ZAP 쿠키 경고)와 07-04(쿠키 속성·횟수 제한 테스트)에서 V14·V17을 봅니다.
// 07-02 Schemathesis는 가입 응답이 openapi.yaml과 다른 점(V24)을 찾습니다.
const express = require('express');
const { hashPassword, verifyPassword, signToken } = require('../lib/auth');

module.exports = function authRouter({ db, config }) {
  const router = express.Router();

  // -------------------------------------------------------------------------
  // 회원 가입
  // -------------------------------------------------------------------------

  // V24: 입력을 검사하지 않아 email이 없으면 500이 납니다.
  // 스펙은 201과 {id, email}인데 코드는 200과 {ok, id}를 돌려줍니다(fixes/V24.patch에서 고침).
  function register(req, res) {
    const { email, password } = req.body || {};
    const info = db
      .prepare('INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)')
      .run(email.toLowerCase(), hashPassword(password), 'user');
    res.json({ ok: true, id: Number(info.lastInsertRowid) });
  }

  // -------------------------------------------------------------------------
  // 로그인
  // -------------------------------------------------------------------------

  function login(req, res) {
    const { email, password } = req.body || {};
    const user = db.prepare('SELECT * FROM users WHERE email = ?').get(String(email).toLowerCase());
    if (!user || !verifyPassword(password, user.password_hash)) {
      return res.status(401).json({ error: 'invalid email or password' });
    }

    const token = signToken(user, config);

    // V14: 세션 쿠키에 HttpOnly, SameSite, Secure를 주지 않습니다(fixes/V14.patch에서 고침).
    res.cookie('session', token);

    return res.json({ token });
  }

  // -------------------------------------------------------------------------
  // 경로 등록
  // -------------------------------------------------------------------------

  router.post('/register', register);

  // V17: 로그인 시도 횟수를 제한하지 않습니다(fixes/V17.patch에서 고침).
  router.post('/login', login);

  return router;
};
