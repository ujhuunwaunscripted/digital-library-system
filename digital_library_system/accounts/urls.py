from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.student_access, name="student_access"),
    path("login/", views.student_login, name="login"),
    path("admin-login/", views.administrator_login, name="admin_login"),
    path("set-password/", views.set_student_password, name="set_password"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("change-password/", views.CredentialChangeView.as_view(), name="change_password"),
    path("logout/", views.logout_view, name="logout"),
]
