from .models import Project, Task

from django.forms import (
    ModelForm, 
    CheckboxInput, 
    SelectMultiple, 
    Select, 
    DateInput,
    TextInput,
    Textarea
    )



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