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




RUNNING THE API AND OPENING THE WEBSITE

1. Connect to the dev_Fólk12 VM through SSH

Your computer must be connected to the course network/VPN.

ssh folk12@192.168.9.113

Password: folk12


2. Open the project directory

cd /home/folk12/12-Folk


3. Download the latest committed changes

git pull --ff-only

If Git reports an error, resolve it before continuing.


4. Activate the virtual environment

source venv/bin/activate


5. Install dependencies

python -m pip install -r requirements.txt


6. Apply database migrations

flask --app run.py db upgrade


7. Check whether port 5000 is already in use

ss -ltnp 'sport = :5000'

If your previous Python API is still running, stop it with Ctrl+C in its
terminal. Alternatively, after confirming that the process using port 5000
is your API, run:

sudo fuser -k -TERM 5000/tcp

If the API is managed by the systemd service, stop that service instead:

sudo systemctl stop folk-api.service

Check again:

ss -ltnp 'sport = :5000'

Only the column headings should remain when the port is free.


8. Start the application with network access enabled

export API_HOST='0.0.0.0'
export API_PORT='5000'
python run.py

Flask should report that it is running on all addresses, including:

http://192.168.9.113:5000

Keep this terminal open and leave the application running. Do not enter
further shell commands in this terminal.


9. Open a second terminal and connect to the same VM

ssh folk12@192.168.9.113

Password: folk12


10. Check that the website responds on the VM's network address

In the second SSH terminal, run:

curl -I --connect-timeout 5 http://192.168.9.113:5000

Expected status:

HTTP/1.1 200 OK

This displays the response headers without the HTML body.


11. Open the website in your computer's browser

Enter this in the browser's address bar:

http://192.168.9.113:5000

Use http://, not https://. Keep the first terminal running and stay
connected to the course network/VPN.
