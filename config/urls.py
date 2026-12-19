from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path("health", views.health_check, name="health"),
    path("admin/", admin.site.urls),
    path("", include("todo.urls")),
]
