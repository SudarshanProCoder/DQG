"""
Auth blueprint – login, register, logout (MongoDB version).
"""
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, session,
)
from werkzeug.security import generate_password_hash, check_password_hash

from database import Users

auth_bp = Blueprint('auth', __name__)


def _verify_password(stored_hash, password):
    """Verify password against Werkzeug or bcrypt hash (mobile compat)."""
    if stored_hash.startswith('$2a$') or stored_hash.startswith('$2b$'):
        try:
            import bcrypt
            return bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8'))
        except ImportError:
            return False
    return check_password_hash(stored_hash, password)


@auth_bp.route('/')
def index():
    if 'user_id' in session:
        if session.get('role') == 'teacher':
            return redirect(url_for('teacher.teacher_dashboard'))
        return redirect(url_for('student.student_dashboard'))
    return render_template('index.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = Users.find_by_username(username)
        if user and _verify_password(user.password, password):
            session['user_id'] = user.id          # str(ObjectId)
            session['username'] = user.username
            session['role'] = user.role

            if user.role == 'teacher':
                return redirect(url_for('teacher.teacher_dashboard'))
            return redirect(url_for('student.student_dashboard'))

        flash('Invalid username or password', 'error')
    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', 'student')

        if Users.find_by_username(username):
            flash('Username already exists', 'error')
            return redirect(url_for('auth.register'))
        if Users.find_by_email(email):
            flash('Email already registered', 'error')
            return redirect(url_for('auth.register'))

        Users.insert({
            'username': username,
            'email': email,
            'password': generate_password_hash(password),
            'role': role,
        })
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html')


@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('auth.login'))
