// test/V15-error.test.js: 07-04 오류 응답 시험입니다.
// 형식이 깨진 JSON 본문을 보내 일부러 오류를 냅니다. 응답 본문에 스택 트레이스가 없어야 합니다.
const request = require('supertest');
const { makeApp } = require('./helpers');

describe('V15 CWE-209 ASVS 16.5.1 오류 응답에 내부 정보가 없다', () => {
  test('깨진 JSON 본문에는 400과 짧은 오류 문구만 돌려준다', async () => {
    const app = makeApp({ env: 'production' });
    const res = await request(app)
      .post('/api/auth/login')
      .set('Content-Type', 'application/json')
      .send('{"email": "alice@example.com"');

    expect(res.status).toBe(400);
    expect(res.body).not.toHaveProperty('stack');
    expect(res.text).not.toMatch(/\n\s+at\s/);
    expect(res.text).not.toMatch(/node_modules/);
  });
});
