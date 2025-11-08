from flask import Blueprint, request, jsonify
from .. import db
from ..models.quiz import Quiz, Question, Option
from ..models.user import User
from flask_jwt_extended import jwt_required, get_jwt_identity

quiz_bp = Blueprint("quiz_bp", __name__)

# ------------------------------
# GET ALL QUIZZES (Students / Teachers)
# ------------------------------
@quiz_bp.route("/", methods=["GET"])
@jwt_required()
def get_quizzes():
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404

    if user.role == "student":
        quizzes = Quiz.query.filter_by(published=True).all()
    else:
        quizzes = Quiz.query.filter_by(teacher_id=user.id).all()

    result = []
    for q in quizzes:
        result.append({
            "id": q.id,
            "title": q.title,
            "description": q.description,
            "time_limit": q.time_limit,
            "published": q.published,
            "teacher": q.teacher.name if q.teacher else None
        })

    return jsonify(result), 200


# ------------------------------
# GET QUIZ DETAILS (Questions + Options)
# ------------------------------
@quiz_bp.route("/<int:quiz_id>", methods=["GET"])
@jwt_required()
def get_quiz_details(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)

    #  access control here
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)

    if user.role == "student" and not quiz.published:
        return jsonify({"error": "Unauthorized access"}), 403

    if user.role == "teacher" and quiz.teacher_id != user.id:
        return jsonify({"error": "Unauthorized access"}), 403

    # Proceed with response only if access is allowed
    questions_data = []
    for question in quiz.questions:
        questions_data.append({
            "id": question.id,
            "text": question.text,
            "points": question.points,
            "options": [
                {"id": o.id, "text": o.option_text}
                for o in question.options
            ]
        })

    return jsonify({
        "id": quiz.id,
        "title": quiz.title,
        "description": quiz.description,
        "time_limit": quiz.time_limit,
        "questions": questions_data
    }), 200


# ------------------------------
# CREATE QUIZ (Teacher Only)
# ------------------------------
@quiz_bp.route("/", methods=["POST"])
@jwt_required()
def create_quiz():
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404
    if user.role != "teacher":
        return jsonify({"error": "Only teachers can create quizzes"}), 403

    data = request.get_json()
    title = data.get("title")
    description = data.get("description", "")
    time_limit = data.get("time_limit", 10)
    published = data.get("published", False)

    if not title:
        return jsonify({"error": "Title is required"}), 400

    new_quiz = Quiz(
        title=title,
        description=description,
        teacher_id=user.id,
        tenant_id=user.tenant_id,
        time_limit=time_limit,
        published=published
    )

    db.session.add(new_quiz)
    db.session.commit()

    return jsonify({
        "message": "Quiz created successfully",
        "quiz_id": new_quiz.id
    }), 201


# ------------------------------
# ADD QUESTION TO QUIZ (Teacher Only)
# ------------------------------
@quiz_bp.route("/<int:quiz_id>/questions", methods=["POST"])
@jwt_required()
def add_question(quiz_id):
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)

    quiz = Quiz.query.get(quiz_id)
    if not quiz:
        return jsonify({"error": "Quiz not found"}), 404
    if quiz.teacher_id != user.id:
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json()
    text = data.get("text")
    points = data.get("points", 1)

    if not text:
        return jsonify({"error": "Question text is required"}), 400

    new_question = Question(
        text=text,
        points=points,
        quiz_id=quiz_id
    )

    db.session.add(new_question)
    db.session.commit()

    return jsonify({
        "message": "Question added successfully",
        "question_id": new_question.id
    }), 201


# ------------------------------
# ADD OPTION TO QUESTION (Teacher Only)
# ------------------------------
@quiz_bp.route("/<int:quiz_id>/questions/<int:question_id>/options", methods=["POST"])
@jwt_required()
def add_option(quiz_id, question_id):
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)

    quiz = Quiz.query.get(quiz_id)
    question = Question.query.get(question_id)

    if not quiz:
        return jsonify({"error": "Quiz not found"}), 404
    if quiz.teacher_id != user.id:
        return jsonify({"error": "Unauthorized"}), 403
    if not question or question.quiz_id != quiz.id:
        return jsonify({"error": "Question not found in this quiz"}), 404

    data = request.get_json()
    text = data.get("text")
    is_correct = data.get("is_correct", False)

    if not text:
        return jsonify({"error": "Option text is required"}), 400

    new_option = Option(
        option_text=text,
        is_correct=is_correct,
        question_id=question_id
    )

    db.session.add(new_option)
    db.session.commit()

    return jsonify({
        "message": "Option added successfully",
        "option_id": new_option.id
    }), 201

#----------------
# PATCH
#----------------
@quiz_bp.route("/<int:quiz_id>/publish", methods=["PATCH"])
@jwt_required()
def publish_quiz(quiz_id):
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)

    quiz = Quiz.query.get_or_404(quiz_id)

    if user.id != quiz.teacher_id:
        return jsonify({"error": "Unauthorized"}), 403

    quiz.published = True
    db.session.commit()

    return jsonify({"message": "Quiz published"})


@quiz_bp.route("/<int:quiz_id>", methods=["DELETE"])
@jwt_required()
def delete_quiz(quiz_id):
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404

    if user.role != "teacher":
        return jsonify({"error": "Only teachers can delete quizzes"}), 403

    quiz = Quiz.query.get(quiz_id)
    if not quiz:
        return jsonify({"error": "Quiz not found"}), 404

    # Make sure the teacher owns the quiz
    if quiz.teacher_id != user.id:
        return jsonify({"error": "You can only delete your own quizzes"}), 403



    db.session.delete(quiz)
    db.session.commit()

    return jsonify({"message": "Quiz deleted successfully"}), 200


