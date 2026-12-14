#!/usr/bin/env bash
# 채점기 종료
if pkill -f "node server/src/server.ts"; then
  echo "채점기를 종료했습니다."
else
  echo "실행 중인 채점기가 없습니다."
fi
