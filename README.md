# SimBank — Educational Banking Management System

A Django MVT demonstration for managing customer profiles, account records, simulated deposits, withdrawals, transfers, statements, and reports. The application uses dummy banking data only; it does not connect to payment services or handle real money or banking credentials.

## Database safety

The project was built after inspecting the existing `banking_management` schema. The Django models map to the existing `customers`, `accounts`, and `transactions` tables and are marked `managed = False`. Django will not create, drop, migrate, or replace those tables, and the application does not load or replace existing records.

The pre-existing database currently reports 5 customer records, 5 account records, and 8 transaction records. The interface reads those records directly. No demo records are inserted.

## Requirements

- Python 3.12 or newer
- MySQL Community Server with the existing `banking_management` database
- MySQL Workbench (optional; useful for viewing the schema)

## Run locally on Windows

Open PowerShell in this project folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

$env:DB_NAME = "banking_management"
$env:DB_USER = "root"
$env:DB_PASSWORD = "your-local-mysql-password"
$env:DB_HOST = "127.0.0.1"
$env:DB_PORT = "3306"

python manage.py check
python manage.py runserver
```

Then open `http://127.0.0.1:8000/`. Set `DB_PASSWORD` only in your local shell; do not put it in source control. `.env.example` documents the supported environment variables. Django uses PyMySQL to connect to MySQL.

The app's dashboard and banking features do not require migrations. Do not run `makemigrations` or `migrate` for the unmanaged banking models. The optional `/admin/` area uses Django's built-in authentication tables and requires separately provisioning Django's own system tables and a staff user; it is not required for the application.

## Features

- Dashboard with customer, account, simulated balance, transaction, deposit, and withdrawal summaries
- Customer search by name or phone, customer profiles, add/edit, and safe deletion guards
- Account creation with a unique `SIM`-prefixed dummy account number, status management, and transaction-history deletion guards
- Positive-amount deposits and balance-checked withdrawals for active accounts
- Atomic, row-locked transfers between distinct active accounts, with paired ledger entries
- Searchable transaction history with type and date filters, transaction details, and print-friendly statements
- Reports for account types, recent activity, and highest simulated balances
- CSRF-protected forms, responsive navigation, and an explicit educational-use notice

All changes made by transaction forms affect only the application's simulated account balances and existing transaction table. Customer and account management writes to the corresponding existing tables.
