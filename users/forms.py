from django import forms
from django.contrib.auth.password_validation import validate_password

from .models import User
from .validation import normalize_phone, validate_github_url, validate_phone

EMAIL_EXISTS_ERROR = "Пользователь с таким email уже существует."
PHONE_EXISTS_ERROR = "Этот номер телефона уже используется."


class RegistrationForm(forms.Form):
    name = forms.CharField(label="Имя", max_length=124)
    surname = forms.CharField(label="Фамилия", max_length=124)
    email = forms.EmailField(label="Email")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    def clean_name(self):
        value = self.cleaned_data["name"].strip()
        if not value:
            raise forms.ValidationError("Это поле обязательно.")
        return value

    def clean_surname(self):
        value = self.cleaned_data["surname"].strip()
        if not value:
            raise forms.ValidationError("Это поле обязательно.")
        return value

    def clean_email(self):
        email = self.cleaned_data["email"].lower().strip()
        if not email:
            raise forms.ValidationError("Это поле обязательно.")
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(EMAIL_EXISTS_ERROR)
        return email

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not password.strip():
            raise forms.ValidationError("Это поле обязательно.")
        return password

    def save(self):
        return User.objects.create_user(
            email=self.cleaned_data["email"],
            password=self.cleaned_data["password"],
            name=self.cleaned_data["name"],
            surname=self.cleaned_data["surname"],
        )


class LoginForm(forms.Form):
    email = forms.EmailField(label="Email")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    def clean_email(self):
        return self.cleaned_data["email"].lower().strip()


class ProfileEditForm(forms.ModelForm):
    # Email is editable as promised by the general specification. It is
    # optional in the POST data for compatibility with the shorter form
    # described in the detailed recommendations; an omitted value preserves
    # the current address.
    email = forms.EmailField(label="Email", required=False)

    class Meta:
        model = User
        fields = ["name", "surname", "email", "avatar", "about", "phone", "github_url"]
        widgets = {"about": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["avatar"].required = False
        self.fields["phone"].required = False

    def clean_name(self):
        value = self.cleaned_data["name"].strip()
        if not value:
            raise forms.ValidationError("Это поле обязательно.")
        return value

    def clean_surname(self):
        value = self.cleaned_data["surname"].strip()
        if not value:
            raise forms.ValidationError("Это поле обязательно.")
        return value

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if not email:
            return self.instance.email
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(EMAIL_EXISTS_ERROR)
        return email

    def clean_phone(self):
        phone = validate_phone(self.cleaned_data.get("phone", ""))
        if phone:
            alternate = "8" + phone[2:] if phone.startswith("+7") else phone
            duplicate = User.objects.filter(phone__in=[phone, alternate]).exclude(
                pk=self.instance.pk
            )
            if duplicate.exists():
                raise forms.ValidationError(PHONE_EXISTS_ERROR)
        return phone

    def clean_github_url(self):
        return validate_github_url(self.cleaned_data.get("github_url", ""))

    def save(self, commit=True):
        user = super().save(commit=False)
        user.phone = normalize_phone(user.phone)
        user.email = user.email.lower().strip()
        if commit:
            user.save()
            self.save_m2m()
        return user


class ChangePasswordForm(forms.Form):
    old_password = forms.CharField(label="Текущий пароль", widget=forms.PasswordInput)
    new_password1 = forms.CharField(label="Новый пароль", widget=forms.PasswordInput)
    new_password2 = forms.CharField(label="Повторите пароль", widget=forms.PasswordInput)

    def __init__(self, *args, user=None, **kwargs):
        # Accept both ChangePasswordForm(data=..., user=...) and the
        # occasionally used ChangePasswordForm(user, data=...) style.
        if args and hasattr(args[0], "check_password"):
            user = args[0]
            args = args[1:]
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_old_password(self):
        old_password = self.cleaned_data["old_password"]
        if self.user is None or not self.user.check_password(old_password):
            raise forms.ValidationError("Неверный текущий пароль.")
        return old_password

    def clean(self):
        cleaned_data = super().clean()
        first = cleaned_data.get("new_password1")
        second = cleaned_data.get("new_password2")
        if first and second and first != second:
            self.add_error("new_password2", "Пароли не совпадают.")
        if first:
            try:
                validate_password(first, user=self.user)
            except forms.ValidationError as exc:
                self.add_error("new_password1", exc)
        return cleaned_data

    def save(self):
        if self.user is None:
            raise ValueError("A user is required to change a password")
        self.user.set_password(self.cleaned_data["new_password1"])
        self.user.save(update_fields=["password"])
        return self.user
