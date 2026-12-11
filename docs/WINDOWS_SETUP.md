# Windows local setup (no Docker)
Install Python 3.11+, Node.js 22+, MySQL 8. Create a fresh database named collabscout and a dedicated database user.
Backend CMD:
```bat
cd backend
py -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements-dev.txt
copy .env.example .env
```
Edit .env with database credentials and a random JWT secret (at least 32 characters). Generate one with python -c "import secrets; print(secrets.token_hex(32))".
```bat
alembic upgrade head
python -m pytest tests -v
uvicorn main:app --reload
```
Use a fresh database for the initial migration; do not run it over existing tables.
Frontend in a separate CMD:
```bat
cd frontend
copy .env.example .env
npm install
npm run build
npm run dev
```
Open http://localhost:5173. API docs: http://localhost:8000/docs.
Google login requires matching Google client IDs and authorized JavaScript origin. Cashfree requires sandbox credentials and an approved return URL. Configure the webhook at /payments/webhook on a publicly reachable HTTPS backend. Brave search requires a valid API key; local OSM discovery can operate without it.
