"""Маршруты CRM, входа и администрирования"""

from django.contrib import admin
from django.urls import path

admin.site.site_header = "Управление пользователями CRM"
admin.site.site_title = "CRM · Администрирование"

urlpatterns = [
    path("admin/", admin.site.urls),
]
