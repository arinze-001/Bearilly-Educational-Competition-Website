# Bearilly local development

The backend uses Django and SQLite (`db.sqlite3`); the frontend is a separate
Vite application. Open the frontend at `http://127.0.0.1:5173/`; the Django
root (`http://127.0.0.1:8000/`) hosts the API and is not the website homepage.

## Backend

From the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Set `SECRET_KEY` to a private random value of at least 32 characters and
`DEBUG=True` in your local `.env` file or environment, then initialize the
local database and demo accounts. You can copy `.env.example` to `.env` as a
starting point, replacing its placeholder secret first:

```bash
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

If `DEBUG` is disabled for local development, explicitly allow seeding:

```bash
python manage.py seed_demo_data --allow-non-debug
```

The seed command creates `demo-admin`, `demo-primary3`, and `demo-ss3`.
Demo accounts are created in the active authentication system, and student
accounts are marked email-verified for local sign-in. The command prints
randomly generated passwords when it creates those accounts; save them because
rerunning the command does not change or redisplay existing passwords. If you
seeded demo accounts with an older version of the command, rerun it once to
create login-enabled accounts with fresh passwords. The admin site is at
`http://127.0.0.1:8000/admin/`.

Gemini pitch evaluation is optional. The default model is
`gemini-3.5-flash-lite`; add `GEMINI_API_KEY` to your private `.env` to enable
Gemini. Without a key, submissions use a deterministic rule-based fallback.
`GEMINI_MODEL` can override the default; check its current pricing before
changing it. The default model's free tier has quotas and its terms may allow
submitted prompts to be used to improve Google's products. Before enabling
Gemini for real students, make sure your privacy notice and parent/guardian
consent cover this processing. Only the written pitch is sent to Google; the
video file or URL and account profile details are not sent. Do not include
personal information in the pitch.

The new custom user model requires a fresh SQLite database. If you have an
older database with the previous app migrations, back it up before replacing
`db.sqlite3`.

## Frontend

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

The frontend defaults to `/api/v1`; Vite proxies local API requests to
`http://127.0.0.1:8000`. Set `VITE_API_URL` (or `REACT_APP_API_URL`) when the
API is hosted separately. See [DEPLOYMENT.md](DEPLOYMENT.md) for deployment.

## Core API

All endpoints are under `http://127.0.0.1:8000/api/v1`.

- `POST /accounts/register/` requires `parent_consent: true`.
  Registration also requires the student's first and last name, favourite
  subject, date of birth, school, class, academic category, parent/guardian
  name, and parent/guardian phone. The selected class and academic category
  must match; parent email is optional.
- `POST /accounts/login/` returns access/refresh JWTs and a user object with
  the role. Password reset uses `POST /accounts/password-reset/` and
  `POST /accounts/password-reset/confirm/`; with the default local email
  backend, the reset link is printed in the backend terminal. The React app
  includes the recovery request and reset-link forms.
- Authenticated students and admins can update their own profile picture with
  `PATCH /accounts/profile/` using multipart form data. JPEG, PNG, and WEBP
  images up to 5 MB are accepted; `GET /accounts/profile/picture/` streams
  only the authenticated account's picture. Admin user-management endpoints
  cannot change another account's picture. Teacher accounts are not part of
  the active backend.
- `GET /examinations/` and `GET /examinations/{id}/` omit `correct_option`.
  Submit answers once to `POST /examinations/{id}/submit/` as
  `{"answers":[{"question_id":1,"selected_option":"A"}]}`. A score of 60% or
  more passes, advances a Stage 1 student to Stage 2, and makes Stage 1 prizes
  claimable. Repeated submissions return `409 Conflict`.
- `GET/POST /submissions/` returns only the authenticated student's videos.
  Uploads accept MP4, MOV, WebM, or M4V files up to 100 MB, or HTTPS URLs.
  Stage 2 students must include a written pitch summary. The server evaluates
  only that text and leaves the submission pending admin review. Locally stored
  files are served only through an authenticated ownership-checked endpoint;
  there is no public `/media/` route.
- `GET /notifications/` lists the authenticated student's alerts;
  `PATCH /notifications/{id}/` can mark an owned alert read. Stage advancement,
  prize unlocks, video evaluation/review, and product approval generate alerts.
- `GET /products/catalogue/` is public and lists only approved products.
  Authenticated students can support an approved product once with
  `POST /products/catalogue/{id}/support/`; the database enforces one support
  per student/product pair. Creating a product requires Stage 3.
  `GET/POST /products/orders/` lets students submit one no-payment purchase
  request per approved product and view its status. These requests are not
  sales or payment transactions. Admins review them at `/admin/product-orders/`.
- Grand-finale qualification is automatic after an admin qualifies a student's
  Stage 2 video for Stage 3 and at least one of that student's Stage 3 products
  is approved. The student's profile advances to Stage 4 and receives a
  notification.
- Admin CRUD endpoints are under `/admin/` (users, exams, questions, attempts,
  prizes, videos, products, product orders, and notifications). They require
  both Django `is_staff` and the `admin` role. Student access is denied with
  `403`. The React admin dashboard supports prize create/edit/delete.
  `GET /admin/winners/` lists the highest passing score for each exam; tied
  students are co-winners.

CORS defaults to local frontend origins on ports 3000 and 5173 (including
their `127.0.0.1` equivalents); override `CORS_ALLOWED_ORIGINS` for deployment.
The active React portal is connected to the student and admin APIs described
above. Stage 4 qualification is active, but the grand-finale event format and
schedule remain clearly marked as pending confirmation from the competition
team. See [frontend/UX_HANDOVER.md](frontend/UX_HANDOVER.md) for the UI handover.
