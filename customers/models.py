"""Связь между потенциальным клиентом и заключённым контрактом"""

from django.db import models


class Customer(models.Model):
    """Активный клиент с исходным обращением и одним контрактом"""

    lead = models.OneToOneField(
        "leads.Lead", on_delete=models.PROTECT, related_name="customer", verbose_name="Клиент"
    )
    contract = models.OneToOneField(
        "contracts.Contract",
        on_delete=models.PROTECT,
        related_name="customer",
        verbose_name="Контракт",
    )

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return self.lead.full_name
