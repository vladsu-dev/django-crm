"""Проверки согласованности состояния при конкурентном сохранении"""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from contracts.forms import ContractForm
from contracts.models import Contract
from services.forms import ServiceForm
from services.models import Service

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def uploads(settings, tmp_path):
    """Каждый тест пишет файлы в собственный временный каталог"""
    settings.MEDIA_ROOT = tmp_path


def test_create_handles_reference_deleted_after_validation(
    client, roles, service, monkeypatch, tmp_path
):
    """Удаление выбранной услуги возвращает форму и сохраняет хранилище чистым"""
    original_save = ContractForm.save

    def save_without_service(form, commit=True):
        Service.objects.filter(pk=service.pk).delete()
        return original_save(form, commit=commit)

    monkeypatch.setattr(ContractForm, "save", save_without_service)
    client.force_login(roles["manager"])
    response = client.post(reverse("contracts:create"), {
        "name": "Договор",
        "service": service.pk,
        "document": SimpleUploadedFile("contract.pdf", b"%PDF-1.4\n"),
        "signed_on": "2026-11-01",
        "expires_on": "2027-11-01",
        "amount": "60000",
    })
    assert response.status_code == 200
    assert response.context["form"].non_field_errors()
    assert response.context_data.get("object") is None
    assert response.context["form"].instance.pk is None
    assert not Contract.objects.exists()
    assert not list(tmp_path.rglob('*.pdf'))


def test_plain_create_does_not_leave_partial_save(client, roles, monkeypatch):
    """Сбой после записи модели откатывает всю операцию"""
    original_save = ServiceForm.save

    def failing_save(form, commit=True):
        original_save(form, commit=commit)
        raise RuntimeError("Контролируемый сбой после сохранения")

    monkeypatch.setattr(ServiceForm, "save", failing_save)
    client.force_login(roles["marketer"])
    with pytest.raises(RuntimeError):
        client.post(reverse("services:create"), {
            "name": "Аудит", "description": "Описание", "price": "100",
        })
    assert not Service.objects.exists()



def test_replacement_rollback_removes_new_file(client, roles, contract, monkeypatch):
    """Откат правки сохраняет исходное вложение и удаляет новое"""
    original_save = ContractForm.save
    old_document = contract.document.name
    storage = contract.document.storage

    def failing_save(form, commit=True):
        original_save(form, commit=commit)
        raise RuntimeError("Контролируемый сбой после загрузки")

    monkeypatch.setattr(ContractForm, "save", failing_save)
    client.force_login(roles["manager"])
    with pytest.raises(RuntimeError):
        client.post(reverse("contracts:update", args=[contract.pk]), {
            "name": "Правка", "service": contract.service_id,
            "signed_on": "2026-11-01", "expires_on": "2027-11-01", "amount": "100",
            "document": SimpleUploadedFile("new.pdf", b"%PDF-1.4\nreplacement"),
        })
    contract.refresh_from_db()
    assert contract.document.name == old_document
    assert storage.exists(old_document)
    assert storage.listdir("contracts")[1] == [old_document.split("/")[-1]]


def test_cleanup_skips_upload_when_save_fails_before_writing(
    client, roles, service, monkeypatch, tmp_path
):
    """До записи в хранилище очистке нечего удалять"""
    def fail_before_save(_form, _commit=True):
        raise RuntimeError("Контролируемый сбой до сохранения")

    monkeypatch.setattr(ContractForm, "save", fail_before_save)
    stored_file = tmp_path / "backup.pdf"
    stored_file.write_bytes(b"%PDF-1.4\nexisting")
    client.force_login(roles["manager"])
    with pytest.raises(RuntimeError, match="Контролируемый сбой"):
        client.post(reverse("contracts:create"), {
            "name": "Договор", "service": service.pk, "signed_on": "2026-11-01",
            "expires_on": "2027-11-01", "amount": "60000",
            "document": SimpleUploadedFile(stored_file.name, b"%PDF-1.4\nnew"),
        })
    assert stored_file.read_bytes() == b"%PDF-1.4\nexisting"
