from flask import Flask, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager


from backend.database import init_db
from backend.routes.auth_routes import auth_bp
from backend.routes.admin_routes import admin_bp
from backend.routes.doctor_routes import doctor_bp
from backend.routes.patient_routes import patient_bp


def create_app():
    app = Flask(__name__)
    CORS(app)

    # JWT Secret Key
    app.config["JWT_SECRET_KEY"] = "super-secret-key-must-change"
    app.config["JWT_IDENTITY_CLAIM"] = "user"
    jwt = JWTManager(app)

     # CELERY + REDIS CONFIG
    app.config["broker_url"] = "redis://localhost:6379/0"
    app.config["result_backend"] = "redis://localhost:6379/0"


    # Database init
    init_db(app)

    # Register Blueprints
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(doctor_bp, url_prefix="/doctor")
    app.register_blueprint(patient_bp, url_prefix="/patient")


    @app.route("/")
    def root():
        return send_from_directory("../frontend", "login.html")

    @app.route("/<path:path>")
    def static_files(path):
        return send_from_directory("../frontend", path)

    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
