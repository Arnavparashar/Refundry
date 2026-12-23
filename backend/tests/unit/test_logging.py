import json
import logging
import sys

import pytest
from fastapi.testclient import TestClient

from refundry.core.logging import JsonFormatter

SECRETS = ("hunter2", "rahul@simbank", "tok3n")


def test_one_line_per_request_without_its_contents(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    formatter = JsonFormatter()
    with caplog.at_level(logging.INFO, logger="refundry"):
        response = client.post(
            "/api/v1/cases/hunter2/payment?q=rahul@simbank",
            json={"payment_id": "hunter2"},
            headers={"Cookie": "refundry_session=tok3n"},
        )
        client.get("/hunter2")
    lines = [formatter.format(record) for record in caplog.records if record.name != "httpx"]
    assert not any(secret in line for secret in SECRETS for line in lines)
    first, second = (json.loads(line) for line in lines)
    assert first.pop("duration_ms") >= 0
    assert first.pop("time").endswith("+00:00")
    assert first == {
        "level": "INFO",
        "logger": "refundry.core.request_id",
        "message": "Request",
        "request_id": response.headers["X-Request-ID"],
        "method": "POST",
        "route": "/cases/{case_id}/payment",
        "status": 422,
    }
    assert (second["route"], second["status"]) == (None, 404)


def test_exception_text_is_left_out() -> None:
    try:
        raise ValueError("hunter2")
    except ValueError:
        record = logging.LogRecord("uvicorn", 40, "", 1, "Failed", (), sys.exc_info())
    entry = json.loads(JsonFormatter().format(record))
    assert entry["error"] == "ValueError"
    assert "test_logging.py" in entry["stack"]
    assert "Failed" in entry["message"]
