// lib/auth.js: 비밀번호 해시, JWT 발급과 검증, 로그인 확인 미들웨어입니다.
// 02-02·02-06에서 V10을, 02-04에서 우리 Semgrep 규칙으로 V11을 찾습니다.
// 07-03 권한 테스트는 여기의 requireAuth를 거쳐 들어옵니다.
const crypto = require('crypto');
const jwt = require('jsonwebtoken');

// ---------------------------------------------------------------------------
// 비밀번호 해시
// ---------------------------------------------------------------------------

// V10: 비밀번호를 솔트 없는 MD5로 저장합니다(fixes/V10.patch에서 고침).
function hashPassword(password) {
  return crypto.createHash('md5').update(String(password)).digest('hex');
}

function verifyPassword(password, stored) {
  const actual = Buffer.from(hashPassword(password));
  const expected = Buffer.from(String(stored));
  return actual.length === expected.length && crypto.timingSafeEqual(actual, expected);
}

// ---------------------------------------------------------------------------
// JWT 발급
// ---------------------------------------------------------------------------

function signToken(user, config) {
  return jwt.sign({ sub: user.id, email: user.email, role: user.role }, config.jwtSecret, {
    algorithm: 'HS256',
    expiresIn: '1h',
  });
}

// ---------------------------------------------------------------------------
// JWT 검증
// ---------------------------------------------------------------------------

function verifyToken(token, config) {
  // V11: 허용할 서명 방식(algorithms)을 고정하지 않았습니다(fixes/V11.patch에서 고침).
  return jwt.verify(token, config.jwtSecret);
}

// ---------------------------------------------------------------------------
// 미들웨어
// ---------------------------------------------------------------------------

// Authorization: Bearer 토큰을 먼저 보고, 없으면 session 쿠키를 봅니다.
function readToken(req) {
  const header = req.get('authorization') || '';
  if (header.startsWith('Bearer ')) return header.slice('Bearer '.length);
  return req.cookies && req.cookies.session;
}

function requireAuth(config) {
  return (req, res, next) => {
    const token = readToken(req);
    if (!token) return res.status(401).json({ error: 'login required' });
    try {
      const claims = verifyToken(token, config);
      req.user = { id: claims.sub, email: claims.email, role: claims.role };
      return next();
    } catch {
      return res.status(401).json({ error: 'invalid token' });
    }
  };
}

function requireAdmin(req, res, next) {
  if (!req.user || req.user.role !== 'admin') return res.status(403).json({ error: 'admin only' });
  return next();
}

module.exports = { hashPassword, verifyPassword, signToken, verifyToken, requireAuth, requireAdmin };
