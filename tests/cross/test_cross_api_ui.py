"""
Cross-layer consistency tests.
"""
from __future__ import annotations

import json
import time
import pytest
from playwright.sync_api import Page, APIRequestContext, expect

from config.settings import settings
from pages.partners_page import PartnersPage
from utils.constants import HTTPStatus
from utils.helpers import unique_name, random_contact_name, random_description
from utils.schemas import PartnerListResponse
from utils.logger import AppLogger

log = AppLogger("test_cross_api_ui")

_PARTNERS_LIST_ENDPOINT = f"{settings.API_BASE_URL}/admin/partner/0/10"
_PARTNERS_BASE_ENDPOINT = f"{settings.API_BASE_URL}/admin/partner"
_SUBSCRIPTION = "Automation Subscription Tier 60721"
_ADDRESS = "Sofia, Bulgaria"
_SERVICE = "Смяна на масло"


@pytest.mark.cross
class TestCrossApiUI:

    def test_cross_001_partner_created_via_ui_visible_in_api_list(
        self,
        partners_page: PartnersPage,
        api_context: APIRequestContext,
    ):
        """TC-CROSS-001: A partner created through the UI must appear in GET /api/partners."""
        name = unique_name("Cross UI→API")
        log.info("TC-CROSS-001: creating '%s' via UI", name)

        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services([_SERVICE])
            .select_subscription(_SUBSCRIPTION)
            .fill_address(_ADDRESS)
            .fill_phone("0888100001")
            .fill_contact_name(random_contact_name())
            .fill_description(random_description())
            .upload_image("logo.png")
            .save_image()
            .submit()
        )
        partners_page.expect_partner_visible(name)

        log.info("TC-CROSS-001: verifying via API")
        resp = api_context.get(_PARTNERS_LIST_ENDPOINT)
        assert resp.ok, f"API list returned {resp.status}"
        body = resp.json()
        items = body.get("data", body) if isinstance(body, dict) else body
        api_names = [str(p.get("name", "")) for p in items]

        assert any(name in n for n in api_names), (
            f"Partner '{name}' created via UI not found in API list. "
            f"API returned: {api_names[:10]}"
        )

    def test_cross_002_api_total_not_less_than_ui_visible_rows(
            self,
            partners_page: PartnersPage,
            api_context: APIRequestContext,
    ):
        log.info("TC-CROSS-002: comparing API total vs UI row count")

        resp = api_context.get(_PARTNERS_LIST_ENDPOINT)
        assert resp.ok, f"API request failed: {resp.status}"
        body = resp.json()

        if isinstance(body, dict):
            pagination = body.get("pagination") or {}
            api_total = pagination.get("total") or len(body.get("data", []))
        else:
            api_total = len(body)

        partners_page.open_via_sidebar()  # ← вместо navigate()
        ui_rows = partners_page.page.locator("tbody tr").count()

        log.info("API total=%d, UI visible rows=%d", api_total, ui_rows)
        assert ui_rows <= api_total, (
            f"UI renders {ui_rows} rows but API reports only {api_total} total"
        )

    def test_cross_003_same_session_valid_for_ui_and_api(
        self,
        authenticated_page: Page,
        api_context: APIRequestContext,
    ):
        """TC-CROSS-003: The browser auth session must be valid for both UI navigation and API calls."""
        log.info("TC-CROSS-003: verifying session consistency")

        authenticated_page.goto(f"{settings.BASE_URL}/partners")
        authenticated_page.wait_for_load_state("networkidle")
        assert "login" not in authenticated_page.url, (
            "UI: redirected to login — session expired mid-suite"
        )

        resp = api_context.get(_PARTNERS_LIST_ENDPOINT)
        assert resp.ok, (
            f"API: returned {resp.status} with same session that works in browser"
        )

    def test_cross_004_ui_validation_rejects_what_api_also_rejects(
        self,
        partners_page: PartnersPage,
        api_context: APIRequestContext,
    ):
        """TC-CROSS-004: An empty-name payload must be rejected by both the UI and the API."""
        log.info("TC-CROSS-004: empty-name rejected at UI and API")

        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name("")
            .select_type("Сервиз")
            .submit()
        )
        partners_page.expect_any_validation_error()
        partners_page.cancel_form()

        payload = json.dumps({"name": "", "type": "Сервиз", "phone": "0888000099"})
        resp = api_context.post(
            _PARTNERS_BASE_ENDPOINT,
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        assert resp.status in {HTTPStatus.BAD_REQUEST, HTTPStatus.UNPROCESSABLE}, (
            f"API accepted empty name (status {resp.status}) "
            "even though UI correctly rejected it"
        )

    def test_cross_005_api_response_schema_matches_pydantic_model(
        self, api_context: APIRequestContext, response_threshold: int
    ):
        """TC-CROSS-005: The API list response must validate against PartnerListResponse within threshold."""
        log.info("TC-CROSS-005: schema + perf combined check")
        t0 = time.monotonic()
        resp = api_context.get(_PARTNERS_LIST_ENDPOINT)
        elapsed_ms = (time.monotonic() - t0) * 1000

        assert resp.ok, f"API returned {resp.status}"
        assert elapsed_ms < response_threshold, (
            f"API too slow: {elapsed_ms:.0f}ms > threshold {response_threshold}ms"
        )

        PartnerListResponse.model_validate(resp.json())

    def test_cross_006_api_partner_name_visible_in_ui_table(
        self,
        partners_page: PartnersPage,
        api_context: APIRequestContext,
    ):
        """TC-CROSS-006: The first partner returned by the API must be visible in the UI table."""
        log.info("TC-CROSS-006: API partner appears in UI table")

        resp = api_context.get(_PARTNERS_LIST_ENDPOINT)
        assert resp.ok, f"API returned {resp.status}"
        body = resp.json()
        items = body.get("data", body) if isinstance(body, dict) else body

        if not items:
            pytest.skip("No partners available to cross-validate")

        api_name: str = items[0].get("name", "")
        assert api_name, "First API partner has no name — cannot cross-validate"

        partners_page.open_via_sidebar()
        partners_page.page.wait_for_load_state("networkidle")

        expect(
            partners_page.page.get_by_text(api_name, exact=False)
        ).to_be_visible(timeout=10_000)