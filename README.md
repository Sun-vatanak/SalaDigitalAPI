# SalaDigital API (FastAPI)

Backend for the SalaDigital iOS app: auth (phone + OTP), courses/lessons,
quiz by class/level/subject, homework upload, chat, notifications.

## Run on your Mac
```bash
cd SalaDigitalAPI
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Open http://localhost:8000/docs for API documentation.
iPhone on same Wi-Fi: use http://YOUR-MAC-IP:8000

## Database
Default SQLite (`saladigital.db`) for easy start.
PostgreSQL: `DATABASE_URL=postgresql://user:pass@localhost/saladigital uvicorn app.main:app`

## TODO for production
- Real SMS OTP provider (dev mode returns code in /register response)
- Set JWT_SECRET env var
- Firebase push notifications
- Admin panel (SQLAdmin)
