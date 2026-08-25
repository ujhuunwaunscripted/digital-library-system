from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models


class AcademicResource(models.Model):
    class Category(models.TextChoices):
        LECTURE_NOTE = "lecture_note", "Lecture note"
        PAST_EXAM = "past_exam", "Past exam question"
        JOURNAL = "journal", "Journal"
        TEXTBOOK = "textbook", "Textbook"
        OTHER = "other", "Other"

    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255, blank=True)
    category = models.CharField(max_length=30, choices=Category.choices, default=Category.OTHER)
    description = models.TextField(blank=True)
    file = models.FileField(
        upload_to="resources/%Y/%m/",
        validators=[FileExtensionValidator(allowed_extensions=["pdf", "txt", "doc", "docx"])],
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="uploaded_resources",
        limit_choices_to={"role": "administrator"},
    )
    embedding_ready = models.BooleanField(default=False)

    class Meta:
        ordering = ["-uploaded_at"]
        indexes = [
            models.Index(fields=["category"]),
            models.Index(fields=["title"]),
            models.Index(fields=["author"]),
        ]

    def searchable_text(self):
        return " ".join(filter(None, [self.title, self.author, self.get_category_display(), self.description]))

    def __str__(self):
        return self.title


