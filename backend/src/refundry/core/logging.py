"""JSON logs, one object per line."""

import json
import logging
import traceback
from datetime import UTC, datetime
from typing import Any


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            **getattr(record, "fields", {}),
        }
        if record.exc_info and record.exc_info[0]:
            entry |= describe_exception(record.exc_info[1])
        return json.dumps(entry, ensure_ascii=False)


def describe_exception(exc: BaseException | None) -> dict[str, str]:
    """An exception's text can hold submitted data, so only its type and last calls are given."""
    return {
        "error": type(exc).__name__,
        "stack": "".join(traceback.format_tb(exc.__traceback__, limit=-10)) if exc else "",
    }


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    for name in ("refundry", "uvicorn"):
        logger = logging.getLogger(name)
        logger.handlers = [handler]
        logger.setLevel(logging.INFO)
    # Uvicorn's own request line includes the query string. RequestIdMiddleware writes ours.
    access = logging.getLogger("uvicorn.access")
    access.handlers = []
    access.propagate = False
