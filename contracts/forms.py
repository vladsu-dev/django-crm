"""Форма контракта с закрытым вложением"""

from pathlib import Path
from zipfile import BadZipFile, ZipFile

from django import forms
from django.core.files.uploadedfile import UploadedFile

from crm.forms import NumberedChoiceField

from .models import Contract, validate_document_size


class ContractForm(forms.ModelForm):
    """Файл при редактировании заменяется только при новом выборе"""

    class Meta:
        model = Contract
        fields = ("name", "service", "document", "signed_on", "expires_on", "amount")
        field_classes = {"service": NumberedChoiceField}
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

    def clean_document(self):
        """Проверяет формат новой загрузки и возвращает файл к началу"""
        document = self.cleaned_data["document"]
        if not isinstance(document, UploadedFile):
            return document
        validate_document_size(document)
        extension = Path(document.name).suffix.lower()
        try:
            if extension == ".pdf" and document.read(5) != b"%PDF-":
                raise forms.ValidationError("Файл не распознан как PDF.")
            if extension == ".docx":
                with ZipFile(document) as archive:
                    archive.getinfo("[Content_Types].xml")
                    archive.getinfo("word/document.xml")
        except (BadZipFile, KeyError) as error:
            raise forms.ValidationError("Файл не распознан как DOCX.") from error
        finally:
            document.seek(0)
        return document

    def clean(self):
        data = super().clean()
        signed_on = data.get("signed_on")
        expires_on = data.get("expires_on")
        if signed_on and expires_on and expires_on < signed_on:
            self.add_error("expires_on", "Дата окончания должна быть не раньше даты заключения.")
        return data
