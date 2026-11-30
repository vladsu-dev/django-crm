"""Страницы раздела «Контракты»"""

from pathlib import Path

from django.db import transaction
from django.http import FileResponse, Http404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from crm.views import RecordList, RecordDetail, RecordCreate, RecordUpdate, RecordDelete

from .forms import ContractForm
from .models import Contract


def remove_document_after_commit(document):
    """Удаляет файл только после сохранения изменений и при отсутствии ссылок"""
    if not document:
        return
    name, storage = document.name, document.storage

    def remove_if_unused():
        if not Contract.objects.filter(document=name).exists():
            storage.delete(name)

    transaction.on_commit(remove_if_unused, robust=True)


class ContractUploadMixin:  # pylint: disable=too-few-public-methods
    """Удаляет новую загрузку, если сохранение договора завершилось откатом"""

    def post(self, request, *args, **kwargs):
        """Очищает неиспользуемую загрузку после сохранения или ошибки"""
        try:
            return super().post(request, *args, **kwargs)
        finally:
            if request.FILES.get("document") and self.saved_form is not None:
                document = self.saved_form.instance.document
                # До записи в хранилище Django знает только исходное имя загрузки
                if document._committed:  # pylint: disable=protected-access
                    remove_document_after_commit(document)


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


class ContractCreate(ContractViews, ContractUploadMixin, RecordCreate):
    """Обрабатывает форму создания"""

    permission_required = "contracts.add_contract"
    form_class = ContractForm


class ContractUpdate(ContractViews, ContractUploadMixin, RecordUpdate):
    """Обрабатывает форму редактирования"""

    permission_required = "contracts.change_contract"
    form_class = ContractForm

    def form_valid(self, form):
        previous_document = form.initial["document"]
        response = super().form_valid(form)
        if previous_document and previous_document.name != self.object.document.name:
            remove_document_after_commit(previous_document)
        return response


class ContractDelete(ContractViews, RecordDelete):
    """Подтверждение удаления записи"""

    permission_required = "contracts.delete_contract"

    def delete_record(self, record):
        document = record.document
        super().delete_record(record)
        remove_document_after_commit(document)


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
