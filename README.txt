# 12-Folk — Fólkayvirlitið prototype

A course prototype for registering persons, updating addresses,
and providing person information to other institutions through
X-Road.

## Technology choices

- Python: application programming language.
- Flask: framework for implementing the REST API.
- SQLite: local storage for prototype data.
- Flask-SQLAlchemy: integration between the application and database.

## Reasons for the choices

Flask allows us to implement and test REST endpoints that return
JSON responses.

SQLite provides database storage without requiring a separate
database service, keeping the prototype setup simple.

## Deployment design

The application runs on our API VM.

A separate VM runs the X-Road Security Server, which forwards
authorized inter-agency requests to the application.

The SQLite database stays on the API VM and is not committed
to the repository.

## Prototype data

Use fictional person data only. Do not commit real registry
information, database files, passwords, or private keys.


## Development setup

### 1. Connect to the API VM

Connect through SSH:

    ssh folk12@192.168.9.113

### 2. Open the project

The project directory is:

    /home/folk12/12-Folk

### 3. Activate the virtual environment

    cd /home/folk12/12-Folk
    source venv/bin/activate

### 4. Install dependencies

    pip install -r requirements.txt

### 5. Apply database migrations

    flask --app run.py db upgrade

### 6. Start the application

    python run.py

The API runs on port 5000.

Press CTRL+C to stop the development server.