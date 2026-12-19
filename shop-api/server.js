// server.js: shop-api 서버를 띄웁니다. 01-08에서 make up이 컨테이너 안에서 이 파일을 실행합니다.
// 컨테이너 밖에서 직접 띄울 때도 기본값은 127.0.0.1입니다. 다른 주소로 열지 않습니다.
const { createApp } = require('./app');
const { loadConfig } = require('./config');

const config = loadConfig();
const app = createApp({ config });

app.listen(config.port, config.host, () => {
  console.log(`shop-api listening on http://${config.host}:${config.port} (${config.env})`);
});
