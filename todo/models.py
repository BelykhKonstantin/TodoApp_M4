"""Модели сквозного проекта TodoApp.

Модуль 4 добавляет к доменной модели формы и CRUD.
Модели Project, Tag, Task, Comment и ProjectMembership остаются
неизменными до конца курса — на них строятся модули 5–10.
"""

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse


class Project(models.Model):
    """Проект — контейнер для задач."""

    class Status(models.TextChoices):
        PLANNED = "planned", "Запланирован"
        ACTIVE = "active", "В работе"
        ON_HOLD = "on_hold", "Заморожен"
        DONE = "done", "Завершён"

    title = models.CharField("название", max_length=120)
    slug = models.SlugField("слаг", max_length=120, unique=True)
    description = models.TextField("описание", blank=True)
    status = models.CharField(
        "статус",
        max_length=10,
        choices=Status.choices,
        default=Status.PLANNED,
    )
    deadline = models.DateField("дедлайн", null=True, blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="владелец",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_projects",
        help_text="Свяжем с текущим пользователем в модуле 5, когда добавим вход.",
    )
    created_at = models.DateTimeField("создан", auto_now_add=True)
    updated_at = models.DateTimeField("обновлён", auto_now=True)

    class Meta:
        verbose_name = "проект"
        verbose_name_plural = "проекты"
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("todo:project_detail", kwargs={"slug": self.slug})

    @property
    def is_overdue(self) -> bool:
        """Дедлайн прошёл, а проект ещё не завершён."""
        from django.utils import timezone

        return bool(
            self.deadline
            and self.deadline < timezone.localdate()
            and self.status != self.Status.DONE
        )


class Tag(models.Model):
    """Метка задачи. В модуле 6 на ней покажем агрегацию и StringAgg."""

    name = models.CharField("название", max_length=40, unique=True)
    slug = models.SlugField("слаг", max_length=40, unique=True)

    class Meta:
        verbose_name = "метка"
        verbose_name_plural = "метки"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class Task(models.Model):
    """Задача проекта. Может быть подзадачей другой задачи."""

    class Status(models.TextChoices):
        TODO = "todo", "К выполнению"
        IN_PROGRESS = "in_progress", "В работе"
        REVIEW = "review", "На проверке"
        DONE = "done", "Готово"

    class Priority(models.TextChoices):
        LOW = "low", "Низкий"
        NORMAL = "normal", "Обычный"
        HIGH = "high", "Высокий"
        CRITICAL = "critical", "Критический"

    project = models.ForeignKey(
        Project,
        verbose_name="проект",
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    title = models.CharField("название", max_length=200)
    description = models.TextField("описание", blank=True)
    status = models.CharField(
        "статус",
        max_length=11,
        choices=Status.choices,
        default=Status.TODO,
    )
    priority = models.CharField(
        "приоритет",
        max_length=8,
        choices=Priority.choices,
        default=Priority.NORMAL,
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="исполнитель",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tasks",
    )
    parent = models.ForeignKey(
        "self",
        verbose_name="родительская задача",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="subtasks",
    )
    tags = models.ManyToManyField(Tag, verbose_name="метки", blank=True, related_name="tasks")
    estimated_hours = models.DecimalField(
        "оценка, ч",
        max_digits=5,
        decimal_places=1,
        default=1,
        validators=[MinValueValidator(0.5)],
    )
    due_date = models.DateField("срок", null=True, blank=True)
    completed_at = models.DateTimeField("завершена", null=True, blank=True)
    created_at = models.DateTimeField("создана", auto_now_add=True)
    updated_at = models.DateTimeField("обновлена", auto_now=True)

    class Meta:
        verbose_name = "задача"
        verbose_name_plural = "задачи"
        ordering = ("status", "-priority", "due_date")
        indexes = [models.Index(fields=["project", "status"])]

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("todo:project_detail", kwargs={"slug": self.project.slug})

    @property
    def is_overdue(self) -> bool:
        from django.utils import timezone

        return bool(
            self.due_date
            and self.due_date < timezone.localdate()
            and self.status != self.Status.DONE
        )


class Comment(models.Model):
    """Комментарий к задаче. Появится в шаблонах модуля 7."""

    task = models.ForeignKey(
        Task,
        verbose_name="задача",
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="автор",
        on_delete=models.CASCADE,
        related_name="comments",
    )
    text = models.TextField("текст")
    created_at = models.DateTimeField("создан", auto_now_add=True)

    class Meta:
        verbose_name = "комментарий"
        verbose_name_plural = "комментарии"
        ordering = ("created_at",)

    def __str__(self) -> str:
        return f"Комментарий {self.author} к «{self.task}»"


class ProjectMembership(models.Model):
    """Роль пользователя в проекте — основа объектных прав модуля 5."""

    class Role(models.TextChoices):
        OWNER = "owner", "Владелец"
        MANAGER = "manager", "Менеджер"
        DEVELOPER = "developer", "Разработчик"
        VIEWER = "viewer", "Наблюдатель"

    project = models.ForeignKey(
        Project,
        verbose_name="проект",
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="пользователь",
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    role = models.CharField("роль", max_length=9, choices=Role.choices, default=Role.DEVELOPER)
    joined_at = models.DateTimeField("вступил", auto_now_add=True)

    class Meta:
        verbose_name = "участник проекта"
        verbose_name_plural = "участники проекта"
        constraints = [
            models.UniqueConstraint(fields=["project", "user"], name="unique_project_member"),
        ]

    def __str__(self) -> str:
        return f"{self.user} — {self.get_role_display()} в «{self.project}»"
