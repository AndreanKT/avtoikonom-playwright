"""
API-layer security tests.

Covers SQL injection via request payloads, authentication bypass attempts,
and mass-assignment protection.  Uses Playwright's APIRequestContext so no
extra HTTP library is required.
"""
from __future__ import annotations

import json
import pytest
from playwright.sync_api import APIRequestContext

from config.settings import settings
from utils.constants import HTTPStatus
from utils.logger import AppLogger

log = AppLogger("test_security_api")

_PARTNERS_BASE_ENDPOINT = f"{settings.API_BASE_URL}/admin/partner"
_PARTNERS_LIST_ENDPOINT = f"{settings.API_BASE_URL}/admin/partner/0/10"

_SQL_UNION = "' UNION SELECT 1,2,3,4,5 --"
_SQL_STACKED = "name'; INSERT INTO users(email) VALUES('pwned@evil.com'); --"
_SQL_BLIND = "'; WAITFOR DELAY '0:0:5'; --"

_SAFE_ACCEPTED_STATUSES = {
    HTTPStatus.BAD_REQUEST,
    HTTPStatus.UNAUTHORIZED,
    HTTPStatus.FORBIDDEN,
    HTTPStatus.UNPROCESSABLE,
}


@pytest.mark.security
@pytest.mark.api
class TestSQLInjectionAPI:

    def test_sec_api_001_sql_union_in_name_payload(
        self, api_context: APIRequestContext
    ):
        """TC-SEC-API-001: UNION SELECT in name must return 400/422, not 500."""
        log.info("TC-SEC-API-001: SQL UNION injection in name")
        payload = {
            "name": _SQL_UNION,
            "type": "Сервиз",
            "phone": "0888000011",
        }
        response = api_context.post(
            _PARTNERS_BASE_ENDPOINT,
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},        )
        assert response.status != 500, (
            "SQL UNION injection caused a 500 — possible unparameterised query"
        )
        assert response.status in _SAFE_ACCEPTED_STATUSES, (
            f"Unexpected status {response.status} for UNION injection payload"
        )

    def test_sec_api_002_sql_stacked_queries_in_name(
        self, api_context: APIRequestContext
    ):
        """TC-SEC-API-002: Stacked-query injection in name must not execute a second statement."""
        log.info("TC-SEC-API-002: SQL stacked queries in name")
        payload = {
            "name": _SQL_STACKED,
            "type": "Сервиз",
            "phone": "0888000022",
        }
        response = api_context.post(
            _PARTNERS_BASE_ENDPOINT,
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},        )
        assert response.status != 500, (
            "Stacked-query injection caused a 500 — unparameterised query suspected"
        )
        assert response.status in _SAFE_ACCEPTED_STATUSES, (
            f"Unexpected status {response.status} for stacked-query payload"
        )

    def test_sec_api_003_sql_injection_in_phone_field(
        self, api_context: APIRequestContext
    ):
        """TC-SEC-API-003: SQL injection in phone field must return 400/422, not 500."""
        log.info("TC-SEC-API-003: SQL injection in phone field")
        payload = {
            "name": "SQLi Phone Test",
            "type": "Сервиз",
            "phone": _SQL_BLIND,
        }
        response = api_context.post(
            _PARTNERS_BASE_ENDPOINT,
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},        )
        assert response.status != 500, (
            "SQL injection in phone field caused a 500"
        )
        assert response.status in _SAFE_ACCEPTED_STATUSES, (
            f"Unexpected status {response.status} for phone SQLi payload"
        )


@pytest.mark.security
@pytest.mark.api
class TestAuthBypass:

    def test_sec_api_004_no_credentials_returns_401(self, browser):
        """TC-SEC-API-004: A request with no auth must be rejected with 401 or 403."""
        log.info("TC-SEC-API-004: no credentials")
        ctx = browser.new_context(base_url=settings.API_BASE_URL)
        response = ctx.request.get(_PARTNERS_LIST_ENDPOINT)
        ctx.close()
        assert response.status in {HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN}, (
            f"Expected 401/403 for unauthenticated request, got {response.status}"
        )

    def test_sec_api_005_forged_bearer_token_rejected(self, browser):
        """TC-SEC-API-005: A forged alg:none JWT must be rejected with 401 or 403."""
        log.info("TC-SEC-API-005: forged bearer token (alg=none)")
        ctx = browser.new_context(base_url=settings.API_BASE_URL)
        response = ctx.request.get(
            _PARTNERS_LIST_ENDPOINT,
            # alg:none unsigned token — common JWT bypass
            headers={"Authorization": "Bearer eyJhbGciOiJub25lIn0.eyJzdWIiOiJhZG1pbiIsInJvbGUiOiJhZG1pbiJ9."},
        )
        ctx.close()
        assert response.status in {HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN}, (
            f"Expected 401/403 for forged bearer token, got {response.status}"
        )

    def test_sec_api_006_empty_bearer_token_rejected(self, browser):
        """TC-SEC-API-006: An empty Authorization header must be rejected."""
        log.info("TC-SEC-API-006: empty bearer token")
        ctx = browser.new_context(base_url=settings.API_BASE_URL)
        response = ctx.request.get(
            _PARTNERS_LIST_ENDPOINT,
            headers={"Authorization": "Bearer "},
        )
        ctx.close()
        assert response.status in {HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN}, (
            f"Expected 401/403 for empty bearer token, got {response.status}"
        )


@pytest.mark.security
@pytest.mark.api
class TestMassAssignment:

    def test_sec_api_007_privileged_fields_not_reflected(
        self, api_context: APIRequestContext
    ):
        """TC-SEC-API-007: Privileged fields in POST payload must not be persisted or reflected."""
        log.info("TC-SEC-API-007: mass assignment — privileged fields")
        payload = {
            "name": "Mass Assignment Test",
            "type": "Сервиз",
            "phone": "0888000033",
            "is_admin": True,
            "role": "superuser",
            "permissions": ["delete_all", "admin"],
        }
        response = api_context.post(
            _PARTNERS_BASE_ENDPOINT,
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},        )
        assert response.status != 500, (
            "Mass assignment payload caused a 500 — unhandled extra fields"
        )
        if response.status in {HTTPStatus.OK, HTTPStatus.CREATED}:
            body = response.json()
            assert body.get("is_admin") is not True, (
                "is_admin=True reflected in response — mass assignment vulnerability"
            )
            assert body.get("role") != "superuser", (
                "role='superuser' reflected in response — mass assignment vulnerability"
            )

    def test_sec_api_008_client_supplied_id_ignored(
        self, api_context: APIRequestContext
    ):
        """TC-SEC-API-008: An explicit id in POST payload must not override the server-assigned ID."""
        log.info("TC-SEC-API-008: mass assignment — id field override")
        payload = {
            "id": 1,
            "name": "ID Override Test",
            "type": "Сервиз",
            "phone": "0888000044",
        }
        response = api_context.post(
            _PARTNERS_BASE_ENDPOINT,
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},        )
        assert response.status != 500, "ID override in payload caused a 500"
        if response.status in {HTTPStatus.OK, HTTPStatus.CREATED}:
            body = response.json()
            assert body.get("id") != 1, (
                "Server returned id=1 — client-supplied ID was accepted (mass assignment)"
            )
