from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.database import db
from backend.models.user import User
from backend.models.doctor import Doctor
from backend.models.department import Department
from backend.models.patient import Patient
from backend.models.appointment import Appointment
from backend.models.treatment import Treatment

# from backend.utils.celery_tasks import export_treatment_csv
# from backend.celery_app import celery
# from celery.result import AsyncResult


patient_bp = Blueprint("patient", __name__)


# -----------------------------------
# ROLE CHECK (Patient Only)
# -----------------------------------
def is_patient():
    user = get_jwt_identity()
    return user["role"] == "patient"


# -----------------------------------
# GET ALL DEPARTMENTS (Dashboard)
# -----------------------------------
@patient_bp.route("/departments", methods=["GET"])
@jwt_required()
def departments():
    if not is_patient():
        return {"error": "Patient only"}, 403

    depts = Department.query.all()
    result = [{"id": d.id, "name": d.name, "description": d.description} for d in depts]

    return {"departments": result}, 200


# -----------------------------------
# GET ALL DOCTORS
# -----------------------------------
@patient_bp.route("/doctors", methods=["GET"])
@jwt_required()
def get_doctors():
    if not is_patient():
        return {"error": "Patient only"}, 403

    doctors = Doctor.query.all()

    output = []
    for d in doctors:
        output.append({
            "doctor_id": d.id,
            "name": d.user.username,
            "email": d.user.email,
            "phone": d.user.phone,
            "specialization": d.department.name if d.department else "",
            "experience": d.experience,
            "availability": d.availability
        })

    return {"doctors": output}, 200


# -----------------------------------
# SEARCH DOCTORS BY NAME / SPECIALIZATION
# -----------------------------------
@patient_bp.route("/search/doctors", methods=["GET"])
@jwt_required()
def search_doctors():
    if not is_patient():
        return {"error": "Patient only"}, 403

    q = request.args.get("q", "").lower()

    doctors = Doctor.query.all()
    result = []

    for d in doctors:
        name = d.user.username.lower()
        specialization = (d.department.name.lower() if d.department else "")

        if q in name or q in specialization:
            result.append({
                "doctor_id": d.id,
                "name": d.user.username,
                "specialization": specialization,
                "experience": d.experience
            })

    return {"results": result}


# -----------------------------------
# VIEW DOCTOR AVAILABILITY
# -----------------------------------
@patient_bp.route("/doctor/<int:id>/availability", methods=["GET"])
@jwt_required()
def doctor_availability(id):
    if not is_patient():
        return {"error": "Patient only"}, 403

    doctor = Doctor.query.filter_by(user_id=id).first()
    print(doctor.availability)
    return {"availability": doctor.availability}, 200


# -----------------------------------
# BOOK APPOINTMENT
# -----------------------------------
@patient_bp.route("/appointment", methods=["POST"])
@jwt_required()
def book_appointment():
    if not is_patient():
        return {"error": "Patient only"}, 403

    data = request.get_json()
    user = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user["id"]).first()

    # prevent double booking for the same doctor at same time
    exists = Appointment.query.filter_by(
        doctor_id=data["doctor_id"],
        date=data["date"],
        time=data["time"]
    ).first()

    if exists:
        return {"error": "Doctor already booked at this time"}, 400

    appointment = Appointment(
        doctor_id=data["doctor_id"],
        patient_id=patient.id,
        date=data["date"],
        time=data["time"],
        status="Booked"
    )

    db.session.add(appointment)
    db.session.commit()

    return {"message": "Appointment booked successfully"}, 201


# -----------------------------------
# RESCHEDULE APPOINTMENT
# -----------------------------------
@patient_bp.route("/appointment/<int:id>", methods=["PUT"])
@jwt_required()
def reschedule_appointment(id):
    if not is_patient():
        return {"error": "Patient only"}, 403

    data = request.get_json()
    appt = Appointment.query.get_or_404(id)

    # Check double booking
    clash = Appointment.query.filter_by(
        doctor_id=appt.doctor_id,
        date=data["date"],
        time=data["time"]
    ).first()

    if clash:
        return {"error": "Doctor has a conflicting appointment"}, 400

    appt.date = data["date"]
    appt.time = data["time"]
    db.session.commit()

    return {"message": "Appointment rescheduled"}, 200


# -----------------------------------
# CANCEL APPOINTMENT
# -----------------------------------
@patient_bp.route("/appointment/<int:id>", methods=["DELETE"])
@jwt_required()
def cancel_appointment(id):
    if not is_patient():
        return {"error": "Patient only"}, 403

    appt = Appointment.query.get_or_404(id)
    appt.status = "Cancelled"
    db.session.commit()

    return {"message": "Appointment cancelled"}, 200


# -----------------------------------
# UPCOMING APPOINTMENTS
# -----------------------------------
@patient_bp.route("/appointments/upcoming", methods=["GET"])
@jwt_required()
def upcoming():
    if not is_patient():
        return {"error": "Patient only"}, 403

    user = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user["id"]).first()

    appts = Appointment.query.filter_by(patient_id=patient.id).all()

    result = []
    for a in appts:
        if a.status == "Booked":
            result.append({
                "date": a.date,
                "time": a.time,
                "doctor_id": a.doctor_id,
                "status": a.status
            })

    return {"upcoming": result}


# -----------------------------------
# PAST APPOINTMENTS + TREATMENT
# -----------------------------------
@patient_bp.route("/appointments/past", methods=["GET"])
@jwt_required()
def past_appointments():
    if not is_patient():
        return {"error": "Patient only"}, 403

    user = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user["id"]).first()

    appts = Appointment.query.filter_by(patient_id=patient.id).all()

    result = []
    for a in appts:
        if a.status == "Completed":
            t = a.treatment
            result.append({
                "date": a.date,
                "time": a.time,
                "doctor_id": a.doctor_id,
                "diagnosis": t.diagnosis if t else "",
                "prescription": t.prescription if t else "",
                "notes": t.notes if t else ""
            })

    return {"past": result}, 200


# -----------------------------------
# UPDATE PROFILE
# -----------------------------------
@patient_bp.route("/profile", methods=["PUT"])
@jwt_required()
def update_profile():
    if not is_patient():
        return {"error": "Patient only"}, 403

    data = request.get_json()
    user_data = get_jwt_identity()

    user = User.query.get(user_data["id"])
    patient = Patient.query.filter_by(user_id=user_data["id"]).first()

    user.email = data.get("email", user.email)
    user.phone = data.get("phone", user.phone)

    patient.age = data.get("age", patient.age)
    patient.gender = data.get("gender", patient.gender)
    patient.address = data.get("address", patient.address)

    db.session.commit()

    return {"message": "Profile updated"}, 200


# -----------------------------------
# TRIGGER CSV EXPORT (ASYNC)
# -----------------------------------
@patient_bp.route("/export-history", methods=["POST"])
@jwt_required()
def trigger_export_history():
    if not is_patient():
        return {"error": "Patient only"}, 403
    
    from backend.utils.celery_tasks import export_treatment_csv

    user_data = get_jwt_identity()
   
    task = export_treatment_csv.delay(user_data["id"])

    return {
        "message": "Export started",
        "task_id": task.id
    }, 202


# -----------------------------------
# CHECK EXPORT STATUS
# -----------------------------------
@patient_bp.route("/export-status/<task_id>", methods=["GET"])
@jwt_required()
def export_status(task_id):
    if not is_patient():
        return {"error": "Patient only"}, 403
    
    from backend.celery_app import celery
        # lazy import
    from celery.result import AsyncResult
    from celery.exceptions import NotRegistered

    result = AsyncResult(task_id, app=celery)

    if isinstance(result.result, NotRegistered):
        return {
            "task_id": task_id,
            "state": "FAILURE",
            "error": "Task not registered or worker not running"
        }, 500

    return {
        "task_id": task_id,
        "state": result.state,
        "result": str(result.result) if result.ready() else None
    }, 200
