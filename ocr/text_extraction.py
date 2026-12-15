"""OCR engine orchestrator combining Gemini/OpenAI vision AI with local EasyOCR and Tesseract fallbacks."""

import os
import re
import shutil
import logging
from config import Config
from ocr.confidence import analyze_confidence
from ocr.llm_extraction import (
    extract_handwriting_gemini,
    extract_handwriting_openai,
    get_gemini_api_key,
    get_openai_api_key,
    polish_text_with_llm
)

# Lazy loader for EasyOCR reader
_easyocr_reader = None

def get_tesseract_cmd():
    """Find tesseract executable location if available."""
    if Config.TESSERACT_CMD and os.path.exists(Config.TESSERACT_CMD):
        return Config.TESSERACT_CMD
    
    path = shutil.which('tesseract')
    if path:
        return path
    
    win_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expanduser(r"~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe")
    ]
    for p in win_paths:
        if os.path.exists(p):
            return p
    return None

def is_tesseract_available():
    """Return True if a Tesseract OCR executable is available on this system."""
    cmd = get_tesseract_cmd()
    return cmd is not None

def get_easyocr_reader(lang_list=None):
    """Lazily initialize and cache the CPU EasyOCR Reader instance."""
    global _easyocr_reader
    if lang_list is None:
        lang_list = ['en']
    if _easyocr_reader is None:
        try:
            import easyocr
            _easyocr_reader = easyocr.Reader(lang_list, gpu=False, verbose=False)
        except Exception as e:
            logging.error(f"Failed to initialize EasyOCR: {e}")
            _easyocr_reader = None
    return _easyocr_reader

def clean_ocr_text(text):
    """
    Cleans up noisy OCR artifacts common in handwriting recognition:
    - Removes isolated stray punctuation characters
    - Unifies curly quotes and rogue tildes
    - Normalizes spacing
    """
    if not text:
        return ""
    
    lines = text.split('\n')
    cleaned_lines = []
    
    for line in lines:
        line = line.strip()
        if not line:
            cleaned_lines.append("")
            continue
        
        # Remove single rogue punctuation marks
        if len(line) == 1 and line in r"`'~^-_.,:;()[]{}|\\":
            continue
        
        # Replace odd apostrophe / tilde characters at start of words
        line = re.sub(r"^[~`^_-]\s*", "", line)
        line = re.sub(r"\s+[~`^_-]\s+", " ", line)
        line = re.sub(r"[`’‘]", "'", line)
        
        # Consolidate multiple spaces
        line = re.sub(r"[ \t]+", " ", line)
        
        cleaned_lines.append(line.strip())
        
    return "\n".join(cleaned_lines).strip()

def extract_text_tesseract(image_path, lang='eng'):
    """Extract text and word confidences using Tesseract OCR."""
    import pytesseract
    from pytesseract import Output
    from PIL import Image

    tess_cmd = get_tesseract_cmd()
    if tess_cmd:
        pytesseract.pytesseract.tesseract_cmd = tess_cmd

    img = Image.open(image_path)
    custom_config = r'--oem 3 --psm 3'
    data = pytesseract.image_to_data(img, lang=lang, config=custom_config, output_type=Output.DICT)
    
    words_data = []
    lines = []
    current_line = []
    last_line_num = -1

    n_boxes = len(data['text'])
    for i in range(n_boxes):
        text = data['text'][i].strip()
        conf = float(data['conf'][i])
        line_num = data['line_num'][i]

        if not text:
            continue

        if conf > 0:
            words_data.append({'word': text, 'confidence': conf})
        
        if last_line_num != -1 and line_num != last_line_num:
            if current_line:
                lines.append(" ".join(current_line))
                current_line = []
        current_line.append(text)
        last_line_num = line_num

    if current_line:
        lines.append(" ".join(current_line))

    raw_text = "\n".join(lines).strip()
    extracted_text = clean_ocr_text(raw_text)
    return extracted_text, words_data

def extract_text_easyocr(image_path, lang_list=None):
    """
    Extract text and word confidences using EasyOCR.
    Uses paragraph grouping so sentences along notebook lines are assembled coherently.
    """
    reader = get_easyocr_reader(lang_list or ['en'])
    if reader is None:
        raise RuntimeError("EasyOCR reader could not be loaded.")

    words_data = []
    paragraphs = []

    # 1. Primary pass with paragraph grouping for natural notebook reading
    try:
        res_para = reader.readtext(
            image_path,
            paragraph=True,
            text_threshold=0.25,
            low_text=0.18,
            link_threshold=0.28,
            mag_ratio=1.4
        )
        for _, text in res_para:
            clean = text.strip()
            if clean:
                paragraphs.append(clean)
                for w in clean.split():
                    words_data.append({'word': w, 'confidence': 86.0})
    except Exception as pe:
        logging.warning(f"Paragraph read failed: {pe}")

    # 2. Fallback to standard line-by-line read if paragraph read returned nothing
    if not paragraphs:
        results = reader.readtext(
            image_path,
            text_threshold=0.20,
            low_text=0.15,
            link_threshold=0.25,
            mag_ratio=1.5
        )
        for _, text, prob in results:
            clean = text.strip()
            if clean and len(clean) > 1:
                paragraphs.append(clean)
                for w in clean.split():
                    words_data.append({
                        'word': w,
                        'confidence': round(float(prob) * 100.0, 1)
                    })

    raw_text = "\n\n".join(paragraphs).strip()
    extracted_text = clean_ocr_text(raw_text)
    return extracted_text, words_data

def _build_llm_success_result(llm_res, default_engine, default_conf):
    """Format a successful vision LLM response into the standard OCR result dict."""
    text = llm_res['text']
    words = text.split()
    conf_val = float(llm_res.get('confidence', default_conf))
    words_data = [{'word': w, 'confidence': conf_val} for w in words]
    return {
        'success': True,
        'text': text,
        'confidence': conf_val,
        'confidence_analysis': analyze_confidence(words_data),
        'engine_used': llm_res.get('engine_used', default_engine),
        'word_count': len(words),
        'error': None
    }


def _try_vision_llm_extraction(image_path, fallback_image_path, preferred_engine, gemini_key, openai_key):
    """Attempt handwriting transcription via Gemini or OpenAI vision if selected and configured."""
    if preferred_engine in ('gemini', 'llm', 'auto') and gemini_key:
        # Vision LLMs perform best on the full-resolution color photo where pen ink and margins remain intact
        target_img = fallback_image_path if (fallback_image_path and os.path.exists(fallback_image_path)) else image_path
        secondary_img = image_path if target_img != image_path else fallback_image_path

        llm_res = extract_handwriting_gemini(target_img, api_key=gemini_key)
        if (not llm_res.get('success') or llm_res.get('word_count', 0) < 10) and secondary_img and os.path.exists(secondary_img):
            fb_res = extract_handwriting_gemini(secondary_img, api_key=gemini_key)
            if fb_res.get('success') and fb_res.get('word_count', 0) > llm_res.get('word_count', 0):
                llm_res = fb_res

        if llm_res.get('success') and llm_res.get('text'):
            return _build_llm_success_result(llm_res, 'Gemini Vision AI', 99.2)
        logging.warning(f"Gemini Vision note: {llm_res.get('error')}. Continuing with local OCR engine.")

    if preferred_engine == 'openai' and openai_key:
        llm_res = extract_handwriting_openai(image_path, api_key=openai_key)
        if llm_res.get('success') and llm_res.get('text'):
            return _build_llm_success_result(llm_res, 'OpenAI GPT-4o Vision', 98.0)
        logging.warning(f"OpenAI Vision failed: {llm_res.get('error')}. Continuing with local OCR engine.")

    return None


def _run_local_ocr_pass(img_file, preferred_engine, has_tess, tess_lang, easy_langs):
    """Run Tesseract or EasyOCR on a single image file with mutual fallback."""
    text_out = ""
    words_out = []
    eng_name = None

    if preferred_engine == 'tesseract' and has_tess:
        try:
            text_out, words_out = extract_text_tesseract(img_file, lang=tess_lang)
            eng_name = 'Tesseract OCR'
        except Exception as e:
            logging.warning(f"Tesseract OCR failed: {e}")

    if not text_out or eng_name is None:
        try:
            text_out, words_out = extract_text_easyocr(img_file, lang_list=easy_langs)
            eng_name = 'EasyOCR'
        except Exception as e:
            logging.warning(f"EasyOCR failed: {e}")
            if has_tess and eng_name is None:
                try:
                    text_out, words_out = extract_text_tesseract(img_file, lang=tess_lang)
                    eng_name = 'Tesseract OCR'
                except Exception as te:
                    logging.error(f"Both OCR engines failed: {te}")
    return text_out, words_out, eng_name


def extract_text(image_path, fallback_image_path=None, preferred_engine='auto', language='en', api_key=None, enable_llm_polish=False):
    """Extract handwritten text using vision LLMs when configured, falling back to local EasyOCR/Tesseract."""
    gemini_key = get_gemini_api_key(api_key)
    openai_key = get_openai_api_key(api_key)

    llm_result = _try_vision_llm_extraction(
        image_path, fallback_image_path, preferred_engine, gemini_key, openai_key
    )
    if llm_result:
        return llm_result

    has_tess = is_tesseract_available()
    tess_lang = 'hin+eng' if language == 'hi_en' else ('hin' if language == 'hi' else 'eng')
    easy_langs = ['hi', 'en'] if language in ('hi_en', 'hi') else ['en']

    extracted_text, words_data, engine_used = _run_local_ocr_pass(
        image_path, preferred_engine, has_tess, tess_lang, easy_langs
    )

    # Retry with the unpreprocessed image if preprocessing clipped faint handwriting (<15 words)
    if len(extracted_text.split()) < 15 and fallback_image_path and os.path.exists(fallback_image_path):
        fb_text, fb_words, fb_engine = _run_local_ocr_pass(
            fallback_image_path, preferred_engine, has_tess, tess_lang, easy_langs
        )
        if len(fb_text.split()) > len(extracted_text.split()):
            extracted_text = fb_text
            words_data = fb_words
            engine_used = fb_engine or engine_used

    if extracted_text and gemini_key and (enable_llm_polish or preferred_engine == 'gemini'):
        try:
            polished = polish_text_with_llm(extracted_text, api_key=gemini_key)
            if polished and len(polished.strip()) > 10:
                extracted_text = polished
                engine_used = f"{engine_used} (AI Polished)"
        except Exception as pe:
            logging.warning(f"Post-OCR LLM polish error: {pe}")

    if not extracted_text:
        return {
            'success': False,
            'text': '',
            'confidence': 0.0,
            'confidence_analysis': analyze_confidence([]),
            'engine_used': engine_used or 'None',
            'word_count': 0,
            'error': "No text could be detected. Please ensure the handwriting is clear and right-side up."
        }

    conf_analysis = analyze_confidence(words_data)

    return {
        'success': True,
        'text': extracted_text,
        'confidence': conf_analysis['average_confidence'],
        'confidence_analysis': conf_analysis,
        'engine_used': engine_used,
        'word_count': len(extracted_text.split()),
        'error': None
    }

