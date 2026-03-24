from datetime import datetime, timedelta, date, time
from app import app
from models import db, Patient, Doctor, Appointment, Payment, next_queue_number_for_day


def run():
	with app.app_context():
		db.drop_all()
		db.create_all()

		# Patients
		patients = [
			Patient(name="John Doe", phone="+1 555-0100", date_of_birth=date(1990, 5, 14), address="123 Main St", id_number="ID1001"),
			Patient(name="Jane Smith", phone="+1 555-0101", date_of_birth=date(1985, 9, 1), address="456 Oak Ave", id_number="ID1002"),
			Patient(name="Michael Johnson", phone="+1 555-0102", date_of_birth=date(1978, 2, 20), address="789 Pine Rd", id_number="ID1003"),
		]
		db.session.add_all(patients)

		# Doctors
		doctors = [
			Doctor(name="Emily Brown", specialization="General Medicine", room_number="101", working_hours="9:00 - 17:00"),
			Doctor(name="William Davis", specialization="Pediatrics", room_number="102", working_hours="10:00 - 18:00"),
			Doctor(name="Olivia Wilson", specialization="Cardiology", room_number="201", working_hours="8:00 - 16:00"),
		]
		db.session.add_all(doctors)
		db.session.commit()

		# Appointments (Last 7 days)
		import random
		appts = []
		for i in range(7, -1, -1):
			d = date.today() - timedelta(days=i)
			num_appts = random.randint(3, 10)
			for j in range(num_appts):
				h = random.randint(9, 16)
				m = random.choice([0, 15, 30, 45])
				sched = datetime.combine(d, time(h, m))
				qnum = next_queue_number_for_day(d)
				appts.append(Appointment(
					patient_id=patients[j % len(patients)].id,
					doctor_id=doctors[j % len(doctors)].id,
					scheduled_at=sched,
					status="Completed" if i > 0 else "Waiting",
					queue_number=qnum,
				))
		db.session.add_all(appts)
		db.session.commit()

		# Payments
		pmt = Payment(
			patient_id=patients[0].id,
			appointment_id=appts[0].id,
			amount=50.00,
			method="Cash",
			notes="Consultation fee",
			paid_at=datetime.utcnow(),
		)
		db.session.add(pmt)
		db.session.commit()
		print("Seed complete.")


if __name__ == "__main__":
	run()
