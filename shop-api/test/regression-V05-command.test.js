// test/regression-V05-command.test.js: 07-05 회귀 테스트입니다. V05(CWE-78)가 다시 들어오지 않게 막습니다.
// 썸네일 이름은 영문 소문자, 숫자, 하이픈과 정해진 확장자만 받아야 합니다.
// 수정 전 코드가 실제로 셸 명령을 돌리지 않도록 child_process를 가짜로 바꿔 둡니다.
jest.mock('child_process', () => ({
  exec: jest.fn((cmd, cb) => cb(null, '', '')),
  execFile: jest.fn((file, args, opts, cb) => (cb || opts)(null, '', '')),
}));

const request = require('supertest');
const { makeApp, loginAs } = require('./helpers');

describe('V05 CWE-78 썸네일 이름은 정해진 모양만 받는다', () => {
  let app;
  let adminToken;

  beforeAll(async () => {
    app = makeApp();
    adminToken = await loginAs(app, 'admin@example.com');
  });

  test('정상 이름(summer-sale.png)은 등록된다', async () => {
    const res = await request(app)
      .post('/api/admin/products')
      .set('Authorization', `Bearer ${adminToken}`)
      .send({ name: 'Desk Lamp', price: 30000, thumbnail: 'summer-sale.png' });
    expect(res.status).toBe(201);
  });

  test.each([
    ['빈칸이 든 이름', 'summer sale.png'],
    ['경로 구분자가 든 이름', 'img/summer.png'],
    ['허용하지 않는 확장자', 'summer.txt'],
  ])('%s은 400으로 거부한다', async (_label, thumbnail) => {
    const res = await request(app)
      .post('/api/admin/products')
      .set('Authorization', `Bearer ${adminToken}`)
      .send({ name: 'Desk Lamp', price: 30000, thumbnail });
    expect(res.status).toBe(400);
  });
});
