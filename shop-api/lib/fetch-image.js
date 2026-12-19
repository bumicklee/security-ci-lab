// lib/fetch-image.js: 상품 이미지 URL을 받아 실제로 요청하고 형식과 크기를 돌려줍니다.
// V04의 sink(외부 요청)가 이 파일에 있고, source(요청 본문)는 routes/images.js에 있습니다.
// 02-01·02-05·02-11에서 이 파일 경계를 넘는 데이터 흐름을 도구별로 비교합니다.

const MAX_BYTES = 2 * 1024 * 1024;

// V04: 받은 URL을 검사 없이 요청합니다. 내부 주소도 막지 않습니다(fixes/V04.patch에서 고침).
async function fetchImage(url) {
  const res = await fetch(url, { signal: AbortSignal.timeout(5000) });
  const body = Buffer.from(await res.arrayBuffer());
  return {
    status: res.status,
    contentType: res.headers.get('content-type') || 'application/octet-stream',
    size: Math.min(body.length, MAX_BYTES),
  };
}

module.exports = { fetchImage };
