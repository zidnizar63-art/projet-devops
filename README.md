# Tasks API - DevOps Project

A REST API developed with Flask and integrated with a complete DevOps workflow.

## Architecture

- Python and Flask: REST API.
- Pytest: automated testing.
- Docker: application containerization.
- Docker Compose: service orchestration.
- Prometheus: metrics collection.
- Grafana: monitoring dashboard.
- Kubernetes: application deployment.
- GitHub Actions: CI/CD pipeline.
- Bandit: SAST security scanning.
- OWASP ZAP: DAST security scanning.

## Installation

Install dependencies:

pip install -r requirements.txt

Run tests:

pytest -v

## Run locally

python app.py

API URL: http://localhost:5000

## Docker

Build and start services:

docker compose up -d --build

## Services

- API: http://localhost:5000
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000

## API Endpoints

- GET /health
- GET /tasks
- POST /tasks
- DELETE /tasks/{task_id}
- GET /metrics
- GET /openapi.json

## Kubernetes

Deploy the application:

kubectl apply -f k8s/app.yaml

## Security

- Bandit for static application security testing.
- OWASP ZAP for dynamic application security testing.

## Limitations

Tasks are stored in memory and are lost when the application restarts.
