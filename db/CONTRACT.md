# Database contract

One PostgreSQL 16 server, one database per service.

## Connection settings
| Variable    | Value                       | Notes                                   |
|-------------|-----------------------------|-----------------------------------------|
| DB_HOST     | localhost                   | `db` inside Docker Compose              |
| DB_PORT     | 5432                        |                                         |
| DB_NAME     | booking_db / validation_db  | booking_service / validation_service    |
| DB_USER     | postgres                    |                                         |
| DB_PASSWORD | postgres                    | dev only                                |

## Tables (created by Django migrations)
- booking_db: bookings_booking, bookings_ticket
- validation_db: validations_validation

Databases are created by `db/init.sql` on first start with an empty volume.