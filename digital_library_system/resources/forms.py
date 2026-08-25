from django import forms

from accounts.models import User

from .models import AcademicResource


class StudentProvisionForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("matric_number", "first_name", "last_name", "department", "level", "is_active")

    def clean_matric_number(self):
        value = self.cleaned_data["matric_number"].strip().upper()
        if User.objects.filter(matric_number=value).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("That matric number is already provisioned.")
        return value

    def save(self, commit=True):
        student = super().save(commit=False)
        is_new = student.pk is None
        student.role = User.Role.STUDENT
        student.username = student.matric_number
        if is_new:
            student.set_unusable_password()
            student.must_set_password = True
        elif not student.has_usable_password():
            student.must_set_password = True
        if commit:
            student.save()
        return student


class AcademicResourceForm(forms.ModelForm):
    class Meta:
        model = AcademicResource
        fields = ("title", "author", "category", "description", "file")
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}
