# Free demo deployment

This deploys the Django API and SQLite database to PythonAnywhere and the Vite
frontend to Vercel. Use PythonAnywhere's **innit** system image and Python 3.13
(Django 6.1 requires Python 3.12 or newer). Keep `.env`, API keys, and generated
secrets out of Git.

## 1. Deploy Django to PythonAnywhere

1. Push this project to GitHub. Create a PythonAnywhere account using the
   **innit** system image (or change to it under **Account → System image**).
   In **Web**, add a **Manual configuration** app using Python 3.13.
2. Open a PythonAnywhere Bash console and replace the GitHub placeholders:

   ```bash
   git clone https://github.com/YOUR-USER/YOUR-REPOSITORY.git
   cd YOUR-REPOSITORY
   mkvirtualenv --python=/usr/bin/python3.13 bearilly-env
   pip install -r requirements.txt
   ```

3. Generate a secret, then create the server's private environment file:

   ```bash
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   cp .env.example .env
   nano .env
   ```

   Set `SECRET_KEY` to the generated value, `DEBUG=False`,
   `ALLOWED_HOSTS=YOUR-USERNAME.pythonanywhere.com`,
   `CORS_ALLOWED_ORIGINS=https://YOUR-PROJECT.vercel.app`, and
   `FRONTEND_URL=https://YOUR-PROJECT.vercel.app`. `GEMINI_API_KEY` is optional;
   leave it empty to use the fallback evaluator.
   The default email backend writes password-reset links to the server console.
   To deliver reset emails, configure the existing `EMAIL_*` settings with an
   SMTP provider.
4. In **Web → Virtualenv**, enter
   `/home/YOUR-USERNAME/.virtualenvs/bearilly-env`. Set **Source code** and
   **Working directory** to `/home/YOUR-USERNAME/YOUR-REPOSITORY`.
5. In **Web → WSGI configuration file**, replace its contents with the
   following, substituting your username and repository directory:

   ```python
   import os
   import sys

   project_path = "/home/YOUR-USERNAME/YOUR-REPOSITORY"
   if project_path not in sys.path:
       sys.path.insert(0, project_path)
   os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```

6. In the Bash console, run the database migrations, load demo accounts, and
   collect Django admin static files:

   ```bash
   python manage.py migrate
   python manage.py seed_demo_data --allow-non-debug
   python manage.py collectstatic --noinput
   ```

   Return to **Web** and click **Reload**. WhiteNoise serves the collected
   static files; no separate static-file mapping is needed.

## 2. Deploy the frontend to Vercel

1. Import the same GitHub repository into Vercel. Set **Root Directory** to
   `frontend`; use `npm ci` as the install command, `npm run build` as the
   build command, and `dist` as the output directory.
2. In **Project → Settings → Environment Variables**, add
   `VITE_API_URL=https://YOUR-USERNAME.pythonanywhere.com/api/v1` for the
   Production environment. This URL is public frontend configuration, not a
   secret. Deploy or redeploy the project.
3. Copy the deployed Vercel origin (for example
   `https://YOUR-PROJECT.vercel.app`) into `CORS_ALLOWED_ORIGINS` and
   `FRONTEND_URL` in the PythonAnywhere `.env`, then click **Reload** in
   PythonAnywhere's **Web** tab.

Open the Vercel URL and test registration/login; the API is at the
PythonAnywhere `/api/v1/` URL and Django admin is at `/admin/`. The Vercel rewrite
also serves the React password-reset route on direct navigation.

To update later, pull the new code on PythonAnywhere, activate the virtualenv,
run `pip install -r requirements.txt`, `python manage.py migrate`, and
`python manage.py collectstatic --noinput`, then reload the web app. Redeploy
the frontend from Vercel after frontend changes.

References: [PythonAnywhere supported Python
versions](https://help.pythonanywhere.com/pages/PythonVersions/),
[WhiteNoise Django setup](https://whitenoise.readthedocs.io/en/latest/django.html),
[Vercel Vite deployments](https://vercel.com/docs/frameworks/frontend/vite),
and [Vercel rewrites](https://vercel.com/docs/rewrites).
