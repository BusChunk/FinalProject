import tempfile

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from .forms import ProfileEditForm, RegistrationForm
from .models import Skill, User

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix="teamfinder-test-media-")


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UserModelTests(TestCase):
    def test_create_user_generates_avatar_and_uses_email_login(self):
        user = User.objects.create_user(
            email="IVAN@EXAMPLE.COM",
            password="secret-password",
            name="Иван",
            surname="Иванов",
        )
        self.assertEqual(user.email, "ivan@example.com")
        self.assertTrue(user.check_password("secret-password"))
        self.assertTrue(user.avatar.name)
        self.assertEqual(user.get_full_name(), "Иван Иванов")
        self.assertEqual(User.USERNAME_FIELD, "email")

    def test_create_superuser_has_admin_flags(self):
        user = User.objects.create_superuser(
            email="admin@example.com",
            password="secret-password",
            name="Admin",
            surname="User",
        )
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_active)

    def test_phone_is_canonicalized(self):
        user = User.objects.create_user(
            email="phone@example.com",
            password="password",
            name="Phone",
            surname="User",
            phone="89123456789",
        )
        self.assertEqual(user.phone, "+79123456789")


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UserFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="user@example.com",
            password="old-password123",
            name="User",
            surname="One",
            phone="+79111111111",
        )
        self.other = User.objects.create_user(
            email="other@example.com",
            password="password123",
            name="Other",
            surname="Two",
            phone="+79222222222",
        )

    def test_registration_requires_unique_email(self):
        form = RegistrationForm(
            data={
                "name": "New",
                "surname": "User",
                "email": "USER@example.com",
                "password": "password123",
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_profile_phone_format_and_uniqueness(self):
        form = ProfileEditForm(
            data={
                "name": "User",
                "surname": "One",
                "phone": "89222222222",
                "github_url": "https://github.com/user",
            },
            instance=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

        form = ProfileEditForm(
            data={
                "name": "User",
                "surname": "One",
                "phone": "89123456789",
                "github_url": "https://example.com/not-github",
            },
            instance=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("github_url", form.errors)

    def test_profile_accepts_both_phone_formats_and_omitted_email(self):
        form = ProfileEditForm(
            data={
                "name": "User",
                "surname": "One",
                "phone": "89123456789",
                "github_url": "https://github.com/user",
            },
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.phone, "+79123456789")
        self.assertEqual(user.email, "user@example.com")


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UserViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="user@example.com",
            password="old-password123",
            name="User",
            surname="One",
        )

    def test_registration_redirects_to_login_without_authenticating(self):
        response = self.client.post(
            reverse("user-register"),
            {
                "name": "New",
                "surname": "Person",
                "email": "new@example.com",
                "password": "password123",
            },
        )
        self.assertRedirects(response, reverse("user-login"))
        self.assertTrue(User.objects.filter(email="new@example.com").exists())
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_empty_registration_post_shows_required_errors(self):
        response = self.client.post(reverse("user-register"), {})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertIn("name", response.context["form"].errors)

    def test_login_error_and_success(self):
        response = self.client.post(
            reverse("user-login"), {"email": self.user.email, "password": "wrong"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Неверный имейл или пароль")
        response = self.client.post(
            reverse("user-login"),
            {"email": self.user.email, "password": "old-password123"},
        )
        self.assertRedirects(response, reverse("project-list"))

    def test_change_password_and_logout(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("user-change-password"),
            {
                "old_password": "old-password123",
                "new_password1": "new-password123",
                "new_password2": "new-password123",
            },
        )
        self.assertRedirects(response, reverse("user-detail", args=[self.user.pk]))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("new-password123"))
        response = self.client.get(reverse("user-logout"))
        self.assertRedirects(response, reverse("project-list"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_only_owner_or_staff_can_edit_profile(self):
        other = User.objects.create_user(
            email="other@example.com", password="password123", name="Other", surname="User"
        )
        self.client.force_login(other)
        self.assertEqual(
            self.client.get(reverse("user-edit", args=[self.user.pk])).status_code, 403
        )
        self.client.force_login(self.user)
        self.assertEqual(
            self.client.get(reverse("user-edit", args=[self.user.pk])).status_code, 200
        )

    def test_user_skill_add_remove_and_permissions(self):
        other = User.objects.create_user(
            email="other@example.com", password="password123", name="Other", surname="User"
        )
        self.client.force_login(other)
        response = self.client.post(
            reverse("user-skill-add", args=[self.user.pk]), {"name": "Python"}
        )
        self.assertEqual(response.status_code, 403)

        self.client.force_login(self.user)
        response = self.client.post(
            reverse("user-skill-add", args=[self.user.pk]),
            data='{"name": "Python"}',
            content_type="application/json",
        )
        skill = Skill.objects.get(name="Python")
        self.assertEqual(response.json(), {"skill_id": skill.pk, "created": True, "added": True})
        response = self.client.post(
            reverse("user-skill-add", args=[self.user.pk]), {"skill_id": skill.pk}
        )
        self.assertEqual(response.json()["added"], False)
        response = self.client.post(reverse("user-skill-remove", args=[self.user.pk, skill.pk]))
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertTrue(Skill.objects.filter(pk=skill.pk).exists())

    def test_user_list_paginates_twelve_profiles(self):
        for index in range(12):
            User.objects.create_user(
                email=f"user{index}@example.com",
                password="password123",
                name=f"User{index}",
                surname="Test",
            )
        response = self.client.get(reverse("user-list"))
        self.assertEqual(len(response.context["participants"]), 12)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 2)
        response = self.client.get(reverse("user-list"), {"page": 2})
        self.assertEqual(len(response.context["participants"]), 1)

    def test_skill_autocomplete_is_ordered_and_limited(self):
        for index in range(12):
            Skill.objects.create(name=f"Skill {index:02d}")
        response = self.client.get(reverse("user-skills"), {"q": "skill"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 10)
        self.assertEqual(response.json()[0]["name"], "Skill 00")


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class DemoDataTests(TestCase):
    def test_seed_demo_creates_users_with_projects_and_is_idempotent(self):
        call_command("seed_demo", verbosity=0)
        demo_users = User.objects.filter(
            email__in=[
                "maria@example.com",
                "ivan@example.com",
                "anna@example.com",
            ]
        )
        self.assertEqual(demo_users.count(), 3)
        for user in demo_users:
            self.assertGreaterEqual(user.owned_projects.count(), 1)

        call_command("seed_demo", verbosity=0)
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(sum(user.owned_projects.count() for user in demo_users), 3)
