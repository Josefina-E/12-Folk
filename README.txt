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