"""Страницы раздела «Услуги»"""

from crm.views import RecordList, RecordDetail, RecordCreate, RecordUpdate, RecordDelete

from .forms import ServiceForm
from .models import Service


class ServiceViews:  # pylint: disable=too-few-public-methods
    """Модель и название раздела «Услуги»"""

    model = Service
    url_namespace = "services"
    section = "Услуги"


class ServiceList(ServiceViews, RecordList):
    """Отображает список записей"""

    permission_required = "services.view_service"


class ServiceDetail(ServiceViews, RecordDetail):
    """Показывает одну запись и её связи"""

    permission_required = "services.view_service"


class ServiceCreate(ServiceViews, RecordCreate):
    """Обрабатывает форму создания"""

    permission_required = "services.add_service"
    form_class = ServiceForm


class ServiceUpdate(ServiceViews, RecordUpdate):
    """Обрабатывает форму редактирования"""

    permission_required = "services.change_service"
    form_class = ServiceForm


class ServiceDelete(ServiceViews, RecordDelete):
    """Подтверждение удаления записи"""

    permission_required = "services.delete_service"
