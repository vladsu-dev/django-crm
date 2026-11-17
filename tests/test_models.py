"""Проверки ограничений CRM на уровне базы данных"""

from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError

from contracts.models import Contract
from services.models import Service

pytestmark = pytest.mark.django_db


def test_service_price_cannot_be_negative():
    """Ограничение срабатывает даже при записи мимо формы"""
    with pytest.raises(IntegrityError), transaction.atomic():
        Service.objects.create(name="Аудит", description="Описание", price=Decimal("-0.01"))


def test_campaign_protects_advertised_service(campaign):
    """Услуга, на которую ссылается кампания, сохраняется"""
    with pytest.raises(ProtectedError):
        campaign.service.delete()


@pytest.mark.parametrize("invalid", [
    {"expires_on": "2026-10-31"},
    {"amount": Decimal("-0.01")},
])
def test_contract_constraints(service, invalid):
    """База отклоняет отрицательную сумму и неверный период действия"""
    fields = {
        "name": "Контракт",
        "service": service,
        "document": "contracts/test.pdf",
        "signed_on": "2026-11-01",
        "expires_on": "2027-11-01",
        "amount": Decimal("60000.00"),
    }
    with pytest.raises(IntegrityError), transaction.atomic():
        Contract.objects.create(**(fields | invalid))
