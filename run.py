import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Development only. Use a WSGI server for the VM's resident API process.
    app.run(
        host=os.environ.get("API_HOST", "127.0.0.1"),
        port=int(os.environ.get("API_PORT", "5000")),
        debug=False,
    )
