import os
from flask import Flask
from .database import init_db, close_db
from .routes_main import main_bp
from .auth import auth_bp
from .student import student_bp
from .admin import admin_bp


def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ.get('SESSION_SECRET_KEY', 'dev_key')

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')

    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()

    return app


if __name__ == '__main__':
    create_app().run(debug=True)