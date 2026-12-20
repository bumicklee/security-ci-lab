// lib/validate.js: 요청이 openapi.yaml에 적은 모양인지 라우터보다 먼저 확인합니다. V24 수정 패치가 더합니다.
// 07-02에서 Schemathesis를 다시 돌려 500과 스펙 위반이 줄었는지 봅니다.
// 형식(필수 값, 타입, 길이)만 봅니다. 영수증 이름(V03), URL 주소(V04), 썸네일 이름(V05) 검사는 각 수정 패치가 맡습니다.

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function isPlainObject(v) {
  return v !== null && typeof v === 'object' && !Array.isArray(v);
}

function isString(v, { min = 0, max = Infinity } = {}) {
  return typeof v === 'string' && v.length >= min && v.length <= max;
}

function credentialsOk(body) {
  return (
    isPlainObject(body) &&
    isString(body.email, { min: 3, max: 254 }) &&
    EMAIL.test(body.email) &&
    isString(body.password, { min: 8, max: 128 })
  );
}

function optionalQueryOk(query, name, max) {
  return query[name] === undefined || isString(query[name], { max });
}

function productOk(body) {
  return (
    isPlainObject(body) &&
    isString(body.name, { min: 1, max: 100 }) &&
    Number.isInteger(body.price) &&
    body.price >= 0 &&
    (body.category === undefined || isString(body.category, { max: 30 })) &&
    (body.thumbnail === undefined || isString(body.thumbnail, { min: 1, max: 45 }))
  );
}

function validateRequests(req, res, next) {
  const bad = (message) => res.status(400).json({ error: message });
  const { method } = req;
  const p = req.path;

  if (method === 'POST' && (p === '/api/auth/register' || p === '/api/auth/login')) {
    if (!credentialsOk(req.body)) return bad('email and password are required');
  }
  if (method === 'GET' && (p === '/api/products' || p === '/search')) {
    if (!optionalQueryOk(req.query, 'q', 100)) return bad('q must be a single string');
    if (!optionalQueryOk(req.query, 'appRange', 64)) return bad('appRange must be a single string');
  }
  if (method === 'GET' && p.startsWith('/api/orders/')) {
    if (!/^[1-9][0-9]{0,9}$/.test(p.slice('/api/orders/'.length))) return bad('order id must be a positive integer');
  }
  if (method === 'POST' && p === '/api/images/fetch') {
    if (!isPlainObject(req.body) || !isString(req.body.url, { min: 1, max: 2048 })) return bad('url is required');
  }
  if (method === 'POST' && p === '/api/admin/products') {
    if (!productOk(req.body)) return bad('name and integer price are required');
  }
  return next();
}

module.exports = { validateRequests };
