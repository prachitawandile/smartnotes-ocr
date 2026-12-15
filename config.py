"""Central configuration for SmartNotes paths, upload limits, OCR engines, and demo credentials."""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Auto-load .env file if present
env_path = os.path.join(BASE_DIR, '.env')
if os.path.exists(env_path):
    try:
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    k = k.strip()
                    v = v.strip().strip('"\'')
                    if k:
                        os.environ[k] = v
    except Exception:
        pass

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'smartnotes-btech-secret-key-2026-secure')
    DATABASE_PATH = os.path.join(BASE_DIR, 'database', 'smartnotes.db')
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    ORIGINAL_FOLDER = os.path.join(UPLOAD_FOLDER, 'original')
    PROCESSED_FOLDER = os.path.join(UPLOAD_FOLDER, 'processed')
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB limit
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
    
    # OCR Settings
    # Path to tesseract executable if not in PATH (can be overridden via env var)
    TESSERACT_CMD = os.environ.get('TESSERACT_CMD', None)

    # LLM Vision & AI Transcription Settings
    # Google Gemini Vision (Recommended: free tier, human-level handwriting accuracy)
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY', '')
    # OpenAI GPT-4o Vision (Alternative)
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')
    # Default vision engine: 'gemini', 'auto', 'openai', 'easyocr'
    DEFAULT_VISION_ENGINE = os.environ.get('DEFAULT_VISION_ENGINE', 'gemini' if GEMINI_API_KEY else 'auto')
    
    # Demo credentials
    DEMO_EMAIL = 'demo@smartnotes.app'
    DEMO_PASSWORD = 'smartnotes123'
    DEMO_NAME = 'Prachita Sharma'

