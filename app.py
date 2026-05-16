"""
Dynamic Question Generator – Application Factory (MongoDB version)
"""
import os
from flask import Flask
from werkzeug.security import generate_password_hash

from config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure directories
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Initialise MongoDB
    from extensions import init_app as init_mongo
    init_mongo(app)

    # Create indexes & seed admin
    from database import create_indexes
    create_indexes()
    _seed_admin()

    # Register blueprints
    from blueprints.auth import auth_bp
    from blueprints.teacher import teacher_bp
    from blueprints.student import student_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(teacher_bp)
    app.register_blueprint(student_bp)

    # Backward-compat AI endpoint
    @app.route('/ask_ai', methods=['POST'])
    def ask_ai_root():
        from blueprints.student import ask_ai
        return ask_ai()

    return app


def _seed_admin():
    """Create default admin teacher account if missing."""
    from database import Users
    if not Users.find_by_username('admin'):
        Users.insert({
            'username': 'admin',
            'email': 'admin@dqg.com',
            'password': generate_password_hash('admin123'),
            'role': 'teacher',
        })
        print("Default admin created: username='admin', password='admin123'")


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
