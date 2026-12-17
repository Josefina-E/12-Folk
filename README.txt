# 12-Folk — Fólkayvirlitið prototype

A course prototype for registering persons, searching for persons,
updating addresses, viewing address history, and providing person
information to other institutions through X-Road.

## Technology choices

- Python: application programming language.
- Flask: framework for implementing the REST API.
- SQLite: local storage for prototype data.
- Flask-SQLAlchemy: integration between the application and database.
- Flask-Migrate: database schema migrations.
- HTML, CSS and JavaScript: graphical user interface.
- Pytest: automated testing.

## Reasons for the choices

Flask allows us to implement and test REST endpoints that return
JSON responses.

SQLite provides database storage without requiring a separate
database service, keeping the prototype setup simple.

HTML, CSS and JavaScript provide a simple and user-friendly
graphical interface.

## Deployment design

The application runs on our API VM.

A separate VM runs the X-Road Security Server, which forwards
authorized inter-agency requests to the application.

The SQLite database stays on the API VM and is not committed
to the repository.

## Prototype data

The prototype uses fictional person data only. The SQLite database
is kept outside Git, and its schema is managed through migrations.

The supplied `.env.lookup.example` file contains fictional local
test settings. It is an exported Bash configuration file, not real
X-Road configuration.

## Graphical user interface

The graphical user interface supports:

- Registration of persons and their addresses.
- Searching for persons by personal ID.
- Displaying personal information and current addresses.
- Updating addresses.
- Viewing address change history.

The GUI communicates with the backend through REST API endpoints
using JSON.

## Database migrations

The database migrations support fresh database installations.

Personal ID, first name, last name, gender, date of birth,
place of birth and address are required.

Middle name and occupation are optional.

Upgrading older databases containing incomplete person records
is not supported.

Always back up the database before running migrations.

## Development setup

### 1. Connect to the API VM

Connect through SSH:

```bash
ssh folk12@192.168.9.113
```

Password: folk12

### 2. Open the project

The project directory is:

```bash
/home/folk12/12-Folk
```

### 3. Activate the virtual environment

```bash
cd /home/folk12/12-Folk
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Apply database migrations

```bash
flask --app run.py db upgrade
```

### 6. Start the application

```bash
python run.py
```

The API runs on port 5000.

### 7. Run the automated tests

Stop the development server from step 6 with CTRL+C.

From the project directory, with the virtual environment active:

```bash
python -m pip install -r requirements.lookup.txt
python -m pytest -q
```

### 8. Start the local person-lookup stub

Load the supplied lookup configuration and restart the application:

```bash
. ./.env.lookup.example && python run.py
```

This configuration selects stub mode, fictional agency identities,
and port 5000. Stub mode returns fixed fictional person information
instead of retrieving records from SQLite.

Keep this terminal open while testing.

### 9. Test person lookup

Open a second terminal and connect to the same API VM:

```bash
ssh folk12@192.168.9.113
```

Password: folk12

Request information as Akstovan:

```bash
curl -i \
  -H 'X-Road-Client: DEV/GOV/AKSTOVAN/API' \
  http://127.0.0.1:5000/api/persons/010100-002
```

Expected result: 200 OK with first name, middle name, last name,
date of birth, and place of birth.

Request information as TAKS:

```bash
curl -i \
  -H 'X-Road-Client: DEV/GOV/TAKS/API' \
  http://127.0.0.1:5000/api/persons/010100-002
```

Expected result: 200 OK with first name, middle name, last name,
and current address.

Date of birth is returned in DD.MM.YYYY format.

Additional error cases:

- Unknown ID 020100-004 with a configured caller header: 404.
- Malformed ID invalid-id with a configured caller header: 400.
- Request without the X-Road-Client header: 403.

These requests test the API directly on the VM using fictional
caller identities. They do not test communication through X-Road.

Press CTRL+C to stop the development server.

## Testing

Latest automated test results:

- 196 tests passed.
- 0 tests failed.
- 6 deprecation warnings.

The following GUI functionality has also been manually tested
successfully:

- Person registration.
- Person search.
- Address updates.
- Address change history.

## Prototype limitations

- The application is not intended for production use.
- Only fictional person data should be used.
- Full authentication and authorization for internal and
  management endpoints are not implemented.
- Migration of incomplete legacy person records is not supported.
- Direct API tests do not verify end-to-end X-Road communication.