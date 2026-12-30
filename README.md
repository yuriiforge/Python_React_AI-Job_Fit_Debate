# Job Fit Debate

Should you apply for this job? Two AI agents from different providers argue about it, and a third one judges.

You give the app your CV and a job description. Then:

1. The **Advocate** (OpenAI GPT) argues that you should apply.
2. The **Skeptic** (DeepSeek) argues that you should not.
3. The **Judge** (Claude) checks the evidence on both sides and gives a recommendation, with the strongest arguments and tips for your CV.

The tool only advises. It never applies anywhere for you.

> **Status: in development.** You can upload a CV, which is stored without contact data, and paste a job description, which is split into sections. The debate itself is not built yet. See [PROJECT_BRIEF.md](PROJECT_BRIEF.md) for the design and milestones.

## Stack

| Part | Technology |
|---|---|
| API | Python, FastAPI, Pydantic |
| Database | Postgres, SQLAlchemy, Alembic |
| Web app | React, TypeScript, Vite, TanStack Query |
| Checks | pytest, ruff, mypy, oxlint |

## Quick start

You need [Docker](https://docs.docker.com/get-started/get-docker/) and [Node.js](https://nodejs.org/) 22.12 or newer. No API keys are needed.

1. Create your settings file:

   ```
   cp .env.example .env
   ```

2. Open `.env` and set `POSTGRES_PASSWORD` to any password made of letters and digits.

3. Start the database and the API:

   ```
   docker compose up -d --build --wait
   ```

4. Start the web app:

   ```
   cd frontend
   npm install
   npm run dev
   ```

Open http://localhost:5173. The page should say "API and database are running". You can now upload a CV and paste a job description. The API docs are at http://localhost:8000/api/docs.

To stop the containers, run `docker compose stop`. Your data is kept.

## Backend development

Running the API outside Docker reloads it when the code changes. You also need [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs the right Python version for you.

1. In `.env`, set `DATABASE_URL`, using the password you chose:

   ```
   DATABASE_URL=postgresql://jobfit:YOUR_PASSWORD@127.0.0.1:5433/jobfit
   ```

2. Stop the API container if it is running, because both use port 8000. Then start only the database:

   ```
   docker compose stop api
   docker compose up -d --wait db
   ```

3. Apply migrations and start the API:

   ```
   cd backend
   uv run alembic upgrade head
   uv run uvicorn app.main:create_app --factory --reload
   ```

To create a migration after changing the models:

```
uv run alembic revision --autogenerate -m "describe the change"
```

## Checks

The tests need no internet and no API keys. Tests that store data use a separate `jobfit_test` database, created next to the local one. If the database is not running, they are skipped, so start it first:

```
docker compose up -d --wait db
```

```
cd backend
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

```
cd frontend
npm run lint
npm run build
```

## Configuration

All settings are environment variables, read from `.env` and checked when the API starts. [.env.example](.env.example) describes each one.

By default, real models are used only when all three API keys are set. Otherwise all of them are mocked.

## Project structure

```
backend/
  app/          API code
  migrations/   database migrations
  tests/
frontend/
  src/          web app code
docker-compose.yml
```
