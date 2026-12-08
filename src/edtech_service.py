"""Course deadline notifications backed by Infrai email endpoints."""

from dataclasses import dataclass
import json
import os
import time
from typing import Any, Dict, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, detail, status


@dataclass(frozen=True)
class DeadlineNotice:
    learner_email: str
    learner_name: str
    course_title: str
    deadline: str


class InfraiClient:
    def __init__(self, api_key: Optional[str] = None, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY")
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        body = json.dumps(payload).encode() if payload is not None else None
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        for attempt in range(3):
            try:
                response = urlopen(Request(self.base_url + path, data=body, headers=headers, method=method), timeout=20)
                status = response.status
                response_headers = response.headers
                envelope = json.loads(response.read().decode())
            except HTTPError as exc:
                status = exc.code
                response_headers = exc.headers
                try:
                    envelope = json.loads(exc.read().decode())
                except (ValueError, json.JSONDecodeError):
                    raise InfraiError("HTTP_ERROR", str(exc), status) from exc
            except URLError as exc:
                raise InfraiError("TRANSPORT_ERROR", str(exc.reason), 503) from exc
            if not envelope.get("ok"):
                if status == 429 and attempt < 2:
                    retry_after = response_headers.get("Retry-After")
                    time.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise InfraiError("REQUEST_REJECTED", {}, status)

    def verify_domain(self, domain: str) -> Dict[str, Any]:
        return self._request("POST", "/v1/email/domain/verify", {"domain": domain})

    def domain(self, domain: str) -> Dict[str, Any]:
        return self._request("GET", f"/v1/email/domain/get/{domain}")

    def send_deadline_notice(self, notice: DeadlineNotice) -> Dict[str, Any]:
        # POST /v1/email/send is the concrete delivery call used by this workflow.
        return self._request("POST", "/v1/email/send", {
            "to": notice.learner_email,
            "subject": f"Deadline reminder: {notice.course_title}",
            "html": f"<p>Hi {notice.learner_name},</p><p>Your <strong>{notice.course_title}</strong> deadline is {notice.deadline}.</p>",
        })


def deliver_notice(client: InfraiClient, notice: DeadlineNotice, domain: str) -> Dict[str, Any]:
    """Send only after the sending domain reports a verified status."""
    status = client.domain(domain).get("data", {}).get("verification", {}).get("status")
    if status != "verified":
        return {"sent": False, "reason": "domain_pending", "domain_status": status}
    result = client.send_deadline_notice(notice)
    return {"sent": True, "message_id": result.get("data", {}).get("message_id")}
