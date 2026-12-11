# Task Tracker API

REST API сервис для управления проектами, задачами и тегами с разделением прав доступа между пользователями.

## Стек технологий
* **Backend:** Python 3.13, Django, Django REST Framework
* **База данных:** PostgreSQL 16
* **Авторизация:** JWT (`djangorestframework-simplejwt`)
* **Документация:** OpenAPI 3.0 / Swagger UI & ReDoc (`drf-spectacular`)
* **Фильтрация и поиск:** `django-filter`
* **Инфраструктура:** Docker, Docker Compose

## Основной функционал
* Регистрация пользователей и аутентификация по JWT (`access` и `refresh` токены).
* Изоляция данных: каждый пользователь видит, создаёт и редактирует только свои проекты и задачи.
* CRUD для проектов (`Project`), задач (`Task`) и тегов (`Tag`).
* Фильтрация задач по статусу, приоритету, проекту и тегам; поиск по заголовку и описанию; сортировка по дедлайну и приоритету; постраничная пагинация.
* Интерактивная документация Swagger UI и ReDoc.
* Автотесты API (`APITestCase`), покрывающие права доступа, валидацию, фильтры и пагинацию.

## Быстрый запуск через Docker (рекомендуется)

1. Клонируйте репозиторий и перейдите в папку проекта:
```bash
git clone https://github.com/Nikolaint/task-tracker-api.git
cd task-tracker-api
```

2. Создайте файл `.env` на основе шаблона:
```bash
cp .env.example .env
```

3. Запустите контейнеры:
```bash
docker compose up --build
```

После запуска сервисы будут доступны по адресам:
* **Swagger UI:** http://localhost:8000/api/docs/
* **ReDoc:** http://localhost:8000/api/redoc/
* **Django Admin:** http://localhost:8000/admin/

## Запуск тестов
```bash
docker compose exec web python manage.py test
```