# BuildGuard

A CI/CD pipeline with an automatic build failure analyzer.

**Status:** in progress

- [x] C++ service, tests and Ubuntu Docker build
- [x] Jenkins pipeline: compile, test, package, deploy
- [x] Python failure analyzer and PostgreSQL
- [x] Rocky Linux build and tests
- [x] Bash scripts for setup, health checks and rollback
- [x] Email alerts with the cause and a suggested fix
- [ ] AWS EC2 deployment

## Start Jenkins

Copy `.env.example` to `.env` and set `DB_PASSWORD`. Then run this from the `buildguard` folder:

```bash
docker compose up -d --build jenkins
```

Open http://localhost:8082. Get the first-time password with:

```bash
docker exec buildguard-jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

Create a **Pipeline** job, choose **Pipeline script from SCM**, then **Git**, and
enter this repository's URL with branch `*/main`.

## Explain failed builds

Create an API token in Jenkins (person icon, then **Security**) and add it to `.env`.
Then start the analyzer. It checks Jenkins every 30 seconds and stores the cause of
every failed build in PostgreSQL.

```bash
docker compose up -d --build analyzer
docker compose logs analyzer                          # what it found
docker compose run --rm analyzer python database.py   # the failure history
```

For an email about each failure, set `EMAIL_USER` and `EMAIL_PASSWORD` in `.env`, start the
analyzer again and test it with `docker compose run --rm analyzer python alert.py`.

Run the analyzer's tests with `python -m unittest discover -s analyzer`.

## Scripts

| Script | What it does |
|---|---|
| `scripts/setup.sh` | Prepares a new Ubuntu server and starts BuildGuard |
| `scripts/deploy.sh IMAGE` | Starts a version, checks its health and rolls back if it is bad |
| `scripts/rollback.sh` | Goes back to the last version that worked |
| `scripts/health_check.sh` | Checks disk, memory, DNS, containers, ports and the service |

On Windows, run them inside the Jenkins container, for example:

```bash
docker exec -w /var/jenkins_home/workspace/buildguard buildguard-jenkins bash scripts/health_check.sh
```

## The service

Jenkins deploys it to http://localhost:8081

| Path | Answer |
|---|---|
| `/health` | `{"status":"ok"}` |
| `/version` | `{"version":"1.0.0"}` |
| `/add?a=2&b=3` | `{"result":5}` |

## Stop

```bash
docker compose stop
docker rm -f buildguard
```
