# GramSetu

GramSetu is a Flask, SQLite and scikit-learn prototype for community career exploration and youth mentoring. Its pathway suggestions are exploratory and use synthetic training data; they are not validated aptitude scores or employment promises.

## Run locally (Ubuntu)

```bash
cd ~/societal_miniproject
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set FLASK_SECRET_KEY to a long random value before a shared deployment.
python app.py
```

Open `http://127.0.0.1:5000`. SQLite schema creation and additive migrations run on startup. Existing records are preserved. For a production deployment, use a WSGI server, set `FLASK_COOKIE_SECURE=1` behind HTTPS, set a private `FLASK_SECRET_KEY`, and keep debug mode disabled.

## Demo accounts

Demo accounts are opt-in and credentials are supplied through the ignored local `.env` file. Set `GRAMSETU_DEMO_MODE=1`, `GRAMSETU_DEMO_STUDENT_PASSWORD`, `GRAMSETU_DEMO_MENTOR_PASSWORD`, and `GRAMSETU_ADMIN_BOOTSTRAP_PASSWORD` before initializing a fresh local database. Never commit those values or enable demo accounts on a public deployment.

## Main flows

1. Register a student or use the student demo account.
2. Complete the scenario assessment and review the pathway and feasibility recommendations.
3. Mark roadmap tasks, download the offline packet, ask the assigned mentor a question, or explore a practical challenge.
4. Add reflections to the private portfolio and browse learning resources.
5. Sign in as a mentor to review assigned learners and respond to doubts, or as an admin to review matches and platform data.

The app includes login/session auth, role authorization, session-bound CSRF protection on form POSTs, profile photo validation and re-encoding, database backed notifications, support tickets, career challenges and a low-bandwidth offline packet.

## Assets and licenses

Photograph attribution and licence notes are in [IMAGE_CREDITS.md](IMAGE_CREDITS.md). Font files and the OFL texts are stored in `static/fonts/`. The application loads all visual assets locally and does not depend on external CSS or JavaScript CDNs.

## Verification

Run the smoke and workflow suite with:

```bash
source venv/bin/activate
python -m unittest discover -s tests -v
```

The test suite uses a temporary SQLite database. Avoid running the live demo with production data while changing `DB_PATH` or running database resets.
