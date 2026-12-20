// lib/fetch-image.js: 상품 이미지 URL을 받아 실제로 요청하고 형식과 크기를 돌려줍니다.
// V04의 sink(외부 요청)가 이 파일에 있고, source(요청 본문)는 routes/images.js에 있습니다.
// 02-01·02-05·02-11에서 이 파일 경계를 넘는 데이터 흐름을 도구별로 비교합니다.

const dns = require('dns').promises;
const net = require('net');

const MAX_BYTES = 2 * 1024 * 1024;

// 요청하면 안 되는 주소 대역입니다. 루프백, 사설망, 링크 로컬(클라우드 메타데이터 포함) 등입니다.
const BLOCKED = new net.BlockList();
for (const [addr, prefix] of [
  ['0.0.0.0', 8], ['10.0.0.0', 8], ['100.64.0.0', 10], ['127.0.0.0', 8], ['169.254.0.0', 16],
  ['172.16.0.0', 12], ['192.168.0.0', 16], ['224.0.0.0', 4], ['240.0.0.0', 4],
]) {
  BLOCKED.addSubnet(addr, prefix, 'ipv4');
}
for (const [addr, prefix] of [['::', 128], ['::1', 128], ['fc00::', 7], ['fe80::', 10]]) {
  BLOCKED.addSubnet(addr, prefix, 'ipv6');
}

function badRequest(message) {
  const err = new Error(message);
  err.status = 400;
  err.expose = true;
  return err;
}

// V04 고침: http(s)만 받고, 이름을 주소로 바꿔 막힌 대역이면 요청 전에 거부합니다.
async function assertPublicHttpUrl(raw) {
  let url;
  try {
    url = new URL(String(raw));
  } catch {
    throw badRequest('invalid url');
  }
  if (url.protocol !== 'http:' && url.protocol !== 'https:') throw badRequest('only http and https are allowed');

  const host = url.hostname.replace(/^\[|\]$/g, '');
  let addresses;
  try {
    addresses = await dns.lookup(host, { all: true, verbatim: true });
  } catch {
    throw badRequest('host not found');
  }
  for (const { address, family } of addresses) {
    if (BLOCKED.check(address, family === 6 ? 'ipv6' : 'ipv4')) throw badRequest('internal address is not allowed');
  }
  return url;
}

async function fetchImage(rawUrl) {
  const url = await assertPublicHttpUrl(rawUrl);
  // 리디렉션을 따라가면 확인한 주소와 다른 곳으로 갈 수 있으므로 따라가지 않습니다.
  const res = await fetch(url, { redirect: 'manual', signal: AbortSignal.timeout(5000) });
  const body = Buffer.from(await res.arrayBuffer());
  return {
    status: res.status,
    contentType: res.headers.get('content-type') || 'application/octet-stream',
    size: Math.min(body.length, MAX_BYTES),
  };
}

module.exports = { fetchImage, assertPublicHttpUrl };
