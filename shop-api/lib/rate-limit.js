// lib/rate-limit.js: 로그인 실패 횟수를 세어 너무 많으면 잠시 막는 미들웨어입니다. V17 수정 패치가 더합니다.
// 07-04 test/V17-rate-limit.test.js가 이 동작을 확인합니다.
// 기록은 프로세스 메모리에만 둡니다. 서버가 여러 대면 Redis 같은 공용 저장소가 필요합니다.

function createLoginLimiter({ maxFailures = 5, windowMs = 15 * 60 * 1000, now = Date.now } = {}) {
  const failures = new Map();

  function keyOf(req) {
    const email = String((req.body && req.body.email) || '').toLowerCase();
    return `${req.ip}|${email}`;
  }

  function current(key) {
    const entry = failures.get(key);
    if (entry && now() - entry.first > windowMs) {
      failures.delete(key);
      return undefined;
    }
    return entry;
  }

  return function loginLimiter(req, res, next) {
    const key = keyOf(req);
    const entry = current(key);
    if (entry && entry.count >= maxFailures) {
      const waitSeconds = Math.ceil((entry.first + windowMs - now()) / 1000);
      res.set('Retry-After', String(Math.max(waitSeconds, 1)));
      return res.status(429).json({ error: 'too many login attempts' });
    }

    // 응답을 보내기 직전에 결과를 기록합니다. 401이면 실패를 세고, 200이면 기록을 지웁니다.
    const sendJson = res.json.bind(res);
    res.json = (body) => {
      if (res.statusCode === 401) {
        const next = current(key) || { count: 0, first: now() };
        next.count += 1;
        failures.set(key, next);
      } else if (res.statusCode === 200) {
        failures.delete(key);
      }
      return sendJson(body);
    };
    return next();
  };
}

module.exports = { createLoginLimiter };
