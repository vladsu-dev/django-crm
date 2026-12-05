"""Форма привязки контракта к активному клиенту"""

from django import forms
from django.db.models import Q

from contracts.models import Contract

from .models import Customer


class CustomerForm(forms.ModelForm):
    """Оставляет в списке свободные контракты и текущий контракт при правке"""

    class Meta:
        model = Customer
        fields = ("contract",)

    def __init__(self, *args, lead=None, **kwargs):
        super().__init__(*args, **kwargs)
        if lead is not None:
            self.instance.lead = lead
        available = Q(customer__isnull=True)
        if self.instance.contract_id:
            available |= Q(pk=self.instance.contract_id)
        self.fields["contract"].queryset = Contract.objects.filter(available)
        self.fields["contract"].label_from_instance = self.contract_label

    @staticmethod
    def contract_label(contract):
        """Различает контракты с одним названием"""
        return f"№ {contract.pk} · {contract.name} · {contract.signed_on:%d.%m.%Y}"

    def clean(self):
        data = super().clean()
        if self.instance._state.adding and Customer.objects.filter(  # pylint: disable=protected-access
            lead_id=self.instance.lead_id
        ).exists():
            self.add_error(None, "Этот клиент уже переведён в активные.")
        return data
