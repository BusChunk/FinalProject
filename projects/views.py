import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from users.models import Skill

from .forms import ProjectForm
from .models import Project


def _page(items, request, per_page=12):
    paginator = Paginator(items, per_page)
    page_obj = paginator.get_page(request.GET.get("page"))
    return page_obj, paginator


def _request_data(request):
    if request.content_type == "application/json":
        try:
            data = json.loads(request.body.decode("utf-8") or "{}")
            return data if isinstance(data, dict) else {}
        except (TypeError, ValueError, json.JSONDecodeError):
            return {}
    return request.POST


def _project_queryset():
    return Project.objects.select_related("owner").prefetch_related(
        "participants", "skills", "interested_users"
    )


def _set_favorite_state(projects, user):
    """Use the prefetched relation to avoid one query per card."""
    for project in projects:
        project.is_favorited = bool(
            user.is_authenticated
            and any(item.pk == user.pk for item in project.interested_users.all())
        )
    return projects


def project_list(request):
    projects = _project_queryset().order_by("-created_at", "-id")
    active_skill = request.GET.get("skill", "").strip() or None
    if active_skill:
        projects = projects.filter(skills__name=active_skill).distinct()
    page_obj, paginator = _page(projects, request)
    page_projects = _set_favorite_state(page_obj.object_list, request.user)
    return render(
        request,
        "projects/project_list.html",
        {
            "projects": page_projects,
            "page_obj": page_obj,
            "paginator": paginator,
            "all_skills": Skill.objects.all().order_by("name"),
            "active_skill": active_skill,
        },
    )


@login_required
def favorite_projects(request):
    projects = (
        request.user.favorites.select_related("owner")
        .prefetch_related("participants", "skills", "interested_users")
        .order_by("-created_at", "-id")
    )
    page_obj, paginator = _page(projects, request)
    page_projects = _set_favorite_state(page_obj.object_list, request.user)
    return render(
        request,
        "projects/favorite_projects.html",
        {
            "projects": page_projects,
            "page_obj": page_obj,
            "paginator": paginator,
        },
    )


def project_detail(request, pk):
    project = get_object_or_404(_project_queryset(), pk=pk)
    is_owner = request.user.is_authenticated and (
        project.owner_id == request.user.pk or request.user.is_staff
    )
    is_participant = request.user.is_authenticated and project.participants.filter(
        pk=request.user.pk
    ).exists()
    is_favorited = request.user.is_authenticated and request.user.favorites.filter(
        pk=project.pk
    ).exists()
    return render(
        request,
        "projects/project-details.html",
        {
            "project": project,
            "is_owner": is_owner,
            "is_participant": is_participant,
            "is_favorited": is_favorited,
        },
    )


@login_required
def project_create(request):
    form = ProjectForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        project.participants.add(request.user)
        messages.success(request, "Проект опубликован.")
        return redirect("project-detail", pk=project.pk)
    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": False},
    )


@login_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk and not request.user.is_staff:
        raise PermissionDenied
    form = ProjectForm(
        request.POST if request.method == "POST" else None, instance=project
    )
    if request.method == "POST" and form.is_valid():
        project = form.save()
        messages.success(request, "Изменения проекта сохранены.")
        return redirect("project-detail", pk=project.pk)
    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": True, "project": project},
    )


@login_required
@require_POST
def project_complete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk and not request.user.is_staff:
        return JsonResponse(
            {"status": "error", "error": "permission_denied"}, status=403
        )
    if project.status != "open":
        return JsonResponse(
            {"status": "error", "error": "project_already_closed"}, status=400
        )
    project.status = "closed"
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": "closed"})


@login_required
@require_POST
def project_toggle_participate(request, pk):
    project = get_object_or_404(Project, pk=pk)
    participated = project.participants.filter(pk=request.user.pk).exists()
    if participated:
        project.participants.remove(request.user)
    else:
        project.participants.add(request.user)
    return JsonResponse({"status": "ok", "participated": not participated})


@login_required
@require_POST
def project_toggle_favorite(request, pk):
    project = get_object_or_404(Project, pk=pk)
    favorited = request.user.favorites.filter(pk=project.pk).exists()
    if favorited:
        request.user.favorites.remove(project)
    else:
        request.user.favorites.add(project)
    return JsonResponse({"status": "ok", "favorited": not favorited})


@require_GET
def project_skill_autocomplete(request):
    query = request.GET.get("q", "").strip()
    skills = Skill.objects.filter(name__istartswith=query).order_by("name")[:10]
    return JsonResponse(list(skills.values("id", "name")), safe=False)


@login_required
@require_POST
def project_skill_add(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk and not request.user.is_staff:
        return JsonResponse(
            {"status": "error", "error": "permission_denied"}, status=403
        )
    data = _request_data(request)
    skill = None
    created = False
    skill_id = data.get("skill_id")
    raw_name = data.get("name")
    name = raw_name.strip() if isinstance(raw_name, str) else ""
    if skill_id not in (None, ""):
        try:
            skill = Skill.objects.get(pk=skill_id)
        except (Skill.DoesNotExist, TypeError, ValueError):
            return JsonResponse(
                {"status": "error", "error": "skill_not_found"}, status=404
            )
    elif name:
        if len(name) > 124:
            return JsonResponse(
                {"status": "error", "error": "skill_name_too_long"}, status=400
            )
        skill = Skill.objects.filter(name=name).first()
        if skill is None:
            skill = Skill.objects.create(name=name)
            created = True
    else:
        return JsonResponse(
            {"status": "error", "error": "skill_id_or_name_required"}, status=400
        )
    added = not project.skills.filter(pk=skill.pk).exists()
    if added:
        project.skills.add(skill)
    return JsonResponse({"skill_id": skill.pk, "created": created, "added": added})


@login_required
@require_POST
def project_skill_remove(request, pk, skill_pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk and not request.user.is_staff:
        return JsonResponse(
            {"status": "error", "error": "permission_denied"}, status=403
        )
    skill = get_object_or_404(Skill, pk=skill_pk)
    if not project.skills.filter(pk=skill.pk).exists():
        return JsonResponse(
            {"status": "error", "error": "skill_not_attached"}, status=400
        )
    project.skills.remove(skill)
    return JsonResponse({"status": "ok"})


@login_required
@require_POST
def project_delete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if not request.user.is_staff:
        raise PermissionDenied
    project.delete()
    messages.success(request, "Проект удалён.")
    return redirect("project-list")


# Aliases matching common Django view naming conventions.
project_list_view = project_list
project_details = project_detail
project_create_view = project_create
project_edit_view = project_edit
project_favorite_list = favorite_projects
