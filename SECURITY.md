# Security Policy

## Supported versions

This project is a learning and reference stack. Security fixes are applied on
the default branch only.

## Demo credentials

The repository includes **local-only** demo Secrets:

- PostgreSQL: `admin` / `password`
- Grafana: `admin` / `admin`

Do not use these values on a shared or internet-facing cluster. Rotate them
before any non-local deploy.

## Reporting a vulnerability

Please **do not** open a public issue for a security problem.

1. Use GitHub **Security Advisories** on this repository, or email the
   maintainers listed on the repo.
2. Include the affected component (API, image, manifest), a reproduction, and
   the impact.
3. Allow a reasonable window for a fix before any public disclosure.

We will acknowledge the report, confirm the impact, and ship a fix or
mitigation on the default branch.
