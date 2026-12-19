// sql-taint.js: 규칙 테스트 대상입니다(02-03). 실제 앱 코드가 아닙니다.
function handler(db) {
  return (req, res) => {
    const q = req.query.q || '';
    const sql = "SELECT * FROM products WHERE name LIKE '%" + q + "%'";
    // ruleid: sql-taint
    res.json(db.prepare(sql).all());
  };
}

function safeHandler(db) {
  return (req, res) => {
    // ok: sql-taint
    res.json(db.prepare('SELECT * FROM products WHERE name LIKE ?').all(`%${req.query.q}%`));
  };
}

function numberHandler(db) {
  return (req, res) => {
    const id = Number(req.params.id);
    // ok: sql-taint
    res.json(db.prepare('SELECT * FROM products WHERE id = ' + id).get());
  };
}

// shop-api V01과 같은 모양입니다. source와 sink가 다른 함수에 있어 CE는 놓칩니다.
// 아래 todo 표시는 「잡아야 하지만 아직 못 잡는 줄」입니다. 잡히지 않아야 테스트가 통과합니다.
function splitHandler(db) {
  function searchProducts(q) {
    const sql = "SELECT * FROM products WHERE name LIKE '%" + q + "%'";
    // todoruleid: sql-taint
    return db.prepare(sql).all();
  }
  return (req, res) => {
    res.json(searchProducts(req.query.q || ''));
  };
}

module.exports = { handler, safeHandler, numberHandler, splitHandler };
