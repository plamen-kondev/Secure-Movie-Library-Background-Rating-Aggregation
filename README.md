# Secure Movie Library & Background Rating Aggregation

A REST API for a movie library, built with **FastAPI**, **MariaDB** and **raw SQL** (no ORM).
Movies are protected by JWT authentication with two roles. When an admin adds a movie,
its rating is looked up from the **OMDb API in the background**, so the request returns
immediately.

## Features

- CRUD for movies, with validation, title filtering and sorting by rating
- JWT login with two roles: `ADMIN` (full access) and `USER` (read-only)
- Background rating enrichment from OMDb after a movie is created
- Graceful handling of OMDb failures (the movie is kept and marked `FAILED` or `NOT_FOUND`)
- One consistent JSON error format for every error
- 53 automated tests

## Requirements

- Python 3.10 or newer (developed on 3.14)
- MariaDB 10.6 or newer (developed on 11.4)
- A free OMDb API key: https://www.omdbapi.com/apikey.aspx

## Setup (Windows PowerShell)

1. Clone and enter the project:

   ```powershell
   git clone https://github.com/plamen-kondev/Secure-Movie-Library-Background-Rating-Aggregation.git
   cd Secure-Movie-Library-Background-Rating-Aggregation
   ```

2. Create and activate a virtual environment, then install the packages:

   ```powershell
   py -m venv .venv
   Set-ExecutionPolicy -Scope Process Bypass
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. Create the database and a dedicated user. Open the MariaDB client as root
   (`mariadb -u root -p`) and run, with your own password:

   ```sql
   CREATE DATABASE movie_library CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'movies'@'localhost' IDENTIFIED BY 'choose-a-strong-password';
   GRANT ALL PRIVILEGES ON movie_library.* TO 'movies'@'localhost';
   ```

4. Create your settings file from the template and fill in real values:

   ```powershell
   Copy-Item .env.example .env
   ```

   Generate a signing secret for `JWT_SECRET` with:

   ```powershell
   py -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

   `.env` is listed in `.gitignore` and must never be committed.

5. Start the server:

   ```powershell
   uvicorn app.main:app --reload
   ```

   The tables are created automatically at startup. If `ADMIN_PASSWORD` is set, an
   admin account named `ADMIN_USERNAME` is created on first start.

Open http://127.0.0.1:8000/docs for the interactive API documentation.

## Configuration

All settings come from environment variables or the `.env` file. See `.env.example`.

| Variable | Purpose |
|---|---|
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | MariaDB connection |
| `JWT_SECRET` | Secret used to sign tokens (required) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime (default 30) |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | Admin account created at startup (skipped if the password is empty) |
| `OMDB_API_KEY` | Key for rating lookups. Without it, movies are marked `FAILED` |

Restart the server after changing `.env`, because settings are cached at startup.

## Using the API

1. In `/docs`, click **Authorize** and log in as the admin, or call `POST /auth/login`.
2. Create a movie with `POST /movies`. The response comes back at once with
   `"rating": null` and `"enrichment_status": "PENDING"`.
3. A moment later `GET /movies/{id}` shows the rating and `"COMPLETED"`.

| Method and path | Role | Description |
|---|---|---|
| `POST /auth/register` | public | Create an account (always role `USER`) |
| `POST /auth/login` | public | Exchange username and password for a token |
| `GET /auth/me` | any user | Show the logged-in user |
| `POST /movies` | `ADMIN` | Create a movie, then fetch its rating in the background |
| `GET /movies` | any user | List movies. Query: `title`, `sort_by`, `order`, `limit`, `offset` |
| `GET /movies/{id}` | any user | Get one movie |
| `PATCH /movies/{id}` | `ADMIN` | Update a movie (at least one field) |
| `DELETE /movies/{id}` | `ADMIN` | Delete a movie |
| `GET /health`, `GET /health/db` | public | Liveness and database check |

`enrichment_status` is one of `PENDING`, `COMPLETED`, `NOT_FOUND` (OMDb has no such
movie) or `FAILED` (OMDb unreachable or returned an error).

### Error format

Every error uses the same shape:

```json
{"error": {"code": "not_found", "message": "Movie 99 not found", "details": null}}
```

Status codes: `401` not logged in or bad token, `403` logged in without permission,
`404` not found, `409` duplicate username, `422` invalid input,
`503` database unavailable.

## Tests

```powershell
pytest
```

Most tests use fake repositories, so they need no database and never call OMDb.
Tests in `tests/test_database.py` check the SQL against a real MariaDB. They need an
empty database named `movie_library_test`, and they skip themselves if it is missing:

```sql
CREATE DATABASE movie_library_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT ALL PRIVILEGES ON movie_library_test.* TO 'movies'@'localhost';
```

## Project structure

```
app/
  main.py            application, startup, health checks
  config.py          settings from environment
  database.py        connections and schema creation
  security.py        password hashing and JWT
  dependencies.py    current user and role checks
  schemas.py         request and response models, validation
  errors.py          consistent error responses
  routers/           auth.py, movies.py (HTTP layer)
  repositories/      movies.py, users.py (all SQL lives here)
  services/          omdb.py (API client), enrichment.py (background job)
sql/schema.sql       table definitions
tests/               automated tests
```

See the technical document for design decisions and trade-offs.
