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