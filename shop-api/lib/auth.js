// lib/auth.js: 비밀번호 해시, JWT 발급과 검증, 로그인 확인 미들웨어입니다.
// 02-02·02-06에서 V10을, 02-04에서 우리 Semgrep 규칙으로 V11을 찾습니다.
// 07-03 권한 테스트는 여기의 requireAuth를 거쳐 들어옵니다.
const crypto = require('crypto');
const jwt = require('jsonwebtoken');

// ---------------------------------------------------------------------------
// 비밀번호 해시
// ---------------------------------------------------------------------------

// V10 고침: 사용자마다 다른 솔트를 붙인 scrypt로 저장합니다. 형식은 scrypt$솔트$해시입니다.
function hashPassword(password) {
  const salt = crypto.randomBytes(16);
  const hash = crypto.scryptSync(String(password), salt, 64);
  return `scrypt$${salt.toString('hex')}$${hash.toString('hex')}`;
}

function verifyPassword(password, stored) {
  const [scheme, saltHex, hashHex] = String(stored).split('$');
  if (scheme !== 'scrypt' || !saltHex || !hashHex) return false;
  const expected = Buffer.from(hashHex, 'hex');
  const actual = crypto.scryptSync(String(password), Buffer.from(saltHex, 'hex'), expected.length);
  return crypto.timingSafeEqual(actual, expected);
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
  // V11 고침: 발급할 때 쓴 HS256만 받습니다.
  return jwt.verify(token, config.jwtSecret, { algorithms: ['HS256'] });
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
