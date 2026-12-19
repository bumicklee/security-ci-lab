#!/usr/bin/env bash
# plant-v07.sh: V07(지웠지만 git 기록에 남은 .env) 실습 브랜치를 로컬에만 만듭니다(03-02, 03-05).
# 커밋 둘을 만듭니다. 첫 커밋이 .env를 넣고, 둘째 커밋이 지웁니다.
# 이 브랜치는 push하지 않습니다. 공개 저장소의 push protection과 부딪히지 않게 하려는 것입니다.
# 키는 모두 문서용 가짜 값(FAKE-)입니다. 실제 서비스에서 쓸 수 없습니다.
set -euo pipefail

BRANCH="${BRANCH:-lab/v07-history}"

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "[멈춤] git 저장소 안에서 돌리세요."; exit 1
fi
if [ -n "$(git status --porcelain)" ]; then
  echo "[멈춤] 커밋하지 않은 변경이 있습니다. 먼저 커밋하거나 stash 하세요."; exit 1
fi
if git show-ref --verify --quiet "refs/heads/$BRANCH"; then
  echo "[멈춤] $BRANCH 브랜치가 이미 있습니다. 지우려면 git branch -D $BRANCH"; exit 1
fi

git switch -c "$BRANCH"

# 가짜 키. AWS 키 ID 형식(AKIA + 대문자·숫자 2~7 16자)은 탐지 도구가 알아보게 맞췄습니다.
# 값 안에 FAKE를 넣어 가짜임을 밝힙니다. 세 도구가 함께 잡는 모양을 P3에서 실측해 골랐습니다.
# - Gitleaks·Betterleaks: AKIA 뒤 16자가 대문자와 2~7뿐이어야 합니다. 0·1·8·9가 있거나 EXAMPLE로 끝나면 놓칩니다.
# - TruffleHog: 키 ID에 숫자가 섞여야 하고(글자만 있는 ID는 놓침), 시크릿이 40자 영문·숫자여야 합니다.
# 처음 값 AKIAFAKEV07EXAMPLE12는 Gitleaks v8.30.1·TruffleHog 3.100.1 모두 놓쳤습니다.
cat > .env <<'ENV'
# V07: 실수로 커밋한 로컬 설정 파일(가짜 값)
AWS_ACCESS_KEY_ID=AKIAFAKE7V7LAB2HIST3
AWS_SECRET_ACCESS_KEY=FAKEv07HistorySecretKeyForLabOnly2NotRea
JWT_SECRET=FAKE-v07-jwt-signing-key-for-lab-only
ENV

git add -f .env
git commit -q -m "chore: 로컬 설정 추가 (V07 실습용, 가짜 키)"
git rm -q .env
git commit -q -m "chore: .env 삭제 (기록에는 남음, V07)"

echo "[완료] $BRANCH 브랜치에 커밋 둘을 만들었습니다."
echo "  현재 파일에는 .env가 없습니다. make scan-gitleaks의 git 검사에서만 보입니다."
echo "  이 브랜치는 push하지 마세요. 끝나면: git switch - && git branch -D $BRANCH"
