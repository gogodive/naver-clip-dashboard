"""맥 경고창 — 키체인·노션과 무관한 마지막 경보 통로.

노션 콜아웃은 키체인의 토큰이 있어야 갱신된다. 키체인이 초기화되면 경보 통로도
같이 죽어서 콜아웃이 마지막 ✅ 에 멈춘 채 아무도 모르게 된다(2026-09 실제로 일주일간 발생).
그래서 비밀값이 전혀 필요 없는 경보를 하나 더 둔다.

배너 알림(display notification)이 아니라 경고창(display alert)을 쓴다. 배너는
'스크립트 편집기' 이름으로 나가는데, 그 앱의 알림 권한이 등록돼 있지 않으면 성공을
반환하고도 소리 없이 버려진다(2026-11-30 확인 — 석 달간 한 번도 안 보였다).
경고창은 권한이 필요 없고, 확인을 누를 때까지 화면에 남는다.
"""

from __future__ import annotations

import subprocess

ALERT_SECONDS = 86400   # 하루 안에 안 닫으면 저절로 닫는다 — 다음 날 경고와 쌓이지 않게


def _q(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def mac(title: str, message: str) -> bool:
    """화면 가운데 경고창을 띄운다. 띄우기 시작했으면 True(예외를 던지지 않는다).

    경고창은 닫힐 때까지 osascript 가 기다리므로 분리해서 띄운다. 새 세션으로 띄워야
    launchd 가 작업 종료 시 프로세스 그룹을 정리할 때 같이 죽지 않는다.
    """
    script = (f'display alert "{_q(title)}" message "{_q(message)}" '
              f'as critical giving up after {ALERT_SECONDS}')
    try:
        subprocess.Popen(["osascript", "-e", script],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    except OSError:
        return False
    return True
