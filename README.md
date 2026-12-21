# Corporate Event Management API

REST API for creating company events and registering employees for them.
Built with FastAPI, PostgreSQL, async SQLAlchemy 2.0, Pydantic and JWT.

## Installation

```bash
git clone <your-repo-url>
cd event-management-api
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
```

## Database configuration

1. Create two databases in PostgreSQL:

   ```sql
   CREATE DATABASE event_db;
   CREATE DATABASE event_test_db;
   ```

2. Copy `.env.example` to `.env`, then fill in your PostgreSQL password and a secret key.

The tables are created automatically when the app starts.

## Run

```bash
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs. To use the protected endpoints, create an account with
`POST /auth/signup`, then click **Authorize** and enter the email as username.

## Endpoints

| Method | Endpoint | Description | Login |
|---|---|---|---|
| POST | `/auth/signup` | Create an account | No |
| POST | `/auth/login` | Get an access token | No |
| POST | `/events` | Create an event | Yes |
| GET | `/events` | List events (`skip`, `limit`, `title`, `date`) | No |
| GET | `/events/{id}` | Get one event | No |
| PUT | `/events/{id}` | Update an event | Yes |
| DELETE | `/events/{id}` | Delete an event | Yes |
| POST | `/events/{id}/registrations` | Register an employee | Yes |
| GET | `/events/{id}/registrations` | List registrations (`skip`, `limit`) | Yes |
| DELETE | `/registrations/{id}` | Cancel a registration | Yes |

## Tests

```bash
pytest test.py -v
```

The tests use `event_test_db` and delete its tables on every run.

## AI usage

- **Tool and model:** Claude app, Claude Opus 5.5
- **What it did:** wrote the code, tests and README, following the Bookstore project structure from class
- **Prompts:**
  1. The assignment brief and announcement, pasted in full.
  2. The class repo (main, dev and feat/schema_pydantic) with: "I've to make the app like this, no extra files and just to the point"
- **Configuration:** personal instructions asking Claude to challenge my ideas instead of just agreeing
- **Chat history:** <add the share link to the chat>
