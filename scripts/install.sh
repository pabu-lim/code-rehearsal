#!/usr/bin/env bash
# 코드 리허설 설치 (WSL Ubuntu / Ubuntu / Debian)
#   ./scripts/install.sh              설치 + 바탕화면 실행 아이콘 만들기
#   ./scripts/install.sh --autostart  위 + 윈도우 로그인 시 채점기 자동 시작
#   ./scripts/install.sh --no-shortcut  바탕화면 아이콘 만들지 않기
set -euo pipefail
cd "$(dirname "$0")/.."
REPO="$(pwd)"
AUTOSTART=0
SHORTCUT=1
for a in "$@"; do
  case "$a" in
    --autostart) AUTOSTART=1 ;;
    --no-shortcut) SHORTCUT=0 ;;
  esac
done

say() { printf '\n\033[1;34m▶ %s\033[0m\n' "$*"; }
if [ "$(id -u)" -eq 0 ]; then SUDO=""; else SUDO="sudo"; fi

# WSL 1의 커널 이름은 "4.4.0-19041-Microsoft", WSL 2는 "5.15…-microsoft-standard-WSL2"
# WSL 1에는 제출 코드를 격리하는 기능(seccomp 필터)이 없어 채점할 수 없다
case "$(uname -r)" in
  *Microsoft*)
    D="${WSL_DISTRO_NAME:-Ubuntu}"
    echo "⚠ 이 Ubuntu는 WSL 1로 설치되어 있어 채점기를 쓸 수 없습니다. WSL 2로 바꿔야 합니다."
    echo "  1) PowerShell에서 실행 (몇 분 걸리고, Ubuntu 안의 파일은 그대로 남습니다):"
    echo "       wsl --set-version $D 2"
    echo "  2) 끝나면 다시 설치:"
    echo "       wsl -d $D -- bash -lc \"$REPO/scripts/install.sh\""
    exit 1
    ;;
esac

say "1/6 필요한 패키지 설치 (g++, make, libseccomp, git, curl) — 비밀번호를 물으면 Ubuntu 비밀번호 입력"
$SUDO apt-get update -qq
$SUDO apt-get install -y -qq g++ make libseccomp-dev git curl ca-certificates >/dev/null
g++ --version | head -1

say "2/6 Node.js 22 확인"
need_node=1
if command -v node >/dev/null 2>&1; then
  if node -e 'const [a,b]=process.versions.node.split(".").map(Number);process.exit(a>22||(a===22&&b>=18)?0:1)'; then need_node=0; fi
fi
if [ $need_node -eq 1 ]; then
  echo "Node.js 22를 설치합니다 (NodeSource 저장소)"
  curl -fsSL https://deb.nodesource.com/setup_22.x | $SUDO -E bash - >/dev/null
  $SUDO apt-get install -y -qq nodejs >/dev/null
fi
echo "node $(node --version)"

say "3/6 격리 실행기(runbox) 빌드·설치"
make -s -C native
$SUDO install -d -m 755 /usr/local/lib/code-rehearsal
$SUDO install -o root -g root -m 4755 native/build/runbox /usr/local/lib/code-rehearsal/runbox
sha256sum native/runbox.c | cut -d' ' -f1 | $SUDO tee /usr/local/lib/code-rehearsal/runbox.src-sha256 >/dev/null
if ! id cr-sandbox >/dev/null 2>&1; then
  $SUDO useradd --system --no-create-home --shell /usr/sbin/nologin cr-sandbox
fi
echo "제출 코드는 권한 없는 사용자 cr-sandbox로 실행됩니다."

say "4/6 채점 엔진 자체 점검 (약 20초)"
if ! node scripts/engine-check.ts --quick > /tmp/code-rehearsal-check.log 2>&1; then
  tail -30 /tmp/code-rehearsal-check.log
  echo "⚠ 자체 점검에서 예상과 다른 결과가 있습니다. 위 내용을 확인하세요. (전체 로그: /tmp/code-rehearsal-check.log)"
else
  grep -E "^■" /tmp/code-rehearsal-check.log | sed 's/  \[.*\]//' | head -20
  echo "✔ 채점 엔진 정상"
fi

say "5/6 실행 스크립트 준비"
chmod +x scripts/*.sh

say "6/6 윈도우 바탕화면 실행 아이콘"
if [ $SHORTCUT -eq 1 ] && command -v powershell.exe >/dev/null 2>&1 && [ -n "${WSL_DISTRO_NAME:-}" ]; then
  DESKTOP_WIN="$(powershell.exe -NoProfile -Command '[Environment]::GetFolderPath("Desktop")' | tr -d '\r')"
  STARTUP_WIN="$(powershell.exe -NoProfile -Command '[Environment]::GetFolderPath("Startup")' | tr -d '\r')"
  DESKTOP="$(wslpath -u "$DESKTOP_WIN")"
  STARTUP="$(wslpath -u "$STARTUP_WIN")"
  make_vbs() { # $1: 파일 경로, $2: 브라우저 열기(1/0)
    sed -e "s|__DISTRO__|${WSL_DISTRO_NAME}|g" -e "s|__REPO__|${REPO}|g" -e "s|__OPEN__|$2|g" \
      scripts/windows/launcher.vbs.template | sed 's/$/\r/' > "$1"
  }
  make_vbs "$DESKTOP/코드 리허설.vbs" 1
  echo "바탕화면에 '코드 리허설' 아이콘을 만들었습니다: $DESKTOP_WIN"
  if [ $AUTOSTART -eq 1 ]; then
    make_vbs "$STARTUP/code-rehearsal-autostart.vbs" 0
    echo "윈도우 로그인 시 채점기가 자동으로 시작됩니다: $STARTUP_WIN"
  fi
else
  echo "(윈도우 WSL이 아니거나 --no-shortcut: 건너뜀. ./scripts/start.sh 로 실행하세요.)"
fi

printf '\n\033[1;32m설치 완료!\033[0m\n'
echo "  실행: 바탕화면의 '코드 리허설' 더블클릭  (또는 ./scripts/start.sh 실행 후 브라우저에서 http://localhost:7878)"
echo "  종료: ./scripts/stop.sh  (또는 PowerShell에서 wsl --shutdown)"
