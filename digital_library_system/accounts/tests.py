from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse


User = get_user_model()


class AuthenticationFlowTests(TestCase):
    def setUp(self):
        self.student = User.objects.create(
            username="STU001",
            matric_number="STU001",
            first_name="Ada",
            last_name="Student",
            role=User.Role.STUDENT,
            must_set_password=True,
        )
        self.admin = User.objects.create_user(
            username="libraryadmin",
            password="AdminPass123!",
            role=User.Role.ADMINISTRATOR,
            first_name="Library",
            last_name="Admin",
        )

    def test_unknown_matric_number_is_rejected(self):
        response = self.client.post(reverse("accounts:student_access"), {"matric_number": "UNKNOWN"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "not provisioned")

    def test_provisioned_student_is_sent_to_password_setup(self):
        response = self.client.post(reverse("accounts:student_access"), {"matric_number": "stu001"})
        self.assertRedirects(response, reverse("accounts:set_password"))
        self.assertEqual(self.client.session["password_setup_user_id"], self.student.pk)

    def test_first_password_is_hashed_and_login_works(self):
        self.client.post(reverse("accounts:student_access"), {"matric_number": "STU001"})
        response = self.client.post(
            reverse("accounts:set_password"),
            {"new_password1": "StudentPass123!", "new_password2": "StudentPass123!"},
        )
        self.assertRedirects(response, reverse("accounts:login"))
        self.student.refresh_from_db()
        self.assertTrue(self.student.has_usable_password())
        self.assertTrue(self.student.check_password("StudentPass123!"))
        self.client.post(
            reverse("accounts:login"),
            {"matric_number": "STU001", "password": "StudentPass123!"},
        )
        self.assertEqual(self.client.get(reverse("accounts:dashboard")).status_code, 200)

    def test_csrf_protects_student_access(self):
        csrf_client = Client(enforce_csrf_checks=True)
        response = csrf_client.post(reverse("accounts:student_access"), {"matric_number": "STU001"})
        self.assertEqual(response.status_code, 403)

    def test_wrong_administrator_credentials_are_rejected(self):
        response = self.client.post(reverse("accounts:admin_login"), {"username": "libraryadmin", "password": "wrong-password"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "incorrect")

    def test_admin_login_is_separate_and_role_aware(self):
        response = self.client.post(
            reverse("accounts:admin_login"),
            {"username": "libraryadmin", "password": "AdminPass123!"},
        )
        self.assertRedirects(response, reverse("resources:admin_dashboard"))
        self.assertContains(self.client.get(reverse("resources:admin_dashboard")), "Library administration")
