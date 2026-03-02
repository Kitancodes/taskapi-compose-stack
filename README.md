# taskapi-compose-stack

A production-style multi-service REST API built with FastAPI, PostgreSQL, and Redis, fully orchestratewwith Docker Compose. This is the second project in a hands-on DevOps learning path, evolving the original fastapi-task-service from a single-container cloud deployment to a complete local multi-service stack.

## What Changed From Version 1

The first version was a single Docker container deployed to an AWS EC2 instance with Nginx and SSL. It stored all data in memory, meaning every restart wiped everything. This version replaces that with a propemmulti-service architecture running entirely on Docker Desktop — no cloud infrastructure needed.

Version 1 used one container, deployed manually to EC2, with in-memory storage and no caching. This version uses three containers (app, db, redis), runs locally via Docker Compose, persists data in PostgreSQL, and caches reads with Redis.


## Stack

- FastAPI (Python 3.11) — REST API, multi-stage Docker build
- PostgreSQL 16 — persistent relational storage
- Redis 7 — read caching layer
- Docker Compose — full stack orchestration


## Key Concepts Demonstrated

**Multi-stage Docker build** — Stage 1 uses the full python:3.11 image to install dependencies. Stage 2 copies only the installed packages into python:3.11-slim. The final image is roughly 200MB instead of 900MB with no build tools included.

**Named volumes** — PostgreSQL data is stored in a Docker-managed volume called postgres_data, mounted outside the container. Data survives docker compose down and is only removed with docker compose down -v.

**Health checks and startup order** — PostgreSQL takes a few seconds to be ready after its container starts. The app service uses condition: service_healthy on both db and redis, so it will not start until bothpass their health checks (pg_isready and redis-cli ping respectively).

**Redis caching with invalidation** — GET /tasks is cached in Redis for 60 seconds. Any write operation (create, update, delete) deletes the cache key, forcing the next read to fetch fresh data from PostgreSQL and re-cache it.

**Environment variable management** — All credentials and connection strings live in a .env file loaded at runtime. Nothing sensitive is hardcoded or committed to Git.

**Docker networking** — All three services communicate over Docker's internal private network using service names as hostnames (db:5432, redis:6379). The database is not exposed to the host machine — only the app is.


## Running Locally

The only prerequisite is Docker Desktop. No Python, PostgreSQL, or Redis installation needed on your machine.
```bash
git clone https://github.com/Kitancodes/taskapi-compose-stack.git
cd taskapi-compose-stack
cp .env.example .env
docker compose up --build
```

Once running, visit http://localhost:8000/docs for the interactive API documentation.

To stop the stack while preserving data, run docker compose down. To stop and delete all data, run docker compose down -v.


## API Endpoints

GET /tasks — list all tasks (Redis cached, 60s TTL)
GET /tasks/{id} — get a single task by ID
POST /tasks — create a task (invalidates cache)
PUT /tasks/{id} — update a task (invalidates cache)
DELETE /tasks/{id} — delete a task (invalidates cache)
GET /health — service health status


## Project Structure

app.py — FastAPI routes, database queries, Redis caching
models.py — Pydantic request and response schemas
requirements.txt — Python dependencies
Dockerfile — multi-stage build definition
docker-compose.yml — full stack definition
.env.example — environment variable template
.env — local credentials (not committed to Git)


## Part of a DevOps Learning Path

- Full Docker Compose stack with app, db, and redis (this project)
- Automated deployment to VPS
- Centralized logging with Loki, Promtail, and Grafana
- Monitoring and alerting with Prometheus and Alertmanager
- Kubernetes deployment with probes and Ingress
- Secrets management with Kubernetes secrets and Vault
- Blue-green deployment pipeline
- Autoscaling with HPA and load testing
- Terraform for cloud infrastructure provisioning
- Database backup and restore automation
