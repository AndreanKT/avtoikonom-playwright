import pytest
from pages.partners_page import PartnersPage
from utils.helpers import unique_name, random_contact_name, random_description


@pytest.mark.smoke
@pytest.mark.ui
@pytest.mark.partners
class TestCreatePartner:

    def test_create_partner_successfully(self, partners_page: PartnersPage):
        partner_name = unique_name("AutoTest Partner")

        (
            partners_page
            .open_via_sidebar()
            .open_create_form()  # ← директно, без open_via_sidebar()
            .fill_name(partner_name)
            .select_type("Сервиз")
            .select_services(["Смяна на масло", "Смяна крушки", "Смяна на гуми"])
            .select_subscription("Automation Subscription Tier 60721")
            .fill_address("Sofia, Bulgaria")
            .fill_phone("123456789")
            .fill_contact_name(random_contact_name())
            .fill_description(random_description())
            .upload_image("logo.png")
            .save_image()
            .submit()
        )

        partners_page.expect_partner_visible(partner_name)
        partners_page.logout()
