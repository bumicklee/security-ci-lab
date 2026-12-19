// test/V14-cookie.test.js: 07-04 세션 쿠키 속성 시험입니다.
// ZAP의 Secure 규칙(10011)은 HTTPS 요청만 보므로 HTTP 랩에서는 이 테스트가 Secure를 맡습니다(13절 결정 10).
// 운영 설정(env=production)으로 앱을 만들어 확인합니다. 개발 설정으로 시험하면 Secure가 없는 것이 정상으로 보입니다.
const request = require('supertest');
const { makeApp, seedPassword } = require('./helpers');

function sessionCookie(res) {
  const cookies = res.headers['set-cookie'] || [];
  return cookies.find((c) => c.startsWith('session='));
}

describe('V14 CWE-1004 ASVS 3.3.1·3.3.2·3.3.4 세션 쿠키 속성', () => {
  test('운영 설정의 session 쿠키에 HttpOnly, SameSite, Secure가 모두 있다', async () => {
    const app = makeApp({ env: 'production' });
    const res = await request(app)
      .post('/api/auth/login')
      .send({ email: 'alice@example.com', password: seedPassword('alice@example.com') });

    expect(res.status).toBe(200);
    const cookie = sessionCookie(res);
    expect(cookie).toBeDefined();
    expect(cookie).toMatch(/;\s*HttpOnly/i);
    expect(cookie).toMatch(/;\s*SameSite=(Lax|Strict)/i);
    expect(cookie).toMatch(/;\s*Secure/i);
  });

  test('개발 설정에서도 HttpOnly와 SameSite는 빠지지 않는다', async () => {
    const app = makeApp({ env: 'development' });
    const res = await request(app)
      .post('/api/auth/login')
      .send({ email: 'bob@example.com', password: seedPassword('bob@example.com') });

    const cookie = sessionCookie(res);
    expect(cookie).toMatch(/;\s*HttpOnly/i);
    expect(cookie).toMatch(/;\s*SameSite=(Lax|Strict)/i);
  });
});
