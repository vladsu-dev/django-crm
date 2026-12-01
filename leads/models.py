"""Контакты потенциальных клиентов"""

from django.core.validators import RegexValidator
from django.db import models


class Lead(models.Model):
    """Обращение, отнесённое к рекламной кампании"""

    full_name = models.CharField("Ф. И. О.", max_length=200)
    phone = models.CharField(
        "Телефон",
        max_length=32,
        validators=[
            RegexValidator(
                r"^\+?(?=(?:[() -]*[0-9]){7,15}[() -]*\Z)[0-9() -]+\Z",
                "Укажите телефон с 7–15 цифрами. Допустимы пробелы, скобки и дефис.",
            ),
        ],
    )
    email = models.EmailField("Электронная почта")
    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.PROTECT,
        related_name="leads",
        verbose_name="Рекламная кампания",
    )

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return self.full_name
