
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Enquiry, Property, UserProfile


class NayaGharAccessTests(TestCase):
    def setUp(self):
        self.tenant = User.objects.create_user(
            username="tenant_test",
            password="StrongTestPass123!",
        )
        UserProfile.objects.create(
            user=self.tenant,
            role="TENANT",
            is_email_verified=True,
        )

        self.owner = User.objects.create_user(
            username="owner_test",
            password="StrongTestPass123!",
        )
        UserProfile.objects.create(
            user=self.owner,
            role="OWNER",
            is_email_verified=True,
        )

        self.approved_property = Property.objects.create(
            owner=self.owner,
            name="Test PG",
            property_type="PG",
            locality="Hinjewadi",
            rent=8000,
            gender_preference="ANY",
            food_available=True,
            available_beds=2,
            description="Test property",
            is_active=True,
            approval_status="APPROVED",
        )

        self.pending_property = Property.objects.create(
            owner=self.owner,
            name="Pending PG",
            property_type="PG",
            locality="Wakad",
            rent=7000,
            gender_preference="ANY",
            food_available=True,
            available_beds=1,
            description="Pending test property",
            is_active=True,
            approval_status="PENDING",
        )

        self.rejected_property = Property.objects.create(
            owner=self.owner,
            name="Rejected PG",
            property_type="PG",
            locality="Baner",
            rent=7500,
            gender_preference="ANY",
            food_available=True,
            available_beds=1,
            description="Rejected test property",
            is_active=True,
            approval_status="REJECTED",
        )

    def test_home_shows_only_approved_properties(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test PG")
        self.assertNotContains(response, "Pending PG")
        self.assertNotContains(response, "Rejected PG")

    def test_properties_page_shows_only_approved_properties(self):
        response = self.client.get(reverse("properties"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test PG")
        self.assertNotContains(response, "Pending PG")
        self.assertNotContains(response, "Rejected PG")

    def test_pending_property_detail_is_not_public(self):
        response = self.client.get(
            reverse("property_detail", args=[self.pending_property.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_rejected_property_detail_is_not_public(self):
        response = self.client.get(
            reverse("property_detail", args=[self.rejected_property.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_tenant_cannot_access_owner_dashboard(self):
        self.client.login(
            username="tenant_test",
            password="StrongTestPass123!",
        )

        response = self.client.get(reverse("owner_dashboard"))

        self.assertRedirects(response, reverse("home"))

    def test_owner_can_access_owner_dashboard(self):
        self.client.login(
            username="owner_test",
            password="StrongTestPass123!",
        )

        response = self.client.get(reverse("owner_dashboard"))

        self.assertEqual(response.status_code, 200)

    def test_anonymous_user_cannot_access_tenant_dashboard(self):
        response = self.client.get(reverse("tenant_dashboard"))

        self.assertEqual(response.status_code, 302)

    def test_owner_cannot_edit_another_owners_property(self):
        another_owner = User.objects.create_user(
            username="another_owner",
            password="StrongTestPass123!",
        )
        UserProfile.objects.create(
            user=another_owner,
            role="OWNER",
            is_email_verified=True,
        )

        self.client.login(
            username="another_owner",
            password="StrongTestPass123!",
        )

        response = self.client.get(
            reverse("edit_property", args=[self.approved_property.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_owner_cannot_delete_another_owners_property(self):
        another_owner = User.objects.create_user(
            username="another_owner",
            password="StrongTestPass123!",
        )
        UserProfile.objects.create(
            user=another_owner,
            role="OWNER",
            is_email_verified=True,
        )

        self.client.login(
            username="another_owner",
            password="StrongTestPass123!",
        )

        response = self.client.post(
            reverse("delete_property", args=[self.approved_property.id])
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            Property.objects.filter(id=self.approved_property.id).exists()
        )

    def test_anonymous_user_cannot_submit_enquiry(self):
        response = self.client.post(
            reverse("submit_enquiry", args=[self.approved_property.id]),
            {
                "name": "Test Tenant",
                "phone": "9876543210",
                "message": "Interested",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Enquiry.objects.count(), 0)

    def test_get_request_cannot_submit_enquiry(self):
        self.client.login(
            username="tenant_test",
            password="StrongTestPass123!",
        )

        response = self.client.get(
            reverse("submit_enquiry", args=[self.approved_property.id])
        )

        self.assertEqual(response.status_code, 405)
        self.assertEqual(Enquiry.objects.count(), 0)
