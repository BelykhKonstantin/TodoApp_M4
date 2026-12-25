from django.shortcuts import render
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ProjectForm, TaskForm, SubtaskFormSet
from .models import Project, Task
from django.utils import timezone


def project_list(request):
    projects = Project.objects.all()
    for prj in projects:
        print(prj.__dict__,f', prj.get_absolute_url: {prj.get_absolute_url()}', f', prj.get_status_display: {prj.get_status_display()}')
    return render(request, "todo/project_list.html", {"projects": projects})


def project_create(request): # классическая Django-вью с паттерном PRG, и в ней есть все ключевые идиомы.
    # HttpRequest — центральный объект Django-запроса. Когда браузер стучится в ваш URL, Django разбирает HTTP-сообщение, собирает из него этот объект и передаёт во вью первым аргументом. 
    # Всё, что знает сервер о запросе, живёт в нём.
    # Атрибуты запроса
    # Атрибут	        Что содержит	                                    Пример
    # method	        строка метода, всегда в верхнем регистре	        "GET", "POST"
    # GET	            параметры после ? в URL	                            QueryDict: {'page': ['2']}
    # POST	            данные формы из тела	                            QueryDict: {'title': ['Отчёт']}
    # FILES	            загруженные файлы	                                MultiValueDict
    # COOKIES	        куки	                                            обычный dict
    # META	            заголовки и окружение сервера	                    см. ниже
    # path	            путь URL без домена и ?	                            /todo/projects/
    # get_full_path()	путь + строка запроса	                            /todo/projects/?page=2
    # scheme	        протокол	                                        "https"
    # content_type	    MIME тела запроса	                                application/json
    # body	            сырое тело запроса, байты	                        для JSON и нестандартных форматов
    # user	            текущий пользователь	                            из auth-мидлвари
    # session	        сессия	                                            dict-подобный объект
    # headers	        удобный доступ к заголовкам (с Django 4.2)	        request.headers['User-Agent']

    form = ProjectForm(request.POST or None) 
    # Можно писать так, обе записи эквивалентны:
    #     if request.method == 'POST':
    #       form = ProjectForm(request.POST)
    #     else:
    #       form = ProjectForm()
    # но or None компактнее и считается идиоматичным.
    # request.POST атрибут объекта запроса HttpRequest. он существует всегда — даже при GET, просто будет пустой. Тип request.POST - словарь-подобная структура (QueryDict) .
    # пустой QueryDict falsy, непустой — truthy. 
    # POST-запрос: request.POST непустой → истинный → в форму уйдёт словарь данных;
    # GET-запрос: request.POST пустой → ложный → в форму уйдёт None.
    # Если это post в конструктор идет  словарь данных, Связанность формы — это только «загрузка данных внутрь» 
        # ProjectForm(request.POST) - только запоминает данные и вычисляет начальное состояние:
        #  - поля получают значения из переданного словаря (data);
        #  - форма готова к валидации, но пока не проверена;
        #  - form.is_bound → True, а form.errors — пустой, потому что никто ничего не проверял.
    # ProjectForm(None) (или без аргументов) — форма несвязанная (unbound): пустая, is_valid() сразу вернёт False, но ошибки не показываются — рендерится чистая форма для заполнения.

    if request.method == "POST" and form.is_valid():
    # Валидация «ленивая»: она выполняется при первом обращении — когда вы вызовете is_valid(), form.errors или form.cleaned_data.     
    # До этого момента форма просто носит данные с собой, как чемодан без досмотра.
    # is_valid() — запускает весь конвейер проверок:
    # - методы clean_<field> каждого поля;
    # - валидаторы конкретных полей (max_length, EmailValidator и т.д.);
    # - clean() самой формы — ваша кросс-полевая логика;
    # - уникальность из модели (для ModelForm).
        project = form.save(commit=False)
        #Тот самый паттерн из вашего прошлого вопроса: объект собран из данных формы, но не записан в базу. Это и есть «окно» для доделывания — следующая строка его использует.
        project.owner = request.user
        # Ключевая причина, ради которой весь паттерн существует. У формы нет поля owner (и не должно быть — пользователь не выбирает себя из списка!), поэтому владельца присваиваем руками из запроса.
        project.save() # Теперь пишем в базу — появляется pk.
        form.save_m2m() # Обязательная парная строка: при commit=False ModelForm не записал many-to-many, теперь после save() это делаем вручную.
        messages.success(request, f"Проект {project.title} создан.") # Фреймворк сообщений (django.contrib.messages) — механизм «одноразовых» уведомлений: положили сообщение в одном запросе, показали в другом. Именно он делает возможной фразу «Проект создан.» на странице списка после редиректа.
        return redirect("todo:project_list") # Возвращаемся на главную, показываем message Редирект на список проектов — финальная часть паттерна Post → Redirect → Get (PRG).
        # Зачем PRG
            # Если после успешного POST просто вернуть render со списком, у пользователя адрес в браузере останется страницей формы. Тогда:
                # обновление страницы (F5) отправит форму снова → дубликат проекта;
                # кнопка «назад» поведёт себя странно;
                # рефреш будет показывать диалог «Отправить данные повторно?».
            # Редирект превращает POST в чистый GET: обновляй хоть сто раз — новый проект не появится.
    return render(request, "todo/project_form.html", {"form": form, "is_new": True})
    # Выполняется в двух случаях:
        # GET — пользователь открыл страницу: форма несвязанная, пустая;
        # POST с ошибками — форма связанная, с данными пользователя и ошибками в form.errors — тот же шаблон покажет и введённое, и сообщения об ошибках.
        # Флаг is_new=True шаблон использует, чтобы отличить создание от редактирования — обычно для текста кнопки («Создать» vs «Сохранить») и заголовка страницы. В вью редактирования, соответственно, "is_new": False.

def project_update(request, slug: str): #URL-роутер вытащит slug из адреса
    project = get_object_or_404(Project, slug=slug) # Идиоматичный способ поиска: находит объект или сразу поднимает Http404 — Django превратит его в стандартную страницу «404 Not Found». Эквивалентно try/except с Project.DoesNotExist
    form = ProjectForm(request.POST or None, instance=project)
        # Тот же трюк из прошлого разбора, но с ключевым добавлением — instance=project:
        # GET: unbound-форма с instance рендерится уже заполненной текущими значениями проекта — пользователь видит, что редактирует;
        # POST: bound-форма, и при валидации Django свяжет изменения именно с этим объектом, а не создаст новый.
    if request.method == "POST" and form.is_valid():
        form.save()
        # Владелец у проекта уже есть (присвоен при создании), менять его не требуется, поэтому обычный save() записывает изменения и M2M за один вызов — save_m2m() отдельно не нужен, ModelForm сам его вызовет.
        messages.success(request, "Изменения сохранены.")
        return redirect(project)
        # Тот вариант redirect(), о котором мы говорили в прошлый раз: объект модели → Django вызывает project.get_absolute_url() → 302 на страницу проекта. Для этого на модели должен быть определён метод
    return render(request, "todo/project_form.html", {"form": form, "project": project, "is_new": False})
    # Те же два случая: GET (заполненная форма) и POST с ошибками. 
    # is_new=False — шаблон покажет «Сохранить» вместо «Создать» и, возможно, другой заголовок. Можно переиспользовать один project_form.html на обе вью — в этом вся прелесть флага.

def project_delete(request, slug: str): # здесь паттерн уже другой: сначала через GET показывается страница подтверждения, потом POST удаляет.
    project = get_object_or_404(Project, slug=slug)
    if request.method == "POST":
        title = project.title # заголовок сохраняют в переменную до удаления. после project.delete() объект умер — обращение к project.title ниже вернёт ошибку
        project.delete() # один SQL DELETE. Но — если у проекта есть связанные задачи с ForeignKey(on_delete=models.CASCADE), база или Django каскадно удалит и их. 
        # Джанговский delete() необратим. Если проект ценный, распространённый паттерн — не удалять, а помечать is_archived = True: «удаление» превращается в скрытие, и данные восстанавливаются.
        messages.warning(request, f"Проект «{title}» удалён вместе со всеми задачами.") # Уровень warning — удачный выбор: удаление — не успех (success) и не ошибка, а именно предупреждение о необратимом действии. Цвет алерта в Bootstrap (alert-warning — жёлтый) это подчёркивает.
        return redirect("todo:project_list") 

    return render(request, "todo/confirm_delete.html", {"project": project})
    # Ветка GET:
    # Страница подтверждения — обязательный элемент удаления через веб. 
    # Почему нельзя удалять по простому переходу по ссылке: GET-запросы считаются «безопасными» — их могут делать поисковики, префетчеры браузера, предпросмотры в мессенджерах. 
    # Ссылка «удалить», срабатывающая на GET, однажды выкосит данные от одного сканирования. 
    # Отсюда железное правило: разрушительные действия — только POST (или DELETE в API). Ваш код это правило соблюдает.
    #   <form method="post" class="d-flex gap-2">
        #   {% csrf_token %}
        #   <button class="btn btn-danger" type="submit">Да, удалить</button>
        #   <a class="btn btn-outline-secondary" href="{{ project.get_absolute_url }}">Оставить</a>
    #   </form>
    # Браузер открыл GET projects/sto-dwa-tri/delete — адресная строка его запомнила. Страница подтверждения рендерится именно на этом адресе.
    # Отсутствие action — не лень, а осознанный приём: «отправь туда же, откуда пришёл».
def project_detail(request, slug: str):
    project = get_object_or_404(Project.objects.select_related("owner"), slug=slug)
    # используем prefetch чтобы избежать проблемы N+1
    tasks = (
        project.tasks.filter(parent__isnull=True)
        .select_related("assignee")
        .prefetch_related("subtasks", "tags")
    )
    context= {"project": project, "tasks": tasks}
    return render(request, "todo/project_detail.html", context)

def task_create(request, slug: str):
    project = get_object_or_404(Project, slug=slug)
    form = TaskForm(request.POST or None, initial={"project": project})

    if request.method == "POST" and form.is_valid():
        task = form.save(commit=False)
        task.project = project
        task.parent = None
        task.save()
        form.save_m2m()
        messages.success(request, f"Задача {task.title} добавлена.")
        return redirect(project) # Post -> Redirect -> Get

    context = {"form": form, "project": project, "is_new": True}
    return render(request, "todo/task_form.html", context)

def task_update(request, pk: int):
    task = get_object_or_404(Task.objects.select_related("project"), pk=pk)
    form = TaskForm(request.POST or None, instance=task)
    formset = SubtaskFormSet(request.POST or None, instance=task, form_kwargs={"parent": task})

    if request.method == "POST" and form.is_valid() and formset.is_valid():
        task = form.save()
        formset.save()
        messages.success(request, "Задача обновлена.")
        return redirect(task.project)

    context = {"form": form, "formset": formset, "task": task, "project": task.project, "is_new": False}
    return render(request, "todo/task_form.html", context)


def task_delete(request, pk: int):
    task = get_object_or_404(Task.objects.select_related("project"), pk=pk)
    if request.method == "POST":
        project = task.project
        task.delete()
        messages.warning(request, f"Задача «{task.title}» удалена.")
        return redirect(project)

    return render(request, "todo/confirm_delete.html", {"task": task, "project": task.project})

def task_toggle(request, pk: int):
    """Быстрое закрытие/переоткрытие задачи. Только POST — это меняет данные."""
    task = get_object_or_404(Task, pk=pk)
    if request.method == "POST":
        if task.status == Task.Status.DONE:
            task.status = Task.Status.TODO
            task.completed_at = None
            messages.info(request, f"Задача «{task.title}» снова в работе.")
        else:
            task.status = Task.Status.DONE
            task.completed_at = timezone.now()
            messages.success(request, f"Задача «{task.title}» закрыта.")
        task.save(update_fields=["status", "completed_at", "updated_at"])
    return redirect(task.project)