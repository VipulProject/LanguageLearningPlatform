# Lumen

Lumen is a language learning studio. You study Spanish or French on your own computer: listen to a lesson, practice the phrases you heard, and check your progress.

## What this project is

Lumen is the Language Learning Platform. A learner creates an account, enrolls in Spanish or French, and works through courses. Each course is a level — Novice, Intermediate, or Expert — made of chapters and lessons.

A lesson has spoken phrases, on-screen spelling, and captions. Practice questions sit next to those phrases. The studio keeps a record of attempts and of lessons you mark complete.

This repository covers accounts, the course catalog, lesson media, practice, progress, a final assessment for each course, and a separate IELTS/TOEFL prep desk. Assessment and prep answers go through a preview model until you add an OpenAI key. Tutor chat stays off.

## Objective

The aim is a local studio where someone can learn everyday phrases, practice them, and see how far they have come.

Novice is the open starting level. Intermediate opens after a passed Novice assessment, and Expert opens after a passed Intermediate assessment. A pass is an overall rating of at least 3 stars.

Lesson audio is generated on the machine from original scripts, so the demo does not depend on downloaded recordings.

## Requirements

### Functional

- A visitor can register as a student, sign in, and sign out. Registration creates a student account.
- A learner can browse Spanish and French and enroll in a language.
- Each language has Novice, Intermediate, and Expert courses, with chapters and lessons.
- Novice is visible after enrollment. Intermediate and Expert stay hidden until a passed assessment for the previous level exists. This release does not create that pass.
- A learner can open a lesson, play the audio, and jump to a single phrase by its start and end time. The phrase spelling stays on screen, with captions.
- When FFmpeg is available, the Spanish “Introducing yourself” lesson and the French “Saying your name” lesson are also stored as video. Otherwise those lessons stay audio.
- Practice is multiple choice or a short written answer. The server scores the attempt. Wrong answers remain in the history. The expected answer is returned only after the learner submits.
- A learner can mark a lesson complete and open a progress view with lessons completed and practice accuracy.
- An administrator can open read-only lists of users, courses, and lessons, and can upload IELTS or TOEFL passages from Exam prep. The admin account is created on your machine when you seed the catalog.
- A learner can open the final assessment for a course after every lesson is complete and the latest answer on each practice question is at least 70% correct. The studio shows a short loading sequence, then the questions, then star ratings and notes. Three stars overall opens the next level. A score under 3 stars starts mandatory review: the retake stays closed until a new practice sitting on that course reaches 70%. Assessment history stays on the student's record.
- Exam prep is a separate sidebar item. IELTS and TOEFL each have one English library. Students choose the exam and can ask about approved passages. Those answers stay inside the uploaded text.

### Non-functional

- The API and the studio run on this computer only, on `127.0.0.1`. The API uses port 5000. The studio uses port 3000. No administrator rights, Docker, or cloud service are required.
- The studio calls an outside language model only when `LLM_PROVIDER=openai` and a key is present in `backend\.env`. The default preview answers stay on this computer.
- The studio is a browser app and stays usable on a wide screen, a tablet, and a phone.
- The API speaks JSON. Passwords are stored as hashes. A session is a signed token that expires after 8 hours and carries only the user id. The role is read from the database on each request.
- The browser may call only the local studio origins. Responses set basic browser security headers, and API responses are not cached.
- Secrets stay in a local settings file that is not part of the repository. The database is a local SQLite file, also left out of the repository.
- Audit fields are written on the server. Ordinary business rows are soft-deleted. Practice attempts, progress, and assessment rows are kept.
- Seeding replaces the local database and rebuilds lesson media. Stop the API before you seed again.

## Prerequisites

### Software

- Windows 11
- Git
- Python 3.13, available as `py`
- Node.js 24 and npm
- Windows PowerShell
- A current web browser

No code editor or IDE is required to run Lumen. PowerShell is the window you use for setup and for both servers. Use the browser to open the studio.

FFmpeg is optional. Put `ffmpeg` on your PATH when you want the Spanish “Introducing yourself” lesson and the French “Saying your name” lesson saved as video.

### DLLs

Lesson audio uses the Windows speech assembly `System.Speech.dll`. It ships with Windows and the .NET Framework. PowerShell loads it while seeding. A desktop speech voice such as Microsoft Zira Desktop is used when that voice is installed. Windows still speaks with its default voice when that one is missing.

FFmpeg, if you install it, brings its own native libraries next to `ffmpeg.exe` (commonly `avcodec`, `avformat`, `avutil`, `swresample`, and `swscale`). Those files are only needed for the optional video lesson.

The Python and Node packages below install with their own wheels. You do not copy extra DLLs by hand for Flask, SQLAlchemy, or the React studio.

### Libraries

Install the Python libraries from `backend/requirements.txt`:

- Flask
- Flask-RESTful
- Flask-CORS
- SQLAlchemy
- PyJWT
- Werkzeug
- python-dotenv
- openai (used only when `LLM_PROVIDER=openai`)

Install the studio libraries from `frontend/package.json`:

- React and React DOM
- React Router
- Axios
- Vite and the Vite React plugin (development and build)

## Where to clone

The public repository is:

https://github.com/VipulProject/LanguageLearningPlatform

Clone it with Git from PowerShell:

```powershell
git clone https://github.com/VipulProject/LanguageLearningPlatform.git
cd LanguageLearningPlatform
```

That checkout is the `main` branch, which is the current app.

## How to run

Use two Windows PowerShell windows. The first runs the API. The second runs the studio. Then open the studio in a browser. Visual Studio, another IDE, or an extra command host is not required.

From `backend` in PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

Open `backend\.env` in any text editor and replace every placeholder with your own local values before you continue. Use two different secrets, each at least 32 characters. Choose your own admin password of 8 to 128 characters that includes a letter and a number. Leave `LLM_PROVIDER=mock` and leave the language-model key as a placeholder until you want live answers. Do not commit `backend\.env`.

You can make the two secrets with:

```powershell
py -3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

From `frontend` in PowerShell:

```powershell
npm install
copy .env.example .env
```

The frontend example already points the studio at the local API. Keep that file local as well.

A fresh clone has no database and no lesson audio or video. From `backend`, seed before you start the API. That command uses Windows speech for every lesson. When FFmpeg is on your PATH, the same seed also saves the Spanish “Introducing yourself” lesson and the French “Saying your name” lesson as mp4. Without FFmpeg, those two lessons stay audio.

Stop the API if it is already running. Seeding replaces the local database and the lesson media. From `backend`:

```powershell
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe run.py
```

Leave that window open. The API listens at http://127.0.0.1:5000.

In a second PowerShell window, from `frontend`:

```powershell
npm run dev
```

Leave that window open. In the browser, open http://127.0.0.1:3000.

Register a student in the studio for the learning path. Sign in with the admin values you stored in `backend\.env` when you want the admin lists or to upload exam-prep passages. The seed command prints the admin address you configured. It does not print the password.

## Language model

Assessment questions, assessment scoring notes, and exam-prep answers all go through one language-model interface. Embeddings go through a second interface. Routes and the studio never call a provider themselves.

`LLM_PROVIDER=mock` is the default. It returns structured JSON on this computer, so the assessment and exam-prep screens work with no API key. Vectors for uploaded passages are stored in a local index next to the database. That file is not part of the repository.

To use OpenAI later:

1. From `backend`, install the Python libraries, including the OpenAI SDK listed in `requirements.txt`.
2. In `backend\.env`, set `LLM_PROVIDER=openai`.
3. Set `LLM_MODEL` to the chat model you want, such as `gpt-4o-mini`.
4. Set `EMBEDDING_MODEL` to the embedding model you want, such as `text-embedding-3-small`. Use that same model for uploads and for questions.
5. Set `OPENAI_API_KEY` to your key from [platform.openai.com](https://platform.openai.com). The account needs billing enabled.
6. Leave `LLM_BASE_URL` empty to use the official API. Set it only if you point the SDK at another base URL.
7. Restart the API. Passages uploaded under the preview embeddings should be uploaded again so their vectors match the new model.

The key stays in `backend\.env`. It is not sent to the browser. Invalid JSON is retried up to three times, and the backend waits at most 30 seconds. If a live language-model call fails, the studio falls back to the preview model so the assessment can still finish. If a language-model call still fails, the studio shows a short retry message and does not save a partial assessment. Star ratings are calculated in the studio from the question scores. A score of at least 3 stars sets the pass that opens the next level.
