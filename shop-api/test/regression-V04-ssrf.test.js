// test/regression-V04-ssrf.test.js: 07-05 회귀 테스트입니다. V04(CWE-918)가 다시 들어오지 않게 막습니다.
// 내부 주소(루프백, 링크 로컬)를 가리키는 URL은 요청을 보내기 전에 400으로 거부해야 합니다.
// 실제 네트워크 요청이 나가지 않도록 fetch를 가짜로 바꿔 두고, 불리지 않았는지 함께 확인합니다.
const request = require('supertest');
const { makeApp } = require('./helpers');

describe('V04 CWE-918 이미지 URL은 공개 주소만 받는다', () => {
  let fetchSpy;

  beforeEach(() => {
    fetchSpy = jest
      .spyOn(globalThis, 'fetch')
      .mockResolvedValue(new Response('fake', { headers: { 'content-type': 'image/png' } }));
  });

  afterEach(() => {
    fetchSpy.mockRestore();
  });

  test.each([
    ['루프백 주소', 'http://127.0.0.1/'],
    ['링크 로컬 주소', 'http://169.254.169.254/'],
    ['사설 주소', 'http://10.0.0.5/'],
    ['http(s)가 아닌 주소', 'file:///etc/hostname'],
  ])('%s는 400으로 거부하고 요청을 보내지 않는다', async (_label, url) => {
    const app = makeApp();
    const res = await request(app).post('/api/images/fetch').send({ url });

    expect(res.status).toBe(400);
    expect(fetchSpy).not.toHaveBeenCalled();
  });
});
