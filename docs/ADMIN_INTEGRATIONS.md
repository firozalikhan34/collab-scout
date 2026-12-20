# Admin integration setup

Back up the database and generate a stable Fernet key on the backend:
```sh
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```
Set INTEGRATION_SETTINGS_KEY in the server-only backend .env. Do not commit it. Back it up securely; losing it makes stored integration credentials unreadable.

Run `alembic upgrade head` from backend, then rebuild the frontend and restart the API. If existing payment records are from a different mode than CASHFREE_MODE, set CASHFREE_LEGACY_MODE to the correct historical mode before migration. If historical orders span both environments, reconcile their modes individually before allowing checkout.

Sign in with the authorized Google administrator (ADMIN_EMAILS), open /admin, and use Integrations & brand discovery.
- Cashfree: save separate sandbox and production credentials, choose which environment is active. Configure the signed webhook at the public HTTPS API base + /payments/webhook. Sandbox payments do not grant paid access. Test payments and verify production credentials before enabling live checkout. Keep old merchant credentials available until pending orders are reconciled.
- SMTP: enter host, port, TLS mode, sender and credentials; save and send a test message to the administrator email. Verification is sent on registration; delivery failure does not discard the new account. Users can resend.
- Brands: search Brave or enter a public business contact manually. Confirm geography from evidence, not the query. Curated records blend with provider results and remain subject to existing creator contact quotas.
- Legal: configure VITE_LEGAL_BUSINESS_NAME and VITE_LEGAL_CONTACT_EMAIL before the production frontend build. The no-refund policy preserves mandatory consumer rights.

Run backend tests with python -m pytest tests -v and frontend npm ci && npm run build. Verify live providers separately.
