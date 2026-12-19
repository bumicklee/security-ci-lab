// fuzz/llm-response.fuzz.js: 12-03 퍼징 랩의 첫 퍼즈 대상입니다. lib/llm-client.js의 parseChatResponse를 시험합니다.
// 약속: 어떤 바이트가 들어와도 parseChatResponse는 결과 글자를 돌려주거나 LlmResponseError만 던진다.
// 다른 예외(TypeError 등)가 나오면 Jazzer.js가 충돌로 기록합니다. 실행: make fuzz (FUZZ_SECONDS로 시간 조절)
const { parseChatResponse, LlmResponseError, MAX_OUTPUT_CHARS } = require('../lib/llm-client');

module.exports.fuzz = function fuzz(data) {
  let body;
  try {
    body = JSON.parse(data.toString('utf8'));
  } catch {
    return; // JSON이 아니면 이 대상의 관심 밖입니다. 서버는 JSON 해석 단계에서 따로 거릅니다.
  }
  try {
    const text = parseChatResponse(body);
    if (typeof text !== 'string' || text.length === 0 || text.length > MAX_OUTPUT_CHARS) {
      throw new Error('약속 위반: 결과 글자의 길이나 타입이 약속과 다릅니다');
    }
  } catch (err) {
    if (err instanceof LlmResponseError) return;
    throw err;
  }
};
