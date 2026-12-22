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

The application is containerized with Docker Compose and deployed to Kubernetes. Jenkins automates the CI/CD pipeline (see section 10).

## 6. API Testing

Import `Smart-Transit.postman_collection.json` into Postman to test the application APIs.

## 7. Database and Persistence

One PostgreSQL 16 server with one database per service (`booking_db`, `validation_db`). The databases are created by `db/init.sql` on the first start with an empty volume. The tables are created by Django migrations, which run when each service container starts.

| Variable    | Docker Compose                 | Kubernetes                              |
| ----------- | ------------------------------ | --------------------------------------- |
| DB_HOST     | `db`                           | `postgres` (ConfigMap `transit-config`) |
| DB_PORT     | `5432`                         | `5432` (ConfigMap)                      |
| DB_NAME     | `booking_db` / `validation_db` | same, set in each Deployment            |
| DB_USER     | from `.env`                    | `postgres` (ConfigMap)                  |
| DB_PASSWORD | from `.env`                    | Secret `transit-secret`                 |

Tables: `bookings_booking` and `bookings_ticket` in `booking_db`; `validations_validation` in `validation_db`.

### Single-use ticket rule

The Booking Service owns the ticket status. The internal endpoint `POST /api/internal/tickets/consume/` locks the ticket row (`select_for_update`) and then runs an atomic conditional update (`VALID` to `USED`). If several validations arrive at the same time, only one succeeds and the others receive `409 ALREADY_USED`.

### Persistence

| Data                     | Docker Compose         | Kubernetes              |
| ------------------------ | ---------------------- | ----------------------- |
| PostgreSQL data          | volume `postgres_data` | PVC `postgres-pvc`      |
| QR images (`/app/media`) | volume `media_data`    | PVC `booking-media-pvc` |

Check: insert a row, run `docker compose down` then `docker compose up -d`, and the row is still there. `docker compose down -v` deletes the volumes. The database password is fixed when the volume is first created: after changing `DB_PASSWORD` in `.env`, run `docker compose down -v`.

### Tests

`py manage.py test bookings` runs the single-use tests on PostgreSQL, including a concurrency test with 5 simultaneous requests. Jenkins runs the tests on SQLite (`settings_test.py`), where the concurrency test is skipped because SQLite ignores row locks.

### Kubernetes secret

Create it once before deploying: `kubectl create secret generic transit-secret -n transit --from-literal=DB_PASSWORD=<password> --from-literal=SECRET_KEY=<key> --from-literal=SERVICE_TO_SERVICE_SECRET=<secret>`

## 8. Team Responsibilities

| Member            | Role                               | Main contributions                                                                                                                                               |
| ----------------- | ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Abdelhak Boudissa | Database and Storage Engineer      | PostgreSQL databases and init.sql, Django database settings through environment variables, migrations, single-use rule tests, persistence (volumes and PVCs)     |
| Dehaci Abderahim  | Kubernetes and Monitoring Engineer | k3d cluster, Kubernetes manifests (namespace, ConfigMap, Secret, PostgreSQL with PVC, booking, validation, ingress), scaling, pod recovery and persistence tests |
| Mendil Mohamed Ouassim   | CI/CD Engineer                     | Jenkinsfile with 7 stages, automated tests (SQLite test settings), Docker Hub tagging and push, Jenkins credentials, automatic deployment to k3d with kubectl, failing-test and automatic-update demos |

## 9. Kubernetes Deployment

The application runs on **k3s through k3d** (a lightweight one-node cluster that runs in Docker), in the namespace `transit`.

```mermaid
flowchart TB
  dev(["Developer<br/>git push / merge"]) --> gh["GitHub repository<br/>main, dev, feature branches"]
  gh -->|"Jenkins polls main every 2 min"| jk

  subgraph cicd ["CI/CD - Jenkins (Docker container) - Jenkinsfile stages"]
    direction LR
    jk["1 Checkout<br/>2 Build"] --> t["3 Test"] --> b["4 Build Docker<br/>images"] --> tg["5 Tag<br/>build no. + commit ID"] --> p["6 Push<br/>images"] --> d["7 Deploy<br/>kubectl set image"]
  end

  p --> hub[("Docker Hub<br/>transit-booking:TAG<br/>transit-validation:TAG")]
  d -->|"kubeconfig credential"| ing
  hub -.->|"image pull"| bk
  hub -.->|"image pull"| vl

  user(["Passenger / Inspector<br/>browser or Postman"]) -->|"port 8081"| ing

  subgraph k8s ["k3s cluster (k3d) - namespace transit"]
    direction TB
    ing["Traefik Ingress"]
    bk["booking-service :8001<br/>1 replica"]
    vl["validation-service :8002<br/>2 replicas"]
    pg[("PostgreSQL :5432<br/>booking_db, validation_db")]
    pv1[("PVC postgres-pvc")]
    pv2[("PVC booking-media-pvc<br/>QR images")]
    cfg["ConfigMap + Secret"]
    ing -->|"booking.localhost"| bk
    ing -->|"validation.localhost"| vl
    vl -->|"HTTP + X-Service-Secret<br/>consume ticket"| bk
    bk --> pg
    vl --> pg
    pg --- pv1
    bk --- pv2
    cfg -.-> bk
    cfg -.-> vl
  end
```

### Manifests (`k8s/`)

| File                 | Content                                                                                                   |
| -------------------- | --------------------------------------------------------------------------------------------------------- |
| `00-namespace.yaml`  | Namespace `transit`                                                                                       |
| `01-configmap.yaml`  | Non-sensitive settings (`DB_HOST`, `DB_PORT`, `DB_USER`, `DEBUG`, `ALLOWED_HOSTS`, `BOOKING_SERVICE_URL`) |
| `02-postgres.yaml`   | PostgreSQL 16 Deployment, Service `postgres`, PVC `postgres-pvc` (1 Gi), `init.sql` ConfigMap             |
| `03-booking.yaml`    | Booking Deployment, Service `booking-service`, PVC `booking-media-pvc` for the QR images                  |
| `04-validation.yaml` | Validation Deployment and Service `validation-service`                                                    |
| `05-ingress.yaml`    | Ingress: `booking.localhost` and `validation.localhost`                                                   |

The Secret `transit-secret` (`DB_PASSWORD`, `SECRET_KEY`, `SERVICE_TO_SERVICE_SECRET`) is **never committed**: it is created with `kubectl create secret` (see section 7).

### Deploy from scratch

Prerequisites: Docker Desktop, `k3d` and `kubectl`.

```powershell
k3d cluster create transit --servers 1 --agents 0 -p "8081:80@loadbalancer"
kubectl apply -f k8s/00-namespace.yaml -f k8s/01-configmap.yaml
kubectl create secret generic transit-secret -n transit --from-literal=DB_PASSWORD=<password> --from-literal=SECRET_KEY=<key> --from-literal=SERVICE_TO_SERVICE_SECRET=<secret>
kubectl apply -f k8s/02-postgres.yaml
kubectl rollout status deployment/postgres -n transit
kubectl apply -f k8s/03-booking.yaml -f k8s/04-validation.yaml -f k8s/05-ingress.yaml
kubectl get pods,svc,ingress,pvc -n transit
```

The Deployments pull the images `ouassimmendil/transit-booking` and `ouassimmendil/transit-validation` from Docker Hub. Each container runs `python manage.py migrate` and then starts gunicorn, so the tables are created automatically. The readiness probes use `/api/docs/`.

### Access

- Booking: http://booking.localhost:8081/api/docs/
- Validation: http://validation.localhost:8081/api/docs/

Browsers resolve `*.localhost` by themselves. With `curl.exe` on Windows, add `--resolve booking.localhost:8081:127.0.0.1`.

### Operations demonstrated

```powershell
# Scale the stateless service to 2 replicas
kubectl scale deployment validation --replicas=2 -n transit

# Logs of both replicas
kubectl logs -n transit -l app=validation --prefix --tail=6

# Pod recovery: delete a pod, Kubernetes creates a new one
kubectl delete pod <validation-pod-name> -n transit --wait=false
kubectl get pods -n transit

# Persistence: delete the database pod, the bookings are still there
kubectl delete pod <postgres-pod-name> -n transit --wait=false
```

Only `validation` is scaled: it is stateless. `booking` stays at one replica because its QR images are stored on a ReadWriteOnce volume.

## 10. Jenkins CI/CD Pipeline

### Setup
- Jenkins runs in Docker on Windows (Docker Desktop + WSL2), custom image `jenkins-custom`
  (`jenkins/jenkins:lts-jdk17` + Docker CLI + kubectl), port 8090, volume `jenkins_home`.
- Jenkins is joined to the k3d network (`docker network connect k3d-transit jenkins`) and
  reaches the cluster through a kubeconfig whose server is `https://k3d-transit-serverlb:6443`.
- Plugins: Docker Pipeline, GitHub Integration, Pipeline Stage View.
- Credentials are stored in Jenkins only, never in Git: `dockerhub-creds`
  (Docker Hub username + access token) and `kubeconfig-transit` (Secret file).

### Trigger
Poll SCM every ~2 minutes (`H/2 * * * *`) on `main`. Jenkins runs on localhost, so GitHub
webhooks cannot reach it.

### Stages (Jenkinsfile)
1. **Checkout**: fetch the code from GitHub.
2. **Build**: dependencies are installed inside Docker (see Test).
3. **Test**: for each service, a temporary Python 3.12 image runs
   `python manage.py test --settings=<project>.settings_test` (SQLite in memory).
   A failing test stops the pipeline.
4. **Build Docker Images**: `ouassimmendil/transit-booking` and `transit-validation`.
5. **Tag Images**: unique tag `<BUILD_NUMBER>-<commit, 7 chars>`, plus `latest`.
6. **Push Images**: `docker login` with `dockerhub-creds`, then push to Docker Hub.
7. **Deploy**: `kubectl set image` with the unique tag on `booking` and `validation`
   (namespace `transit`), then `kubectl rollout status`.

### Demonstrations
- Successful runs: builds #1, #4 and #6.
- Failing test (branch `feature/failing-test-demo`, never merged): build #2 stopped at
  Test, nothing was built, pushed or deployed.
- Automatic update: build #5 started by itself after the merge to `main`; the booking
  image changed from `4-757f9f6` to `5-b65d083`.
- Fix delivered through the pipeline: build #6 deployed `6-de353bd` (QR media fix).
