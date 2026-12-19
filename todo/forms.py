from .models import Project, Task
from django.utils.text import slugify
from django.utils import timezone
from django.forms import (
    ModelForm, 
    CheckboxInput,
    NumberInput, 
    SelectMultiple, 
    Select, 
    DateInput,
    TextInput,
    Textarea,
    ValidationError
    )


TRANSLIT_TABLE = str.maketrans({
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "h", "ц": "c", "ч": "ch", "ш": "sh", "щ": "sch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
})


def russian_slugify(value: str) -> str:
    return slugify(value.lower().translate(TRANSLIT_TABLE))



class BootstrapFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            css = widget.attrs.get("class", "")
            if isinstance(widget, CheckboxInput):
                widget.attrs["class"] = f"form-check-input {css}".strip()
            elif isinstance(widget, SelectMultiple):
                widget.attrs["class"] = f"form-select {css}".strip()
                widget.attrs.setdefault("size", 4)
            elif isinstance(widget, Select):
                widget.attrs["class"] = f"form-select {css}".strip()
            else:
                widget.attrs["class"] = f"form-control {css}".strip()


class ProjectForm(BootstrapFormMixin, ModelForm):
    """ Создание и редактирование проекта """
    class Meta:
        model = Project
        fields = ("title", "slug", "description", "status", "deadline")
        widgets = {
            "title": TextInput(
                attrs={"placeholder": "Например 'Личный кабинет'", "autofocus": True}
                ),
            "deadline": DateInput(attrs={"type": "date"}),
            "description": Textarea(attrs={"rows": 4})
            }
        labels = {"title": "Название"}
        help_texts = {"slug": "Часть адреса страницы"}
        error_messages = {"title": {"required": "Без названия никак"}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # поле slug необязательно: если пусто - соберем из название в save()
        self.fields["slug"].required = False

    def clean_deadline(self):
        deadline = self.cleaned_data.get("deadline")
        if deadline and self.instance._state.adding and deadline < timezone.localdate():
            raise ValidationError("Дедлайн нового проекта не может быть в прошлом")
        return deadline

    def save(self, commit=True):
        project = super().save(commit=False)
        if not project.slug:
            project.slug = self._unique_slug(project.title, project.pk)
        if commit:
            project.save()
            self.save_m2m()
        return project

    @staticmethod
    def _unique_slug(title: str, pk: int | None) -> str:
        base = russian_slugify(title) or "project"
        candidate = base
        suffix = 2
        while Project.objects.filter(slug=candidate).exclude(pk=pk).exists():
            candidate = f"{base}-{suffix}"
            suffix += 1
        return candidate

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get("status")
        if status in {Project.Status.ACTIVE, Project.Status.DONE} and not cleaned.get("deadline"):
            raise ValidationError("Для проекта в работе нужен дедлайн.")
        return cleaned


class TaskForm(BootstrapFormMixin, ModelForm): 
    class Meta:
        model = Task
        fields = (
            "project", 
            "title", 
            "description", 
            "status", 
            "priority", 
            "assignee", 
            "tags", 
            "estimated_hours", 
            "due_date"
            )
        widgets = {
            "title": TextInput(attrs={"placeholder": "Что нужно сделать?"}),
            "description": Textarea(attrs={"rows": 4}),
            "due_date": DateInput(attrs={"type": "date"}),
            "estimated_hours": NumberInput(attrs={"step": "0.5", "min": "0.5"}),
        }
    def clean_title(self):
        title = self.cleaned_data.get("title")
        if not title:
            return title
        title = title.strip()
        project = self.cleaned_data.get("project")
        if project:
            duplicates = Task.objects.filter(
                project=project,
                title__iexact=title,
                parent__isnull=True,
            ).exclude(pk=self.instance.pk)
            if duplicates.exists():
                raise ValidationError("В этом проекте уже есть задача с таким названием.")
        return title

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("status") == Task.Status.DONE and not cleaned.get("assignee"):
            self.add_error("assignee", "Закрытую задачу нужно на кого-то записать.")
        return cleaned