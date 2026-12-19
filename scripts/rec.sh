#!/usr/bin/env bash
# rec.sh: 명령을 실행하고 종료 코드를 <출력 폴더>/exit-code.txt에 남깁니다.
# Makefile의 scan-* 대상이 씁니다(01-08, 08-04 종료 코드 실측).
# 사용: scripts/rec.sh <출력 폴더> [--stdout <파일>] [--name <이름>] -- <명령…>
# STRICT=1이면 0이 아닌 종료 코드로 끝냅니다. 기본은 기록만 하고 0으로 끝냅니다.
set -u

outdir="$1"; shift
stdout_file=""
name="exit-code"
while [ $# -gt 0 ]; do
  case "$1" in
    --stdout) stdout_file="$2"; shift 2 ;;
    --name) name="$2"; shift 2 ;;
    --) shift; break ;;
    *) break ;;
  esac
done

mkdir -p "$outdir"
start=$(date +%s)
if [ -n "$stdout_file" ]; then
  "$@" > "$stdout_file"
else
  "$@"
fi
ec=$?
end=$(date +%s)
echo "$ec" > "$outdir/$name.txt"
echo "$((end - start))" > "$outdir/$name.seconds"
echo "[기록] 종료 코드 $ec, 걸린 시간 $((end - start))초 -> $outdir/$name.txt"
if [ "${STRICT:-0}" = "1" ] && [ "$ec" -ne 0 ]; then
  exit "$ec"
fi
exit 0
