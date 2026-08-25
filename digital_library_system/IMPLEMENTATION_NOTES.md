# Secure AI-Powered Digital Library System

## Delivery summary

The attached project brief has been implemented as a Django application using the required three-tier, server-rendered architecture: Django templates with HTML5, CSS3, and vanilla JavaScript; Django ORM with MySQL; Git version control; a local `sentence-transformers` plus FAISS semantic index; and a server-side OpenAI-compatible chatbot integration.

The application has two authenticated roles only: **Student** and **Administrator**. Public guest access and open student registration are not enabled.

## Phase completion record

| Phase | Implemented outcome | Verification |
|---|---|---|
| 1. Baseline and environment | Project workspace, requirements, `.env.example`, scope decisions, Git repository | Dependencies installed and repository initialized |
| 2. Django scaffold and model | `accounts`, `resources`, and `chatbot` apps; custom role-aware user; academic resource; conversations and messages; MySQL settings | Migrations applied to MySQL; `manage.py check` passes |
| 3. Authentication | Matric verification, first-password setup, hashed passwords, separate administrator login, session authentication, role guards, CSRF forms | Authentication and security tests pass |
| 4. Administrator workflows | Dashboard counts, individual student provisioning, CSV import, resource upload/update/delete, credential change | CRUD and CSV tests pass |
| 5. Student resource workflows | Dashboard, structured filters, catalogue, resource detail, authenticated file delivery, explicit no-results messaging | Browse, detail, and PDF response tests pass |
| 6. Semantic search | Metadata/PDF text extraction, normalized sentence embeddings, FAISS inner-product search, rebuild command | Semantic smoke test retrieved biology and algorithms resources by meaning |
| 7. Intelligent Librarian | Student-only chat page, retrieval-grounded prompt, conversation persistence, API fallback when no key is configured | Chat endpoint, message persistence, and fallback tests pass |
| 8. UI and PDF viewing | Responsive template styling, hover-expand sidebar, mobile toggle, PDF.js canvas viewer, inline PDF and non-PDF download handling | Served page smoke test returned HTTP 200 |
| 9. Security and testing | Deployment hardening, role separation, CSRF checks, wrong-credential handling, final test pass | 16 tests pass; regular and production deployment checks pass |

## Local setup

From the project root, create and activate the virtual environment, install dependencies, copy the environment template, and set the MySQL credentials:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Create the database and user in MySQL, then run the schema and setup commands:

```bash
python manage.py migrate
ADMIN_PASSWORD='replace-with-a-strong-password' python manage.py seed_admin
python manage.py rebuild_search_index
python manage.py runserver
```

The `seed_admin` command intentionally refuses the placeholder administrator password. The environment file should be kept out of version control; `.env` is ignored by Git.

## Main application routes

Students start at `/accounts/`. If the matric number was preloaded by an administrator and has no password, the student is sent to `/accounts/set-password/`; subsequent sign-ins use `/accounts/login/`. The student catalogue is at `/resources/browse/`, and the librarian is at `/chatbot/`.

Administrators sign in at `/accounts/admin-login/`. The administrator dashboard is at `/resources/admin-dashboard/`, student management is at `/resources/students/`, and resource management is at `/resources/manage/`.

## Resource indexing and chatbot operation

Run `python manage.py rebuild_search_index` after adding or editing resources. The index includes resource metadata and up to the first twenty extracted PDF pages. The application stores only the FAISS index and a resource-ID mapping in the local `search_index/` directory; those generated files are ignored by Git and can be rebuilt.

The chatbot retrieves resources first and sends only the retrieved catalogue context to the language model. It is configured with `OPENAI_API_KEY`, `OPENAI_API_BASE`, and `CHATBOT_MODEL`. If the API key is absent, the interface still returns a deterministic catalogue recommendation or a clear no-result message rather than fabricating resources.

## Verification results

The final verification completed with the following results:

- `python manage.py check`: passed with no issues.
- Production-mode `python manage.py check --deploy` using a long secret and secure environment values: passed with no issues.
- `python manage.py test -v 1`: **16 tests passed**.
- Local server smoke request to `/accounts/`: **HTTP 200** with the expected matric-verification page and CSRF token.

## Deliberate scope exclusions

The delivered system does not implement borrowing, due dates, audio or video resources, public self-registration, multilingual support, emotion detection, adaptive learning, or multi-tenant institution support. These exclusions follow the attached project brief.
