import os, smtplib
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()
user = os.getenv("GMAIL_USER", "")
pw = os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "")
to = os.getenv("OWNER_EMAIL", user)
print("GMAIL_USER set:", bool(user))
print("GMAIL_APP_PASSWORD set:", bool(pw), "| length:", len(pw))
if not (user and pw):
    raise SystemExit("Fill in .env first. It must be named .env and sit next to this file.")

m = EmailMessage()
m["Subject"] = "Portfolio test email"
m["From"] = user
m["To"] = to
m.set_content("If you can read this, Gmail sending works.")
try:
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as s:
        s.login(user, pw)
        s.send_message(m)
    print("SUCCESS: test email sent to", to)
except Exception as e:
    print("FAILED:", repr(e))