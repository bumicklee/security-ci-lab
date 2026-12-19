// test/V12-idor.test.js: 07-03 권한 시험입니다. 사용자 둘(alice, bob)로 주문 조회 권한을 확인합니다.
// ASVS 8.2.2: 데이터별 접근을 허용된 사용자로만 제한합니다.
// 수정 전(V12)에는 「다른 사용자」 테스트가 실패하고, fixes/V12.patch를 적용하면 통과합니다.
const request = require('supertest');
const { makeApp, loginAs } = require('./helpers');

// 권한 시험 표: 누가 × 주문 1001(alice의 주문)을 조회하면 무엇을 받아야 하나
// 다른 사용자에게는 403 대신 404를 줍니다. 주문 번호가 있는지 없는지 드러내지 않으려는 것입니다.
describe('V12 CWE-639 ASVS 8.2.2 주문 조회 권한', () => {
  let app;
  let aliceToken;
  let bobToken;
  let adminToken;

  beforeAll(async () => {
    app = makeApp();
    aliceToken = await loginAs(app, 'alice@example.com');
    bobToken = await loginAs(app, 'bob@example.com');
    adminToken = await loginAs(app, 'admin@example.com');
  });

  test('본인(alice)은 자기 주문 1001을 본다', async () => {
    const res = await request(app).get('/api/orders/1001').set('Authorization', `Bearer ${aliceToken}`);
    expect(res.status).toBe(200);
    expect(res.body.id).toBe(1001);
  });

  test('다른 사용자(bob)는 alice의 주문 1001을 볼 수 없다', async () => {
    const res = await request(app).get('/api/orders/1001').set('Authorization', `Bearer ${bobToken}`);
    expect(res.status).toBe(404);
    expect(res.body).not.toHaveProperty('total');
  });

  test('다른 사용자(alice)는 bob의 주문 2001을 볼 수 없다', async () => {
    const res = await request(app).get('/api/orders/2001').set('Authorization', `Bearer ${aliceToken}`);
    expect(res.status).toBe(404);
  });

  test('관리자는 업무 규칙에 따라 모든 주문을 본다', async () => {
    const res = await request(app).get('/api/orders/1001').set('Authorization', `Bearer ${adminToken}`);
    expect(res.status).toBe(200);
  });

  test('로그인하지 않으면 401을 받는다', async () => {
    const res = await request(app).get('/api/orders/1001');
    expect(res.status).toBe(401);
  });
});
