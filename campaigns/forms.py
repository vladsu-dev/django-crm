"""Форма рекламной кампании. Статус меняется отдельными действиями"""

from django import forms

from crm.forms import NumberedChoiceField

from .models import Campaign


class CampaignForm(forms.ModelForm):
    """Создание и редактирование основных сведений о кампании"""

    class Meta:
        model = Campaign
        fields = ("name", "service", "channel", "budget")
        field_classes = {"service": NumberedChoiceField}
