# System Architecture: SmartNotes

## 1. High-Level Architecture Overview
SmartNotes employs a clean 3-tier modular architecture designed for high maintainability, low operational complexity, and student viva clarity.

```
+---------------------------------------------------------------+
|                       CLIENT LAYER                            |
|  - HTML5 Semantic Structure                                   |
|  - Modern SaaS CSS3 Design System (Navy / Soft Blue)          |
|  - Vanilla JavaScript (Async Fetch, DOM, Split-Screen Zoom)   |
|  - Chart.js Interactive Analytics                             |
+-------------------------------+-------------------------------+
                                | (HTTP / Session / JSON APIs)
+-------------------------------v-------------------------------+
|                    APPLICATION LOGIC LAYER                    |
|                         Flask (Python)                        |
|                                                               |
|  [routes/auth.py]       [routes/notes.py]     [routes/api.py] |
|   - PBKDF2 Hashing       - Upload & Quality    - REST Endpoints
|   - Session Auth         - OCR Pipeline        - JSON CRUD     |
|                          - Note Lifecycle                      |
|                                                               |
|  [ocr/ Module]           [utils/ Module]                      |
|   - quality.py (CV2)      - keywords.py (Taxonomy NLP)        |
|   - preprocessing.py      - duplicate_detection.py (Jaccard)  |
|   - text_extraction.py    - export.py (TXT & ReportLab PDF)   |
|   - confidence.py         - helpers.py                        |
+-------------------------------+-------------------------------+
                                | (Parameterized SQL / PRAGMA)
+-------------------------------v-------------------------------+
|                       DATA STORAGE LAYER                      |
|  - SQLite (smartnotes.db): Users, Notes, Tags, Note_Tags      |
|  - File System Storage: uploads/original/ & uploads/processed/|
+---------------------------------------------------------------+
```

## 2. Component Breakdown

### 2.1 Frontend Presentation Tier
- **Templates (Jinja2):** Declarative HTML with template inheritance (`base.html`).
- **Styles (`static/css/style.css`):** Custom CSS design tokens with responsive layout rules (CSS Grid & Flexbox) ensuring fluid usability across mobile, tablet, and widescreen displays.
- **Client Scripting:**
  - `upload.js`: Asynchronous image upload, dynamic OpenCV quality checklist rendering, preprocessing mode toggling.
  - `review.js`: Split-screen synchronized image inspection, uncertain words chip click-to-fix, interactive tag creation, smart suggestion application.
  - `app.js`: Global toast notifications, confirmation modals, mobile drawer.

### 2.2 Application & Processing Tier
- **Flask Framework:** Minimalist Python WSGI server coordinating routing, security middleware (`@login_required`), template rendering, and REST endpoints.
- **OpenCV Computer Vision Pipeline:**
  - Image Quality Metrics: Brightness (luminance mean), Sharpness (Laplacian variance), Contrast (standard deviation), Edge density (Sobel/Canny).
  - Preprocessing: Hough line deskewing, CLAHE adaptive contrast normalization, bilateral denoising.
- **OCR Engine Layer:**
  - Primary: EasyOCR (PyTorch CRNN architecture with deep-learning character recognition).
  - Alternative: Tesseract OCR (LSTM recurrent engine) when system binaries are available.
  - Confidence Estimator: Token-level confidence mapping with review thresholds (<70%).
- **NLP & Rule-based Taxonomy:**
  - Text tokenization and frequency scoring against multi-discipline syllabus taxonomies (DBMS, Data Structures, Java, Python, AI/ML, CN, OS).
  - Jaccard and Sequence similarity checking for proactive duplicate detection.

### 2.3 Data Persistence Tier
- **SQLite Database:** Zero-configuration ACID-compliant relational storage storing structured note attributes, user hashes, and tag join tables.
- **Local File Store:** Original and enhanced images organized by secure UUID paths.
