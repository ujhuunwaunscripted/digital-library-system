import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from resources.models import AcademicResource

from .models import Conversation, Message
from .services import ask_librarian


User = get_user_model()


class ChatbotTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="chat-admin", password="AdminPass123!", role=User.Role.ADMINISTRATOR)
        self.student = User.objects.create_user(username="CHAT001", password="StudentPass123!", matric_number="CHAT001", role=User.Role.STUDENT)
        self.resource = AcademicResource.objects.create(
            title="Operating Systems Notes",
            author="O. Author",
            category=AcademicResource.Category.LECTURE_NOTE,
            description="Processes, memory, and scheduling.",
            file=SimpleUploadedFile("os.pdf", b"%PDF-1.4 test", content_type="application/pdf"),
            uploaded_by=self.admin,
        )

    def test_chat_page_requires_student_authentication(self):
        response = self.client.get(reverse("chatbot:chat"))
        self.assertEqual(response.status_code, 302)

    @patch("chatbot.views.ask_librarian")
    def test_student_question_creates_conversation_and_messages(self, ask_mock):
        ask_mock.return_value = ("The operating systems notes cover scheduling.", [self.resource])
        self.client.force_login(self.student)
        response = self.client.post(
            reverse("chatbot:ask"),
            data='{"question":"What covers scheduling?"}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["resources"][0]["title"], "Operating Systems Notes")
        self.assertEqual(Conversation.objects.filter(student=self.student).count(), 1)
        self.assertEqual(Message.objects.filter(conversation__student=self.student).count(), 2)

    def test_blank_question_is_rejected(self):
        self.client.force_login(self.student)
        response = self.client.post(reverse("chatbot:ask"), data='{"question":""}', content_type="application/json")
        self.assertEqual(response.status_code, 400)

    @patch("chatbot.services.semantic_search", return_value=None)
    def test_service_falls_back_without_api_key(self, _search_mock):
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}, clear=False):
            answer, resources = ask_librarian("Operating Systems Notes")
        self.assertEqual(resources[0].pk, self.resource.pk)
        self.assertIn("Operating Systems Notes", answer)
