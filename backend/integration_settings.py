"""Encrypted, database-backed admin integration settings; secrets never returned to UI."""
import json
import os
import re
import ssl
import smtplib
from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException

MODES = ("sandbox", "production")


class IntegrationStore:
    def __init__(self, model):
        self.model = model

    @staticmethod
    def cipher():
        key = os.getenv("INTEGRATION_SETTINGS_KEY")
        if not key:
            raise HTTPException(503, "Set INTEGRATION_SETTINGS_KEY on the backend first")
        try:
            return Fernet(key.encode())
        except (ValueError, TypeError):
            raise HTTPException(503, "Invalid integration encryption key")

    def load(self, session, name, defaults):
        row = session.get(self.model, name)
        if row is None:
            return dict(defaults)
        try:
            value = json.loads(self.cipher().decrypt(row.payload.encode()).decode())
            if not isinstance(value, dict):
                raise ValueError()
            return value
        except (InvalidToken, ValueError, TypeError):
            raise HTTPException(503, "Integration settings cannot be decrypted")

    def save(self, session, name, value):
        encrypted = self.cipher().encrypt(json.dumps(value).encode()).decode()
        row = session.get(self.model, name)
        if row:
            row.payload = encrypted
        else:
            session.add(self.model(name=name, payload=encrypted))

    @staticmethod
    def env_mode():
        return "production" if os.getenv("CASHFREE_MODE") == "production" else "sandbox"

    def mode(self, session):
        return self.load(session, "cashfree_active", {"mode": self.env_mode()})["mode"]

    def cashfree(self, session, mode):
        if mode not in MODES:
            raise HTTPException(422, "Invalid Cashfree mode")
        defaults = {
            "client_id": os.getenv("CASHFREE_" + mode.upper() + "_CLIENT_ID", ""),
            "client_secret": os.getenv("CASHFREE_" + mode.upper() + "_CLIENT_SECRET", ""),
        }
        if mode == self.env_mode():
            defaults["client_id"] = defaults["client_id"] or os.getenv("CASHFREE_CLIENT_ID", "")
            defaults["client_secret"] = defaults["client_secret"] or os.getenv("CASHFREE_CLIENT_SECRET", "")
        return self.load(session, "cashfree_" + mode, defaults)

    def smtp(self, session):
        return self.load(session, "smtp", {
            "host": os.getenv("SMTP_HOST", ""), "port": os.getenv("SMTP_PORT", "587"),
            "username": os.getenv("SMTP_USER", ""), "password": os.getenv("SMTP_PASSWORD", ""),
            "from_email": os.getenv("SMTP_FROM", ""), "security": os.getenv("SMTP_SECURITY", "starttls"),
        })

    @staticmethod
    def smtp_ready(cfg):
        return bool(cfg.get("host") and cfg.get("from_email") and
                    (not cfg.get("username") or cfg.get("password")))

    def summary(self, session):
        modes = {}
        for mode in MODES:
            cfg = self.cashfree(session, mode)
            modes[mode] = {"client_id": cfg.get("client_id", ""),
                           "secret_set": bool(cfg.get("client_secret")),
                           "ready": bool(cfg.get("client_id") and cfg.get("client_secret"))}
        cfg = self.smtp(session)
        return {"cashfree": {"active_mode": self.mode(session), "modes": modes},
                "smtp": {**{k: cfg.get(k, "") for k in ("host", "port", "username", "from_email", "security")},
                         "password_set": bool(cfg.get("password")), "ready": self.smtp_ready(cfg)},
                "encryption_key_configured": bool(os.getenv("INTEGRATION_SETTINGS_KEY"))}


def deliver_email(cfg, message):
    if not IntegrationStore.smtp_ready(cfg):
        raise HTTPException(503, "Email delivery not configured")
    context = ssl.create_default_context()
    try:
        port = int(cfg["port"])
        if cfg["security"] == "ssl":
            connection = smtplib.SMTP_SSL(cfg["host"], port, timeout=15, context=context)
        elif cfg["security"] == "starttls":
            connection = smtplib.SMTP(cfg["host"], port, timeout=15)
        else:
            raise ValueError("Unsupported SMTP security")
        with connection as smtp:
            if cfg["security"] == "starttls":
                smtp.ehlo()
                smtp.starttls(context=context)
                smtp.ehlo()
            if cfg.get("username"):
                smtp.login(cfg["username"], cfg["password"])
            smtp.send_message(message)
    except (OSError, ValueError, KeyError, smtplib.SMTPException):
        raise HTTPException(503, "Email delivery unavailable; check SMTP configuration")
