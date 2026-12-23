import json
from typing import Any

from fastapi import FastAPI


def build_schema(app: FastAPI) -> dict[str, Any]:
    """FastAPI's schema without its default 422, whose shape this API never returns."""
    schema = app.openapi()
    for path in schema["paths"].values():
        for operation in path.values():
            if "HTTPValidationError" in json.dumps(operation["responses"].get("422")):
                del operation["responses"]["422"]
    for name in ("HTTPValidationError", "ValidationError"):
        schema["components"]["schemas"].pop(name, None)
    return schema


def render_schema(app: FastAPI) -> str:
    return json.dumps(build_schema(app), indent=2, ensure_ascii=False) + "\n"
