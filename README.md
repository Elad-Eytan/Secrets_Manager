# Secure Secrets Manager

A Flask application for securely storing API keys and sensitive credentials with encryption, access control, and expiring share links.

## Features

- Securely store API keys and credentials encrypted with Fernet (AES-128-CBC)
- Share secrets via expiring, access-limited links — no account required for recipients
- Full CRUD operations with ownership enforcement
- Session-based authentication with PBKDF2-SHA256 password hashing
- Audit logging for all share link accesses
- Rate limiting and input validation on all endpoints
- Web UI (HTML templates) + REST API

## Project Structure

```
Lab 4 - Flask/
├── app/
│   ├── __init__.py              # App factory (create_app)
│   ├── models/
│   │   ├── user.py              # User model + password hashing
│   │   ├── secret.py            # Secret model + access tracking
│   │   ├── shared_secret.py     # Share link model + token generation
│   │   ├── share_audit_log.py   # Audit log for share accesses
│   │   └── share_access_control.py  # IP whitelist / password control
│   ├── routes/
│   │   ├── auth.py              # /api/auth — register, login, logout, profile
│   │   ├── secrets.py           # /api/secrets — CRUD endpoints
│   │   ├── sharing.py           # /api/secrets/<id>/share, /api/share/<token>
│   │   └── frontend.py          # HTML web UI routes
│   └── utilities/
│       ├── encryption.py        # EncryptionManager (Fernet + PBKDF2)
│       ├── decorators.py        # require_json, check_secret_ownership, validate_shared_secret_token
│       ├── secret_utils.py      # encrypt_and_store_secret, decrypt_secret
│       ├── audit.py             # log_share_access, log_secret_access
│       ├── validation.py        # InputValidator — regex-based sanitization
│       └── rate_limit.py        # In-memory rate limiter
├── run.py                       # Entry point
├── config.py                    # Development / Production / Testing configs
├── requirements.txt
├── test_endpoints.py            # API tests (requires running server)
├── test_frontend.py             # Frontend route tests
├── API_DOCUMENTATION.md         # Full endpoint reference with examples
├── .env.example                 # Environment variable template
└── .gitignore
```

## Implementation Status

- ✅ **Phase 1** — Project setup, app factory, config, virtual environment
- ✅ **Phase 2** — Encrypted secret storage (Fernet), CRUD endpoints, user authentication
- ✅ **Phase 3** — One-time/expiring share links with access limits
- ✅ **Phase 4** — Access control (ownership checks), audit logging, rate limiting, input validation
- ✅ **Phase 5** — API documentation, code comments, setup/deployment instructions

## Setup

### 1. Activate Virtual Environment

**Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
```

**macOS/Linux:**
```bash
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and fill in values:

```bash
cp .env.example .env
```

Key variables:

| Variable | Description | Default |
|---|---|---|
| `FLASK_ENV` | Environment (`development`, `production`, `testing`) | `development` |
| `SECRET_KEY` | Flask session secret — use a long random string in production | auto-generated |
| `ENCRYPTION_KEY` | 32-byte Fernet key (base64) — persists across restarts | auto-generated |
| `DATABASE_URL` | SQLAlchemy connection string | `sqlite:///secrets_manager_dev.db` |

> **Important:** If `ENCRYPTION_KEY` is not set, a new key is generated each run and previously encrypted secrets cannot be decrypted. Always set this in production.

### 4. Run the Application

```bash
python run.py
```

Server starts at `http://127.0.0.1:5000`.

### 5. Run Tests

Make sure the server is running, then:

```bash
python test_endpoints.py   # API endpoint tests
python test_frontend.py    # HTML frontend tests
```

## Quick Start (curl)

```bash
# Register
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","email":"alice@example.com","password":"SecurePass123"}'

# Login (save cookies)
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -c cookies.txt \
  -d '{"username":"alice","password":"SecurePass123"}'

# Store a secret
curl -X POST http://localhost:5000/api/secrets \
  -H "Content-Type: application/json" \
  -b cookies.txt \
  -d '{"name":"GitHub Token","value":"ghp_xxxx","tags":"github,ci","type":"token"}'

# List secrets
curl http://localhost:5000/api/secrets -b cookies.txt

# Share a secret (returns a token)
curl -X POST http://localhost:5000/api/secrets/<secret_id>/share \
  -H "Content-Type: application/json" \
  -b cookies.txt \
  -d '{"expiry_minutes":60,"access_limit":3}'

# Access shared secret (no login required)
curl http://localhost:5000/api/share/<token>
```

See [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for the full endpoint reference.

## Architecture

### App Factory Pattern

`create_app(config_name)` in `app/__init__.py` initializes Flask, SQLAlchemy, Flask-Login, and registers all blueprints. This enables per-environment configuration and isolated testing.

### Encryption

Secrets are encrypted before being written to the database:

1. **Master-key encryption** — default path, uses a Fernet key stored in `ENCRYPTION_KEY` env var.
2. **Password encryption** — optional; caller supplies a password, a per-secret PBKDF2-derived key is used, and the salt is stored alongside the ciphertext.

```
secret value  →  Fernet.encrypt(master_key)  →  base64 blob stored in DB
```

### Share Links

A share link is a `SharedSecret` row with:
- A 64-char URL-safe token (generated with `secrets.token_urlsafe`)
- An `expiry_time` (UTC datetime)
- An optional `access_limit` (integer)

The `GET /api/share/<token>` endpoint validates both constraints before decrypting and returning the secret value. Each valid access increments `access_count` and is written to `ShareAuditLog`.

### Authentication

Flask-Login manages sessions. Passwords are stored as PBKDF2-SHA256 hashes via Werkzeug's `generate_password_hash`. The `check_secret_ownership` decorator enforces that `secret.user_id == current_user.id` on every secret operation.

## Security Considerations

- **Never commit `.env`** — it contains your `SECRET_KEY` and `ENCRYPTION_KEY`.
- **Rotate `ENCRYPTION_KEY` carefully** — rotating requires re-encrypting all secrets.
- **Use HTTPS in production** — session cookies should be sent over TLS only (`SESSION_COOKIE_SECURE = True` is set in `ProductionConfig`).
- **Use a real database in production** — SQLite is fine for development; use PostgreSQL for production.
- **Rate limiting** — the in-memory rate limiter resets on restart. Use Redis or a database-backed limiter in production.

## Production Deployment (Gunicorn)

```bash
pip install gunicorn
FLASK_ENV=production gunicorn -w 4 -b 0.0.0.0:8000 "run:app"
```

Set all environment variables (`SECRET_KEY`, `ENCRYPTION_KEY`, `DATABASE_URL`) before starting.

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| Flask | 3.0.0 | Web framework |
| Flask-SQLAlchemy | 3.1.1 | ORM / database layer |
| Flask-Login | 0.6.3 | Session authentication |
| cryptography | 41.0.7 | Fernet encryption, PBKDF2 |
| python-dotenv | 1.0.0 | `.env` file loading |
| Werkzeug | 3.0.1 | Password hashing, WSGI utilities |

## References

- [Flask Documentation](https://flask.palletsprojects.com/)
- [SQLAlchemy ORM](https://docs.sqlalchemy.org/)
- [cryptography Library](https://cryptography.io/)
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
