"""
UI-layer security tests.
"""
from __future__ import annotations

import pytest
from playwright.sync_api import Page, Dialog, expect

from config.settings import settings
from pages.partners_page import PartnersPage
from utils.constants import HTTPStatus
from utils.helpers import unique_name
from utils.logger import AppLogger

log = AppLogger("test_security_ui")

_XSS_SCRIPT = "<script>window.__xss_fired=1;alert('XSS')</script>"
_XSS_IMG = "<img src=x onerror=\"window.__xss_fired=1;alert('XSS')\">"
_SQL_PAYLOAD = "'; DROP TABLE partners; --"
_SQL_UNION = "' UNION SELECT 1,2,3,4 --"
_SERVICE = "Смяна на масло"


class _AlertTracker:
    """Registers a dialog handler on the page and records any alert messages."""

    def __init__(self, page: Page) -> None:
        self._fired: list[str] = []
        page.on("dialog", self._handler)

    def _handler(self, dialog: Dialog) -> None:
        self._fired.append(dialog.message)
        dialog.dismiss()

    @property
    def was_triggered(self) -> bool:
        return bool(self._fired)


@pytest.mark.security
@pytest.mark.ui
@pytest.mark.partners
class TestXSSPrevention:

    def test_sec_ui_001_xss_script_tag_not_executed(
        self, partners_page: PartnersPage, authenticated_page: Page
    ):
        """TC-SEC-UI-001: A <script> XSS payload in the name must be stored as text, not executed."""
        log.info("TC-SEC-UI-001: XSS script tag in name field")
        tracker = _AlertTracker(authenticated_page)
        name = unique_name("XSS") + " " + _XSS_SCRIPT

        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name[:255])
            .select_type("Сервиз")
            .select_services([_SERVICE])
            .fill_phone("0888000001")
            .submit()
        )

        assert not tracker.was_triggered, "alert() was triggered — XSS script executed in name field"
        js_fired = authenticated_page.evaluate("() => window.__xss_fired")
        assert not js_fired, "window.__xss_fired set — XSS script executed"
        partners_page.cancel_form()

    def test_sec_ui_002_xss_img_onerror_not_executed(
        self, partners_page: PartnersPage, authenticated_page: Page
    ):
        """TC-SEC-UI-002: An img-onerror XSS payload in description must not execute."""
        log.info("TC-SEC-UI-002: XSS img onerror in description field")
        tracker = _AlertTracker(authenticated_page)

        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(unique_name("XSS Img"))
            .select_type("Сервиз")
            .select_services([_SERVICE])
            .fill_phone("0888000002")
            .fill_description(_XSS_IMG)
            .submit()
        )

        assert not tracker.was_triggered, "alert() was triggered — XSS img onerror executed"
        js_fired = authenticated_page.evaluate("() => window.__xss_fired")
        assert not js_fired, "window.__xss_fired set — XSS img onerror executed"
        partners_page.cancel_form()


@pytest.mark.security
@pytest.mark.ui
@pytest.mark.partners
class TestSQLInjectionUI:

    def test_sec_ui_003_sql_drop_table_in_name(
        self, partners_page: PartnersPage, authenticated_page: Page
    ):
        """TC-SEC-UI-003: SQL DROP TABLE payload in name must not cause a 500 or DB error."""
        log.info("TC-SEC-UI-003: SQL injection (DROP TABLE) in name field")
        name = unique_name("SQLi") + " " + _SQL_PAYLOAD

        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name[:255])
            .select_type("Сервиз")
            .select_services([_SERVICE])
            .fill_phone("0888000003")
            .submit()
        )

        assert "500" not in authenticated_page.url, "Server error page after SQL injection in name"
        assert "error" not in authenticated_page.title().lower(), "Error page title detected after SQL payload"
        partners_page.cancel_form()

    def test_sec_ui_004_sql_union_in_name(
        self, partners_page: PartnersPage, authenticated_page: Page
    ):
        """TC-SEC-UI-004: UNION-based SQL injection in name field must be handled gracefully."""
        log.info("TC-SEC-UI-004: SQL UNION injection in name field")
        name = unique_name("SQLi Union") + " " + _SQL_UNION

        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name[:255])
            .select_type("Сервиз")
            .select_services([_SERVICE])
            .fill_phone("0888000004")
            .submit()
        )

        assert "500" not in authenticated_page.url, "Server error page after UNION SQL injection"
        partners_page.cancel_form()


@pytest.mark.security
@pytest.mark.ui
class TestIDOR:

    def test_sec_ui_005_idor_direct_partner_id_0(self, authenticated_page: Page):
        """TC-SEC-UI-005: Navigating to /partners/0/edit must not render a real edit form."""
        log.info("TC-SEC-UI-005: IDOR test — direct URL /partners/0/edit")
        authenticated_page.goto(f"{settings.BASE_URL}/partners/0/edit")
        authenticated_page.wait_for_load_state("networkidle")

        current_url = authenticated_page.url
        form_visible = authenticated_page.locator(
            'input[placeholder*="партньор"]'
        ).is_visible()
        assert not form_visible or "0" not in current_url, "IDOR: edit form rendered for partner ID 0"

    @pytest.mark.xfail(
        reason="Known bug BUG-SEC-006: No clickjacking protection at browser level",
        strict=True,
    )
    def test_sec_ui_006_clickjacking_x_frame_options_present(self, fresh_page: Page):
        """TC-SEC-UI-006: The app login response must include X-Frame-Options or CSP frame-ancestors."""
        log.info("TC-SEC-UI-006: Clickjacking protection header check")
        captured: dict[str, str] = {}

        def _capture(response):
            if settings.BASE_URL in response.url and response.status < HTTPStatus.BAD_REQUEST:
                captured.update(response.headers)

        fresh_page.on("response", _capture)
        fresh_page.goto(f"{settings.BASE_URL}/login")
        fresh_page.wait_for_load_state("networkidle")

        xfo = captured.get("x-frame-options", "").upper()
        csp = captured.get("content-security-policy", "")

        has_protection = xfo in {"DENY", "SAMEORIGIN"} or "frame-ancestors" in csp
        assert has_protection, (
            f"No clickjacking protection found. X-Frame-Options='{xfo}', CSP='{csp[:120]}'"
        )