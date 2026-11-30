"""Проверки входа с индивидуальными разрешениями"""

import pytest
from django.contrib.auth.models import Permission
from django.urls import reverse


@pytest.mark.django_db
def test_login_opens_permitted_section(client, django_user_model):
    """Сотрудник с правом просмотра лидов после входа попадает в список лидов"""
    user = django_user_model.objects.create_user(username="leads-reader", password="test-password")
    user.user_permissions.add(Permission.objects.get(
        content_type__app_label="leads", codename="view_lead"
    ))
    result = client.post(
        reverse("login"),
        {"username": user.username, "password": "test-password"},
        follow=True,
    )
    assert result.status_code == 200
    assert result.redirect_chain[-1][0] == reverse("leads:list")
    assert client.get(reverse("campaigns:statistics")).status_code == 403
