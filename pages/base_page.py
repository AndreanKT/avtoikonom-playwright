from playwright.sync_api import Page, expect
from config.settings import settings


class BasePage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.base_url = settings.BASE_URL

    def navigate(self, path: str = "") -> None:
        self.page.goto(f"{self.base_url}/{path.lstrip('/')}")

    def expect_url_contains(self, fragment: str) -> None:
        expect(self.page).to_have_url(f"**{fragment}**")