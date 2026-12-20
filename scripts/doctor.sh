#!/usr/bin/env bash
# doctor.sh: 랩 준비물을 점검합니다(`make doctor`, 01-08).
# 필수 항목이 하나라도 빠지면 종료 코드 1로 끝나고 고칠 방법을 알려 줍니다.
# 네트워크를 쓰지 않고, 아무것도 설치하지 않습니다.
set -u
fail=0
ok()   { printf '  [통과] %s\n' "$1"; }
bad()  { printf '  [실패] %s\n' "$1"; fail=1; }
warn() { printf '  [참고] %s\n' "$1"; }

echo "== 필수 =="
for cmd in docker git make jq python3 curl; do
  if command -v "$cmd" >/dev/null 2>&1; then ok "$cmd 있음"; else bad "$cmd 없음. 설치한 뒤 다시 돌리세요."; fi
done

if command -v docker >/dev/null 2>&1; then
  if docker info >/dev/null 2>&1; then ok "Docker 데몬 응답"; else bad "Docker 데몬이 응답하지 않습니다. Docker Desktop이나 dockerd를 켜세요."; fi
  if docker compose version >/dev/null 2>&1; then ok "docker compose 있음"; else bad "docker compose(v2 플러그인)가 없습니다."; fi
fi

# Node: shop-api/package.json의 engines(">=24.15.0 <25 || >=26")를 따릅니다. npm 12가 받는 22 계열은 이 앱이 받지 않습니다.
if command -v node >/dev/null 2>&1; then
  nv=$(node -p 'process.versions.node')
  IFS=. read -r maj min pat <<<"$nv"
  in_range=0
  if [ "$maj" -eq 24 ] && [ "$min" -ge 15 ]; then in_range=1; fi
  if [ "$maj" -ge 26 ]; then in_range=1; fi
  if [ "$in_range" -eq 1 ]; then ok "Node $nv (npm 12 지원 범위 안)"; else bad "Node $nv는 범위 밖입니다. 24.15.0 이상 24 계열을 설치하세요."; fi
else
  bad "node 없음. Node 24 계열(24.15.0 이상)을 설치하세요."
fi
if command -v npm >/dev/null 2>&1; then
  npmv=$(npm -v)
  if [ "${npmv%%.*}" -ge 12 ]; then ok "npm $npmv"; else warn "npm $npmv. 04-09는 npm 12가 필요합니다(npm install -g npm@12는 그 글에서 안내)."; fi
fi

echo "== 포트 =="
if command -v lsof >/dev/null 2>&1 && lsof -nP -iTCP:8080 -sTCP:LISTEN >/dev/null 2>&1; then
  if curl -fsS http://127.0.0.1:8080/health >/dev/null 2>&1; then ok "8080에서 shop-api가 응답합니다"
  else warn "8080을 다른 프로그램이 쓰고 있습니다. 끄거나 compose 포트를 바꾸세요."; fi
else
  ok "8080 비어 있음(make up으로 켭니다)"
fi

echo "== 도구 고정(tools.lock) =="
todo=$(grep -c 'sha256:TODO' tools.lock || true)
if [ "$todo" -gt 0 ]; then warn "다이제스트가 TODO인 이미지 ${todo}개. P2에서 채우기 전에는 scan-* 대상이 멈춥니다."; else ok "모든 이미지가 다이제스트로 고정됨"; fi
if grep -v '^[[:space:]]*#' tools.lock | grep -Eq '0\.69\.(4|5|6)'; then bad "tools.lock에 침해된 Trivy 판이 있습니다(05-07)."; else ok "침해된 Trivy 판 없음"; fi
# 받아 둔 이미지가 tools.lock의 다이제스트와 같은지 봅니다. 다이제스트로 받은 이미지만 「같음」으로 셉니다.
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  same=0; missing=0
  while read -r ref; do
    case "$ref" in *TODO*|"") continue ;; esac
    if docker image inspect "$ref" >/dev/null 2>&1; then same=$((same + 1)); else missing=$((missing + 1)); fi
  done < <(awk -F'[[:space:]]*[|][[:space:]]*' '$2=="image" {print $3 "@" $5}' tools.lock)
  ok "tools.lock 다이제스트와 같은 이미지 ${same}개"
  if [ "$missing" -gt 0 ]; then warn "아직 받지 않았거나 다이제스트가 다른 이미지 ${missing}개. make setup이 다이제스트로 받습니다."; fi
fi

echo "== 선택 =="
for cmd in act codeql uv opengrep pre-commit; do
  if command -v "$cmd" >/dev/null 2>&1; then ok "$cmd 있음"; else warn "$cmd 없음(쓰는 글에서 설치 안내)"; fi
done
if [ "$(uname -m)" = "arm64" ]; then warn "Apple Silicon입니다. act는 --container-architecture linux/amd64가 필요할 수 있습니다."; fi

echo
if [ "$fail" -ne 0 ]; then echo "점검 실패: 위 [실패] 항목을 고치세요."; exit 1; fi
echo "점검 통과"
