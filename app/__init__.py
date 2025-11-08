from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from app.config import Config

db = SQLAlchemy()
jwt = JWTManager()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    jwt.init_app(app)
    Migrate(app, db)

    # Register blueprints
    from .routes.auth_routes import auth_bp
    from .routes.quiz_routes import quiz_bp
    from .routes.submission_routes import submission_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(quiz_bp, url_prefix="/api/quizzes")
    app.register_blueprint(submission_bp, url_prefix="/api/submissions")

    return app
