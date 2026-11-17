"""Форма контракта с закрытым вложением"""

from django import forms

from .models import Contract


class ContractForm(forms.ModelForm):
    """Файл при редактировании заменяется только при новом выборе"""

    class Meta:
        model = Contract
        fields = ("name", "service", "document", "signed_on", "expires_on", "amount")
        widgets = {
            "document": forms.FileInput(attrs={"accept": ".pdf,.docx"}),
            "signed_on": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "expires_on": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and self.instance.document:
            self.fields["document"].help_text = (
                "Оставьте поле пустым, чтобы сохранить текущий документ. PDF или DOCX, до 10 МБ."
            )

    def clean(self):
        data = super().clean()
        signed_on = data.get("signed_on")
        expires_on = data.get("expires_on")
        if signed_on and expires_on and expires_on < signed_on:
            self.add_error("expires_on", "Дата окончания должна быть не раньше даты заключения.")
        return data
