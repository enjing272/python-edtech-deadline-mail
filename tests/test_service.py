from src.edtech_service import DeadlineNotice, deliver_notice
from src.edtech_service import InfraiClient
from io import BytesIO
from urllib.error import HTTPError
from unittest.mock import Mock, call, patch


class FakeClient:
    def __init__(self, status):
        self.status = status
        self.sent = False

    def domain(self, domain):
        return {"ok": True, "data": {"verification": {"status": self.status}}}

    def send_deadline_notice(self, notice):
        self.sent = True
        return {"ok": True, "data": {"message_id": "msg-test"}}


def test_pending_domain_keeps_learner_email_unsent():
    client = FakeClient("pending")
    notice = DeadlineNotice("learner@example.com", "Lee", "Algebra", "2026-09-10")
    assert deliver_notice(client, notice, "school.example") == {
        "sent": False, "reason": "domain_pending", "domain_status": "pending"
    }
    assert client.sent is False


def test_verified_domain_returns_message_id():
    client = FakeClient("verified")
    result = deliver_notice(client, DeadlineNotice("a@b.test", "A", "Course", "tomorrow"), "school.example")
    assert result == {"sent": True, "message_id": "msg-test"}


def test_retry_after_uses_each_http_error_headers():
    errors = [
        HTTPError("https://api.infrai.cc/test", 429, "Too Many Requests",
                  {"Retry-After": delay}, BytesIO(b'{"ok": false}'))
        for delay in ("7", "3")
    ]
    response = Mock(status=200, headers={})
    response.read.return_value = b'{"ok": true, "data": {}}'
    with patch("src.edtech_service.urlopen", side_effect=[*errors, response]), \
            patch("src.edtech_service.time.sleep") as sleep:
        assert InfraiClient(api_key="test").domain("school.example")["ok"] is True
    assert sleep.call_args_list == [call(7.0), call(3.0)]
