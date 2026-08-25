from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .models import AcademicResource


User = get_user_model()


class AdministratorWorkflowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin",
            password="AdminPass123!",
            role=User.Role.ADMINISTRATOR,
        )
        self.student = User.objects.create(
            username="STU100",
            matric_number="STU100",
            role=User.Role.STUDENT,
            must_set_password=True,
        )
        self.client.login(username="admin", password="AdminPass123!")

    def pdf_upload(self, name="notes.pdf"):
        return SimpleUploadedFile(name, b"%PDF-1.4 test", content_type="application/pdf")

    def test_student_cannot_reach_admin_dashboard(self):
        self.client.logout()
        self.client.force_login(self.student)
        response = self.client.get(reverse("resources:admin_dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_admin_can_provision_student(self):
        response = self.client.post(
            reverse("resources:student_create"),
            {"matric_number": "STU200", "first_name": "Grace", "last_name": "Hopper", "department": "Computing", "level": "300", "is_active": "on"},
        )
        self.assertRedirects(response, reverse("resources:student_list"))
        self.assertTrue(User.objects.filter(matric_number="STU200", must_set_password=True).exists())

    def test_admin_can_import_students_from_csv(self):
        csv = b"matric_number,first_name,last_name,department,level\nSTU201,Alan,Turing,Computing,400\n"
        response = self.client.post(reverse("resources:student_import"), {"csv_file": SimpleUploadedFile("students.csv", csv, content_type="text/csv")})
        self.assertRedirects(response, reverse("resources:student_list"))
        self.assertTrue(User.objects.filter(matric_number="STU201").exists())

    def test_admin_can_create_update_and_delete_resource(self):
        response = self.client.post(
            reverse("resources:resource_create"),
            {"title": "Algorithms Notes", "author": "A. Author", "category": AcademicResource.Category.LECTURE_NOTE, "description": "Core algorithms", "file": self.pdf_upload()},
        )
        self.assertRedirects(response, reverse("resources:resource_list"))
        resource = AcademicResource.objects.get(title="Algorithms Notes")
        response = self.client.post(
            reverse("resources:resource_update", args=[resource.pk]),
            {"title": "Updated Algorithms Notes", "author": "A. Author", "category": AcademicResource.Category.TEXTBOOK, "description": "Updated", "file": self.pdf_upload("updated.pdf")},
        )
        self.assertRedirects(response, reverse("resources:resource_list"))
        resource.refresh_from_db()
        self.assertEqual(resource.title, "Updated Algorithms Notes")
        response = self.client.post(reverse("resources:resource_delete", args=[resource.pk]))
        self.assertRedirects(response, reverse("resources:resource_list"))
        self.assertFalse(AcademicResource.objects.filter(pk=resource.pk).exists())


class StudentResourceAccessTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="admin2", password="AdminPass123!", role=User.Role.ADMINISTRATOR)
        self.student = User.objects.create_user(username="STU300", password="StudentPass123!", matric_number="STU300", role=User.Role.STUDENT)
        self.resource = AcademicResource.objects.create(
            title="Database Systems",
            author="D. Author",
            category=AcademicResource.Category.TEXTBOOK,
            description="Relational database design and SQL.",
            file=SimpleUploadedFile("database.pdf", b"%PDF-1.4 test", content_type="application/pdf"),
            uploaded_by=self.admin,
        )

    @patch("resources.search.semantic_search", return_value=None)
    def test_student_can_filter_and_view_resource(self, _search_mock):
        self.client.force_login(self.student)
        response = self.client.get(reverse("resources:resource_browse"), {"q": "relational"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Database Systems")
        detail = self.client.get(reverse("resources:resource_detail", args=[self.resource.pk]))
        self.assertContains(detail, "PDF preview")

    def test_student_can_view_pdf_inline(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("resources:resource_file", args=[self.resource.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response["Content-Disposition"].startswith("inline;"))
