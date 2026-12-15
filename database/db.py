"""SQLite database connection lifecycle and CRUD/analytics queries for SmartNotes."""

import sqlite3
import os
from flask import g, current_app
from config import Config

def get_db():
    """Get database connection for current request context or standalone fallback."""
    from flask import has_app_context
    if has_app_context():
        if 'db' not in g:
            db_path = current_app.config.get('DATABASE_PATH', Config.DATABASE_PATH)
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
            g.db = sqlite3.connect(db_path)
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
        return g.db
    return get_standalone_db()

def get_standalone_db(db_path=None):
    """Direct database connection without Flask application context."""
    if db_path is None:
        db_path = Config.DATABASE_PATH
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def close_db(e=None):
    """Close db connection at end of request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db(db_path=None):
    """Initialize database from schema.sql."""
    conn = get_standalone_db(db_path)
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    with open(schema_path, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()

# ----------------- User Queries -----------------

def create_user(name, email, password_hash, conn=None):
    """Insert a new user record and return its generated ID."""
    if conn is None:
        conn = get_db()
    
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        (name.strip(), email.strip().lower(), password_hash)
    )
    conn.commit()
    user_id = cursor.lastrowid
    return user_id

def get_user_by_email(email, conn=None):
    """Fetch a single user row by email (case-insensitive)."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (email.strip(),))
    return cursor.fetchone()

def get_user_by_id(user_id, conn=None):
    """Fetch a single user row by primary key ID."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    return cursor.fetchone()

def update_user_password(user_id, new_password_hash, conn=None):
    """Update a user's stored password hash and return whether a row changed."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_password_hash, user_id))
    conn.commit()
    return cursor.rowcount > 0

def update_user_profile(user_id, name, conn=None):
    """Update a user's display name and return whether a row changed."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET name = ? WHERE id = ?", (name.strip(), user_id))
    conn.commit()
    return cursor.rowcount > 0

# ----------------- Tag Queries -----------------

def get_or_create_tag(name, conn=None):
    """Return the tag ID for a normalized tag name, creating it if absent."""
    clean_name = name.strip().lstrip('#').lower()
    if not clean_name:
        return None
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM tags WHERE LOWER(name) = LOWER(?)", (clean_name,))
    row = cursor.fetchone()
    if row:
        return row['id']
    cursor.execute("INSERT INTO tags (name) VALUES (?)", (clean_name,))
    conn.commit()
    return cursor.lastrowid

def set_note_tags(note_id, tags_list, conn=None):
    """Replace all tag associations for a note with the given list of tag names."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    # Delete existing relations
    cursor.execute("DELETE FROM note_tags WHERE note_id = ?", (note_id,))
    
    for tag_name in tags_list:
        if isinstance(tag_name, str) and tag_name.strip():
            tag_id = get_or_create_tag(tag_name.strip(), conn)
            if tag_id:
                cursor.execute(
                    "INSERT OR IGNORE INTO note_tags (note_id, tag_id) VALUES (?, ?)",
                    (note_id, tag_id)
                )
    conn.commit()

def get_tags_for_note(note_id, conn=None):
    """Return a sorted list of tag names attached to a note."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT t.name FROM tags t
        JOIN note_tags nt ON t.id = nt.tag_id
        WHERE nt.note_id = ?
        ORDER BY t.name ASC
    """, (note_id,))
    return [row['name'] for row in cursor.fetchall()]

# ----------------- Note Queries -----------------

def create_note(user_id, title, subject, topic, original_image_path,
                processed_image_path, extracted_text, ocr_confidence=0.0, tags=None, conn=None):
    """Insert a new note and optional tags, returning the new note ID."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO notes (
            user_id, title, subject, topic, original_image_path,
            processed_image_path, extracted_text, ocr_confidence,
            created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
    """, (
        user_id,
        title.strip(),
        subject.strip() if subject else 'Other',
        topic.strip() if topic else '',
        original_image_path,
        processed_image_path,
        extracted_text.strip(),
        float(ocr_confidence or 0.0)
    ))
    note_id = cursor.lastrowid
    conn.commit()

    if tags:
        set_note_tags(note_id, tags, conn)

    return note_id

def update_note(note_id, user_id, title, subject, topic, extracted_text, tags=None, conn=None):
    """Update a user-owned note's fields and tags, returning True if updated."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE notes
        SET title = ?, subject = ?, topic = ?, extracted_text = ?, updated_at = datetime('now')
        WHERE id = ? AND user_id = ?
    """, (
        title.strip(),
        subject.strip() if subject else 'Other',
        topic.strip() if topic else '',
        extracted_text.strip(),
        note_id,
        user_id
    ))
    conn.commit()

    if cursor.rowcount > 0 and tags is not None:
        set_note_tags(note_id, tags, conn)
    return cursor.rowcount > 0

def delete_note(note_id, user_id, conn=None):
    """Delete a user-owned note by ID and return True if it existed."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id))
    if not cursor.fetchone():
        return False
    
    cursor.execute("DELETE FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id))
    conn.commit()
    return True

def get_note_by_id(note_id, user_id, conn=None):
    """Fetch a single user-owned note dictionary including its attached tags."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM notes WHERE id = ? AND user_id = ?
    """, (note_id, user_id))
    row = cursor.fetchone()
    if not row:
        return None
    note_dict = dict(row)
    note_dict['tags'] = get_tags_for_note(note_id, conn)
    return note_dict

def _build_notes_filter_clauses(subject, topic, tag, date_filter, search):
    """Build parameterized SQL WHERE clauses and bind values for note filtering."""
    clauses = []
    params = []

    if subject and subject.strip() and subject.lower() != 'all':
        clauses.append("LOWER(n.subject) = LOWER(?)")
        params.append(subject.strip())

    if topic and topic.strip():
        clauses.append("LOWER(n.topic) LIKE LOWER(?)")
        params.append(f"%{topic.strip()}%")

    if tag and tag.strip():
        clauses.append("LOWER(t.name) = LOWER(?)")
        params.append(tag.strip().lstrip('#').lower())

    date_clauses = {
        'today': "date(n.created_at) = date('now')",
        'week': "date(n.created_at) >= date('now', '-7 days')",
        'month': "date(n.created_at) >= date('now', '-30 days')"
    }
    if date_filter in date_clauses:
        clauses.append(date_clauses[date_filter])

    if search and search.strip():
        term = f"%{search.strip()}%"
        clauses.append(
            "(n.title LIKE ? OR n.subject LIKE ? OR n.topic LIKE ? OR n.extracted_text LIKE ? OR t.name LIKE ?)"
        )
        params.extend([term, term, term, term, f"%{search.strip().lstrip('#')}%"])

    return clauses, params


def get_user_notes(user_id, search=None, subject=None, topic=None, tag=None, date_filter=None, conn=None):
    """Query all notes belonging to a user with optional search, subject, tag, and date filters."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()

    query = """
        SELECT DISTINCT n.id, n.user_id, n.title, n.subject, n.topic,
               n.original_image_path, n.processed_image_path,
               n.extracted_text, n.ocr_confidence, n.created_at, n.updated_at
        FROM notes n
        LEFT JOIN note_tags nt ON n.id = nt.note_id
        LEFT JOIN tags t ON nt.tag_id = t.id
        WHERE n.user_id = ?
    """
    clauses, filter_params = _build_notes_filter_clauses(subject, topic, tag, date_filter, search)
    if clauses:
        query += " AND " + " AND ".join(clauses)
    query += " ORDER BY n.updated_at DESC"

    cursor.execute(query, [user_id] + filter_params)
    notes = []
    for row in cursor.fetchall():
        n_dict = dict(row)
        n_dict['tags'] = get_tags_for_note(n_dict['id'], conn)
        notes.append(n_dict)
    return notes

def get_all_subjects(user_id, conn=None):
    """Return note counts grouped by subject for a given user."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT subject, COUNT(*) as count
        FROM notes
        WHERE user_id = ?
        GROUP BY subject
        ORDER BY count DESC, subject ASC
    """, (user_id,))
    return [dict(r) for r in cursor.fetchall()]

def _get_analytics_summary_metrics(cursor, user_id):
    """Compute scalar summary metrics (counts, average confidence, top tag) for a user."""
    cursor.execute("SELECT COUNT(*) as total FROM notes WHERE user_id = ?", (user_id,))
    total_notes = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(DISTINCT subject) as total FROM notes WHERE user_id = ?", (user_id,))
    total_subjects = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COUNT(*) as count FROM notes
        WHERE user_id = ? AND date(created_at) >= date('now', 'start of month')
    """, (user_id,))
    notes_this_month = cursor.fetchone()['count']

    cursor.execute("""
        SELECT AVG(ocr_confidence) as avg_conf FROM notes
        WHERE user_id = ? AND ocr_confidence > 0
    """, (user_id,))
    avg_confidence = round(cursor.fetchone()['avg_conf'] or 0.0, 1)

    cursor.execute("""
        SELECT t.name, COUNT(nt.note_id) as count
        FROM tags t
        JOIN note_tags nt ON t.id = nt.tag_id
        JOIN notes n ON nt.note_id = n.id
        WHERE n.user_id = ?
        GROUP BY t.name
        ORDER BY count DESC LIMIT 1
    """, (user_id,))
    most_tag_row = cursor.fetchone()

    return {
        'total_notes': total_notes,
        'total_subjects': total_subjects,
        'notes_this_month': notes_this_month,
        'avg_confidence': avg_confidence,
        'most_used_tag': f"#{most_tag_row['name']}" if most_tag_row else 'None',
    }


def get_analytics_stats(user_id, conn=None):
    """Aggregate summary counts and chart breakdowns for a user's study analytics."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    stats = _get_analytics_summary_metrics(cursor, user_id)

    cursor.execute("""
        SELECT subject, COUNT(*) as count FROM notes
        WHERE user_id = ? GROUP BY subject ORDER BY count DESC
    """, (user_id,))
    subjects_breakdown = [dict(r) for r in cursor.fetchall()]

    cursor.execute("""
        SELECT topic, COUNT(*) as count FROM notes
        WHERE user_id = ? AND topic != ''
        GROUP BY topic ORDER BY count DESC LIMIT 8
    """, (user_id,))
    topics_breakdown = [dict(r) for r in cursor.fetchall()]

    cursor.execute("""
        SELECT strftime('%Y-%m', created_at) as month, COUNT(*) as count
        FROM notes WHERE user_id = ? GROUP BY month ORDER BY month ASC
    """, (user_id,))
    timeline_breakdown = [dict(r) for r in cursor.fetchall()]

    stats['most_used_subject'] = subjects_breakdown[0]['subject'] if subjects_breakdown else 'None'
    stats['subjects_breakdown'] = subjects_breakdown
    stats['topics_breakdown'] = topics_breakdown
    stats['timeline_breakdown'] = timeline_breakdown
    return stats

def get_notes_for_similarity(user_id, conn=None):
    """Retrieve existing note titles and texts for duplicate detection."""
    if conn is None:
        conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, title, subject, topic, extracted_text
        FROM notes
        WHERE user_id = ?
    """, (user_id,))
    return [dict(r) for r in cursor.fetchall()]
