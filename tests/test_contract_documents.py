"""Проверки жизненного цикла вложений контракта"""

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from customers.models import Customer

pytestmark = pytest.mark.django_db(transaction=True)


def edit_contract(client, contract, **fields):
    """Отправляет полную форму редактирования контракта"""
    return client.post(reverse("contracts:update", args=[contract.pk]), {
        "name": "Правка договора",
        "service": contract.service_id,
        "signed_on": "2026-11-01",
        "expires_on": "2027-11-01",
        "amount": "65000",
        **fields,
    })


def test_edit_when_existing_file_is_missing(client, roles, contract):
    """Правка полей возможна, если файл ранее потерян"""
    Path(contract.document.path).unlink()
    client.force_login(roles["manager"])
    assert client.get(reverse("contracts:download", args=[contract.pk])).status_code == 404
    assert edit_contract(client, contract).status_code == 302
    contract.refresh_from_db()
    assert contract.name == "Правка договора"


def test_edit_removes_replaced_document(client, roles, contract):
    """После замены хранится только новое вложение"""
    old_path = Path(contract.document.path)
    client.force_login(roles["manager"])
    replacement = SimpleUploadedFile("new.pdf", b"%PDF-1.4\nnew content")
    assert edit_contract(client, contract, document=replacement).status_code == 302
    contract.refresh_from_db()
    assert Path(contract.document.path).read_bytes() == b"%PDF-1.4\nnew content"
    assert not old_path.exists()


def test_delete_removes_document_only_after_allowed_delete(client, roles, lead, contract):
    """Удаление связанного договора отклоняется и сохраняет его вложение"""
    document = Path(contract.document.path)
    link = Customer.objects.create(lead=lead, contract=contract)
    client.force_login(roles["admin"])
    url = reverse("contracts:delete", args=[contract.pk])
    assert client.post(url)["Location"] == reverse("contracts:detail", args=[contract.pk])
    assert document.is_file()
    link.delete()
    assert client.post(url)["Location"] == reverse("contracts:list")
    assert not document.exists()


@pytest.mark.parametrize("extension", ["pdf", "docx"])
def test_edit_rejects_file_with_disguised_format(client, roles, contract, extension):
    """Расширение в имени не заменяет проверку формата нового файла"""
    document = Path(contract.document.path)
    client.force_login(roles["manager"])
    disguised_file = SimpleUploadedFile(f"fake.{extension}", b"plain text")
    response = edit_contract(client, contract, document=disguised_file)
    assert response.status_code == 200
    assert "document" in response.context["form"].errors
    assert document.is_file()


def test_edit_accepts_docx_and_saves_complete_upload(client, roles, contract):
    """Проверка контейнера сохраняет весь поток загруженного файла"""
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", "<document/>")
    client.force_login(roles["manager"])
    document = SimpleUploadedFile("contract.docx", buffer.getvalue())
    assert edit_contract(client, contract, document=document).status_code == 302
    contract.refresh_from_db()
    assert Path(contract.document.path).read_bytes() == buffer.getvalue()
