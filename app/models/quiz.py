from app import db
from datetime import datetime

class Quiz(db.Model):
    __tablename__ = "quizzes"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    tenant_id = db.Column(db.Integer, db.ForeignKey("tenants.id"))
    time_limit = db.Column(db.Integer, default=10)  # in minutes
    published = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    questions = db.relationship("Question", backref="quiz", cascade="all, delete-orphan")
    submissions = db.relationship("Submission", backref="quiz", lazy=True, cascade="all, delete-orphan")


class Question(db.Model):
    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quizzes.id"))
    text = db.Column(db.Text, nullable=False)
    question_type = db.Column(db.String(20), default="mcq")  # mcq, true_false
    points = db.Column(db.Integer, default=1)

    options = db.relationship("Option", backref="question", cascade="all, delete-orphan")


class Option(db.Model):
    __tablename__ = "options"

    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"))
    option_text = db.Column(db.String(255), nullable=False)
    is_correct = db.Column(db.Boolean, default=False)
    answers = db.relationship("Answer", backref="option", cascade="all, delete-orphan")
