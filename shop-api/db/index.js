// index.js: SQLite 연결을 열고 스키마와 시드를 넣습니다.
// 테스트(7부)는 ':memory:'로 열어 매번 깨끗한 DB를 씁니다.
// 드라이버 better-sqlite3는 네이티브 모듈입니다. npm 12 설치 스크립트 허용은 04-09에서 다룹니다.
const fs = require('fs');
const path = require('path');
const Database = require('better-sqlite3');
const { seed } = require('./seed');
const { hashPassword } = require('../lib/auth');

function openDb(file) {
  if (file !== ':memory:') fs.mkdirSync(path.dirname(file), { recursive: true });
  const db = new Database(file);
  db.pragma('foreign_keys = ON');
  db.exec(fs.readFileSync(path.join(__dirname, 'schema.sql'), 'utf8'));
  seed(db, hashPassword);
  return db;
}

module.exports = { openDb };
