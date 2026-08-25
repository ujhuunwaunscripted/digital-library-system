# Secure AI-Powered Digital Library System

This project implements the attached project brief as a server-rendered Django application with a MySQL database, vanilla JavaScript, semantic resource search, and a retrieval-grounded librarian chatbot.

## Architecture baseline

The system is intentionally template-based rather than React-based. Django provides presentation through templates, application services through views/forms/management commands, and persistence through the Django ORM backed by MySQL. The three application modules are `accounts`, `resources`, and `chatbot`.

All routes require authentication unless they are part of the two-step student access flow or the separate administrator login. There is no public guest mode and no open registration. Student matric numbers are provisioned by an administrator; a provisioned student creates a password only after successfully verifying the matric number.

## Development prerequisites

Python 3.12+, Django 5.x, a running MySQL 8.x-compatible server, Git, and the Python packages listed in `requirements.txt` are required. The semantic index uses `sentence-transformers` and a local FAISS index. The chatbot uses an OpenAI-compatible server-side API; its key is never sent to the browser.

## Local setup

Create a virtual environment, install the requirements, copy `.env.example` to `.env`, and set the MySQL connection values. Then run migrations, create the seeded administrator, build the semantic index, and start Django:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_admin
python manage.py rebuild_search_index
python manage.py runserver
```

The seeded administrator credentials are controlled by `ADMIN_MATRIC` and `ADMIN_PASSWORD` in `.env`; change them before using the application outside local development. The command refuses the documented placeholder password so an administrator cannot accidentally deploy with it:

```bash
ADMIN_PASSWORD='use-a-strong-password' python manage.py seed_admin
```

## Main routes

Students begin at `/accounts/`, complete first-login password setup when required, and then use `/resources/browse/` for the catalogue or `/chatbot/` for the librarian. Administrators use `/accounts/admin-login/`, then manage student provisioning at `/resources/students/` and resources at `/resources/manage/`.

After adding or updating resources, rebuild the local semantic index:

```bash
python manage.py rebuild_search_index
```

The chatbot retrieves matching catalogue records before sending context to the configured OpenAI-compatible API. If no API key is configured, it remains usable as a deterministic catalogue recommender and never fabricates a resource.

## Verification

The project has automated tests for the authentication activity flow, CSRF rejection, role separation, student provisioning, CSV import, resource create/update/delete, structured browsing, secure file delivery, chatbot persistence, and no-key chatbot fallback. Run them with `python manage.py test`. Run `python manage.py check --deploy` with production environment variables before deployment.

## Scope decisions

The system supports English, text-based academic resources, especially PDF files. It does not implement borrowing, due dates, multimedia resources, multilingual behavior, public registration, emotion detection, adaptive learning, or multi-tenant support.

## Build phases

The implementation follows the brief in these increments: scaffold and model, authentication, administrator workflows, student resource workflows, semantic search, chatbot, PDF viewing and responsive UI, and finally the Chapter 3.8 test and security pass.
