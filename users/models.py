import hashlib
import html
import io
import uuid

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.db.models import Q
from django.core.files.base import ContentFile

from .managers import UserManager


class Skill(models.Model):
    """A technology that can be attached to users and/or projects."""

    name = models.CharField("Название навыка", max_length=124, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"

    def save(self, *args, **kwargs):
        if isinstance(self.name, str):
            self.name = self.name.strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("Email", unique=True)
    name = models.CharField("Имя", max_length=124)
    surname = models.CharField("Фамилия", max_length=124)
    avatar = models.ImageField("Аватар", upload_to="avatars/", blank=True)
    phone = models.CharField("Телефон", max_length=12, blank=True, default="")
    github_url = models.URLField("Ссылка на GitHub", blank=True, default="")
    about = models.TextField("О себе", max_length=256, blank=True, default="")
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Администратор", default=False)
    date_joined = models.DateTimeField("Дата регистрации", auto_now_add=True)

    # Variant 1: projects saved by this user.
    favorites = models.ManyToManyField(
        "projects.Project",
        related_name="interested_users",
        blank=True,
        verbose_name="Избранные проекты",
    )
    # Variants 2 and 3 share one skill catalogue.
    skills = models.ManyToManyField(
        Skill, related_name="users", blank=True, verbose_name="Навыки"
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        ordering = ["id"]
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        constraints = [
            models.UniqueConstraint(
                fields=["phone"],
                condition=~Q(phone=""),
                name="unique_nonempty_user_phone",
            )
        ]

    def __str__(self):
        return self.email

    def get_full_name(self):
        return f"{self.name} {self.surname}".strip()

    def get_short_name(self):
        return self.name

    @property
    def full_name(self):
        return self.get_full_name()

    def save(self, *args, **kwargs):
        original_email = self.email
        original_phone = self.phone
        self.email = self.email.lower().strip() if self.email else self.email
        self.phone = self._normalize_phone(self.phone)
        changed_fields = set()
        if self.email != original_email:
            changed_fields.add("email")
        if self.phone != original_phone:
            changed_fields.add("phone")
        if not self.avatar and (self.name or self.email):
            self._generate_initial_avatar()
            changed_fields.add("avatar")
        # Keep normalization and generated avatars persistent even when a
        # caller saves only one field (for example, a password update).
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = list(
                set(kwargs["update_fields"]).union(changed_fields)
            )
        super().save(*args, **kwargs)

    @staticmethod
    def _normalize_phone(phone):
        if not phone:
            return ""
        phone = str(phone).strip().replace(" ", "").replace("-", "")
        # Store both accepted formats in one canonical format. This also
        # makes the uniqueness check independent of the entered format.
        if len(phone) == 11 and phone.startswith("8") and phone.isdigit():
            return "+7" + phone[1:]
        return phone

    def _generate_initial_avatar(self):
        """Create a small, muted initial avatar before the first DB save."""
        initial = (self.name.strip() or self.email or "U")[0].upper()
        seed = hashlib.md5((self.email or self.name).encode("utf-8")).hexdigest()
        palette = [
            ("#DCE8F5", "#31516B"),
            ("#E4E0F3", "#51466B"),
            ("#DDEBE3", "#355E49"),
            ("#F1E3D5", "#6B5138"),
            ("#E8E2D5", "#5B543C"),
            ("#F0DDE5", "#6B4056"),
        ]
        background, foreground = palette[int(seed[:8], 16) % len(palette)]
        filename = f"avatar_{uuid.uuid4().hex}.png"
        try:
            from PIL import Image, ImageDraw, ImageFont

            image = Image.new("RGB", (256, 256), background)
            draw = ImageDraw.Draw(image)
            font = None
            for font_path in (
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
            ):
                try:
                    font = ImageFont.truetype(font_path, 112)
                    break
                except OSError:
                    continue
            if font is None:
                try:
                    font = ImageFont.load_default(size=112)
                except TypeError:
                    font = ImageFont.load_default()
            bbox = draw.textbbox((0, 0), initial, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            draw.text(
                ((256 - text_width) / 2 - bbox[0], (256 - text_height) / 2 - bbox[1]),
                initial,
                font=font,
                fill=foreground,
            )
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            self.avatar.save(filename, ContentFile(buffer.getvalue()), save=False)
        except Exception:
            # SVG is a dependency-free fallback and remains a valid image
            # for browsers when Pillow or a font is unavailable.
            svg = (
                f'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256">'
                f'<rect width="256" height="256" fill="{background}"/>'
                f'<text x="128" y="158" text-anchor="middle" font-size="112" '
                f'font-family="Arial,sans-serif" fill="{foreground}">'
                f'{html.escape(initial)}</text></svg>'
            )
            self.avatar.save(
                f"avatar_{uuid.uuid4().hex}.svg",
                ContentFile(svg.encode("utf-8")),
                save=False,
            )
