# Contributing

Thanks for helping improve Kubernetes Tasks Manager. This document is the
shortest path from a local checkout to a reviewable pull request.

## Ways to contribute

- Report a bug or request a feature with a GitHub issue
- Improve documentation or examples
- Fix Kubernetes manifests, Docker images, or the Flask/JavaScript app
- Add tests around API validation, health checks, or deploy scripts

Please read the [Code of Conduct](CODE_OF_CONDUCT.md) before participating.

## Local setup

You need Docker, and optionally Minikube plus `kubectl` if you are changing
cluster manifests.

```bash
git clone https://github.com/<your-org>/kubernetes-tasks-manager.git
cd kubernetes-tasks-manager
cp .env.example .env
make test          # runs backend tests in Python 3.12 via Docker
make compose-up
```

The UI is then at http://localhost:8080. API docs live in the [README](README.md#api).

## Project layout

| Path | What to change |
| --- | --- |
| `docker/backend/src/` | Flask API, database pool, optional Redis cache |
| `docker/backend/tests/` | Backend unit tests |
| `docker/frontend/src/` | Browser UI |
| `docker/database/init.sql` | Schema used by Compose on first boot |
| `k8s/` | Kubernetes manifests and Kustomize entrypoint |
| `docker-compose.yml` | Local full-stack development |

## Making a change

1. Create a branch from `main`.
2. Keep the change focused. Do not mix refactors with feature work.
3. Run `make test` before you open a pull request.
4. If you change images or manifests, also run `make build` and, when you can,
   `make compose-up` or `./scripts/deploy.sh`.
5. Update the README when you change setup steps, environment variables, or
   the public API.

## Kubernetes changes

Apply the stack with Kustomize so resource order stays consistent:

```bash
make minikube-load
make k8s-apply
make k8s-status
```

Do not commit real passwords. The checked-in Secrets are **demo values for
local clusters only**. Document any new environment variable in `.env.example`
and the README.

## Pull requests

Use the pull request template. Include:

- What problem the change solves
- How you tested it
- Any follow-up risk (data loss, breaking API changes, new ports)

Maintainers may ask for a smaller PR if a change spans too many concerns.
