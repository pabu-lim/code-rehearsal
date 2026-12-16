#!/usr/bin/env bash
# 채점기 실행. 이미 켜져 있으면 아무것도 하지 않는다.
#   ./scripts/start.sh            최신 문제·코드 받기(git pull) 후 실행
#   ./scripts/start.sh --no-pull  git pull 없이 실행
# 사이트의 [업데이트 후 다시 시작]을 누르면 채점기가 종료 코드 75로 끝나고,
# 이 스크립트가 git pull 후 다시 켠다. [채점기 종료]나 stop.sh로 끝나면 그대로 종료한다.
#
# 스크립트 전체를 { } 로 감싼다: 실행 중에 git pull로 이 파일이 바뀌어도
# bash가 이미 읽어 둔 내용으로 끝까지 실행하도록.
{
set -uo pipefail
cd "$(dirname "$0")/.."
PORT="${CR_PORT:-7878}"
LOG_DIR="${CR_DATA_DIR:-$HOME/.code-rehearsal}"
LOG="$LOG_DIR/server.log"
RESTART_CODE=75
mkdir -p "$LOG_DIR"

pull() {
  [ -d .git ] || return 0
  echo "최신 문제·코드 받는 중 (git pull)…"
  timeout 20 git pull --ff-only --quiet 2>&1 || echo "  (git pull 실패 — 인터넷 연결이나 로컬 변경을 확인하세요. 기존 버전으로 실행합니다.)"
}

if curl -s -o /dev/null --max-time 1 "http://127.0.0.1:$PORT/api/health"; then
  echo "채점기가 이미 실행 중입니다: http://localhost:$PORT"
  exit 0
fi

[ "${1:-}" != "--no-pull" ] && pull

# 격리 실행기 소스가 바뀌었으면 다시 설치하라고 안내 (사이트 첫 화면에도 표시됨)
if [ -f /usr/local/lib/code-rehearsal/runbox.src-sha256 ]; then
  if [ "$(sha256sum native/runbox.c | cut -d' ' -f1)" != "$(cat /usr/local/lib/code-rehearsal/runbox.src-sha256)" ]; then
    echo "⚠ 격리 실행기가 업데이트되었습니다. ./scripts/install.sh 를 한 번 다시 실행하세요."
  fi
else
  echo "⚠ 격리 실행기가 설치되지 않았습니다. ./scripts/install.sh 를 먼저 실행하세요."
fi

while true; do
  echo "채점기 시작: http://localhost:$PORT  (로그: $LOG)"
  node server/src/server.ts >> "$LOG" 2>&1
  code=$?
  if [ "$code" -eq "$RESTART_CODE" ]; then
    echo "[$(date '+%F %T')] 사이트에서 업데이트 요청 → git pull 후 다시 시작" >> "$LOG"
    pull >> "$LOG" 2>&1
    continue
  fi
  echo "채점기 종료 (코드 $code)"
  break
done
exit 0
}
