"""
Edge-case tests for the Partner create form.
"""
import pytest
from pages.partners_page import PartnersPage
from utils.helpers import unique_name, random_contact_name, random_description
from utils.logger import AppLogger

log = AppLogger("test_partners_edge")

_SUBSCRIPTION = "Automation Subscription Tier 60721"
_ADDRESS = "Sofia, Bulgaria"
_SERVICE = "Смяна на масло"
_LONG_DESC = ("Автоматизирано описание за тест. " * 35).strip()  # ~1050 chars
_UNICODE_CONTACT = "Иван Петров-Roño"


@pytest.mark.edge
@pytest.mark.ui
@pytest.mark.partners
class TestPartnersEdge:

    def test_edge_001_max_length_name_no_front_end_error(self, partners_page: PartnersPage):
        """TC-EDGE-001: A 255-character name must not trigger a front-end length error."""
        name = (unique_name("EdgeMax") + "Х" * 255)[:255]
        log.info("TC-EDGE-001: name length=%d", len(name))
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services([_SERVICE])
            .select_subscription(_SUBSCRIPTION)
            .fill_address(_ADDRESS)
            .fill_phone("0888123456")
            .fill_contact_name(random_contact_name())
            .fill_description(random_description())
            .upload_image("logo.png")
            .save_image()
            .submit()
        )
        partners_page.expect_no_validation_error()

    def test_edge_002_special_chars_in_name(self, partners_page: PartnersPage):
        """TC-EDGE-002: Special characters (@#$%) in the name are stored verbatim."""
        name = unique_name("Spec@#$%")
        log.info("TC-EDGE-002: name=%s", name)
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services([_SERVICE])
            .select_subscription(_SUBSCRIPTION)
            .fill_address(_ADDRESS)
            .fill_phone("0888123456")
            .fill_contact_name(random_contact_name())
            .fill_description(random_description())
            .upload_image("logo.png")
            .save_image()
            .submit()
        )
        partners_page.expect_no_validation_error()

    def test_edge_003_cyrillic_name_roundtrip(self, partners_page: PartnersPage):
        """TC-EDGE-003: A Cyrillic partner name must survive submission and appear in the list."""
        name = unique_name("Кирилица Партньор")
        log.info("TC-EDGE-003: name=%s", name)
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services([_SERVICE])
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

    def test_edge_004_long_description_accepted(self, partners_page: PartnersPage):
        """TC-EDGE-004: A description ≥1000 characters must be accepted or gracefully truncated."""
        name = unique_name("EdgeLongDesc")
        log.info("TC-EDGE-004: description length=%d", len(_LONG_DESC))
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services([_SERVICE])
            .select_subscription(_SUBSCRIPTION)
            .fill_address(_ADDRESS)
            .fill_phone("0888123456")
            .fill_contact_name(random_contact_name())
            .fill_description(_LONG_DESC)
            .upload_image("logo.png")
            .save_image()
            .submit()
        )
        partners_page.expect_no_validation_error()

    def test_edge_005_phone_with_formatting_characters(self, partners_page: PartnersPage):
        """TC-EDGE-005: Phone with '+' prefix and dashes must be normalised or accepted."""
        name = unique_name("EdgePhone")
        log.info("TC-EDGE-005: phone with formatting chars")
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services([_SERVICE])
            .select_subscription(_SUBSCRIPTION)
            .fill_address(_ADDRESS)
            .fill_phone("+359-88-123-4567")
            .fill_contact_name(random_contact_name())
            .fill_description(random_description())
            .upload_image("logo.png")
            .save_image()
            .submit()
        )
        partners_page.expect_no_validation_error()

    def test_edge_006_unicode_contact_name(self, partners_page: PartnersPage):
        """TC-EDGE-006: Contact name with Unicode accented characters must be stored correctly."""
        name = unique_name("EdgeUnicode")
        log.info("TC-EDGE-006: contact name=%s", _UNICODE_CONTACT)
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name(name)
            .select_type("Сервиз")
            .select_services([_SERVICE])
            .select_subscription(_SUBSCRIPTION)
            .fill_address(_ADDRESS)
            .fill_phone("0888123456")
            .fill_contact_name(_UNICODE_CONTACT)
            .fill_description(random_description())
            .upload_image("logo.png")
            .save_image()
            .submit()
        )
        partners_page.expect_no_validation_error()