// ssrf-taint.js: 규칙 테스트 대상입니다(02-11). 실제 앱 코드가 아닙니다.
// 같은 함수 안 흐름이라 Semgrep CE도 잡습니다. 파일을 넘는 흐름은 shop-api 스캔으로 비교합니다.
function preview() {
  return async (req, res) => {
    const { url } = req.body || {};
    // ruleid: ssrf-taint
    const r = await fetch(url);
    res.json({ status: r.status });
  };
}

function previewChecked(assertPublicHttpUrl) {
  return async (req, res) => {
    const safe = await assertPublicHttpUrl(req.body.url);
    // ok: ssrf-taint
    const r = await fetch(safe);
    res.json({ status: r.status });
  };
}

module.exports = { preview, previewChecked };
