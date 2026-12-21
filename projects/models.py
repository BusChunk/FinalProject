from django.conf import settings
from django.db import models

from users.models import Skill, User


class Project(models.Model):
    STATUS_CHOICES = [("open", "Open"), ("closed", "Closed")]

    name = models.CharField("Название проекта", max_length=200)
    description = models.TextField("Описание проекта", blank=True, default="")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_projects",
        verbose_name="Автор",
    )
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    github_url = models.URLField("Ссылка на GitHub", blank=True, default="")
    status = models.CharField("Статус", max_length=6, choices=STATUS_CHOICES, default="open")
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="participated_projects",
        blank=True,
        verbose_name="Участники",
    )
    # Variant 3: required technologies for this project.
    skills = models.ManyToManyField(
        Skill,
        related_name="projects",
        blank=True,
        verbose_name="Необходимые навыки",
    )

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"
        indexes = [
            models.Index(fields=["-created_at"], name="project_created_idx"),
            models.Index(fields=["status"], name="project_status_idx"),
        ]

    def __str__(self):
        return self.name

    @property
    def is_open(self):
        return self.status == "open"

    @property
    def status_label(self):
        labels = {"open": "Открыт", "closed": "Закрыт"}
        return labels.get(self.status, self.get_status_display())


# Re-exported for callers that keep all project-related models in this module.
__all__ = ["Project", "Skill", "User"]
