from django.urls import path

from . import views

app_name = "todo"

urlpatterns = [
    path("", views.project_list, name="project_list"),
    path("projects/new", views.project_create, name="project_create"),
    path("projects/<slug:slug>", views.project_detail, name="project_detail"),
    # path("projects/<slug:slug>/edit", views.project_update, name="project_update"),
    # path("projects/<slug:slug>/delete", views.project_delete, name="project_delete"),
    path("projects/<slug:slug>/tasks/new", views.task_create, name="task_create"),
    # path("tasks/<int:pk>/edit", views.task_update, name="task_update"),
    # path("tasks/<int:pk>/delete", views.task_delete, name="task_delete"),
    # path("tasks/<int:pk>/toggle", views.task_toggle, name="task_toggle"),
]
