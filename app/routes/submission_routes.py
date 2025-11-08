from flask import Blueprint, request, jsonify
from .. import db
from ..models.submission import Submission, Answer
from ..models.quiz import Quiz, Question, Option
from ..models.user import User
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime

submission_bp = Blueprint("submission_bp", __name__)

# ------------------------------
# SUBMIT QUIZ ANSWERS (Student)
# ------------------------------
@submission_bp.route("/", methods=["POST"])
@jwt_required()
def submit_quiz():
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404
    if user.role != "student":
        return jsonify({"error": "Only students can submit quizzes"}), 403

    data = request.get_json()
    quiz_id = data.get("quiz_id")
    answers = data.get("answers", [])  # [{"question_id":1, "option_id":3}, ...]

    quiz = Quiz.query.get(quiz_id)
    if not quiz:
        return jsonify({"error": "Quiz not found"}), 404

    # Prevent double submission
    existing = Submission.query.filter_by(quiz_id=quiz_id, student_id=user.id).first()
    if existing:
        return jsonify({"error": "You already submitted this quiz"}), 400

    total_score = 0
    submission = Submission(
        quiz_id=quiz.id,
        student_id=user.id,
        submitted_at=datetime.utcnow(),
        score=0
    )
    db.session.add(submission)
    db.session.commit()

    # Evaluate answers
    for a in answers:
        question = Question.query.get(a.get("question_id"))
        selected_option = Option.query.get(a.get("option_id"))

        if not question or not selected_option:
            continue  # skip invalid answers

        is_correct = selected_option.is_correct
        if is_correct:
            total_score += question.points

        db.session.add(Answer(
            submission_id=submission.id,
            question_id=question.id,
            selected_option_id=selected_option.id,
            is_correct=is_correct
        ))

    submission.score = total_score
    db.session.commit()

    return jsonify({
        "message": "Quiz submitted successfully",
        "score": total_score
    }), 201


# ------------------------------
# VIEW MY SUBMISSIONS (Student)
# ------------------------------
@submission_bp.route("/me", methods=["GET"])
@jwt_required()
def get_my_submissions():
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404
    if user.role != "student":
        return jsonify({"error": "Only students can view their submissions"}), 403

    submissions = Submission.query.filter_by(student_id=user.id).all()
    result = []

    for s in submissions:
        result.append({
            "quiz": s.quiz.title if s.quiz else None,
            "score": s.score,
            "submitted_at": s.submitted_at.strftime("%Y-%m-%d %H:%M")
        })

    return jsonify(result), 200


# ------------------------------
# VIEW ALL SUBMISSIONS (Teacher)
# ------------------------------
@submission_bp.route("/quiz/<int:quiz_id>", methods=["GET"])
@jwt_required()
def get_quiz_submissions(quiz_id):
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404
    if user.role != "teacher":
        return jsonify({"error": "Only teachers can view submissions"}), 403

    quiz = Quiz.query.get(quiz_id)
    if not quiz or quiz.teacher_id != user.id:
        return jsonify({"error": "Quiz not found or unauthorized"}), 404

    submissions = Submission.query.filter_by(quiz_id=quiz_id).all()
    result = []

    for s in submissions:
        result.append({
            "student": s.student.name if s.student else None,
            "score": s.score,
            "submitted_at": s.submitted_at.strftime("%Y-%m-%d %H:%M")
        })

    return jsonify(result), 200
