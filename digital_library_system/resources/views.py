import csv
import io
import mimetypes

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import User
from accounts.views import admin_required, student_required

from .forms import AcademicResourceForm, StudentProvisionForm
from .models import AcademicResource


@admin_required
def admin_dashboard(request):
    context = {
        "student_count": User.objects.filter(role=User.Role.STUDENT).count(),
        "resource_count": AcademicResource.objects.count(),
        "recent_resources": AcademicResource.objects.select_related("uploaded_by")[:5],
    }
    return render(request, "resources/admin_dashboard.html", context)


@admin_required
def student_list(request):
    query = request.GET.get("q", "").strip()
    students = User.objects.filter(role=User.Role.STUDENT)
    if query:
        students = students.filter(
            Q(matric_number__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(department__icontains=query)
        )
    return render(request, "resources/student_list.html", {"students": students, "query": query})


@admin_required
def student_create(request):
    form = StudentProvisionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        student = form.save(commit=False)
        student.provisioned_by = request.user
        student.save()
        messages.success(request, "Student matric number provisioned successfully.")
        return redirect("resources:student_list")
    return render(request, "resources/student_form.html", {"form": form, "heading": "Provision student"})


@admin_required
def student_import(request):
    if request.method == "POST":
        upload = request.FILES.get("csv_file")
        if not upload or not upload.name.lower().endswith(".csv"):
            messages.error(request, "Upload a CSV file.")
            return redirect("resources:student_import")
        created = 0
        errors = []
        decoded = upload.read().decode("utf-8-sig")
        for row_number, row in enumerate(csv.DictReader(io.StringIO(decoded)), start=2):
            matric = (row.get("matric_number") or row.get("matric") or "").strip().upper()
            if not matric:
                errors.append(f"Row {row_number}: matric_number is required.")
                continue
            if User.objects.filter(matric_number=matric).exists():
                errors.append(f"Row {row_number}: {matric} already exists.")
                continue
            User.objects.create(
                username=matric,
                matric_number=matric,
                first_name=(row.get("first_name") or "").strip(),
                last_name=(row.get("last_name") or "").strip(),
                department=(row.get("department") or "").strip(),
                level=(row.get("level") or "").strip(),
                role=User.Role.STUDENT,
                must_set_password=True,
                provisioned_by=request.user,
            )
            created += 1
        if errors:
            messages.warning(request, f"Imported {created} student(s), with {len(errors)} row issue(s): " + " ".join(errors[:5]))
        else:
            messages.success(request, f"Imported {created} student(s) successfully.")
        return redirect("resources:student_list")
    return render(request, "resources/student_import.html")


@admin_required
def resource_list(request):
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    resources = AcademicResource.objects.select_related("uploaded_by")
    if query:
        resources = resources.filter(Q(title__icontains=query) | Q(author__icontains=query) | Q(description__icontains=query))
    if category:
        resources = resources.filter(category=category)
    page = Paginator(resources, 12).get_page(request.GET.get("page"))
    return render(
        request,
        "resources/resource_list.html",
        {"resources": page, "query": query, "category": category, "categories": AcademicResource.Category.choices},
    )


@admin_required
def resource_create(request):
    form = AcademicResourceForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        resource = form.save(commit=False)
        resource.uploaded_by = request.user
        resource.save()
        messages.success(request, "Academic resource uploaded successfully.")
        return redirect("resources:resource_list")
    return render(request, "resources/resource_form.html", {"form": form, "heading": "Upload resource"})


@admin_required
def resource_update(request, pk):
    resource = get_object_or_404(AcademicResource, pk=pk)
    form = AcademicResourceForm(request.POST or None, request.FILES or None, instance=resource)
    if request.method == "POST" and form.is_valid():
        form.save()
        resource.embedding_ready = False
        resource.save(update_fields=["embedding_ready", "updated_at"])
        messages.success(request, "Academic resource updated successfully.")
        return redirect("resources:resource_list")
    return render(request, "resources/resource_form.html", {"form": form, "heading": "Update resource", "resource": resource})


@admin_required
def resource_delete(request, pk):
    resource = get_object_or_404(AcademicResource, pk=pk)
    if request.method == "POST":
        resource.delete()
        messages.success(request, "Academic resource deleted successfully.")
        return redirect("resources:resource_list")
    return render(request, "resources/resource_confirm_delete.html", {"resource": resource})



@student_required
def resource_browse(request):
    query = request.GET.get("q", "").strip()
    title = request.GET.get("title", "").strip()
    author = request.GET.get("author", "").strip()
    category = request.GET.get("category", "").strip()
    resources = AcademicResource.objects.all()
    semantic_ids = None
    if query:
        from .search import semantic_search

        semantic_ids = semantic_search(query)
        if semantic_ids is None:
            resources = resources.filter(Q(title__icontains=query) | Q(author__icontains=query) | Q(description__icontains=query))
        else:
            resources = resources.filter(pk__in=semantic_ids)
            resources = sorted(resources, key=lambda item: semantic_ids.index(item.pk))
    if title:
        resources = resources.filter(title__icontains=title) if hasattr(resources, "filter") else [item for item in resources if title.lower() in item.title.lower()]
    if author:
        resources = resources.filter(author__icontains=author) if hasattr(resources, "filter") else [item for item in resources if author.lower() in item.author.lower()]
    if category:
        resources = resources.filter(category=category) if hasattr(resources, "filter") else [item for item in resources if item.category == category]
    page = Paginator(resources, 12).get_page(request.GET.get("page"))
    return render(
        request,
        "resources/browse.html",
        {"resources": page, "query": query, "title": title, "author": author, "category": category, "categories": AcademicResource.Category.choices},
    )


@student_required
def resource_detail(request, pk):
    resource = get_object_or_404(AcademicResource, pk=pk)
    return render(request, "resources/detail.html", {"resource": resource})


@student_required
def resource_file(request, pk):
    resource = get_object_or_404(AcademicResource, pk=pk)
    if not resource.file:
        raise Http404("This resource has no file.")
    try:
        handle = resource.file.open("rb")
    except FileNotFoundError as exc:
        raise Http404("This resource file is unavailable.") from exc
    content_type, _ = mimetypes.guess_type(resource.file.name)
    response = FileResponse(handle, content_type=content_type or "application/octet-stream")
    disposition = "inline" if content_type == "application/pdf" else "attachment"
    response["Content-Disposition"] = f'{disposition}; filename="{resource.file.name.rsplit("/", 1)[-1]}"'
    return response
