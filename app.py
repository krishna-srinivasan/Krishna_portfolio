"""Portfolio backend: saves contact messages to SQLite and emails them to the owner."""
import json
import urllib.request

import html
import os
import smtplib
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from email.message import EmailMessage

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field

load_dotenv()  # reads the .env file
DB_PATH = os.getenv("DB_PATH", "contact.db")
GMAIL_USER = os.getenv("GMAIL_USER", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")
OWNER_EMAIL = os.getenv("OWNER_EMAIL", "skrishna25122004@gmail.com")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")

app = FastAPI(title="Portfolio API")


def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


# Create the table on startup
with closing(db()) as con, con:
    con.execute(
        """CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL,
            email_sent INTEGER NOT NULL DEFAULT 0)"""
    )


class Contact(BaseModel):
    model_config = {"str_strip_whitespace": True}
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    subject: str = Field(min_length=3, max_length=150)
    message: str = Field(min_length=10, max_length=5000)
    hp_check: str = ""  # honeypot field: real visitors leave it empty

hits: dict[str, list[float]] = {}


def too_many(ip: str) -> bool:
    """Allow at most 5 messages per IP per hour."""
    now = time.time()
    recent = [t for t in hits.get(ip, []) if now - t < 3600] + [now]
    hits[ip] = recent
    return len(recent) > 5


# def send_email(msg_id: int, c: Contact):
#     """Send a formatted notification to the owner's Gmail."""
#     if not (GMAIL_USER and GMAIL_APP_PASSWORD):
#         print("Gmail not configured: message saved to the database only.")
#         return
#     esc = html.escape
#     m = EmailMessage()
#     m["Subject"] = "[Portfolio] " + c.subject.replace("\n", " ")
#     m["From"] = GMAIL_USER
#     m["To"] = OWNER_EMAIL
#     m["Reply-To"] = c.email  # pressing Reply goes straight to the visitor
#     m.set_content(
#         f"New portfolio message #{msg_id}\n\n"
#         f"Name:    {c.name}\nEmail:   {c.email}\nSubject: {c.subject}\n\n"
#         f"Message:\n{c.message}\n"
#     )
#     m.add_alternative(
#         f"""<div style="font-family:Arial,sans-serif;max-width:560px">
#         <h2 style="color:#4f46e5">New portfolio message #{msg_id}</h2>
#         <table cellpadding="6">
#           <tr><td><b>Name</b></td><td>{esc(c.name)}</td></tr>
#           <tr><td><b>Email</b></td><td><a href="mailto:{esc(c.email)}">{esc(c.email)}</a></td></tr>
#           <tr><td><b>Subject</b></td><td>{esc(c.subject)}</td></tr>
#         </table>
#         <p style="white-space:pre-wrap;border-left:3px solid #7c8cff;padding-left:12px">{esc(c.message)}</p>
#         </div>""",
#         subtype="html",
#     )
#     try:
#         with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as s:
#             s.login(GMAIL_USER, GMAIL_APP_PASSWORD)
#             s.send_message(m)
#         with closing(db()) as con, con:
#             con.execute("UPDATE messages SET email_sent = 1 WHERE id = ?", (msg_id,))
#     except Exception as e:  # the message is already saved, so just log it
#         print("Email failed:", e)

def send_email(msg_id: int, c: Contact):
    """Send a formatted notification to the owner (Resend API, or Gmail SMTP as a fallback)."""
    if not (RESEND_API_KEY or (GMAIL_USER and GMAIL_APP_PASSWORD)):
        print("Email not configured: message saved to the database only.")
        return
    esc = html.escape
    subject = "[Portfolio] " + c.subject.replace("\n", " ")
    text_body = (
        f"New portfolio message #{msg_id}\n\n"
        f"Name:    {c.name}\nEmail:   {c.email}\nSubject: {c.subject}\n\n"
        f"Message:\n{c.message}\n"
    )
    html_body = f"""<div style="font-family:Arial,sans-serif;max-width:560px">
        <h2 style="color:#4f46e5">New portfolio message #{msg_id}</h2>
        <table cellpadding="6">
          <tr><td><b>Name</b></td><td>{esc(c.name)}</td></tr>
          <tr><td><b>Email</b></td><td><a href="mailto:{esc(c.email)}">{esc(c.email)}</a></td></tr>
          <tr><td><b>Subject</b></td><td>{esc(c.subject)}</td></tr>
        </table>
        <p style="white-space:pre-wrap;border-left:3px solid #7c8cff;padding-left:12px">{esc(c.message)}</p>
        </div>"""
    try:
        if RESEND_API_KEY:
            # HTTPS (port 443) works on Render's free plan; SMTP does not
            payload = json.dumps({
                "from": "Portfolio <onboarding@resend.dev>",
                "to": [OWNER_EMAIL],
                "reply_to": c.email,
                "subject": subject,
                "text": text_body,
                "html": html_body,
            }).encode()
            req = urllib.request.Request(
                "https://api.resend.com/emails",
                data=payload,
                headers={
                    "Authorization": f"Bearer {RESEND_API_KEY}",
                    "Content-Type": "application/json",
                    "User-Agent": "portfolio-app/1.0",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                resp.read()
        else:
            m = EmailMessage()
            m["Subject"] = subject
            m["From"] = GMAIL_USER
            m["To"] = OWNER_EMAIL
            m["Reply-To"] = c.email
            m.set_content(text_body)
            m.add_alternative(html_body, subtype="html")
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as s:
                s.login(GMAIL_USER, GMAIL_APP_PASSWORD)
                s.send_message(m)
        with closing(db()) as con, con:
            con.execute("UPDATE messages SET email_sent = 1 WHERE id = ?", (msg_id,))
    except Exception as e:  # the message is already saved, so just log it
        print("Email failed:", e)



@app.post("/api/contact")
def contact(c: Contact, bg: BackgroundTasks, request: Request):
    if c.hp_check:  # bot filled the honeypot: pretend success, store nothing
        print("Honeypot triggered: message ignored as spam.")
        return {"ok": True}
    ip = request.client.host if request.client else "unknown"
    if too_many(ip):
        raise HTTPException(429, "Too many messages. Try again later.")
    with closing(db()) as con, con:
        cur = con.execute(
            "INSERT INTO messages (name, email, subject, message, created_at) VALUES (?,?,?,?,?)",
            (c.name, c.email, c.subject, c.message,
             datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )
        msg_id = cur.lastrowid
    bg.add_task(send_email, msg_id, c)  # email is sent after the response
    return {"ok": True, "id": msg_id}


@app.get("/api/messages")
def list_messages(x_admin_token: str = Header(default="")):
    """Owner-only: view saved messages. Send header X-Admin-Token."""
    if not ADMIN_TOKEN or x_admin_token != ADMIN_TOKEN:
        raise HTTPException(401, "Unauthorized")
    with closing(db()) as con:
        return [dict(r) for r in con.execute("SELECT * FROM messages ORDER BY id DESC")]


# Serve the website itself (must be last)
app.mount("/", StaticFiles(directory="static", html=True), name="site")
