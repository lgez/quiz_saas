from flask import Blueprint, request, jsonify
from .. import db
from ..models.user import User
from ..models.tenant import Tenant
from flask_jwt_extended import (
    create_access_token, jwt_required, get_jwt_identity
)
from datetime import timedelta

auth_bp = Blueprint("auth_bp", __name__)

# ------------------------------
# REGISTER
# ------------------------------
@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role", "student")
    tenant_name = data.get("tenant", "default")

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Invalid credential"}), 400

    tenant = Tenant.query.filter_by(name=tenant_name).first()
    if not tenant:
        tenant = Tenant(name=tenant_name)
        db.session.add(tenant)
        db.session.commit()

    user = User(name=name, email=email, role=role, tenant_id=tenant.id)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({"message": "User registered successfully"}), 201


# ------------------------------
# LOGIN
# ------------------------------
@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid credentials"}), 401

    # ✅ FIXED: identity must be a string or int
    token = create_access_token(
        identity=str(user.id),
        expires_delta=timedelta(hours=1)  # optional: 1-hour token
    )

    return jsonify({
        "token": token,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role
        }
    }), 200


# ------------------------------
# GET PROFILE (/me)
# ------------------------------
@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def get_profile():
    current_user_id = get_jwt_identity()  # this returns the ID (as str)
    user = User.query.get(int(current_user_id))  # convert to int for query

    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify({
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role
    }), 200
