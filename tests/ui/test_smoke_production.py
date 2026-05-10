"""
Smoke tests — safe to run against production.

These tests are purely read-only (no partner is created or deleted) and cover
the minimal set of interactions needed to verify the app is alive after a
deployment.

Tag: @pytest.mark.smoke
"""
from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect

from config.settings import settings
from pages.login_page import LoginPage
from pages.partners_page import PartnersPage
from utils.logger import AppLogger

log = AppLogger("test_smoke_production")


@pytest.mark.smoke
@pytest.mark.ui
class TestSmokeProduction:

    def test_smoke_001_login_page_renders(self, fresh_page: Page):
        """TC-SMOKE-001: The /login page must render the email and password inputs."""
        log.info("TC-SMOKE-001: login page renders")
        login_page = LoginPage(fresh_page)
        login_page.open()
        login_page.expect_page_loaded()

    def test_smoke_002_login_succeeds_and_redirects(self, fresh_page: Page):
        """TC-SMOKE-002: Valid credentials must navigate away from /login."""
        log.info("TC-SMOKE-002: login succeeds")
        login_page = LoginPage(fresh_page)
        login_page.open().login(settings.USER_EMAIL, settings.USER_PASSWORD)
        fresh_page.wait_for_url(lambda url: "login" not in url, timeout=15_000)
        assert "login" not in fresh_page.url, f"Still on login after auth: {fresh_page.url}"

    def test_smoke_003_partners_page_loads(self, authenticated_page: Page):
        """TC-SMOKE-003: /partners must load without a JS error or redirect to login."""
        log.info("TC-SMOKE-003: /partners page loads")
        authenticated_page.goto(f"{settings.BASE_URL}/partners")
        authenticated_page.wait_for_load_state("networkidle")
        assert "login" not in authenticated_page.url, (
            "Redirected to login — session may have expired"
        )
        assert "partners" in authenticated_page.url

    def test_smoke_004_create_partner_button_visible(self, authenticated_page: Page):
        """TC-SMOKE-004: 'Нов партньор' button must be visible on /partners."""
        log.info("TC-SMOKE-004: create partner button visible")
        partners = PartnersPage(authenticated_page)
        # smoke_003 вече е на /partners — директна проверка
        expect(partners.create_button).to_be_visible(timeout=10_000)

    def test_smoke_005_create_form_opens(self, authenticated_page: Page):
        """TC-SMOKE-005: Clicking 'Нов партньор' must open the create form."""
        log.info("TC-SMOKE-005: create form opens")
        partners = PartnersPage(authenticated_page)
        partners.open_create_form()
        expect(partners.name_input).to_be_visible()

    def test_smoke_006_logout_redirects_to_login(self, browser):
        """TC-SMOKE-006: Logout must end the session and redirect to /login.

        Uses its own isolated browser context so it does not invalidate the
        shared session used by other tests.
        """
        log.info("TC-SMOKE-006: logout redirects to login")
        ctx = browser.new_context(
            viewport={"width": 1440, "height": 900},
            base_url=settings.BASE_URL,
        )
        page = ctx.new_page()
        page.set_default_timeout(settings.DEFAULT_TIMEOUT)

        LoginPage(page).open().login(settings.USER_EMAIL, settings.USER_PASSWORD)
        page.wait_for_url(lambda url: "login" not in url, timeout=15_000)

        PartnersPage(page).logout()
        page.wait_for_url(lambda url: "login" in url, timeout=10_000)

        assert "login" in page.url, f"Expected /login after logout, got: {page.url}"
        ctx.close()