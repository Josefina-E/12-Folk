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