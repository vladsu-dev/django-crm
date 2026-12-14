"""Сквозной сценарий от создания услуги до отчёта о продаже"""

from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from campaigns.models import Campaign
from contracts.models import Contract
from customers.models import Customer
from leads.models import Lead
from services.models import Service


@pytest.mark.django_db
def test_sale_across_roles(client, roles, settings, tmp_path):
    """Сотрудники оформляют продажу через формы CRM со штатными правами"""
    settings.MEDIA_ROOT = tmp_path
    client.force_login(roles["marketer"])
    response = client.post(reverse("services:create"), {
        "name": "Аудит", "description": "Проверка сайта", "price": "60000",
    })
    assert response.status_code == 302
    service = Service.objects.get()
    response = client.post(reverse("campaigns:create"), {
        "name": "Поиск", "channel": "Контекст", "budget": "30000", "service": service.pk,
    })
    assert response.status_code == 302
    campaign = Campaign.objects.get()
    assert campaign.status == Campaign.Status.DRAFT

    client.force_login(roles["operator"])
    lead_url = reverse("leads:create")
    contact = {
        "full_name": "Алексей Иванов", "phone": "+7 (900) 123-45-67",
        "email": "lead@example.test", "campaign": campaign.pk,
    }
    assert "campaign" in client.post(lead_url, contact).context["form"].errors
    assert not Lead.objects.exists()

    client.force_login(roles["marketer"])
    assert client.post(reverse("campaigns:start", args=[campaign.pk])).status_code == 302
    client.force_login(roles["operator"])
    assert client.post(lead_url, contact).status_code == 302
    lead = Lead.objects.get()

    client.force_login(roles["manager"])
    response = client.post(reverse("contracts:create"), {
        "name": "Аудит сайта", "service": service.pk, "amount": "60000",
        "document": SimpleUploadedFile("audit.pdf", b"%PDF-1.4\n"),
        "signed_on": "2026-11-01", "expires_on": "2027-11-01",
    })
    assert response.status_code == 302
    contract = Contract.objects.get()
    activate = reverse("customers:activate", args=[lead.pk])
    assert activate in client.get(reverse("leads:list")).content.decode()
    assert client.post(activate, {"contract": contract.pk}).status_code == 302
    assert Customer.objects.get(lead=lead).contract == contract
    assert activate not in client.get(reverse("leads:list")).content.decode()

    client.force_login(roles["marketer"])
    assert client.post(reverse("campaigns:finish", args=[campaign.pk])).status_code == 302
    report = client.get(reverse("campaigns:statistics")).context["object_list"]
    row = report[0]
    assert row.pk == campaign.pk
    assert row.status == Campaign.Status.FINISHED
    assert (row.leads_count, row.customers_count) == (1, 1)
    assert row.contract_total == Decimal("60000.00")
    assert row.return_ratio == Decimal("2")
