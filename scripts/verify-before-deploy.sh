#!/usr/bin/env bash
# verify-before-deploy.sh: 배포 직전에 이미지를 확인합니다(05-06, 08-09). make verify-before-deploy가 부릅니다.
# 확인 순서: ① 참조가 태그가 아니라 @sha256: 다이제스트인가 ② cosign.pub으로 서명이 검증되는가.
# 둘 중 하나라도 아니면 [거부]를 출력하고 1로 끝납니다. 배포 명령은 이 스크립트가 0일 때만 돌립니다.
# 환경 변수: IMAGE(필수), IMAGE_DOCKER(컨테이너에서 본 같은 참조), COSIGN_PUB, COSIGN_IMAGE, NET_ARGS
set -u

image="${IMAGE:-}"
pub="${COSIGN_PUB:-cosign.pub}"
if [ -z "$image" ]; then echo "[멈춤] IMAGE를 주세요. 예: make verify-before-deploy IMAGE=127.0.0.1:5000/shop-api@sha256:…"; exit 2; fi

case "$image" in
  *@sha256:????????????????????????????????????????????????????????????????) ;;
  *) echo "[거부] $image: 태그 참조는 배포하지 않습니다. @sha256: 다이제스트 참조로 줍니다(태그는 옮겨질 수 있음, 05-07)."; exit 1 ;;
esac

if [ ! -f "$pub" ]; then echo "[거부] 공개키 $pub가 없습니다. make cosign-keygen 뒤 커밋한 공개키를 씁니다."; exit 1; fi

# NET_ARGS는 일부러 따옴표 없이 펼칩니다(옵션 하나 또는 빈 값).
# shellcheck disable=SC2086
if docker run --rm ${NET_ARGS:-} -v "$PWD:/src" -w /src "${COSIGN_IMAGE:?COSIGN_IMAGE 없음}" \
  verify --key "/src/$pub" --allow-http-registry --allow-insecure-registry --insecure-ignore-tlog=true \
  "${IMAGE_DOCKER:-$image}" >/dev/null 2>&1; then
  echo "[통과] $image: 다이제스트 참조이고 서명이 검증됐습니다."
  exit 0
fi
echo "[거부] $image: 서명을 검증하지 못했습니다. 서명하지 않은 이미지이거나 다른 키로 서명했습니다."
exit 1
