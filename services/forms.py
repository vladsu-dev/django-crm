"""Форма редактирования услуг"""

from django import forms

from .models import Service


class ServiceForm(forms.ModelForm):
    """Поля каталога, доступные маркетологу"""

    class Meta:
        model = Service
        fields = ("name", "description", "price")
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}
