"""Страницы раздела «Потенциальные клиенты»"""

from crm.views import RecordList, RecordDetail, RecordCreate, RecordUpdate, RecordDelete

from .forms import LeadForm
from .models import Lead


class LeadViews:  # pylint: disable=too-few-public-methods
    """Модель и название раздела «Потенциальные клиенты»"""

    model = Lead
    url_namespace = "leads"
    section = "Потенциальные клиенты"


class LeadList(LeadViews, RecordList):
    """Отображает список записей"""

    permission_required = "leads.view_lead"
    queryset = Lead.objects.select_related("campaign", "customer")


class LeadDetail(LeadViews, RecordDetail):
    """Показывает одну запись и её связи"""

    permission_required = "leads.view_lead"
    queryset = Lead.objects.select_related("campaign", "customer")


class LeadCreate(LeadViews, RecordCreate):
    """Обрабатывает форму создания"""

    permission_required = "leads.add_lead"
    form_class = LeadForm


class LeadUpdate(LeadViews, RecordUpdate):
    """Обрабатывает форму редактирования"""

    permission_required = "leads.change_lead"
    form_class = LeadForm


class LeadDelete(LeadViews, RecordDelete):
    """Подтверждение удаления записи"""

    permission_required = "leads.delete_lead"
