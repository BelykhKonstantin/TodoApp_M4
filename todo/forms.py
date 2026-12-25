from .models import Project, Task
from django.utils.text import slugify
from django.forms import inlineformset_factory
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
    ValidationError,
    DateInput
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
    class Meta: # Обязательный класс
        # Определяем модель, с которой работаем (обязательно)
        model = Project
        # Определяем поля, которые берем из модели (обязательно), избегаем fields = '__all__', чтобы не дать пользователю служебные поял
        fields = ("title", "slug", "description", "status", "deadline")
        #  Задает как поля формы превращаются в html(НЕОБ)
        widgets = { 
            "title": TextInput(
                attrs={"placeholder": "Например 'Личный кабинет'", "autofocus": True}
                ), # типа <input type="text" name="title" id="id_title" maxlength="255" placeholder="Например 'Личный кабинет'" autofocus>
            "deadline": DateInput(attrs={"type": "date"}), # <input type="date" name="deadline" id="id_deadline">
            "description": Textarea(attrs={"rows": 4}) # <textarea name="description" id="id_description" cols="40" rows="4"></textarea>
            }
        # Задает человекочитаемые подписи полей формы, не трогая модель (НЕОБ). По умолчанию Django берёт verbose_name каждого поля модели (или просто имя поля, если verbose не задан) — а labels переопределяет это для конкретной формы.
        labels = {"title": "Название"}
        # Подсказки под полями формы (НЕОБ). По умолчанию Django берёт help_text поля модели, а словарь в Meta переопределяет его
        help_texts = {"slug": "Часть адреса страницы"}
        # Cловарь с текстами сообщений об ошибках валидации(НЕОБ). Позволяет заменить «This field is required» на свое. Ключи второго уровня — коды ошибок, и для каждого типа поля они свои.
        error_messages = {"title": {"required": "Без названия никак"}}


    # Переопределяем, если нужно подстроить поля и виджеты при создании формы
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs) # Первым возьмется init mixin'а
        # поле slug необязательно: если пусто - соберем из название в save()
        self.fields["slug"].required = False

    # clean_<field> — валидация конкретного поля (обычно делают)
    def clean_deadline(self):
        deadline = self.cleaned_data.get("deadline")
        if deadline and self.instance._state.adding and deadline < timezone.localdate():
            raise ValidationError("Дедлайн нового проекта не может быть в прошлом")
        return deadline
 
    # save — нужно переопределить, только если при сохранении надо что-то сделать дополнительно (вложить файл, создать связанные объекты)
    def save(self, commit=True): # Классическая реализация save с генерацией slug
        project = super().save(commit=False) # Паттерн commit=False — ключевая идиома: сначала собрать объект без записи в базу, доделать, потом сохранить.
        #form.save(commit=False) → объект готов, но не в базе и без M2M — вызывающий код сам решает, когда сохранить (и тогда ещё раз вызвать save_m2m() после project.save()
        if not project.slug:
            project.slug = self._unique_slug(project.title, project.pk)
        if commit:
            project.save() # только теперь пишем в базу, появляется pk.
            self.save_m2m() #обязательная часть: после ручного сохранения с commit=False many-to-many не запишется. Без этой строки поля M2M из формы молча не сохранились бы
        return project

    # Генерируем slug
    @staticmethod
    def _unique_slug(title: str, pk: int | None) -> str:
        base = russian_slugify(title) or "project"
        candidate = base
        suffix = 2
        while Project.objects.filter(slug=candidate).exclude(pk=pk).exists():
            candidate = f"{base}-{suffix}"
            suffix += 1
        return candidate

    # clean — валидация с проверкой связей между полями (обычно делают)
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

class SubtaskForm(BootstrapFormMixin, ModelForm):
    """Подзадача: проект и родитель берутся из родительской задачи."""

    class Meta:
        model = Task
        fields = ("title", "status", "priority", "assignee", "estimated_hours", "due_date")
        widgets = {"due_date": DateInput(attrs={"type": "date"})}

    def __init__(self, *args, parent=None, **kwargs):
        # Родитель приходит из formset'а: form_kwargs={"parent": task}.
        # У ещё не сохранённой задачи instance.parent пуст, поэтому
        # одним self.instance.parent здесь не обойтись.
        self.parent_task = parent or self.instance.parent
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        parent = self.parent_task
        due_date = cleaned_data.get("due_date")
        if parent and parent.due_date and due_date and due_date > parent.due_date:
            self.add_error("due_date", "Срок подзадачи не может быть позже срока родителя.")
        return cleaned_data

    def save(self, commit=True):
        task = super().save(commit=False)
        # Формсет проставляет только parent. project у подзадачи обязателен,
        # поэтому наследуем его от родительской задачи.
        if self.parent_task:
            task.project = self.parent_task.project
        if commit:
            task.save()
            self.save_m2m()
        return task


SubtaskFormSet = inlineformset_factory(
    Task,
    Task,
    form=SubtaskForm,
    fk_name="parent",
    extra=1,
    can_delete=True,
) 