# Lumen — Language Learning Platform

Local studio for the V8 MVP. This repository currently contains **Phase 1 only**: foundation, authentication, the learning catalog, lesson media, practice, and progress.

Phase 1 stops at a working demo. Assessment, OpenAI, RAG, mandatory review, and the hardening test suite are later phases and are not implemented here.

## Phase 1 demo

Register or sign in, enroll in Spanish or French, open **Novice**, study a lesson with generated audio or video, answer the practice questions (including clip offsets), mark the lesson complete, and review progress. Intermediate and Expert stay locked until a passed assessment exists. No assessments are created in this phase, so those levels stay locked on purpose.

## What you need

- Windows 11
- Python 3.13 via the `py` launcher
- Node.js 24 and npm
- Git

The app binds to `127.0.0.1` only. Backend default is port **5000**. Frontend default is port **3000**. No administrator rights, Docker, or cloud services are required. Phase 1 does not call OpenAI.

Lesson audio is generated on your machine with the Windows speech voice, so the demo does not download copyrighted media. The on-screen phrase shows the correct spelling. If FFmpeg is on PATH, the “Introducing yourself” lesson is also saved as an MP4. Without FFmpeg, that lesson is audio.

## First-time setup

From `backend`:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

Edit `backend\.env` and replace every placeholder:

- `SECRET_KEY` and `JWT_SECRET_KEY` must be different and at least 32 characters.
- `SEED_ADMIN_PASSWORD` must be 8–128 characters and include a letter and a number.

You can make the two secrets with:

```powershell
py -3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

From `frontend`:

```powershell
npm install
copy .env.example .env
```

`frontend\.env` only holds the API URL:

```text
VITE_API_BASE_URL=http://127.0.0.1:5000
```

## Seed, then run

Stop the backend before seeding again. The seed **replaces** the local SQLite file and regenerates lesson media.

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe run.py
```

In a second terminal:

```powershell
cd frontend
npm run dev
```

Open [http://127.0.0.1:3000](http://127.0.0.1:3000). The API is [http://127.0.0.1:5000](http://127.0.0.1:5000).

The admin desk uses `SEED_ADMIN_EMAIL` (default `admin@lumen.local`) and the password you set in `backend\.env`. The seed script does not print that password. Register a separate student from the UI for the learning demo. Registration always creates a Student. It ignores any role sent in the request.

## Demo path

1. Register a student and land in the studio.
2. Open Courses → Spanish or French → Enroll.
3. Confirm Novice is open and Intermediate / Expert are locked.
4. Open **First Conversations**.
5. Open **Hello and goodbye**. Play the lesson, then play one phrase clip and confirm it starts and stops on that offset.
6. Answer the three practice questions. Wrong answers stay in the attempt history. The answer key is returned only after you submit.
7. Mark the lesson complete.
8. Open Progress and confirm the lesson count and practice accuracy.
9. Sign out, sign in as the admin, and open Admin for the read-only lists.

## Security baseline

- Secrets live in `backend\.env`. That file is gitignored. Commit `.env.example` only.
- Passwords are hashed with Werkzeug. Sessions are HS256 JWTs that expire after 8 hours and carry only the user id.
- Roles are loaded from the database on each request.
- Audit columns (`Created`, `CreatedBy`, `Updated`, `UpdatedBy`, `Deleted`, `DeletedBy`) are written on the server. Clients cannot set them.
- Business rows are soft-deleted. Practice attempts, progress, and assessments are not cascade-deleted.
- CORS allows only the localhost origins in `CORS_ORIGINS`.
- The API and media server bind to `127.0.0.1`.
- Expected practice answers are not included on the question list. The server scores the attempt.
- There is no automatic git push.

## OpenAI key (Phase 2)

Phase 1 does not read or send `OPENAI_API_KEY`. Keep the placeholder in `.env` until the assessment phase.

When that phase starts:

1. Create a key at [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys).
2. Enable billing and have credits available. No special plan tier is required.
3. Put the key only in `backend\.env` as `OPENAI_API_KEY=...`.
4. Do not put the key in frontend code, logs, or git.

Planned models, not used yet: `gpt-4o-mini` or `gpt-4o` for assessment JSON, and `text-embedding-3-small` for RAG embeddings.

## Layout

```text
backend/app
  models/        GUID audit base and the full V8 table set
  repositories/  data access
  services/      enrollment, level visibility, practice scoring, media rules
  routes/        HTTP only
  seed/          catalog, generated media, reset
frontend/src     React studio (JavaScript, React Router, Axios)
```

Inactive tables are created and have no routes: Assessments, RAG documents, tutor profiles, and conversations.

Level visibility: the current level is the highest course level with `PassedForNextLevel`. That pass reveals the next level. With no pass, only Novice is visible.

## Git

The repo is local. Do not commit `.env`, the SQLite file, `node_modules`, or generated files under `backend/static/media/`. Nothing in the app pushes to a remote.
