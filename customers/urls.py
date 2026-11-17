"""Маршруты раздела «Активные клиенты»"""

from django.urls import path

from . import views

app_name = "customers"
urlpatterns = [
    path("", views.CustomerList.as_view(), name="list"),
    path("<int:pk>/", views.CustomerDetail.as_view(), name="detail"),
    path("<int:pk>/edit/", views.CustomerUpdate.as_view(), name="update"),
    path("<int:pk>/delete/", views.CustomerDelete.as_view(), name="delete"),
]
urlpatterns += [
    path("from-lead/<int:lead_pk>/", views.CustomerActivate.as_view(), name="activate"),
]
