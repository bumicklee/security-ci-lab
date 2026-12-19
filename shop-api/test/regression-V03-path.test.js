// test/regression-V03-path.test.js: 07-05 회귀 테스트입니다. V03(CWE-22)이 다시 들어오지 않게 막습니다.
// 영수증 이름에 경로 구분자가 들어 있으면 파일을 찾기 전에 400으로 거부해야 합니다.
const request = require('supertest');
const { makeApp } = require('./helpers');

describe('V03 CWE-22 영수증 이름은 정해진 모양만 받는다', () => {
  test('정상 이름(receipt-1001.txt)은 내려받는다', async () => {
    const app = makeApp();
    const res = await request(app).get('/api/receipts/receipt-1001.txt');
    expect(res.status).toBe(200);
    expect(res.text).toContain('1001');
  });

  test('이름에 경로 구분자(/)가 들어 있으면 400으로 거부한다', async () => {
    const app = makeApp();
    // %2F는 슬래시입니다. 라우터가 풀어서 file 값이 sub/receipt-1001.txt가 됩니다.
    const res = await request(app).get('/api/receipts/sub%2Freceipt-1001.txt');
    expect(res.status).toBe(400);
  });

  test('정해진 모양이 아닌 이름은 400으로 거부한다', async () => {
    const app = makeApp();
    const res = await request(app).get('/api/receipts/notes.md');
    expect(res.status).toBe(400);
  });
});
