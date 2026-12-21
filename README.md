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
* Полная изоляция данных: каждый пользователь видит, создаёт и редактирует только свои проекты, задачи и теги.
* CRUD для проектов (`Project`), задач (`Task`) и тегов (`Tag`).
* **Аналитика и бизнес-действия (v2.0):**
  * Статистика по проекту (`GET /api/projects/{id}/stats/`) с подсчётом задач по статусам и просроченным дедлайнам одним SQL-запросом (`Count` + `Q`).
  * Быстрое завершение задачи (`POST /api/tasks/{id}/complete/`).
  * Фильтрация просроченных задач (`GET /api/tasks/overdue/`).
* Фильтрация задач по статусу, приоритету, проекту и тегам; поиск по заголовку и описанию; сортировка по дедлайну и приоритету; постраничная пагинация.
* Интерактивная документация Swagger UI и ReDoc.
* Автотесты API (`APITestCase`), покрывающие права доступа, валидацию, фильтры, пагинацию и бизнес-действия (18 тестов).

## Быстрый запуск через Docker (рекомендуется)

1. Клонируйте репозиторий и перейдите в папку проекта:
```bash
git clone https://github.com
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
