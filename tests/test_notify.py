import logging

from app.services import notify


class AlwaysFails:
    def __init__(self):
        self.calls = 0

    def send(self, submission_id, widget_id):
        self.calls += 1
        raise ConnectionError("mail server unreachable (forced)")


def test_retries_then_alerts_and_never_raises(monkeypatch, caplog):
    sender = AlwaysFails()
    monkeypatch.setattr(notify, "sender", sender)
    monkeypatch.setattr(notify.config, "NOTIFY_MAX_ATTEMPTS", 3)
    monkeypatch.setattr(notify.config, "NOTIFY_BACKOFF_SECONDS", 1.0)
    sleeps = []

    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        result = notify.notify_with_retries(26, "w_test", sleep=sleeps.append)

    assert result is False
    assert sender.calls == 3
    assert sleeps == [1.0, 2.0]
    assert "ALERT: notification permanently failed for submission 26" in caplog.text