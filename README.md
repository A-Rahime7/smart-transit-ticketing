# Smart Transit & QR Ticketing System

## 1. Project Overview

A smart transportation ticketing system based on QR codes, composed of two Django services:

- **Booking Service (8001):** manages bookings and tickets.
- **Validation Service (8002):** validates QR tickets through HTTP communication with the Booking Service.

The project uses PostgreSQL with two separate databases: `booking_db` and `validation_db`.

## 2. Technologies

- Python / Django REST Framework
- PostgreSQL
- Docker and Docker Compose
- Jenkins (CI/CD)
- Kubernetes
- GitHub
- Postman


## 3. Run the Application with Docker

Prerequisite: Docker Desktop installed and running.

Create your environment file first (it is never committed): `copy .env.example .env`, then set the values.

From the project root:

```powershell
docker compose up --build -d
```

Check containers:

```powershell
docker compose ps
```

Stop the application:

```powershell
docker compose down
```

## 4. API Documentation

- Booking Service: http://localhost:8001/api/docs/
- Validation Service: http://localhost:8002/api/docs/

## 5. Deployment

The application is containerized using Docker Compose and deployed to Kubernetes. Jenkins automates the CI/CD pipeline.

## 6. API Testing

Import `Smart-Transit.postman_collection.json` into Postman to test the application APIs.

## 7. Database and Persistence

One PostgreSQL 16 server with one database per service (`booking_db`, `validation_db`). The databases are created by `db/init.sql` on the first start with an empty volume. The tables are created by Django migrations, which run when each service container starts.

| Variable | Docker Compose | Kubernetes |
|---|---|---|
| DB_HOST | `db` | `postgres` (ConfigMap `transit-config`) |
| DB_PORT | `5432` | `5432` (ConfigMap) |
| DB_NAME | `booking_db` / `validation_db` | same, set in each Deployment |
| DB_USER | from `.env` | `postgres` (ConfigMap) |
| DB_PASSWORD | from `.env` | Secret `transit-secret` |

Tables: `bookings_booking` and `bookings_ticket` in `booking_db`; `validations_validation` in `validation_db`.

### Single-use ticket rule
The Booking Service owns the ticket status. The internal endpoint `POST /api/internal/tickets/consume/` locks the ticket row (`select_for_update`) and then runs an atomic conditional update (`VALID` to `USED`). If several validations arrive at the same time, only one succeeds and the others receive `409 ALREADY_USED`.

### Persistence
| Data | Docker Compose | Kubernetes |
|---|---|---|
| PostgreSQL data | volume `postgres_data` | PVC `postgres-pvc` |
| QR images (`/app/media`) | volume `media_data` | PVC `booking-media-pvc` |

Check: insert a row, run `docker compose down` then `docker compose up -d`, and the row is still there. `docker compose down -v` deletes the volumes. The database password is fixed when the volume is first created: after changing `DB_PASSWORD` in `.env`, run `docker compose down -v`.

### Tests
`py manage.py test bookings` runs the single-use tests on PostgreSQL, including a concurrency test with 5 simultaneous requests. Jenkins runs the tests on SQLite (`settings_test.py`), where the concurrency test is skipped because SQLite ignores row locks.

### Kubernetes secret
Create it once before deploying: `kubectl create secret generic transit-secret -n transit --from-literal=DB_PASSWORD=<password> --from-literal=SECRET_KEY=<key> --from-literal=SERVICE_TO_SERVICE_SECRET=<secret>`

## 8. Team Responsibilities

| Member | Role | Main contributions |
|---|---|---|
| Abdelhak Boudissa | Database and Storage Engineer | PostgreSQL databases and init.sql, Django database settings through environment variables, migrations, single-use rule tests, persistence (volumes and PVCs) |