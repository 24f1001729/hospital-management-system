from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.database import db
from backend.models.user import User
from backend.models.doctor import Doctor
from backend.models.patient import Patient
from backend.models.appointment import Appointment
from backend.models.department import Department

from backend.utils.auth import hash_password

admin_bp = Blueprint("admin", __name__)

def is_admin():
    user = get_jwt_identity()
    return user["role"] == "admin"

@admin_bp.route("/doctors", methods=["GET"])
@jwt_required()
def get_all_doctors():
    if not is_admin():
        return {"error": "Admin only"}, 403

    doctors = Doctor.query.all()
    output = []

    for d in doctors:
        user = User.query.get(d.user_id)
        dept = Department.query.get(d.department_id)

        output.append({
            "id": d.id,
            "user_id": d.user_id,
            "name": user.username,
            "email": user.email,
            "phone": user.phone,
            "experience": d.experience,
            "department": dept.name if dept else "Unknown"
        })

    return output, 200

@admin_bp.route("/patients", methods=["GET"])
@jwt_required()
def get_all_patients():
    if not is_admin():
        return {"error": "Admin only"}, 403

    patients = Patient.query.all()
    output = []

    for p in patients:
        user = User.query.get(p.user_id)
        output.append({
            "id": p.id,
            "user_id": p.user_id,
            "name": user.username,
            "email": user.email,
            "phone": user.phone,
            "age": p.age,
            "gender": p.gender,
            "address": p.address
        })

    return output, 200

@admin_bp.route("/delete_user/<int:user_id>", methods=["DELETE"])
@jwt_required()
def delete_user(user_id):
    if not is_admin():
        return {"error": "Admin only"}, 403

    user = User.query.get_or_404(user_id)

    # REMOVE DOCTOR
    if user.role == "doctor":
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        if doctor:
            Appointment.query.filter_by(doctor_id=doctor.id).delete()
            db.session.delete(doctor)

    # REMOVE PATIENT
    if user.role == "patient":
        patient = Patient.query.filter_by(user_id=user.id).first()
        if patient:
            Appointment.query.filter_by(patient_id=patient.id).delete()
            db.session.delete(patient)

    db.session.delete(user)
    db.session.commit()

    return {"message": "User deleted successfully"}, 200

@admin_bp.route("/doctor", methods=["POST"])
@jwt_required()
def add_doctor():
    if not is_admin():
        return {"error": "Admin access only"}, 403

    data = request.get_json()

    new_user = User(
        username=data["username"],
        password=hash_password(data["password"]),
        role="doctor",
        email=data.get("email"),
        phone=data.get("phone")
    )
    db.session.add(new_user)
    db.session.commit()

    doctor = Doctor(
        user_id=new_user.id,
        department_id=data["department_id"],
        experience=data.get("experience", ""),
        availability=generate_default_availability()
    )
    db.session.add(doctor)
    db.session.commit()

    return {"message": "Doctor added successfully"}, 201

@admin_bp.route("/appointments", methods=["GET"])
@jwt_required()
def admin_appointments():
    if not is_admin():
        return {"error": "Admin only"}, 403

    appts = Appointment.query.all()
    output = []

    for a in appts:
        doctor = Doctor.query.get(a.doctor_id)
        patient = Patient.query.get(a.patient_id)
        dept = Department.query.get(doctor.department_id) if doctor else None

        output.append({
            "id": a.id,
            "patient_id": patient.id if patient else None,
            "patient_name": patient.user.username if patient else "Unknown",
            "doctor_name": doctor.user.username if doctor else "Unknown",
            "department": dept.name if dept else "Unknown",
            "date": a.date,
            "time": a.time,
            "status": a.status
        })

    return output, 200

@admin_bp.route("/patient/<int:id>/history", methods=["GET"])
@jwt_required()
def admin_patient_history(id):
    if not is_admin():
        return {"error": "Admin only"}, 403

    appointments = Appointment.query.filter_by(patient_id=id).all()
    history = []

    for appt in appointments:
        t = appt.treatment
        history.append({
            "appointment_id": appt.id,
            "date": appt.date,
            "time": appt.time,
            "doctor_id": appt.doctor_id,
            "status": appt.status,
            "diagnosis": t.diagnosis if t else "",
            "prescription": t.prescription if t else "",
            "notes": t.notes if t else ""
        })

    return {"history": history}, 200

@admin_bp.route("/department", methods=["POST"])
@jwt_required()
def add_department():
    if not is_admin():
        return {"error": "Admin only"}, 403

    data = request.get_json()

    # Prevent duplicate department names
    if Department.query.filter_by(name=data["name"]).first():
        return {"error": "Department already exists"}, 400

    dept = Department(
        name=data["name"],
        description=data.get("description", "")
    )

    db.session.add(dept)
    db.session.commit()

    return {"message": "Department created successfully"}, 201

@admin_bp.route("/departments", methods=["GET"])
@jwt_required()
def get_departments():
    if not is_admin():
        return {"error": "Admin only"}, 403

    departments = Department.query.all()
    return [
        {"id": d.id, "name": d.name, "description": d.description}
        for d in departments
    ], 200

@admin_bp.route("/patient/<int:user_id>", methods=["PUT"])
@jwt_required()
def update_patient(user_id):
    if not is_admin():
        return {"error": "Admin only"}, 403

    user = User.query.get_or_404(user_id)
    patient = Patient.query.filter_by(user_id=user_id).first_or_404()

    data = request.get_json()

    # Update User fields
    user.username = data.get("name", user.username)
    user.email = data.get("email", user.email)
    user.phone = data.get("phone", user.phone)

    # Update Patient fields
    patient.age = data.get("age", patient.age)
    patient.gender = data.get("gender", patient.gender)
    patient.address = data.get("address", patient.address)

    db.session.commit()

    return {"message": "Patient updated successfully"}, 200

@admin_bp.route("/doctor/<int:user_id>", methods=["PUT"])
@jwt_required()
def update_doctor(user_id):
    if not is_admin():
        return {"error": "Admin only"}, 403

    user = User.query.get_or_404(user_id)
    doctor = Doctor.query.filter_by(user_id=user_id).first_or_404()

    data = request.get_json()

    # Update user fields
    user.username = data.get("name", user.username)
    user.email    = data.get("email", user.email)
    user.phone    = data.get("phone", user.phone)

    # Update doctor fields
    if data.get("department_id"):
        doctor.department_id = int(data["department_id"])

    doctor.experience = data.get("experience", doctor.experience)

    db.session.commit()

    return {"message": "Doctor updated successfully"}, 200

import json
from datetime import datetime, timedelta

def generate_default_availability():
    availability = {}
    base = datetime.today()

    for i in range(7):   # next 7 days
        day = base + timedelta(days=i)
        date_str = day.strftime("%Y-%m-%d")

        availability[date_str] = [
            "08:00-12:00",
            "16:00-21:00"
        ]

    return json.dumps(availability)
