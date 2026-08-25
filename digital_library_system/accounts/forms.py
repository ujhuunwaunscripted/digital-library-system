from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import SetPasswordForm

from .models import User


class MatricVerificationForm(forms.Form):
    matric_number = forms.CharField(max_length=32, label="Matric number")

    def clean_matric_number(self):
        return self.cleaned_data["matric_number"].strip().upper()


class StudentPasswordSetupForm(SetPasswordForm):
    class Meta:
        model = User
        fields = ("new_password1", "new_password2")


class StudentLoginForm(forms.Form):
    matric_number = forms.CharField(max_length=32, label="Matric number")
    password = forms.CharField(widget=forms.PasswordInput, label="Password")

    def clean(self):
        cleaned = super().clean()
        matric = cleaned.get("matric_number", "").strip().upper()
        password = cleaned.get("password")
        if matric and password:
            user = authenticate(username=matric, password=password)
            if not user or not user.is_active or not user.is_student:
                raise forms.ValidationError("The matric number or password is incorrect.")
            if user.must_set_password or not user.has_usable_password():
                raise forms.ValidationError("Set your password before logging in.")
            cleaned["user"] = user
        return cleaned


class AdministratorLoginForm(forms.Form):
    username = forms.CharField(max_length=150, label="Administrator username")
    password = forms.CharField(widget=forms.PasswordInput, label="Password")

    def clean(self):
        cleaned = super().clean()
        username = cleaned.get("username")
        password = cleaned.get("password")
        if username and password:
            user = authenticate(username=username.strip(), password=password)
            if not user or not user.is_active or not user.is_administrator:
                raise forms.ValidationError("The administrator username or password is incorrect.")
            cleaned["user"] = user
        return cleaned
