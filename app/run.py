"""Start the app locally: python run.py, then open http://127.0.0.1:5000"""
from expenses_app import create_app

if __name__ == "__main__":
    create_app({"SECRET_KEY": "local-dev-only"}).run(port=5000)
