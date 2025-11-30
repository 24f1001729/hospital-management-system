from datetime import date, datetime, timedelta
import csv
import os

from backend.celery_app import celery

from backend.database import db
from backend.models.appointment import Appointment
from backend.models.patient import Patient
from backend.models.doctor import Doctor
from backend.models.treatment import Treatment
from backend.models.user import User
from backend.models.department import Department
from celery.utils.log import get_task_logger


logger = get_task_logger(__name__)

# Dummy "send" function: you can later replace with email / SMS / GChat webhook
def send_message(to, subject, body):
    print(f"=== SEND MESSAGE ===\nTo: {to}\nSubject: {subject}\n{body}\n")


# -------------------------------------------------------
# 1) DAILY REMINDERS – for patients with today's visits
# -------------------------------------------------------
@celery.task(name="utils.celery_tasks.send_daily_reminders")
def send_daily_reminders():
    today_str = date.today().strftime("%Y-%m-%d")

    logger.info("your message here")

    appointments = Appointment.query.filter_by(
        date=today_str,
        status="Booked"
    ).all()

    for appt in appointments:
        patient = Patient.query.get(appt.patient_id)
        if not patient:
            continue
        user = patient.user  # via relationship

        subject = "Hospital Appointment Reminder"
        body = (
            f"Dear {user.username},\n"
            f"This is a reminder for your appointment on {appt.date} at {appt.time} "
            f"with doctor ID {appt.doctor_id}.\n"
        )

        # Here you would actually call email / SMS / GChat webhook
        send_message(user.email or "no-email", subject, body)

    return f"Processed {len(appointments)} appointments for reminders."


# # ---------------------------------------------------------------------
# # 2) MONTHLY DOCTOR REPORT – summary of last month's appointments
# # ---------------------------------------------------------------------
@celery.task(name="utils.celery_tasks.send_monthly_doctor_reports")
def send_monthly_doctor_reports():
    today = date.today()
    # previous month calculation
    first_of_this_month = date(today.year, today.month, 1)
    last_month_last_day = first_of_this_month - timedelta(days=1)
    last_month_first_day = date(last_month_last_day.year, last_month_last_day.month, 1)

    # convert to strings (assuming Appointment.date is string)
    start_str = last_month_first_day.strftime("%Y-%m-%d")
    end_str = last_month_last_day.strftime("%Y-%m-%d")

    doctors = Doctor.query.all()
    for doc in doctors:
        # appointments for this doctor in last month
        appts = Appointment.query.filter(
            Appointment.doctor_id == doc.id,
            Appointment.date >= start_str,
            Appointment.date <= end_str
        ).all()

        if not appts:
            continue

        # Build a simple HTML report
        html_lines = [
            f"<h2>Monthly Report for Dr. {doc.user.username}</h2>",
            f"<p>Period: {start_str} to {end_str}</p>",
            "<table border='1' cellpadding='4'><tr>"
            "<th>Date</th><th>Time</th><th>Patient</th>"
            "<th>Diagnosis</th><th>Prescription</th></tr>"
        ]

        for a in appts:
            t = a.treatment
            patient_name = a.patient.user.username if a.patient and a.patient.user else "Unknown"
            html_lines.append(
                "<tr>"
                f"<td>{a.date}</td>"
                f"<td>{a.time}</td>"
                f"<td>{patient_name}</td>"
                f"<td>{t.diagnosis if t else ''}</td>"
                f"<td>{t.prescription if t else ''}</td>"
                "</tr>"
            )

        html_lines.append("</table>")
        report_html = "\n".join(html_lines)

        subject = "Your Monthly Activity Report"
        # Here you'd send HTML email; for now we just print
        send_message(doc.user.email or "no-email", subject, report_html)

    return "Monthly reports generated."


# ---------------------------------------------------------------------
# 3) USER-TRIGGERED CSV EXPORT – patient treatment history
# ---------------------------------------------------------------------
@celery.task(name="utils.celery_tasks.export_treatment_csv")
def export_treatment_csv(patient_user_id):
    """
    Export all treatments for this patient (by user_id) to CSV.
    Returns the file path when done.
    """

    patient = Patient.query.filter_by(user_id=patient_user_id).first()
    if not patient:
        return "No patient found"

    appts = Appointment.query.filter_by(patient_id=patient.id).all()

    os.makedirs("exports", exist_ok=True)
    filename = f"patient_{patient.id}_history.csv"
    filepath = os.path.join("exports", filename)

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Appointment ID",
            "Appointment Date",
            "Time",
            "Doctor ID",
            "Doctor Name",
            "Diagnosis",
            "Prescription",
            "Notes"
        ])

        for a in appts:
            t = a.treatment
            doctor_name = a.doctor.user.username if a.doctor and a.doctor.user else "Unknown"

            writer.writerow([
                a.id,
                a.date,
                a.time,
                a.doctor_id,
                doctor_name,
                t.diagnosis if t else "",
                t.prescription if t else "",
                t.notes if t else "",
            ])

    # In a real app you might email this file or upload somewhere.
    # For now, just log it.
    print(f"Exported CSV for patient {patient.id} -> {filepath}")
    return filepath
