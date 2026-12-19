// test/regression-V02-xss.test.js: 07-05 회귀 테스트입니다. V02(CWE-79)가 다시 들어오지 않게 막습니다.
// 평범한 강조 태그를 검색어로 보냅니다. 화면에는 태그가 아니라 이스케이프된 글자로 나와야 합니다.
const request = require('supertest');
const { makeApp } = require('./helpers');

describe('V02 CWE-79 검색어는 이스케이프해서 출력한다', () => {
  test('검색어 속 꺾쇠는 &lt; &gt; 로 바뀌어 나온다', async () => {
    const app = makeApp();
    const res = await request(app).get('/search').query({ q: '<em>sale</em>' });

    expect(res.status).toBe(200);
    expect(res.text).not.toContain('<em>sale</em>');
    expect(res.text).toContain('&lt;em&gt;sale&lt;/em&gt;');
  });
});
