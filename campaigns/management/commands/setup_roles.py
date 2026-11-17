"""Начальная настройка штатных ролей в группах Django"""

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction

ROLE_PERMISSIONS = {
    "Оператор": {"leads": {"add_lead", "view_lead", "change_lead"}},
    "Маркетолог": {
        "services": {"add_service", "view_service", "change_service"},
        "campaigns": {"add_campaign", "view_campaign", "change_campaign"},
    },
    "Менеджер": {
        "leads": {"view_lead"},
        "contracts": {"add_contract", "view_contract", "change_contract"},
        "customers": {"add_customer", "view_customer", "change_customer"},
    },
}


class Command(BaseCommand):
    """Создаёт группы и назначает базовые права после миграций"""

    help = "Создать штатные группы и добавить базовые разрешения."

    @transaction.atomic
    def handle(self, *args, **options):
        statistics = Permission.objects.get(
            content_type__app_label="campaigns", codename="view_statistics"
        )
        for name, app_permissions in ROLE_PERMISSIONS.items():
            group, _ = Group.objects.get_or_create(name=name)
            group.permissions.add(statistics)
            for app_label, codenames in app_permissions.items():
                permissions = Permission.objects.filter(
                    content_type__app_label=app_label, codename__in=codenames
                )
                group.permissions.add(*permissions)
        self.stdout.write(self.style.SUCCESS("Роли CRM настроены."))
