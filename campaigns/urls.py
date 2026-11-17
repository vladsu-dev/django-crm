"""Маршруты раздела «Рекламные кампании»"""

from django.urls import path

from . import views
from .models import Campaign

app_name = "campaigns"
urlpatterns = [
    path("", views.CampaignList.as_view(), name="list"),
    path("<int:pk>/", views.CampaignDetail.as_view(), name="detail"),
    path("new/", views.CampaignCreate.as_view(), name="create"),
    path("<int:pk>/edit/", views.CampaignUpdate.as_view(), name="update"),
    path("<int:pk>/delete/", views.CampaignDelete.as_view(), name="delete"),
]

urlpatterns += [
    path("statistics/", views.CampaignStatisticsView.as_view(), name="statistics"),
    path(
        "<int:pk>/start/",
        views.CampaignTransition.as_view(
            previous_status=Campaign.Status.DRAFT,
            target_status=Campaign.Status.ACTIVE,
        ),
        name="start",
    ),
    path(
        "<int:pk>/finish/",
        views.CampaignTransition.as_view(
            previous_status=Campaign.Status.ACTIVE,
            target_status=Campaign.Status.FINISHED,
        ),
        name="finish",
    ),
]
