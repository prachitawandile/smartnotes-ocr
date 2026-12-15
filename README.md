# SmartNotes — OCR-Based Handwritten Notes Organizer

> **"Turn handwritten pages into organized digital knowledge."**  
> *Scan. Extract. Organize. Find.*

SmartNotes is a full-stack, production-style academic productivity web application designed to bridge physical paper notes and digital knowledge management. Engineered as a 4th-year B.Tech Information Technology major project, it allows students to upload photos of handwritten notebook pages, automatically evaluates image quality, applies computer vision preprocessing with OpenCV, transcribes handwriting with OCR (EasyOCR / Tesseract), provides an interactive split-screen review studio, and organizes notes with smart taxonomy suggestions, full-text search, analytics, and PDF/TXT export.

---

## 1. Problem Statement & Motivation
Students across engineering colleges take extensive handwritten notes during lectures, lab sessions, and exam revisions. However, physical paper notes:
- Cannot be searched using keywords or topics during fast exam preparation.
- Are vulnerable to physical loss, damage, and clutter.
- Cannot be easily edited, corrected, or incorporated into digital summaries.
- Mobile phone photos of notebooks remain dark, skewed, disorganized, and unsearchable.

**SmartNotes solves this problem** by providing an end-to-end, privacy-friendly desktop and mobile-responsive workflow that turns disorganized handwritten pages into structured, editable, searchable digital notes.

---

## 2. Core Product Principle: Human-in-the-Loop Verification
**Do NOT automatically save OCR results.**

Because human handwriting varies greatly across students, automated OCR can occasionally misread messy characters. SmartNotes adopts a realistic, production-grade pipeline:

$$\text{Handwritten Image} \longrightarrow \text{Image Quality Check} \longrightarrow \text{OpenCV Preprocessing} \longrightarrow \text{OCR Extraction} \longrightarrow \text{Confidence Analysis} \longrightarrow \textbf{User Review \& Correction} \longrightarrow \text{Smart Suggestions} \longrightarrow \text{Saved to Library}$$

---

## 3. Key Features

- **Computer Vision Image Quality Check:** Real-time OpenCV analysis evaluating brightness, sharpness (Laplacian variance), contrast, and text edge presence before OCR runs, providing actionable tips for better photo capture.
- **Adaptive OpenCV Preprocessing:** Automatic deskewing via Hough line transform, contrast normalization (CLAHE), and edge-preserving bilateral denoising to maximize OCR character clarity.
- **Dual-Engine OCR with Graceful Fallback:** Deep-learning CRNN handwriting recognition via **EasyOCR** (default CPU inference) with automatic fallback or alternative integration with **Tesseract OCR**.
- **Split-Screen Review Studio:** Side-by-side comparison of the source handwritten image and editable digital text with synchronized zoom, original vs. enhanced toggle, and click-to-fix uncertain word chips (<70% confidence).
- **Smart Taxonomy & Tag Suggestions:** Rule-based syllabus keyword matching mapping extracted text to standard engineering subjects (DBMS, Data Structures, Java, Python, AI/ML, Computer Networks, Operating Systems) and topic units.
- **Proactive Duplicate Detection:** Jaccard and Sequence similarity checking against existing library notes to warn of duplicate uploads without blocking user autonomy.
- **Fast Full-Text & Multi-Filter Search:** Real-time search across note titles, syllabus subjects, topics, extracted content, and tags.
- **Live SQLite Analytics:** Dynamic interactive charts powered by **Chart.js** displaying note distributions by subject, top topics, creation timelines, and disk storage usage.
- **Multi-Format Note Export:** Instant export to formatted `.txt` files or professional `.pdf` documents formatted via **ReportLab**.
- **Security & Multi-Tenant Isolation:** Session-based authentication, salted PBKDF2 password hashing via Werkzeug, parameter-sanitized SQLite queries, and strict per-user data isolation.

---

## 4. Technology Stack

| Layer | Technologies Used |
| :--- | :--- |
| **Frontend** | HTML5, Modern CSS3 (Vanilla design tokens, responsive Flexbox/Grid), Vanilla JavaScript (ES6+), Chart.js |
| **Backend** | Python 3.10+, Flask 3.x, Werkzeug Security, Jinja2 |
| **Database** | SQLite (Normalized 3NF relational schema with B-Tree indices) |
| **Image Processing** | OpenCV (cv2), Pillow (PIL), NumPy |
| **OCR Engines** | EasyOCR (Deep Learning CRNN / PyTorch), Tesseract OCR (via pytesseract) |
| **Vision AI / LLM** | Google Gemini Vision (gemini-2.0-flash / 1.5-flash), OpenAI GPT-4o Vision (via REST API) |
| **Document Generation**| ReportLab (PDF), io / string formats (TXT) |
| **Testing** | Python `unittest` test suite |

---

## 5. System Architecture

```
 smartnotes/
 │
 ├── app.py                     # Flask application factory, routes, and error handlers
 ├── config.py                  # Environment config, upload paths, limits, API keys
 ├── requirements.txt           # Project dependencies
 ├── README.md                  # Comprehensive project documentation
 │
 ├── database/
 │   ├── schema.sql             # Relational SQLite schema (Users, Notes, Tags, Note_Tags)
 │   ├── db.py                  # Database helpers, connection lifecycle, and queries
 │   └── seed.py                # Database initialization & 10 sample study notes
 │
 ├── routes/
 │   ├── auth.py                # Register, login, demo login, logout, settings
 │   ├── notes.py               # Dashboard, upload, image processing, OCR review, note CRUD
 │   ├── analytics.py           # Real-time statistics & Chart.js JSON endpoints
 │   └── api.py                 # REST API endpoints (GET/POST/PUT/DELETE)
 │
 ├── ocr/
 │   ├── quality.py             # OpenCV image brightness, blur, and contrast analysis
 │   ├── preprocessing.py       # Deskewing, CLAHE, bilateral denoising, thresholding
 │   ├── text_extraction.py     # OCR engine orchestration (EasyOCR + Tesseract + LLM Vision)
 │   ├── llm_extraction.py      # Google Gemini Vision & OpenAI GPT-4o REST API integration
 │   ├── confidence.py          # Word-level confidence estimator & review flags
 │   └── evaluation.py          # CER and WER calculation metrics
 │
 ├── utils/
 │   ├── keywords.py            # Academic syllabus keyword taxonomy & smart suggestions
 │   ├── duplicate_detection.py # Jaccard & sequence similarity checking
 │   ├── export.py              # Clean TXT and ReportLab PDF document generators
 │   └── helpers.py             # Auth decorator, date formatting, and disk storage calculator
 │
 ├── templates/                 # Jinja2 HTML templates
 │   ├── base.html              # Layout shell with sidebar, topbar, modals, toasts
 │   ├── index.html             # SaaS landing page with hero split-screen preview
 │   ├── login.html             # Login with 1-click Demo Account helper
 │   ├── register.html          # Registration with input validation
 │   ├── dashboard.html         # Notes dashboard with stats, search, and filters
 │   ├── upload.html            # Drag & drop upload, OpenCV checklist, mode selector
 │   ├── review.html            # Split-screen OCR review studio & tag organizer
 │   ├── note.html              # Note reading interface with source image viewer
 │   ├── edit_note.html         # Edit digitized text, subject, topic, and tags
 │   ├── subjects.html          # Subjects directory with dynamic counts
 │   ├── analytics.html         # Interactive Chart.js study analytics
 │   ├── settings.html          # User profile, password management, and theme settings
 │   ├── 404.html               # Not found error page
 │   ├── 500.html               # Server error page
 │   └── error.html             # Notice error page
 │
 ├── static/
 │   ├── css/
 │   │   └── style.css          # Master stylesheet (Navy / Soft Blue / Indigo tokens)
 │   ├── js/
 │   │   ├── app.js             # Global mobile menu, dropdowns, toasts, modals
 │   │   ├── upload.js          # File drop, OpenCV quality checklist, OCR step UX
 │   │   └── review.js          # Split-screen zoom, tag manager, confidence chips
 │   └── images/                # Static brand graphics and placeholder SVGs
 │
 ├── uploads/                   # Stored original and processed images
 │   ├── original/
 │   └── processed/
 │
 ├── docs/                      # Viva & evaluation documentation
 │   ├── problem_statement.md
 │   ├── system_architecture.md
 │   ├── database_design.md
 │   ├── ocr_pipeline.md
 │   ├── future_scope.md
 │   └── limitations.md
 │
 └── tests/
     └── test_smartnotes.py     # 10 unit and integration test cases
```

---

## 6. Installation & Quickstart

### Prerequisites
- Python 3.10, 3.11, 3.12, or 3.14
- Git (optional)

### Step 1: Clone or Navigate to Project Directory
```bash
cd ocr
```

### Step 2: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Seed the Database with Demo Notes
```bash
python database/seed.py
```
*This initializes the SQLite database schema, creates 10 realistic study notes with local notebook images, and creates the preconfigured Demo student account.*

### Step 4: Start the Flask Development Server
```bash
python app.py
```
Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 7. Demo Account Credentials

For evaluation, presentations, and viva grading, a pre-seeded account is ready:
- **Email:** `demo@smartnotes.app`
- **Password:** `smartnotes123`
- *Alternatively, click the **"1-Click Login"** button on the Login page.*

---

## 8. Configuring OCR Engines

SmartNotes is built to work out-of-the-box on standard student laptops:
1. **EasyOCR (Recommended & Active):** EasyOCR uses PyTorch to run deep-learning handwriting recognition directly in Python without requiring external system binary installations.
2. **Tesseract OCR (Optional Alternative):** If Tesseract is installed on your machine, SmartNotes will automatically detect it:
   - **Windows:** Install [UB-Mannheim Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) to `C:\Program Files\Tesseract-OCR\tesseract.exe`.
   - **Linux:** `sudo apt-get install tesseract-ocr`
   - **macOS:** `brew install tesseract`

---

## 9. Running Tests
Run the comprehensive test suite verifying registration, login, note CRUD, search, exports, and unauthorized access protection:
```bash
python -m unittest tests/test_smartnotes.py
```

---

## 10. Viva Q&A Guide

| Question | Student Explanation |
| :--- | :--- |
| **Why not save OCR text automatically?** | Handwritten notes inherently contain spelling variants, abbreviations, or messy pen strokes. An automated save creates noisy, unverified data. Human-in-the-loop review lets students correct mistakes before saving. |
| **How does blur detection work?** | We calculate the variance of the image's Laplacian ($\nabla^2 f$). Sharp edges produce rapid pixel intensity transitions with high variance ($\sigma^2 > 120$). A blurry image lacks sharp edges, resulting in low Laplacian variance ($\sigma^2 < 50$). |
| **Why use CLAHE instead of standard histogram equalization?** | Global histogram equalization treats the whole image equally, blowing out highlights and amplifying background paper grain. CLAHE works on local $8 \times 8$ pixel tiles and limits contrast amplification to avoid artifacts. |
| **How does duplicate detection work?** | We extract alphanumeric tokens from new notes and compute the **Jaccard Similarity** ($J(A, B) = \frac{\|A \cap B\|}{\|A \cup B\|}$) against existing user notes, followed by SequenceMatcher token alignment if Jaccard $> 0.40$. |
| **How is search implemented?** | SQLite parameterized SQL matching using `LIKE ?` and normalized lowercased terms across note titles, subjects, topics, extracted content, and tags, backed by B-Tree indices. |

---

## 11. Authors & Academic Credit
- **Project Name:** SmartNotes — OCR-Based Handwritten Notes Organizer
- **Degree:** B.Tech Information Technology (4th Year Major Project)
- **Institution:** Department of Information Technology
