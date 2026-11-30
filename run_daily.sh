#!/bin/bash
# 매일 05:00 launchd 가 실행한다. 수집 → 렌더 → 커밋 → 푸시.
# 세션이 만료돼도 중단하지 않는다 — 대시보드에 경고 배너를 띄운 채로 배포한다.
set -uo pipefail

cd "$(dirname "$0")" || exit 1
mkdir -p logs

# NOTION_TOKEN 등 (git 에 올라가지 않는 파일)
[ -f .env ] && set -a && . ./.env && set +a

# 파이썬 바깥에서 보내는 경보 — 파이썬이 아예 안 켜질 때도 경고창이 떠야 한다.
# (src/notify.py 는 파이썬 안에 있어서 venv 가 깨지면 같이 죽는다)
# 배너 알림은 권한이 없으면 소리 없이 버려지므로 경고창을 쓴다. 창이 닫힐 때까지
# 기다리지 않도록 뒤로 보낸다 — plist 의 AbandonProcessGroup 덕에 작업이 끝나도 남는다.
alert() {
  osascript -e "display alert \"🚨 네이버 클립 대시보드\" message \"$1\" as critical giving up after 86400" >/dev/null 2>&1 &
}

venv_ok() { .venv/bin/python -c "import requests, yaml, jinja2, playwright" >/dev/null 2>&1; }

echo "===== $(date '+%Y-%m-%d %H:%M:%S') 시작 ====="

# Homebrew 가 파이썬을 올리면 .venv 의 파이썬 링크가 끊긴다.
# 2026-10-28 ~ 11-30 한 달 넘게 이것 때문에 exit 127 로 멈춰 있었고 아무 경보도 없었다.
if ! venv_ok; then
  echo "경고: 파이썬 실행 환경이 깨져 있어 다시 만듭니다 ($(python3 --version 2>&1))"
  rm -rf .venv \
    && python3 -m venv .venv \
    && .venv/bin/pip install -q -r requirements.txt \
    && .venv/bin/playwright install chromium >/dev/null 2>&1
fi
if ! venv_ok; then
  echo "오류: 파이썬 실행 환경 복구 실패 — 수집을 건너뜁니다"
  alert "파이썬 실행 환경이 깨져 오늘 수집을 못 했습니다. logs/launchd.out 확인"
  exit 1
fi

.venv/bin/python -m src.main
STATUS=$?
if [ $STATUS -eq 2 ]; then
  echo "경고: 세션이 만료된 계정이 있습니다 — setup_login 이 필요합니다"
elif [ $STATUS -ne 0 ]; then
  echo "오류: 수집 실패 (exit $STATUS) — 커밋을 건너뜁니다"
  alert "수집이 실패했습니다 (exit $STATUS). logs/launchd.err 확인"
  exit $STATUS
fi

git add data docs
if git diff --cached --quiet; then
  echo "변경 없음 — 커밋 건너뜀"
else
  git commit -m "chore: 일일 데이터 갱신 $(date '+%Y-%m-%d')" || true
fi

# --autostash: 손대다 만 소스 변경이 있어도 일일 갱신은 막히지 않는다
git pull --rebase --autostash origin main && git push origin main
echo "===== $(date '+%Y-%m-%d %H:%M:%S') 완료 (exit $STATUS) ====="
exit $STATUS
