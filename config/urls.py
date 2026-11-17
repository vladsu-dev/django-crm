"""Маршруты CRM, входа и администрирования"""

from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path
from django.views.generic import RedirectView

admin.site.site_header = "Управление пользователями CRM"
admin.site.site_title = "CRM · Администрирование"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="campaigns:statistics"), name="home"),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("admin/", admin.site.urls),
    path("services/", include("services.urls")),
    path("campaigns/", include("campaigns.urls")),
    path("leads/", include("leads.urls")),
    path("contracts/", include("contracts.urls")),
    path("customers/", include("customers.urls")),
]
