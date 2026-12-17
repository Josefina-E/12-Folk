from functools import wraps

from flask import session, redirect, url_for, jsonify


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("auth.login"))

        return view(*args, **kwargs)

    return wrapped_view


def api_login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("logged_in"):
            return jsonify({
                "401": "Login required"
            }), 401

        return view(*args, **kwargs)

    return wrapped_view