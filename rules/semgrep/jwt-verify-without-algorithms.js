// jwt-verify-without-algorithms.js: 규칙 테스트 대상입니다(02-04). 실제 앱 코드가 아닙니다.
const jwt = require('jsonwebtoken');

function bad(token, secret) {
  // ruleid: jwt-verify-without-algorithms
  return jwt.verify(token, secret);
}

function badWithOptions(token, secret) {
  // ruleid: jwt-verify-without-algorithms
  return jwt.verify(token, secret, { maxAge: '1h' });
}

function good(token, secret) {
  // ok: jwt-verify-without-algorithms
  return jwt.verify(token, secret, { algorithms: ['HS256'] });
}

function goodWithCallback(token, secret, done) {
  // ok: jwt-verify-without-algorithms
  jwt.verify(token, secret, { algorithms: ['HS256'], maxAge: '1h' }, done);
}

module.exports = { bad, badWithOptions, good, goodWithCallback };
