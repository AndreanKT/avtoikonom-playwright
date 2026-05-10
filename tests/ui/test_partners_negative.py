"""
Negative test cases for the Partner create form.

Each test opens a fresh partners page (fixture navigates to /partners),
submits incomplete or invalid data, and asserts a front-end validation
error is visible. No partner must be created.
"""
import pytest
from pages.partners_page import PartnersPage
from utils.logger import AppLogger

log = AppLogger("test_partners_negative")


@pytest.mark.negative
@pytest.mark.ui
@pytest.mark.partners
class TestPartnersNegative:

    def test_neg_001_empty_name_shows_validation(self, partners_page: PartnersPage):
        """TC-NEG-001: Submitting with an empty name must show a validation error."""
        log.info("TC-NEG-001 start")
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .select_type("Сервиз")
            .submit()
        )
        partners_page.expect_any_validation_error()
        partners_page.cancel_form()

    def test_neg_002_no_type_shows_validation(self, partners_page: PartnersPage):
        """TC-NEG-002: Submitting without a partner type must show a validation error."""
        log.info("TC-NEG-002 start")
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name("Negative Partner No Type")
            .submit()
        )
        partners_page.expect_any_validation_error()
        partners_page.cancel_form()

    def test_neg_003_invalid_phone_shows_validation(self, partners_page: PartnersPage):
        """TC-NEG-003: Alphabetic characters in the phone field must trigger a format error."""
        log.info("TC-NEG-003 start")
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name("Negative Partner Bad Phone")
            .select_type("Сервиз")
            .fill_phone("not-a-phone!!!")
            .submit()
        )
        partners_page.expect_any_validation_error()
        partners_page.cancel_form()

    def test_neg_004_single_char_name_rejected(self, partners_page: PartnersPage):
        """TC-NEG-004: A one-character name must be rejected by min-length validation."""
        log.info("TC-NEG-004 start")
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name("X")
            .select_type("Сервиз")
            .submit()
        )
        partners_page.expect_any_validation_error()
        partners_page.cancel_form()

    def test_neg_005_no_services_shows_validation(self, partners_page: PartnersPage):
        """TC-NEG-005: Submitting with no services selected must show a validation error."""
        log.info("TC-NEG-005 start")
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name("Negative Partner No Services")
            .select_type("Сервиз")
            .submit()
        )
        partners_page.expect_any_validation_error()
        partners_page.cancel_form()

    def test_neg_006_whitespace_only_name_rejected(self, partners_page: PartnersPage):
        """TC-NEG-006: A name consisting only of whitespace must be rejected."""
        log.info("TC-NEG-006 start")
        (
            partners_page
            .open_via_sidebar()
            .open_create_form()
            .fill_name("     ")
            .select_type("Сервиз")
            .submit()
        )
        partners_page.expect_any_validation_error()
        partners_page.cancel_form()