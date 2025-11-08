from app import db
from datetime import datetime

class Submission(db.Model):
    __tablename__ = "submissions"

    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quizzes.id"))
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    score = db.Column(db.Integer, default=0)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    answers = db.relationship("Answer", backref="submission", cascade="all, delete-orphan")


class Answer(db.Model):
    __tablename__ = "answers"

    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.Integer, db.ForeignKey("submissions.id"))
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"))
    selected_option_id = db.Column(db.Integer, db.ForeignKey("options.id"))
    is_correct = db.Column(db.Boolean, default=False)
