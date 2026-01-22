import smtplib
from email.mime.text import MIMEText
import os

def send_email(to_email, subject, body):
    try:
        msg = MIMEText(body)
        msg["From"] = os.getenv("EMAIL_USER")
        msg["To"] = to_email
        msg["Subject"] = subject

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(os.getenv("EMAIL_USER"), os.getenv("EMAIL_PASS"))
        server.send_message(msg)
        server.quit()
        return True
    except Exception:
        return False
