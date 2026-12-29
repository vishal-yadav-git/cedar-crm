# Verification record
- Django system check: passed.
- Database migration generation: passed.
- 11 automated Django tests: passed with SQLite and local memory cache; separately passed with real PostgreSQL and Redis processes using isolated temporary test data.
- React/Vite production build: passed.
- Chromium browser flow: passed against Django serving the compiled React application (SQLite/local memory cache): sign in, dashboard, create customer, create deal, change stage to Won, export CSV, sign out. Screenshots are from this test with fictional demo data.
- Docker and Caddy deployment configuration supplied; Docker Engine was unavailable in the authoring environment. Container build, GitHub CI, public DNS, TLS and live hosting have not been run. Run these on your own VM.
- This is a portfolio MVP; production security and scale hardening remain.
