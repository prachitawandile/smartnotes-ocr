# Problem Statement: SmartNotes

## 1. Context and Background
Throughout college and university programs—especially in engineering and information technology—students accumulate hundreds of pages of handwritten lecture notes, formula sheets, diagrams, and problem-solving drafts. 

While taking notes by hand provides proven cognitive retention benefits, physical paper notes present severe operational limitations:
- **Searchability:** Physical notebook pages cannot be queried with Ctrl+F or keyword search during fast exam revision.
- **Portability & Archival:** Storing multi-semester physical binders leads to physical wear, loss, moisture damage, and high clutter.
- **Editing & Reusability:** Handwritten notes cannot be easily reorganized, synthesized, corrected, or incorporated into collaborative study guides or digital documents.
- **Ineffective Mobile Photo Capture:** Typical student workarounds involve taking random camera snapshots stored in smartphone camera rolls without indexation, tagging, or transcription. These images remain dark, skewed, disorganized, and unsearchable.

## 2. Problem Statement
> **"How can we create an intuitive, privacy-respecting, end-to-end student system that converts raw handwritten notebook images into clean, editable digital knowledge while preserving human review oversight and structured academic categorization?"**

## 3. Core Objectives
1. **Intelligent Capture & Preprocessing:** Evaluate input image quality (sharpness, brightness, contrast) using computer vision (OpenCV) and apply adaptive enhancements (bilateral denoising, deskewing, CLAHE) to optimize extraction.
2. **Robust Multi-Engine OCR:** Transcribe handwriting into digital text using deep learning handwriting models (EasyOCR) and Tesseract with graceful fallback handling.
3. **Human-in-the-Loop Verification:** Guarantee realistic verification through a split-screen review studio where students inspect original handwriting against transcribed text and correct mistakes before saving.
4. **Automated Academic Taxonomy:** Analyze extracted text to generate syllabus subject, unit topic, and searchable keyword tag suggestions.
5. **Full-Featured Knowledge Management:** Enable sub-second full-text and multi-filter search, duplicate detection, analytics dashboards, and instant TXT/PDF exports.
