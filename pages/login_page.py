from playwright.sync_api import Page, expect
from pages.base_page import BasePage


class LoginPage(BasePage):

    # -- Locators --
    @property
    def email_input(self):
        # type="login" е нестандартно — точно това видяхме в codegen
        return self.page.locator('input[type="login"]')

    @property
    def password_input(self):
        return self.page.locator('input[type="password"]')

    @property
    def submit_button(self):
        return self.page.get_by_role("button", name="Логин")

    # -- Actions --
    def open(self) -> "LoginPage":
        self.navigate("/login")
        return self

    def login(self, email: str, password: str) -> None:
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.submit_button.click()

    # -- Assertions --
    def expect_page_loaded(self) -> None:
        expect(self.password_input).to_be_visible()