"""Gets a build log from Jenkins through its REST API and analyzes it.

Usage:
    python analyzer/jenkins_api.py              (the last failed build)
    python analyzer/jenkins_api.py --build 2    (one particular build)
    python analyzer/jenkins_api.py --save       (also store it in PostgreSQL)

The Jenkins address, user and API token are read from the .env file.
"""
import argparse
import base64
import datetime
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

from analyze import analyze, print_result

ENV_FILE = pathlib.Path(__file__).parent.parent / ".env"


def load_env(path=ENV_FILE):
    """Reads NAME=value lines. Real environment variables win over the file."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            name, value = line.split("=", 1)
            os.environ.setdefault(name.strip(), value.strip())


def get(url, user, token, path):
    """Asks Jenkins for one page and returns its text."""
    login = base64.b64encode(f"{user}:{token}".encode()).decode()
    request = urllib.request.Request(f"{url.rstrip('/')}/{path}",
                                     headers={"Authorization": f"Basic {login}"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def get_build(url, user, token, job, build):
    """Returns the build's real number, its start time and its console log."""
    base = f"job/{urllib.parse.quote(job)}"
    info = json.loads(get(url, user, token, f"{base}/{build}/api/json?tree=number,timestamp"))
    started = datetime.datetime.fromtimestamp(info["timestamp"] / 1000, datetime.timezone.utc)
    log = get(url, user, token, f"{base}/{info['number']}/consoleText")
    return info["number"], started, log


def main():
    parser = argparse.ArgumentParser(description="Analyze a build straight from Jenkins.")
    parser.add_argument("--job", default="buildguard")
    parser.add_argument("--build", default="lastFailedBuild", help="build number")
    parser.add_argument("--save", action="store_true", help="store the result in PostgreSQL")
    args = parser.parse_args()

    load_env()
    url = os.environ.get("JENKINS_URL", "http://localhost:8082")
    user = os.environ.get("JENKINS_USER")
    token = os.environ.get("JENKINS_TOKEN")
    if not user or not token:
        sys.exit("Set JENKINS_USER and JENKINS_TOKEN in the .env file first.")

    try:
        number, started, log = get_build(url, user, token, args.job, args.build)
    except urllib.error.HTTPError as error:
        reasons = {
            401: "Jenkins refused the login. Check JENKINS_USER and JENKINS_TOKEN.",
            403: "This user is not allowed to read the job.",
            404: "Job or build not found.",
        }
        sys.exit(reasons.get(error.code, f"Jenkins answered with error {error.code}."))
    except OSError as error:
        sys.exit(f"Could not reach Jenkins at {url}: {error}")

    result = analyze(log)
    print(f"Job          : {args.job}, build {number}")
    print_result(result)

    if args.save and result.failed:
        import database  # only needed here, so the rest works without psycopg
        database.save(args.job, number, started, result)
        print("Saved to PostgreSQL.")


if __name__ == "__main__":
    main()
