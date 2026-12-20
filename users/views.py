import json

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from .forms import ChangePasswordForm, LoginForm, ProfileEditForm, RegistrationForm
from .models import Skill, User


USER_FILTERS = {
    "favorite_authors": "Авторы избранных проектов",
    "participation_authors": "Авторы проектов, в которых я участвую",
    "project_fans": "Пользователи, которым нравятся мои проекты",
    "project_participants": "Участники моих проектов",
}
FILTER_ALIASES = {
    "1": "favorite_authors",
    "2": "participation_authors",
    "3": "project_fans",
    "4": "project_participants",
    "favorite": "favorite_authors",
    "favorites": "favorite_authors",
    "favorited": "favorite_authors",
    "favorited_authors": "favorite_authors",
    "authors_favorites": "favorite_authors",
    "interested_authors": "favorite_authors",
    "participate": "participation_authors",
    "participation": "participation_authors",
    "participated": "participation_authors",
    "participated_authors": "participation_authors",
    "authors_participation": "participation_authors",
    "authors_of_participated_projects": "participation_authors",
    "fans": "project_fans",
    "likes": "project_fans",
    "liked": "project_fans",
    "liked_my_projects": "project_fans",
    "users_liking_my_projects": "project_fans",
    "participants": "project_participants",
    "members": "project_participants",
    "project_members": "project_participants",
    "my_participants": "project_participants",
}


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


def register(request):
    if request.user.is_authenticated:
        return redirect("project-list")
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Аккаунт успешно создан. Добро пожаловать!")
        return redirect("project-list")
    return render(request, "users/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("project-list")
    form = LoginForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = authenticate(
            request,
            email=form.cleaned_data["email"],
            password=form.cleaned_data["password"],
        )
        if user is None:
            form.add_error(None, "Неверный имейл или пароль")
        else:
            login(request, user)
            return redirect("project-list")
    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("project-list")


def user_list(request):
    sort_order = "id" if request.GET.get("order") in {"oldest", "asc"} else "-id"
    participants = User.objects.all().order_by(sort_order).prefetch_related("skills")
    active_filter = None
    active_skill = request.GET.get("skill", "").strip() or None

    if active_skill:
        participants = participants.filter(skills__name=active_skill).distinct()

    requested_filter = request.GET.get("filter", "").strip()
    requested_filter = FILTER_ALIASES.get(requested_filter, requested_filter)
    # The variant-1 filters are meaningful only for an authenticated user.
    if request.user.is_authenticated and requested_filter in USER_FILTERS:
        active_filter = requested_filter
        if active_filter == "favorite_authors":
            participants = participants.filter(
                owned_projects__in=request.user.favorites.all()
            )
        elif active_filter == "participation_authors":
            participants = participants.filter(
                owned_projects__in=request.user.participated_projects.all()
            )
        elif active_filter == "project_fans":
            participants = participants.filter(favorites__owner=request.user)
        elif active_filter == "project_participants":
            participants = participants.filter(participated_projects__owner=request.user)
        participants = participants.distinct().order_by(sort_order)

    page_obj, paginator = _page(participants, request)
    return render(
        request,
        "users/participants.html",
        {
            "participants": page_obj.object_list,
            "page_obj": page_obj,
            "paginator": paginator,
            "all_skills": Skill.objects.all().order_by("name"),
            "active_skill": active_skill,
            "active_filter": active_filter,
            "sort_order": sort_order,
            "user_filters": USER_FILTERS,
        },
    )


def user_detail(request, pk):
    profile = get_object_or_404(
        User.objects.prefetch_related("skills", "owned_projects"), pk=pk
    )
    return render(
        request,
        "users/user-details.html",
        {
            "user": profile,
            "profile": profile,
            "is_owner": request.user.is_authenticated and request.user.pk == profile.pk,
            "can_edit": request.user.is_authenticated
            and (request.user.pk == profile.pk or request.user.is_staff),
        },
    )


@login_required
def edit_profile(request, pk=None):
    profile = request.user if pk is None else get_object_or_404(User, pk=pk)
    if profile.pk != request.user.pk and not request.user.is_staff:
        from django.core.exceptions import PermissionDenied

        raise PermissionDenied
    form = ProfileEditForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
        instance=profile,
    )
    if request.method == "POST" and form.is_valid():
        profile = form.save()
        messages.success(request, "Профиль сохранён.")
        return redirect("user-detail", pk=profile.pk)
    return render(
        request,
        "users/edit_profile.html",
        {"form": form, "profile": profile, "user": profile, "can_edit": True},
    )


@login_required
def change_password(request, pk=None):
    profile = request.user if pk is None else get_object_or_404(User, pk=pk)
    if profile.pk != request.user.pk and not request.user.is_staff:
        from django.core.exceptions import PermissionDenied

        raise PermissionDenied
    form = ChangePasswordForm(
        request.POST if request.method == "POST" else None, user=profile
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        if profile.pk == request.user.pk:
            update_session_auth_hash(request, profile)
        messages.success(request, "Пароль успешно изменён.")
        return redirect("user-detail", pk=profile.pk)
    return render(
        request,
        "users/change_password.html",
        {"form": form, "profile": profile, "is_admin_change": profile.pk != request.user.pk},
    )


@require_GET
def user_skill_autocomplete(request):
    query = request.GET.get("q", "").strip()
    skills = Skill.objects.filter(name__istartswith=query).order_by("name")[:10]
    return JsonResponse(list(skills.values("id", "name")), safe=False)


@login_required
@require_POST
def user_skill_add(request, pk):
    profile = get_object_or_404(User, pk=pk)
    if profile.pk != request.user.pk and not request.user.is_staff:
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
    added = not profile.skills.filter(pk=skill.pk).exists()
    if added:
        profile.skills.add(skill)
    return JsonResponse({"skill_id": skill.pk, "created": created, "added": added})


@login_required
@require_POST
def user_skill_remove(request, pk, skill_pk):
    profile = get_object_or_404(User, pk=pk)
    if profile.pk != request.user.pk and not request.user.is_staff:
        return JsonResponse(
            {"status": "error", "error": "permission_denied"}, status=403
        )
    skill = get_object_or_404(Skill, pk=skill_pk)
    if not profile.skills.filter(pk=skill.pk).exists():
        return JsonResponse(
            {"status": "error", "error": "skill_not_attached"}, status=400
        )
    profile.skills.remove(skill)
    return JsonResponse({"status": "ok"})


# Short aliases are useful to projects that import views by their route name.
user_register = register
user_login = login_view
user_logout = logout_view
user_edit = edit_profile
user_change_password = change_password
