// error-stack-in-response.js: 규칙 테스트 대상입니다(02-04). 실제 앱 코드가 아닙니다.
// 위쪽은 shop-api/app.js V15 구역의 취약한 모양, 아래쪽은 fixes/V15.patch 뒤의 모양입니다.

function register(app) {
  // eslint-disable-next-line no-unused-vars
  app.use((err, req, res, next) => {
    // ruleid: error-stack-in-response
    res.status(err.status || 500).json({ error: err.message, stack: err.stack });
  });
}

function sendPlain(err, res) {
  // ruleid: error-stack-in-response
  res.send(err.stack);
}

function registerFixed(app) {
  // eslint-disable-next-line no-unused-vars
  app.use((err, req, res, next) => {
    const status = err.status || err.statusCode || 500;
    if (status >= 500) console.error(err);
    let message = 'internal error';
    if (status < 500) message = err.expose ? err.message : 'bad request';
    // ok: error-stack-in-response
    res.status(status).json({ error: message });
  });
}

function logOnly(err, logger) {
  // ok: error-stack-in-response
  logger.error(err.stack);
}

module.exports = { register, sendPlain, registerFixed, logOnly };
