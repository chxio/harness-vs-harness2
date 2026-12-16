import secrets

from flask import Flask

from . import auth, categories, core, db, expenses, members, months, reports, workspaces, recurring


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        DATABASE="ledger.db",
        SECRET_KEY=secrets.token_hex(32),
        HASH_METHOD="scrypt",
        CLOCK=core.system_clock,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    app.config.update(config or {})
    db.init_app(app)
    core.init_app(app)
    for module in (auth, workspaces, members, categories, expenses, months, reports, recurring):
        app.register_blueprint(module.bp)
    return app
