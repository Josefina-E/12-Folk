# 12-Folk — Fólkayvirlitið prototype

A course prototype for registering persons, updating addresses, and providing person information to Akstovan and TAKS through X-Road.

## Technologies

- Python: application programming language.
- Flask: REST API framework for handling requests and returning JSON.
- SQLite: local storage for prototype data, without a separate database service.
- Flask-SQLAlchemy: connects the Flask application to the database.

## Deployment design

The application and SQLite database run on the API VM. A separate VM runs our X-Road Security Server, which forwards authorized inter-agency requests to the application.

The database stays on the API VM and is not committed to the repository.

## Prototype data

Use fictional person data only. Do not commit real registry information, database files, passwords, private keys, or your actual .env file.

The configuration example contains fictional settings and can be committed to Git.

## 1. Set up the project on the API VM

### Connect from your Mac

```bash
ssh folk12@192.168.9.113
```

Run the remaining setup commands on the API VM, not on your Mac or the X-Road VM.

### Open the project and activate the environment

If you logged in at /home/folk12:

```bash
cd 12-Folk
source venv/bin/activate
```

The full project path is /home/folk12/12-Folk.

If venv does not exist, create and activate it:

```bash
python3 -m venv venv
source venv/bin/activate
```

### Install dependencies

For the current lookup implementation and automated tests:

```bash
python -m pip install -r requirements.lookup.txt
```

The original requirements.txt is retained separately. You do not need to install both files for these instructions.

## 2. Run the automated tests

From the project folder, with the virtual environment activated:

```bash
python -m pytest -q
```

The tests use disposable databases rather than the application's registry database. Running them does not start the API or test real X-Road communication.

## 3. Start the local lookup stub

Stub mode returns fixed fictional records without querying SQLite.

### Prepare the configuration example

Create .env.person-lookup.example in the repository root, alongside run.py:

```bash
# Fictional settings for local testing only.
PERSON_LOOKUP_MODE=stub
API_HOST=127.0.0.1
API_PORT=5001
XROAD_AKSTOVAN_CLIENT=DEV/GOV/AKSTOVAN/API
XROAD_TAKS_CLIENT=DEV/GOV/TAKS/API
XROAD_TRUSTED_PROXIES=127.0.0.1
```

### Load the settings and start the app

```bash
set -a
. ./.env.person-lookup.example
set +a
python run.py
```

These commands explicitly load the example settings. The application does not automatically read this file.

The test app listens at http://127.0.0.1:5001. Port 5001 avoids an app already using port 5000; without an API_PORT setting, run.py defaults to 5000.

Leave this terminal open while testing. Press Ctrl+C to stop the development server.

## 4. Test person lookup

The application endpoint is:

    GET /api/persons/<personal_id>

Both agencies request the same endpoint but receive different fields:

- Akstovan: first name, middle name, last name, date of birth, and place of birth.
- TAKS: first name, middle name, last name, and current address.

Date of birth is returned in DD.MM.YYYY format. Personal IDs use DDMMYY-XXX and are treated as strings to preserve leading zeros.

### Open a second SSH terminal to the same API VM

Keep the app running in the first terminal. In the second terminal, curl acts as the requester. The address 127.0.0.1 refers to that same VM.

### Simulate Akstovan

```bash
curl -i \
  -H 'X-Road-Client: DEV/GOV/AKSTOVAN/API' \
  http://127.0.0.1:5001/api/persons/010100-002
```

Expect 200 OK with name and birth information.

### Simulate TAKS

```bash
curl -i \
  -H 'X-Road-Client: DEV/GOV/TAKS/API' \
  http://127.0.0.1:5001/api/persons/010100-002
```

Expect 200 OK with name and current address. These are direct API tests, not requests through X-Road.

### Check error responses

| Change to the request | Expected result |
| --- | --- |
| Use unknown ID 020100-004 with a configured caller header | 404 Person not found |
| Use invalid-id with a configured caller header | 400 Invalid personal ID |
| Omit the X-Road-Client header | 403 Access denied |

## 5. Try database mode

Database mode retrieves persons from SQLite instead of the fixed stub records. By default, the database is instance/persons.db.

Back up any existing application database before applying migrations. Use fictional data for prototype testing.

Stop the app with Ctrl+C in the first terminal. After loading the example settings from Section 3, switch mode and apply migrations:

```bash
export PERSON_LOOKUP_MODE=database
python -m flask --app run db upgrade
```

Optionally add fictional demonstration records:

```bash
python -m flask --app run seed-lookup-demo
```

The seed command does not overwrite existing persons with the same IDs. Existing records may therefore return different values from the stub examples.

Start the app again and repeat the requests from Section 4:

```bash
python run.py
```

Starting the app does not automatically migrate or seed the database. Apply migrations before using the database-backed registration and address routes as well.

## 6. Configure actual X-Road access

The configuration example is for local simulation only. For real agency requests:

- Replace the fictional identities with the real full agency subsystem identities.
- Configure the trusted Security Server source address and a restricted, appropriately authenticated provider connection.
- Make the API reachable from the Security Server and register the lookup service with the agreed endpoint access rights.

The loopback listener at 127.0.0.1 cannot be reached from the separate Security Server VM. A caller header and IP allowlist alone are not cryptographic authentication.

Use a managed WSGI service for a resident API process. Record real X-Road integration tests separately from local tests. Do not grant wildcard access to the whole API; unrelated routes do not gain authentication from this lookup implementation.
