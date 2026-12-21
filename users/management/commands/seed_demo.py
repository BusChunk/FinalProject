"""Create a small, repeatable TeamFinder demo dataset."""

from django.core.management.base import BaseCommand
from django.db import transaction

from projects.models import Project
from users.models import Skill, User


class Command(BaseCommand):
    help = "Create several demo users, projects, skills and favorites (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--password", default="password123", help="Password for demo users")

    @transaction.atomic
    def handle(self, *args, **options):
        password = options["password"]
        people = [
            ("maria@example.com", "Мария", "Иванова"),
            ("ivan@example.com", "Иван", "Петров"),
            ("anna@example.com", "Анна", "Смирнова"),
        ]
        users = []
        for email, name, surname in people:
            user = User.objects.filter(email=email).first()
            if user is None:
                user = User.objects.create_user(
                    email=email,
                    password=password,
                    name=name,
                    surname=surname,
                    about="Участник TeamFinder и энтузиаст pet-проектов.",
                    github_url=f"https://github.com/{email.split('@')[0]}",
                )
            users.append(user)
        maria, ivan, anna = users

        python = Skill.objects.get_or_create(name="Python")[0]
        django = Skill.objects.get_or_create(name="Django")[0]
        postgres = Skill.objects.get_or_create(name="PostgreSQL")[0]
        design = Skill.objects.get_or_create(name="UI/UX design")[0]
        maria.skills.add(python, django)
        ivan.skills.add(python, postgres)
        anna.skills.add(design)

        project_data = [
            (
                maria,
                "TeamFinder",
                "Платформа для поиска единомышленников " "для pet-проектов.",
                [python, django, postgres],
            ),
            (
                ivan,
                "Open Source Radar",
                "Сервис для отслеживания интересных " "open source проектов.",
                [python, postgres],
            ),
            (
                anna,
                "Design Systems",
                "Набор доступных компонентов " "для небольших веб-приложений.",
                [design],
            ),
        ]
        projects = []
        for owner, name, description, skills in project_data:
            project = Project.objects.filter(owner=owner, name=name).first()
            if project is None:
                owner_slug = owner.email.split("@")[0]
                project_slug = name.lower().replace(" ", "-")
                project = Project.objects.create(
                    owner=owner,
                    name=name,
                    description=description,
                    github_url=(f"https://github.com/{owner_slug}/{project_slug}"),
                )
            project.participants.add(owner)
            project.skills.add(*skills)
            projects.append(project)

        maria.favorites.add(projects[1], projects[2])
        ivan.favorites.add(projects[0])
        projects[0].participants.add(ivan)
        projects[2].participants.add(maria)
        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data is ready: {len(users)} users, {len(projects)} projects. "
                f"Demo login: maria@example.com / {password}"
            )
        )
