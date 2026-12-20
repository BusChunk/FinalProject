from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import include, path
from django.views.static import serve

from projects import views as project_views


def home(request):
    return redirect("project-list")


urlpatterns = [
    path("", home, name="home"),
    path("admin/", admin.site.urls),
    path("users/", include("users.urls")),
    path("projects/", include("projects.urls")),
    # The original specification uses both /project/ and /projects/.
    # Keep the singular spelling as aliases without changing named URLs.
    path("project/", project_views.project_list),
    path("project/list/", project_views.project_list),
    path("project/list", project_views.project_list),
    path("project/favorites/", project_views.favorite_projects),
    path("project/favorites", project_views.favorite_projects),
    path("project/create-project/", project_views.project_create),
    path("project/create-project", project_views.project_create),
    path("project/skills/", project_views.project_skill_autocomplete),
    path("project/skills", project_views.project_skill_autocomplete),
    path("project/<int:pk>/", project_views.project_detail),
    path("project/<int:pk>", project_views.project_detail),
    path("project/<int:pk>/edit/", project_views.project_edit),
    path("project/<int:pk>/edit", project_views.project_edit),
    path("project/<int:pk>/complete/", project_views.project_complete),
    path("project/<int:pk>/complete", project_views.project_complete),
    path(
        "project/<int:pk>/toggle-participate/",
        project_views.project_toggle_participate,
    ),
    path("project/<int:pk>/toggle-participate", project_views.project_toggle_participate),
    path("project/<int:pk>/toggle-favorite/", project_views.project_toggle_favorite),
    path("project/<int:pk>/toggle-favorite", project_views.project_toggle_favorite),
    path("project/<int:pk>/skills/add/", project_views.project_skill_add),
    path("project/<int:pk>/skills/add", project_views.project_skill_add),
    path(
        "project/<int:pk>/skills/<int:skill_pk>/remove/",
        project_views.project_skill_remove,
    ),
    path(
        "project/<int:pk>/skills/<int:skill_pk>/remove",
        project_views.project_skill_remove,
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    # Small self-contained deployment option; production installations with
    # object storage can replace this route with their media provider.
    urlpatterns += [
        path("media/<path:path>", serve, {"document_root": settings.MEDIA_ROOT})
    ]
