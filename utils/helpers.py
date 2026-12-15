"""Shared helper utilities for file validation, auth protection, relative dates, and storage usage."""

import os
from functools import wraps
from datetime import datetime
from flask import session, redirect, url_for, flash, request
from config import Config
from database.db import get_db

def allowed_file(filename):
    """Check if uploaded file has allowed image extension."""
    if not filename or '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in Config.ALLOWED_EXTENSIONS

def login_required(f):
    """Decorator ensuring user is authenticated via session."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        """Redirect unauthenticated web requests to login or return 401 for API paths."""
        if not session.get('user_id'):
            if request.path.startswith('/api/'):
                return {'success': False, 'error': 'Authentication required'}, 401
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def format_date_relative(dt):
    """Format datetime into friendly string: 'Today', 'Yesterday', '2 hours ago', etc."""
    if not dt:
        return ""
    if isinstance(dt, str):
        try:
            # Handle sqlite datetime string formats
            dt = datetime.strptime(dt[:19], '%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                dt = datetime.strptime(dt[:10], '%Y-%m-%d')
            except ValueError:
                return dt

    now = datetime.now()
    diff = now - dt
    seconds = diff.total_seconds()

    if seconds < 60:
        return "Just now"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        return f"{minutes} min{'s' if minutes > 1 else ''} ago"
    elif seconds < 86400:
        hours = int(seconds // 3600)
        return f"{hours} hour{'s' if hours > 1 else ''} ago"
    elif seconds < 172800:
        return "Yesterday"
    elif seconds < 604800:
        days = int(seconds // 86400)
        return f"{days} days ago"
    else:
        return dt.strftime("%b %d, %Y")

def calculate_user_storage(user_id):
    """Calculates disk space used by a user's uploaded and processed images."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT original_image_path, processed_image_path
        FROM notes
        WHERE user_id = ?
    """, (user_id,))
    rows = cursor.fetchall()
    
    total_bytes = 0
    for r in rows:
        for col in ('original_image_path', 'processed_image_path'):
            path = r[col]
            if path and os.path.exists(path):
                try:
                    total_bytes += os.path.getsize(path)
                except OSError:
                    pass

    return format_bytes(total_bytes)

def format_bytes(num_bytes):
    """Format byte integer to readable KB, MB, or GB."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    elif num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    elif num_bytes < 1024 * 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{num_bytes / (1024 * 1024 * 1024):.2f} GB"
