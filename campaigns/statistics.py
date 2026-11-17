"""Запрос для отчёта по рекламным кампаниям"""

from decimal import Decimal

from django.db.models import Count, F, Sum, Value
from django.db.models.functions import NullIf

from .models import Campaign


def campaign_statistics():
    """Возвращает кампании с показателями, рассчитанными в PostgreSQL"""
    # На один лид приходится максимум один активный клиент и один договор
    # Поэтому цепочка JOIN сохраняет одну строку на исходный лид
    return Campaign.objects.annotate(
        leads_count=Count("leads"),
        customers_count=Count("leads__customer"),
        contract_total=Sum("leads__customer__contract__amount", default=Decimal("0.00")),
    ).annotate(
        return_ratio=F("contract_total") / NullIf("budget", Value(Decimal("0.00"))),
    ).order_by("-pk")
