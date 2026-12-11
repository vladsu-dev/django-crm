"""Проверки входа с индивидуальными разрешениями"""

import pytest
from django.contrib.auth.models import Permission
from django.urls import reverse


@pytest.mark.django_db
def test_login_opens_permitted_section(client, django_user_model):
    """Сотрудник с правом просмотра лидов после входа попадает в список лидов"""
    user = django_user_model.objects.create_user(username="leads-reader", password="test-password")
    user.user_permissions.add(Permission.objects.get(
        content_type__app_label="leads", codename="view_lead"
    ))
    result = client.post(
        reverse("login"),
        {"username": user.username, "password": "test-password"},
        follow=True,
    )
    assert result.status_code == 200
    assert result.redirect_chain[-1][0] == reverse("leads:list")
    assert client.get(reverse("campaigns:statistics")).status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize("scenario", [
    ("add", "create", "Запись сохранена."),
    ("change", "update", "Запись сохранена."),
    ("delete", "delete", "Запись удалена."),
])
def test_service_mutation_without_view_permission(client, django_user_model, service, scenario):
    """Форма возвращает сотрудника на доступную страницу после изменения данных"""
    action, route, notice = scenario
    user = django_user_model.objects.create_user(username="service-editor")
    user.user_permissions.add(Permission.objects.get(
        content_type__app_label="services", codename=f"{action}_service"
    ))
    client.force_login(user)

    url = reverse(f"services:{route}", args=[] if action == "add" else [service.pk])
    form = client.get(url)
    assert form.status_code == 200
    assert form.context["can_view"] is False
    assert f'href="{reverse("home")}">Отмена</a>' in form.content.decode()
    data = {"name": "Консультация", "description": "Описание", "price": "1200.00"}
    result = client.post(url, data, follow=True)
    records = type(service).objects
    if action == "delete":
        assert not records.filter(pk=service.pk).exists()
    else:
        saved = records.get(name=data["name"])
        if action == "change":
            assert saved.pk == service.pk
        assert client.get(reverse("services:detail", args=[saved.pk])).status_code == 403
    assert result.status_code == 200
    assert notice in result.content.decode()
    if action == "add":
        assert f'href="{url}">Создать услугу</a>' in result.content.decode()
    assert client.get(reverse("services:list")).status_code == 403


@pytest.mark.django_db
def test_finish_campaign_without_view_permission(client, django_user_model, campaign):
    """Смена статуса подтверждается на странице, доступной сотруднику"""
    user = django_user_model.objects.create_user(username="campaign-editor")
    user.user_permissions.add(Permission.objects.get(
        content_type__app_label="campaigns", codename="change_campaign"
    ))
    client.force_login(user)

    url = reverse("campaigns:finish", args=[campaign.pk])
    result = client.post(url, follow=True)

    campaign.refresh_from_db()
    assert campaign.status == campaign.Status.FINISHED
    assert result.status_code == 200
    assert "Статус обновлён" in result.content.decode()
    assert client.get(reverse("campaigns:detail", args=[campaign.pk])).status_code == 403



@pytest.mark.django_db
def test_protected_delete_without_view_permission(client, django_user_model, campaign):
    """Связанная услуга сохраняется, а сообщение об отказе доступно сотруднику"""
    user = django_user_model.objects.create_user(username="service-deleter")
    user.user_permissions.add(Permission.objects.get(
        content_type__app_label="services", codename="delete_service"
    ))
    client.force_login(user)

    url = reverse("services:delete", args=[campaign.service_id])
    result = client.post(url, follow=True)

    campaign.service.refresh_from_db()
    assert result.status_code == 200
    assert "Удаление невозможно" in result.content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize("section, model", [
    ("services", "service"), ("campaigns", "campaign"),
    ("leads", "lead"), ("contracts", "contract"),
])
def test_create_link_from_statistics(client, django_user_model, section, model):
    """Форма доступна из отчёта даже без права на просмотр списка"""
    user = django_user_model.objects.create_user(username="creator")
    user.user_permissions.add(
        Permission.objects.get(content_type__app_label="campaigns", codename="view_statistics"),
        Permission.objects.get(content_type__app_label=section, codename=f"add_{model}"),
    )
    client.force_login(user)
    page = client.get(reverse("home"), follow=True)
    url = reverse(f"{section}:create")
    assert f'href="{url}"' in page.content.decode()
    assert client.get(url).status_code == 200
    assert client.get(reverse(f"{section}:list")).status_code == 403
