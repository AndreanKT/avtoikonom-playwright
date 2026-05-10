"""
Security header and authentication boundary tests.
"""
from __future__ import annotations

import pytest
from playwright.sync_api import Page
from urllib.parse import urlparse

from config.settings import settings
from pages.login_page import LoginPage
from utils.constants import HTTPStatus
from utils.logger import AppLogger

log = AppLogger("test_security_headers")

_LOGIN_URL = f"{settings.BASE_URL}/login"
_PARTNERS_URL = f"{settings.BASE_URL}/partners"
_DOMAIN = urlparse(settings.BASE_URL).hostname

_SESSION_PATTERNS = frozenset({"session", "token", "auth", "sid", "csrf", "access", "refresh"})


def _session_cookies(cookies: list[dict]) -> list[dict]:
    matched = [c for c in cookies if any(p in c["name"].lower() for p in _SESSION_PATTERNS)]
    return matched or cookies


def _response_headers_for(page: Page, url: str) -> dict[str, str]:
    captured: dict[str, str] = {}

    def _on_response(response):
        if url in response.url and not captured:
            captured.update(response.headers)

    page.on("response", _on_response)
    page.goto(url)
    page.wait_for_load_state("networkidle")
    return captured


@pytest.mark.security
@pytest.mark.api
class TestBrokenAuth:

    def test_sec_hdr_001_unauthenticated_access_redirects_to_login(
        self, fresh_page: Page
    ):
        """TC-SEC-HDR-001: Accessing /partners without a session must redirect to /login."""
        log.info("TC-SEC-HDR-001: unauthenticated access to /partners")
        fresh_page.goto(_PARTNERS_URL)
        fresh_page.wait_for_load_state("networkidle")
        assert "login" in fresh_page.url, (
            f"Expected redirect to /login, got: {fresh_page.url}"
        )

    def test_sec_hdr_002_invalid_bearer_token_rejected(self, browser):
        """TC-SEC-HDR-002: A request with a forged Authorization header must return 401 or 403."""
        log.info("TC-SEC-HDR-002: invalid bearer token")
        ctx = browser.new_context(base_url=settings.API_BASE_URL)
        response = ctx.request.get(
            f"{settings.API_BASE_URL}/admin/partner/0/10",
            headers={"Authorization": "Bearer invalid.token.value"},
        )
        ctx.close()
        assert response.status in {HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN}, (
            f"Expected 401/403 for invalid token, got {response.status}"
        )

    @pytest.mark.xfail(
        reason="Known bug BUG-SEC-001: No brute-force protection implemented",
        strict=True,
    )
    def test_sec_hdr_003_brute_force_lockout_after_repeated_failures(
        self, fresh_page: Page
    ):
        """TC-SEC-HDR-003: 6 consecutive failed logins must trigger rate-limiting or lockout."""
        log.info("TC-SEC-HDR-003: brute-force protection check (6 attempts)")
        login_page = LoginPage(fresh_page)
        login_page.open()

        final_status: int | None = None

        def _capture_status(response):
            nonlocal final_status
            if "login" in response.url and response.request.method == "POST":
                final_status = response.status

        fresh_page.on("response", _capture_status)

        for attempt in range(1, 7):
            log.debug("Brute-force attempt %d", attempt)
            login_page.login(f"attacker{attempt}@evil.com", "WrongPass123!")
            fresh_page.wait_for_timeout(500)

        rate_limited = final_status == HTTPStatus.TOO_MANY_REQUESTS
        captcha_visible = fresh_page.locator("[class*='captcha'], [class*='lockout']").is_visible()
        assert rate_limited or captcha_visible, (
            f"No brute-force protection detected after 6 failed logins. "
            f"Last POST status: {final_status}"
        )


@pytest.mark.security
@pytest.mark.api
class TestSecurityHeaders:

    @pytest.mark.xfail(
        reason="Known bug BUG-SEC-002: Missing X-Frame-Options header",
        strict=True,
    )
    def test_sec_hdr_004_x_frame_options_on_login(self, fresh_page: Page):
        """TC-SEC-HDR-004: The /login response must include X-Frame-Options or CSP frame-ancestors."""
        log.info("TC-SEC-HDR-004: X-Frame-Options on /login")
        headers = _response_headers_for(fresh_page, _LOGIN_URL)
        xfo = headers.get("x-frame-options", "").upper()
        csp = headers.get("content-security-policy", "")
        has_protection = xfo in {"DENY", "SAMEORIGIN"} or "frame-ancestors" in csp
        assert has_protection, (
            f"Clickjacking protection missing on /login. "
            f"X-Frame-Options='{xfo}', CSP snippet='{csp[:120]}'"
        )

    @pytest.mark.xfail(
        reason="Known bug BUG-SEC-003: Missing Strict-Transport-Security header",
        strict=True,
    )
    def test_sec_hdr_005_hsts_header_present(self, fresh_page: Page):
        """TC-SEC-HDR-005: The /login response must include Strict-Transport-Security."""
        log.info("TC-SEC-HDR-005: HSTS header check")
        headers = _response_headers_for(fresh_page, _LOGIN_URL)
        hsts = headers.get("strict-transport-security", "")
        assert hsts, "Strict-Transport-Security header missing on /login response"
        assert "max-age" in hsts.lower(), (
            f"HSTS header present but lacks max-age directive: '{hsts}'"
        )

    @pytest.mark.xfail(
        reason="Known bug BUG-SEC-004: Missing X-Content-Type-Options header",
        strict=True,
    )
    def test_sec_hdr_006_x_content_type_options_nosniff(self, fresh_page: Page):
        """TC-SEC-HDR-006: The /login response must include X-Content-Type-Options: nosniff."""
        log.info("TC-SEC-HDR-006: X-Content-Type-Options check")
        headers = _response_headers_for(fresh_page, _LOGIN_URL)
        xcto = headers.get("x-content-type-options", "")
        assert xcto.lower() == "nosniff", (
            f"Expected X-Content-Type-Options: nosniff, got: '{xcto}'"
        )


@pytest.mark.security
@pytest.mark.api
class TestSessionCookies:

    def _app_cookies(self, page: Page) -> list[dict]:
        return [c for c in page.context.cookies() if _DOMAIN in c.get("domain", "")]

    @pytest.mark.xfail(
        reason="Known bug BUG-SEC-005: __stripe_sid cookie missing HttpOnly flag",
        strict=True,
    )
    def test_sec_cookie_001_session_cookie_has_httponly(
        self, authenticated_page: Page
    ):
        """TC-SEC-COOKIE-001: Auth cookies must carry the HttpOnly flag."""
        log.info("TC-SEC-COOKIE-001: HttpOnly flag")
        cookies = self._app_cookies(authenticated_page)
        if not cookies:
            pytest.skip("No cookies found for the application domain")
        for cookie in _session_cookies(cookies):
            assert cookie.get("httpOnly"), (
                f"Cookie '{cookie['name']}' lacks HttpOnly — accessible via JavaScript"
            )

    def test_sec_cookie_002_session_cookie_has_secure_flag(
        self, authenticated_page: Page
    ):
        """TC-SEC-COOKIE-002: Auth cookies must carry the Secure flag (HTTPS-only)."""
        log.info("TC-SEC-COOKIE-002: Secure flag")
        cookies = self._app_cookies(authenticated_page)
        if not cookies:
            pytest.skip("No cookies found for the application domain")
        for cookie in _session_cookies(cookies):
            assert cookie.get("secure"), (
                f"Cookie '{cookie['name']}' lacks Secure flag — may be sent over HTTP"
            )

    def test_sec_cookie_003_session_cookie_has_samesite(
        self, authenticated_page: Page
    ):
        """TC-SEC-COOKIE-003: Auth cookies must have SameSite=Strict or SameSite=Lax."""
        log.info("TC-SEC-COOKIE-003: SameSite attribute")
        cookies = self._app_cookies(authenticated_page)
        if not cookies:
            pytest.skip("No cookies found for the application domain")
        for cookie in _session_cookies(cookies):
            same_site = cookie.get("sameSite", "")
            assert same_site in {"Strict", "Lax"}, (
                f"Cookie '{cookie['name']}' SameSite='{same_site}' — "
                "should be Strict or Lax to prevent CSRF"
            )

    def test_sec_cookie_004_httponly_cookies_not_in_js(
        self, authenticated_page: Page
    ):
        """TC-SEC-COOKIE-004: HttpOnly cookies must not appear in document.cookie."""
        log.info("TC-SEC-COOKIE-004: JS inaccessibility")
        cookies = self._app_cookies(authenticated_page)
        httponly = [c for c in cookies if c.get("httpOnly")]
        if not httponly:
            pytest.skip("No HttpOnly cookies found — cannot verify JS inaccessibility")
        js_cookies = authenticated_page.evaluate("() => document.cookie")
        for cookie in httponly:
            assert cookie["name"] not in js_cookies, (
                f"HttpOnly cookie '{cookie['name']}' is visible in document.cookie"
            )