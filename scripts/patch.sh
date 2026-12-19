#!/usr/bin/env bash
# patch.sh: fixes/VNN.patch를 적용하거나 되돌립니다. make fix, fix-all, unfix가 씁니다(02-02, 10-02).
# 먼저 보통의 git apply로 해 보고, 안 되면 문맥을 줄여(-C0) 한 번 더 해 봅니다.
# V08·V09처럼 package-lock.json 맨 위 의존성 목록에서 바뀌는 줄이 서로 붙어 있는 패치 때문입니다.
# 사용: scripts/patch.sh apply|revert fixes/V01.patch
# 종료 코드: 0 성공, 1 적용·되돌리기 실패(무엇이 실패했는지 출력합니다), 2 사용법 오류.
set -u

mode="${1:-}"; file="${2:-}"
if [ -z "$mode" ] || [ -z "$file" ]; then echo "사용: scripts/patch.sh apply|revert <패치 파일>" >&2; exit 2; fi
if [ ! -f "$file" ]; then echo "[실패] $file 없음" >&2; exit 1; fi
case "$mode" in
  apply) rev=""; word="적용" ;;
  revert) rev="-R"; word="되돌림" ;;
  *) echo "사용: scripts/patch.sh apply|revert <패치 파일>" >&2; exit 2 ;;
esac

name=$(basename "$file" .patch)
# rev는 비었거나 -R 하나라 따옴표 없이 펼칩니다.
# shellcheck disable=SC2086
if git apply $rev --check "$file" 2>/dev/null; then
  git apply $rev "$file" && { echo "[$word] $name"; exit 0; }
fi
if git apply $rev -C0 --check "$file" 2>/dev/null; then
  git apply $rev -C0 "$file" 2>/dev/null && { echo "[$word] $name (문맥을 줄여 적용)"; exit 0; }
fi
echo "[실패] $name을(를) ${word}할 수 없습니다. 아래는 git apply가 알려 준 이유입니다." >&2
git apply $rev --check "$file" >&2
echo "  이미 ${word}된 상태인지 git diff --stat으로 확인합니다." >&2
exit 1
