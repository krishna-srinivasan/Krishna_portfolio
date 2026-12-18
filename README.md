# Krishna S: Portfolio with working contact form

Visitors fill the form -> saved in SQLite (`contact.db`) -> emailed to your Gmail.

## 1. Get a Gmail App Password (needed to send email)
1. Turn on 2-Step Verification: myaccount.google.com/security
2. Open myaccount.google.com/apppasswords, create one named "portfolio", copy the 16 characters.

## 2. Run locally
```
pip install -r requirements.txt
cp .env.example .env        # then edit .env and paste the app password
uvicorn app:app --reload
```
Open http://localhost:8000 and send a test message.

## 3. View saved messages
```
curl -H "X-Admin-Token: YOUR_ADMIN_TOKEN" http://localhost:8000/api/messages
```
Or open `contact.db` with "DB Browser for SQLite".

## 4. Deploy (free tiers: Render, Railway, PythonAnywhere)
- Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Add the four values from `.env` as environment variables (never commit `.env`).
- Free plans may reset the disk on restart, which would erase `contact.db`. Emails still arrive. For permanent storage use a persistent disk or a paid plan.
