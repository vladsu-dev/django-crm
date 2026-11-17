"""Страницы раздела «Контракты»"""

from pathlib import Path

from django.http import FileResponse, Http404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from crm.views import RecordList, RecordDetail, RecordCreate, RecordUpdate, RecordDelete

from .forms import ContractForm
from .models import Contract


class ContractViews:  # pylint: disable=too-few-public-methods
    """Модель и название раздела «Контракты»"""

    model = Contract
    url_namespace = "contracts"
    section = "Контракты"


class ContractList(ContractViews, RecordList):
    """Отображает список записей"""

    permission_required = "contracts.view_contract"
    queryset = Contract.objects.select_related("service")


class ContractDetail(ContractViews, RecordDetail):
    """Показывает одну запись и её связи"""

    permission_required = "contracts.view_contract"
    queryset = Contract.objects.select_related("service")


class ContractCreate(ContractViews, RecordCreate):
    """Обрабатывает форму создания"""

    permission_required = "contracts.add_contract"
    form_class = ContractForm


class ContractUpdate(ContractViews, RecordUpdate):
    """Обрабатывает форму редактирования"""

    permission_required = "contracts.change_contract"
    form_class = ContractForm


class ContractDelete(ContractViews, RecordDelete):
    """Подтверждение удаления записи"""

    permission_required = "contracts.delete_contract"


@method_decorator(never_cache, name="dispatch")
class ContractDownload(ContractDetail):
    """Выдаёт закрытый документ вложением только после проверки прав"""

    def get(self, request, *args, **kwargs):
        contract = self.get_object()
        try:
            document = contract.document.open("rb")
        except FileNotFoundError as error:
            raise Http404("Документ не найден.") from error
        extension = Path(document.name).suffix
        return FileResponse(
            document,
            as_attachment=True,
            filename=f"contract-{contract.pk}{extension}",
        )
