import secrets

from flask import Flask, render_template

from . import auth, db, errors, expenses, recurring, reports


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        DATABASE="expenses.db",
        SECRET_KEY=secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    app.config.update(config or {})

    db.init_app(app)
    errors.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(expenses.bp)
    app.register_blueprint(reports.bp)
    app.register_blueprint(recurring.bp)

    @app.get("/")
    def index():
        return render_template("index.html")

    return app
