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
USING THE SYSTEMD SERVICE

The API runs independently through folk-api.service. It does not need an
open SSH terminal. The API VM and X-Road VM must remain running for
agencies to send requests.

This guide assumes that folk-api.service has already been configured and
enabled, and the old folk.service has been stopped and disabled.

If you only want to use the website and the service is already running,
go directly to step 10. Steps 1-9 are for deploying updates and checking
the API. Deploying updates briefly interrupts access, so coordinate with
teammates and agencies first.


1. Connect to the dev_Fólk12 VM through SSH

Your computer must be connected to the course network/VPN.

ssh folk12@192.168.9.113

Password: folk12


2. Open the project directory

cd /home/folk12/12-Folk


3. Stop the API before updating the application

sudo systemctl stop folk-api.service

Do not kill the process using port 5000. Use the service commands to
manage the API.


4. Download the latest committed changes

git status
git pull --ff-only

If Git reports an error, resolve it before continuing. Do not discard
local changes made by teammates.


5. Activate the virtual environment

source venv/bin/activate


6. Install dependencies

python -m pip install -r requirements.txt

Gunicorn must also remain installed in this virtual environment. It was
installed when folk-api.service was configured.


7. Apply database migrations

Back up the existing SQLite database before applying migrations.

flask --app run.py db upgrade

If a dependency installation or migration fails, resolve the error before
continuing.


8. Start the API service

sudo systemctl start folk-api.service

Wait five seconds, then check:

sudo systemctl status folk-api.service --no-pager

Expected service state:

Active: active (running)

The service loads the application's configuration from .env and runs
Gunicorn on port 5000. Do not also start python run.py.


9. Check that the website responds on the VM's network address

curl -I --connect-timeout 5 http://192.168.9.113:5000

Expected response headers include:

HTTP/1.1 200 OK
Server: gunicorn

This displays the response headers without the HTML body. It checks the
website, not the complete X-Road person-lookup flow.

You can confirm that startup at boot is enabled with:

sudo systemctl is-enabled folk-api.service

Expected result:

enabled


10. Open the website in your computer's browser

Enter this in the browser's address bar:

http://192.168.9.113:5000

Use http://, not https://. Stay connected to the course network/VPN.


11. Log in as staff

Select Staff login on the website, or open:

http://192.168.9.113:5000/login

Username: staff
Password: password

These are the prototype's configured test credentials. If they have been
changed on the VM, use the updated credentials.


12. Disconnect from SSH when finished

In the SSH terminal, run:

exit

The API continues running after you disconnect. A second SSH terminal is
not required. You can close your own computer without stopping the API,
provided the VMs and their network connections remain available.


SERVICE MANAGEMENT COMMANDS

Check the API:

sudo systemctl status folk-api.service --no-pager

Restart after a code or .env update:

sudo systemctl restart folk-api.service

Stop deliberately:

sudo systemctl stop folk-api.service

Start again:

sudo systemctl start folk-api.service

View recent errors:

sudo journalctl -u folk-api.service -n 60 --no-pager

Use folk-api.service only. Do not re-enable the old folk.service or run
python run.py alongside Gunicorn, because both would compete for port
5000.
