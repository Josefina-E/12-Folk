from flask import (
    Blueprint,
    render_template,
    request,
    session,
    redirect,
    url_for,
    current_app
)

from werkzeug.security import check_password_hash

from app.security.auth import login_required


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if session.get("logged_in"):
        return redirect(url_for("index"))

    error = None

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        staff_username = current_app.config.get("STAFF_USERNAME")
        password_hash = current_app.config.get("STAFF_PASSWORD_HASH")

        if (
            staff_username
            and password_hash
            and username == staff_username
            and check_password_hash(password_hash, password)
        ):
            session.clear()
            session["logged_in"] = True
            session["username"] = username

            return redirect(url_for("index"))

        error = "Invalid username or password."

    return render_template("login.html", error=error)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    return redirect(url_for("index"))