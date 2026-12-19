// cookie-without-security-flags.js: 규칙 테스트 대상입니다(02-04). 실제 앱 코드가 아닙니다.
// 위쪽은 shop-api/routes/auth.js의 취약한 모양, 아래쪽은 fixes/V14.patch 뒤의 모양입니다.

function loginNoOptions(res, token) {
  // ruleid: cookie-without-security-flags
  res.cookie('session', token);
}

function loginMaxAgeOnly(res, token) {
  // ruleid: cookie-without-security-flags
  res.cookie('session', token, { maxAge: 3600000 });
}

function loginNoSecure(res, token) {
  // ruleid: cookie-without-security-flags
  res.cookie('session', token, { httpOnly: true, sameSite: 'lax' });
}

function loginHttpOnlyFalse(res, token) {
  // ruleid: cookie-without-security-flags
  res.cookie('session', token, { httpOnly: false, sameSite: 'lax', secure: true });
}

function loginFixed(res, token, config) {
  // ok: cookie-without-security-flags
  res.cookie('session', token, {
    httpOnly: true,
    sameSite: 'lax',
    secure: config.env === 'production',
    maxAge: 60 * 60 * 1000,
  });
}

function loginOtherOrder(res, token) {
  // ok: cookie-without-security-flags
  res.cookie('session', token, { secure: true, sameSite: 'strict', httpOnly: true });
}

module.exports = { loginNoOptions, loginMaxAgeOnly, loginNoSecure, loginHttpOnlyFalse, loginFixed, loginOtherOrder };
