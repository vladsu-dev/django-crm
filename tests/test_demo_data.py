"""Проверка демонстрационной фикстуры и согласованности отчёта по ней."""

from decimal import Decimal
from io import StringIO
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import call_command

from campaigns.statistics import campaign_statistics
from contracts.models import Contract
from customers.models import Customer
from leads.models import Lead
from services.models import Service

pytestmark = pytest.mark.django_db


def test_demo_data_fixture_creates_consistent_dataset(django_user_model):
    """Фикстура загружает данные, роли и документы для сквозного сценария."""
    call_command("setup_roles", stdout=StringIO())
    call_command("loaddata", "demo_data", verbosity=0)

    assert (
        Service.objects.count(),
        Contract.objects.count(),
        Customer.objects.count(),
        Lead.objects.count(),
    ) == (3, 4, 3, 5)

    rows = {row.pk: row for row in campaign_statistics()}
    expected = {
        1: (3, 2, Decimal("120000.00"), Decimal("4")),
        2: (2, 1, Decimal("45000.00"), Decimal("3")),
        3: (0, 0, Decimal("0.00"), None),
    }
    for pk, (leads, active, total, ratio) in expected.items():
        row = rows[pk]
        assert (row.leads_count, row.customers_count, row.contract_total, row.return_ratio) == (
            leads, active, total, ratio
        )

    uploads = Path(settings.BASE_DIR, "fixtures", "demo_uploads")
    assert all(
        (uploads / contract.document.name).is_file() for contract in Contract.objects.all()
    )

    for username, group in [
        ("demo_operator", "Оператор"),
        ("demo_marketer", "Маркетолог"),
        ("demo_manager", "Менеджер"),
    ]:
        user = django_user_model.objects.get(username=username)
        assert user.check_password("Crm-demo-2026!")
        assert list(user.groups.values_list("name", flat=True)) == [group]
        assert user.has_perm("campaigns.view_statistics")

    admin = django_user_model.objects.get(username="demo_admin")
    assert admin.is_superuser and admin.is_staff
    assert admin.check_password("Crm-demo-2026!")
