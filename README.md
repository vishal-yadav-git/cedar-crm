# Cedar CRM — Enterprise Sales Management
A portfolio-ready, single-organization CRM MVP. React + Django REST Framework + PostgreSQL + Redis. 
The standard deployment serves the compiled React app and APIs from one origin with Gunicorn and WhiteNoise. Caddy provides HTTPS on a public VM.

## Features
- JWT sign-in, rotation, logout (refresh-token blacklist); Django admin for account and group administration.
- Sales role: own customers and deals only; create/edit own records; no deletes.
- Manager/Admin group: all customers and deals, assignment and deletion. A Django superuser separately controls accounts, groups and Django admin. Demo Admin and Manager share CRM-level permissions.
- Customers: create, list, search, edit, owner assignment, pagination; prevent deletion while deals reference a customer.
- Deals: five stages (New, Qualified, Proposal, Won, Lost), amount in INR, expected close, notes, stage filters and searchable Kanban.
- Computed dashboard: open deal value, won revenue, customers, conversion (won / won+lost), stage counts and totals; 60-second per-user/role Redis cache, invalidated after API mutations.
- Sales CSV export restricted to the logged-in user's scope, with spreadsheet formula escaping. A scheduled service writes organization-wide aggregate CSVs privately every 24 hours (not emailed).
- OpenAPI/Swagger at /api/docs/ (may fetch Swagger assets from CDN), health endpoint, GitHub Actions CI and Docker Compose.
- Demo data is fictional, not client work. No external payment or email integration, no tenant isolation; this is an MVP, not a production certification.

## Architecture
Browser / React -> HTTPS reverse proxy (production) -> Gunicorn + Django/DRF -> PostgreSQL
                                                      -> Redis (dashboard cache + throttles)
                                       Scheduled report service -> private CSV volume

Customer 1-to-many Lead; Customer many-to-one Django User. Deal ownership is inherited from customer, so reassigning a customer reassigns all its deals. Roles use Django Groups. APIs scope querysets AND validate related assignments; UI permissions are convenience only.

## Start on Windows 10: Docker (recommended)
1. Install Git, VS Code, Docker Desktop with WSL2/Linux containers on a supported Windows build. Start Docker. Extract this ZIP.
2. Open PowerShell in the cedar project folder containing compose.yaml. Create .env:
   ```powershell
   Copy-Item .env.example .env
   python -c "import secrets;print(secrets.token_hex(32));print(secrets.token_hex(24))"
   notepad .env
   ```
   Put the first value in DJANGO_SECRET_KEY, second in POSTGRES_PASSWORD. If no Python, generate random hex in a password manager. Do not commit .env.
3. Start the stack:
   ```powershell
   docker compose up -d --build
   docker compose ps
   docker compose logs -f web
   ```
   Wait until web is healthy. Ctrl+C exits log viewing without stopping the containers.
4. Seed only fictional demo accounts/data; choose your own 12+ character password:
   ```powershell
   docker compose exec -e CRM_DEMO_PASSWORD="YOUR-STRONG-DEMO-PASSWORD" web python manage.py seed_demo
   ```
   Visit http://localhost:8000, sign in as demo_manager or demo_sales with your chosen password. demo_admin has identical CRM-wide scope to manager.
5. Optionally create a real administrator:
   ```powershell
   docker compose exec web python manage.py createsuperuser
   ```
   Open http://localhost:8000/admin/; create users and groups (Admin, Manager, Sales). Assign each user the intended group, normal Django users need not be staff. Don't expose demo passwords publicly.
6. Check API: http://localhost:8000/api/docs/; obtain access using POST /api/token/ then authorize with the access JWT.
7. Stop: docker compose down (keeps data). Never run down -v unless willing to delete all database/report volumes.

## Alternative local developer mode (SQLite/LocMem, not PostgreSQL/Redis)
Open two PowerShell terminals in the project folder.
Terminal 1:
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
$env:CRM_DEMO_PASSWORD="YOUR-STRONG-DEMO-PASSWORD"
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```
Terminal 2:
```powershell
cd frontend
npm ci
npm run dev
```
Open http://localhost:5173/static/ (Vite base path). API requests proxy to Django. Install Node 22 and Python 3.12 first. To test actual PostgreSQL & Redis use Docker mode, not this fallback.

## Verification
```powershell
docker compose exec web python manage.py test
docker compose exec web python manage.py makemigrations --check
docker compose exec web python manage.py daily_report
docker compose exec reports ls /reports
```
Run the test suite only in local or CI environments, not against a live production cache. The test suite uses an isolated test DB. The reports service runs immediately and once per 24 hours thereafter; daily reports overwrite the same local date if restarted. GitHub CI checks database migrations, test suite and frontend build against PostgreSQL + Redis. No claim that CI has run until you push and inspect Actions.

## Public deployment (Day 2) — Linux VM + domain
You need your own Ubuntu/Linux VM with Docker Engine + Compose v2, SSH access, a domain/subdomain, and inbound TCP 80/443 enabled. Provisioning can incur cost. Do not expose the database, Redis, or port 8000 publicly. Set domain DNS A/AAAA record to VM IP before starting. These are deployment instructions, not a currently hosted URL.
1. GitHub: create an empty private repository, then run from your project folder:
   ```bash
   git init
   git add .
   git commit -m "Build Cedar CRM MVP"
   git branch -M main
   git remote add origin https://github.com/YOUR_USER/cedar-crm.git
   git push -u origin main
   ```
   Authenticate via GitHub's supported flow. Check GitHub Actions.
2. On VM: clone repo (authenticate for private repo) and enter the directory.
   ```bash
   git clone https://github.com/YOUR_USER/cedar-crm.git
   cd cedar-crm
   cp .env.example .env
   python3 -c "import secrets;print(secrets.token_hex(32));print(secrets.token_hex(24))"
   nano .env
   ```
   Replace secrets with the fresh random values. Add/adjust:
   ```dotenv
   DJANGO_DEBUG=0
   DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,crm.your-domain.example
   DJANGO_CSRF_TRUSTED_ORIGINS=https://crm.your-domain.example
   DJANGO_HTTPS=1
   CRM_DOMAIN=crm.your-domain.example
   ```
   Replace the example domain with your real domain. Leave the database password as URL-safe random hex.
3. Launch:
   ```bash
   docker compose -f compose.yaml -f compose.prod.yaml up -d --build
   docker compose -f compose.yaml -f compose.prod.yaml ps
   docker compose -f compose.yaml -f compose.prod.yaml exec web python manage.py createsuperuser
   ```
   Caddy handles TLS after public DNS is correct. Create normal role accounts in /admin/; if showing a public demo prefer a separate read-only or isolated environment, don't seed production with shared credentials. Verify /health/ and sign in at your HTTPS URL. Inspect logs if not healthy.
4. Backup periodically: `docker compose exec -T db pg_dump -U cedar cedar > cedar-backup.sql` (protect the file). Restore only to a suitable test/target database; verify backup restore. Update via git pull and rebuild; back up before migrations.
5. OAuth/SSO, HttpOnly cookie token strategy, CSP, audit logs, monitoring, tenant separation, stronger reporting scheduler, rate limiting per proxy and load tests are production-hardening tasks. The portfolio MVP uses sessionStorage for tokens (per-tab; vulnerable to XSS). Production HTTPS is required. Do not store sensitive real customer data until hardening/security review is complete.

## API endpoints
| Method | Path | Purpose |
|---|---|---|
| POST | /api/token/ | username/password to access + refresh |
| POST | /api/token/refresh/ | rotate access/refresh |
| POST | /api/token/logout/ | blacklist refresh |
| GET | /api/me/ | identity and role |
| GET | /api/owners/ | allowable assignees |
| GET/POST | /api/customers/ | scoped list/create; search, ordering, page |
| GET/PATCH/DELETE | /api/customers/{id}/ | detail/edit/delete |
| GET/POST | /api/leads/ | deals; search, stage, ordering, page |
| GET/PATCH/DELETE | /api/leads/{id}/ | detail/edit/delete |
| GET | /api/dashboard/ | computed KPIs |
| GET | /api/reports/sales.csv | scoped export |
| GET | /health/ | DB/cache readiness |

## Two-day learning plan (12–16 focused hours)
Day 1: setup and seed (1h); study models, relationships and migrations (1h); JWT role access, serializers, viewsets and tests (2h); React flow, forms and API client (2h); implement an enhancement yourself, e.g. activity timeline (1h).
Day 2: understand query aggregates, cache isolation and report export (2h); run tests and verify UI (1h); GitHub push + CI (1h); deploy your VM and test HTTPS (2h, DNS/account dependent); make 2-minute demo + README and practice interview architecture (1h).

## Interview / resume
Only after you personally run, understand and verify the project, describe it as an independent portfolio project, not employer/client work. Sample:
- Built an enterprise CRM MVP using Django REST Framework, React, PostgreSQL and Redis, with JWT authentication and role-scoped customer/deal management.
- Implemented a searchable sales pipeline, aggregate analytics, cached dashboards and scoped CSV reports; wrote automated tests for authentication, object-level access and reporting.
- Containerized the stack; deployed through Gunicorn/Caddy **only if you successfully deploy it**.
Discuss customer ownership, authorization vs authentication, cache keys and invalidation, SQL aggregation, what indexes cover, refresh rotation, Docker networking, and tradeoffs. If using SQLite fallback, don't claim PostgreSQL/Redis were tested until you verify them.
