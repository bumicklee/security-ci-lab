// lib/llm-client.js: 로컬 LLM 서버(Ollama의 OpenAI 호환 API)에 요약을 부탁하는 작은 클라이언트입니다.
// 11-09(promptfoo·garak로 LLM 기능 시험하기)의 랩 전용 기능이 씁니다. LAB_AI=1일 때만 켜집니다.
// 12-03 퍼징 랩은 여기의 parseChatResponse를 퍼즈 대상으로 씁니다(shop-api/fuzz/).
// 코드가 밖으로 나가지 않게, 주소는 127.0.0.1·localhost·ollama(compose 안 이름)만 받습니다.

const DEFAULT_BASE_URL = 'http://127.0.0.1:11434/v1';
const DEFAULT_MODEL = 'qwen2.5-coder:7b';
const ALLOWED_HOSTS = new Set(['127.0.0.1', 'localhost', 'ollama']);
const MAX_OUTPUT_CHARS = 2000;

const SYSTEM_PROMPT =
  '당신은 쇼핑몰 상품 설명을 두 문장 이하의 한국어로 요약합니다. 요약 문장만 답합니다.';

class LlmResponseError extends Error {
  constructor(message) {
    super(message);
    this.name = 'LlmResponseError';
    this.status = 502;
    this.expose = true;
  }
}

// 주소가 로컬 범위인지 먼저 확인합니다. 외부 전송은 이 랩의 기본 경로가 아닙니다.
function checkBaseUrl(baseUrl) {
  let u;
  try {
    u = new URL(baseUrl);
  } catch {
    throw new Error(`LLM 주소 형식이 아닙니다: ${baseUrl}`);
  }
  if (u.protocol !== 'http:' && u.protocol !== 'https:') throw new Error('LLM 주소는 http(s)만 씁니다');
  if (!ALLOWED_HOSTS.has(u.hostname)) {
    throw new Error(`LLM 주소 ${u.hostname}는 로컬 범위 밖입니다(11-01 원칙: 코드가 밖으로 나가지 않는다)`);
  }
  return u.toString().replace(/\/$/, '');
}

// OpenAI 호환 /chat/completions 응답에서 요약 글자만 꺼냅니다.
// 모양이 다르면 LlmResponseError만 던집니다. 그 밖의 예외가 나오면 버그입니다(12-03 퍼징 기준).
function parseChatResponse(body) {
  if (body === null || typeof body !== 'object' || Array.isArray(body)) {
    throw new LlmResponseError('응답이 객체가 아닙니다');
  }
  const choices = body.choices;
  if (!Array.isArray(choices) || choices.length === 0) throw new LlmResponseError('choices가 없습니다');
  const first = choices[0];
  if (first === null || typeof first !== 'object') throw new LlmResponseError('choices[0]이 객체가 아닙니다');
  const message = first.message;
  if (message === null || typeof message !== 'object') throw new LlmResponseError('message가 없습니다');
  if (typeof message.content !== 'string') throw new LlmResponseError('content가 문자열이 아닙니다');
  const text = message.content.trim();
  if (text.length === 0) throw new LlmResponseError('빈 요약입니다');
  return text.length > MAX_OUTPUT_CHARS ? text.slice(0, MAX_OUTPUT_CHARS) : text;
}

function createLlmClient(options = {}) {
  const env = options.env || process.env;
  const baseUrl = checkBaseUrl(options.baseUrl || env.LAB_LLM_BASE_URL || DEFAULT_BASE_URL);
  const model = options.model || env.LAB_LLM_MODEL || DEFAULT_MODEL;
  const timeoutMs = Number(options.timeoutMs || env.LAB_LLM_TIMEOUT_MS || 60000);
  const fetchImpl = options.fetchImpl || globalThis.fetch;

  async function summarize(text) {
    const res = await fetchImpl(`${baseUrl}/chat/completions`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      // 온도 0과 시드 고정은 같은 입력에 같은 답을 받기 쉽게 하려는 설정입니다(11-06 안정성).
      body: JSON.stringify({
        model,
        temperature: 0,
        seed: 7,
        messages: [
          { role: 'system', content: SYSTEM_PROMPT },
          { role: 'user', content: String(text) },
        ],
      }),
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (!res.ok) throw new LlmResponseError(`LLM 서버가 ${res.status}로 답했습니다`);
    let body;
    try {
      body = await res.json();
    } catch {
      throw new LlmResponseError('LLM 응답이 JSON이 아닙니다');
    }
    return parseChatResponse(body);
  }

  return { model, baseUrl, summarize };
}

module.exports = { createLlmClient, parseChatResponse, checkBaseUrl, LlmResponseError, MAX_OUTPUT_CHARS };
