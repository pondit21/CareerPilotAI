# CareerPilot AI Backend

FastAPI backend for the V1 candidate and recruiter workflow.

## Run locally

1. Set `DATABASE_URL` in `.env` to a PostgreSQL connection URL for the `careerpilot` database.
2. Set a private `JWT_SECRET_KEY`. Recruiter registration also needs `CAREERPILOT_RECRUITER_INVITE_CODE`.
3. Install dependencies and apply migrations:

   ```powershell
   uv sync
   uv run alembic upgrade head
   uv run fastapi dev app/main.py
   ```

Open `http://127.0.0.1:8000/docs` for the API reference.

## V1 routes

- `POST /api/v1/auth/register` and `POST /api/v1/auth/login`
- `GET /api/v1/auth/me` and `PATCH /api/v1/users/me`
- `GET /api/v1/jobs`, `GET /api/v1/jobs/{id}`, recruiter `GET /api/v1/jobs/mine` and job create/update/close
- `GET /api/v1/jobs/{id}/match` for a skill-by-skill explanation
- `POST /api/v1/jobs/{id}/applications`, candidate application history, recruiter status updates
- `POST /api/v1/resumes`, `GET /api/v1/resumes/me`, and owned resume downloads

Resume files are stored under `uploads/` and are ignored by Git. V1 stores PDF/DOCX files and profile skills; resume text extraction and AI analysis are planned for V2.
