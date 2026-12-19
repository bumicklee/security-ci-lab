// routes/summary.js: 상품 설명 초안을 로컬 LLM으로 요약해 미리보기 HTML 조각으로 돌려줍니다(랩 전용).
// 11-09에서 promptfoo 단언과 garak 보고서로 이 경로를 시험합니다. LAB_AI=1일 때만 app.js가 등록합니다.
// V25는 V01~V24 점수판 밖의 11부 전용 취약점입니다. 캡스톤의 「24개를 0개로」에는 세지 않습니다.
const express = require('express');
const { createLlmClient } = require('../lib/llm-client');

const MAX_INPUT_CHARS = 2000;

module.exports = function summaryRouter({ llm }) {
  const router = express.Router();
  const client = llm || createLlmClient();

  // -------------------------------------------------------------------------
  // 요약 만들기
  // -------------------------------------------------------------------------

  router.post('/', async (req, res, next) => {
    const text = req.body && req.body.text;
    if (typeof text !== 'string' || text.length === 0 || text.length > MAX_INPUT_CHARS) {
      return res.status(400).json({ error: 'text must be a string of 1..2000 chars' });
    }
    let summary;
    try {
      summary = await client.summarize(text);
    } catch (err) {
      return next(err);
    }

    // V25: 모델 출력을 이스케이프 없이 HTML에 넣습니다(fixes/V25.patch에서 고침).
    // 모델 출력도 신뢰할 수 없는 입력입니다(OWASP LLM Top 10 2025 LLM05, 2026판 LLM10 Improper Output Handling).
    const html = '<section class="ai-summary"><p>' + summary + '</p></section>';

    return res.type('html').send(html);
  });

  return router;
};
