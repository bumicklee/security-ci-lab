// routes/products.js: 상품 목록과 검색 API입니다.
// 02-01~02-03에서 V01(SQL 문자열 조립)을, 04-04에서 V08·V09(취약 의존성을 부르는가)를 봅니다.
// 07-05 회귀 테스트는 검색어에 따옴표가 있어도 글자 그대로 찾는지 확인합니다.
const express = require('express');
const _ = require('lodash');
const semver = require('semver');

module.exports = function productsRouter({ db }) {
  const router = express.Router();

  // -------------------------------------------------------------------------
  // 상품 찾기
  // -------------------------------------------------------------------------

  function searchProducts(q) {
    // V01: 검색어를 SQL 문자열에 그대로 이어 붙입니다(fixes/V01.patch에서 고침).
    const sql =
      "SELECT id, name, price, category, min_app_version FROM products WHERE name LIKE '%" + q + "%' ORDER BY id";
    return db.prepare(sql).all();
  }

  function countByCategory(category) {
    // L02-09 실습용: 기준선 뒤에 새로 들어온 SQL 문자열 조립(새 경고 역할)
    const sql = "SELECT COUNT(*) AS n FROM products WHERE category = '" + category + "'";
    return db.prepare(sql).get();
  }

  // -------------------------------------------------------------------------
  // 앱 판 범위로 거르기
  // -------------------------------------------------------------------------

  // V08: semver 7.5.1의 Range 해석에는 알려진 ReDoS 권고가 있습니다(GHSA-c2qf-rxjj-qqgw).
  // 이 앱은 사용자가 준 범위 문자열을 satisfies로 넘기므로 취약 함수를 실제로 부릅니다.
  // 고치는 방법은 의존성 판 올리기입니다(fixes/V08.patch).
  function filterByAppRange(rows, appRange) {
    if (!appRange) return rows;
    return rows.filter((p) => semver.satisfies(p.min_app_version, appRange));
  }

  // -------------------------------------------------------------------------
  // 분류 목록
  // -------------------------------------------------------------------------

  // V09: lodash 4.17.20에는 template, trim, unset 같은 함수에 알려진 권고가 있습니다.
  // 이 앱은 uniq만 부르고 권고가 걸린 함수는 부르지 않습니다(04-04 VEX 실습, fixes/V09.patch).
  function listCategories(rows) {
    return _.uniq(rows.map((p) => p.category));
  }

  // -------------------------------------------------------------------------
  // 경로 등록
  // -------------------------------------------------------------------------

  router.get('/', (req, res) => {
    const q = req.query.q || '';
    const rows = filterByAppRange(searchProducts(q), req.query.appRange);
    res.json({ items: rows, categories: listCategories(rows) });
  });

  return router;
};
