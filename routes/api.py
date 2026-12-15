"""REST API blueprint providing JSON endpoints for authentication, notes CRUD, search, and analytics."""

from flask import Blueprint, request, jsonify, session
from werkzeug.security import check_password_hash
from database.db import (
    get_db, get_user_by_email,
    get_user_notes, get_note_by_id, create_note, update_note, delete_note,
    get_analytics_stats
)
from utils.helpers import login_required

api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/auth/login', methods=['POST'])
def api_login():
    """Authenticate a user via JSON credentials and create a session."""
    data = request.get_json() or {}
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not email or not password:
        return jsonify({'success': False, 'error': 'Email and password required'}), 400

    db = get_db()
    user = get_user_by_email(email, db)
    if not user or not check_password_hash(user['password_hash'], password):
        return jsonify({'success': False, 'error': 'Invalid credentials'}), 401

    session['user_id'] = user['id']
    session['user_name'] = user['name']
    session['user_email'] = user['email']

    return jsonify({
        'success': True,
        'user': {'id': user['id'], 'name': user['name'], 'email': user['email']}
    })


@api_bp.route('/notes', methods=['GET'])
@login_required
def api_get_notes():
    """Return all notes for the logged-in user with optional filters."""
    user_id = session['user_id']
    subject = request.args.get('subject')
    date_filter = request.args.get('date')
    search = request.args.get('q')

    notes = get_user_notes(user_id, search=search, subject=subject, date_filter=date_filter)
    return jsonify({'success': True, 'count': len(notes), 'notes': notes})


@api_bp.route('/notes/<int:note_id>', methods=['GET'])
@login_required
def api_get_note(note_id):
    """Fetch a single note owned by the logged-in user."""
    user_id = session['user_id']
    note = get_note_by_id(note_id, user_id)
    if not note:
        return jsonify({'success': False, 'error': 'Note not found'}), 404
    return jsonify({'success': True, 'note': note})


@api_bp.route('/notes', methods=['POST'])
@login_required
def api_create_note():
    """Create a new note from a JSON payload."""
    user_id = session['user_id']
    data = request.get_json() or {}
    title = data.get('title', '').strip()
    text = data.get('extracted_text', '').strip()

    if not title or not text:
        return jsonify({'success': False, 'error': 'Title and text are required'}), 400

    note_id = create_note(
        user_id=user_id,
        title=title,
        subject=data.get('subject', 'Other'),
        topic=data.get('topic', ''),
        original_image_path=data.get('original_image_path'),
        processed_image_path=data.get('processed_image_path'),
        extracted_text=text,
        ocr_confidence=data.get('ocr_confidence', 0.0),
        tags=data.get('tags', [])
    )
    return jsonify({'success': True, 'note_id': note_id}), 201


@api_bp.route('/notes/<int:note_id>', methods=['PUT'])
@login_required
def api_update_note(note_id):
    """Update an existing note owned by the logged-in user."""
    user_id = session['user_id']
    data = request.get_json() or {}
    title = data.get('title', '').strip()
    text = data.get('extracted_text', '').strip()

    if not title or not text:
        return jsonify({'success': False, 'error': 'Title and text are required'}), 400

    updated = update_note(
        note_id=note_id,
        user_id=user_id,
        title=title,
        subject=data.get('subject', 'Other'),
        topic=data.get('topic', ''),
        extracted_text=text,
        tags=data.get('tags', [])
    )
    if not updated:
        return jsonify({'success': False, 'error': 'Note not found or update failed'}), 404

    return jsonify({'success': True, 'message': 'Note updated successfully'})


@api_bp.route('/notes/<int:note_id>', methods=['DELETE'])
@login_required
def api_delete_note(note_id):
    """Delete a note owned by the logged-in user."""
    user_id = session['user_id']
    deleted = delete_note(note_id, user_id)
    if not deleted:
        return jsonify({'success': False, 'error': 'Note not found'}), 404
    return jsonify({'success': True, 'message': 'Note deleted successfully'})


@api_bp.route('/notes/search', methods=['GET'])
@login_required
def api_search_notes():
    """Search the logged-in user's notes by keyword query."""
    user_id = session['user_id']
    query = request.args.get('q', '').strip()
    notes = get_user_notes(user_id, search=query)
    return jsonify({'success': True, 'count': len(notes), 'results': notes})


@api_bp.route('/analytics', methods=['GET'])
@login_required
def api_analytics():
    """Return analytics summary statistics for the logged-in user."""
    user_id = session['user_id']
    stats = get_analytics_stats(user_id)
    return jsonify({'success': True, 'analytics': stats})
