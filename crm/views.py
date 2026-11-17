"""Общие представления для списков, карточек и форм CRM"""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView


class RecordAccessMixin(LoginRequiredMixin, PermissionRequiredMixin):
    """Защищает страницу и готовит ссылки общих шаблонов"""

    model = None
    section = ""
    url_namespace = ""

    def button_permission(self, action):
        """Право для отображения кнопки в шаблоне"""
        meta = self.model._meta  # pylint: disable=protected-access
        return f"{meta.app_label}.{action}_{meta.model_name}"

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
            can_create=self.request.user.has_perm(self.button_permission("add")),
            can_update=self.request.user.has_perm(self.button_permission("change")),
            can_delete=self.request.user.has_perm(self.button_permission("delete")),
        )
        return context

    def detail_url(self):
        """Вернуться в карточку сохранённой записи"""
        return reverse(f"{self.url_namespace}:detail", args=[self.object.pk])


class RecordList(RecordAccessMixin, ListView):
    """Упорядоченный список с постраничным выводом"""

    paginate_by = 20


class RecordDetail(RecordAccessMixin, DetailView):
    """Карточка записи для просмотра"""


class RecordCreate(RecordAccessMixin, CreateView):
    """Форма создания и переход в новую карточку"""

    template_name = "crm/form.html"
    extra_context = {"form_title": "Создание записи"}

    def get_success_url(self):
        return self.detail_url()


class RecordUpdate(RecordAccessMixin, UpdateView):
    """Предзаполненная форма редактирования"""

    template_name = "crm/form.html"
    extra_context = {"form_title": "Редактирование записи"}
    http_method_names = ["get", "post", "head", "options"]

    def get_success_url(self):
        return self.detail_url()


class RecordDelete(RecordAccessMixin, DeleteView):
    """Удаление после подтверждения с обработкой связанных записей"""

    template_name = "crm/confirm_delete.html"
    http_method_names = ["get", "post", "head", "options"]

    def get_success_url(self):
        return reverse(f"{self.url_namespace}:list")

    def form_valid(self, form):
        detail_url = self.detail_url()
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError as error:
            # PROTECT срабатывает в Django, а 23503 приходит из PostgreSQL при гонке
            if not isinstance(error, ProtectedError) and getattr(
                error.__cause__, "sqlstate", None
            ) != "23503":
                raise
        messages.error(self.request, "Удаление невозможно. На запись ссылаются другие данные.")
        return redirect(detail_url)
