"""Notes blueprint handling dashboard, image upload/preprocessing, OCR review, note CRUD, and exports."""

import io
import os
import uuid
from datetime import datetime
from flask import (
    Blueprint, render_template, request, redirect, url_for,
    flash, session, jsonify, send_file, current_app
)
from werkzeug.utils import secure_filename
from database.db import (
    create_note, update_note, delete_note,
    get_note_by_id, get_user_notes, get_all_subjects,
    get_notes_for_similarity
)
from utils.helpers import (
    login_required, allowed_file, format_date_relative,
    calculate_user_storage
)
from PIL import Image, ImageOps
from utils.keywords import suggest_organization
from utils.duplicate_detection import find_duplicate_note
from utils.export import export_note_txt, export_note_pdf
from ocr.quality import analyze_image_quality
from ocr.preprocessing import preprocess_image, rotate_image_file
from ocr.text_extraction import extract_text
from ocr.llm_extraction import polish_text_with_llm, verify_gemini_key, get_gemini_api_key
from config import Config

notes_bp = Blueprint('notes', __name__)

DEFAULT_SUBJECTS = [
    'DBMS', 'Data Structures', 'Java', 'Python',
    'AI/ML', 'Computer Networks', 'Operating Systems', 'Other'
]

def _get_time_greeting(hour):
    """Return a time-of-day greeting string for the dashboard header."""
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


@notes_bp.route('/dashboard')
@login_required
def dashboard():
    """Render the main notes dashboard with search, filters, and summary stats."""
    user_id = session['user_id']
    user_name = session.get('user_name', 'Student')

    search_query = request.args.get('q', '').strip()
    subject_filter = request.args.get('subject', '').strip()
    topic_filter = request.args.get('topic', '').strip()
    tag_filter = request.args.get('tag', '').strip()
    date_filter = request.args.get('date', 'all').strip()

    notes = get_user_notes(
        user_id,
        search=search_query or None,
        subject=subject_filter or None,
        topic=topic_filter or None,
        tag=tag_filter or None,
        date_filter=date_filter if date_filter != 'all' else None
    )

    all_user_notes = get_user_notes(user_id)
    subjects_list = get_all_subjects(user_id)

    now = datetime.now()
    current_month_str = now.strftime('%Y-%m')
    notes_this_month = sum(
        1 for n in all_user_notes
        if str(n.get('created_at', ''))[:7] == current_month_str
    )

    for n in notes:
        n['relative_date'] = format_date_relative(n.get('updated_at') or n.get('created_at'))

    return render_template(
        'dashboard.html',
        notes=notes,
        total_notes=len(all_user_notes),
        total_subjects=len(subjects_list),
        notes_this_month=notes_this_month,
        storage_used=calculate_user_storage(user_id),
        subjects=subjects_list,
        greeting=_get_time_greeting(now.hour),
        user_name=user_name,
        search_query=search_query,
        selected_subject=subject_filter,
        selected_date=date_filter,
        selected_tag=tag_filter,
        has_active_filters=bool(
            search_query or (subject_filter and subject_filter != 'all')
            or tag_filter or (date_filter and date_filter != 'all')
        )
    )

@notes_bp.route('/upload')
@login_required
def upload_page():
    """Render the handwritten note image upload page."""
    return render_template('upload.html')

def _save_and_normalize_upload(file):
    """Save an uploaded image with a unique filename and normalize mobile EXIF rotation."""
    os.makedirs(Config.ORIGINAL_FOLDER, exist_ok=True)
    os.makedirs(Config.PROCESSED_FOLDER, exist_ok=True)

    ext = file.filename.rsplit('.', 1)[1].lower()
    unique_id = uuid.uuid4().hex[:12]
    clean_name = secure_filename(file.filename.rsplit('.', 1)[0])
    orig_filename = f"{clean_name}_{unique_id}.{ext}"
    proc_filename = f"proc_{clean_name}_{unique_id}.{ext}"

    orig_path = os.path.join(Config.ORIGINAL_FOLDER, orig_filename)
    proc_path = os.path.join(Config.PROCESSED_FOLDER, proc_filename)
    file.save(orig_path)

    # Mobile cameras often store orientation in EXIF metadata instead of rotating pixels
    try:
        pil_img = Image.open(orig_path)
        pil_img = ImageOps.exif_transpose(pil_img)
        pil_img.save(orig_path)
    except Exception as e:
        current_app.logger.warning(f"EXIF orientation normalization skipped: {e}")

    return unique_id, orig_filename, proc_filename, orig_path, proc_path


def _resolve_gemini_key(data):
    """Resolve Gemini API key from request JSON, active session, or app config."""
    return data.get('api_key') or session.get('gemini_api_key') or getattr(Config, 'GEMINI_API_KEY', '')


@notes_bp.route('/notes/upload-image', methods=['POST'])
@login_required
def upload_image_api():
    """Handle AJAX image upload, validate format/size, run quality check, and preprocess."""
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No image file provided'}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No selected file'}), 400

    if not allowed_file(file.filename):
        return jsonify({
            'success': False,
            'error': 'Unsupported file format. Please upload JPG, JPEG, or PNG.'
        }), 400

    unique_id, orig_filename, proc_filename, orig_path, proc_path = _save_and_normalize_upload(file)
    file_size_bytes = os.path.getsize(orig_path)

    if file_size_bytes > Config.MAX_CONTENT_LENGTH:
        os.remove(orig_path)
        return jsonify({'success': False, 'error': 'File is too large. Maximum size is 10 MB.'}), 400

    quality_result = analyze_image_quality(orig_path)
    prep_result = preprocess_image(orig_path, proc_path, mode='notebook')

    return jsonify({
        'success': True,
        'upload_id': unique_id,
        'filename': orig_filename,
        'filesize_kb': round(file_size_bytes / 1024, 1),
        'original_path': orig_path,
        'processed_path': proc_path,
        'original_url': url_for('static_uploads', subpath=f"original/{orig_filename}"),
        'processed_url': url_for('static_uploads', subpath=f"processed/{proc_filename}"),
        'quality': quality_result,
        'preprocessing': prep_result
    })

@notes_bp.route('/notes/rotate', methods=['POST'])
@login_required
def rotate_image_api():
    """Rotate image by 90 deg clockwise, counter-clockwise, or 180 deg."""
    data = request.get_json() or {}
    orig_path = data.get('original_path')
    proc_path = data.get('processed_path')
    direction = data.get('direction', 'cw')
    mode = data.get('mode', 'notebook')

    if not orig_path or not os.path.exists(orig_path):
        return jsonify({'success': False, 'error': 'Original image not found'}), 404

    # Rotate original file in-place
    rotate_image_file(orig_path, direction)

    # Re-run preprocessing and quality check on rotated image
    if not proc_path or not os.path.exists(proc_path):
        base_name = os.path.basename(orig_path)
        proc_path = os.path.join(Config.PROCESSED_FOLDER, f"proc_{mode}_{base_name}")

    prep_result = preprocess_image(orig_path, proc_path, mode=mode)
    quality_result = analyze_image_quality(orig_path)

    orig_filename = os.path.basename(orig_path)
    proc_filename = os.path.basename(proc_path)
    ts = int(datetime.now().timestamp())

    return jsonify({
        'success': True,
        'original_path': orig_path,
        'processed_path': proc_path,
        'original_url': url_for('static_uploads', subpath=f"original/{orig_filename}") + f"?t={ts}",
        'processed_url': url_for('static_uploads', subpath=f"processed/{proc_filename}") + f"?t={ts}",
        'quality': quality_result,
        'preprocessing': prep_result
    })

@notes_bp.route('/notes/preprocess', methods=['POST'])
@login_required
def reprocess_image_api():
    """Rerun preprocessing with specified mode and optional auto-crop."""
    data = request.get_json() or {}
    orig_path = data.get('original_path')
    mode = data.get('mode', 'notebook')
    auto_crop = bool(data.get('auto_crop', False))

    if not orig_path or not os.path.exists(orig_path):
        return jsonify({'success': False, 'error': 'Original image not found'}), 404

    base_name = os.path.basename(orig_path)
    crop_prefix = "crop_" if auto_crop else ""
    proc_filename = f"proc_{crop_prefix}{mode}_{base_name}"
    proc_path = os.path.join(Config.PROCESSED_FOLDER, proc_filename)

    prep_result = preprocess_image(orig_path, proc_path, mode=mode, auto_crop=auto_crop)
    ts = int(datetime.now().timestamp())

    return jsonify({
        'success': True,
        'processed_path': proc_path,
        'processed_url': url_for('static_uploads', subpath=f"processed/{proc_filename}") + f"?t={ts}",
        'preprocessing': prep_result
    })

@notes_bp.route('/notes/process-ocr', methods=['POST'])
@login_required
def process_ocr_api():
    """Run OCR extraction, smart subject/tag suggestions, and duplicate checking on an uploaded note."""
    data = request.get_json() or {}
    image_path = data.get('image_path')
    orig_path = data.get('original_path', image_path)
    language = data.get('language', 'en')
    preferred_engine = data.get('preferred_engine') or session.get('ocr_pref') or getattr(Config, 'DEFAULT_VISION_ENGINE', 'gemini')
    api_key = _resolve_gemini_key(data)
    enable_llm_polish = data.get('enable_llm_polish', False)

    if data.get('api_key') and str(data['api_key']).strip():
        session['gemini_api_key'] = str(data['api_key']).strip()
    elif api_key and 'gemini_api_key' not in session:
        session['gemini_api_key'] = api_key

    if not image_path or not os.path.exists(image_path):
        if orig_path and os.path.exists(orig_path):
            image_path = orig_path
        else:
            return jsonify({'success': False, 'error': 'Image file not found'}), 404

    fallback_path = orig_path if orig_path != image_path else None
    ocr_result = extract_text(
        image_path,
        fallback_image_path=fallback_path,
        preferred_engine=preferred_engine,
        language=language,
        api_key=api_key,
        enable_llm_polish=enable_llm_polish
    )

    if not ocr_result['success']:
        return jsonify({
            'success': False,
            'error': ocr_result['error'] or 'Failed to extract text from image.'
        }), 400

    extracted_text = ocr_result['text']
    suggestions = suggest_organization(extracted_text)
    existing_notes = get_notes_for_similarity(session['user_id'])
    duplicate_info = find_duplicate_note(extracted_text, existing_notes)

    return jsonify({
        'success': True,
        'text': extracted_text,
        'confidence': ocr_result['confidence'],
        'confidence_analysis': ocr_result['confidence_analysis'],
        'engine_used': ocr_result['engine_used'],
        'word_count': ocr_result['word_count'],
        'suggestions': suggestions,
        'duplicate_info': duplicate_info
    })

@notes_bp.route('/notes/polish-text', methods=['POST'])
@login_required
def polish_text_api():
    """Polish extracted OCR text using Gemini LLM to fix recognition typos and formatting."""
    data = request.get_json() or {}
    text = data.get('text', '').strip()
    api_key = _resolve_gemini_key(data)

    if not text:
        return jsonify({'success': False, 'error': 'No text provided to polish.'}), 400

    gemini_key = get_gemini_api_key(api_key)
    if not gemini_key:
        return jsonify({
            'success': False, 
            'error': 'No Gemini API key found. Add your free key in Settings or enter it to polish notes with AI.'
        }), 400

    try:
        polished = polish_text_with_llm(text, api_key=gemini_key)
        return jsonify({'success': True, 'text': polished})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@notes_bp.route('/api/verify-llm-key', methods=['POST'])
@login_required
def verify_key_api():
    """Validates a Gemini API key without running full extraction."""
    data = request.get_json() or {}
    api_key = data.get('api_key', '').strip() or session.get('gemini_api_key', '')
    res = verify_gemini_key(api_key)
    if res['valid'] and data.get('save_to_session', True):
        session['gemini_api_key'] = api_key
    return jsonify(res)


@notes_bp.route('/review')
@login_required
def review_page():
    """Render the OCR review and editing page."""
    orig_url = request.args.get('orig_url', '')
    proc_url = request.args.get('proc_url', '')
    orig_path = request.args.get('orig_path', '')
    proc_path = request.args.get('proc_path', '')

    return render_template(
        'review.html',
        orig_url=orig_url,
        proc_url=proc_url,
        orig_path=orig_path,
        proc_path=proc_path,
        subjects=DEFAULT_SUBJECTS
    )

def _parse_save_payload():
    """Extract note fields from either a JSON body or a submitted HTML form."""
    if request.is_json:
        return request.get_json() or {}
    data = request.form.to_dict()
    raw_tags = data.get('tags', '')
    if isinstance(raw_tags, str):
        data['tags'] = [t.strip() for t in raw_tags.split(',') if t.strip()]
    return data


@notes_bp.route('/notes/save', methods=['POST'])
@login_required
def save_note_route():
    """Validate and persist a reviewed note to SQLite from JSON or form input."""
    user_id = session['user_id']
    data = _parse_save_payload()

    title = data.get('title', '').strip()
    extracted_text = data.get('extracted_text', '').strip()

    if not title:
        if request.is_json:
            return jsonify({'success': False, 'error': 'Note title is required.'}), 400
        flash('Note title is required.', 'error')
        return redirect(url_for('notes.dashboard'))

    if not extracted_text:
        if request.is_json:
            return jsonify({'success': False, 'error': 'Note text cannot be empty.'}), 400
        flash('Note text cannot be empty.', 'error')
        return redirect(url_for('notes.dashboard'))

    note_id = create_note(
        user_id=user_id,
        title=title,
        subject=data.get('subject', 'Other').strip(),
        topic=data.get('topic', '').strip(),
        original_image_path=data.get('original_image_path', '').strip(),
        processed_image_path=data.get('processed_image_path', '').strip(),
        extracted_text=extracted_text,
        ocr_confidence=float(data.get('ocr_confidence', 0.0)),
        tags=data.get('tags', [])
    )

    if request.is_json:
        return jsonify({
            'success': True,
            'note_id': note_id,
            'redirect_url': url_for('notes.note_detail', note_id=note_id)
        })

    flash('Note saved successfully!', 'success')
    return redirect(url_for('notes.note_detail', note_id=note_id))

@notes_bp.route('/notes/<int:note_id>')
@login_required
def note_detail(note_id):
    """Render the note detail page with side-by-side source image and text."""
    user_id = session['user_id']
    note = get_note_by_id(note_id, user_id)
    if not note:
        flash('Note not found or unauthorized access.', 'error')
        return redirect(url_for('notes.dashboard'))

    # Format images for serving
    orig_url = None
    proc_url = None
    if note.get('original_image_path'):
        filename = os.path.basename(note['original_image_path'])
        orig_url = url_for('static_uploads', subpath=f"original/{filename}")
    if note.get('processed_image_path'):
        filename = os.path.basename(note['processed_image_path'])
        proc_url = url_for('static_uploads', subpath=f"processed/{filename}")

    note['orig_url'] = orig_url
    note['proc_url'] = proc_url
    note['relative_date'] = format_date_relative(note.get('created_at'))
    note['word_count'] = len(note.get('extracted_text', '').split())

    return render_template('note.html', note=note)

@notes_bp.route('/notes/<int:note_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_note_route(note_id):
    """Display and submit updates for an existing saved note."""
    user_id = session['user_id']
    note = get_note_by_id(note_id, user_id)
    if not note:
        flash('Note not found or unauthorized access.', 'error')
        return redirect(url_for('notes.dashboard'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        subject = request.form.get('subject', 'Other').strip()
        topic = request.form.get('topic', '').strip()
        extracted_text = request.form.get('extracted_text', '').strip()
        raw_tags = request.form.get('tags', '')
        tags = [t.strip().lstrip('#') for t in raw_tags.split(',') if t.strip()]

        if not title or not extracted_text:
            flash('Title and note content cannot be empty.', 'error')
            return render_template('edit_note.html', note=note)

        update_note(note_id, user_id, title, subject, topic, extracted_text, tags)
        flash('Note updated successfully.', 'success')
        return redirect(url_for('notes.note_detail', note_id=note_id))

    note['tags_comma'] = ", ".join(note.get('tags', []))
    return render_template('edit_note.html', note=note, subjects=DEFAULT_SUBJECTS)

@notes_bp.route('/notes/<int:note_id>/delete', methods=['POST'])
@login_required
def delete_note_route(note_id):
    """Delete a user-owned note and redirect back to the dashboard."""
    user_id = session['user_id']
    success = delete_note(note_id, user_id)
    if success:
        flash('Note deleted successfully.', 'success')
    else:
        flash('Could not delete note.', 'error')
    return redirect(url_for('notes.dashboard'))

@notes_bp.route('/notes/<int:note_id>/export/<format_type>')
@login_required
def export_note_route(note_id, format_type):
    """Export a user-owned note as a downloadable TXT or PDF file."""
    user_id = session['user_id']
    note = get_note_by_id(note_id, user_id)
    if not note:
        flash('Note not found.', 'error')
        return redirect(url_for('notes.dashboard'))

    if format_type == 'txt':
        content, filename = export_note_txt(note)
        buffer = io.BytesIO(content.encode('utf-8'))
        return send_file(
            buffer,
            as_attachment=True,
            download_name=filename,
            mimetype='text/plain'
        )
    elif format_type == 'pdf':
        try:
            buffer, filename = export_note_pdf(note)
            return send_file(
                buffer,
                as_attachment=True,
                download_name=filename,
                mimetype='application/pdf'
            )
        except Exception as e:
            flash(f'Failed to generate PDF: {e}', 'error')
            return redirect(url_for('notes.note_detail', note_id=note_id))
    else:
        flash('Unsupported export format.', 'error')
        return redirect(url_for('notes.note_detail', note_id=note_id))

@notes_bp.route('/subjects')
@login_required
def subjects_page():
    """Render the subjects directory with note counts and percentage breakdowns."""
    user_id = session['user_id']
    subjects_data = get_all_subjects(user_id)
    total_notes = sum(s['count'] for s in subjects_data)

    # Standard subject list with icons/colors
    subject_meta = {
        'DBMS': {'icon': 'database', 'color': 'blue'},
        'Data Structures': {'icon': 'diagram-project', 'color': 'indigo'},
        'Java': {'icon': 'code', 'color': 'amber'},
        'Python': {'icon': 'terminal', 'color': 'emerald'},
        'AI/ML': {'icon': 'brain', 'color': 'purple'},
        'Computer Networks': {'icon': 'network-wired', 'color': 'cyan'},
        'Operating Systems': {'icon': 'microchip', 'color': 'rose'},
        'Other': {'icon': 'folder', 'color': 'slate'}
    }

    cards = []
    for s in subjects_data:
        meta = subject_meta.get(s['subject'], {'icon': 'folder', 'color': 'slate'})
        cards.append({
            'name': s['subject'],
            'count': s['count'],
            'icon': meta['icon'],
            'color': meta['color'],
            'percent': round((s['count'] / total_notes * 100) if total_notes > 0 else 0, 1)
        })

    return render_template('subjects.html', subjects=cards, total_notes=total_notes)
