import json
import logging

from app.core.logging import JsonLogFormatter


def test_json_log_formatter_includes_request_fields() -> None:
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="event_booking.http",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="http_request",
        args=(),
        exc_info=None,
    )
    record.request_id = "req-abc"
    record.method = "GET"
    record.path = "/health"
    record.status_code = 200
    record.duration_ms = 1.25

    parsed = json.loads(formatter.format(record))

    assert parsed["level"] == "INFO"
    assert parsed["message"] == "http_request"
    assert parsed["request_id"] == "req-abc"
    assert parsed["method"] == "GET"
    assert parsed["path"] == "/health"
    assert parsed["status_code"] == 200
    assert parsed["duration_ms"] == 1.25
