// lib/security-headers.js: 보안 헤더를 붙이는 미들웨어입니다. V13 수정 패치가 더합니다.
// 06-04에서 ZAP 기본 스캔 경고(10038, 10021, 10020)가 사라지는지 봅니다.
// 실무에서는 helmet 같은 패키지를 많이 씁니다. 여기서는 헤더 하나하나를 보이려고 직접 적었습니다.

module.exports = function securityHeaders(config) {
  return (req, res, next) => {
    res.set('Content-Security-Policy', "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'");
    res.set('X-Content-Type-Options', 'nosniff');
    res.set('X-Frame-Options', 'DENY');
    res.set('Referrer-Policy', 'no-referrer');
    res.set('Cross-Origin-Opener-Policy', 'same-origin');
    if (config.env === 'production') {
      // HTTPS 뒤에서 운영할 때만 의미가 있습니다. HTTP 랩에서는 브라우저가 무시합니다.
      res.set('Strict-Transport-Security', 'max-age=31536000; includeSubDomains');
    }
    next();
  };
};
