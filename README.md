# CRM для услуг и рекламных кампаний

Веб-приложение на Django для работы с клиентами. Маркетолог запускает кампанию, оператор регистрирует обращения, а менеджер оформляет договоры и переводит лидов в клиентов. В отчёте видны результаты каждой кампании.

![Отчёт по рекламной кампании на демонстрационных данных](docs/images/campaign-report.png)

## Возможности

- Каталог услуг, рекламные кампании, лиды, клиенты и договоры
- Роли администратора, маркетолога, оператора и менеджера с серверной проверкой прав
- Загрузка PDF и DOCX до 10 МБ и скачивание документов по разрешению
- Отчёт по лидам, конверсиям, суммам договоров и их отношению к бюджету

**Стек:** Python 3.13, Django 5.2, PostgreSQL 16, Django Templates, pytest и Pylint. Docker Compose запускает базу локально.

## Быстрый старт

Выполните команды в корне репозитория на macOS или Linux.

```bash
cp .env.example .env
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
docker compose up -d --wait db
python manage.py migrate
python manage.py setup_roles
python manage.py createsuperuser
python manage.py runserver
```

Команды и параметры в `.env.example` предназначены для локального запуска. Откройте [CRM](http://127.0.0.1:8000/) и войдите под созданным администратором. Через [Django Admin](http://127.0.0.1:8000/admin/) можно создать отдельных сотрудников и назначить им группы. С установленной PostgreSQL укажите параметры подключения в `.env` и пропустите команду Docker Compose. На Windows используйте `py -3.13 -m venv .venv` и `.venv\Scripts\Activate.ps1` в PowerShell.

Для проверки полного сценария создайте услугу и кампанию с бюджетом 30 000 ₽, затем на странице кампании нажмите «Запустить кампанию». Зарегистрируйте три обращения из этой кампании и переведите два из них в активных клиентов, выбрав для каждого отдельный договор на 60 000 ₽. Отчёт покажет 3 лида, 2 активации, 120 000 ₽ по договорам и отношение к бюджету 4,00×.

## Архитектура

Данные разбиты на пять приложений Django: `services`, `campaigns`, `leads`, `contracts` и `customers`. Общие представления находятся в [crm/views.py](crm/views.py), а агрегация отчёта — в [campaigns/statistics.py](campaigns/statistics.py). PostgreSQL обеспечивает уникальность связей при активации клиента. Загрузка договора учитывает откат транзакции, а доступ к файлам проверяется при скачивании.

## Проверки

```bash
python -m pip install -r requirements-dev.txt
python manage.py check
python -m pytest
python -m pylint manage.py config crm services campaigns leads contracts customers tests
```

Pytest использует отдельную PostgreSQL. Пользователю базы нужно право создавать тестовую БД.

Проект вырос из практики Django на курсе Skillbox.
