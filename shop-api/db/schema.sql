-- schema.sql: shop-api의 SQLite 테이블입니다.
-- 01-08에서 make reset이 이 파일로 DB를 다시 만듭니다. 시드 데이터는 db/seed.js가 넣습니다.

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'user'
);

CREATE TABLE IF NOT EXISTS products (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  price INTEGER NOT NULL,
  category TEXT NOT NULL DEFAULT 'etc',
  min_app_version TEXT NOT NULL DEFAULT '1.0.0',
  thumbnail TEXT
);

CREATE TABLE IF NOT EXISTS orders (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id),
  total INTEGER NOT NULL,
  items_json TEXT NOT NULL,
  receipt_file TEXT,
  created_at TEXT NOT NULL
);
