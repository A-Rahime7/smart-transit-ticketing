# Smart Transit & QR Ticketing: Student 1 (Application/API & Worker)

Two independent Django projects (each with its own SQLite DB):

| Service | Folder | Port | Swagger |
|---|---|---|---|
| Booking Service | `booking_service/` | 8001 | http://127.0.0.1:8001/api/docs/ |
| Validation Service | `validation_service/` | 8002 | http://127.0.0.1:8002/api/docs/ |

The Validation Service talks to the Booking Service **only over HTTP** (`BOOKING_SERVICE_URL`), authenticated with the
`X-Service-Secret` header. The Booking Service owns ticket status.

## Setup (Windows PowerShell), run once per service

```powershell
cd booking_service
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env        # then edit SERVICE_TO_SERVICE_SECRET
python manage.py migrate
python manage.py runserver 8001
```

Second PowerShell window:

```powershell
cd validation_service
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env        # SAME SERVICE_TO_SERVICE_SECRET as booking_service
python manage.py migrate
python manage.py runserver 8002
```

If PowerShell blocks activation: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.

## Demo flow (PowerShell)

```powershell
$b = Invoke-RestMethod -Method Post http://127.0.0.1:8001/api/bookings/ -ContentType application/json `
  -Body '{"passenger_name":"Amine B","departure":"Algiers","destination":"Oran","travel_date":"2030-01-15"}'
$t = $b.tickets[0].ticket_id
Start-Process $b.tickets[0].qr_code_url          # view the QR code
Invoke-RestMethod -Method Post http://127.0.0.1:8002/api/validate/ -ContentType application/json -Body "{`"ticket_id`":`"$t`"}"   # ACCEPTED
# second scan -> HTTP 409 REJECTED (PowerShell throws on 4xx; use Postman/Swagger to see the body)
```

## Validation Service HTTP statuses
- `200` ACCEPTED, `404` REJECTED (unknown ticket), `409` REJECTED (already used / cancelled)
- `400` bad input, `503` Booking Service unreachable/timeout/auth failure (**nothing recorded, ticket not rejected**)

## Internal API statuses (Booking Service)
`200` consumed, `401` missing secret, `403` wrong secret, `404` not found, `409` used/cancelled.

## SQLite concurrency note
SQLite ignores `select_for_update()` (no row-level locks; it locks the whole DB file on write). Duplicate consumption
is prevented by an atomic conditional `UPDATE ... WHERE status='VALID'` inside `transaction.atomic()`, so only one
caller can change VALID -> USED. For high concurrency, move to PostgreSQL later.

## Docker / Kubernetes hand-off
Only env vars change: `BOOKING_SERVICE_URL=http://booking-service:8001` (Docker) or the Kubernetes service DNS name.
Use the same `SERVICE_TO_SERVICE_SECRET` in both services. Import `Smart-Transit.postman_collection.json` into Postman.
