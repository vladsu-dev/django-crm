"""Каталог услуг компании"""

from django.core.validators import MinValueValidator
from django.db import models


class Service(models.Model):
    """Услуга, которую можно рекламировать и включать в контракт"""

    name = models.CharField("Название", max_length=200)
    description = models.TextField("Описание")
    price = models.DecimalField(
        "Стоимость, ₽", max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.CheckConstraint(condition=models.Q(price__gte=0), name="service_price_gte_0"),
        ]

    def __str__(self):
        return self.name
