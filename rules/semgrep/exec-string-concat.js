// exec-string-concat.js: 규칙 테스트 대상입니다(02-03). 실제 앱 코드가 아닙니다.
// 위쪽은 shop-api/lib/thumb.js의 취약한 모양, 아래쪽은 fixes/V05.patch 뒤의 모양입니다.
const path = require('path');
const fs = require('fs/promises');
const { exec, execFile } = require('child_process');

function copyThumb(thumbsDir, fileName) {
  // ruleid: exec-string-concat
  exec('mkdir -p ' + thumbsDir + ' && cp default.svg ' + thumbsDir + '/' + fileName, () => {});
}

function listDir(dir) {
  // ruleid: exec-string-concat
  exec(`ls ${dir}`, () => {});
}

function copyWithVariable(fileName) {
  const cmd = 'cp default.svg thumbs/' + fileName;
  // ruleid: exec-string-concat
  exec(cmd, () => {});
}

function constantsOnly() {
  // ok: exec-string-concat
  exec('mkdir -p ' + 'thumbs', () => {});
}

function noShell(fileName) {
  // ok: exec-string-concat
  execFile('cp', ['default.svg', path.join('thumbs', fileName)], () => {});
}

function sqliteExec(db, suffix) {
  // ok: exec-string-concat
  db.exec('CREATE TABLE IF NOT EXISTS thumbs_' + suffix + ' (id INTEGER)');
}

function regexExec(fileName) {
  // ok: exec-string-concat
  return /^[a-z0-9-]+\.png$/.exec('thumb-' + fileName);
}

async function copyFixed(thumbsDir, fileName) {
  await fs.mkdir(thumbsDir, { recursive: true });
  // ok: exec-string-concat
  await fs.copyFile('default.svg', path.join(thumbsDir, fileName));
}

module.exports = { copyThumb, listDir, copyWithVariable, constantsOnly, noShell, sqliteExec, regexExec, copyFixed };
