from django.urls import path

from . import views

app_name = "resources"

urlpatterns = [
    path("browse/", views.resource_browse, name="resource_browse"),
    path("browse/<int:pk>/", views.resource_detail, name="resource_detail"),
    path("browse/<int:pk>/file/", views.resource_file, name="resource_file"),
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("students/", views.student_list, name="student_list"),
    path("students/add/", views.student_create, name="student_create"),
    path("students/import/", views.student_import, name="student_import"),
    path("manage/", views.resource_list, name="resource_list"),
    path("manage/add/", views.resource_create, name="resource_create"),
    path("manage/<int:pk>/edit/", views.resource_update, name="resource_update"),
    path("manage/<int:pk>/delete/", views.resource_delete, name="resource_delete"),
]
