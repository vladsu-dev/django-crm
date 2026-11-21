"""Общие представления для списков, карточек и форм CRM"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView


HOME_SECTIONS = (
    ("campaigns.view_statistics", "campaigns:statistics"),
    ("services.view_service", "services:list"),
    ("campaigns.view_campaign", "campaigns:list"),
    ("leads.view_lead", "leads:list"),
    ("contracts.view_contract", "contracts:list"),
    ("customers.view_customer", "customers:list"),
)

HOME_CREATE_ACTIONS = (
    ("services.add_service", "services:create", "Создать услугу"),
    ("campaigns.add_campaign", "campaigns:create", "Создать кампанию"),
    ("leads.add_lead", "leads:create", "Создать потенциального клиента"),
    ("contracts.add_contract", "contracts:create", "Создать контракт"),
)


@login_required
def home(request):
    """Открывает первый раздел, доступный сотруднику"""
    for permission, route in HOME_SECTIONS:
        if request.user.has_perm(permission):
            return redirect(route)
    if request.user.is_staff:
        return redirect("admin:index")
    create_actions = [
        (route, label) for permission, route, label in HOME_CREATE_ACTIONS
        if request.user.has_perm(permission)
    ]
    return render(request, "crm/home.html", {"create_actions": create_actions})


class RecordAccessMixin(LoginRequiredMixin, PermissionRequiredMixin):
    """Защищает страницу и готовит ссылки общих шаблонов"""

    model = None
    section = ""
    url_namespace = ""

    def button_permission(self, action):
        """Право для отображения кнопки в шаблоне"""
        meta = self.model._meta  # pylint: disable=protected-access
        return f"{meta.app_label}.{action}_{meta.model_name}"

    def can_view_record(self):
        """Проверяет доступ к карточке и списку записей раздела"""
        return self.request.user.has_perm(self.button_permission("view"))

    def get_context_data(self, **kwargs):
        """Добавляет маршруты и разрешения для общих шаблонов"""
        context = super().get_context_data(**kwargs)
        namespace = self.url_namespace
        context.update(
            section=self.section,
            list_route=f"{namespace}:list",
            detail_route=f"{namespace}:detail",
            create_route=f"{namespace}:create",
            update_route=f"{namespace}:update",
            delete_route=f"{namespace}:delete",
            can_view=self.can_view_record(),
            can_create=self.request.user.has_perm(self.button_permission("add")),
            can_update=self.request.user.has_perm(self.button_permission("change")),
            can_delete=self.request.user.has_perm(self.button_permission("delete")),
        )
        return context

    def record_return_url(self):
        """Возвращает в карточку или на главную по правам просмотра"""
        if not self.can_view_record():
            return reverse("home")
        return reverse(f"{self.url_namespace}:detail", args=[self.object.pk])


class RecordList(RecordAccessMixin, ListView):
    """Упорядоченный список с постраничным выводом"""

    paginate_by = 20


class RecordDetail(RecordAccessMixin, DetailView):
    """Карточка записи для просмотра"""


class RecordSaveMixin:
    """Фиксирует форму целиком и возвращает конфликт связи в виде ошибки"""

    foreign_key_error = "Связанная запись больше недоступна."

    saved_form = None

    def post(self, request, *args, **kwargs):
        """Сохраняет форму в транзакции и обрабатывает потерю связанной записи"""
        try:
            with transaction.atomic():
                response = super().post(request, *args, **kwargs)
        except IntegrityError as error:
            # PostgreSQL может обнаружить исчезнувшую связь только на COMMIT
            if self.saved_form is None or getattr(error.__cause__, "sqlstate", None) != "23503":
                raise
            self.saved_form.add_error(None, self.foreign_key_error)
            return self.form_invalid(self.saved_form)
        if response.status_code == 302 and not self.can_view_record():
            messages.success(request, "Запись сохранена.")
        return response

    def form_valid(self, form):
        """Запоминает форму для обработки конфликта при завершении транзакции"""
        self.saved_form = form
        return super().form_valid(form)


class RecordCreate(RecordSaveMixin, RecordAccessMixin, CreateView):
    """Форма создания записи"""

    template_name = "crm/form.html"
    object = None
    extra_context = {"form_title": "Создание записи"}

    def form_invalid(self, form):
        # После отката вставки Django сохраняет выданный БД номер в памяти
        if self.object is not None:
            self.object = None
            form.instance.pk = None
        return super().form_invalid(form)

    def get_success_url(self):
        return self.record_return_url()


class RecordUpdate(RecordSaveMixin, RecordAccessMixin, UpdateView):
    """Предзаполненная форма редактирования"""

    template_name = "crm/form.html"
    extra_context = {"form_title": "Редактирование записи"}
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.method == "POST":
            return queryset.select_for_update(of=("self",))
        return queryset

    def get_success_url(self):
        return self.record_return_url()


class RecordDelete(RecordAccessMixin, DeleteView):
    """Удаление после подтверждения с обработкой связанных записей"""

    template_name = "crm/confirm_delete.html"
    http_method_names = ["get", "post", "head", "options"]

    def get_success_url(self):
        if not self.can_view_record():
            return reverse("home")
        return reverse(f"{self.url_namespace}:list")

    def delete_record(self, record):
        """Удаляет запись, уже заблокированную на время транзакции"""
        record.delete()

    def form_valid(self, form):
        return_url = self.record_return_url()
        try:
            with transaction.atomic():
                record = get_object_or_404(
                    self.get_queryset().select_for_update(of=("self",)), pk=self.object.pk
                )
                self.delete_record(record)
        except IntegrityError as error:
            # PROTECT срабатывает в Django, а 23503 приходит из PostgreSQL при гонке
            if not isinstance(error, ProtectedError) and getattr(
                error.__cause__, "sqlstate", None
            ) != "23503":
                raise
            messages.error(
                self.request, "Удаление невозможно. На запись ссылаются другие данные."
            )
            return redirect(return_url)
        if not self.can_view_record():
            messages.success(self.request, "Запись удалена.")
        return redirect(self.get_success_url())
