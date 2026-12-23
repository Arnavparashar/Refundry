from fastapi import FastAPI

from refundry.core.openapi import build_schema, render_schema
from refundry.manage import OPENAPI_FILE

OPERATIONS = {
    "login": ("post", "/api/v1/auth/login"),
    "logout": ("post", "/api/v1/auth/logout"),
    "getSession": ("get", "/api/v1/auth/me"),
    "listCases": ("get", "/api/v1/cases"),
    "createCase": ("post", "/api/v1/cases"),
    "getCase": ("get", "/api/v1/cases/{case_id}"),
    "startCase": ("post", "/api/v1/cases/{case_id}/start"),
    "linkPayment": ("post", "/api/v1/cases/{case_id}/payment"),
    "enterDemo": ("post", "/api/v1/auth/demo"),
    "listCaseEvents": ("get", "/api/v1/cases/{case_id}/events"),
    "searchPayments": ("get", "/api/v1/payments"),
    "getPayment": ("get", "/api/v1/payments/{payment_id}"),
    "healthLive": ("get", "/health/live"),
    "healthReady": ("get", "/health/ready"),
}
PUBLIC = {"login", "enterDemo", "healthLive", "healthReady"}


def test_committed_file_is_current(app: FastAPI) -> None:
    assert OPENAPI_FILE.read_bytes() == render_schema(app).encode(), (
        "openapi.json is stale. Run: uv run python -m refundry.manage openapi"
    )


def test_operations_security_and_errors(app: FastAPI) -> None:
    schema = build_schema(app)
    found = {
        operation["operationId"]: (method, path)
        for path, methods in schema["paths"].items()
        for method, operation in methods.items()
    }
    assert found == OPERATIONS

    for name, (method, path) in OPERATIONS.items():
        operation = schema["paths"][path][method]
        signed_in = name not in PUBLIC
        assert ("security" in operation) == signed_in, name
        headers = [p["name"] for p in operation.get("parameters", []) if p["in"] == "header"]
        assert headers == (["X-CSRF-Token"] if signed_in and method == "post" else []), name
        for status, response in operation["responses"].items():
            if int(status) >= 400:
                assert response["content"]["application/json"]["schema"] == {
                    "$ref": "#/components/schemas/ErrorResponse"
                }, name
    assert "HTTPValidationError" not in schema["components"]["schemas"]
