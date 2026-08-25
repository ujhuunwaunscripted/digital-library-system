from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        ADMINISTRATOR = "administrator", "Administrator"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    matric_number = models.CharField(max_length=32, unique=True, null=True, blank=True)
    department = models.CharField(max_length=120, blank=True)
    level = models.CharField(max_length=40, blank=True)
    must_set_password = models.BooleanField(default=False)
    provisioned_by = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="provisioned_students",
        limit_choices_to={"role": "administrator"},
    )

    def save(self, *args, **kwargs):
        if self.role == self.Role.STUDENT:
            self.is_staff = False
            self.is_superuser = False
            if self.matric_number:
                self.username = self.matric_number.strip().upper()
        elif self.role == self.Role.ADMINISTRATOR:
            self.is_staff = True
            if not self.username:
                raise ValueError("An administrator must have a username.")
            self.matric_number = None
        super().save(*args, **kwargs)

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_administrator(self):
        return self.role == self.Role.ADMINISTRATOR

    def __str__(self):
        return self.get_full_name() or self.matric_number or self.username


