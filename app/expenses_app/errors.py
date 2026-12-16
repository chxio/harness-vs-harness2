"""Every API error uses one JSON shape. See docs/CONVENTIONS.md."""
from flask import jsonify


class ApiError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def not_found():
    return ApiError("not_found", "Not found", 404)


def init_app(app):
    @app.errorhandler(ApiError)
    def handle(err):
        return jsonify(error={"code": err.code, "message": err.message}), err.status
