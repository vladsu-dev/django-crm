"""Рекламные кампании и их состояния"""

from django.core.validators import MinValueValidator
from django.db import models


class Campaign(models.Model):
    """Кампания по продвижению одной услуги"""

    class Status(models.TextChoices):
        """Порядок работы от подготовки до завершения"""

        DRAFT = "draft", "Черновик"
        ACTIVE = "active", "Активна"
        FINISHED = "finished", "Завершена"

    name = models.CharField("Название", max_length=200)
    service = models.ForeignKey(
        "services.Service", on_delete=models.PROTECT, verbose_name="Услуга"
    )
    channel = models.CharField("Канал продвижения", max_length=120)
    budget = models.DecimalField(
        "Бюджет, ₽", max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    status = models.CharField("Статус", max_length=8, choices=Status, default=Status.DRAFT)

    class Meta:
        ordering = ["-pk"]
        permissions = [("view_statistics", "Может просматривать статистику кампаний")]
        constraints = [
            models.CheckConstraint(condition=models.Q(budget__gte=0), name="campaign_budget_gte_0"),
            models.CheckConstraint(
                condition=models.Q(status__in=["draft", "active", "finished"]),
                name="campaign_status_valid",
            ),
        ]

    def __str__(self):
        return self.name
