import sqlite3
con = sqlite3.connect("contact.db")
for row in con.execute("SELECT id, created_at, name, email, subject, email_sent FROM messages ORDER BY id DESC"):
    print(row)