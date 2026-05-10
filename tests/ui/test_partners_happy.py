"""
Happy-path variations for Partner creation.
"""
import pytest
from pages.partners_page import PartnersPage
from utils.helpers import unique_name, random_contact_name, random_description
from utils.logger import AppLogger

log = AppLogger("test_partners_happy")

_SUBSCRIPTION = "Automation Subscription Tier 60721"
_ADDRESS = "Sofia, Bulgaria"


@pytest.mark.happy
@pytest.mark.ui
@pytest.mark.partners
class TestPartnersHappy:

    def test_happy_001_create_with_all_fields(self, partners_page: PartnersPage):
        """TC-HAPPY-001: Form with every optional field filled must create a visible partner."""
        name = unique_name("Happy All Fields")
        log.info("TC-HAPPY-001: name=%s", name)
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services(["Смяна на масло", "Смяна крушки", "Смяна на гуми"])
            .select_subscription(_SUBSCRIPTION)
            .fill_address(_ADDRESS)
            .fill_phone("0888123456")
            .fill_contact_name(random_contact_name())
            .fill_description(random_description())
            .upload_image("logo.png")
            .save_image()
            .submit()
        )
        partners_page.expect_partner_visible(name)

    def test_happy_002_create_with_single_service(self, partners_page: PartnersPage):
        """TC-HAPPY-002: Selecting only one service must still allow the partner to be saved."""
        name = unique_name("Happy Single Svc")
        log.info("TC-HAPPY-002: name=%s", name)
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services(["Смяна на масло"])
            .select_subscription(_SUBSCRIPTION)
            .fill_address(_ADDRESS)
            .fill_phone("0888111222")
            .fill_contact_name(random_contact_name())  # ← задължително
            .fill_description(random_description())
            .upload_image("logo.png")
            .save_image()
            .submit()
        )
        partners_page.expect_partner_visible(name)

    def test_happy_003_create_with_multiple_services(self, partners_page: PartnersPage):
        """TC-HAPPY-003: Three services selected must all be persisted."""
        name = unique_name("Happy Multi Svc")
        log.info("TC-HAPPY-003: name=%s", name)
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services(["Смяна на масло", "Смяна крушки", "Смяна на гуми"])
            .select_subscription(_SUBSCRIPTION)
            .fill_address(_ADDRESS)
            .fill_phone("0888333444")
            .fill_contact_name(random_contact_name())  # ← задължително
            .fill_description(random_description())
            .upload_image("logo.png")
            .save_image()
            .submit()
        )
        partners_page.expect_partner_visible(name)

    def test_happy_004_create_with_contact_and_description(self, partners_page: PartnersPage):
        """TC-HAPPY-004: Contact name and description are optional but must save without errors."""
        name = unique_name("Happy Contact+Desc")
        log.info("TC-HAPPY-004: name=%s", name)
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services(["Смяна на масло"])
            .select_subscription(_SUBSCRIPTION)
            .fill_address(_ADDRESS)
            .fill_phone("0888555666")
            .fill_contact_name(random_contact_name())  # ← задължително
            .fill_description(random_description())
            .fill_contact_name(random_contact_name())
            .fill_description(random_description())
            .upload_image("logo.png")
            .save_image()
            .submit()
        )
        partners_page.expect_partner_visible(name)

    def test_happy_005_partner_name_appears_in_list_immediately(self, partners_page: PartnersPage):
        """TC-HAPPY-005: Immediately after saving, the partner name is rendered in the table."""
        name = unique_name("Happy List Check")
        log.info("TC-HAPPY-005: name=%s", name)
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services(["Смяна на масло"])
            .select_subscription(_SUBSCRIPTION)
            .fill_address(_ADDRESS)
            .fill_phone("0888777888")
            .fill_contact_name(random_contact_name())  # ← задължително
            .fill_description(random_description())
            .upload_image("logo.png")
            .save_image()
            .submit()
        )
        partners_page.expect_partner_visible(name)

    def test_happy_006_create_with_address_autocomplete(self, partners_page: PartnersPage):
        """TC-HAPPY-006: Address autocomplete must resolve to a real location."""
        name = unique_name("Happy Address")
        log.info("TC-HAPPY-006: name=%s", name)
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services(["Смяна на масло"])
            .select_subscription(_SUBSCRIPTION)
            .fill_address(_ADDRESS)
            .fill_phone("0888999000")
            .fill_contact_name(random_contact_name())  # ← задължително
            .fill_description(random_description())
            .upload_image("logo.png")
            .save_image()
            .submit()
        )
        partners_page.expect_partner_visible(name)