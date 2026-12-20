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

  // V24 고침: 형식 검사는 lib/validate.js가 먼저 합니다. 여기서는 중복 가입을 409로 답하고,
  // 스펙대로 201과 {id, email}을 돌려줍니다.
  function register(req, res) {
    const email = String(req.body.email).toLowerCase();
    const exists = db.prepare('SELECT 1 FROM users WHERE email = ?').get(email);
    if (exists) return res.status(409).json({ error: 'email already registered' });
    const info = db
      .prepare('INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)')
      .run(email, hashPassword(req.body.password), 'user');
    return res.status(201).json({ id: Number(info.lastInsertRowid), email });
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

    // V14 고침: 스크립트가 읽지 못하게(HttpOnly), 다른 사이트 요청에 덜 실리게(SameSite) 합니다.
    // Secure는 운영 설정에서 켭니다. HTTP 랩에서 ZAP이 보지 못하는 부분은 07-04 테스트가 맡습니다.
    res.cookie('session', token, {
      httpOnly: true,
      sameSite: 'lax',
      secure: config.env === 'production',
      maxAge: 60 * 60 * 1000,
    });

    return res.json({ token });
  }

  // -------------------------------------------------------------------------
  // 경로 등록
  // -------------------------------------------------------------------------

  router.post('/register', register);

  // V17 고침: 같은 IP와 계정에서 5번 실패하면 15분 동안 429로 막습니다.
  const { createLoginLimiter } = require('../lib/rate-limit');
  const loginLimiter = createLoginLimiter({ maxFailures: 5, windowMs: 15 * 60 * 1000 });
  router.post('/login', loginLimiter, login);

  return router;
};
