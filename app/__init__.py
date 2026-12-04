import os
from datetime import datetime

from flask import Flask, render_template

from config import config_by_name
from .extensions import csrf, db, login_manager
from .models import User


def create_app(config_name: str | None = None) -> Flask:
    config_name = config_name or os.environ.get("FLASK_CONFIG", "default")
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_by_name[config_name])

    # Ensure instance folder exists for SQLite DB
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from .auth.routes import auth_bp
    from .admin.routes import admin_bp
    from .elections.routes import elections_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(elections_bp)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.context_processor
    def inject_globals():
        return {"current_year": datetime.utcnow().year}

    register_error_handlers(app)
    register_cli_commands(app)

    with app.app_context():
        db.create_all()
        ensure_default_admin(app)

    return app


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_error):
        return render_template("errors/500.html"), 500


def register_cli_commands(app: Flask) -> None:
    @app.cli.command("init-db")
    def init_db_command():
        """Create database tables."""
        db.create_all()
        print("Initialized the database.")

    @app.cli.command("create-admin")
    def create_admin_command():
        """Create or update the default admin user from config."""
        ensure_default_admin(app, force_message=True)


def ensure_default_admin(app: Flask, force_message: bool = False) -> None:
    username = app.config.get("DEFAULT_ADMIN_USERNAME", "admin")
    email = app.config.get("DEFAULT_ADMIN_EMAIL", "admin@example.com")
    password = app.config.get("DEFAULT_ADMIN_PASSWORD", "admin123")

    if not username or not email or not password:
        return

    existing = User.query.filter((User.username == username) | (User.email == email)).first()
    if existing:
        if force_message:
            print(f"Admin user already exists: {existing.username} ({existing.email})")
        return

    admin = User(username=username, email=email, role="admin")
    admin.set_password(password)
    db.session.add(admin)
    db.session.commit()
    msg = f"Created default admin user '{username}' with configured password."
    app.logger.info(msg)
    if force_message or app.debug or app.testing:
        print(msg)
