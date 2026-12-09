# GramSetu demo guide

## Start locally

1. Create a virtual environment and install `requirements.txt`.
2. Copy `.env.example` to `.env`. Keep `FLASK_SECRET_KEY` unique outside local demos. To enable optional Gemini answers, set `GEMINI_API_KEY` and `GEMINI_MODEL`; the student assistant and assessment analyzer work in offline mode without them.
3. Run `venv/bin/python app.py` from the project folder and open the local Flask address.

The application initializes its SQLite schema additively. Existing database records are preserved; make a copy of `societal_mentoring.db` before a demo if you want to preserve a pristine snapshot.

## Local demo accounts

Demo logins are opt-in. In your ignored local `.env`, set `GRAMSETU_DEMO_MODE=1` plus private values for `GRAMSETU_DEMO_STUDENT_PASSWORD`, `GRAMSETU_DEMO_MENTOR_PASSWORD`, and `GRAMSETU_ADMIN_BOOTSTRAP_PASSWORD` before initializing a fresh database. The sign-in page offers one-click fills only when demo mode and all three passwords are configured. Never enable demo mode on a public deployment.

## Suggested walkthrough

1. Open the landing page and explore the student, mentor, and admin workspaces.
2. Register a student account, complete or skip onboarding, then explore the Skill Academy, assistant, access simulator, challenges, and career assessment.
3. As a student, try one quiz, save a pathway, ask a mentor a question, and download the offline action packet.
4. Sign in as the assigned mentor to review priority students and reply to a question.
5. Submit a mentor application in a separate private window, then sign in as admin and approve it. The applicant can sign in after approval.

Pathway suggestions and access estimates are prototype guidance based partly on synthetic training data. They are not validated career predictions, employment guarantees, or eligibility decisions. Confirm course fees, requirements, and availability directly with providers.
