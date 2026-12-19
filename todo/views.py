from django.shortcuts import render
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ProjectForm, TaskForm
from .models import Project


def project_list(request):
    projects = Project.objects.all()
    return render(request, "todo/project_list.html", {"projects": projects})


def project_create(request):
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        form.save_m2m()
        messages.success(request, f"Проект {project.title} создан.")
        return redirect("todo:project_list") # Post -> Redirect -> Get
    
    return render(request, "todo/project_form.html", {"form": form, "is_new": True})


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
