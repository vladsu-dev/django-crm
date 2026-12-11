"""Тестовые записи и окружение CRM"""

import pytest

from campaigns.models import Campaign
from services.models import Service


@pytest.fixture
def service(db):  # pylint: disable=unused-argument
    """Услуга для тестовых кампаний и контрактов"""
    return Service.objects.create(name="Аудит", description="Описание", price="15000.00")


@pytest.fixture
def campaign(service):  # pylint: disable=redefined-outer-name
    """Запущенная рекламная кампания"""
    return Campaign.objects.create(
        name="Поиск",
        service=service,
        channel="Контекстная реклама",
        budget="30000.00",
        status=Campaign.Status.ACTIVE,
    )


@pytest.fixture
def roles(db, django_user_model):  # pylint: disable=unused-argument
    """Аккаунты с реальными разрешениями, назначенными группами"""
    from django.contrib.auth.models import Group  # pylint: disable=import-outside-toplevel
    from django.core.management import call_command  # pylint: disable=import-outside-toplevel

    call_command("setup_roles")
    users = {"admin": django_user_model.objects.create_superuser("admin", password="admin")}
    for username, group in [
        ("operator", "Оператор"), ("marketer", "Маркетолог"), ("manager", "Менеджер")
    ]:
        user = django_user_model.objects.create_user(username, password="test")
        user.groups.add(Group.objects.get(name=group))
        users[username] = user
    return users


@pytest.fixture
def lead(campaign):  # pylint: disable=redefined-outer-name
    """Обращение, которое можно перевести в активные"""
    from leads.models import Lead  # pylint: disable=import-outside-toplevel

    return Lead.objects.create(
        full_name="Алексей Иванов", phone="+7 (900) 123-45-67",
        email="lead@example.test", campaign=campaign,
    )


@pytest.fixture
def contract(service, settings, tmp_path):  # pylint: disable=redefined-outer-name
    """Контракт с тестовым вложением вне каталога проекта"""
    from django.core.files.uploadedfile import (  # pylint: disable=import-outside-toplevel
        SimpleUploadedFile,
    )

    from contracts.models import Contract  # pylint: disable=import-outside-toplevel

    settings.MEDIA_ROOT = tmp_path
    return Contract.objects.create(
        name="Консультация",
        service=service,
        document=SimpleUploadedFile("contract.pdf", b"%PDF-1.4\n"),
        signed_on="2026-11-01",
        expires_on="2027-11-01",
        amount="60000.00",
    )
