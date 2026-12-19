// test/V17-rate-limit.test.js: 07-04 로그인 횟수 제한 시험입니다.
// 같은 계정에 비밀번호를 다섯 번 틀리면 그 뒤에는 맞는 비밀번호도 잠시 거부해야 합니다.
// 시간에 기대지 않도록 시도 횟수만으로 확인합니다. 테스트마다 새 앱을 만들어 기록을 나누지 않습니다.
const request = require('supertest');
const { makeApp, seedPassword } = require('./helpers');

const WRONG = 'FAKE-wrong-Passw0rd!';

async function failLogin(app, email, times) {
  for (let i = 0; i < times; i += 1) {
    await request(app).post('/api/auth/login').send({ email, password: WRONG });
  }
}

describe('V17 CWE-307 ASVS 6.3.1 로그인 시도 횟수 제한', () => {
  test('다섯 번 틀린 뒤에는 맞는 비밀번호도 429로 거부한다', async () => {
    const app = makeApp();
    await failLogin(app, 'alice@example.com', 5);

    const res = await request(app)
      .post('/api/auth/login')
      .send({ email: 'alice@example.com', password: seedPassword('alice@example.com') });
    expect(res.status).toBe(429);
    expect(res.body).not.toHaveProperty('token');
  });

  test('다른 계정은 영향을 받지 않는다', async () => {
    const app = makeApp();
    await failLogin(app, 'alice@example.com', 5);

    const res = await request(app)
      .post('/api/auth/login')
      .send({ email: 'bob@example.com', password: seedPassword('bob@example.com') });
    expect(res.status).toBe(200);
  });

  test('네 번까지 틀린 것은 막지 않는다', async () => {
    const app = makeApp();
    await failLogin(app, 'alice@example.com', 4);

    const res = await request(app)
      .post('/api/auth/login')
      .send({ email: 'alice@example.com', password: seedPassword('alice@example.com') });
    expect(res.status).toBe(200);
  });
});
