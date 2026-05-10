"""
API-layer tests.

Uses Playwright's built-in APIRequestContext (authenticated via Bearer JWT) so
no extra HTTP library is required.  Tests cover:
  - SQL injection via request payloads
  - Response schema validation (Pydantic)
  - Graceful handling of session expiry, invalid IDs, and malformed payloads
  - Response time threshold (performance smoke)
"""
from __future__ import annotations

import json
import time
import pytest
from playwright.sync_api import APIRequestContext

from config.settings import settings
from utils.constants import HTTPStatus
from utils.schemas import PartnerListResponse, PartnerSchema
from utils.logger import AppLogger

log = AppLogger("test_api")

_PARTNERS_LIST_ENDPOINT = f"{settings.API_BASE_URL}/admin/partner/0/10"
_PARTNERS_BASE_ENDPOINT = f"{settings.API_BASE_URL}/admin/partner"


@pytest.mark.api
class TestAPISchemaValidation:

    def test_api_001_partner_list_matches_schema(
        self, api_context: APIRequestContext, response_threshold: int
    ):
        """TC-API-001: GET /admin/partner/0/10 must return a body that validates against PartnerListResponse."""
        log.info("TC-API-001: GET /admin/partner/0/10 schema validation")
        t0 = time.monotonic()
        response = api_context.get(_PARTNERS_LIST_ENDPOINT)
        elapsed_ms = (time.monotonic() - t0) * 1000

        assert response.ok, f"Expected 2xx, got {response.status}"
        assert elapsed_ms < response_threshold, (
            f"Response too slow: {elapsed_ms:.0f}ms > threshold {response_threshold}ms"
        )

        body = response.json()
        PartnerListResponse.model_validate(body)

    def test_api_002_partner_detail_matches_schema(
        self, api_context: APIRequestContext
    ):
        """TC-API-002: GET /admin/partner/{uuid} must return a body validating against PartnerSchema."""
        log.info("TC-API-002: GET /admin/partner/{uuid} schema validation")

        list_resp = api_context.get(_PARTNERS_LIST_ENDPOINT)
        assert list_resp.ok, f"List request failed: {list_resp.status}"
        body = list_resp.json()

        items = body.get("data", body) if isinstance(body, dict) else body
        if not items:
            pytest.skip("No partners in the system to validate detail endpoint")

        partner_uuid = items[0]["uuid"]
        detail_resp = api_context.get(f"{_PARTNERS_BASE_ENDPOINT}/{partner_uuid}")
        assert detail_resp.ok, f"Detail request failed: {detail_resp.status}"

        PartnerSchema.model_validate(detail_resp.json())

    def test_api_003_response_time_within_threshold(
        self, api_context: APIRequestContext, response_threshold: int
    ):
        """TC-API-003: Partner list endpoint must respond within the configured threshold."""
        log.info("TC-API-003: response time check (threshold=%dms)", response_threshold)
        t0 = time.monotonic()
        response = api_context.get(_PARTNERS_LIST_ENDPOINT)
        elapsed_ms = (time.monotonic() - t0) * 1000

        log.info("Response time: %.0fms", elapsed_ms)
        assert elapsed_ms < response_threshold, (
            f"GET /admin/partner/0/10 took {elapsed_ms:.0f}ms — exceeds {response_threshold}ms threshold"
        )


@pytest.mark.api
class TestAPISecurityPayloads:

    def test_api_004_sql_injection_in_create_payload(
        self, api_context: APIRequestContext
    ):
        """TC-API-004: SQL injection in a POST payload must return 400/422, not 500."""
        log.info("TC-API-004: SQL injection in partner create payload")
        payload = {
            "name": "'; DROP TABLE partners; --",
            "type": "Сервиз",
            "phone": "0888000099",
        }
        response = api_context.post(
            _PARTNERS_BASE_ENDPOINT,
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},
        )
        assert response.status != 500, (
            "SQL injection caused a 500 Internal Server Error — "
            "possible unparameterised query"
        )
        assert response.status in {HTTPStatus.BAD_REQUEST, HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN, HTTPStatus.UNPROCESSABLE}, (
            f"Unexpected status {response.status} for SQL injection payload"
        )

    def test_api_005_malformed_json_payload_handled_gracefully(
        self, api_context: APIRequestContext
    ):
        """TC-API-005: Sending malformed JSON must return 400, not 500."""
        log.info("TC-API-005: malformed JSON payload")
        response = api_context.post(
            _PARTNERS_BASE_ENDPOINT,
            data="{name: missing quotes}",
            headers={"Content-Type": "application/json"},
        )
        assert response.status in {HTTPStatus.BAD_REQUEST, 415, HTTPStatus.UNPROCESSABLE}, (
            f"Expected 400/415/422 for malformed JSON, got {response.status}"
        )
        assert response.status != 500, "Malformed JSON caused 500 — no input sanitisation"


@pytest.mark.api
class TestAPIGracefulErrors:

    def test_api_006_invalid_partner_id_returns_404(
        self, api_context: APIRequestContext
    ):
        """TC-API-006: Requesting a non-existent partner UUID must return 404, not a server crash."""
        log.info("TC-API-006: invalid partner UUID (non-existent)")
        response = api_context.get(
            f"{_PARTNERS_BASE_ENDPOINT}/00000000-0000-0000-0000-000000000000",
        )
        assert response.status in {HTTPStatus.NOT_FOUND, HTTPStatus.BAD_REQUEST}, (
            f"Expected 404 for non-existent partner, got {response.status}"
        )
        assert response.status != 500, (
            "Non-existent partner UUID caused 500 — missing error handler"
        )

    def test_api_007_session_expiry_returns_401(self, browser):
        """TC-API-007: Requests without a Bearer token must return 401."""
        log.info("TC-API-007: expired session handling")
        ctx = browser.new_context(base_url=settings.API_BASE_URL)
        req_ctx = ctx.request
        response = req_ctx.get(_PARTNERS_LIST_ENDPOINT)
        ctx.close()

        assert response.status in {HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN}, (
            f"Expected 401/403 for unauthenticated request, got {response.status}"
        )
