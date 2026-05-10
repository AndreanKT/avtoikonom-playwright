import re
from pathlib import Path
from playwright.sync_api import Page, expect
from pages.base_page import BasePage

TEST_DATA_DIR = Path(__file__).parent.parent / "test_data"


class PartnersPage(BasePage):

    # -- Locators: navigation --
    @property
    def nav_link(self):
        return self.page.locator("div").filter(
            has_text=re.compile(r"^Партньори$|^Partners$")
        )

    @property
    def create_button(self):
        return self.page.get_by_role(
            "button", name=re.compile(r"Нов партньор|New partner", re.I)
        )

    # -- Locators: form --
    @property
    def name_input(self):
        return self.page.get_by_role(
            "textbox", name=re.compile(r"Напиши име на партньор|Write partner name|Partner name", re.I)
        )

    @property
    def type_dropdown(self):
        return self.page.locator("#partner-type-field")

    @property
    def services_dropdown(self):
        return self.page.locator("#service-types-field")

    @property
    def subscription_dropdown(self):
        return self.page.locator("#subscription-tier-field")

    @property
    def address_input(self):
        return self.page.locator("#address-field")

    @property
    def phone_input(self):
        return self.page.locator("#phone-field")

    @property
    def contact_name_input(self):
        return self.page.get_by_role(
            "textbox", name=re.compile(r"Имена на лицето за контакт|Contact person|Contact name", re.I)
        )

    @property
    def description_input(self):
        return self.page.get_by_role(
            "textbox", name=re.compile(r"Напиши описание|Write description", re.I)
        )

    @property
    def save_image_button(self):
        return self.page.get_by_role(
            "button", name=re.compile(r"^Запази$|^Save$", re.I)
        ).nth(1)

    @property
    def save_button(self):
        return self.page.get_by_role(
            "button", name=re.compile(r"^Запази$|^Save$", re.I)
        ).first

    @property
    def cancel_button(self):
        return self.page.get_by_role("button", name=re.compile(r"Откажи|Cancel", re.I))

    @property
    def search_input(self):
        return self.page.locator("input").filter(has_text="").first

    # -- Actions --
    def close_modal_if_open(self) -> "PartnersPage":
        close_btn = self.page.locator(".ant-modal-close, [aria-label='Close']").first
        if close_btn.is_visible():
            close_btn.click()
            self.page.wait_for_timeout(300)
        return self

    def open_via_sidebar(self) -> "PartnersPage":
        self.close_modal_if_open()
        self.nav_link.first.click()
        return self

    def open_create_form(self) -> "PartnersPage":
        self.create_button.click()
        return self

    def fill_name(self, name: str) -> "PartnersPage":
        self.name_input.fill(name)
        self.name_input.press("Tab")
        return self

    def select_type(self, type_text: str = "Сервиз") -> "PartnersPage":
        self.type_dropdown.click()
        self.page.wait_for_timeout(300)
        # Опитай по текст, ако не намери — кликни първата опция
        option = self.page.locator("div").filter(
            has_text=re.compile(rf"^{type_text}$|^Car service$|^Service$", re.I)
        )
        if option.count() > 0:
            option.nth(2).click()
        else:
            self.page.locator(".ant-select-item-option").first.click()
        return self

    def select_services(self, services: list[str]) -> "PartnersPage":
        self.services_dropdown.click()
        for service in services:
            option = self.page.get_by_role("dialog").get_by_text(service, exact=True)
            option.wait_for(state="visible")
            option.click()
            self.page.wait_for_timeout(300)
        self.phone_input.click()
        return self

    def select_subscription(self, plan_text: str) -> "PartnersPage":
        self.subscription_dropdown.click()
        self.page.get_by_text(plan_text, exact=True).click()
        return self

    def fill_address(self, address: str) -> "PartnersPage":
        self.address_input.fill(address)
        self.page.wait_for_timeout(1000)
        self.address_input.press("ArrowDown")
        self.address_input.press("Enter")
        return self

    def fill_phone(self, phone: str) -> "PartnersPage":
        self.phone_input.fill(phone)
        return self

    def fill_contact_name(self, name: str) -> "PartnersPage":
        self.contact_name_input.fill(name)
        return self

    def fill_description(self, description: str) -> "PartnersPage":
        self.description_input.fill(description)
        return self

    def upload_image(self, filename: str) -> "PartnersPage":
        file_path = TEST_DATA_DIR / filename
        self.page.locator("input[type='file']").set_input_files(str(file_path))
        return self

    def save_image(self) -> "PartnersPage":
        self.save_image_button.click()
        return self

    def submit(self) -> "PartnersPage":
        self.save_button.click()
        return self

    def cancel_form(self) -> "PartnersPage":
        self.page.goto(f"{self.base_url}/partners")
        self.page.wait_for_load_state("networkidle")
        return self

    # -- Assertions --
    def expect_page_loaded(self) -> None:
        self.expect_url_contains("/partners")

    def expect_partner_visible(self, name: str) -> None:
        expect(self.page.get_by_text(name)).to_be_visible()

    def expect_any_validation_error(self) -> None:
        """Validation errors contain 'Please' (EN) or 'Моля' (BG)."""
        error = self.page.get_by_text(re.compile(r"Please|Моля")).first
        expect(error).to_be_visible(timeout=5_000)

    def expect_no_validation_error(self) -> None:
        """Assert no front-end form validation error is visible."""
        error = self.page.locator(
            "[class*='explain-error'], [class*='error-message'], div[class*='explain']"
        ).first
        expect(error).not_to_be_visible(timeout=3_000)

    def logout(self) -> None:
        self.page.get_by_role("img", name="expand-collapse-btn").click()
        self.page.locator("#logout-option").click()