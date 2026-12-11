# Social analytics sync
Generate a Fernet key with python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" and set SOCIAL_TOKEN_KEY in backend .env. Back up the key securely; losing it requires reconnection.
Run alembic upgrade head, then reconnect existing accounts.
Run python sync_social.py from backend daily using Windows Task Scheduler or Linux cron. Use the backend virtual environment Python executable and backend working directory. Do not run multiple jobs concurrently.
YouTube uses offline OAuth refresh tokens. Meta uses long-lived user tokens and requires reconnection when expired or revoked. No provider tokens are sent to the frontend. History is collected prospectively; no invented historical data.
