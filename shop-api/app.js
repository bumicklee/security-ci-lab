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
  // V13: CSP, X-Content-Type-Options 같은 보안 헤더를 하나도 보내지 않습니다.
  // X-Powered-By 헤더도 그대로 둡니다(fixes/V13.patch에서 고침).


  // ----- V16 구역: CORS -----
  // V16: 요청한 출처를 그대로 반사하면서 자격 증명까지 허용합니다(fixes/V16.patch에서 고침).
  app.use(cors({ origin: true, credentials: true }));


  app.use(express.json());
  app.use(cookieParser());


  // ----- V24 구역: 입력 검사 -----
  // V24: 요청 형식을 검사하지 않습니다. 잘못된 입력이 라우터 안에서 500이 됩니다(fixes/V24.patch에서 고침).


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
  // V18: 디버그용 설정 조회 경로를 운영 환경에서도 등록합니다(fixes/V18.patch에서 고침).
  app.use('/api/debug', debugRouter(deps));


  app.use((req, res) => res.status(404).json({ error: 'not found' }));


  // ----- V15 구역: 오류 처리 -----
  // V15: 오류 메시지와 스택 트레이스를 응답 본문에 그대로 담습니다(fixes/V15.patch에서 고침).
  // eslint-disable-next-line no-unused-vars
  app.use((err, req, res, next) => {
    res.status(err.status || err.statusCode || 500).json({ error: err.message, stack: err.stack });
  });

  return app;
}

module.exports = { createApp };
