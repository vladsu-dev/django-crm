"""Маршруты раздела «Контракты»"""

from django.urls import path

from . import views

app_name = "contracts"
urlpatterns = [
    path("", views.ContractList.as_view(), name="list"),
    path("<int:pk>/", views.ContractDetail.as_view(), name="detail"),
    path("new/", views.ContractCreate.as_view(), name="create"),
    path("<int:pk>/edit/", views.ContractUpdate.as_view(), name="update"),
    path("<int:pk>/delete/", views.ContractDelete.as_view(), name="delete"),
]
urlpatterns += [
    path("<int:pk>/document/", views.ContractDownload.as_view(), name="download"),
]
