"""Поля, общие для нескольких форм CRM"""

from django.forms import ModelChoiceField


class NumberedChoiceField(ModelChoiceField):
    """Показывает идентификатор рядом с названием связанной записи"""

    def label_from_instance(self, obj):
        return f"№ {obj.pk} · {obj}"
