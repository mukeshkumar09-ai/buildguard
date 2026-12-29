# BuildGuard

A CI/CD pipeline with an automatic build failure analyzer.

**Status:** in progress

- [x] C++ service, tests and Ubuntu Docker build
- [x] Jenkins pipeline: compile, test, package, deploy, health check
- [ ] Python failure analyzer and PostgreSQL
- [ ] Rocky Linux build
- [ ] Bash scripts for setup, health checks and rollback
- [ ] AWS EC2 deployment and email alerts

## Start Jenkins

Run this from the `buildguard` folder:

```bash
docker compose up -d --build
```

Open http://localhost:8082. Get the first-time password with:

```bash
docker exec buildguard-jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

Create a **Pipeline** job, choose **Pipeline script from SCM**, then **Git**, and
enter this repository's URL with branch `*/main`.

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
