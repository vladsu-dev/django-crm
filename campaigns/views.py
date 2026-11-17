"""Страницы раздела «Рекламные кампании»"""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import ListView

from crm.views import RecordList, RecordDetail, RecordCreate, RecordUpdate, RecordDelete

from .forms import CampaignForm
from .models import Campaign
from .statistics import campaign_statistics


class CampaignViews:  # pylint: disable=too-few-public-methods
    """Модель и название раздела «Рекламные кампании»"""

    model = Campaign
    url_namespace = "campaigns"
    section = "Рекламные кампании"


class CampaignList(CampaignViews, RecordList):
    """Отображает список записей"""

    permission_required = "campaigns.view_campaign"
    queryset = Campaign.objects.select_related("service")


class CampaignDetail(CampaignViews, RecordDetail):
    """Показывает одну запись и её связи"""

    permission_required = "campaigns.view_campaign"
    queryset = Campaign.objects.select_related("service")


class CampaignCreate(CampaignViews, RecordCreate):
    """Обрабатывает форму создания"""

    permission_required = "campaigns.add_campaign"
    form_class = CampaignForm


class CampaignUpdate(CampaignViews, RecordUpdate):
    """Изменение сведений без потери параллельного перехода статуса"""

    permission_required = "campaigns.change_campaign"
    form_class = CampaignForm

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        """Прочитать и сохранить кампанию в одной транзакции"""
        return super().post(request, *args, **kwargs)

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.method == "POST":
            # Блокировка строки сохраняет статус, изменённый параллельным запросом
            return queryset.select_for_update()
        return queryset


class CampaignDelete(CampaignViews, RecordDelete):
    """Подтверждение удаления записи"""

    permission_required = "campaigns.delete_campaign"


class CampaignTransition(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Меняет статус по POST только из допустимого исходного состояния"""

    permission_required = "campaigns.change_campaign"
    previous_status = None
    target_status = None

    def post(self, request, pk):
        """Условное обновление защищает переход от повторных запросов"""
        campaign = get_object_or_404(Campaign, pk=pk)
        changed = Campaign.objects.filter(pk=pk, status=self.previous_status).update(
            status=self.target_status,
        )
        if changed:
            messages.success(request, f"Статус обновлён: {self.target_status.label}.")
        else:
            messages.error(request, "Переход недоступен из текущего статуса.")
        return redirect("campaigns:detail", pk=campaign.pk)


class CampaignStatisticsView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """Отчёт по кампаниям с подсчётом показателей средствами PostgreSQL"""

    model = Campaign
    permission_required = "campaigns.view_statistics"
    template_name = "campaigns/statistics.html"
    paginate_by = 20

    def get_queryset(self):
        return campaign_statistics()
