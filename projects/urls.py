from django.urls import path

from . import views


urlpatterns = [
    path("", views.project_list, name="projects-index"),
    path("list/", views.project_list, name="project-list"),
    path("list", views.project_list),
    path("favorites/", views.favorite_projects, name="project-favorites"),
    path("favorites", views.favorite_projects),
    path("create-project/", views.project_create, name="project-create"),
    path("create-project", views.project_create),
    path("skills/", views.project_skill_autocomplete, name="project-skills"),
    path("skills", views.project_skill_autocomplete),
    # Also accept the list-relative favorite URL used by some templates.
    path("list/<int:pk>/toggle-favorite/", views.project_toggle_favorite),
    path("list/<int:pk>/toggle-favorite", views.project_toggle_favorite),
    path("<int:pk>/", views.project_detail, name="project-detail"),
    path("<int:pk>", views.project_detail),
    path("<int:pk>/edit/", views.project_edit, name="project-edit"),
    path("<int:pk>/edit", views.project_edit),
    path("<int:pk>/delete/", views.project_delete, name="project-delete"),
    path("<int:pk>/delete", views.project_delete),
    path("<int:pk>/complete/", views.project_complete, name="project-complete"),
    path("<int:pk>/complete", views.project_complete),
    path(
        "<int:pk>/toggle-participate/",
        views.project_toggle_participate,
        name="project-toggle-participate",
    ),
    path("<int:pk>/toggle-participate", views.project_toggle_participate),
    path(
        "<int:pk>/toggle-favorite/",
        views.project_toggle_favorite,
        name="project-toggle-favorite",
    ),
    path("<int:pk>/toggle-favorite", views.project_toggle_favorite),
    path(
        "<int:pk>/skills/add/",
        views.project_skill_add,
        name="project-skill-add",
    ),
    path("<int:pk>/skills/add", views.project_skill_add),
    path(
        "<int:pk>/skills/<int:skill_pk>/remove/",
        views.project_skill_remove,
        name="project-skill-remove",
    ),
    path("<int:pk>/skills/<int:skill_pk>/remove", views.project_skill_remove),
]
