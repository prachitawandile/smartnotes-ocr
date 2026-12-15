"""Multimodal LLM handwriting transcription and OCR post-polishing via Gemini and OpenAI REST APIs."""

import os
import base64
import json
import logging
import requests
from config import Config

# Candidate Gemini models ordered by accuracy and availability
GEMINI_MODELS = [
    'gemini-3.8-flash',
    'gemini-3.1-flash-lite',
    'gemini-3-flash-preview',
    'gemini-3.6-flash',
    'gemini-2.5-flash',
    'gemini-2.0-flash',
    'gemini-1.5-flash',
]

def get_gemini_api_key(custom_key=None):
    """Retrieve Gemini API key from parameter, config, or environment."""
    if custom_key and str(custom_key).strip():
        return str(custom_key).strip()
    return os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY') or getattr(Config, 'GEMINI_API_KEY', '') or ''

def get_openai_api_key(custom_key=None):
    """Retrieve OpenAI API key from parameter, config, or environment."""
    if custom_key and str(custom_key).strip():
        return str(custom_key).strip()
    return os.environ.get('OPENAI_API_KEY') or getattr(Config, 'OPENAI_API_KEY', '') or ''

def verify_gemini_key(api_key=None):
    """Checks if a Gemini API key is valid by querying the Google Generative Language API."""
    key = get_gemini_api_key(api_key)
    if not key:
        return {'valid': False, 'message': 'No Gemini API key provided.'}
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={key}"
    try:
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            return {'valid': True, 'message': 'Gemini API connected successfully!'}
        else:
            try:
                err_data = resp.json()
                msg = err_data.get('error', {}).get('message', f"HTTP {resp.status_code}")
            except Exception:
                msg = f"HTTP {resp.status_code}: {resp.text[:120]}"
            return {'valid': False, 'message': f"Key verification failed: {msg}"}
    except Exception as e:
        return {'valid': False, 'message': f"Connection error: {e}"}

def encode_image_base64(image_path):
    """Reads image file and returns base64 string and mime type."""
    ext = os.path.splitext(image_path)[1].lower().replace('.', '')
    mime = 'image/png' if ext == 'png' else 'image/jpeg'
    with open(image_path, 'rb') as f:
        data = base64.b64encode(f.read()).decode('utf-8')
    return data, mime

def _parse_gemini_error(resp, model):
    """Extract a concise error message from a failed Gemini API HTTP response."""
    try:
        err_json = resp.json()
        err_msg = err_json.get('error', {}).get('message', resp.text)
    except Exception:
        err_msg = resp.text
    return f"Gemini API ({model}) returned: {err_msg}"


def extract_handwriting_gemini(image_path, api_key=None):
    """Transcribe handwritten notebook text using Google Gemini Vision REST API."""
    key = get_gemini_api_key(api_key)
    if not key:
        return {'success': False, 'error': 'No Gemini API key provided. Add your free key in Settings or Upload page.'}

    if not os.path.exists(image_path):
        return {'success': False, 'error': f"Image file not found: {image_path}"}

    b64_data, mime_type = encode_image_base64(image_path)
    last_error = None

    prompt = (
        "You are an expert handwriting transcription assistant for student notes. "
        "Carefully read and transcribe ALL handwritten text in this notebook page image with maximum precision.\n\n"
        "Instructions:\n"
        "1. Transcribe the exact words verbatim, faithfully preserving headings, bullet points, numbered lists, tables, and code snippets.\n"
        "2. Do not omit any lines, marginal notes, formulas, or sentences.\n"
        "3. Ignore paper background ruled lines, notebook margins, or watermarks.\n"
        "4. Accurately transcribe cursive loops, handwriting ligatures, numbers, abbreviations, and symbols.\n"
        "5. Fix obvious handwriting misspellings while retaining the author's original intended content.\n"
        "6. Return ONLY the transcribed text in clean readable markdown without conversational greetings or chat commentary."
    )

    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": mime_type, "data": b64_data}}
            ]
        }],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 4096}
    }

    headers = {"Content-Type": "application/json"}

    for model in GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=40)
            if resp.status_code == 200:
                candidates = resp.json().get('candidates', [])
                if candidates:
                    parts = candidates[0].get('content', {}).get('parts', [])
                    text = "".join(p.get('text', '') for p in parts).strip()
                    if text:
                        # Replace raw Unicode replacement glyphs with standard bullet points
                        text = text.replace('\ufffd', '•')
                        return {
                            'success': True,
                            'text': text,
                            'confidence': 98.5,
                            'engine_used': f'Gemini Vision AI ({model})',
                            'word_count': len(text.split()),
                            'error': None
                        }
            else:
                last_error = _parse_gemini_error(resp, model)
                logging.warning(last_error)
        except Exception as e:
            last_error = str(e)
            logging.warning(f"Gemini request exception on {model}: {e}")

    return {
        'success': False,
        'error': last_error or 'Failed to transcribe image with Gemini Vision.'
    }


def extract_handwriting_openai(image_path, api_key=None):
    """Transcribe handwritten notebook text using OpenAI GPT-4o-mini Vision REST API."""
    key = get_openai_api_key(api_key)
    if not key:
        return {'success': False, 'error': 'No OpenAI API key provided.'}

    if not os.path.exists(image_path):
        return {'success': False, 'error': f"Image file not found: {image_path}"}

    b64_data, mime_type = encode_image_base64(image_path)
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}

    payload = {
        "model": "gpt-4o-mini",
        "messages": [{
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": "Transcribe all handwritten notebook text in this image accurately. Preserve exact formatting, lists, and paragraphs. Return only the transcribed text without extra chatter."
                },
                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64_data}"}}
            ]
        }],
        "temperature": 0.1,
        "max_tokens": 4096
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=40)
        if resp.status_code == 200:
            text = resp.json()['choices'][0]['message']['content'].strip()
            return {
                'success': True,
                'text': text,
                'confidence': 98.0,
                'engine_used': 'OpenAI GPT-4o Vision',
                'word_count': len(text.split()),
                'error': None
            }
        try:
            msg = resp.json().get('error', {}).get('message', resp.text)
        except Exception:
            msg = resp.text
        return {'success': False, 'error': f"OpenAI error: {msg}"}
    except Exception as e:
        return {'success': False, 'error': f"OpenAI request failed: {e}"}

def polish_text_with_llm(raw_text, api_key=None):
    """
    Takes rough OCR text from local EasyOCR and uses LLM to fix 
    character confusion, grammar, and line-breaks based on academic context.
    """
    key = get_gemini_api_key(api_key)
    if not key or not raw_text.strip():
        return raw_text

    prompt = (
        "Here is raw, rough OCR text extracted from a student's handwritten notebook page. "
        "Due to messy handwriting, some letters are distorted (e.g. 'JawaSrpt' -> 'JavaScript', 'clienl' -> 'client'). "
        "Please fix character recognition mistakes, misread words, and restore the student's coherent notes. "
        "Do not invent new facts. Return ONLY the polished text in clean markdown:\n\n"
        f"{raw_text}"
    )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 4096}
    }

    for model in GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        try:
            resp = requests.post(url, json=payload, timeout=20)
            if resp.status_code == 200:
                res = resp.json()
                candidates = res.get('candidates', [])
                if candidates:
                    parts = candidates[0].get('content', {}).get('parts', [])
                    cleaned = "".join(p.get('text', '') for p in parts).strip()
                    if cleaned:
                        return cleaned
        except Exception as e:
            logging.warning(f"LLM text polish with {model} failed: {e}")

    return raw_text

