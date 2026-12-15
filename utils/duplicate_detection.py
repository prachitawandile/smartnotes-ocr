"""Duplicate note detection using Jaccard word-set similarity and SequenceMatcher alignment."""

import re
from difflib import SequenceMatcher


def clean_for_comparison(text):
    """Normalize text into a set of lowercased words (3+ chars) for comparison."""
    if not text:
        return set()
    words = re.findall(r'\b[a-zA-Z0-9]{3,}\b', text.lower())
    return set(words)


def jaccard_similarity(set1, set2):
    """Compute Jaccard similarity (|A ∩ B| / |A ∪ B|) between two word sets."""
    if not set1 or not set2:
        return 0.0
    intersection = len(set1.intersection(set2))
    union = len(set1.union(set2))
    return intersection / float(union) if union > 0 else 0.0


def find_duplicate_note(new_text, existing_notes, threshold=0.60):
    """Compare new OCR text against existing notes and flag likely duplicates above threshold."""
    if not new_text or not existing_notes:
        return {'is_duplicate': False, 'similarity_score': 0.0, 'matched_note': None}

    new_words = clean_for_comparison(new_text)
    if len(new_words) < 5:
        return {'is_duplicate': False, 'similarity_score': 0.0, 'matched_note': None}

    best_score = 0.0
    best_match = None

    for note in existing_notes:
        existing_text = note.get('extracted_text', '')
        existing_words = clean_for_comparison(existing_text)

        # Use fast word-set Jaccard overlap first to skip unrelated notes before expensive sequence matching
        j_score = jaccard_similarity(new_words, existing_words)
        if j_score > 0.40:
            # Truncate to 800 chars because SequenceMatcher is O(N*M) on long note bodies
            seq_score = SequenceMatcher(None, new_text[:800].lower(), existing_text[:800].lower()).ratio()
            combined_score = (j_score * 0.6) + (seq_score * 0.4)
        else:
            combined_score = j_score

        if combined_score > best_score:
            best_score = combined_score
            best_match = note

    is_duplicate = best_score >= threshold
    similarity_percent = round(best_score * 100.0, 1)

    return {
        'is_duplicate': is_duplicate,
        'similarity_score': similarity_percent,
        'matched_note': {
            'id': best_match['id'],
            'title': best_match['title'],
            'subject': best_match['subject'],
            'topic': best_match.get('topic', '')
        } if best_match and is_duplicate else None
    }
