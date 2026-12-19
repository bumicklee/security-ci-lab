// debug-route-in-production.js: 규칙 테스트 대상입니다(02-04). 실제 앱 코드가 아닙니다.
const express = require('express');

function build(config, debugRouter) {
  const app = express();

  // ruleid: debug-route-in-production
  app.use('/api/debug', debugRouter());

  if (config.env !== 'production') {
    // ok: debug-route-in-production
    app.use('/api/debug', debugRouter());
  }

  if (process.env.NODE_ENV === 'development') {
    // ok: debug-route-in-production
    app.get('/debug/ping', (req, res) => res.send('pong'));
  }

  // ok: debug-route-in-production
  app.use('/api/products', express.Router());

  return app;
}

module.exports = { build };
