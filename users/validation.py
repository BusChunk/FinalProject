from urllib.parse import urlparse

from django.core.exceptions import ValidationError


def normalize_phone(value):
    """Return the canonical +7... representation of an accepted phone."""
    if not value:
        return ""
    value = str(value).strip().replace(" ", "").replace("-", "")
    if len(value) == 11 and value.startswith("8") and value.isdigit():
        return "+7" + value[1:]
    return value


def validate_phone(value):
    value = normalize_phone(value)
    if not value:
        return ""
    # 8XXXXXXXXXX and +7XXXXXXXXXX are the two formats from the task.
    if not (len(value) == 12 and value.startswith("+7") and value[2:].isdigit()):
        raise ValidationError(
            "Введите телефон в формате 8XXXXXXXXXX или +7XXXXXXXXXX."
        )
    return value


def validate_github_url(value):
    if not value:
        return ""
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or (parsed.hostname or "").lower() not in {
        "github.com",
        "www.github.com",
    }:
        raise ValidationError("Ссылка должна вести на github.com.")
    return value
