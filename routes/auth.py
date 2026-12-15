"""Authentication blueprint handling registration, login, demo login, logout, and account settings."""

import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import get_db, create_user, get_user_by_email, get_user_by_id, update_user_password, update_user_profile
from utils.helpers import login_required
from config import Config

auth_bp = Blueprint('auth', __name__)

EMAIL_REGEX = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'


def _validate_registration_input(name, email, password, confirm_password):
    """Validate registration fields and return an error message or None."""
    if not name or not email or not password:
        return 'All fields are required.'
    if not re.match(EMAIL_REGEX, email):
        return 'Please enter a valid email address.'
    if len(password) < 6:
        return 'Password must be at least 6 characters long.'
    if password != confirm_password:
        return 'Passwords do not match.'
    return None


def _handle_password_change(user_id, user, db):
    """Validate and update the user's password from the settings form."""
    current_pw = request.form.get('current_password', '')
    new_pw = request.form.get('new_password', '')
    confirm_pw = request.form.get('confirm_password', '')

    if not check_password_hash(user['password_hash'], current_pw):
        flash('Current password is incorrect.', 'error')
    elif len(new_pw) < 6:
        flash('New password must be at least 6 characters.', 'error')
    elif new_pw != confirm_pw:
        flash('New passwords do not match.', 'error')
    else:
        update_user_password(user_id, generate_password_hash(new_pw), db)
        flash('Password changed successfully.', 'success')


def _handle_ai_preferences(action):
    """Save OCR engine preference, theme, and optional Gemini API key in the session."""
    session['theme'] = request.form.get('theme', session.get('theme', 'light'))
    session['ocr_pref'] = request.form.get('ocr_preference', session.get('ocr_pref', 'auto'))
    gemini_key = request.form.get('gemini_api_key', '').strip()

    if gemini_key:
        session['gemini_api_key'] = gemini_key
        flash('AI Vision connected successfully! High-accuracy handwriting transcription is active.', 'success')
    elif action == 'ai_settings' and request.form.get('clear_key'):
        session.pop('gemini_api_key', None)
        flash('Gemini API key cleared. System will use local OCR engine.', 'info')
    else:
        flash('Preferences saved.', 'success')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Register a new student account and log the user in."""
    if session.get('user_id'):
        return redirect(url_for('notes.dashboard'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        error = _validate_registration_input(name, email, password, confirm_password)
        if error:
            flash(error, 'error')
            return render_template('register.html', name=name, email=email)

        db = get_db()
        if get_user_by_email(email, db):
            flash('An account with this email already exists. Please log in.', 'warning')
            return redirect(url_for('auth.login', email=email))

        user_id = create_user(name, email, generate_password_hash(password), db)
        session['user_id'] = user_id
        session['user_name'] = name
        session['user_email'] = email
        flash('Registration successful! Welcome to SmartNotes.', 'success')
        return redirect(url_for('notes.dashboard'))

    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Authenticate a user via credentials or one-click demo login."""
    if session.get('user_id'):
        return redirect(url_for('notes.dashboard'))

    prefill_email = request.args.get('email', '')

    if request.method == 'POST':
        if request.form.get('is_demo') == '1':
            email = Config.DEMO_EMAIL
            password = Config.DEMO_PASSWORD
        else:
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')

        if not email or not password:
            flash('Please provide both email and password.', 'error')
            return render_template('login.html', email=email)

        db = get_db()
        user = get_user_by_email(email, db)

        if not user or not check_password_hash(user['password_hash'], password):
            flash('Invalid email or password. Please try again.', 'error')
            return render_template('login.html', email=email)

        session['user_id'] = user['id']
        session['user_name'] = user['name']
        session['user_email'] = user['email']

        next_page = request.args.get('next')
        # Guard against open redirects to external URLs
        if next_page and not next_page.startswith('http'):
            return redirect(next_page)
        return redirect(url_for('notes.dashboard'))

    return render_template('login.html', email=prefill_email, demo_email=Config.DEMO_EMAIL, demo_pw=Config.DEMO_PASSWORD)


@auth_bp.route('/logout')
def logout():
    """Clear the active session and redirect to the login page."""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """Manage user profile, password updates, and OCR engine preferences."""
    user_id = session['user_id']
    db = get_db()
    user = get_user_by_id(user_id, db)

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'profile':
            name = request.form.get('name', '').strip()
            if not name:
                flash('Name cannot be empty.', 'error')
            else:
                update_user_profile(user_id, name, db)
                session['user_name'] = name
                flash('Profile updated successfully.', 'success')
        elif action == 'password':
            _handle_password_change(user_id, user, db)
        elif action in ('preferences', 'ai_settings'):
            _handle_ai_preferences(action)

        return redirect(url_for('auth.settings'))

    return render_template('settings.html', user=user)
