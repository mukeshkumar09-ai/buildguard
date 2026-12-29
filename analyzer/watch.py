"""Watches Jenkins and analyzes every failed build automatically.

It keeps running, and checks for new failures every 30 seconds.
"""
import json
import os
import smtplib
import sys
import time
import urllib.parse

import psycopg

import alert
import database
from analyze import analyze
from jenkins_api import get, get_build, load_env


def failed_builds(url, user, token, job):
    """Returns the numbers of the finished builds that failed, oldest first."""
    path = f"job/{urllib.parse.quote(job)}/api/json?tree=builds[number,result,building]"
    builds = json.loads(get(url, user, token, path))["builds"]
    return sorted(b["number"] for b in builds
                  if b["result"] == "FAILURE" and not b["building"])


def check_once(url, user, token, job):
    """Analyzes the failures that are not in the database yet."""
    done = database.saved_builds(job)
    for number in failed_builds(url, user, token, job):
        if number in done:
            continue
        number, started, log = get_build(url, user, token, job, number)
        result = analyze(log)
        if result.failed:  # False if Jenkins is still writing the end of the log
            database.save(job, number, started, result)
            print(f"Build {number} failed in {result.stage or 'setup'}: {result.category}")
            send_alert(job, number, result)


def send_alert(job, number, result):
    """An email problem must never stop the analyzer, so it is only reported."""
    if not alert.is_configured():
        return
    try:
        alert.send(job, number, result)
        print(f"Email sent for build {number}")
    except (OSError, smtplib.SMTPException) as error:
        print(f"Could not send the email for build {number}: {error}")


def main():
    load_env()
    url = os.environ.get("JENKINS_URL", "http://localhost:8082")
    user = os.environ.get("JENKINS_USER")
    token = os.environ.get("JENKINS_TOKEN")
    job = os.environ.get("JENKINS_JOB", "buildguard")
    if not user or not token:
        sys.exit("Set JENKINS_USER and JENKINS_TOKEN in the .env file first.")

    print(f"Watching the job '{job}' at {url}")
    while True:
        try:
            check_once(url, user, token, job)
        except (OSError, ValueError, psycopg.Error) as error:
            # Jenkins or the database may be restarting, so report it and try again.
            print(f"Check failed, will try again: {error}")
        time.sleep(30)


if __name__ == "__main__":
    main()
