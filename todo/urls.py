from django.urls import path

from . import views

app_name = "todo"

urlpatterns = [
    path("", views.project_list, name="project_list"),
    path("projects/new", views.project_create, name="project_create"),
]
