import os
from dotenv import load_dotenv

load_dotenv()

from app import create_app

if __name__ == "__main__":
    host = os.environ.get("API_HOST", "127.0.0.1")
    port = int(os.environ.get("API_PORT", "5000"))

    if host == "127.0.0.1":
        os.environ.setdefault("LOCAL_GUI_TESTING", "1")

    app = create_app()
    app.run(host=host, port=port, debug=False)

else:
    app = create_app()