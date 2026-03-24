import os
from datetime import datetime, date
from decimal import Decimal

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_wtf import FlaskForm
from wtforms import StringField, DateField, DecimalField, SelectField, TextAreaField, DateTimeLocalField
from wtforms.validators import DataRequired, Length, Optional, NumberRange

from config import Config
from models import db, Patient, Doctor, Appointment, Payment, QueueDisplay, next_queue_number_for_day


BLUE = "#2563eb"


def create_app():
	app = Flask(__name__, instance_relative_config=True, static_folder="static", template_folder="templates")
	app.config.from_object(Config)

	db.init_app(app)

	with app.app_context():
		db.create_all()

	@app.context_processor
	def inject_now():
		return {'today_date': date.today().strftime('%b %d, %Y')}

	register_routes(app)
	return app


class PatientForm(FlaskForm):
	name = StringField("Name", validators=[DataRequired(), Length(max=120)])
	phone = StringField("Phone", validators=[DataRequired(), Length(max=32)])
	date_of_birth = DateField("Date of Birth", validators=[DataRequired()])
	address = StringField("Address", validators=[Optional(), Length(max=255)])
	id_number = StringField("ID Number", validators=[Optional(), Length(max=64)])


class DoctorForm(FlaskForm):
	name = StringField("Name", validators=[DataRequired(), Length(max=120)])
	specialization = StringField("Specialization", validators=[DataRequired(), Length(max=120)])
	room_number = StringField("Room Number", validators=[Optional(), Length(max=32)])
	working_hours = StringField("Working Hours", validators=[Optional(), Length(max=120)])


class AppointmentForm(FlaskForm):
	patient_id = SelectField("Patient", coerce=int, validators=[DataRequired()])
	doctor_id = SelectField("Doctor", coerce=int, validators=[DataRequired()])
	scheduled_at = DateTimeLocalField("Date & Time", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])


class PaymentForm(FlaskForm):
	patient_id = SelectField("Patient", coerce=int, validators=[DataRequired()])
	appointment_id = SelectField("Appointment (optional)", coerce=int, validators=[Optional()], choices=[(0, "-")])
	amount = DecimalField("Amount", places=2, rounding=None, validators=[DataRequired(), NumberRange(min=0)])
	method = SelectField("Method", choices=[("Cash", "Cash"), ("Card", "Card"), ("Transfer", "Bank Transfer")])
	notes = TextAreaField("Notes", validators=[Optional(), Length(max=255)])


def register_routes(app: Flask) -> None:
	@app.route("/")
	def index():
		today = date.today()
		start = datetime.combine(today, datetime.min.time())
		end = datetime.combine(today, datetime.max.time())

		total_patients = Patient.query.count()
		total_appointments_today = Appointment.query.filter(
			Appointment.scheduled_at >= start,
			Appointment.scheduled_at <= end,
		).count()
		revenue_today = db.session.query(db.func.coalesce(db.func.sum(Payment.amount), 0)).filter(
			Payment.paid_at >= start,
			Payment.paid_at <= end,
		).scalar() or 0

		queue_display = QueueDisplay.get_singleton()
		
		# Next appointment today
		next_appt = Appointment.query.filter(
			Appointment.scheduled_at >= datetime.now(),
			Appointment.scheduled_at <= end,
			Appointment.status == "Waiting"
		).order_by(Appointment.scheduled_at.asc()).first()
		
		# Mocking some trends for the "portfolio" look
		# In a real app, these would compare with previous month/day
		patient_trend = "+12%"
		revenue_status = "All cleared"
		
		return render_template(
			"index.html",
			total_patients=total_patients,
			total_appointments_today=total_appointments_today,
			revenue_today=revenue_today,
			current_queue_number=queue_display.current_queue_number,
			next_appt=next_appt,
			patient_trend=patient_trend,
			revenue_status=revenue_status,
			BLUE=BLUE,
		)

	@app.route("/patients")
	def patients_list():
		q = request.args.get("q", "").strip()
		query = Patient.query
		if q:
			like = f"%{q}%"
			query = query.filter(db.or_(Patient.name.ilike(like), Patient.phone.ilike(like), Patient.id_number.ilike(like)))
		patients = query.order_by(Patient.created_at.desc()).all()
		return render_template("patients/list.html", patients=patients, q=q, BLUE=BLUE)

	@app.route("/patients/new", methods=["GET", "POST"])
	def patients_new():
		form = PatientForm()
		if form.validate_on_submit():
			if form.id_number.data:
				existing = Patient.query.filter_by(id_number=form.id_number.data).first()
				if existing:
					flash("A patient with this ID number already exists.", "warning")
					return render_template("patients/form.html", form=form, BLUE=BLUE)
			p = Patient(
				name=form.name.data,
				phone=form.phone.data,
				date_of_birth=form.date_of_birth.data,
				address=form.address.data,
				id_number=form.id_number.data or None,
			)
			db.session.add(p)
			db.session.commit()
			flash("Patient added successfully", "success")
			return redirect(url_for("patients_list"))
		return render_template("patients/form.html", form=form, BLUE=BLUE)

	@app.route("/patients/<int:patient_id>/edit", methods=["GET", "POST"])
	def patients_edit(patient_id: int):
		p = Patient.query.get_or_404(patient_id)
		form = PatientForm(obj=p)
		if form.validate_on_submit():
			if form.id_number.data and form.id_number.data != (p.id_number or None):
				existing = Patient.query.filter_by(id_number=form.id_number.data).first()
				if existing:
					flash("A patient with this ID number already exists.", "warning")
					return render_template("patients/form.html", form=form, BLUE=BLUE)
			form.populate_obj(p)
			if not form.id_number.data:
				p.id_number = None
			db.session.commit()
			flash("Patient updated", "success")
			return redirect(url_for("patients_list"))
		return render_template("patients/form.html", form=form, BLUE=BLUE)

	@app.route("/patients/<int:patient_id>/delete", methods=["POST"])
	def patients_delete(patient_id: int):
		p = Patient.query.get_or_404(patient_id)
		db.session.delete(p)
		db.session.commit()
		flash("Patient deleted", "info")
		return redirect(url_for("patients_list"))

	# Doctors
	@app.route("/doctors")
	def doctors_list():
		q = request.args.get("q", "").strip()
		query = Doctor.query
		if q:
			like = f"%{q}%"
			query = query.filter(db.or_(Doctor.name.ilike(like), Doctor.specialization.ilike(like)))
		doctors = query.order_by(Doctor.name.asc()).all()
		return render_template("doctors/list.html", doctors=doctors, q=q, BLUE=BLUE)

	@app.route("/doctors/new", methods=["GET", "POST"])
	def doctors_new():
		form = DoctorForm()
		if form.validate_on_submit():
			d = Doctor(
				name=form.name.data,
				specialization=form.specialization.data,
				room_number=form.room_number.data,
				working_hours=form.working_hours.data,
			)
			db.session.add(d)
			db.session.commit()
			flash("Doctor added", "success")
			return redirect(url_for("doctors_list"))
		return render_template("doctors/form.html", form=form, BLUE=BLUE)

	@app.route("/doctors/<int:doctor_id>/edit", methods=["GET", "POST"])
	def doctors_edit(doctor_id: int):
		d = Doctor.query.get_or_404(doctor_id)
		form = DoctorForm(obj=d)
		if form.validate_on_submit():
			form.populate_obj(d)
			db.session.commit()
			flash("Doctor updated", "success")
			return redirect(url_for("doctors_list"))
		return render_template("doctors/form.html", form=form, BLUE=BLUE)

	@app.route("/doctors/<int:doctor_id>/schedule")
	def doctor_schedule(doctor_id: int):
		d = Doctor.query.get_or_404(doctor_id)
		today = date.today()
		start = datetime.combine(today, datetime.min.time())
		end = datetime.combine(today, datetime.max.time())
		appts = Appointment.query.filter(
			Appointment.doctor_id == doctor_id,
			Appointment.scheduled_at >= start,
			Appointment.scheduled_at <= end,
		).order_by(Appointment.scheduled_at.asc()).all()
		return render_template("doctors/schedule.html", doctor=d, appointments=appts, BLUE=BLUE)

	@app.route("/doctors/<int:doctor_id>/delete", methods=["POST"])
	def doctors_delete(doctor_id: int):
		d = Doctor.query.get_or_404(doctor_id)
		db.session.delete(d)
		db.session.commit()
		flash("Doctor deleted", "info")
		return redirect(url_for("doctors_list"))

	# Appointments
	@app.route("/appointments/today")
	def appointments_today():
		q = request.args.get("q", "").strip()
		today = date.today()
		start = datetime.combine(today, datetime.min.time())
		end = datetime.combine(today, datetime.max.time())
		
		query = Appointment.query.filter(
			Appointment.scheduled_at >= start,
			Appointment.scheduled_at <= end,
		)
		
		if q:
			like = f"%{q}%"
			query = query.join(Patient).filter(Patient.name.ilike(like))
			
		appts = query.order_by(Appointment.scheduled_at.asc()).all()
		doctors = Doctor.query.order_by(Doctor.name.asc()).all()
		return render_template("appointments/list_today.html", appointments=appts, doctors=doctors, q=q, BLUE=BLUE)

	@app.route("/appointments/new", methods=["GET", "POST"])
	def appointments_new():
		form = AppointmentForm()
		form.patient_id.choices = [(p.id, f"{p.name} ({p.phone})") for p in Patient.query.order_by(Patient.name.asc()).all()]
		form.doctor_id.choices = [(d.id, f"Dr. {d.name} - {d.specialization}") for d in Doctor.query.order_by(Doctor.name.asc()).all()]
		if form.validate_on_submit():
			qnum = next_queue_number_for_day(form.scheduled_at.data.date())
			a = Appointment(
				patient_id=form.patient_id.data,
				doctor_id=form.doctor_id.data,
				scheduled_at=form.scheduled_at.data,
				status="Waiting",
				queue_number=qnum,
			)
			db.session.add(a)
			db.session.commit()
			flash(f"Appointment created with queue number {qnum}", "success")
			return redirect(url_for("appointments_today"))
		return render_template("appointments/form.html", form=form, BLUE=BLUE)

	@app.route("/appointments/<int:appointment_id>/status", methods=["POST"])
	def appointment_update_status(appointment_id: int):
		a = Appointment.query.get_or_404(appointment_id)
		status = request.form.get("status")
		if status not in {"Waiting", "In Progress", "Completed", "Cancelled"}:
			flash("Invalid status", "warning")
			return redirect(url_for("appointments_today"))
		a.status = status
		db.session.commit()
		flash("Appointment status updated", "success")
		return redirect(url_for("appointments_today"))

	@app.route("/appointments/<int:appointment_id>/delete", methods=["POST"])
	def appointments_delete(appointment_id: int):
		a = Appointment.query.get_or_404(appointment_id)
		db.session.delete(a)
		db.session.commit()
		flash("Appointment deleted", "info")
		return redirect(url_for("appointments_today"))

	# Queue controls
	@app.route("/queue/call-next", methods=["POST"])
	def queue_call_next():
		today = date.today()
		start = datetime.combine(today, datetime.min.time())
		end = datetime.combine(today, datetime.max.time())
		next_appt = Appointment.query.filter(
			Appointment.scheduled_at >= start,
			Appointment.scheduled_at <= end,
			Appointment.status == "Waiting",
		).order_by(Appointment.queue_number.asc()).first()
		if not next_appt:
			flash("No waiting patients.", "info")
			return redirect(url_for("appointments_today"))
		next_appt.status = "In Progress"
		qd = QueueDisplay.get_singleton()
		qd.current_queue_number = next_appt.queue_number
		qd.last_called_at = datetime.utcnow()
		db.session.commit()
		flash(f"Calling queue number {qd.current_queue_number}", "success")
		return redirect(url_for("appointments_today"))

	@app.route("/queue/display")
	def queue_display():
		qd = QueueDisplay.get_singleton()
		return render_template("queue/display.html", current_queue_number=qd.current_queue_number, BLUE=BLUE)

	@app.route("/api/queue/current")
	def api_queue_current():
		qd = QueueDisplay.get_singleton()
		return jsonify({"current_queue_number": qd.current_queue_number, "last_called_at": qd.last_called_at.isoformat() if qd.last_called_at else None})

	# Analytics
	@app.route("/api/analytics/inflow")
	def api_analytics_inflow():
		from datetime import timedelta
		labels = []
		data = []
		for i in range(6, -1, -1):
			d = date.today() - timedelta(days=i)
			labels.append(d.strftime('%a'))
			start = datetime.combine(d, datetime.min.time())
			end = datetime.combine(d, datetime.max.time())
			count = Appointment.query.filter(Appointment.scheduled_at >= start, Appointment.scheduled_at <= end).count()
			data.append(count)
		return jsonify({"labels": labels, "data": data})

	@app.route("/api/analytics/departments")
	def api_analytics_departments():
		results = db.session.query(Doctor.specialization, db.func.count(Appointment.id)).join(Appointment).group_by(Doctor.specialization).all()
		labels = [r[0] for r in results]
		data = [r[1] for r in results]
		return jsonify({"labels": labels, "data": data})

	# Payments
	@app.route("/billing/payments")
	def payments_list():
		payments = Payment.query.order_by(Payment.paid_at.desc()).all()
		return render_template("billing/list.html", payments=payments, BLUE=BLUE)

	@app.route("/billing/new", methods=["GET", "POST"])
	def billing_new():
		form = PaymentForm()
		patients = Patient.query.order_by(Patient.name.asc()).all()
		form.patient_id.choices = [(p.id, f"{p.name} ({p.phone})") for p in patients]
		appt_choices = [(0, "-")] + [(a.id, f"{a.scheduled_at.strftime('%Y-%m-%d %H:%M')} - Q{a.queue_number}") for a in Appointment.query.order_by(Appointment.scheduled_at.desc()).limit(100).all()]
		form.appointment_id.choices = appt_choices
		if form.validate_on_submit():
			appt_id = form.appointment_id.data or 0
			pmt = Payment(
				patient_id=form.patient_id.data,
				appointment_id=(appt_id if appt_id != 0 else None),
				amount=Decimal(str(form.amount.data)),
				method=form.method.data,
				notes=form.notes.data,
				paid_at=datetime.utcnow(),
			)
			db.session.add(pmt)
			db.session.commit()
			flash("Payment recorded", "success")
			return redirect(url_for("payments_list"))
		return render_template("billing/form.html", form=form, BLUE=BLUE)

	@app.route("/billing/receipt/<int:payment_id>")
	def billing_receipt(payment_id: int):
		pmt = Payment.query.get_or_404(payment_id)
		return render_template("billing/receipt.html", payment=pmt, BLUE=BLUE)

	@app.route("/reports/daily-revenue")
	def daily_revenue():
		today = date.today()
		start = datetime.combine(today, datetime.min.time())
		end = datetime.combine(today, datetime.max.time())
		total = db.session.query(db.func.coalesce(db.func.sum(Payment.amount), 0)).filter(
			Payment.paid_at >= start,
			Payment.paid_at <= end,
		).scalar() or 0
		return render_template("billing/daily_revenue.html", total=total, today=today, BLUE=BLUE)


app = create_app()


if __name__ == "__main__":
	app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
