"""Наполнение базы демонстрационными данными: uv run python manage.py seed_demo."""

import datetime as dt

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from todo.models import Comment, Project, ProjectMembership, Tag, Task


class Command(BaseCommand):
    help = "Создаёт демо-данные TodoApp: пользователей, проекты, задачи и метки."

    def handle(self, *args, **options):
        User = get_user_model()
        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@example.com", "is_staff": True, "is_superuser": True},
        )
        if created:
            admin.set_password("admin12345")
            admin.save()
            self.stdout.write(self.style.SUCCESS("Создан пользователь admin / admin12345"))

        dev, created = User.objects.get_or_create(
            username="dev",
            defaults={"email": "dev@example.com", "first_name": "Анна", "last_name": "Смирнова"},
        )
        if created:
            dev.set_password("dev12345")
            dev.save()

        today = dt.date.today()
        tags = {}
        for name in ("backend", "frontend", "bug", "docs", "design"):
            tags[name], _ = Tag.objects.get_or_create(name=name, defaults={"slug": name})

        projects_data = [
            {
                "title": "Личный кабинет",
                "slug": "personal-cabinet",
                "status": Project.Status.ACTIVE,
                "deadline": today + dt.timedelta(days=30),
                "description": "Перевод личного кабинета на Django 6.1.",
                "tasks": [
                    ("Спроектировать модели", Task.Status.DONE, Task.Priority.HIGH, 4, ["backend"]),
                    ("Форма редактирования профиля", Task.Status.IN_PROGRESS, Task.Priority.CRITICAL, 6, ["backend", "frontend"]),
                    ("Валидация телефона", Task.Status.TODO, Task.Priority.NORMAL, 2, ["bug"]),
                ],
            },
            {
                "title": "Внутренний портал",
                "slug": "portal",
                "status": Project.Status.PLANNED,
                "deadline": today + dt.timedelta(days=60),
                "description": "Портал для заявок сотрудников.",
                "tasks": [
                    ("Согласовать объём", Task.Status.TODO, Task.Priority.HIGH, 3, ["docs"]),
                    ("Прототип канбана", Task.Status.TODO, Task.Priority.LOW, 8, ["design", "frontend"]),
                ],
            },
        ]

        for data in projects_data:
            project, _ = Project.objects.get_or_create(
                slug=data["slug"],
                defaults={
                    "title": data["title"],
                    "description": data["description"],
                    "status": data["status"],
                    "deadline": data["deadline"],
                    "owner": admin,
                },
            )
            ProjectMembership.objects.get_or_create(
                project=project, user=admin, defaults={"role": ProjectMembership.Role.OWNER}
            )
            ProjectMembership.objects.get_or_create(
                project=project, user=dev, defaults={"role": ProjectMembership.Role.DEVELOPER}
            )

            for index, (title, status, priority, hours, tag_names) in enumerate(data["tasks"]):
                task, _ = Task.objects.get_or_create(
                    project=project,
                    title=title,
                    defaults={
                        "status": status,
                        "priority": priority,
                        "assignee": dev if index % 2 else admin,
                        "estimated_hours": hours,
                        "due_date": today + dt.timedelta(days=7 + index * 3),
                        "description": f"Подробности по задаче «{title}» обсуждаем в комментариях.",
                    },
                )
                task.tags.set([tags[name] for name in tag_names])
                Comment.objects.get_or_create(
                    task=task,
                    author=admin,
                    defaults={"text": "Начинаем с малого: сначала форма, потом права доступа."},
                )

        self.stdout.write(self.style.SUCCESS("Демо-данные готовы: 2 проекта, 5 задач, 5 меток."))

