from django.urls import path

from . import views


urlpatterns = [
    path("", views.user_list, name="users-index"),
    path("list/", views.user_list, name="user-list"),
    path("list", views.user_list),
    path("register/", views.register, name="user-register"),
    path("register", views.register),
    path("login/", views.login_view, name="user-login"),
    path("login", views.login_view),
    path("logout/", views.logout_view, name="user-logout"),
    path("logout", views.logout_view),
    path("change-password/", views.change_password, name="user-change-password"),
    path("change-password", views.change_password),
    path("edit/", views.edit_profile, name="profile-edit"),
    path("edit", views.edit_profile),
    path("skills/", views.user_skill_autocomplete, name="user-skills"),
    path("skills", views.user_skill_autocomplete),
    path("<int:pk>/", views.user_detail, name="user-detail"),
    path("<int:pk>", views.user_detail),
    path("<int:pk>/edit/", views.edit_profile, name="user-edit"),
    path("<int:pk>/edit", views.edit_profile),
    path("<int:pk>/change-password/", views.change_password, name="admin-change-password"),
    path("<int:pk>/change-password", views.change_password),
    path("<int:pk>/skills/add/", views.user_skill_add, name="user-skill-add"),
    path("<int:pk>/skills/add", views.user_skill_add),
    path(
        "<int:pk>/skills/<int:skill_pk>/remove/",
        views.user_skill_remove,
        name="user-skill-remove",
    ),
    path("<int:pk>/skills/<int:skill_pk>/remove", views.user_skill_remove),
]
