// test/helpers.js: 테스트에서 함께 쓰는 도우미입니다.
// makeApp은 메모리 DB와 임시 썸네일 폴더로 새 앱을 만듭니다. 테스트끼리 상태를 나누지 않습니다.
const fs = require('fs');
const os = require('os');
const path = require('path');
const request = require('supertest');
const { createApp } = require('../app');
const { loadConfig } = require('../config');
const { openDb } = require('../db');
const { SEED_USERS } = require('../db/seed');

function makeApp(overrides = {}) {
  const thumbsDir = fs.mkdtempSync(path.join(os.tmpdir(), 'shop-api-thumbs-'));
  const config = { ...loadConfig(), dbFile: ':memory:', thumbsDir, ...overrides };
  const db = openDb(':memory:');
  return createApp({ config, db });
}

function seedPassword(email) {
  return SEED_USERS.find((u) => u.email === email).password;
}

async function loginAs(app, email) {
  const res = await request(app).post('/api/auth/login').send({ email, password: seedPassword(email) });
  if (res.status !== 200) throw new Error(`login failed for ${email}: ${res.status}`);
  return res.body.token;
}

module.exports = { makeApp, loginAs, seedPassword };
