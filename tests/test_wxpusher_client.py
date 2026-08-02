"""WxPusher 客户端重试逻辑测试（mock 网络调用）"""

from src.pushers.wxpusher_client import WxPusherClient


def test_send_message_success(monkeypatch):
    client = WxPusherClient()
    monkeypatch.setattr(
        "src.pushers.wxpusher_client.WxPusher.send_message",
        lambda **kwargs: {"success": True},
    )
    assert client.send_message("测试内容") is True


def test_send_message_retries_then_succeeds(monkeypatch):
    client = WxPusherClient()
    attempts = {"n": 0}

    def fake_send(**kwargs):
        attempts["n"] += 1
        if attempts["n"] < 3:
            return {"success": False, "msg": "失败"}
        return {"success": True}

    monkeypatch.setattr("src.pushers.wxpusher_client.WxPusher.send_message", fake_send)
    assert client.send_message("测试内容", retry_times=3, backoff_seconds=0) is True
    assert attempts["n"] == 3


def test_send_message_fails_after_all_retries(monkeypatch):
    client = WxPusherClient()
    attempts = {"n": 0}

    def fake_send(**kwargs):
        attempts["n"] += 1
        return {"success": False}

    monkeypatch.setattr("src.pushers.wxpusher_client.WxPusher.send_message", fake_send)
    assert client.send_message("测试内容", retry_times=3, backoff_seconds=0) is False
    assert attempts["n"] == 3
