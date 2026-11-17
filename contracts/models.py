"""Договорные данные и проверка загружаемых файлов"""

from pathlib import Path
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models


def document_path(_instance, filename):
    """Выдать документу уникальное имя в закрытом хранилище"""
    extension = Path(filename).suffix.lower()
    return f"contracts/{uuid4().hex}{extension}"


def validate_document_size(document):
    """Ограничить размер документа десятью мегабайтами"""
    try:
        size = document.size
    except FileNotFoundError:
        # Запись со старым отсутствующим файлом можно исправить или дополнить новым вложением
        return
    if size > 10 * 1024 * 1024:
        raise ValidationError("Размер документа не должен превышать 10 МБ.")


class Contract(models.Model):
    """Контракт с датами действия и суммой в рублях"""

    name = models.CharField("Название", max_length=200)
    service = models.ForeignKey(
        "services.Service", on_delete=models.PROTECT, verbose_name="Услуга"
    )
    document = models.FileField(
        "Документ",
        upload_to=document_path,
        validators=[FileExtensionValidator(["pdf", "docx"]), validate_document_size],
        help_text="PDF или DOCX, до 10 МБ.",
    )
    signed_on = models.DateField("Дата заключения")
    expires_on = models.DateField("Действует до")
    amount = models.DecimalField(
        "Сумма, ₽", max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(expires_on__gte=models.F("signed_on")),
                name="contract_end_gte_signing",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gte=0),
                name="contract_amount_gte_0",
            ),
        ]

    def __str__(self):
        return self.name
