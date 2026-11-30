import socket

from src import clipapi, notify


def test_wait_for_network_true_when_dns_resolves(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [("ok",)])
    assert clipapi.wait_for_network(timeout_s=1, interval_s=0)


def test_wait_for_network_retries_then_succeeds(monkeypatch):
    """절전에서 막 깨어나 DNS 가 늦게 붙는 경우 — 몇 번 실패 후 살아나야 한다."""
    calls = {"n": 0}

    def flaky(*a, **k):
        calls["n"] += 1
        if calls["n"] < 3:
            raise socket.gaierror(8, "nodename nor servname provided")
        return [("ok",)]

    monkeypatch.setattr(socket, "getaddrinfo", flaky)
    monkeypatch.setattr(clipapi.time, "sleep", lambda s: None)
    assert clipapi.wait_for_network(timeout_s=60, interval_s=0)
    assert calls["n"] == 3


def test_wait_for_network_gives_up(monkeypatch):
    def dead(*a, **k):
        raise socket.gaierror(8, "down")

    monkeypatch.setattr(socket, "getaddrinfo", dead)
    monkeypatch.setattr(clipapi.time, "sleep", lambda s: None)
    assert not clipapi.wait_for_network(timeout_s=0, interval_s=0)


def test_notify_uses_alert_dialog_not_banner(monkeypatch):
    """배너(display notification)는 '스크립트 편집기' 알림 권한이 없으면 성공을 반환하고도
    소리 없이 버려진다(2026-11-30 확인). 권한이 필요 없는 경고창으로 띄워야 한다."""
    seen = {}

    def fake_popen(cmd, **k):
        seen["cmd"] = cmd
        seen["kw"] = k

    monkeypatch.setattr(notify.subprocess, "Popen", fake_popen)
    assert notify.mac('제목 "A"', '본문 "B" \\ 끝')
    script = seen["cmd"][2]
    assert script.startswith("display alert")
    assert "display notification" not in script
    assert "giving up after" in script            # 무한정 떠 있지 않게
    assert '\\"A\\"' in script and '\\"B\\"' in script
    # 창이 닫힐 때까지 기다리면 수집이 멈춘다 — 분리해서 띄우고, 부모가 끝나도 살아남아야 한다
    assert seen["kw"].get("start_new_session") is True


def test_notify_never_raises(monkeypatch):
    def boom(*a, **k):
        raise OSError("osascript 없음")

    monkeypatch.setattr(notify.subprocess, "Popen", boom)
    assert notify.mac("t", "m") is False
