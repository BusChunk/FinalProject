import tempfile

from django.test import TestCase, override_settings
from django.urls import reverse

from users.models import Skill, User

from .models import Project

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix="teamfinder-test-projects-media-")


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProjectTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            email="owner@example.com", password="password123", name="Owner", surname="One"
        )
        cls.other = User.objects.create_user(
            email="other@example.com", password="password123", name="Other", surname="Two"
        )
        cls.project = Project.objects.create(
            name="Team project",
            description="A useful project",
            owner=cls.owner,
            github_url="https://github.com/example/team-project",
        )
        cls.project.participants.add(cls.owner)

    def test_project_list_and_detail_are_public(self):
        response = self.client.get(reverse("project-list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.project.name)
        response = self.client.get(reverse("project-detail", args=[self.project.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["project"], self.project)

    def test_home_redirects_to_project_list(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("list", response.url)

    def test_project_creation_assigns_owner_and_participant(self):
        self.client.force_login(self.other)
        response = self.client.post(
            reverse("project-create"),
            {
                "name": "New project",
                "description": "Description",
                "status": "open",
                "github_url": "",
            },
        )
        project = Project.objects.get(name="New project")
        self.assertRedirects(response, reverse("project-detail", args=[project.pk]))
        self.assertEqual(project.owner, self.other)
        self.assertTrue(project.participants.filter(pk=self.other.pk).exists())

    def test_empty_project_post_shows_required_errors(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("project-create"), {})
        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)

    def test_only_owner_or_staff_can_edit_project(self):
        self.client.force_login(self.other)
        self.assertEqual(
            self.client.get(reverse("project-edit", args=[self.project.pk])).status_code, 403
        )
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("project-edit", args=[self.project.pk]),
            {"name": "Edited project", "description": "Edited", "status": "open", "github_url": ""},
        )
        self.assertRedirects(response, reverse("project-detail", args=[self.project.pk]))
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "Edited project")

    def test_complete_project_checks_owner_and_status(self):
        self.client.force_login(self.other)
        response = self.client.post(reverse("project-complete", args=[self.project.pk]))
        self.assertEqual(response.status_code, 403)
        self.client.force_login(self.owner)
        response = self.client.post(reverse("project-complete", args=[self.project.pk]))
        self.assertEqual(response.json(), {"status": "ok", "project_status": "closed"})
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "closed")
        self.assertEqual(
            self.client.post(reverse("project-complete", args=[self.project.pk])).status_code, 400
        )

    def test_favorite_toggle_and_private_favorites_page(self):
        self.client.force_login(self.other)
        response = self.client.post(reverse("project-toggle-favorite", args=[self.project.pk]))
        self.assertEqual(response.json(), {"status": "ok", "favorited": True})
        self.assertTrue(self.other.favorites.filter(pk=self.project.pk).exists())
        response = self.client.get(reverse("project-favorites"))
        self.assertContains(response, self.project.name)
        response = self.client.post(reverse("project-toggle-favorite", args=[self.project.pk]))
        self.assertEqual(response.json(), {"status": "ok", "favorited": False})

    def test_favorites_page_requires_login(self):
        response = self.client.get(reverse("project-favorites"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("user-login"), response.url)

    def test_participation_toggles_both_ways(self):
        self.client.force_login(self.other)
        response = self.client.post(reverse("project-toggle-participate", args=[self.project.pk]))
        self.assertTrue(response.json()["participated"])
        self.assertTrue(self.project.participants.filter(pk=self.other.pk).exists())
        response = self.client.post(reverse("project-toggle-participate", args=[self.project.pk]))
        self.assertFalse(response.json()["participated"])
        self.assertFalse(self.project.participants.filter(pk=self.other.pk).exists())

    def test_project_skill_add_duplicate_autocomplete_and_remove(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("project-skill-add", args=[self.project.pk]), {"name": "Python"}
        )
        skill = Skill.objects.get(name="Python")
        self.assertEqual(response.json(), {"skill_id": skill.pk, "created": True, "added": True})
        response = self.client.post(
            reverse("project-skill-add", args=[self.project.pk]), {"name": "Python"}
        )
        self.assertEqual(response.json(), {"skill_id": skill.pk, "created": False, "added": False})
        response = self.client.get(reverse("project-skills"), {"q": "py"})
        self.assertEqual(response.json(), [{"id": skill.pk, "name": "Python"}])
        response = self.client.post(
            reverse("project-skill-remove", args=[self.project.pk, skill.pk])
        )
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertFalse(self.project.skills.filter(pk=skill.pk).exists())
        self.assertTrue(Skill.objects.filter(pk=skill.pk).exists())

    def test_project_skill_management_is_owner_only(self):
        self.client.force_login(self.other)
        response = self.client.post(
            reverse("project-skill-add", args=[self.project.pk]), {"name": "Python"}
        )
        self.assertEqual(response.status_code, 403)

    def test_project_skill_filter_uses_exact_name(self):
        python = Skill.objects.create(name="Python")
        django = Skill.objects.create(name="Django")
        self.project.skills.add(python)
        other_project = Project.objects.create(name="Django project", owner=self.owner)
        other_project.skills.add(django)
        response = self.client.get(reverse("project-list"), {"skill": "Python"})
        self.assertEqual(list(response.context["projects"]), [self.project])
        self.assertEqual(response.context["active_skill"], "Python")
        self.assertEqual(set(response.context["all_skills"]), {python, django})

    def test_project_list_paginates_twelve_items(self):
        for index in range(13):
            Project.objects.create(name=f"Project {index}", owner=self.owner)
        response = self.client.get(reverse("project-list"))
        self.assertEqual(len(response.context["projects"]), 12)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 2)
        response = self.client.get(reverse("project-list"), {"page": 2})
        self.assertEqual(len(response.context["projects"]), 2)

    def test_user_skill_filter_and_variant_one_filters(self):
        python = Skill.objects.create(name="Python")
        self.owner.skills.add(python)
        response = self.client.get(reverse("user-list"), {"skill": "Python"})
        self.assertEqual(list(response.context["participants"]), [self.owner])

        self.client.force_login(self.other)
        self.other.favorites.add(self.project)
        response = self.client.get(reverse("user-list"), {"filter": "favorite_authors"})
        self.assertEqual(list(response.context["participants"]), [self.owner])

        self.client.force_login(self.owner)
        self.project.participants.add(self.other)
        response = self.client.get(reverse("user-list"), {"filter": "project_participants"})
        # The owner is added as a participant when a project is created.
        self.assertEqual(list(response.context["participants"]), [self.other, self.owner])

    def test_remaining_variant_one_filters_and_user_order(self):
        self.project.participants.add(self.other)
        self.other.favorites.add(self.project)

        self.client.force_login(self.other)
        response = self.client.get(reverse("user-list"), {"filter": "participation_authors"})
        self.assertEqual(list(response.context["participants"]), [self.owner])

        self.client.force_login(self.owner)
        response = self.client.get(reverse("user-list"), {"filter": "project_fans"})
        self.assertEqual(list(response.context["participants"]), [self.other])
        response = self.client.get(reverse("user-list"))
        self.assertEqual(list(response.context["participants"]), [self.other, self.owner])
        response = self.client.get(reverse("user-list"), {"order": "oldest"})
        self.assertEqual(list(response.context["participants"]), [self.owner, self.other])

    def test_skill_add_accepts_json_and_checks_ownership(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("project-skill-add", args=[self.project.pk]),
            data='{"name": "PostgreSQL"}',
            content_type="application/json",
        )
        skill = Skill.objects.get(name="PostgreSQL")
        self.assertEqual(response.json()["skill_id"], skill.pk)
        self.assertTrue(response.json()["created"])
        self.assertTrue(response.json()["added"])
