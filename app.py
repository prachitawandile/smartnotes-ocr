"""Flask application factory, blueprint registration, global template context, and error handlers."""

import os
from flask import Flask, render_template, send_from_directory, session, redirect, url_for
from config import Config
from database.db import init_db, close_db
from database.seed import seed_database
from ocr.text_extraction import is_tesseract_available


def _register_blueprints(app):
    """Import and register all route blueprints on the Flask app."""
    from routes.auth import auth_bp
    from routes.notes import notes_bp
    from routes.analytics import analytics_bp
    from routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(notes_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(api_bp)


def _register_core_routes(app):
    """Register upload serving, landing page, context processor, and error handlers."""

    @app.route('/uploads/<path:subpath>')
    def static_uploads(subpath):
        """Serve original or processed uploaded note images from disk."""
        return send_from_directory(app.config['UPLOAD_FOLDER'], subpath)

    @app.route('/')
    def index():
        """Render the public landing page or redirect logged-in users to dashboard."""
        if session.get('user_id'):
            return redirect(url_for('notes.dashboard'))
        return render_template('index.html', tesseract_ready=is_tesseract_available())

    @app.context_processor
    def inject_global_vars():
        """Inject user session state and active OCR engine availability into all templates."""
        active_gemini_key = (
            session.get('gemini_api_key')
            or os.environ.get('GEMINI_API_KEY')
            or getattr(Config, 'GEMINI_API_KEY', '')
        )
        has_gemini = bool(active_gemini_key)
        default_engine = getattr(Config, 'DEFAULT_VISION_ENGINE', 'gemini' if has_gemini else 'auto')
        return {
            'user_logged_in': bool(session.get('user_id')),
            'current_user_name': session.get('user_name', 'Student'),
            'current_user_email': session.get('user_email', ''),
            'tesseract_available': is_tesseract_available(),
            'gemini_available': has_gemini,
            'current_ocr_pref': session.get('ocr_pref', default_engine),
            'saved_gemini_key': active_gemini_key
        }

    @app.errorhandler(404)
    def page_not_found(e):
        """Render custom 404 page when a route or resource is missing."""
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        """Render custom 500 page on unhandled server errors."""
        return render_template('500.html'), 500

    @app.errorhandler(413)
    def request_entity_too_large(e):
        """Render friendly error page when an upload exceeds the 10 MB limit."""
        return render_template('error.html', message="File size exceeds the 10 MB maximum allowed limit."), 413


def create_app(test_config=None):
    """Create and configure the Flask application instance."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config['ORIGINAL_FOLDER'], exist_ok=True)
    os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
    os.makedirs(os.path.dirname(app.config['DATABASE_PATH']), exist_ok=True)

    app.teardown_appcontext(close_db)
    _register_blueprints(app)
    _register_core_routes(app)

    # Initialize DB & sample data automatically when starting on Render or locally
    with app.app_context():
        if not os.path.exists(Config.DATABASE_PATH):
            print("Database not found. Initializing schema and seeding demo notes...")
            init_db()
            seed_database()

    return app


app = create_app()

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    print("=" * 60)
    print(" SmartNotes — OCR-Based Handwritten Notes Organizer")
    print(f" Server starting on http://0.0.0.0:{port}")
    print(f" Demo User: {Config.DEMO_EMAIL} | Password: {Config.DEMO_PASSWORD}")
    print("=" * 60)
    app.run(debug=False, host='0.0.0.0', port=port)
