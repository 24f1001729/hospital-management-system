import os
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt

db = SQLAlchemy()
bcrypt = Bcrypt()

def init_db(app):
    base_dir = os.path.abspath(os.path.dirname(__file__))
    db_path = os.path.join(base_dir, "instance", "hms.db")

    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)
    bcrypt.init_app(app)

    with app.app_context():
        db.create_all()

        # -------------------------
        # AUTO-CREATE ADMIN HERE
        # -------------------------
        from backend.models.user import User

        admin = User.query.filter_by(role="admin").first()
        if not admin:
            admin = User(
                username="admin",
                email="admin@hospital.com",
                role="admin",
                password=bcrypt.generate_password_hash("admin123").decode("utf-8")
            )
            db.session.add(admin)
            db.session.commit()
            print("✔ Admin user created automatically!")
        else:
            print("✔ Admin already exists:", admin.username)
