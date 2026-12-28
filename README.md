# Ordix

Backend for the **Ordix** project built with Python and SQLAlchemy, using Alembic for database schema version control.

## Requirements

- Python 3.10+
- Database (PostgreSQL recommended)
- Environment variables configured (see `.env.example`)

## Installation

### linux
```bash
python3 -m venv venv
source venv/bin/activate
```

### windows
```bash
python -m venv venv
venv\Scripts\activate
```

### if requirement does not exist
```bash
pip freeze > requirements.txt
```

```bash
pip install -r requirements.txt
```

## Comando to migrate database with alembric

```bash
alembic init alembic
```

```bash
alembic init -t async migrations
```

```bash
alembic revision --autogenerate -m "Message"
```

```bash
alembic upgrade head
```

## Run the project

```bash
uvicorn app.main:app --reload --port 8000
```


### In linux give permision to all services to databases
```bash
sudo chown -R 5050:5050 ./ordix-pgadmin
```
