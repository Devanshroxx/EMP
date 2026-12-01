import unittest
from datetime import datetime

from . import (
    Booking,
    Course,
    Examination,
    ExaminationRubric,
    ExaminationSlot,
    ExaminerProfile,
    User,
    create_app,
    db,
    seed_admin,
)


class MilestoneOneDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app("sqlite://")
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def test_seed_admin_is_idempotent_and_password_is_hashed(self):
        admin, created = seed_admin("admin@test.local", "test-password")
        existing, created_again = seed_admin("admin@test.local", "test-password")

        self.assertTrue(created)
        self.assertFalse(created_again)
        self.assertEqual(admin.id, existing.id)
        self.assertNotEqual(admin.password_hash, "test-password")
        self.assertEqual(User.query.filter_by(role="Admin").count(), 1)

    def test_required_model_relationships_persist(self):
        examiner = User(name="Examiner", email="examiner@test.local",
                        password_hash="hash", role="Examiner")
        student = User(name="Student", email="student@test.local",
                       password_hash="hash", role="Student")
        examiner.examiner_profile = ExaminerProfile(department="Science")
        course = Course(code="SCI101", name="Science")
        exam = Examination(name="Oral exam", exam_type="Oral", course=course)
        exam.rubrics.append(
            ExaminationRubric(criterion_name="Knowledge", maximum_marks=20)
        )
        slot = ExaminationSlot(
            examination=exam,
            examiner=examiner,
            date=datetime(2026, 1, 1),
            start_time="09:00",
            end_time="10:00",
        )
        booking = Booking(student=student, slot=slot, examination=exam)

        db.session.add_all([examiner, student, course, booking])
        db.session.commit()

        saved_booking = db.session.get(Booking, booking.id)
        self.assertEqual(saved_booking.student.email, "student@test.local")
        self.assertEqual(saved_booking.slot.examiner.email, "examiner@test.local")
        self.assertEqual(saved_booking.slot.examination.course.code, "SCI101")
        self.assertEqual(saved_booking.slot.examination.rubrics[0].criterion_name,
                         "Knowledge")
        self.assertEqual(examiner.examiner_profile.department, "Science")


if __name__ == "__main__":
    unittest.main()
