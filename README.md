# CareFlow — Hospital Management System

A Flask + MySQL hospital management web application for managing patients, doctors, departments, appointments, rooms, admissions and bills. Built as an educational database/software project.

## Features
- Dashboard with hospital statistics, room board and recent appointments
- Patient, doctor, department, appointment, room, admission and bill records
- Login with password-hash verification and admin/staff roles
- Admin-only record deletion
- Patient profiles, billing invoices and CSV exports
- Patient admission/discharge workflow with room availability updates

## Tech stack
Python 3 · Flask · MySQL Server · mysql-connector-python · HTML · CSS

## Project structure
```
CareFlow/
├── app.py
├── check_connection.py
├── database.sql
├── requirements.txt
├── run.bat
├── .env.example
├── .gitignore
├── templates/
└── static/
    └── screenshots/dashboard.webp
```

## Setup (Windows)
1. Install Python 3 and MySQL Server.
2. Create a MySQL database/user and ensure the MySQL service is running.
3. Create a virtual environment: `python -m venv .venv`
4. Activate it: `.venv\\Scripts\\activate`
5. Install dependencies: `pip install -r requirements.txt`
6. Copy `.env.example` to `.env` and set your MySQL password and a strong `FLASK_SECRET_KEY`.
7. Import `database.sql` into MySQL Workbench or run it with the MySQL client.
8. Run `python app.py` and open `http://127.0.0.1:5000`.

The app reads configuration from environment variables. Keep your real `.env` file private.

## Demo accounts
On first startup, the app creates demonstration accounts if the Users table is empty:
- Admin: `admin` / `admin123`
- Staff: `staff` / `staff123`

Change these demo credentials before any real deployment. This project is for learning and demonstration only, not production-ready medical software.

## Dashboard preview
![CareFlow dashboard](static/screenshots/dashboard.webp)

## Security
- `.env` is excluded by `.gitignore`; never commit secrets.
- Use a dedicated MySQL user, a unique Flask secret key, HTTPS and CSRF protection before deployment.
- Never publish real patient information.
