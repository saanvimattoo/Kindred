# Local Development Setup

## 1. Purpose

This document explains how to configure and run the E-commerce AI Support Agent locally.

The initial development environment uses locally installed tools and services. No paid cloud services or external infrastructure are required for this setup.

## 2. Development Environment

| Component | Technology |
|---|---|
| Operating system | Windows |
| Programming language | Python 3.14.7 |
| Backend framework | FastAPI |
| ASGI server | Uvicorn |
| Database | PostgreSQL 18.6 |
| Database toolkit | SQLAlchemy |
| PostgreSQL driver | Psycopg 3 |
| Configuration management | python-dotenv |
| Code editor | Visual Studio Code |
| Version control | Git |

## 3. Project Structure

Relevant files created so far:

```text
ecommerce-ai-agent/
├── .env
├── .env.example
├── .gitignore
├── .venv/
├── docs/
├── backend/
│   ├── requirements.txt
│   └── app/
│       ├── main.py
│       └── database.py
└── .git/
```

The `.venv` directory contains the local Python virtual environment and is excluded from Git.

## 4. Python Environment

Create the virtual environment from the project root:

```powershell
py -3.14 -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install project dependencies from the backend directory:

```powershell
python -m pip install -r requirements.txt
```

Dependencies are recorded in `backend/requirements.txt`.

To update the dependency list after installing packages:

```powershell
python -m pip freeze > requirements.txt
```

## 5. PostgreSQL Configuration

A local PostgreSQL development database has been created.

| Setting | Value |
|---|---|
| Host | localhost |
| Port | 5432 |
| Database | ecommerce_agent_dev |
| Development user | postgres |

The actual password is stored locally in `.env`.

The `.env.example` file contains placeholder configuration for other developers.

Actual credentials must never be committed to Git.

## 6. Environment Variables

The project root `.env` file contains:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=ecommerce_agent_dev
DB_USER=postgres
DB_PASSWORD=your_local_password
```

The application loads these values through `python-dotenv`.

The database connection module uses SQLAlchemy's URL creation utility so special characters in passwords are handled safely.

## 7. Database Connection

The file `backend/app/database.py` is responsible for:

- Locating and loading environment configuration.
- Validating required database settings.
- Creating the SQLAlchemy engine.
- Testing connectivity through a simple SQL query.

A successful connection test executes:

```sql
SELECT 1;
```

## 8. Running the Backend

Open a VS Code terminal at the project root.

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Move into the backend directory:

```powershell
cd backend
```

Start the development server:

```powershell
python -m uvicorn app.main:app --reload
```

The backend is available at:

`http://127.0.0.1:8000`

Interactive API documentation is available at:

`http://127.0.0.1:8000/docs`

Stop the development server with `Ctrl + C`.

## 9. Health Checks

The backend currently exposes three endpoints:

| Endpoint | Purpose |
|---|---|
| GET / | Confirms the API is responding |
| GET /health | Checks application liveness |
| GET /health/db | Checks PostgreSQL connectivity |

The database health endpoint executes a lightweight query against PostgreSQL.

A successful response indicates that the application can reach the configured database.

## 10. Security and Configuration Rules

- Never commit `.env`.
- Keep `.env.example` free of real credentials.
- Never hardcode database passwords in Python files.
- Keep virtual environments and generated files out of Git.
- Database credentials must be configured independently on each development machine.

The current development setup uses the PostgreSQL `postgres` account. A dedicated application database role with restricted privileges should be introduced before broader deployment.

## 11. Current Limitations

The current backend is an infrastructure foundation.

It does not yet contain:

- Application database tables.
- Customer or order data.
- Authentication and authorization.
- E-commerce business logic.
- AI agent orchestration.
- Speech-to-text or text-to-speech integration.

These will be implemented in subsequent milestones.

## 12. Next Milestone

Design and implement the PostgreSQL data model for the simulated e-commerce system, beginning with customers, orders, order items, addresses and shipments.

Database relationships and integrity constraints will be designed before creating the tables.