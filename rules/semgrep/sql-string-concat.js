// sql-string-concat.js: 규칙 테스트 대상입니다(02-03). 실제 앱 코드가 아닙니다.
function search(db, q) {
  const sql = "SELECT * FROM products WHERE name LIKE '%" + q + "%'";
  // ruleid: sql-string-concat
  return db.prepare(sql).all();
}

function searchInline(db, q) {
  // ruleid: sql-string-concat
  return db.prepare("SELECT * FROM products WHERE name = '" + q + "'").all();
}

function searchTemplate(db, q) {
  // ruleid: sql-string-concat
  return db.prepare(`SELECT * FROM products WHERE name = '${q}'`).all();
}

function searchSafe(db, q) {
  // ok: sql-string-concat
  return db.prepare('SELECT * FROM products WHERE name LIKE ?').all(`%${q}%`);
}

function constantsOnly(db) {
  // ok: sql-string-concat
  return db.prepare("SELECT id, name " + "FROM products").all();
}

module.exports = { search, searchInline, searchTemplate, searchSafe, constantsOnly };
