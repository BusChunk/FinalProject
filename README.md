# TeamFinder

Django 5.2 backend for TeamFinder — a platform where specialists find teammates for pet projects. The repository contains a complete, reusable implementation of the base assignment and all three optional variants (favorites, user skills, and project skills), so no variant-specific backend work is missing.

## Features

- Email-based registration, login/logout, custom `User` model and generated initial avatars.
- Public project and participant catalogs with 12-item pagination and newest-first project ordering.
- Project creation/editing, open/closed status, completion, participation, favorites and sharing links.
- User profiles, profile editing, phone normalization/uniqueness, GitHub URL validation and password changes.
- User and project skill tags, autocomplete (10 results), add/remove without page reloads.
- Skill filters and the four authenticated variant-1 participant filters.
- Owner/staff permissions, Django admin, CSRF-protected POST actions and JSON responses.
- PostgreSQL deployment configuration plus a zero-configuration SQLite development/test mode.

## Quick start (SQLite for local development)

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

Open <http://localhost:8000/>. The root redirects to the project catalog. SQLite is only a development convenience; use PostgreSQL for the submitted/deployed project as required by the assignment.

### Demo data

```bash
python manage.py seed_demo
```

This idempotent command creates three users, one project per user, skills and favorites. Demo login: `maria@example.com` / `password123` (or pass another password with `--password`). It is intended only for local development.

## PostgreSQL with Docker Compose

```bash
cp .env_example .env
# Replace SECRET_KEY and POSTGRES_PASSWORD in .env
docker compose up --build
```

The `db` service is PostgreSQL 16. The `web` service runs migrations and Gunicorn on `0.0.0.0:8000`; application data is stored in Docker volumes. To use an existing PostgreSQL server without Docker, set:

```bash
export DB_ENGINE=postgresql
export POSTGRES_DB=teamfinder
export POSTGRES_USER=teamfinder
export POSTGRES_PASSWORD=your-password
export POSTGRES_HOST=localhost
export POSTGRES_PORT=5432
python manage.py migrate
python manage.py runserver
```

`DB_ENGINE=sqlite` explicitly selects the local database. The test suite automatically uses an in-memory SQLite database when no database engine is specified.

## Tests and checks

```bash
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
```

The tests cover authentication, forms and validation, permissions, project lifecycle, favorites, participation, skills, filters and pagination. Participants are shown newest first by default; use `?order=oldest` for ascending registration order.

## Main routes

| Page / action | Route |
| --- | --- |
| Project catalog | `/projects/list/` (`/project/list/` is also supported) |
| Project details | `/projects/<id>/` |
| Create / edit project | `/projects/create-project/`, `/projects/<id>/edit/` |
| Favorites | `/projects/favorites/` |
| Participants | `/users/list/` |
| User profile / edit | `/users/<id>/`, `/users/<id>/edit/` |
| Register / login / logout | `/users/register/`, `/users/login/`, `/users/logout/` |
| Change password | `/users/change-password/` |
| Project skills | `/projects/skills/?q=...`, `/projects/<id>/skills/add/` |
| User skills | `/users/skills/?q=...`, `/users/<id>/skills/add/` |

All state-changing browser actions use POST. The singular `/project/...` aliases are included because the original specification uses both spellings.

Skill filters use an exact tag name, for example `/projects/list/?skill=Python` or `/users/list/?skill=Django`. Variant-1 participant filters are `favorite_authors`, `participation_authors`, `project_fans`, and `project_participants` (for example `/users/list/?filter=project_fans`).

## Project structure

- `config/` — settings, root URLs and ASGI/WSGI entry points.
- `users/` — custom user, skills, forms, views, admin and tests.
- `projects/` — projects, forms, views, admin and tests.
- `templates/` — page templates and reusable cards/pagination.
- `static/` — CSS and vanilla JavaScript for AJAX interactions.
- `users/management/commands/seed_demo.py` — repeatable demo data.

## Deployment notes

Set a strong `SECRET_KEY`, disable `DEBUG`, configure `ALLOWED_HOSTS`, and use PostgreSQL in production. Uploaded avatars are stored under `MEDIA_ROOT`; static assets are collected into `STATIC_ROOT` and served by WhiteNoise. The Docker image runs `collectstatic` during build and migrations at container startup. For a larger production deployment, replace the simple media route with object storage or a dedicated media server.

## Specification notes

The supplied assignment contains a few contradictory path and workflow details. This implementation keeps both `/project/...` and `/projects/...` URL spellings available, uses `/projects/list/` for canonical links, and follows the detailed form recommendation for registration: a new user is logged in and redirected to the catalog. Participants are newest first by default, with `?order=oldest` available for ascending ID order. These choices keep the public pages consistent while preserving compatibility with the original routes.
