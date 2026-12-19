// test/regression-V01-sql.test.js: 07-05 회귀 테스트입니다. V01(CWE-89)이 다시 들어오지 않게 막습니다.
// 따옴표가 든 평범한 상품 이름으로 찾습니다. 검색어는 SQL이 아니라 글자 그대로 다뤄져야 합니다.
// fixes/V01.patch를 되돌리면 이 테스트만 실패해야 합니다.
const request = require('supertest');
const { makeApp } = require('./helpers');

describe('V01 CWE-89 검색어는 글자 그대로 다룬다', () => {
  test("따옴표가 든 이름(Kid's)으로 찾아도 500이 아니고 해당 상품이 나온다", async () => {
    const app = makeApp();
    const res = await request(app).get('/api/products').query({ q: "Kid's" });

    expect(res.status).toBe(200);
    expect(res.body.items.map((p) => p.name)).toEqual(["Kid's Tumbler"]);
  });

  test('따옴표 하나만 있는 검색어도 500 없이 처리한다', async () => {
    const app = makeApp();
    const res = await request(app).get('/api/products').query({ q: "'" });

    expect(res.status).toBe(200);
    expect(res.body.items.every((p) => p.name.includes("'"))).toBe(true);
  });
});
