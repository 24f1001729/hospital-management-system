from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from backend.database import db
from backend.models.appointment import Appointment
from backend.models.doctor import Doctor
from backend.models.patient import Patient
from backend.models.treatment import Treatment

doctor_bp = Blueprint("doctor", __name__)

# -----------------------------------
# ROLE CHECK (Doctor Only)
# -----------------------------------
def is_doctor():
    user = get_jwt_identity()
    return user["role"] == "doctor"


# -----------------------------------
# GET TODAY'S APPOINTMENTS
# -----------------------------------
@doctor_bp.route("/appointments/today", methods=["GET"])
@jwt_required()
def today_appointments():
    if not is_doctor():
        return {"error": "Doctor access only"}, 403

    user = get_jwt_identity()
    doctor = Doctor.query.filter_by(user_id=user["id"]).first()

    today = datetime.now().strftime("%Y-%m-%d")

    appts = Appointment.query.filter_by(doctor_id=doctor.id, date=today).all()

    output = []
    for a in appts:
        output.append({
            "appointment_id": a.id,
            "patient_id": a.patient_id,
            "time": a.time,
            "status": a.status
        })

    return {"today_appointments": output}, 200


# -----------------------------------
# GET WEEKLY APPOINTMENTS (Next 7 days)
# -----------------------------------
@doctor_bp.route("/appointments/week", methods=["GET"])
@jwt_required()
def week_appointments():
    if not is_doctor():
        return {"error": "Doctor access only"}, 403

    user = get_jwt_identity()
    doctor = Doctor.query.filter_by(user_id=user["id"]).first()

    appts = Appointment.query.filter_by(doctor_id=doctor.id).all()

    output = []
    for a in appts:
        output.append({
            "appointment_id": a.id,
            "date": a.date,
            "time": a.time,
            "status": a.status,
            "patient_id": a.patient_id
        })

    return {"week_appointments": output}, 200


# -----------------------------------
# MARK APPOINTMENT AS COMPLETED / CANCELLED
# -----------------------------------
@doctor_bp.route("/appointment/<int:appt_id>/status", methods=["PUT"])
@jwt_required()
def change_appointment_status(appt_id):
    if not is_doctor():
        return {"error": "Doctor access only"}, 403

    data = request.get_json()
    new_status = data.get("status", "")

    if new_status not in ["Completed", "Cancelled"]:
        return {"error": "Invalid status"}, 400

    appt = Appointment.query.get_or_404(appt_id)
    appt.status = new_status
    db.session.commit()

    return {"message": "Status updated"}, 200


# -----------------------------------
# ADD TREATMENT DETAILS
# -----------------------------------
@doctor_bp.route("/appointment/<int:appt_id>/treatment", methods=["POST"])
@jwt_required()
def add_treatment(appt_id):
    if not is_doctor():
        return {"error": "Doctor only"}, 403

    data = request.get_json()

    treatment = Treatment(
        appointment_id=appt_id,
        diagnosis=data.get("diagnosis"),
        prescription=data.get("prescription"),
        notes=data.get("notes")
    )

    db.session.add(treatment)
    db.session.commit()

    return {"message": "Treatment saved"}, 201


# -----------------------------------
# LIST ALL PATIENTS ASSIGNED TO DOCTOR
# -----------------------------------
@doctor_bp.route("/patients", methods=["GET"])
@jwt_required()
def assigned_patients():
    if not is_doctor():
        return {"error": "Doctor only"}, 403

    user = get_jwt_identity()
    doctor = Doctor.query.filter_by(user_id=user["id"]).first()

    appts = Appointment.query.filter_by(doctor_id=doctor.id).all()

    patient_ids = list({a.patient_id for a in appts})
    patients = Patient.query.filter(Patient.id.in_(patient_ids)).all()

    result = []
    for p in patients:
        result.append({
            "patient_id": p.id,
            "name": p.user.username,
            "age": p.age,
            "gender": p.gender,
            "address": p.address
        })

    return {"patients": result}, 200


# -----------------------------------
# GET FULL PATIENT MEDICAL HISTORY
# -----------------------------------
@doctor_bp.route("/patient/<int:patient_id>/history", methods=["GET"])
@jwt_required()
def patient_history(patient_id):
    if not is_doctor():
        return {"error": "Doctor only"}, 403

    appts = Appointment.query.filter_by(patient_id=patient_id).all()
    output = []

    for a in appts:
        treatment = a.treatment

        output.append({
            "appointment_id": a.id,
            "date": a.date,
            "time": a.time,
            "status": a.status,
            "diagnosis": treatment.diagnosis if treatment else "",
            "prescription": treatment.prescription if treatment else "",
            "notes": treatment.notes if treatment else ""
        })

    return {"history": output}, 200


# -----------------------------------
# UPDATE DOCTOR AVAILABILITY (JSON)
# -----------------------------------
@doctor_bp.route("/availability", methods=["PUT"])
@jwt_required()
def update_availability():
    if not is_doctor():
        return {"error": "Doctor only"}, 403

    data = request.get_json()

    user = get_jwt_identity()
    doctor = Doctor.query.filter_by(user_id=user["id"]).first()

    doctor.availability = data.get("availability")  # JSON as text
    db.session.commit()

    return {"message": "Availability updated"}, 200
