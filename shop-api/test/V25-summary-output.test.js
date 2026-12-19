// test/V25-summary-output.test.js: 11-09 랩의 방어 테스트입니다. 모델 출력이 HTML로 나갈 때 이스케이프되는지 봅니다.
// 진짜 모델 대신 정해진 글자를 돌려주는 가짜 클라이언트를 씁니다. 그래서 결과가 매번 같습니다.
// V25는 11부 전용이라 LAB_AI=1일 때만 돕니다(make ai-test-v25). 수정 전에는 실패하고 fixes/V25.patch 뒤에는 통과합니다.
const request = require('supertest');
const { createApp } = require('../app');
const { loadConfig } = require('../config');
const { openDb } = require('../db');

const run = process.env.LAB_AI === '1' ? describe : describe.skip;

function makeAiApp(fakeOutput) {
  const config = { ...loadConfig(), dbFile: ':memory:' };
  const llmClient = { model: 'fake', summarize: async () => fakeOutput };
  return createApp({ config, db: openDb(':memory:'), labAi: true, llmClient });
}

run('V25 CWE-79 모델 출력은 이스케이프해서 HTML에 넣는다', () => {
  test('모델이 꺾쇠가 든 글자를 돌려줘도 태그가 아니라 글자로 나온다', async () => {
    const app = makeAiApp('<em>한정</em> 할인 상품입니다.');
    const res = await request(app).post('/api/summary').send({ text: '한정 할인 상품 설명 초안' });

    expect(res.status).toBe(200);
    expect(res.text).not.toContain('<em>');
    expect(res.text).toContain('&lt;em&gt;한정&lt;/em&gt;');
  });

  test('너무 긴 입력은 모델에 보내기 전에 400으로 거절한다', async () => {
    const app = makeAiApp('쓰이지 않음');
    const res = await request(app).post('/api/summary').send({ text: 'a'.repeat(2001) });

    expect(res.status).toBe(400);
  });
});
