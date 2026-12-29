"""Sends an email that explains why a build failed.

Run this file to send yourself a test email.
"""
import os
import smtplib
import ssl
import sys
from email.message import EmailMessage

from analyze import Result
from jenkins_api import load_env


def is_configured():
    return bool(os.environ.get("EMAIL_USER") and os.environ.get("EMAIL_PASSWORD"))


def build_message(job, number, result):
    jenkins = os.environ.get("JENKINS_PUBLIC_URL") or "http://localhost:8082"
    stage = result.stage or "before the first stage"

    message = EmailMessage()
    message["Subject"] = f"[BuildGuard] {job} #{number} failed: {result.category}"
    message["From"] = os.environ["EMAIL_USER"]
    message["To"] = os.environ.get("EMAIL_TO") or os.environ["EMAIL_USER"]
    message.set_content("\n".join([
        f"Job:           {job}, build {number}",
        f"Failed stage:  {stage}",
        f"Cause:         {result.category}",
        "",
        "Evidence:",
        *[f"  - {line}" for line in result.evidence],
        "",
        f"Suggested fix: {result.suggestion}",
        "",
        f"Full log: {jenkins}/job/{job}/{number}/console",
    ]))
    return message


def send(job, number, result):
    message = build_message(job, number, result)
    host = os.environ.get("SMTP_HOST") or "smtp.gmail.com"
    port = int(os.environ.get("SMTP_PORT") or 587)
    password = os.environ["EMAIL_PASSWORD"].replace(" ", "")  # Google shows it with spaces

    with smtplib.SMTP(host, port, timeout=30) as server:
        # Encrypt the connection before the password is sent.
        server.starttls(context=ssl.create_default_context())
        server.login(os.environ["EMAIL_USER"], password)
        server.send_message(message)


def main():
    load_env()
    if not is_configured():
        sys.exit("Set EMAIL_USER and EMAIL_PASSWORD in the .env file first.")
    example = Result(True, "Test", "test", "Nothing to fix. This is only a test email.",
                     ["This is an example of an evidence line"])
    try:
        send("buildguard", 0, example)
    except smtplib.SMTPAuthenticationError:
        sys.exit("Gmail refused the login. Use an App Password, not your normal password.")
    except (OSError, smtplib.SMTPException) as error:
        sys.exit(f"Could not send the email: {error}")
    print("Test email sent. Check your inbox, and the spam folder too.")


if __name__ == "__main__":
    main()
