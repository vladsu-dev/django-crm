"""Проверка счётчиков и договорных сумм в отчёте"""

from decimal import Decimal

import pytest
from django.urls import reverse

from campaigns.models import Campaign
from campaigns.statistics import campaign_statistics
from customers.models import Customer
from leads.models import Lead

pytestmark = pytest.mark.django_db


def test_statistics_counts_current_links_once(client, roles, lead, contract):
    """Два контракта одинаковой стоимости учитываются оба, пустые дают нули"""
    campaign = lead.campaign
    empty = Campaign.objects.create(
        name="Пустая", service=campaign.service, channel="Партнёры", budget=0
    )
    second_lead = Lead.objects.create(
        full_name="Мария Смирнова", phone="+79001234568",
        email="m@example.test", campaign=campaign,
    )
    Lead.objects.create(
        full_name="Ирина Смирнова", phone="+79001234569",
        email="i@example.test", campaign=campaign,
    )
    Customer.objects.create(lead=lead, contract=contract)
    contract.pk = None
    contract.save()
    Customer.objects.create(lead=second_lead, contract=contract)

    client.force_login(roles["operator"])
    response = client.get(reverse("campaigns:statistics"))
    rows = {row.pk: row for row in response.context["object_list"]}
    result = rows[campaign.pk]
    assert (result.leads_count, result.customers_count, result.contract_total) == (
        3, 2, Decimal("120000.00")
    )
    assert result.return_ratio == Decimal("4")
    assert rows[empty.pk].leads_count == rows[empty.pk].customers_count == 0
    assert rows[empty.pk].contract_total == 0
    assert rows[empty.pk].return_ratio is None


def test_campaign_statistics_keeps_empty_positive_budget_campaign(service):
    """Кампания без обращений остаётся в отчёте с нулевыми показателями"""
    campaign = Campaign.objects.create(
        name="Выставка", service=service, channel="Офлайн", budget="100.00"
    )
    row = campaign_statistics().get(pk=campaign.pk)
    assert (row.leads_count, row.customers_count, row.contract_total, row.return_ratio) == (
        0, 0, Decimal("0.00"), Decimal("0.00")
    )
