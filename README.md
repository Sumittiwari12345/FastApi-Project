# FastAPI backend for users and posts

A FastAPI backend for managing users and posts, with optional Redis caching, JWT auth, and Alembic migrations. You can run it locally with **SQLite** (simplest) or with **PostgreSQL** and **Redis** for a production-like setup.

## What does this do?

Think of this as a reliable system for:

1. **Managing Users** - Create, update, find, and organize user information easily
2. **Optional Redis caching** — Speeds up repeated reads when Redis is available; the API still works if Redis is off
3. **Advanced Search** - Find users by name, creation date, or other details with powerful filters
4. **Tracking Posts** - Keep posts organized by user and see who's creating what
5. **Security** - Only authorized people can make changes to the data

## What is in the stack?

- **FastAPI** — HTTP API framework
- **SQLAlchemy (async)** — ORM and database access
- **Pydantic** — Request/response validation
- **SQLite** — Default-friendly local database (`aiosqlite`) when you use a `sqlite+aiosqlite://` URL
- **PostgreSQL** — Supported via `asyncpg` when you use a `postgresql+asyncpg://` URL
- **Redis** — Optional; list/detail responses are cached when Redis is reachable. If Redis is down, the API still runs without caching
- **Alembic** — Database migrations (use with PostgreSQL; for SQLite-only dev you can use `scripts/init_db.py` instead)
- **JWT (python-jose)** — Bearer tokens for protected write routes
- **Pytest** — API tests (`tests/test_api.py`)

## Project structure

```
.
├── alembic/                          # Database migrations
│   ├── env.py                       # Alembic configuration
│   ├── script.py.mako               # Migration template
│   └── versions/
│       └── 202605190001_initial.py  # Initial schema migration
│
├── app/
│   ├── __init__.py
│   ├── main.py                      # FastAPI application entry point
│   ├── database.py                  # Database engine and session factory
│   │
│   ├── cache/
│   │   └── redis.py                 # Redis client and cache operations
│   │
│   ├── config/
│   │   └── settings.py              # Environment variables configuration
│   │
│   ├── models/                      # SQLAlchemy ORM models
│   │   ├── user.py                  # User model with relationship to posts
│   │   └── post.py                  # Post model with foreign key to user
│   │
│   ├── routes/                      # API route handlers
│   │   ├── auth.py                  # Authentication endpoints
│   │   ├── users.py                 # User CRUD and aggregation endpoints
│   │   └── posts.py                 # Post create, list, and stats endpoints
│   │
│   ├── schemas/                     # Pydantic models for validation/serialization
│   │   ├── auth.py                  # Authentication request/response models
│   │   ├── user.py                  # User schemas with pagination and stats
│   │   └── post.py                  # Post schemas and aggregation models
│   │
│   ├── services/                    # Business logic layer
│   │   ├── auth_service.py          # Authentication logic
│   │   ├── user_service.py          # User CRUD and aggregation with caching
│   │   └── post_service.py          # Post create/list/stats with optional caching
│   │
│   └── utils/                       # Utility functions
│       ├── exceptions.py            # Custom exception classes
│       ├── logging.py               # Logging configuration
│       ├── responses.py             # Response formatting utilities
│       └── security.py              # JWT token generation and validation
│
├── tests/
│   ├── __init__.py
│   └── test_api.py                  # API tests (async, in-memory SQLite)
│
├── scripts/
│   └── init_db.py                   # Create tables from models (SQLite dev)
│
├── alembic.ini                      # Alembic CLI configuration
├── pytest.ini                       # Pytest configuration
├── requirements.txt                 # Python dependencies
├── run_local.ps1                    # Windows: venv + init DB + uvicorn (reload, 127.0.0.1)
├── run_server.ps1                   # Windows: venv + init DB + uvicorn (0.0.0.0:8000, no reload)
├── verify_project.py                # Optional sanity checks for repo layout
├── .env                             # You create this (local secrets; gitignored)
├── assignment.db                    # SQLite file (optional; appears if you use SQLite URL)
└── README.md                        # This file
```

## Getting started

### Prerequisites

- **Python 3.10+**
- **PostgreSQL** and **Redis** — only if you choose that setup (see below)
- **Windows PowerShell** — optional; only needed if you use the bundled `run_local.ps1` / `run_server.ps1` scripts

### Fastest path (Windows)

From the project root:

```powershell
.\run_local.ps1
```

This creates `.venv` if missing, installs dependencies, runs `scripts\init_db.py`, then starts Uvicorn with `--reload` on **http://127.0.0.1:8000** using values from your `.env`.

### Manual setup (any OS)

**1. Virtual environment**

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

**2. Environment file**

Create a file named `.env` in the project root (same folder as `README.md`). Example:

```env
APP_NAME="FastAPI Users Backend"
APP_ENV=development
DEBUG=true
API_V1_PREFIX=/api/v1

# SQLite (simplest local dev)
DATABASE_URL=sqlite+aiosqlite:///./assignment.db

# Or PostgreSQL (use with Alembic migrations)
# DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/assignment_db

REDIS_URL=redis://localhost:6379/0

JWT_SECRET_KEY=your-super-secret-key-change-in-production
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60

# Login for POST /api/v1/auth/token — password must be at least 6 characters (Pydantic rule)
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=change-me-in-production

BACKEND_CORS_ORIGINS=http://localhost:3000,http://localhost:8000
```

**3. Database tables**

- **SQLite:** `python scripts/init_db.py` (or `.\.venv\Scripts\python.exe scripts\init_db.py` on Windows after activating the venv).
- **PostgreSQL:** create the empty database, then `alembic upgrade head`.

**4. Run the API**

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000/docs** (or **http://localhost:8000/docs**). Health check: **GET /health**.

**Redis:** If nothing is listening on `REDIS_URL`, startup logs a warning and the API continues **without** caching.

### Alternative: listen on all interfaces

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

On Windows you can use `.\run_server.ps1`, which runs `init_db.py` then Uvicorn on `0.0.0.0:8000` without `--reload`.

### Docker

This repository **does not** ship `docker-compose.yml` or a `Dockerfile`. If you use Docker elsewhere, point `DATABASE_URL` and `REDIS_URL` at your containers and run Uvicorn the same way as above.

## API documentation

### Swagger UI

With the server running, open:

- **http://127.0.0.1:8000/docs** or **http://localhost:8000/docs**

### Health

`GET /health` returns `{ "status": "ok" }`.

### Login (JWT) for write operations

Protected routes use **OAuth2 bearer** tokens. Obtain a token with the same `ADMIN_EMAIL` / `ADMIN_PASSWORD` values as in your `.env` (password must be at least **6** characters):

```http
POST /api/v1/auth/token
Content-Type: application/json

{
  "email": "admin@example.com",
  "password": "change-me-in-production"
}
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

Now use this token for any changes:

```bash
Authorization: Bearer <access_token>
```

## Working with users

### Create a New User 

```bash
POST /api/v1/users
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "John Doe",
  "email": "john@example.com"
}
```

Response: `201 Created`
```json
{
  "id": 1,
  "name": "John Doe",
  "email": "john@example.com",
  "created_at": "2026-05-19T10:30:00+00:00"
}
```

### List All Users (with Pagination)

```bash
GET /api/v1/users?page=1&limit=10
```

Gets 10 users per page.

Response: `200 OK`
```json
{
  "page": 1,
  "limit": 10,
  "total": 42,
  "items": [
    {
      "id": 1,
      "name": "John Doe",
      "email": "john@example.com",
      "created_at": "2026-05-19T10:30:00+00:00"
    }
  ]
}
```

**Caching:** List and detail responses can be cached for about 60 seconds when Redis is enabled (see [How caching works](#how-caching-works)).

### Get One Specific User

```bash
GET /api/v1/users/1
```

Response: `200 OK`
```json
{
  "id": 1,
  "name": "John Doe",
  "email": "john@example.com",
  "created_at": "2026-05-19T10:30:00+00:00"
}
```

**Caching:** Same as list — about 60 seconds when Redis is enabled.

### Update a User

```bash
PUT /api/v1/users/1
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Jane Doe",
  "email": "jane@example.com"
}
```

Response: `200 OK` - Returns updated user

**Note:** The cache automatically clears when you update, so the next request gets fresh data.

### Delete a User

```bash
DELETE /api/v1/users/1
Authorization: Bearer <token>
```

Response: `204 No Content` (empty - user is gone)

**Important:** If a user is deleted, all their posts are deleted too!

### Find Users (Search & Filter)

```bash
# Find by name
GET /api/v1/users/search?name=john

# Find users created after a date
GET /api/v1/users/search?created_after=2026-05-01

# Combine filters
GET /api/v1/users/search?name=john&created_after=2026-05-01
```

Response: `200 OK`
```json
[
  {
    "id": 1,
    "name": "John Doe",
    "email": "john@example.com",
    "created_at": "2026-05-19T10:30:00+00:00"
  }
]
```

### Get User Statistics

```bash
GET /api/v1/users/stats
```

See interesting numbers about users:

Response: `200 OK`
```json
{
  "total_users": 42,
  "users_created_last_7_days": 8,
  "grouped_by_email_domain": {
    "gmail.com": 18,
    "yahoo.com": 12,
    "example.com": 12
  }
}
```

## Working with posts

Implemented routes: **create post**, **list posts** (optional `user_id` filter), **post statistics**. There is no separate get-by-id, update, or delete post endpoint in this version.

### Create a post

```bash
POST /api/v1/posts
Authorization: Bearer <token>
Content-Type: application/json

{
  "user_id": 1,
  "title": "My First Post",
  "content": "This is the content of my first post."
}
```

Response: `201 Created`
```json
{
  "id": 1,
  "user_id": 1,
  "title": "My First Post",
  "content": "This is the content of my first post.",
  "created_at": "2026-05-19T10:35:00+00:00"
}
```

**Rules:**
- Title: 1-200 characters
- Content: At least 1 character
- User must exist!

### List Posts

```bash
# Get all posts
GET /api/v1/posts

# Get only posts from user 1
GET /api/v1/posts?user_id=1
```

Response: `200 OK`
```json
[
  {
    "id": 1,
    "user_id": 1,
    "title": "My First Post",
    "content": "This is the content of my first post.",
    "created_at": "2026-05-19T10:35:00+00:00"
  }
]
```

### Get post statistics

```bash
GET /api/v1/posts/stats
```

See how many posts each user created:

Response: `200 OK`
```json
[
  {
    "user_id": 1,
    "user_name": "John Doe",
    "posts_count": 5
  },
  {
    "user_id": 2,
    "user_name": "Jane Doe",
    "posts_count": 3
  }
]
```

**Caching:** About 60 seconds when Redis is enabled.

## How caching works

Read-heavy routes can be cached in **Redis** for about **60 seconds** per key:

| Endpoint | Cached content | TTL |
|----------|----------------|-----|
| `GET /api/v1/users` | Paginated user list | ~60 s |
| `GET /api/v1/users/{id}` | Single user | ~60 s |
| `GET /api/v1/posts` | Post list | ~60 s |
| `GET /api/v1/posts/stats` | Per-user post counts | ~60 s |

All TTL behaviour above applies only when **Redis** is running; otherwise responses are always read from the database.

**When cache clears (Redis connected):**
- Create / update / delete **user** → user list, user detail, and related caches refresh
- **Create post** → post list and post stats caches refresh

### Cache logs

When Redis is available, cache hits/misses appear in the **Uvicorn console output** (depending on log level). If Redis is offline, caching is skipped and no cache lines are emitted.

## Running tests

Make sure everything works! Run the automated tests:

```bash
# Run all tests
pytest

# See detailed results
pytest -v

# See code coverage
pytest --cov=app

# Run just one test file
pytest tests/test_api.py

# Run one specific test
pytest tests/test_api.py::test_create_user -v
```

On **Windows**, if a helper script prints emojis and the console raises `UnicodeEncodeError`, run `chcp 65001` or set `PYTHONUTF8=1` for that session.

### What gets tested?

- User CRUD, pagination, search, stats  
- Post **create**, **list**, **filter by user**, **stats** (not full post CRUD)  
- Login and protected routes  
- Validation and common errors  
- Tests set their own env vars (`tests/test_api.py`); they do not read your `.env`

### In-memory SQLite in tests

Tests use a super-fast temporary database (SQLite in memory) that's created fresh for each test. No setup needed!

## Understanding errors

JSON error bodies usually look like `{ "success": false, "message": "...", "data": null }` (validation errors put details in `data`).

| Code | Meaning | Typical case |
|------|---------|----------------|
| 200 | OK | Successful read or update |
| 201 | Created | New user or post |
| 204 | No content | User deleted |
| 400 | Bad request | Malformed request |
| 401 | Unauthorized | Invalid credentials on `POST /api/v1/auth/token` |
| 403 | Forbidden | Missing bearer token on protected routes (OAuth2) |
| 404 | Not found | User id does not exist |
| 409 | Conflict | Email already in use |
| 422 | Unprocessable entity | Pydantic validation failed |
| 500 | Server error | Unhandled exception |

### Error Response Example

```json
{
  "success": false,
  "message": "User already exists with this email",
  "data": null
}
```

### Validation Error Example

If your data doesn't match the rules:

```json
{
  "success": false,
  "message": "Validation error",
  "data": [
    {
      "type": "string_pattern",
      "loc": ["body", "email"],
      "msg": "Input should be a valid email",
      "input": "not-an-email"
    }
  ]
}
```

## How data is organized

### The Users Table

Stores information about each user:

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);
```

- Each user has a unique ID
- Email must be unique (no duplicates!)
- Created time is always stored

### The Posts Table

Stores posts, linked to their authors:

```sql
CREATE TABLE posts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    title VARCHAR(200) NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

- Each post belongs to one user (user_id)
- If you delete a user, their posts disappear too (CASCADE)
- All times stored in UTC

### Why This Design?

 **Cascading Deletes** - If you delete a user, their posts go away too  
 **Timestamps** - Always know when things were created  
 **Unique Emails** - No two users with same email  
 **Foreign Keys** - Posts stay connected to their users

## Database migrations

Over time, you might need to change your database. Alembic handles this safely:

### Create a New Migration

```bash
# Automatically detect model changes and create migration
alembic revision --autogenerate -m "Add new column"

# Or create an empty one for custom changes
alembic revision -m "My custom migration"
```

### Apply Changes to Database

```bash
# Update to latest version
alembic upgrade head

# Go to a specific version
alembic upgrade 202605190001

# Go back one version
alembic downgrade -1

# See history of all migrations
alembic history
```

### Migration Files Live Here

```
alembic/versions/
├── 202605190001_initial.py    # First migration (creates users & posts tables)
└── (future migrations here)
```

## Deployment notes

Run the app behind a process manager (systemd, Windows Service, IIS + HttpPlatformHandler, etc.) or a platform (Railway, Fly.io, AWS, etc.) using the same Uvicorn command you use locally, with production environment variables.

### Production `.env` hints

When deploying to a real server, update your `.env`:

```env
APP_ENV=production
DEBUG=false
JWT_SECRET_KEY=<generate-a-super-random-long-key>
DATABASE_URL=postgresql+asyncpg://user:password@server.com:5432/dbname
REDIS_URL=redis://cache-server.com:6379/0
ADMIN_EMAIL=<your-admin-email>
ADMIN_PASSWORD=<very-strong-password>
BACKEND_CORS_ORIGINS=https://yourdomain.com
```

## Developer tips

### Auto-Reload While Coding

```bash
uvicorn app.main:app --reload
```

Your API restarts whenever you save a file!

### See SQL Queries Being Executed

Set `DEBUG=true` in `.env` to see every database query in the logs.

### Play with the API Interactively

Visit `http://localhost:8000/docs` - you can test every endpoint right in your browser!

### Connect to PostgreSQL

```bash
psql -U postgres -d assignment_db
```

### Connect to SQLite (local file)

```bash
sqlite3 assignment.db
```

### Example SQL

```sql
SELECT * FROM users;
SELECT * FROM posts WHERE user_id = 1;
SELECT COUNT(*) FROM users;
SELECT user_id, COUNT(*) AS post_count FROM posts GROUP BY user_id;
```

### Monitor Redis Cache

```bash
# Connect to Redis
redis-cli

# See what's cached right now
KEYS *

# Get a specific cache value
GET "users:list:page=1:limit=10"

# Watch all commands happening
MONITOR

# Exit
exit
```

### Minimal layout (mental map)

```
app/          # FastAPI app, routes, services, models, schemas, Redis cache helper
tests/        # Pytest + httpx async client against the ASGI app
alembic/      # Migration scripts
scripts/      # init_db.py for quick SQLite table creation
```

## Feature checklist

### Users

- Create, list (paginated), get by id, update, delete  
- Search by name and `created_after`  
- Aggregate stats  
- Validation, conflict handling, optional Redis caching for reads  

### Posts

- Create (auth required), list, filter by `user_id`, per-user stats  
- Posts removed when their user is deleted (database cascade)  
- Optional Redis caching for reads  

### Cross-cutting

- JWT login (`POST /api/v1/auth/token`) and bearer protection on write routes  
- Alembic migrations for PostgreSQL-style workflows  
- Structured logging; SQL echo when `DEBUG=true`  
- Automated API tests (`pytest`)


