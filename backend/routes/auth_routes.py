from flask import Blueprint, request
from flask_jwt_extended import create_access_token
from backend.database import db
from backend.models.user import User
from backend.models.patient import Patient
from backend.utils.auth import hash_password, check_password

auth_bp = Blueprint("auth", __name__)

# -------------------------
# PATIENT REGISTRATION
# -------------------------
@auth_bp.route("/register", methods=["POST"])
def register_patient():
    data = request.get_json()

    if User.query.filter_by(username=data["username"]).first():
        return {"error": "Username already exists"}, 400

    # Create User with role 'patient'
    new_user = User(
        username=data["username"],
        password=hash_password(data["password"]),
        role="patient",
        email=data.get("email"),
        phone=data.get("phone")
    )
    db.session.add(new_user)
    db.session.commit()

    # Create Patient Profile
    new_patient = Patient(
        user_id=new_user.id,
        age=data.get("age"),
        gender=data.get("gender"),
        address=data.get("address")
    )
    db.session.add(new_patient)
    db.session.commit()

    return {"message": "Patient registered successfully"}, 201


# -------------------------
# LOGIN (ALL ROLES)
# -------------------------
@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()

    user = User.query.filter_by(username=data["username"]).first()

    if not user:
        return {"error": "Invalid username"}, 401

    if not check_password(user.password, data["password"]):
        return {"error": "Invalid password"}, 401

    # create JWT token with role included
    token = create_access_token(identity={"id": user.id, "role": user.role})

    return {
        "message": "Login successful",
        "token": token,
        "role": user.role
    }, 200
