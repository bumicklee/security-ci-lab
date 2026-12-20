// app.js: Express 앱을 만들어 돌려줍니다. 서버를 띄우는 일은 server.js가 합니다.
// 테스트(7부)는 createApp으로 앱 객체만 만들어 supertest로 요청합니다.
// 앱 전체에 걸린 취약점 V13·V15·V16·V18·V24가 이 파일에 있습니다. 구역마다 따로 고칩니다.
const path = require('path');
const express = require('express');
const cors = require('cors');
const cookieParser = require('cookie-parser');

const { loadConfig } = require('./config');
const { openDb } = require('./db');

const authRouter = require('./routes/auth');
const productsRouter = require('./routes/products');
const searchRouter = require('./routes/search');
const receiptsRouter = require('./routes/receipts');
const imagesRouter = require('./routes/images');
const adminRouter = require('./routes/admin');
const ordersRouter = require('./routes/orders');
const debugRouter = require('./routes/debug');
const summaryRouter = require('./routes/summary');

function createApp(options = {}) {
  const config = options.config || loadConfig();
  const db = options.db || openDb(config.dbFile);
  const deps = { db, config };

  const app = express();
  app.set('views', path.join(__dirname, 'views'));
  app.set('view engine', 'ejs');


  // ----- V13 구역: 보안 헤더 -----
  // V13 고침: 보안 헤더를 모든 응답에 붙이고, 프레임워크 이름을 알리는 헤더를 끕니다.
  app.disable('x-powered-by');
  app.use(require('./lib/security-headers')(config));


  // ----- V16 구역: CORS -----
  // V16: 요청한 출처를 그대로 반사하면서 자격 증명까지 허용합니다(fixes/V16.patch에서 고침).
  // V16 고침: 허용 목록에 있는 출처에만 자격 증명이 실린 요청을 허용합니다.
  app.use(cors({ origin: config.allowedOrigins, credentials: true }));


  app.use(express.json());
  app.use(cookieParser());


  // ----- V24 구역: 입력 검사 -----
  // V24 고침: openapi.yaml에 적은 형식인지 라우터보다 먼저 확인하고, 아니면 400을 줍니다.
  app.use(require('./lib/validate').validateRequests);


  app.get('/health', (req, res) => res.json({ status: 'ok' }));
  app.use('/api/auth', authRouter(deps));
  app.use('/api/products', productsRouter(deps));
  app.use('/search', searchRouter(deps));
  app.use('/api/receipts', receiptsRouter(deps));
  app.use('/api/images', imagesRouter(deps));
  app.use('/api/admin', adminRouter(deps));
  app.use('/api/orders', ordersRouter(deps));
  // 11-09 랩 전용: LAB_AI=1일 때만 요약 경로를 켭니다(V25는 routes/summary.js에 있습니다).
  if (options.labAi || process.env.LAB_AI === '1') app.use('/api/summary', summaryRouter({ ...deps, llm: options.llmClient }));


  // ----- V18 구역: 디버그 경로 -----
  // V18 고침: 디버그 경로는 개발 환경에서만 등록합니다. 운영 빌드에는 없습니다.
  if (config.env === 'development') {
    app.use('/api/debug', debugRouter(deps));
  }


  app.use((req, res) => res.status(404).json({ error: 'not found' }));


  // ----- V15 구역: 오류 처리 -----
  // V15 고침: 자세한 오류는 서버 로그에만 남깁니다. 응답에는 스택 트레이스를 넣지 않습니다.
  // 4xx 가운데 밖에 보여도 되는 문구(expose)만 그대로 주고, 나머지는 정해진 문구로 바꿉니다.
  // eslint-disable-next-line no-unused-vars
  app.use((err, req, res, next) => {
    const status = err.status || err.statusCode || 500;
    if (status >= 500) console.error(err);
    let message = 'internal error';
    if (status < 500) message = err.expose ? err.message : 'bad request';
    res.status(status).json({ error: message });
  });

  return app;
}

module.exports = { createApp };
