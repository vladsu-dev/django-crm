"""Форма регистрации обращения"""

from django import forms
from django.db.models import Q

from campaigns.models import Campaign

from crm.forms import NumberedChoiceField

from .models import Lead


class LeadForm(forms.ModelForm):
    """Позволяет выбрать запущенную или завершённую кампанию"""

    class Meta:
        model = Lead
        fields = ("full_name", "phone", "email", "campaign")
        field_classes = {"campaign": NumberedChoiceField}
        widgets = {"phone": forms.TextInput(attrs={"type": "tel"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        eligible = Q(status__in=[Campaign.Status.ACTIVE, Campaign.Status.FINISHED])
        if self.instance.campaign_id:
            eligible |= Q(pk=self.instance.campaign_id)
        self.fields["campaign"].queryset = Campaign.objects.filter(eligible)
