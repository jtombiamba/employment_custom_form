from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models

from utils.models import TimestampMixin, UUIDMixin

DEFAULT_CREDITS = 100


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra_fields)


class User(UUIDMixin, TimestampMixin, AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True, max_length=255)
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    credits = models.PositiveIntegerField(default=DEFAULT_CREDITS)
    last_topup_at = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ()

    class Meta:
        db_table = "users"

    def __str__(self):
        return self.email


class Child(UUIDMixin, TimestampMixin):
    """A lightweight child profile owned by a parent.

    Children have no login; they are only identified by name. ``is_active``
    supports soft deletion so historical playthroughs stay intact.
    """

    parent = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="children",
        db_column="parent_id",
    )
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "children"
        ordering = ["created_at"]  # noqa: RUF012

    def __str__(self):
        return self.name
