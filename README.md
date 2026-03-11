# AgentCRM (Agents + Regions + Orders + Payments)

This is a starter Django/DRF project for your **regional agents** workflow:
- Roles: General Director, Head Manager, Analyst, Agent
- Agent data isolation (agents only see their own leads/customers/orders/surveys)
- Manager can see only their assigned agents
- Analyst/GD can see everything
- Competitor surveys + regional price policies
- Orders, status history, payments, debts, collateral
- Monthly plans and dashboard KPI endpoint

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate  # (Windows: .venv\Scripts\activate)

pip install -r requirements.txt
cp .env.example .env

python manage.py migrate
python manage.py seed_roles
python manage.py createsuperuser
python manage.py runserver
```

## Auth (JWT)
- Obtain token: `POST /api/auth/token/` with `{ "email": "...", "password": "..." }`
- Refresh: `POST /api/auth/refresh/`

## API
Browse endpoints under `/api/`.

## Notes
- File uploads go to `MEDIA_ROOT` (`/media/`) in DEBUG.
- For production: set `DJANGO_SECRET_KEY`, disable DEBUG, set `DJANGO_ALLOWED_HOSTS`, configure Postgres.
"# agents" 
