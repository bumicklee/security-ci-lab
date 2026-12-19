// seed.js: 실습용 가짜 사용자, 상품, 주문을 넣습니다.
// 07-03 권한 시험은 alice와 bob 두 사용자를 씁니다. 비밀번호는 모두 FAKE 문자열입니다.
// 비밀번호 해시는 lib/auth.js의 hashPassword로 만듭니다. V10 패치를 적용하면 해시 방식도 함께 바뀝니다.

const SEED_USERS = [
  { email: 'alice@example.com', password: 'FAKE-alice-Passw0rd!', role: 'user' },
  { email: 'bob@example.com', password: 'FAKE-bob-Passw0rd!', role: 'user' },
  { email: 'admin@example.com', password: 'FAKE-admin-Passw0rd!', role: 'admin' },
];

const SEED_PRODUCTS = [
  { name: 'Basic T-Shirt', price: 15000, category: 'clothes', min_app_version: '1.0.0' },
  { name: "Kid's Tumbler", price: 12000, category: 'kitchen', min_app_version: '1.2.0' },
  { name: 'Steel Water Bottle', price: 18000, category: 'kitchen', min_app_version: '2.0.0' },
  { name: 'Canvas Tote Bag', price: 9000, category: 'bags', min_app_version: '2.1.0' },
];

// 주문 번호는 기획안 계약을 따릅니다. alice는 1001·1002, bob은 2001입니다.
const SEED_ORDERS = [
  { id: 1001, owner: 'alice@example.com', total: 27000, items: [1, 2], receipt: 'receipt-1001.txt' },
  { id: 1002, owner: 'alice@example.com', total: 18000, items: [3], receipt: 'receipt-1002.txt' },
  { id: 2001, owner: 'bob@example.com', total: 9000, items: [4], receipt: 'receipt-2001.txt' },
];

function seed(db, hashPassword) {
  const count = db.prepare('SELECT COUNT(*) AS n FROM users').get().n;
  if (count > 0) return;

  const insertUser = db.prepare('INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)');
  const insertProduct = db.prepare(
    'INSERT INTO products (name, price, category, min_app_version) VALUES (?, ?, ?, ?)'
  );
  const insertOrder = db.prepare(
    'INSERT INTO orders (id, user_id, total, items_json, receipt_file, created_at) VALUES (?, ?, ?, ?, ?, ?)'
  );
  const findUser = db.prepare('SELECT id FROM users WHERE email = ?');

  const run = db.transaction(() => {
    for (const u of SEED_USERS) insertUser.run(u.email, hashPassword(u.password), u.role);
    for (const p of SEED_PRODUCTS) insertProduct.run(p.name, p.price, p.category, p.min_app_version);
    for (const o of SEED_ORDERS) {
      const owner = findUser.get(o.owner);
      insertOrder.run(o.id, owner.id, o.total, JSON.stringify(o.items), o.receipt, '2026-12-01T09:00:00Z');
    }
  });
  run();
}

module.exports = { seed, SEED_USERS, SEED_ORDERS };
