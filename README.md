# Kubernetes Tasks Manager

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A small, production-shaped task manager you can run on a laptop with Docker
Compose or deploy to Kubernetes (Minikube-friendly). It is MIT-licensed and
meant as a reference stack: Flask API, Nginx UI, PostgreSQL, optional Redis
cache, Prometheus, Grafana, and a Horizontal Pod Autoscaler.

## Features

- Create, list, update, and delete tasks from a browser UI
- REST API with input validation and JSON error responses
- PostgreSQL persistence with connection pooling
- Optional Redis cache for the task list (fails open if Redis is down)
- Health endpoints split for Kubernetes liveness vs readiness
- Prometheus metrics at `/metrics`
- Docker Compose for local development
- Kustomize manifests for namespace, secrets, probes, HPA, and monitoring

## Architecture

```mermaid
flowchart LR
  user[Browser] --> ingress[Ingress / Nginx]
  ingress --> frontend[Frontend Nginx]
  frontend --> backend[Flask API]
  backend --> postgres[(PostgreSQL)]
  backend --> redis[(Redis cache)]
  prom[Prometheus] --> backend
  grafana[Grafana] --> prom
```

| Component | Role |
| --- | --- |
| Frontend | Static UI served by Nginx; proxies `/api` to the backend |
| Backend | Flask + Gunicorn API |
| PostgreSQL | Task storage |
| Redis | Optional short-lived cache for `GET /api/tasks` |
| Prometheus / Grafana | Metrics and dashboards |
| HPA | Scales the backend on CPU |

## Requirements

- Docker and Docker Compose, **or**
- Minikube, `kubectl`, and Docker (for image builds)

## Quick start: Docker Compose

```bash
cp .env.example .env
make compose-up
```

Open [http://localhost:8080](http://localhost:8080).

| Service | URL |
| --- | --- |
| UI | http://localhost:8080 |
| API | http://localhost:5000/api/health |
| PostgreSQL | localhost:5432 |
| Redis | localhost:6379 |

Stop the stack with `make compose-down`.

## Quick start: Minikube

```bash
minikube start
minikube addons enable ingress
minikube addons enable metrics-server
./scripts/deploy.sh
```

`imagePullPolicy: Never` is set so Kubernetes uses the images you just loaded
into Minikube. Then either:

```bash
# Option A: Ingress
echo "$(minikube ip) task-manager.local" | sudo tee -a /etc/hosts
# open http://task-manager.local

# Option B: Minikube service tunnel
minikube service frontend-service -n task-manager
```

Useful follow-ups:

```bash
make k8s-status
kubectl port-forward -n task-manager svc/grafana-service 3000:3000
kubectl port-forward -n task-manager svc/prometheus-service 9090:9090
```

Grafana demo login is `admin` / `admin`. Change it before any shared cluster.

## API

Base path: `/api`.

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/live` | Process is up (liveness) |
| `GET` | `/api/health` or `/api/ready` | Database is reachable (readiness) |
| `GET` | `/api/tasks` | List tasks |
| `POST` | `/api/tasks` | Create a task (`{"text":"...","completed":false}`) |
| `GET` | `/api/tasks/<id>` | Get one task |
| `PUT` | `/api/tasks/<id>` | Update `text` and/or `completed` |
| `DELETE` | `/api/tasks/<id>` | Delete a task |
| `GET` | `/metrics` | Prometheus scrape endpoint |

Task text is required, trimmed, and capped at 500 characters.

```bash
curl -s http://localhost:8080/api/tasks
curl -s -X POST http://localhost:8080/api/tasks \
  -H 'Content-Type: application/json' \
  -d '{"text":"Write the README"}'
```

## Configuration

Environment variables (Compose `.env` or the backend ConfigMap / Secret):

| Variable | Default | Purpose |
| --- | --- | --- |
| `DB_HOST` | `postgres-service` | PostgreSQL hostname |
| `DB_NAME` | `taskdb` | Database name |
| `DB_USER` / `DB_PASSWORD` | `admin` / `password` | Database auth |
| `DB_PORT` | `5432` | Database port |
| `REDIS_HOST` | empty / `redis-service` | Enable cache when set |
| `REDIS_PORT` | `6379` | Redis port |
| `REDIS_CACHE_TTL` | `30` | Task-list cache TTL in seconds |
| `LOG_LEVEL` | `INFO` | Backend log level |
| `GUNICORN_WORKERS` | `2` | Gunicorn processes |
| `GUNICORN_THREADS` | `4` | Threads per worker |
| `MAX_TASK_LENGTH` | `500` | Max task text length |

Demo Secrets in `k8s/` are for local clusters only. See [SECURITY.md](SECURITY.md).

## Project structure

```
.
├── docker/
│   ├── backend/          # Flask API, Gunicorn, tests
│   ├── frontend/         # Nginx + static UI
│   └── database/         # Schema used by Compose
├── k8s/                  # Kustomize manifests
├── scripts/deploy.sh     # Build, load into Minikube, apply
├── docker-compose.yml
└── Makefile
```

## Development

```bash
make test          # backend unit tests
make build         # local images
make compose-up    # full local stack
make k8s-apply     # kubectl apply -k k8s
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for branch, test, and PR expectations.

## Publish on GitHub

This repository is already licensed and documented for public use. From a git
checkout:

```bash
git init
git add .
git commit -m "Initial open-source release"
gh repo create kubernetes-tasks-manager --public --source=. --push
```

Then replace `YOUR_GITHUB_USER` in any links you add, and turn on GitHub
Actions so the CI workflow in `.github/workflows/ci.yml` can run.

## License

This project is released under the [MIT License](LICENSE). You are free to use,
copy, modify, and distribute it, including for commercial purposes.

## Code of conduct

Participation is governed by the [Contributor Covenant](CODE_OF_CONDUCT.md).
