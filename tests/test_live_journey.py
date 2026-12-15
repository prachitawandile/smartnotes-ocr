"""Manual end-to-end smoke script exercising the running Flask server on 127.0.0.1:5000."""

import os
import sys

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import urllib.request
import urllib.parse
import json
import http.cookiejar

BASE_URL = 'http://127.0.0.1:5000'

def test_full_journey():
    """Run through landing, login, upload, OCR, save, export, and analytics against a live server."""
    # Setup cookie jar for session maintenance
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

    print("\n--- 1. Testing Landing Page ---")
    resp = opener.open(f"{BASE_URL}/")
    html = resp.read().decode('utf-8')
    assert resp.status == 200
    assert "Your handwritten notes" in html
    assert "now searchable" in html
    assert "SmartNotes" in html
    print("✓ Landing page returned HTTP 200 with hero headline and features.")

    print("\n--- 2. Testing Login Page & Demo Login ---")
    login_data = urllib.parse.urlencode({
        'is_demo': '1',
        'email': 'demo@smartnotes.app',
        'password': 'smartnotes123'
    }).encode('utf-8')
    req = urllib.request.Request(f"{BASE_URL}/login", data=login_data, method='POST')
    resp = opener.open(req)
    assert resp.status == 200
    html = resp.read().decode('utf-8')
    assert "Dashboard" in html
    assert "Prachita" in html or "Student" in html
    print("✓ Logged in successfully into demo account. Redirected to Dashboard.")

    print("\n--- 3. Testing Dashboard Statistics & Search ---")
    assert "Total Notes" in html
    assert "Storage Used" in html
    
    # Test search for "Normalization"
    search_resp = opener.open(f"{BASE_URL}/dashboard?q=Normalization")
    search_html = search_resp.read().decode('utf-8')
    assert "Database Normalization" in search_html
    print("✓ Search functionality confirmed: Found 'Database Normalization' in results.")

    print("\n--- 4. Testing Upload & Quality Analysis ---")
    sample_img_path = os.path.join(os.path.dirname(__file__), '..', 'uploads', 'original', 'sample_1_database_normalization.jpg')
    assert os.path.exists(sample_img_path), "Sample image exists"
    
    with open(sample_img_path, 'rb') as f:
        file_bytes = f.read()

    # Create multipart form data
    boundary = '----WebKitFormBoundary7MA4YWxkTrZu0gW'
    body = (
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="image"; filename="test_page.jpg"\r\n'
        f'Content-Type: image/jpeg\r\n\r\n'
    ).encode('utf-8') + file_bytes + f'\r\n--{boundary}--\r\n'.encode('utf-8')

    upload_req = urllib.request.Request(
        f"{BASE_URL}/notes/upload-image",
        data=body,
        headers={'Content-Type': f'multipart/form-data; boundary={boundary}'},
        method='POST'
    )
    upload_resp = opener.open(upload_req)
    upload_data = json.loads(upload_resp.read().decode('utf-8'))
    assert upload_data['success'] is True
    assert upload_data['quality']['status'] in ('GOOD', 'MODERATE')
    print(f"✓ Upload succeeded. OpenCV Quality: {upload_data['quality']['status']} (Score: {upload_data['quality']['score']}/100, Resolution: {upload_data['quality']['resolution']})")

    print("\n--- 5. Testing OCR Text Extraction Pipeline ---")
    ocr_payload = json.dumps({
        'image_path': upload_data['processed_path'],
        'original_path': upload_data['original_path'],
        'preferred_engine': 'auto',
        'language': 'en'
    }).encode('utf-8')

    ocr_req = urllib.request.Request(
        f"{BASE_URL}/notes/process-ocr",
        data=ocr_payload,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    ocr_resp = opener.open(ocr_req)
    ocr_data = json.loads(ocr_resp.read().decode('utf-8'))
    assert ocr_data['success'] is True
    assert len(ocr_data['text']) > 10
    print(f"✓ OCR completed via {ocr_data['engine_used']}. Confidence: {ocr_data['confidence']}%. Word count: {ocr_data['word_count']}")
    print(f"✓ Smart suggestions: Subject='{ocr_data['suggestions']['suggested_subject']}', Topic='{ocr_data['suggestions']['suggested_topic']}'")
    print(f"✓ Duplicate detection: is_duplicate={ocr_data['duplicate_info']['is_duplicate']} (Similarity: {ocr_data['duplicate_info']['similarity_score']}%)")

    print("\n--- 6. Testing Note Save to SQLite ---")
    save_payload = json.dumps({
        'title': 'Database Normalization [Verified]',
        'subject': 'DBMS',
        'topic': 'Normalization Formats',
        'extracted_text': ocr_data['text'],
        'original_image_path': upload_data['original_path'],
        'processed_image_path': upload_data['processed_path'],
        'ocr_confidence': ocr_data['confidence'],
        'tags': ['Database', '3NF', 'Verified']
    }).encode('utf-8')

    save_req = urllib.request.Request(
        f"{BASE_URL}/notes/save",
        data=save_payload,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    save_resp = opener.open(save_req)
    save_data = json.loads(save_resp.read().decode('utf-8'))
    assert save_data['success'] is True
    note_id = save_data['note_id']
    print(f"✓ Note saved into SQLite with ID #{note_id}.")

    print("\n--- 7. Testing Note Details, TXT & PDF Export ---")
    detail_resp = opener.open(f"{BASE_URL}/notes/{note_id}")
    detail_html = detail_resp.read().decode('utf-8')
    assert "Database Normalization [Verified]" in detail_html
    assert "DBMS" in detail_html
    print("✓ Note details view confirmed.")

    txt_resp = opener.open(f"{BASE_URL}/notes/{note_id}/export/txt")
    assert txt_resp.status == 200
    assert b"SMARTNOTES" in txt_resp.read()
    print("✓ TXT export downloaded successfully.")

    pdf_resp = opener.open(f"{BASE_URL}/notes/{note_id}/export/pdf")
    assert pdf_resp.status == 200
    pdf_bytes = pdf_resp.read()
    assert pdf_bytes.startswith(b'%PDF')
    print(f"✓ PDF export generated successfully ({len(pdf_bytes)} bytes).")

    print("\n--- 8. Testing Subjects & Analytics Pages ---")
    sub_resp = opener.open(f"{BASE_URL}/subjects")
    assert sub_resp.status == 200
    assert "Subjects Directory" in sub_resp.read().decode('utf-8')
    print("✓ Subjects page loaded.")

    ana_resp = opener.open(f"{BASE_URL}/analytics")
    assert ana_resp.status == 200
    assert "Study Analytics" in ana_resp.read().decode('utf-8')
    print("✓ Analytics page loaded with dynamic Chart.js data.")

    print("\n=======================================================")
    print(" ALL END-TO-END DEMO WORKFLOW CHECKS PASSED WITH 100% SUCCESS!")
    print("=======================================================")

if __name__ == '__main__':
    test_full_journey()
