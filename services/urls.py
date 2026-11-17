"""Маршруты раздела «Услуги»"""

from django.urls import path

from . import views

app_name = "services"
urlpatterns = [
    path("", views.ServiceList.as_view(), name="list"),
    path("<int:pk>/", views.ServiceDetail.as_view(), name="detail"),
    path("new/", views.ServiceCreate.as_view(), name="create"),
    path("<int:pk>/edit/", views.ServiceUpdate.as_view(), name="update"),
    path("<int:pk>/delete/", views.ServiceDelete.as_view(), name="delete"),
]
