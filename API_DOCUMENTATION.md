# Secure Secrets Manager - API Documentation

## Base URL
```
http://localhost:5000/api
```

## Authentication
Most endpoints require authentication via session cookies. After login, subsequent requests will include session cookies automatically.

---

## Authentication Endpoints

### 1. Register User
**Endpoint:** `POST /auth/register`

**Description:** Create a new user account

**Request Body:**
```json
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "securepassword123"
}
```

**Response (201 Created):**
```json
{
  "message": "User registered successfully",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "created_at": "2026-05-28T10:30:00",
    "updated_at": "2026-05-28T10:30:00"
  }
}
```

**Errors:**
- `400 Bad Request`: Missing required fields or invalid input
- `409 Conflict`: Username or email already exists

---

### 2. Login User
**Endpoint:** `POST /auth/login`

**Description:** Authenticate user and establish session

**Request Body:**
```json
{
  "username": "john_doe",
  "password": "securepassword123",
  "remember": false
}
```

**Response (200 OK):**
```json
{
  "message": "Login successful",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "created_at": "2026-05-28T10:30:00",
    "updated_at": "2026-05-28T10:30:00"
  }
}
```

**Errors:**
- `400 Bad Request`: Missing username or password
- `401 Unauthorized`: Invalid credentials

---

### 3. Get User Profile
**Endpoint:** `GET /auth/profile`

**Description:** Get current authenticated user's profile

**Response (200 OK):**
```json
{
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "created_at": "2026-05-28T10:30:00",
    "updated_at": "2026-05-28T10:30:00"
  }
}
```

**Errors:**
- `401 Unauthorized`: User not authenticated

---

### 4. Logout User
**Endpoint:** `POST /auth/logout`

**Description:** End user session

**Response (200 OK):**
```json
{
  "message": "Logout successful"
}
```

---

## Secret Management Endpoints

### 1. Create Secret
**Endpoint:** `POST /secrets`

**Description:** Store a new encrypted secret

**Request Body:**
```json
{
  "name": "Production Database Password",
  "value": "MySecureDbPassword123!@#",
  "description": "Main production database credentials",
  "tags": "database,production,critical",
  "type": "password",
  "password": "optional_encryption_password"
}
```

**Response (201 Created):**
```json
{
  "message": "Secret created successfully",
  "secret": {
    "id": "uuid-here",
    "name": "Production Database Password",
    "description": "Main production database credentials",
    "tags": ["database", "production", "critical"],
    "secret_type": "password",
    "created_at": "2026-05-28T10:30:00",
    "updated_at": "2026-05-28T10:30:00",
    "accessed_at": null,
    "access_count": 0
  }
}
```

**Errors:**
- `400 Bad Request`: Missing secret name or value
- `401 Unauthorized`: User not authenticated
- `500 Internal Server Error`: Database error

---

### 2. List User's Secrets
**Endpoint:** `GET /secrets`

**Description:** Get all secrets owned by authenticated user

**Query Parameters:**
- `page`: Page number (default: 1)
- `per_page`: Secrets per page (default: 20, max: 100)

**Response (200 OK):**
```json
{
  "secrets": [
    {
      "id": "uuid-1",
      "name": "API Key",
      "description": "External API credentials",
      "tags": ["api", "external"],
      "secret_type": "api_key",
      "created_at": "2026-05-28T10:30:00",
      "updated_at": "2026-05-28T10:30:00",
      "accessed_at": "2026-05-28T11:00:00",
      "access_count": 5
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 25,
    "pages": 2
  }
}
```

**Errors:**
- `401 Unauthorized`: User not authenticated
- `400 Bad Request`: Invalid pagination parameters

---

### 3. Get Secret
**Endpoint:** `GET /secrets/<secret_id>`

**Description:** Retrieve and decrypt a specific secret

**Query Parameters:**
- `password`: Password if secret was encrypted with password (optional)

**Response (200 OK):**
```json
{
  "secret": {
    "id": "uuid-here",
    "name": "Production Database Password",
    "description": "Main production database credentials",
    "tags": ["database", "production"],
    "secret_type": "password",
    "created_at": "2026-05-28T10:30:00",
    "updated_at": "2026-05-28T10:30:00",
    "accessed_at": "2026-05-28T11:30:00",
    "access_count": 1
  },
  "value": "MySecureDbPassword123!@#"
}
```

**Errors:**
- `401 Unauthorized`: User not authenticated
- `403 Forbidden`: User does not own this secret
- `404 Not Found`: Secret not found
- `400 Bad Request`: Decryption failed (wrong password)

---

### 4. Update Secret Metadata
**Endpoint:** `PUT /secrets/<secret_id>`

**Description:** Update secret metadata (name, description, tags)

**Request Body:**
```json
{
  "name": "Updated Secret Name",
  "description": "Updated description",
  "tags": "updated,tags,here"
}
```

**Response (200 OK):**
```json
{
  "message": "Secret updated successfully",
  "secret": {
    "id": "uuid-here",
    "name": "Updated Secret Name",
    "description": "Updated description",
    "tags": ["updated", "tags", "here"],
    "secret_type": "password",
    "created_at": "2026-05-28T10:30:00",
    "updated_at": "2026-05-28T12:00:00",
    "accessed_at": "2026-05-28T11:30:00",
    "access_count": 1
  }
}
```

**Errors:**
- `401 Unauthorized`: User not authenticated
- `403 Forbidden`: User does not own this secret
- `404 Not Found`: Secret not found

---

### 5. Delete Secret
**Endpoint:** `DELETE /secrets/<secret_id>`

**Description:** Permanently delete a secret

**Response (200 OK):**
```json
{
  "message": "Secret deleted successfully"
}
```

**Errors:**
- `401 Unauthorized`: User not authenticated
- `403 Forbidden`: User does not own this secret
- `404 Not Found`: Secret not found

---

## Secret Sharing Endpoints

### 1. Create Share Link
**Endpoint:** `POST /secrets/<secret_id>/share`

**Description:** Generate a temporary shareable link for a secret

**Request Body:**
```json
{
  "expiry_minutes": 120,
  "access_limit": 5,
  "description": "Share with team for review"
}
```

**Response (201 Created):**
```json
{
  "message": "Share link created successfully",
  "shared_secret": {
    "id": "uuid-here",
    "token": "eW91cl9zZWN1cmVfdG9rZW5faGVyZV8zMjQ4Nzk=",
    "expiry_time": "2026-05-28T12:30:00",
    "access_limit": 5,
    "access_count": 0,
    "description": "Share with team for review",
    "created_at": "2026-05-28T10:30:00",
    "accessed_at": null,
    "is_valid": true
  },
  "share_url": "/api/share/eW91cl9zZWN1cmVfdG9rZW5faGVyZV8zMjQ4Nzk="
}
```

**Errors:**
- `401 Unauthorized`: User not authenticated
- `403 Forbidden`: User does not own this secret
- `404 Not Found`: Secret not found
- `400 Bad Request`: Invalid expiry time or access limit

---

### 2. Access Shared Secret
**Endpoint:** `GET /share/<token>`

**Description:** Access a secret via share token (no authentication required)

**Query Parameters:**
- `password`: Password if secret was encrypted with password (optional)

**Response (200 OK):**
```json
{
  "secret": {
    "id": "uuid-here",
    "name": "Production Database Password",
    "description": "Main production database credentials",
    "tags": ["database", "production"],
    "secret_type": "password",
    "created_at": "2026-05-28T10:30:00",
    "updated_at": "2026-05-28T10:30:00",
    "accessed_at": "2026-05-28T11:30:00",
    "access_count": 2
  },
  "value": "MySecureDbPassword123!@#",
  "share_info": {
    "created_by": "john_doe",
    "expires_at": "2026-05-28T12:30:00",
    "accesses_remaining": 3
  }
}
```

**Errors:**
- `404 Not Found`: Invalid or expired token
- `403 Forbidden`: Share link expired or access limit reached
- `400 Bad Request`: Decryption failed

---

### 3. List Share Links
**Endpoint:** `GET /secrets/<secret_id>/shares`

**Description:** List all share links for a secret

**Response (200 OK):**
```json
{
  "shares": [
    {
      "id": "uuid-1",
      "token": "token_here_1",
      "expiry_time": "2026-05-28T12:30:00",
      "access_limit": 5,
      "access_count": 2,
      "description": "Share with team",
      "created_at": "2026-05-28T10:30:00",
      "accessed_at": "2026-05-28T11:45:00",
      "is_valid": true
    }
  ]
}
```

**Errors:**
- `401 Unauthorized`: User not authenticated
- `403 Forbidden`: User does not own this secret
- `404 Not Found`: Secret not found

---

### 4. Revoke Share Link
**Endpoint:** `DELETE /share/<token>`

**Description:** Revoke a share link (prevent future access)

**Response (200 OK):**
```json
{
  "message": "Share link revoked successfully"
}
```

**Errors:**
- `401 Unauthorized`: User not authenticated
- `403 Forbidden`: User did not create this share
- `404 Not Found`: Invalid token

---

## Error Responses

### Common Error Format
```json
{
  "error": "Description of what went wrong"
}
```

### HTTP Status Codes
- `200 OK`: Request successful
- `201 Created`: Resource created successfully
- `400 Bad Request`: Invalid request parameters
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `409 Conflict`: Resource already exists
- `500 Internal Server Error`: Server error

---

## Example Workflow

### 1. Register and Login
```bash
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john",
    "email": "john@example.com",
    "password": "SecurePass123"
  }'

curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -c cookies.txt \
  -d '{
    "username": "john",
    "password": "SecurePass123"
  }'
```

### 2. Create and Manage Secrets
```bash
curl -X POST http://localhost:5000/api/secrets \
  -H "Content-Type: application/json" \
  -b cookies.txt \
  -d '{
    "name": "API Key",
    "value": "sk-12345",
    "tags": "api,production"
  }'

curl -X GET http://localhost:5000/api/secrets \
  -b cookies.txt
```

### 3. Share a Secret
```bash
curl -X POST http://localhost:5000/api/secrets/secret-id/share \
  -H "Content-Type: application/json" \
  -b cookies.txt \
  -d '{
    "expiry_minutes": 60,
    "access_limit": 3
  }'

# Access shared secret (no authentication needed)
curl -X GET http://localhost:5000/api/share/token-here
```

---

## Security Notes

1. **Encryption**: All secrets are encrypted before storage using Fernet
2. **Session Security**: Use HTTPS in production
3. **Password Hashing**: User passwords are hashed using PBKDF2-SHA256
4. **Token Generation**: Share tokens use secure random generation
5. **Access Control**: Each secret has strict ownership validation
6. **Expiration**: Share links expire after the specified time
7. **Access Limits**: Share links can be limited to N accesses

---

## Rate Limiting

Rate limiting is applied to all API endpoints. Limits are enforced in-memory (resets on server restart). In production, use a Redis-backed limiter.

**Default limits:** 10 requests per 60 seconds per IP (unauthenticated) or user ID (authenticated).

**Response when limit exceeded (429):**
```json
{
  "error": "Rate limit exceeded",
  "retry_after": 45
}
```

---

## Audit Logging

All share link accesses are written to the `ShareAuditLog` table, including:
- Timestamp, IP address, User-Agent, HTTP Referer
- Access status: `success`, `failed`, `expired`, `limit_reached`

Secret-level events (view, edit, delete, share) are written to the application log.

---

## Security Notes

1. **Encryption**: All secrets are encrypted before storage using Fernet (AES-128-CBC + HMAC-SHA256)
2. **Password Hashing**: User passwords use PBKDF2-SHA256 (100,000 iterations) via Werkzeug
3. **Session Security**: HttpOnly + SameSite=Lax cookies; Secure flag enabled in production
4. **Token Generation**: Share tokens use `secrets.token_urlsafe(48)` (64 URL-safe chars)
5. **Access Control**: `check_secret_ownership` decorator enforces `user_id` on every secret operation
6. **Expiration**: Share links enforce both time-based expiry and access-count limits
7. **Input Validation**: All inputs are validated with regex patterns before processing
