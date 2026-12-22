"""Проверки ролей, переходов кампании и перевода клиентов"""

import concurrent.futures
from io import StringIO
from threading import Barrier

import pytest
from django.core.management import call_command
from django.db import connection
from django.test import Client
from django.urls import reverse

from campaigns.models import Campaign
from customers.models import Customer

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(("role", "allowed"), [
    ("admin", {"services", "campaigns", "leads", "contracts", "customers"}),
    ("operator", {"leads"}),
    ("marketer", {"services", "campaigns"}),
    ("manager", {"leads", "contracts", "customers"}),
])
def test_role_access(client, roles, role, allowed):
    """Разделы защищены на сервере, статистика открывается с каждой ролью"""
    client.force_login(roles[role])
    assert client.get(reverse("campaigns:statistics")).status_code == 200
    for section in ("services", "campaigns", "leads", "contracts", "customers"):
        assert client.get(reverse(f"{section}:list")).status_code == (
            200 if section in allowed else 403
        )


def test_anonymous_redirect(client):
    """Анонимному пользователю требуется войти"""
    url = reverse("leads:list")
    assert client.get(url)["Location"] == f"{reverse('login')}?next={url}"


def test_setup_roles_is_repeatable(roles):
    """Повторная настройка сохраняет роль уже назначенного сотрудника"""
    call_command("setup_roles", stdout=StringIO())
    assert roles["operator"].groups.count() == 1
    assert roles["operator"].has_perm("leads.add_lead")
    assert not roles["operator"].has_perm("leads.delete_lead")


def test_campaign_status_changes_only_in_order(client, roles, campaign):
    """Переходы разрешены маркетологу, а GET и повторный запуск не меняют статус"""
    campaign.status = Campaign.Status.DRAFT
    campaign.save(update_fields=["status"])
    client.force_login(roles["marketer"])
    start = reverse("campaigns:start", args=[campaign.pk])
    finish = reverse("campaigns:finish", args=[campaign.pk])
    assert client.get(start).status_code == 405
    client.post(finish)
    campaign.refresh_from_db()
    assert campaign.status == Campaign.Status.DRAFT
    client.post(start)
    campaign.refresh_from_db()
    assert campaign.status == Campaign.Status.ACTIVE
    client.post(finish)
    client.post(start)
    campaign.refresh_from_db()
    assert campaign.status == Campaign.Status.FINISHED


def test_operator_cannot_delete_lead(client, roles, lead):
    """Наличие доступа к редактированию не даёт права удаления"""
    client.force_login(roles["operator"])
    assert client.post(reverse("leads:delete", args=[lead.pk])).status_code == 403


def test_conversion_uses_lead_from_url(client, roles, lead, contract):
    """Поле лида из POST не меняет связь. Повтор блокируется"""
    client.force_login(roles["manager"])
    url = reverse("customers:activate", args=[lead.pk])
    response = client.get(url)
    assert response.context["lead"] == lead
    page = response.content.decode()
    assert "Перевести в активные</button>" in page
    assert "Сохранить</button>" not in page
    assert f'value="{lead.full_name} · № {lead.pk}"' in page
    response = client.post(url, {"lead": lead.pk + 1, "contract": contract.pk})
    customer = Customer.objects.get(lead=lead)
    assert response["Location"] == reverse("customers:detail", args=[customer.pk])
    response = client.post(url, {"contract": contract.pk})
    assert response.status_code in (200, 409)
    assert Customer.objects.count() == 1


def test_contract_can_only_be_linked_once(client, roles, lead, contract):
    """Занятый контракт не принимается для другого лида"""
    Customer.objects.create(lead=lead, contract=contract)
    lead.pk = None
    lead.save()
    client.force_login(roles["manager"])
    response = client.post(
        reverse("customers:activate", args=[lead.pk]), {"contract": contract.pk}
    )
    assert response.status_code == 200
    assert "contract" in response.context["form"].errors
    assert Customer.objects.count() == 1


def test_lead_edit_shows_regular_save_form(client, roles, lead):
    """Редактирование лида не подменяется формой перевода в активные клиенты"""
    client.force_login(roles["operator"])
    response = client.get(reverse("leads:update", args=[lead.pk]))
    page = response.content.decode()
    assert response.status_code == 200
    assert "Сохранить</button>" in page
    assert "Перевести в активные" not in page
    assert 'id="source-lead"' not in page


def test_contract_download_requires_permission(client, roles, contract):
    """Файл отдаётся вложением только роли с доступом к контрактам"""
    url = reverse("contracts:download", args=[contract.pk])
    client.force_login(roles["operator"])
    assert client.get(url).status_code == 403
    client.force_login(roles["manager"])
    response = client.get(url)
    try:
        assert response.status_code == 200
        assert response["Content-Disposition"].startswith("attachment;")
        assert b"".join(response.streaming_content) == b"%PDF-1.4\n"
    finally:
        response.close()


@pytest.mark.django_db(transaction=True)
def test_two_requests_cannot_convert_the_same_lead(roles, lead, contract, monkeypatch):
    """Оба POST проходят валидацию, но БД сохраняет только одну связь"""
    from customers.forms import CustomerForm  # pylint: disable=import-outside-toplevel

    barrier = Barrier(2, timeout=5)
    original_save = CustomerForm.save
    url = reverse("customers:activate", args=[lead.pk])
    clients = [Client(), Client()]
    for browser in clients:
        browser.force_login(roles["manager"])

    def synchronized_save(form, commit=True):
        barrier.wait()
        return original_save(form, commit=commit)

    def activate(browser):
        try:
            return browser.post(url, {"contract": contract.pk}).status_code
        finally:
            connection.close()

    monkeypatch.setattr(CustomerForm, "save", synchronized_save)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(activate, clients)) == [200, 302]
    assert Customer.objects.filter(lead=lead).count() == 1


def test_admin_can_delete_unused_service(client, roles, service):
    """Получение страницы подтверждения безопасно, POST удаляет запись"""
    client.force_login(roles["admin"])
    url = reverse("services:delete", args=[service.pk])
    assert client.get(url).status_code == 200
    assert type(service).objects.filter(pk=service.pk).exists()
    assert client.post(url)["Location"] == reverse("services:list")
    assert not type(service).objects.filter(pk=service.pk).exists()


def test_admin_cannot_delete_linked_service(client, roles, campaign):
    """Связанная запись остаётся доступной после отклонения удаления"""
    client.force_login(roles["admin"])
    url = reverse("services:delete", args=[campaign.service_id])
    response = client.post(url, follow=True)
    assert response.status_code == 200
    assert "Удаление невозможно" in response.content.decode()
    assert type(campaign.service).objects.filter(pk=campaign.service_id).exists()


def test_contract_edit_preserves_document(client, roles, contract):
    """При пустом поле загрузки остаётся прежнее вложение"""
    client.force_login(roles["manager"])
    document = contract.document.name
    response = client.post(reverse("contracts:update", args=[contract.pk]), {
        "name": "Уточнённое название",
        "service": contract.service_id,
        "signed_on": "2026-11-01",
        "expires_on": "2027-11-01",
        "amount": "65000.00",
    })
    assert response.status_code == 302
    contract.refresh_from_db()
    assert contract.name == "Уточнённое название"
    assert contract.document.name == document


@pytest.mark.django_db(transaction=True)
def test_activation_handles_missing_reference(client, roles, lead, contract, monkeypatch):
    """Исчезновение контракта после валидации возвращает ошибку формы"""
    from customers.forms import CustomerForm  # pylint: disable=import-outside-toplevel

    original_save = CustomerForm.save
    url = reverse("customers:activate", args=[lead.pk])
    client.force_login(roles["manager"])

    def save_after_contract_disappeared(form, commit=True):
        # Проверка внешнего ключа в PostgreSQL отложена до выхода из atomic
        type(contract).objects.filter(pk=contract.pk).delete()
        return original_save(form, commit=commit)

    monkeypatch.setattr(CustomerForm, "save", save_after_contract_disappeared)
    response = client.post(url, {"contract": contract.pk})
    assert response.status_code == 200
    assert "Клиент или контракт больше недоступен." in response.context["form"].non_field_errors()
    assert not Customer.objects.exists()


@pytest.mark.parametrize("scenario", [
    ("marketer", "campaigns:create", "service"),
    ("manager", "contracts:create", "service"),
    ("operator", "leads:create", "campaign"),
])
def test_choices_show_record_number(client, roles, campaign, scenario):
    """Номер записи позволяет различать одинаковые названия"""
    role, route, field = scenario
    record = campaign.service if field == "service" else campaign
    client.force_login(roles[role])
    response = client.get(reverse(route))
    choices = dict(response.context["form"].fields[field].choices)
    assert choices[record.pk] == f"№ {record.pk} · {record}"


@pytest.mark.django_db(transaction=True)
def test_service_edit_locks_row_before_validation(client, roles, service, monkeypatch):
    """Другой запрос не может изменить или удалить строку, пока идёт проверка формы"""
    from django.db import OperationalError, transaction  # pylint: disable=import-outside-toplevel

    from services.forms import ServiceForm  # pylint: disable=import-outside-toplevel

    original_clean = ServiceForm.clean

    def probe_lock():
        try:
            with transaction.atomic():
                type(service).objects.select_for_update(nowait=True).get(pk=service.pk)
        except OperationalError as error:
            assert getattr(error.__cause__, "sqlstate", None) == "55P03"
            return True
        finally:
            connection.close()
        return False

    def clean(form):
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            assert pool.submit(probe_lock).result(timeout=5)
        return original_clean(form)

    monkeypatch.setattr(ServiceForm, "clean", clean)
    client.force_login(roles["marketer"])
    response = client.post(reverse("services:update", args=[service.pk]), {
        "name": "Уточнённый аудит",
        "description": service.description,
        "price": service.price,
    })
    assert response.status_code == 302


def test_reopening_activation_after_conversion(client, roles, lead, contract):
    """Устаревшая ссылка возвращает к списку с пояснением"""
    Customer.objects.create(lead=lead, contract=contract)
    client.force_login(roles["manager"])
    response = client.get(reverse("customers:activate", args=[lead.pk]), follow=True)
    assert response.redirect_chain == [(reverse("leads:list"), 302)]
    assert "уже переведён в активные" in response.content.decode()
