import pytest
from fastapi import HTTPException, Response
from starlette.requests import Request
from src.server.app import (
    health_check,
    api_auth_status,
    api_auth_login,
    require_auth,
    LoginRequest,
    SESSION_COOKIE_NAME,
    _sign_session,
)

def _make_request(cookies: dict | None = None) -> Request:
    headers = []
    if cookies:
        cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
        headers.append((b"cookie", cookie_str.encode("latin-1")))
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": headers,
    }
    return Request(scope)

def test_health_check():
    assert health_check() == {"status": "ok"}

def test_auth_disabled_by_default(monkeypatch):
    monkeypatch.delenv("APP_PASSWORD", raising=False)
    req = _make_request()
    status = api_auth_status(req)
    assert status == {"auth_required": False, "authenticated": True}
    require_auth(req)  # Should not raise

def test_auth_required_and_login(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "my-secret-123")
    unauth_req = _make_request()

    assert api_auth_status(unauth_req) == {"auth_required": True, "authenticated": False}
    with pytest.raises(HTTPException) as exc:
        require_auth(unauth_req)
    assert exc.value.status_code == 401

    # Wrong password
    resp = Response()
    with pytest.raises(HTTPException) as exc_bad:
        api_auth_login(LoginRequest(password="wrong"), resp)
    assert exc_bad.value.status_code == 401

    # Correct password sets session cookie
    ok_resp = Response()
    res = api_auth_login(LoginRequest(password="my-secret-123"), ok_resp)
    assert res == {"success": True}

    signed = _sign_session("my-secret-123")
    auth_req = _make_request({SESSION_COOKIE_NAME: signed})
    assert api_auth_status(auth_req) == {"auth_required": True, "authenticated": True}
    require_auth(auth_req)  # Should not raise
