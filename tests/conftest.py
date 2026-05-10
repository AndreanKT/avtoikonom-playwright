import pytest
from playwright.sync_api import Browser, Page, APIRequestContext

from config.settings import settings
from pages.login_page import LoginPage


# ---------------------------------------------------------------------------
# Browser launch args
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def browser_type_launch_args():
    return {
        "headless": settings.HEADLESS,
        "slow_mo": settings.SLOW_MO,
    }


# ---------------------------------------------------------------------------
# Authenticated session
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def authenticated_page(browser: Browser) -> Page:
    context = browser.new_context(
        viewport={"width": 1440, "height": 900},
        base_url=settings.BASE_URL,
    )
    page = context.new_page()
    page.set_default_timeout(settings.DEFAULT_TIMEOUT)

    LoginPage(page).open().login(settings.USER_EMAIL, settings.USER_PASSWORD)
    page.wait_for_url(lambda url: "login" not in url, timeout=15_000)

    yield page
    context.close()


# ---------------------------------------------------------------------------
# Partners page fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def partners_page(authenticated_page: Page):
    from pages.partners_page import PartnersPage
    pp = PartnersPage(authenticated_page)
    pp.cancel_form()
    return pp


# ---------------------------------------------------------------------------
# Fresh unauthenticated page (for login/smoke tests)
# ---------------------------------------------------------------------------

@pytest.fixture
def fresh_page(browser: Browser) -> Page:
    context = browser.new_context(
        viewport={"width": 1440, "height": 900},
        base_url=settings.BASE_URL,
    )
    page = context.new_page()
    page.set_default_timeout(settings.DEFAULT_TIMEOUT)
    yield page
    context.close()


# ---------------------------------------------------------------------------
# API context — Bearer JWT from authenticated session
# ---------------------------------------------------------------------------

def _extract_jwt(page: Page) -> str | None:
    import json as _json
    for js in (
        "() => { const o = {}; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); o[k] = localStorage.getItem(k); } return o; }",
        "() => { const o = {}; for (let i = 0; i < sessionStorage.length; i++) { const k = sessionStorage.key(i); o[k] = sessionStorage.getItem(k); } return o; }",
    ):
        storage: dict = page.evaluate(js) or {}
        for key, value in storage.items():
            if not value:
                continue
            v = str(value)
            if v.startswith("Bearer "):
                v = v[7:]
            if v.startswith("ey"):
                return v
            try:
                parsed = _json.loads(value)
                if isinstance(parsed, dict):
                    for sub_key in ("accessToken", "token", "access_token", "jwt"):
                        sub_val = str(parsed.get(sub_key) or "")
                        if sub_val.startswith("Bearer "):
                            sub_val = sub_val[7:]
                        if sub_val.startswith("ey"):
                            return sub_val
            except (ValueError, TypeError):
                pass
    return None


@pytest.fixture(scope="session")
def api_context(playwright, authenticated_page: Page) -> APIRequestContext:
    token = _extract_jwt(authenticated_page)
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    ctx = playwright.request.new_context(
        base_url=settings.API_BASE_URL,
        extra_http_headers=headers,
    )
    yield ctx
    ctx.dispose()


# ---------------------------------------------------------------------------
# Response threshold
# ---------------------------------------------------------------------------

@pytest.fixture
def response_threshold() -> int:
    return settings.RESPONSE_THRESHOLD_MS


# ---------------------------------------------------------------------------
# Screenshot on failure
# ---------------------------------------------------------------------------

@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    if report.when != "call" or not report.failed:
        return

    page: Page | None = (
        item.funcargs.get("authenticated_page")
        or item.funcargs.get("fresh_page")
    )
    if page is None:
        return

    try:
        from pathlib import Path
        import re
        from datetime import datetime
        screenshots_dir = Path("reports/screenshots")
        screenshots_dir.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^\w\-]", "_", item.nodeid)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = screenshots_dir / f"FAIL__{safe_name}__{timestamp}.png"
        page.screenshot(path=str(path))
        print(f"\nScreenshot saved: {path}")
    except Exception as exc:
        print(f"Could not capture screenshot: {exc}")