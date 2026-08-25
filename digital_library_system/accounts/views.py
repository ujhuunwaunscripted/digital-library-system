from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordChangeView
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy

from .forms import (
    AdministratorLoginForm,
    MatricVerificationForm,
    StudentLoginForm,
    StudentPasswordSetupForm,
)
from .models import User


def role_required(role):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(request, *args, **kwargs):
            if request.user.role != role:
                return HttpResponseForbidden("You do not have permission to access this page.")
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator


student_required = role_required(User.Role.STUDENT)
admin_required = role_required(User.Role.ADMINISTRATOR)


def student_access(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    form = MatricVerificationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        matric = form.cleaned_data["matric_number"]
        student = User.objects.filter(matric_number=matric, role=User.Role.STUDENT, is_active=True).first()
        if not student:
            form.add_error("matric_number", "That matric number is not provisioned. Ask an administrator to add it.")
        elif student.must_set_password or not student.has_usable_password():
            request.session["password_setup_user_id"] = student.pk
            return redirect("accounts:set_password")
        else:
            request.session["verified_matric"] = matric
            return redirect("accounts:login")
    return render(request, "accounts/student_access.html", {"form": form})


def set_student_password(request):
    user_id = request.session.get("password_setup_user_id")
    if not user_id:
        return redirect("accounts:student_access")
    student = get_object_or_404(User, pk=user_id, role=User.Role.STUDENT, is_active=True)
    form = StudentPasswordSetupForm(student, request.POST or None)
    if request.method == "POST" and form.is_valid():
        student = form.save(commit=False)
        student.must_set_password = False
        student.save(update_fields=["password", "must_set_password"])
        request.session.pop("password_setup_user_id", None)
        messages.success(request, "Password created. You can now sign in with your matric number.")
        return redirect("accounts:login")
    return render(request, "accounts/set_password.html", {"form": form, "student": student})


def student_login(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    initial = {"matric_number": request.session.get("verified_matric", "")}
    form = StudentLoginForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        login(request, form.cleaned_data["user"])
        request.session.pop("verified_matric", None)
        return redirect("accounts:dashboard")
    return render(request, "accounts/login.html", {"form": form, "login_type": "student"})


def administrator_login(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    form = AdministratorLoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.cleaned_data["user"])
        return redirect("resources:admin_dashboard")
    return render(request, "accounts/login.html", {"form": form, "login_type": "administrator"})


@login_required
def dashboard(request):
    if request.user.is_administrator:
        return redirect("resources:admin_dashboard")
    from resources.models import AcademicResource

    return render(request, "accounts/dashboard.html", {"resource_count": AcademicResource.objects.count()})


@login_required
def logout_view(request):
    logout(request)
    return redirect("accounts:student_access")


class CredentialChangeView(PasswordChangeView):
    template_name = "accounts/change_password.html"
    success_url = reverse_lazy("accounts:dashboard")
