# TeamFinder

TeamFinder — Django 5.2 платформа для поиска единомышленников для pet-проектов. В проекте реализованы базовая функциональность и все три варианта задания: избранное с фильтрацией пользователей, навыки пользователей и необходимые навыки проектов.

## Возможности

- Регистрация, вход по email, выход и смена пароля.
- Кастомная модель `User`, генерация аватара по первой букве имени.
- Карточки проектов, пагинация по 12 объектов, создание, редактирование и завершение проектов.
- Присоединение к проектам, избранное и копирование ссылки на проект или профиль.
- Публичные профили, редактирование контактов, телефонов и GitHub-ссылок.
- Навыки пользователей и проектов, автодополнение, добавление и удаление без перезагрузки.
- Фильтрация проектов и пользователей по навыкам, а также четыре фильтра из варианта 1.
- Права гостя, автора и администратора, Django admin.
- PostgreSQL, Docker Compose, постоянные volumes, WhiteNoise и автоматические тесты.

После успешной регистрации пользователь перенаправляется на страницу входа. Для входа используются email и пароль.

## Быстрый запуск с PostgreSQL и Docker Compose

```bash
cp .env_example .env
# Замените SECRET_KEY и POSTGRES_PASSWORD в .env
docker compose up --build
```

Откройте `http://localhost:8000/`. Compose поднимает PostgreSQL 16 и веб-приложение. При старте контейнера выполняются миграции; по умолчанию также создаётся демо-набор данных. База PostgreSQL и загруженные аватары хранятся в volumes `postgres_data` и `teamfinder_media`, поэтому сохраняются при перезапуске.

Демо-доступ:

```text
Email: maria@example.com
Password: password123
```

В демо-наборе три пользователя: Мария, Иван и Анна. У каждого есть хотя бы один проект. Для production-окружения без тестовых аккаунтов укажите:

```bash
SEED_DEMO=false
```

## Локальный запуск без Docker

Требуется запущенный PostgreSQL. Замените параметры подключения под свою среду:

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt

export DB_ENGINE=postgresql
export POSTGRES_DB=teamfinder
export POSTGRES_USER=teamfinder
export POSTGRES_PASSWORD=your-password
export POSTGRES_HOST=localhost
export POSTGRES_PORT=5432

python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo       # необязательно, для демо-данных
python manage.py runserver 0.0.0.0:8000
```

PostgreSQL является основным режимом приложения. Для локальной разработки без PostgreSQL можно явно указать SQLite:

```bash
export DB_ENGINE=sqlite
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

SQLite не является production-конфигурацией из чек-листа; он используется только как локальный и тестовый fallback.

## Демо-данные вручную

```bash
python manage.py seed_demo
```

Команда идемпотентна: повторный запуск не создаёт дубликаты. Можно передать другой пароль:

```bash
python manage.py seed_demo --password your-demo-password
```

## Проверки для ревьюера

```bash
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
```

Если в окружении задан `DB_ENGINE=postgresql`, для автономного запуска тестов используйте:

```bash
DB_ENGINE=sqlite python manage.py test
```

Автоматические тесты покрывают регистрацию и вход, формы и валидацию, права доступа, проекты, избранное, участие, навыки, фильтры, пагинацию и демо-данные. Python-код отформатирован с ограничением длины строки 100 символов.

## Основные маршруты

| Страница или действие | Маршрут |
| --- | --- |
| Каталог проектов | `/projects/list/` и `/project/list/` |
| Детали проекта | `/projects/<id>/` |
| Создание и редактирование | `/projects/create-project/`, `/projects/<id>/edit/` |
| Избранное | `/projects/favorites/` |
| Пользователи | `/users/list/` |
| Профиль и редактирование | `/users/<id>/`, `/users/<id>/edit/` |
| Регистрация, вход, выход | `/users/register/`, `/users/login/`, `/users/logout/` |
| Смена пароля | `/users/change-password/` |
| Навыки проекта | `/projects/skills/?q=...`, `/projects/<id>/skills/add/` |
| Навыки пользователя | `/users/skills/?q=...`, `/users/<id>/skills/add/` |

Фильтр по навыку: `?skill=Python`. Фильтры варианта 1: `favorite_authors`, `participation_authors`, `project_fans`, `project_participants`.

## Структура проекта

- `config/` — настройки, корневые URL и ASGI/WSGI.
- `users/` — пользователь, навыки, формы, представления, admin и тесты.
- `projects/` — проекты, формы, представления, admin и тесты.
- `templates/` — страницы, карточки и пагинация.
- `static/` — CSS и JavaScript для AJAX-взаимодействий.
- `docker/entrypoint.sh` — миграции, необязательный демо-сид и Gunicorn.
- `users/management/commands/seed_demo.py` — повторяемый демо-набор.

## Production

Установите сильный `SECRET_KEY`, отключите `DEBUG`, настройте `ALLOWED_HOSTS` и используйте PostgreSQL. Статика собирается в `STATIC_ROOT` и отдаётся через WhiteNoise. Загруженные аватары хранятся в `MEDIA_ROOT`; для большой production-нагрузки вместо простого media-маршрута используйте object storage или отдельный media-сервер.
