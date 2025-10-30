from datetime import datetime, date, time
from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


class TimestampMixin:
	created_at = db.Column(db.DateTime, default=datetime.utcnow)
	updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Patient(db.Model, TimestampMixin):
	__tablename__ = "patients"

	id = db.Column(db.Integer, primary_key=True)
	name = db.Column(db.String(120), nullable=False)
	phone = db.Column(db.String(32), nullable=False, index=True)
	date_of_birth = db.Column(db.Date, nullable=False)
	address = db.Column(db.String(255), nullable=True)
	id_number = db.Column(db.String(64), nullable=True, unique=True)

	appointments = db.relationship("Appointment", back_populates="patient", cascade="all, delete-orphan")
	payments = db.relationship("Payment", back_populates="patient", cascade="all, delete-orphan")


class Doctor(db.Model, TimestampMixin):
	__tablename__ = "doctors"

	id = db.Column(db.Integer, primary_key=True)
	name = db.Column(db.String(120), nullable=False)
	specialization = db.Column(db.String(120), nullable=False)
	room_number = db.Column(db.String(32), nullable=True)
	working_hours = db.Column(db.String(120), nullable=True)

	appointments = db.relationship("Appointment", back_populates="doctor")


class Appointment(db.Model, TimestampMixin):
	__tablename__ = "appointments"

	id = db.Column(db.Integer, primary_key=True)
	patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False, index=True)
	doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False, index=True)
	scheduled_at = db.Column(db.DateTime, nullable=False, index=True)

	status = db.Column(db.String(32), nullable=False, default="Waiting")  # Waiting, In Progress, Completed, Cancelled
	queue_number = db.Column(db.Integer, nullable=True, index=True)

	patient = db.relationship("Patient", back_populates="appointments")
	doctor = db.relationship("Doctor", back_populates="appointments")
	payments = db.relationship("Payment", back_populates="appointment")


class Payment(db.Model, TimestampMixin):
	__tablename__ = "payments"

	id = db.Column(db.Integer, primary_key=True)
	patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False, index=True)
	appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id"), nullable=True)
	amount = db.Column(db.Numeric(10, 2), nullable=False)
	method = db.Column(db.String(32), nullable=False, default="Cash")
	notes = db.Column(db.String(255), nullable=True)
	paid_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

	patient = db.relationship("Patient", back_populates="payments")
	appointment = db.relationship("Appointment", back_populates="payments")


class QueueDisplay(db.Model, TimestampMixin):
	__tablename__ = "queue_display"

	id = db.Column(db.Integer, primary_key=True)
	current_queue_number = db.Column(db.Integer, nullable=True)
	last_called_at = db.Column(db.DateTime, nullable=True)

	@staticmethod
	def get_singleton():
		instance = QueueDisplay.query.first()
		if not instance:
			instance = QueueDisplay(current_queue_number=None)
			db.session.add(instance)
			db.session.commit()
		return instance


def next_queue_number_for_day(the_day: date) -> int:
	start_dt = datetime.combine(the_day, time.min)
	end_dt = datetime.combine(the_day, time.max)
	max_num = db.session.query(db.func.max(Appointment.queue_number)).filter(
		Appointment.scheduled_at >= start_dt,
		Appointment.scheduled_at <= end_dt,
	).scalar()
	return (max_num or 0) + 1
