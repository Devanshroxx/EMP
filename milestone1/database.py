import os

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Index, text
from werkzeug.security import generate_password_hash


db = SQLAlchemy()


def create_app(database_url=None):
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url or os.getenv(
        "DATABASE_URL", "sqlite:///examination_management_m1.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    return app


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    department = db.Column(db.String(120))
    examiner_profile = db.relationship(
        "ExaminerProfile", back_populates="user", uselist=False
    )
    examination_slots = db.relationship(
        "ExaminationSlot",
        back_populates="examiner",
        foreign_keys="ExaminationSlot.examiner_id",
    )
    student_bookings = db.relationship(
        "Booking", back_populates="student", foreign_keys="Booking.student_id"
    )
    __table_args__ = (
        db.CheckConstraint(
            "role IN ('Admin', 'Examiner', 'Student')", name="ck_user_role"
        ),
        Index(
            "uq_single_admin",
            "role",
            unique=True,
            sqlite_where=text("role = 'Admin'"),
        ),
    )


class ExaminerProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
    department = db.Column(db.String(120))
    status = db.Column(db.String(20), nullable=False, default="Active")
    user = db.relationship("User", back_populates="examiner_profile")


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    examinations = db.relationship("Examination", back_populates="course")


class Examination(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    exam_type = db.Column(db.String(50), nullable=False)
    duration = db.Column(db.Integer, nullable=False, default=60)
    maximum_marks = db.Column(db.Integer, nullable=False, default=100)
    course = db.relationship("Course", back_populates="examinations")
    rubrics = db.relationship(
        "ExaminationRubric",
        back_populates="examination",
        cascade="all, delete-orphan",
    )
    slots = db.relationship("ExaminationSlot", back_populates="examination")
    bookings = db.relationship("Booking", back_populates="examination")
    __table_args__ = (
        db.CheckConstraint("duration > 0", name="ck_examination_positive_duration"),
        db.CheckConstraint(
            "maximum_marks > 0", name="ck_examination_positive_maximum_marks"
        ),
    )


class ExaminationRubric(db.Model):
    __tablename__ = "examination_rubric"

    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(
        db.Integer, db.ForeignKey("examination.id"), nullable=False
    )
    criterion_name = db.Column(db.String(120), nullable=False)
    maximum_marks = db.Column(db.Integer, nullable=False)
    weightage = db.Column(db.Integer, nullable=False, default=100)
    description = db.Column(db.Text, nullable=False, default="")
    examination = db.relationship("Examination", back_populates="rubrics")
    __table_args__ = (
        db.CheckConstraint("maximum_marks > 0", name="ck_rubric_positive_marks"),
        db.CheckConstraint(
            "weightage BETWEEN 1 AND 100", name="ck_rubric_weightage"
        ),
    )


class ExaminationSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(
        db.Integer, db.ForeignKey("examination.id"), nullable=False
    )
    examiner_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    date = db.Column(db.DateTime, nullable=False)
    start_time = db.Column(db.String(10), nullable=False)
    end_time = db.Column(db.String(10), nullable=False)
    capacity = db.Column(db.Integer, nullable=False, default=1)
    examination = db.relationship("Examination", back_populates="slots")
    examiner = db.relationship(
        "User",
        back_populates="examination_slots",
        foreign_keys=[examiner_id],
    )
    bookings = db.relationship("Booking", back_populates="slot")
    __table_args__ = (
        db.CheckConstraint("capacity >= 1", name="ck_slot_capacity_positive"),
    )


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    slot_id = db.Column(
        db.Integer, db.ForeignKey("examination_slot.id"), nullable=False
    )
    examination_id = db.Column(
        db.Integer, db.ForeignKey("examination.id"), nullable=False
    )
    booking_date = db.Column(
        db.DateTime, nullable=False, server_default=db.func.current_timestamp()
    )
    status = db.Column(db.String(20), nullable=False, default="Booked")
    student = db.relationship(
        "User", back_populates="student_bookings", foreign_keys=[student_id]
    )
    slot = db.relationship("ExaminationSlot", back_populates="bookings")
    examination = db.relationship("Examination", back_populates="bookings")
    __table_args__ = (
        db.CheckConstraint(
            "status IN ('Booked', 'Cancelled', 'Completed')", name="ck_booking_status"
        ),
    )


def seed_admin(email=None, password=None, name=None):
    email = email or os.getenv("ADMIN_EMAIL", "admin@emp.local")
    password = password or os.getenv("ADMIN_PASSWORD", "admin123")
    name = name or os.getenv("ADMIN_NAME", "Portal Administrator")

    existing_admin = User.query.filter_by(role="Admin").first()
    if existing_admin:
        if existing_admin.email != email:
            raise RuntimeError(
                "An Admin already exists with a different email; "
                "set ADMIN_EMAIL to match it."
            )
        return existing_admin, False

    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        raise RuntimeError(
            "ADMIN_EMAIL is already assigned to a non-Admin account."
        )

    admin = User(
        name=name,
        email=email,
        password_hash=generate_password_hash(password),
        role="Admin",
    )
    db.session.add(admin)
    db.session.commit()
    return admin, True
