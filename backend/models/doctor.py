from backend.database import db

class Doctor(db.Model):
    __tablename__ = "doctors"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))

    experience = db.Column(db.String(100))
    availability = db.Column(db.Text)  # Store 7 days JSON text

    # relationships
    appointments = db.relationship("Appointment", backref="doctor", lazy=True)
