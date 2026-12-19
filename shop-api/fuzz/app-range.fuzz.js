// fuzz/app-range.fuzz.js: 12-03 퍼징 랩의 두 번째 퍼즈 대상입니다. routes/products.js가 쓰는 semver 범위 해석을 시험합니다.
// V08(semver 7.5.1의 Range 해석 ReDoS 권고)이 「입력 하나에 오래 걸림」으로 드러나는지 봅니다. 공격 입력은 저장소에 두지 않습니다.
// Jazzer.js의 시간 제한(-timeout)에 걸리면 느린 입력으로 기록됩니다. fixes/V08.patch로 판을 올린 뒤 다시 돌려 비교합니다.
// 입력 길이는 실제 앱의 검사(V24 패치의 appRange 64자)와 같게 자릅니다.
const semver = require('semver');

const MAX_RANGE_CHARS = 64;

module.exports.fuzz = function fuzz(data) {
  const range = data.toString('utf8').slice(0, MAX_RANGE_CHARS);
  try {
    semver.satisfies('1.0.0', range);
  } catch (err) {
    // semver는 잘못된 범위에 예외 대신 false를 돌려주는 것이 약속입니다. 예외는 기록할 가치가 있습니다.
    throw new Error(`semver.satisfies가 예외를 던졌습니다: ${err && err.message}`);
  }
};
