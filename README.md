# SaaS Portal Template

A tenant-based SaaS portal starter with a FastAPI backend, React frontend, local auth, role-based domain membership, media upload support, and Docker-based dev/prod workflows.

## Stack

- FastAPI, SQLAlchemy, Alembic, PostgreSQL, Redis
- React, Vite, TypeScript, Tailwind CSS
- Caddy for production routing
- Optional S3-backed media storage and ClamAV upload scanning

## Local Development

1. Create a `.env.dev` file from your deployment settings.
2. Start the stack:

```bash
docker compose -f docker-compose.dev.yml up --build
```

3. Run database migrations:

```bash
docker compose -f docker-compose.dev.yml exec backend python -m alembic upgrade head
```

4. Open the frontend at `http://localhost:5173`.

## Configuration

Common environment variables:

- `VITE_BRAND_NAME`: display name for the app.
- `VITE_APP_NAMESPACE`: browser storage namespace.
- `APP_NAME`: backend app/logging label.
- `APP_NAMESPACE`: backend app namespace.
- `PUBLIC_BASE_URL`: public absolute URL used in reset links and share previews.
- `JWT_SECRET_KEY`: required secret used to sign auth tokens.
- `POSTGRES_URL`: SQLAlchemy database URL.
- `S3_NAME`: media bucket name.
- `ALLOW_ORIGINS`: comma-separated CORS allow list.
- `APP_DATA_DIR`: local host data directory used by `docker-compose.dev.yml`.

## Migrations

Create a migration after changing SQLAlchemy models:

```bash
docker compose -f docker-compose.dev.yml exec backend python -m alembic revision --autogenerate -m "describe change"
docker compose -f docker-compose.dev.yml exec backend python -m alembic upgrade head
```

Keep migrations small and review generated files before applying them.
