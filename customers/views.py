"""Страницы раздела «Активные клиенты»"""

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect
from django.utils.functional import cached_property

from crm.views import RecordCreate, RecordDelete, RecordDetail, RecordList, RecordUpdate
from leads.models import Lead

from .forms import CustomerForm
from .models import Customer


class CustomerViews:  # pylint: disable=too-few-public-methods
    """Модель и название раздела «Активные клиенты»"""

    model = Customer
    url_namespace = "customers"
    section = "Активные клиенты"
    foreign_key_error = "Клиент или контракт больше недоступен."


class CustomerList(CustomerViews, RecordList):
    """Отображает список записей"""

    permission_required = "customers.view_customer"

    extra_context = {"activation_only": True}
    queryset = Customer.objects.select_related("lead", "contract")


class CustomerDetail(CustomerViews, RecordDetail):
    """Показывает одну запись и её связи"""

    permission_required = "customers.view_customer"
    queryset = Customer.objects.select_related("lead", "contract")


class UniqueCustomerSaveMixin:  # pylint: disable=too-few-public-methods
    """Преобразует конфликт уникальности из параллельного запроса в ошибку формы"""

    def form_valid(self, form):
        """Сохранить связь и обработать конфликт уникальности"""
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError as error:
            # PostgreSQL сообщает об исчезнувшей связи при завершении транзакции
            sqlstate = getattr(error.__cause__, "sqlstate", None)
            if sqlstate == "23505":
                form.add_error(None, "Клиент уже активирован или контракт занят. Проверьте данные.")
            elif sqlstate == "23503":
                form.add_error(None, "Клиент или контракт больше недоступен.")
            else:
                raise
            return self.form_invalid(form)


class CustomerUpdate(CustomerViews, UniqueCustomerSaveMixin, RecordUpdate):
    """Обрабатывает форму редактирования"""

    permission_required = "customers.change_customer"
    form_class = CustomerForm


class CustomerDelete(CustomerViews, RecordDelete):
    """Подтверждение удаления записи"""

    permission_required = "customers.delete_customer"


class CustomerActivate(CustomerViews, UniqueCustomerSaveMixin, RecordCreate):
    """Создаёт активного клиента для лида, указанного в маршруте"""
    form_class = CustomerForm
    permission_required = ("customers.add_customer", "leads.view_lead")
    extra_context = {"form_title": "Перевод в активные", "activation": True}

    @cached_property
    def lead(self):
        """Исходный лид определяется по URL, независимо от тела запроса"""
        return get_object_or_404(Lead.objects.select_related("campaign"), pk=self.kwargs["lead_pk"])

    def get(self, request, *args, **kwargs):
        """Повторный переход по старой ссылке не открывает пустую форму"""
        if Customer.objects.filter(lead=self.lead).exists():
            messages.info(request, "Этот клиент уже переведён в активные.")
            return redirect("leads:list")
        return super().get(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["lead"] = self.lead
        return kwargs

    def get_context_data(self, **kwargs):
        return super().get_context_data(lead=self.lead, cancel_route="leads:list", **kwargs)
